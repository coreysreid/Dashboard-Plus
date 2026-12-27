"""Taken from Stock (decision 0182): by the household's choice, food by food, food put out is taken off a Stock item as the entry's own Stock out, in exact units only."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from decimal import Decimal

from dashboard.core import daily, dates, db, naming, units_custom
from dashboard.core.schema import target_table
from dashboard.core.units import unit_for

OFF, READY, REFUSED = "off", "ready", "refused"

# Units that convert exactly, by kind, as how many of the kind's smallest unit one of them is. Nothing else is ever
# converted by itself: a scoop, a cup or a pouch is not a weight, and a bag's weight is not known (decision 0182), until
# the household says so in My own conversions (units_custom, decision 0383).
_EXACT = {
    "g": ("mass", 1), "gram": ("mass", 1), "grams": ("mass", 1),
    "kg": ("mass", 1000), "kgs": ("mass", 1000), "kilo": ("mass", 1000), "kilos": ("mass", 1000),
    "kilogram": ("mass", 1000), "kilograms": ("mass", 1000),
    "ml": ("volume", 1), "millilitre": ("volume", 1), "millilitres": ("volume", 1),
    "milliliter": ("volume", 1), "milliliters": ("volume", 1),
    "l": ("volume", 1000), "litre": ("volume", 1000), "litres": ("volume", 1000),
    "liter": ("volume", 1000), "liters": ("volume", 1000),
}
_PLACES = Decimal("0.000001")  # Stock keeps amounts to 6 decimal places

FILLED_IN = ("is filled in by the program when you choose to take food put out off a Stock item. It can't be typed "
             "or sent.")
OWNED = ("was taken off Stock for food put out. Change or delete that feeding instead, and this Stock out follows "
         "it. Its notes can still change.")
OWNED_RESTORE = ("can't be done here: this Stock out was taken for food put out. Restore that feeding instead, and "
                 "this comes back with it.")
NOTHING_TO_UNDO = "That was already put back, or the feeding changed since. Nothing was changed."
CHOSEN_TWICE = "already has a Stock item chosen. Change that one instead, so each food comes from one item."


class NothingToUndo(Exception):
    """The Undo of a take was pressed again, or the entry changed since."""


@dataclass
class Plan:
    """What saving an entry would take off Stock, worked out before anything is saved."""
    state: str = OFF
    words: str = ""
    item: int | None = None
    item_name: str = ""
    amount: Decimal | None = None   # in the Stock item's unit
    unit: str = ""                  # the Stock item's unit
    shown: str = ""                 # the entry's own amount, as typed: "120 g"
    day: str | None = None
    note: str = ""
    values: dict = field(default_factory=dict)

    @property
    def taken(self) -> str:
        """"0.12 kg", the amount taken off the Stock item in its own unit."""
        return amount_text(self.amount, self.unit) if self.amount is not None else ""


def amount_text(amount, unit) -> str:
    """"0.12 kg", "1 pouch", "11 pouches": an amount with its unit, singular only for exactly 1."""
    return f"{naming.plain_number(amount)} {unit_for(amount, (unit or '').strip())}".strip()


def _word(unit) -> str:
    return " ".join(str(unit or "").strip().lower().split())


def factor(from_unit, to_unit) -> Decimal | None:
    """How many of `to_unit` one `from_unit` is, when that is exact: the same unit (one or more: "pouch" and
    "pouches"), or grams and kg, or ml and litres. None for anything else; it is never guessed."""
    a, b = _word(from_unit), _word(to_unit)
    if not a or not b:
        return None
    if a in _EXACT or b in _EXACT:
        if a in _EXACT and b in _EXACT and _EXACT[a][0] == _EXACT[b][0]:
            return Decimal(_EXACT[a][1]) / Decimal(_EXACT[b][1])
        return None
    if a == b or a + "s" == b or b + "s" == a or a + "es" == b or b + "es" == a:
        return Decimal(1)
    return None


@dataclass
class Parts:
    rule: dict
    moves: object     # the Stock out list (stock.movements)
    choices: object   # the household's choices (Food taken from Stock)
    items: object     # Stock items


def parts(store, info) -> Parts | None:
    """The tables a `takes_from` entry uses, or None when it declares none or Stock is off."""
    rule = info.table.takes_from
    if not rule:
        return None
    moves = store.registry.get(target_table(info.module.name, info.table.columns[rule["link"]]))
    choices = store.registry.get(f"{info.module.name}__{rule['choices']}")
    if moves is None or choices is None:
        return None
    items = store.registry.get(target_table(choices.module.name, choices.table.columns[rule["choice_item"]]))
    return Parts(rule, moves, choices, items) if items is not None else None


def owners(store, info):
    """Every (entry table, its rule) whose entries take from `info` (the Stock out list)."""
    for other in store.registry.values():
        rule = other.table.takes_from
        if rule and target_table(other.module.name, other.table.columns[rule["link"]]) == info.name:
            yield other, rule


def owner_of(store, info, record_id: int):
    """(entry table, entry id) of the live entry whose own Stock out this is, or None."""
    for other, rule in owners(store, info):
        found = store.conn.execute(f"SELECT id FROM {other.name} WHERE {rule['link']} = ? AND deleted_at IS NULL",
                                   (record_id,)).fetchone()
        if found is not None:
            return other, found[0]
    return None


def ever_owned(store, info, record_id: int) -> bool:
    """True if this Stock out was ever taken for an entry (it is then restored only with that entry)."""
    for other, rule in owners(store, info):
        if store.conn.execute("SELECT 1 FROM core__audit WHERE table_name = ? AND action = 'update' AND "
                              "json_extract(after, ?) = ? LIMIT 1",
                              (other.name, f"$.{rule['link']}", record_id)).fetchone():
            return True
    return False


def chosen(store, found: Parts, food) -> list[int]:
    """The live Stock items the household chose for this food (same words, capital letters aside)."""
    if not isinstance(food, str) or not food.strip():
        return []
    rule = found.rule
    ids = [r[0] for r in store.conn.execute(
        f"SELECT {rule['choice_item']} FROM {found.choices.name} WHERE deleted_at IS NULL "
        f"AND {rule['choice_item']} IS NOT NULL AND lower(trim({rule['choice_food']})) = lower(trim(?)) ORDER BY id",
        (food,))]
    live = []
    for item in ids:
        row = store.conn.execute(f"SELECT deleted_at FROM {found.items.name} WHERE id = ?", (item,)).fetchone()
        if row is not None and not row["deleted_at"] and item not in live:
            live.append(item)
    return live


def check_choice(store, info, values: dict, record_id: int | None) -> None:
    """A food is chosen for one Stock item only: a second choice with the same words is refused."""
    from dashboard.core.records import ValidationError
    for entries in store.registry.values():
        rule = entries.table.takes_from
        if not rule or f"{entries.module.name}__{rule['choices']}" != info.name:
            continue
        food = values.get(rule["choice_food"])
        if isinstance(food, str) and food.strip() and store.conn.execute(
                f"SELECT 1 FROM {info.name} WHERE deleted_at IS NULL AND id != ? AND "
                f"lower(trim({rule['choice_food']})) = lower(trim(?)) LIMIT 1", (record_id or 0, food)).fetchone():
            raise ValidationError({rule["choice_food"]: CHOSEN_TWICE})


def _unit_column(items) -> str | None:
    rule = items.table.unit_change
    if rule:
        return rule["unit"]
    return "unit" if "unit" in items.table.columns else None


def _day_text(store, day: str | None) -> str:
    return dates.show(day, dates.household_style(store.conn)) if day else "that day"


def _refused_words(problems: dict, plan: Plan, store) -> str:
    text = " ".join(str(v) for v in problems.values())
    name = plan.item_name
    if "by that day" in text or "on that day" in text:
        return (f"Not taken from Stock: no batch of {name} had stock on {_day_text(store, plan.day)}, so nothing "
                f"can be taken for that day. Check the day, or record the earlier Stock in first.")
    if "none of this item is recorded" in text:
        return f"Not taken from Stock: none of {name} is recorded in Stock yet. Record what you have first."
    if "more than" in text:
        return (f"Not taken from Stock: {plan.taken} is more than Stock says is left of {name}. Count it in Stock "
                f"first.")
    return f"Not taken from Stock: {name} {text}"


def plan(store, info, whole: dict, check: bool = True) -> Plan:
    """What saving this entry (`whole`: its values as they would be saved) would take off Stock.

    OFF: no Stock item is chosen for its food, or no amount is written; nothing is asked or taken. REFUSED: one is
    chosen, but the units are not the same or exactly convertible, or (with `check`) Stock could not take it on that
    day; `words` says why. READY: `values` is the Stock out to save, `words` the question to ask."""
    found = parts(store, info)
    if found is None:
        return Plan()
    rule = found.rule
    items = chosen(store, found, whole.get(rule["food"]))
    amount = whole.get(rule["amount"])
    if not items or amount in (None, ""):
        return Plan()
    item = store.conn.execute(f"SELECT * FROM {found.items.name} WHERE id = ?", (items[0],)).fetchone()
    unit_column = _unit_column(found.items)
    item_unit = (item[unit_column] if unit_column else None) or ""
    name = naming.record_name(store.conn, store.registry, found.items, item)
    unit = whole.get(rule["unit"]) or ""
    entry = (info.table.daily.get("entry") or ["entry"])[0]
    result = Plan(item=item["id"], item_name=name, unit=item_unit.strip(),
                  shown=amount_text(amount, unit))
    when = whole.get(rule["when"])
    result.day = daily.local_day(when, daily.household_zone(store.conn)) if when else None
    if len(items) > 1:
        result.state, result.words = REFUSED, f"Not taken from Stock: more than one Stock item is chosen for this food."
        return result
    exactly = factor(unit, item_unit)
    times = exactly if exactly is not None else units_custom.load(store.conn).factor(
        unit, item_unit, (found.items.name, item["id"]))
    if times is None:
        result.state = REFUSED
        result.words = (f"Not taken from Stock: this {entry} is in {unit or 'no unit'} and {name} counts in "
                        f"{item_unit or 'no unit'}. These can't be converted exactly, so nothing is guessed. Record a "
                        f"Stock out yourself if you want to, or choose the same unit. Or say what one is in "
                        f"Settings, My own conversions.")
        return result
    exact = Decimal(str(amount)) * times
    result.amount = exact.quantize(_PLACES)
    # Grams and kg must come out exactly; an ounce or a household's own scoop is taken to 6 decimal places (0383).
    if (exactly is not None and result.amount != exact) or result.amount <= 0:
        result.state, result.words = REFUSED, f"Not taken from Stock: {result.shown} is too small to take off exactly."
        return result
    adjusts = found.moves.table.adjusts
    per = info.table.daily.get("per")
    subject = None
    if per and whole.get(per) not in (None, ""):
        target = store.registry.get(target_table(info.module.name, info.table.columns[per]))
        row = store.conn.execute(f"SELECT * FROM {target.name} WHERE id = ?", (whole[per],)).fetchone() \
            if target is not None else None
        subject = naming.record_name(store.conn, store.registry, target, row) if row is not None else None
    result.note = f"{info.table.daily['what']}{f' for {subject}' if subject else ''} ({result.shown})"
    result.values = {adjusts["belongs_to"]: item["id"], adjusts["direction"]: rule["reason"],
                     adjusts["amount"]: float(result.amount)}
    if adjusts.get("dated_by") and result.day:
        result.values[adjusts["dated_by"]] = result.day
    if "notes" in found.moves.table.columns:
        result.values["notes"] = result.note
    converted = f" ({result.shown} is {result.taken})" if times != 1 else ""
    result.words = (f"Take {result.taken} off {name} in Stock?{converted} Food put out is not food eaten: what is "
                    f"left in the bowl is taken off too.")
    result.state = READY
    if check:
        problems = store.check_create([(found.moves.name, result.values)], "person")
        if problems:
            result.state, result.words = REFUSED, _refused_words(problems.get(0, {}), result, store)
    return result


def live_out(store, info, row: dict) -> dict | None:
    """The entry's own Stock out, while it is there."""
    found = parts(store, info)
    if found is None or row.get(found.rule["link"]) in (None, ""):
        return None
    move = store.conn.execute(f"SELECT * FROM {found.moves.name} WHERE id = ?",
                              (row[found.rule["link"]],)).fetchone()
    return dict(move) if move is not None and not move["deleted_at"] else None


