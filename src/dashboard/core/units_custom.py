"""Conversions between units (decision 0383): standard ones the program knows (g and kg, ml and cups), and the household's own, such as 1 scoop = 25 g for one item; previewed, kept with a line in history, and removed with one press."""
from __future__ import annotations

import json
import re
import sqlite3
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, localcontext

from dashboard.core import db, fraud_guard, settings
from dashboard.core.schema import target_table
from dashboard.errors import PlainError

TABLE = "core__unit_conversions"
MOST, MAX_UNIT = 200, 40
MASS, VOLUME, LENGTH = "mass", "volume", "length"
KINDS = {MASS: "a weight", VOLUME: "a volume", LENGTH: "a length"}

# How many of its kind's smallest unit (g, ml, mm) one of each is, exactly by definition. Cups and spoons are the
# metric ones; `_by_country` changes the few that differ from country to country.
_G, _ML, _MM = "g", "ml", "mm"
STANDARD = {
    "mg": (MASS, "0.001"), _G: (MASS, "1"), "kg": (MASS, "1000"), "oz": (MASS, "28.349523125"), "lb": (MASS, "453.59237"),
    _ML: (VOLUME, "1"), "cl": (VOLUME, "10"), "dl": (VOLUME, "100"), "l": (VOLUME, "1000"),
    "tsp": (VOLUME, "5"), "tbsp": (VOLUME, "15"), "cup": (VOLUME, "250"),
    "us gallon": (VOLUME, "3785.411784"), "uk gallon": (VOLUME, "4546.09"),
    _MM: (LENGTH, "1"), "cm": (LENGTH, "10"), "m": (LENGTH, "1000"), "km": (LENGTH, "1000000"),
    "inch": (LENGTH, "25.4"), "foot": (LENGTH, "304.8"), "yard": (LENGTH, "914.4"), "mile": (LENGTH, "1609344"),
}
_US = {"tsp": "4.92892159375", "tbsp": "14.78676478125", "cup": "236.5882365", "fl oz": "29.5735295625",
       "pint": "473.176473", "quart": "946.352946", "gallon": "3785.411784"}
_UK = {"fl oz": "28.4130625", "pint": "568.26125", "quart": "1136.5225", "gallon": "4546.09"}
_ALSO = {
    "mg": "milligram milligrams", "g": "gm gms gram grams gramme grammes", "kg": "kgs kilo kilos kilogram kilograms",
    "oz": "ounce ounces", "lb": "lbs pound pounds", "ml": "mls millilitre millilitres milliliter milliliters cc cm3",
    "cl": "centilitre centilitres", "dl": "decilitre decilitres", "l": "litre litres liter liters",
    "tsp": "tsps teaspoon teaspoons", "tbsp": "tbsps tablespoon tablespoons", "cup": "cups", "mm": "millimetre "
    "millimetres millimeter millimeters", "cm": "centimetre centimetres centimeter centimeters",
    "m": "metre metres meter meters", "km": "kilometre kilometres kilometer kilometers", "inch": "inches",
    "foot": "feet ft", "yard": "yards yd yds", "mile": "miles mi", "pint": "pints", "quart": "quarts",
    "gallon": "gallons"}
_WORDS = {word: unit for unit, also in _ALSO.items() for word in also.split()} | {
    "fluid ounce": "fl oz", "fluid ounces": "fl oz", "us gallons": "us gallon", "uk gallons": "uk gallon"}
# A spoon, a cup and the like differ from drawer to drawer, so a household may say what its own holds.
OWN_SIZE = ("tsp", "tbsp", "cup")

NEEDED = "Type both units and how many, such as 1 scoop = 25 g. Nothing was changed."
NOT_A_NUMBER = "How many must be a number more than 0, like 25 or 0.5. Nothing was changed."
TOO_LONG = f"A unit is {MAX_UNIT} letters at most. Nothing was changed."
SAME = "Both sides are the same unit. Nothing was changed."
KNOWN = "Dashboard Plus already converts {a} to {b} exactly, so there is nothing to add. Nothing was changed."
NEEDS_ITEM = ("{a} would turn {one} into {other}, and that depends on what it holds. Choose the item it is for. "
              "Nothing was changed.")
ALREADY = "There is a conversion between these already: {words}. Remove it first. Nothing was changed."
NO_ITEM = "That item could not be found. Nothing was changed."
TOO_MANY = f"There are {MOST} conversions, the most Dashboard Plus keeps. Remove one first. Nothing was changed."
GONE = "That conversion is not there any more. Nothing was changed."


