"""Bring in a receipt (decision 0170): a household's own typed or pasted receipt, read line by line, payment lines left out, matched to Stock and sent to Review as one receipt.

Nothing here adds to Stock. Each line is read into a name, an amount and its unit where the line says so, and a
price as printed; a line that cannot be read is kept for the person to fix, send to Review as it is, or leave out.
A line is matched to a Stock item only when its name is that item's name; other close items and the module's
catalogue are offered as choices, never chosen for the person. What is sent goes through the same Review as a
helper's receipt (decision 0105): rows to accept, lines to choose an item for, and the possible-repeat check.

Payment, card, approval and total lines are left out before anything is shown or kept, and every other line goes
through the bank file's guard (decisions 0141, 0150, 0159, 0167): a card number or other long number keeps only its
last 4 digits. The price on a line is shown for checking only and is never saved as a price (decision 0133)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from dashboard.core import fraud_guard, proposals, receipts, suggest
from dashboard.core.records import Records
from dashboard.errors import with_label

MAX_TEXT = 20000  # characters in the box: a long weekly shop is well under this
MAX_LINES = 100  # goods read from one receipt
MAX_LINE = proposals.MAX_SOURCE_LINE  # a longer line is not a good; it is left for the person to shorten
MAX_SHOP = proposals.MAX_SHOP_LABEL
CHOICES_SHOWN = 4  # close Stock items and catalogue goods offered for one line

# A line about paying, not about goods: totals, tax, change, card, approval and terminal lines (decision 0141).
_PAYMENT = re.compile(
    r"^\W*(?:approv|auth|terminal|merchant|tid\b|mid\b|rrn\b|stan\b|aid\b|pan\b|acct|account|card|contactless|"
    r"chip\b|pin\b|signature|cardholder|transaction|trans\b|txn|invoice|tax\s+invoice|abn\b|receipt\s*(?:no|number|#)|"
    r"ref(?:erence)?\b|response|purchase\b|tendered|amount\s+due|amount\s+paid|you\s+saved|thank)", re.I)
# Card numbers printed partly hidden ("XXXX XXXX XXXX 1234", "**** 1234", "••••1234").
_HIDDEN_CARD = re.compile(r"(?:[x*•#]{4}[\s-]?){1,4}\d{4}\b", re.I)
_NEGATIVE = re.compile(r"(?:^|\s)[-–]\s?[$£€]?\s?\d{1,6}[.,]\d{2}\s*$")

_PRICE_END = re.compile(r"(?:^|\s+)([$£€]?\s?\d{1,6}[.,]\d{2})\s*$")
# "1 @ 1.50", "@ 2.50/kg", or a multibuy "2 for $7.00" (decision 0210): how many at a price, never part of the name.
_AT_PRICE = re.compile(r"(?:^|\s)(?:(?:(\d{1,3})\s*)?@|(\d{1,3})\s+for)\s*[$£€]?\s?\d{1,6}(?:[.,]\d{1,3})?"
                       r"(?:\s*/\s*[a-z]+)?", re.I)
_MEASURE_WORDS = {"kg": "kg", "kgs": "kg", "kilo": "kg", "kilos": "kg", "kilogram": "kg", "kilograms": "kg",
                  "g": "g", "gm": "g", "gms": "g", "gram": "g", "grams": "g", "mg": "mg",
                  "l": "l", "lt": "l", "ltr": "l", "litre": "l", "litres": "l", "liter": "l", "liters": "l",
                  "ml": "ml", "cl": "cl", "lb": "lb", "lbs": "lb", "pound": "lb", "pounds": "lb", "oz": "oz",
                  "gal": "gal", "gallon": "gal", "gallons": "gal"}
_UNIT = "|".join(sorted(_MEASURE_WORDS, key=len, reverse=True))
_MEASURE = re.compile(rf"(?:^|(?<=\s))(\d{{1,4}}(?:[.,]\d{{1,3}})?)\s?({_UNIT})\.?(?=$|[\s,;)])", re.I)
_MULTIPACK = re.compile(rf"(?:^|(?<=\s))\d{{1,3}}\s?[x×]\s?\d{{1,4}}(?:[.,]\d{{1,3}})?\s?(?:{_UNIT})\.?(?=$|[\s,;)])",
                        re.I)
_COUNT = re.compile(r"(?:^|(?<=\s))(?:[x×]\s?(\d{1,3})|(\d{1,3})\s?[x×]|(\d{1,3})\s?(?:ea|each|pcs|pc))(?=$|\s)", re.I)
_PACK = re.compile(r"(?:^|(?<=\s))(\d{1,3})\s?(?:pk|pack|packs|ct)(?=$|\s)", re.I)
_LEADING_COUNT = re.compile(r"^(\d{1,3})\s+(?=[^\d\s])")
_LETTERS = re.compile(r"[^\W\d_]{2,}")


@dataclass
class Line:
    """One line of the receipt as read: its number, its text as shown (never holding a card number) and the parts."""
    number: int
    text: str
    readable: bool = True
    name: str = ""
    count: str | None = None  # "x3", "3 x", "3 @" or a leading "3": how many of the item's own unit
    measure: tuple[str, str] | None = None  # ("1.2", "kg") when the line weighs or measures it
    size: str | None = None  # "400g", "24 pk" or "6 x 2L": words only, never worked into an amount
    price: str | None = None  # as printed, for checking only
    matched: int | None = None  # a Stock item whose name is this line's name
    own: list = field(default_factory=list)  # [(id, name, unit)] close Stock items, matched first
    catalogue: list = field(default_factory=list)  # [{"name", "fills"}] catalogue goods not already in Stock


@dataclass
class Reading:
    lines: list[Line]
    left_out: int  # payment, card, approval and total lines dropped before anything was shown
    masked: int  # lines kept with a long number cut to its last 4 digits
    too_many: bool = False

    @property
    def text(self) -> str:
        """The lines as they may be shown and sent back: payment lines gone, long numbers masked."""
        return "\n".join(line.text for line in self.lines)


def _decimal(text: str) -> str | None:
    try:
        number = Decimal(text.replace(",", "."))
    except InvalidOperation:
        return None
    if not number.is_finite() or number <= 0:
        return None
    return format(number.normalize(), "f")


def _payment_line(text: str) -> bool:
    return bool(receipts.not_a_good(text) or _PAYMENT.match(text) or _HIDDEN_CARD.search(text)
                or _NEGATIVE.search(text) or fraud_guard.has_card_number(text))


def _cut(text: str, match: re.Match) -> str:
    return text[:match.start()] + " " + text[match.end():]


def read_line(number: int, text: str) -> Line:
    """Read one line into its parts. Nothing is guessed: what the line does not say is left empty."""
    line = Line(number=number, text=text)
    if len(text) > MAX_LINE:
        line.readable = False
        return line
    rest = text
    at = _AT_PRICE.search(rest)  # "1 @ 1.50" or "@ 2.50/kg": how many at a price each, read before the line's price
    if at:
        if at.group(1) or at.group(2):
            line.count = at.group(1) or at.group(2)
        rest = _cut(rest, at)
    price = _PRICE_END.search(rest)
    if price:
        line.price = price.group(1).replace(" ", "")
        rest = _cut(rest, price)
    elif at:
        line.price = " ".join(at.group(0).split())
    multipack = _MULTIPACK.search(rest)
    if multipack:
        line.size = " ".join(multipack.group(0).split())
        rest = _cut(rest, multipack)
    if line.count is None:
        count = _COUNT.search(rest)
        if count:
            line.count = next(g for g in count.groups() if g)
            rest = _cut(rest, count)
    measure = _MEASURE.search(rest)
    if measure:
        amount = _decimal(measure.group(1))
        if amount is not None:
            line.measure = (amount, _MEASURE_WORDS[measure.group(2).lower()])
            line.size = line.size or measure.group(0).strip()
        rest = _cut(rest, measure)
    pack = _PACK.search(rest)
    if pack:
        line.size = line.size or pack.group(0).strip()
        rest = _cut(rest, pack)
    if line.count is None and not line.size and not line.measure:
        leading = _LEADING_COUNT.match(rest.strip())
        if leading:
            line.count = leading.group(1)
            rest = rest.strip()[leading.end():]
    if line.count is not None and _decimal(line.count) is None:
        line.count = None
    name = " ".join(rest.split()).strip(" -*,.:;#")
    if not _LETTERS.search(name):
        line.readable = False
        line.count = line.measure = line.size = None
        return line
    line.name = name
    return line


def read(text: str) -> Reading:
    """Every line of the box: payment lines left out, long numbers masked, the rest read into their parts."""
    kept, left_out, masked = [], 0, 0
    for raw in (text or "")[:MAX_TEXT].splitlines():
        raw = proposals.HIDDEN_CHARACTERS.sub(" ", raw)
        raw = " ".join(raw.split())
        if not raw:
            continue
        if _payment_line(raw):
            left_out += 1
            continue
        shown, changed = fraud_guard.mask_for_import(raw)
        if shown == fraud_guard.DETAILS_LEFT_OUT or fraud_guard.in_any_text(shown):
            left_out += 1
            continue
        masked += 1 if changed else 0
        kept.append(shown)
    reading = Reading(lines=[], left_out=left_out, masked=masked, too_many=len(kept) > MAX_LINES)
    reading.lines = [read_line(n, t) for n, t in enumerate(kept[:MAX_LINES], start=1)]
    return reading


# ----- matching ---------------------------------------------------------------------------------------------

def _singular(word: str) -> str:
    if len(word) > 3 and word.endswith("es") and word[:-2].endswith(("o", "ch", "sh", "x")):
        return word[:-2]
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def _key(name: str) -> str:
    """A name compared without case, accents, punctuation, a size in brackets or a plural ending."""
    words = suggest.normalise(re.sub(r"\([^)]*\)", " ", name or "")).split()
    return " ".join(_singular(w) for w in words)


def _words(name: str) -> set[str]:
    return {w for w in _key(name).split() if len(w) >= 3 and not w.isdigit()}


def tables(registry: dict):
    """(Stock in and out, Stock items) for the household's switched-on lists, or (None, None)."""
    name = receipts.line_table(registry)
    if name is None:
        return None, None
    info = registry[name]
    owner = receipts.owner_of(registry, info)
    if owner is None or "name" not in owner.table.columns:
        return None, None
    return info, owner