def _words_line(store, info, entry_id: int, link: str, before, after, words: str, actor: str, op: str | None = None):
    """One history line on the entry, in plain words, for a take or a giving back."""
    extra = {"_words": words}
    if op:
        extra["operation"] = op
    store._audit(actor, "update", info, entry_id, {link: before}, dict({link: after}, **extra))


def take(store, info, entry_id: int, op: str, actor: str = "person") -> Plan:
    """Take the entry's amount off its chosen Stock item, inside the caller's transaction. Raises ValidationError
    (and the caller rolls everything back) when Stock can't take it."""
    from dashboard.core.records import ValidationError
    found = parts(store, info)
    entry = store._row(info, entry_id)
    result = plan(store, info, entry, check=False)
    if found is None or result.state != READY:
        raise ValidationError({"_stock": result.words or "Nothing can be taken from Stock for this entry."})
    link = found.rule["link"]
    store.taking_stock = True
    try:
        try:
            move = store._create(found.moves, result.values, actor)
        except ValidationError as error:
            raise ValidationError({"_stock": _refused_words(error.problems, result, store)}) from error
        store.conn.execute(f"UPDATE {info.name} SET {link} = ?, updated_at = ? WHERE id = ?",
                           (move, store.clock(), entry_id))
        verb = info.table.daily.get("verb", "put out")
        _words_line(store, info, entry_id, link, None, move,
                    f"took {result.taken} off {result.item_name} in Stock ({result.shown} {verb})", actor, op)
    finally:
        store.taking_stock = False
    return result