class ConversionError(PlainError):
    """A conversion was refused; nothing was changed."""


def canonical(unit) -> str:
    """One name for a unit however it is typed: "Grams" and "g" are g, "Pouches" is pouch."""
    word = " ".join(str(unit or "").strip().lower().rstrip(".").split())
    if word in STANDARD or word in _US or word in _WORDS:
        return _WORDS.get(word, word)
    if re.search(r"(ch|sh|x|ss)es$", word):
        return word[:-2]
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def standards(country: str | None = None) -> dict[str, tuple[str, Decimal]]:
    """{unit: (its kind, how many of the kind's smallest unit one is)} as they are used in this country."""
    found = {unit: (kind, Decimal(size)) for unit, (kind, size) in STANDARD.items()}
    if country == "Australia":
        found["tbsp"] = (VOLUME, Decimal(20))
    own = {"United States": _US, "United Kingdom": _UK}.get(country or "", {})
    return found | {unit: (VOLUME, Decimal(size)) for unit, size in own.items()}


@dataclass(frozen=True)
class Conversion:
    """1 `from_unit` = `amount` `to_unit`, for one item (its list and number) or for everything."""
    id: int
    item: tuple[str, int] | None
    from_unit: str
    amount: Decimal
    to_unit: str

    @property
    def words(self) -> str:
        return words(self.from_unit, self.amount, self.to_unit)


def plain(number) -> str:
    """A number as a person writes it, rounded to 6 significant places after the point."""
    text = f"{round(Decimal(str(number)), 6):f}"
    return (text.rstrip("0").rstrip(".") if "." in text else text) or "0"


def turned(value, times: Decimal) -> Decimal:
    """An amount in its new unit, without a tail of digits nobody measured: 3 places from 1 up, 6 below."""
    amount = Decimal(str(value)) * times
    return round(amount, 3 if abs(amount) >= 1 else 6)


def counted(number, unit: str) -> str:
    """"25 g", "20 scoops"."""
    from dashboard.core import daily  # it reads this file for a day's totals
    return daily.amount_words(plain(number), unit)


def words(from_unit: str, amount, to_unit: str) -> str:
    return f"{counted(1, from_unit)} = {counted(amount, to_unit)}"


class Converter:
    """Every conversion that holds in this household. `factor` is the one place that says whether two units convert."""

    def __init__(self, own: list[Conversion], country: str | None = None):
        self.own, self.standard = own, standards(country)
        self._graphs: dict = {}

    def _edges(self, item) -> list[Conversion]:
        """The household's conversions for one item: its own first, then those for everything, except where the item
        has its own for that unit."""
        mine = [c for c in self.own if item is not None and c.item == item]
        said = {canonical(c.from_unit) for c in mine}
        return mine + [c for c in self.own if c.item is None and canonical(c.from_unit) not in said]

    def _graph(self, item) -> dict[str, list[tuple[str, Decimal, bool]]]:
        """{unit: [(another unit, how many of it one is, whether to divide instead)]}."""
        if item in self._graphs:
            return self._graphs[item]
        found: dict[str, list] = {}

        def join(a: str, b: str, times: Decimal) -> None:
            found.setdefault(a, []).append((b, times, False))
            found.setdefault(b, []).append((a, times, True))

        edges = self._edges(item)
        for c in edges:
            join(canonical(c.from_unit), canonical(c.to_unit), c.amount)
        # A household's own size of a cup or spoon takes the place of the standard one.
        replaced = {canonical(c.from_unit) for c in edges if canonical(c.from_unit) in OWN_SIZE
                    and self.standard.get(canonical(c.to_unit), ("",))[0] == VOLUME}
        for unit, (kind, size) in self.standard.items():
            if unit not in replaced:
                join(unit, f"\0{kind}", size)
        self._graphs[item] = found
        return found

    def factor(self, from_unit, to_unit, item=None) -> Decimal | None:
        """How many of `to_unit` one `from_unit` is, or None when nobody has said. `item` is (list, number)."""
        a, b = canonical(from_unit), canonical(to_unit)
        if not a or not b:
            return None
        if a == b:
            return Decimal(1)
        graph, seen, waiting = self._graph(item), {a}, deque([(a, Decimal(1), Decimal(1))])
        with localcontext() as exact:
            exact.prec = 40
            while waiting:
                unit, up, down = waiting.popleft()
                for other, times, divide in graph.get(unit, ()):
                    if other in seen:
                        continue
                    top, bottom = (up, down * times) if divide else (up * times, down)
                    if other == b:
                        return (top / bottom).normalize()
                    seen.add(other)
                    waiting.append((other, top, bottom))
        return None

    def is_standard(self, from_unit, to_unit) -> bool:
        """Whether the program converts these by itself: two standard units of one kind."""
        a, b = self.standard.get(canonical(from_unit)), self.standard.get(canonical(to_unit))
        return a is not None and b is not None and a[0] == b[0]

    def kind(self, unit, item=None) -> str | None:
        """What a unit measures: a weight, a volume or a length, when that is known."""
        base = {MASS: _G, VOLUME: _ML, LENGTH: _MM}
        return next((k for k, u in base.items() if self.factor(unit, u, item) is not None), None)