def match(store: Records, reading: Reading) -> None:
    """Find each readable line's Stock item by its exact name, and close items and catalogue goods to offer."""
    info, owner = tables(store.registry)
    if owner is None:
        return
    unit = "unit" if "unit" in owner.table.columns else "NULL"
    items = [(r["id"], r["name"], r["unit"] or "") for r in store.conn.execute(
        f"SELECT id, name, {unit} AS unit FROM {owner.name} WHERE deleted_at IS NULL AND name IS NOT NULL "
        f"ORDER BY name")]
    by_key: dict[str, list] = {}
    for item in items:
        by_key.setdefault(_key(item[1]), []).append(item)
    catalogue = owner.module.catalogues.get((owner.table.name, "name"), [])
    own_keys = set(by_key)
    for line in reading.lines:
        if not line.readable:
            continue
        key, words = _key(line.name), _words(line.name)
        exact = by_key.get(key, [])
        if len(exact) == 1:
            line.matched = exact[0][0]
        close = sorted(((len(words & _words(i[1])), i) for i in items if i not in exact and words & _words(i[1])),
                       key=lambda pair: (-pair[0], pair[1][1].lower()))
        line.own = (exact + [i for _n, i in close])[:CHOICES_SHOWN]
        found = []
        for entry in catalogue:
            if _key(entry["name"]) in own_keys:
                continue
            names = [entry["name"], *entry.get("also", [])]
            if any(_key(n) == key for n in names):
                found.append((100, entry))
                continue
            shared = max(len(words & _words(n)) for n in names)
            if shared:
                found.append((shared, entry))
        found.sort(key=lambda pair: (-pair[0], len(pair[1]["name"])))
        line.catalogue = [e for _n, e in found[:CHOICES_SHOWN]]