def give_back(store, info, entry_id: int, actor: str = "person", why: str = "") -> str | None:
    """Put the entry's own Stock out back (delete it), inside the caller's transaction; return the words said."""
    found = parts(store, info)
    entry = store._row(info, entry_id)
    move = live_out(store, info, entry)
    if found is None or move is None:
        return None
    adjusts = found.moves.table.adjusts
    item = store.conn.execute(f"SELECT * FROM {found.items.name} WHERE id = ?", (move[adjusts["belongs_to"]],)).fetchone()
    name = naming.record_name(store.conn, store.registry, found.items, item) if item is not None else "the Stock item"
    amount = amount_text(move[adjusts["amount"]], move.get("unit"))
    store.taking_stock = True
    try:  # the link is cleared first, so the Stock out comes back only with its entry, never on its own
        store.conn.execute(f"UPDATE {info.name} SET {found.rule['link']} = NULL, updated_at = ? WHERE id = ?",
                           (store.clock(), entry_id))
        store._delete(found.moves, move["id"], actor, set(), f"{found.moves.name}:{move['id']}")
        words = f"put {amount} back in {name} in Stock{why}"
        _words_line(store, info, entry_id, found.rule["link"], move["id"], None, words, actor)
    finally:
        store.taking_stock = False
    return words