def load(conn: sqlite3.Connection) -> Converter:
    """The conversions that hold now, read once per page. A conversion for an item in a list this person may not see is
    not among them (decision 0375)."""
    def read():
        return Converter([_from(r) for r in conn.execute(f"SELECT * FROM {TABLE} ORDER BY id")],
                         settings.get(conn, "household.country"))
    return db.kept_read(conn, ("conversions",), read)


def _from(row) -> Conversion:
    item = (row["list_name"], row["record_id"]) if row["list_name"] else None
    return Conversion(row["id"], item, row["from_unit"], Decimal(row["amount"]), row["to_unit"])


# ----- the item an entry is about --------------------------------------------------------------------------------------

class Turner:
    """Turns the amounts of one list's entries into one unit. It knows which item an entry is about: the Stock item a
    stock out belongs to, or the one chosen for a food put out (decision 0182). Nothing is read until two units differ."""

    def __init__(self, conn: sqlite3.Connection, info):
        self.conn, self.info, self._foods = conn, info, None

    def item(self, entry: dict):
        table, module = self.info.table, self.info.module.name
        link = (table.adjusts or {}).get("belongs_to")
        if link:
            return (target_table(module, table.columns[link]), entry[link]) if entry.get(link) else None
        rule = table.takes_from
        if not rule:
            return None
        if self._foods is None:
            choices, column = f"{module}__{rule['choices']}", rule["choice_item"]
            chosen: dict[str, set] = {}
            for food, item in self.conn.execute(f"SELECT {rule['choice_food']}, {column} FROM {choices} WHERE deleted_at "
                                                f"IS NULL AND {column} IS NOT NULL"):
                chosen.setdefault(str(food or "").strip().lower(), set()).add(item)
            to = next(target_table(module, t.columns[column]) for n, t in self.info.module.tables.items()
                      if n == rule["choices"])
            self._foods = {food: (to, min(items)) for food, items in chosen.items() if len(items) == 1}
        return self._foods.get(str(entry.get(rule["food"]) or "").strip().lower())

    def factor(self, entry: dict, from_unit: str, to_unit: str) -> Decimal | None:
        """How many of `to_unit` one `from_unit` of this entry is, or None."""
        return load(self.conn).factor(from_unit, to_unit, self.item(entry))


def turner(conn: sqlite3.Connection, info) -> Turner | None:
    """For a list whose amounts may be added up across units. Never a private or a health list: an amount of medicine is
    never worked out from another unit."""
    return None if info.table.private or info.table.health else Turner(conn, info)


# ----- the household's own ---------------------------------------------------------------------------------------------

def _unit(text) -> str:
    unit = " ".join(str(text or "").split())
    if not unit:
        raise ConversionError(NEEDED)
    if len(unit) > MAX_UNIT:
        raise ConversionError(TOO_LONG)
    if not unit.isprintable():
        raise ConversionError(NEEDED)
    refusal = fraud_guard.check(unit, None)
    if refusal:
        raise ConversionError(f"That {refusal} Nothing was changed.")
    return unit


def _amount(text) -> Decimal:
    try:
        amount = Decimal(str(text or "").strip().replace(",", ""))
    except InvalidOperation:
        raise ConversionError(NOT_A_NUMBER) from None
    if not amount.is_finite() or not Decimal("0.000001") <= amount <= Decimal(10) ** 9 or amount != round(amount, 6):
        raise ConversionError(NOT_A_NUMBER)
    return amount


def items(registry: dict) -> list:
    """The lists whose records are counted in a unit of their own, such as Stock items."""
    return [info for info in registry.values() if info.table.unit_change]