# ----- amounts -----------------------------------------------------------------------------------------------

def _measure_unit(unit: str | None) -> str | None:
    """The measure an item is counted in ("kg" for Kilograms, "l" for litres), or None for tins, packs and such."""
    return _MEASURE_WORDS.get((unit or "").strip().lower().rstrip("."))


def amount_for(line: Line, unit: str | None) -> tuple[str, str | None]:
    """(amount to fill in, a note) for this line counted in `unit`, the item's own unit. Never converted: a
    weight on a line is used only when the item is counted in that same measure."""
    measured = _measure_unit(unit)
    if measured:
        if line.measure and line.measure[1] == measured and not line.count:
            return line.measure[0], None
        if line.measure or line.count or line.size:
            return "", f"Type how much in {unit}: the line does not say it in {unit}, and nothing is worked out."
        return "", f"Type how much in {unit}."
    if line.count:
        return line.count, None
    if line.measure and unit is None:
        return line.measure[0], None
    if line.size and _MULTIPACK.fullmatch(line.size):
        return "", "Type how many: a multipack is not worked out for you."
    if line.size and _PACK.fullmatch(line.size):
        return "", f"Type how many{f' {unit}' if unit else ''}: the line says {line.size}, and nothing is worked out."
    return "1", "No count on the line, so 1 is filled in. Check it."