def follow(store, info, entry_id: int, current: dict, changed: dict, actor: str) -> None:
    """After an entry is changed (inside its transaction): its own Stock out follows the new amount and day, or is
    put back when its food, unit or amount no longer allows it (decision 0182). Exactly once, in the same save."""
    from dashboard.core.records import ValidationError
    found = parts(store, info)
    if found is None or store.taking_stock:
        return
    rule = found.rule
    who = info.table.daily.get("per")  # a feeding moved to another pet changes the words on its Stock out
    if not any(k in changed for k in (rule["food"], rule["amount"], rule["unit"], rule["when"], who)):
        return
    move = live_out(store, info, current)
    if move is None:
        return
    entry = store._row(info, entry_id)
    now = plan(store, info, entry, check=False)
    adjusts = found.moves.table.adjusts
    if now.state != READY or now.item != move[adjusts["belongs_to"]]:
        give_back(store, info, entry_id, actor, why=": no longer taken for this feeding")
        return
    values = {adjusts["amount"]: float(now.amount)}
    if adjusts.get("dated_by") and now.day:
        values[adjusts["dated_by"]] = now.day
    if "notes" in found.moves.table.columns and move.get("notes") == plan(store, info, current, check=False).note:
        values["notes"] = now.note
    before = amount_text(move[adjusts["amount"]], move.get("unit"))
    store.taking_stock = True
    try:
        changes = store._update(found.moves, move["id"], values, actor)
    except ValidationError as error:
        raise ValidationError({"_stock": "Stock can't follow this change. " + _refused_words(error.problems, now, store)
                               .replace("Not taken from Stock: ", "")}) from error
    finally:
        store.taking_stock = False
    if changes and any(k != "notes" for k in changes):
        _words_line(store, info, entry_id, rule["link"], move["id"], move["id"],
                    f"changed what is taken off {now.item_name} in Stock from {before} to {now.taken}", actor)


def guard_change(store, info, record_id: int, changed: dict) -> None:
    """A Stock out taken for an entry changes only through that entry; its notes may still change."""
    from dashboard.core.records import ValidationError
    if store.taking_stock or not info.table.adjusts:
        return
    moving = [k for k in changed if k not in ("notes",)]
    if moving and owner_of(store, info, record_id) is not None:
        raise ValidationError({moving[0]: OWNED})


def guard_delete(store, info, record_id: int, direct: bool) -> None:
    from dashboard.core.records import ValidationError
    if direct and not store.taking_stock and info.table.adjusts and owner_of(store, info, record_id) is not None:
        raise ValidationError({"delete": OWNED.replace(" Its notes can still change.", "")})