def check(conn: sqlite3.Connection, registry: dict, from_unit, amount, to_unit, item=None) -> Conversion:
    """The conversion as it would be kept, saving nothing; ConversionError says why not. `registry` is what the person
    may see, so an item in a list they cannot see reads as not there."""
    a, number, b = _unit(from_unit), _amount(amount), _unit(to_unit)
    if item is not None:
        info = next((i for i in items(registry) if i.name == item[0]), None)
        if info is None or not conn.execute(f"SELECT 1 FROM {info.name} WHERE id = ? AND deleted_at IS NULL",
                                            (item[1],)).fetchone():
            raise ConversionError(NO_ITEM)
    if canonical(a) == canonical(b):
        raise ConversionError(SAME)
    now = load(conn)
    if len(now.own) >= MOST:
        raise ConversionError(TOO_MANY)
    if now.is_standard(a, b) and canonical(a) not in OWN_SIZE:
        raise ConversionError(KNOWN.format(a=a, b=b))
    scope = Converter([c for c in now.own if c.item == item])
    scope.standard = now.standard
    if scope.factor(a, b) is not None and not (now.is_standard(a, b) and not any(
            canonical(c.from_unit) == canonical(a) for c in scope.own)):
        clash = next((c for c in scope.own if canonical(a) in (canonical(c.from_unit), canonical(c.to_unit))),
                     scope.own[0] if scope.own else None)
        raise ConversionError(ALREADY.format(words=clash.words if clash else words(a, scope.factor(a, b), b)))
    if item is None:
        kinds = scope.kind(a), scope.kind(b)
        if None not in kinds and kinds[0] != kinds[1]:
            raise ConversionError(NEEDS_ITEM.format(a="This", one=KINDS[kinds[0]], other=KINDS[kinds[1]]))
    return Conversion(0, item, a, number, b)


def _history(conn, actor: str, action: str, found: Conversion) -> None:
    line = json.dumps({"list": found.item[0] if found.item else None, "record": found.item[1] if found.item else None,
                       "words": found.words}, sort_keys=True)
    added = action == "conversion_added"
    conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) VALUES "
                 "(?, ?, ?, ?, ?, ?, ?)", (datetime.now(timezone.utc).isoformat(timespec="seconds"), actor, action, TABLE,
                                           found.id, None if added else line, line if added else None))


def add(conn: sqlite3.Connection, registry: dict, from_unit, amount, to_unit, item=None, actor: str = "person") -> Conversion:
    """Keep one conversion, with its line in history. No saved amount changes; it is used from now on wherever amounts
    are compared or added up."""
    with db.transaction(conn):
        found = check(conn, registry, from_unit, amount, to_unit, item)
        number = conn.execute(
            f"INSERT INTO main.{TABLE} (list_name, record_id, from_unit, amount, to_unit, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (*(item or (None, None)), found.from_unit, plain(found.amount), found.to_unit,
             datetime.now(timezone.utc).isoformat(timespec="seconds"))).lastrowid
        found = Conversion(number, *(getattr(found, n) for n in ("item", "from_unit", "amount", "to_unit")))
        _history(conn, actor, "conversion_added", found)
    return found


def remove(conn: sqlite3.Connection, registry: dict, number, actor: str = "person") -> Conversion:
    """Take one away, with its line in history. What was already taken off Stock stays as it was."""
    with db.transaction(conn):
        row = conn.execute(f"SELECT * FROM {TABLE} WHERE id = ?", (number,)).fetchone()
        found = _from(row) if row else None
        if found is None or (found.item and found.item[0] not in registry):
            raise ConversionError(GONE)
        conn.execute(f"DELETE FROM main.{TABLE} WHERE id = ?", (found.id,))
        _history(conn, actor, "conversion_removed", found)
    return found


def history(conn: sqlite3.Connection, registry: dict, limit: int = 30) -> list[dict]:
    """The latest changes, newest first: {at, actor, added, item, words}, none about a list this person cannot see."""
    found = []
    for r in conn.execute("SELECT at, actor, action, before, after FROM core__audit WHERE table_name = ? ORDER BY id DESC",
                          (TABLE,)):
        line = json.loads(r["after"] or r["before"])
        if line["list"] is None or line["list"] in registry:
            found.append({"at": r["at"], "actor": r["actor"], "added": r["action"] == "conversion_added",
                          "item": (line["list"], line["record"]) if line["list"] else None, "words": line["words"]})
            if len(found) == limit:
                break
    return found