def hints(line: Line) -> dict:
    """What Review's Choose item starts from (decision 0105): the amount and its unit only as the line says them."""
    found = {}
    if line.count:
        found["quantity_hint"] = line.count
    elif line.measure:
        found["quantity_hint"], found["unit_hint"] = line.measure
    return found


def source(line: Line) -> dict:
    found = {"line": line.text}
    if line.price:
        found["price"] = line.price[:proposals.MAX_SOURCE_PRICE]
    return found


# ----- the choices the person made, and the batch they become --------------------------------------------------

def default_choice(line: Line) -> str:
    if not line.readable:
        return "skip"
    if line.matched is not None:
        return f"item:{line.matched}"
    return "review"


def build(store: Records, reading: Reading, choices: dict[int, str], amounts: dict[int, str],
          purchase_date: str) -> tuple[list[dict], dict[int, str]]:
    """The entries to put on Review, and a problem for each line that needs another look. Nothing is saved."""
    info, owner = tables(store.registry)
    entries, problems = [], {}
    if info is None:
        return [], {0: "Stock is switched off, so there is nowhere for a receipt to go. Switch it on in Settings."}
    when = receipts.date_column(info)
    rule = info.table.adjusts
    for line in reading.lines:
        choice = choices.get(line.number) or default_choice(line)
        if choice == "skip":
            continue
        if choice == "review":
            if len(line.text) > MAX_LINE:
                problems[line.number] = f"This line is longer than {MAX_LINE} characters. Shorten it, or leave it out."
                continue
            entries.append({"kind": "line", "table": info.name, "values": dict(hints(line), receipt_date=purchase_date),
                            "source": source(line), "number": line.number})
            continue
        amount = _decimal((amounts.get(line.number) or "").strip()[:20])
        if amount is None:
            problems[line.number] = "Type how much you brought home, as a number above 0, or choose Decide on Review."
            continue
        movement = {rule["belongs_to"]: None, rule["direction"]: rule["adds"][0], rule["amount"]: amount}
        if when:
            movement[when] = purchase_date
        kind, _, rest = choice.partition(":")
        if kind == "item" and rest.isdigit() and any(i[0] == int(rest) for i in line.own):
            movement[rule["belongs_to"]] = int(rest)
            entries.append({"kind": "record", "table": info.name, "values": movement, "source": source(line),
                            "number": line.number})
        elif kind == "new" and rest.isdigit() and int(rest) < len(line.catalogue):
            entry = line.catalogue[int(rest)]
            values = {"name": entry["name"], **{k: v for k, v in entry.get("fills", {}).items()
                                                  if k in owner.table.columns}}
            entries.append({"kind": "record", "table": owner.name, "values": values, "source": None,
                            "number": line.number, "new": True})
            movement[rule["belongs_to"]] = {"ref": len(entries) - 1}
            entries.append({"kind": "record", "table": info.name, "values": movement, "source": source(line),
                            "number": line.number})
        else:
            problems[line.number] = "Choose what this line is again: the list changed since it was read."
    if not problems and entries:
        positions, dry = _records(entries)
        wrong = store.check_create(dry, "person", starting_amounts=True, resolve=proposals._resolve_refs)
        for number, fields in wrong.items():
            entry = entries[positions[number]]
            problems[entry["number"]] = " ".join(f"{message[:1].upper()}{message[1:]}" if field.startswith("_")
                                                 else with_label(field.replace("_", " ").capitalize(), message)
                                                 for field, message in fields.items())
    return entries, problems


def _records(entries: list[dict]) -> tuple[list[int], list[tuple[str, dict]]]:
    """The record entries alone, with each {"ref": n} renumbered to count records only: (positions, entries)."""
    positions = [n for n, e in enumerate(entries) if e["kind"] == "record"]
    renumber = {old: new for new, old in enumerate(positions)}
    return positions, [(entries[n]["table"], {f: ({"ref": renumber[proposals.ref_of(v)]}
                                                  if proposals.ref_of(v) is not None else v)
                                              for f, v in entries[n]["values"].items()}) for n in positions]


def lookalike(store: Records, entries: list[dict], purchase_date: str) -> dict | None:
    """An earlier receipt these rows look like (decision 0105), for an early word before sending."""
    _positions, rows = _records(entries)
    if not rows:
        return None
    found = receipts.lookalike(store.conn, store.registry, rows, purchase_date)
    return found if found is not None and found["level"] in ("repeat", "similar") else None