def delete_owned(store, info, row: dict, actor: str, seen: set, root: str) -> None:
    """Deleting an entry deletes its own Stock out with it (so the amount goes back), tagged with the same root,
    so restoring the entry brings the Stock out back and takes the amount again."""
    found = parts(store, info)
    move = live_out(store, info, row) if found is not None else None
    if move is None:
        return
    store.taking_stock = True
    try:
        store._delete(found.moves, move["id"], actor, seen, root)
    finally:
        store.taking_stock = False


def operation_entry(store, info, entry_id: int, op: str) -> int | None:
    """The Stock out a take with this one-use number made for this entry, or None."""
    found = parts(store, info)
    if found is None:
        return None
    row = store.conn.execute("SELECT after FROM core__audit WHERE table_name = ? AND record_id = ? AND action = 'update' "
                             "AND json_extract(after, '$.operation') = ? ORDER BY id DESC LIMIT 1",
                             (info.name, entry_id, op)).fetchone()
    return json.loads(row["after"]).get(found.rule["link"]) if row is not None else None


def op_used(store, info, op: str) -> int | None:
    """The entry a take with this one-use number was saved for, so a second press of the same Save does nothing."""
    row = store.conn.execute("SELECT record_id FROM core__audit WHERE table_name = ? AND action = 'update' "
                             "AND json_extract(after, '$.operation') = ? LIMIT 1", (info.name, op)).fetchone()
    return row[0] if row is not None else None


def save(store, info, entry_id: int | None, values: dict, answer: str, op: str, actor: str = "person",
         seen: dict | None = None) -> tuple[int, bool]:
    """Save an entry with the person's answer about Stock, all in one transaction: "take" takes the amount off the
    chosen Stock item (once per one-use number `op`), "skip" saves without taking (and puts back an earlier take).
    Returns (entry id, saved now); a second press of the same Save returns the first entry and saves nothing."""
    with db.transaction(store.conn):
        if answer == "take":
            earlier = op_used(store, info, op)
            if earlier is not None:
                return earlier, False
        if entry_id is None:
            entry_id = store._create(info, values, actor)
        else:
            if seen is not None and store._row(info, entry_id) != seen:  # before anything is put back (decision 0404)
                from dashboard.core.records import RecordChanged
                raise RecordChanged("This record was changed a moment ago. Nothing was saved.")
            if answer == "skip":
                give_back(store, info, entry_id, actor, why=": you chose not to take it for this feeding")
            store._update(info, entry_id, values, actor)
        if answer == "take" and live_out(store, info, store._row(info, entry_id)) is None:
            take(store, info, entry_id, op, actor)
        return entry_id, True


def undo(store, info, entry_id: int, op: str, actor: str = "person") -> str:
    """Undo one take: put its amount back in Stock. A second press, or one after the entry changed, does nothing."""
    with db.transaction(store.conn):
        move = operation_entry(store, info, entry_id, op)
        entry = store._row(info, entry_id, include_deleted=True)  # a feeding deleted since has nothing left to put back
        out = live_out(store, info, entry)
        if move is None or out is None or out["id"] != move:
            raise NothingToUndo(NOTHING_TO_UNDO)
        return give_back(store, info, entry_id, actor, why=" (Undo)")


def latest_words(store, info, entry_id: int) -> str | None:
    """The newest plain-words Stock line in an entry's history, for the notice after a save."""
    row = store.conn.execute("SELECT after FROM core__audit WHERE table_name = ? AND record_id = ? AND action = 'update' "
                             "AND json_extract(after, '$._words') IS NOT NULL ORDER BY id DESC LIMIT 1",
                             (info.name, entry_id)).fetchone()
    return json.loads(row["after"])["_words"] if row is not None else None


def left_words(store, info, entry_id: int) -> str:
    """"(2.28 kg left)" for the entry's chosen Stock item, as Stock says now."""
    found = parts(store, info)
    if found is None:
        return ""
    entry = store._row(info, entry_id, include_deleted=True)
    move = store.conn.execute(f"SELECT * FROM {found.moves.name} WHERE id = ?",
                              (entry.get(found.rule["link"]),)).fetchone() if entry.get(found.rule["link"]) else None
    if move is None:
        return ""
    item = store.conn.execute(f"SELECT * FROM {found.items.name} WHERE id = ?",
                              (move[found.moves.table.adjusts["belongs_to"]],)).fetchone()
    unit = _unit_column(found.items)
    if item is None or "quantity" not in item.keys() or item["quantity"] is None:
        return ""
    return amount_text(item["quantity"], item[unit] if unit else "") + " left"
