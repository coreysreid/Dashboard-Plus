"""The Shopping list (decision 0177): the household's own list for the next shop, filled from Stock minimums, ticked in the shop and brought in through Review.

The list is a plan. Nothing here changes a Stock amount: ticking, changing, removing and filling only change the
list. "We're home: bring these in" turns the ticked lines into one receipt-style batch on Review (decisions 0105
and 0170), so Stock rises only when the household accepts it there, with Undo (decision 0164). An amount is always
in the item's own unit and is never converted. No price is kept. The list stays on this computer.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from dashboard.core import db, fraud_guard, proposals, receipt_intake as intake, receipts
from dashboard.core.naming import plain_number
from dashboard.core.records import Records
from dashboard.errors import PlainError, with_label

MAX_WORDS = 80  # one line's words
MAX_LINES = 200  # lines on the list at once: a long weekly shop is well under this
MAX_AMOUNT = Decimal("100000")


@dataclass
class Line:
    """One line on the list, with its Stock item as it is now (if it has one)."""
    id: int
    words: str  # the item's name now, or the household's own words
    amount: str | None  # in `unit`, as text
    unit: str | None  # the unit the amount was written in
    picked: bool
    item: int | None = None  # the Stock item's id, while it is still there
    category: str = ""  # the item's category label, for grouping; "" for a line in the household's own words
    have: str | None = None  # the item's amount on hand now, in its own unit
    keep: str | None = None  # the item's Keep at least now
    item_unit: str | None = None  # the item's own unit now
    short: str | None = None  # how much would reach Keep at least now, if it is below
    gone: bool = False  # the line was for a Stock item that has since been deleted

    @property
    def unit_changed(self) -> bool:
        """The item's unit changed since the amount was written (decision 0163): the amount needs another look."""
        return self.item is not None and self.amount is not None and (self.unit or "") != (self.item_unit or "")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _number(value) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        return None
    return number if number.is_finite() else None


def amount(text: str) -> str | None:
    """A typed amount as stored text ("1.5"), or None for a blank. A PlainError for anything else."""
    text = (text or "").strip()
    if not text:
        return None
    number = _number(text.replace(",", ".")[:20])
    if number is None or number <= 0 or number > MAX_AMOUNT:
        raise PlainError("Type the amount as a number above 0, like 4 or 1.5, or leave it blank.")
    return plain_number(number)


def tables(registry: dict):
    """(Stock in and out, Stock items, the running-low rule) for the household's switched-on lists, or Nones."""
    movements, owner = intake.tables(registry)
    if owner is None:
        return None, None, None
    rule = owner.table.watch.get("running_low")
    return movements, owner, rule


def _items(conn: sqlite3.Connection, owner, rule) -> dict[int, dict]:
    """Every Stock item still there: {id: {"name", "unit", "have", "keep", "category"}}."""
    columns = owner.table.columns
    unit = "unit" if "unit" in columns else "NULL"
    have = rule["quantity"] if rule else "NULL"
    keep = rule["minimum"] if rule else "NULL"
    category = "category" if "category" in columns and columns["category"].choices else "NULL"
    kind = next((c for c in columns.values() if c.used_when and not c.unseen), None)  # the finer food category in use (0406)
    finer = kind.name if kind is not None and category != "NULL" else "NULL"
    labels = {c.key: c.label for c in columns["category"].choices} if category != "NULL" else {}
    kinds = {c.key: c.label for c in kind.choices} if kind is not None else {}
    found = {}
    for r in conn.execute(f"SELECT id, name, {unit} AS unit, {have} AS have, {keep} AS keep, {category} AS category, {finer} AS finer "
                          f"FROM {owner.name} WHERE deleted_at IS NULL AND name IS NOT NULL"):
        found[r["id"]] = {"name": r["name"], "unit": r["unit"] or None, "have": _number(r["have"]) or Decimal(0),
                          "keep": _number(r["keep"]), "category": (kinds.get(r["finer"]) if r["category"] == "pantry" else None)
                          or labels.get(r["category"], r["category"] or "")}
    return found


def shortfall(item: dict) -> Decimal | None:
    """How much would bring an item up to its Keep at least, in its own unit, or None if it is not below it."""
    keep = item["keep"]
    if keep is None or keep <= 0 or item["have"] >= keep:
        return None
    return keep - item["have"]


def _open_rows(conn: sqlite3.Connection):
    return conn.execute("SELECT * FROM core__shopping_lines WHERE removed_at IS NULL AND sent_batch IS NULL "
                        "ORDER BY id").fetchall()


def lines(store: Records) -> list[Line]:
    """The lines on the list now: Stock items grouped by category then name, the household's own words last."""
    _movements, owner, rule = tables(store.registry)
    items = _items(store.conn, owner, rule) if owner is not None else {}
    found = []
    for r in _open_rows(store.conn):
        line = Line(r["id"], r["words"], r["amount"], r["unit"], bool(r["picked"]))
        if r["item_id"] is not None:
            item = items.get(r["item_id"])
            if item is None:
                line.gone = True
            else:
                short = shortfall(item)
                line.item, line.words, line.category = r["item_id"], item["name"], item["category"]
                line.have, line.item_unit = plain_number(item["have"]), item["unit"]
                line.keep = plain_number(item["keep"]) if item["keep"] is not None else None
                line.short = plain_number(short) if short is not None else None
        found.append(line)
    return sorted(found, key=lambda l: (l.item is None, l.category.lower(), l.words.lower(), l.id))


def _on_list(conn: sqlite3.Connection) -> set[int]:
    return {r["item_id"] for r in _open_rows(conn) if r["item_id"] is not None}


def _insert(conn, item_id, words, amount_text, unit) -> int:
    now = _now()
    return conn.execute("INSERT INTO main.core__shopping_lines (item_id, words, amount, unit, created_at, updated_at) "
                        "VALUES (?, ?, ?, ?, ?, ?)", (item_id, words[:MAX_WORDS], amount_text, unit, now, now)).lastrowid


def _room(conn: sqlite3.Connection, more: int = 1) -> None:
    if len(_open_rows(conn)) + more > MAX_LINES:
        raise PlainError(f"The list has {MAX_LINES} lines already. Bring some in or remove some first.")


def fill_from_minimums(store: Records) -> tuple[list[str], int]:
    """Add every Stock item below its Keep at least that is not on the list yet, with the amount that reaches it.

    Returns (the names added, how many low items were already on the list). The amount is in the item's own unit:
    2 tins on hand and Keep at least 6 gives 4 tins; 0.5 kg against 2 kg gives 1.5 kg. Nothing is rounded to packs."""
    _movements, owner, rule = tables(store.registry)
    if owner is None or rule is None:
        return [], 0
    items = _items(store.conn, owner, rule)
    on_list = _on_list(store.conn)
    low = sorted(((i, item) for i, item in items.items() if shortfall(item) is not None),
                 key=lambda pair: (pair[1]["category"].lower(), pair[1]["name"].lower()))
    new = [(i, item) for i, item in low if i not in on_list]
    added = []
    with db.transaction(store.conn):
        _room(store.conn, len(new))
        for i, item in new:
            _insert(store.conn, i, item["name"], plain_number(shortfall(item)), item["unit"])
            added.append(item["name"])
    return added, len(low) - len(new)


def _matches(items: dict[int, dict], words: str) -> list[int]:
    """The Stock items whose name is these words (as Bring in a receipt matches, decision 0170)."""
    key = intake._key(words)
    return [i for i, item in items.items() if intake._key(item["name"]) == key] if key else []


def clean(words: str) -> str:
    """The words of a line as they may be kept: hidden characters gone, spaces tidied. A PlainError if not allowed."""
    words = " ".join(proposals.HIDDEN_CHARACTERS.sub(" ", words or "").split())
    if not words:
        raise PlainError("Type what you need, like “Tinned tomatoes” or “Birthday candles”.")
    if len(words) > MAX_WORDS:
        raise PlainError(f"Shorten it to {MAX_WORDS} characters or fewer.")
    if fraud_guard.in_any_text(words):
        raise PlainError("That looks like it holds a card, account or ID number. Write only what you need to buy.")
    return words


def add(store: Records, words: str, amount_text: str = "", item_id: int | None = None) -> tuple[int, str]:
    """Put one line on the list: a Stock item (chosen, or named exactly) or the household's own words.

    Returns (the new line's id, its name). An item already on the list is refused, never added twice; so are the
    same words twice. An item's amount is in its own unit; with no amount typed, the amount that reaches its Keep at
    least is filled in when it is below it."""
    _movements, owner, rule = tables(store.registry)
    items = _items(store.conn, owner, rule) if owner is not None else {}
    typed = amount(amount_text)
    if item_id is None:
        words = clean(words)
        exact = _matches(items, words)
        item_id = exact[0] if len(exact) == 1 else None
    elif item_id not in items:
        raise PlainError("That Stock item is not there any more. Choose another one.")
    with db.transaction(store.conn):
        _room(store.conn)
        if item_id is not None:
            item = items[item_id]
            if item_id in _on_list(store.conn):
                raise PlainError(f"{item['name']} is already on the list. Change its amount there instead.")
            short = shortfall(item)
            filled = typed if typed is not None else (plain_number(short) if short is not None else None)
            return _insert(store.conn, item_id, item["name"], filled, item["unit"]), item["name"]
        same = intake._key(words)
        if any(r["item_id"] is None and intake._key(r["words"]) == same for r in _open_rows(store.conn)):
            raise PlainError(f"“{words}” is already on the list.")
        return _insert(store.conn, None, words, typed, None), words


def _open_line(conn: sqlite3.Connection, line_id: int):
    row = conn.execute("SELECT * FROM core__shopping_lines WHERE id = ? AND sent_batch IS NULL", (line_id,)).fetchone()
    if row is None:
        raise PlainError("That line is not on the list any more.")
    return row


def change_amount(store: Records, line_id: int, amount_text: str) -> None:
    """Change a line's amount. A Stock item's amount is then in the item's own unit as it is now."""
    row = _open_line(store.conn, line_id)
    typed = amount(amount_text)
    unit = row["unit"]
    if row["item_id"] is not None:
        _movements, owner, rule = tables(store.registry)
        item = _items(store.conn, owner, rule).get(row["item_id"]) if owner is not None else None
        unit = item["unit"] if item else unit
    with db.transaction(store.conn):
        store.conn.execute("UPDATE main.core__shopping_lines SET amount = ?, unit = ?, updated_at = ? WHERE id = ?",
                           (typed, unit, _now(), line_id))


def tick(conn: sqlite3.Connection, line_id: int, picked: bool) -> None:
    """Tick a line as picked up in the shop, or untick it. Only the list changes."""
    _open_line(conn, line_id)
    with db.transaction(conn):
        conn.execute("UPDATE main.core__shopping_lines SET picked = ?, updated_at = ? WHERE id = ?",
                     (1 if picked else 0, _now(), line_id))


def remove(conn: sqlite3.Connection, line_id: int) -> str:
    """Take a line off the list (it can be put back). Returns its words. Keep at least is not changed."""
    row = _open_line(conn, line_id)
    with db.transaction(conn):
        conn.execute("UPDATE main.core__shopping_lines SET removed_at = ?, updated_at = ? WHERE id = ? "
                     "AND removed_at IS NULL", (_now(), _now(), line_id))
    return row["words"]


def put_back(conn: sqlite3.Connection, line_id: int) -> None:
    """Put a removed line back, unless the same Stock item is on the list again already."""
    row = _open_line(conn, line_id)
    if row["removed_at"] is None:
        return
    if row["item_id"] is not None and row["item_id"] in _on_list(conn):
        raise PlainError(f"{row['words']} is on the list again already.")
    with db.transaction(conn):
        conn.execute("UPDATE main.core__shopping_lines SET removed_at = NULL, updated_at = ? WHERE id = ?",
                     (_now(), line_id))


def clear_picked(conn: sqlite3.Connection) -> int:
    """Take every ticked line off the list without bringing it in (it can be added again). Returns how many."""
    with db.transaction(conn):
        return conn.execute("UPDATE main.core__shopping_lines SET removed_at = ?, updated_at = ? WHERE picked = 1 AND "
                            "removed_at IS NULL AND sent_batch IS NULL", (_now(), _now())).rowcount


# ----- We're home: bring these in ---------------------------------------------------------------------------

@dataclass
class Coming:
    """One ticked line on its way to Review: what it will add, or why it waits for a choice there."""
    line: Line
    item: int | None  # the Stock item it adds to, or None for a line chosen on Review
    problem: str | None = None


def _plan(store: Records, ticked: list[Line]) -> list[Coming]:
    _movements, owner, rule = tables(store.registry)
    items = _items(store.conn, owner, rule) if owner is not None else {}
    found = []
    for line in ticked:
        if line.item is not None:
            problem = None
            if line.amount is None:
                problem = f"Type how much {line.words} came home, on the list, before bringing it in."
            elif line.unit_changed:
                problem = (f"{line.words} is now counted in {line.item_unit or 'no unit'}. Change its amount on the "
                           f"list first: nothing is worked out for you.")
            found.append(Coming(line, line.item, problem))
            continue
        # A line in the household's own words is matched by exact name only (decision 0170), and only for an item
        # counted in its own units (tins, packs): "2" is never taken for 2 kg or 2 litres. Others wait on Review.
        exact = [] if line.gone or line.amount is None else _matches(items, line.words)
        fits = len(exact) == 1 and not line.unit and not intake._measure_unit(items[exact[0]]["unit"])
        found.append(Coming(line, exact[0] if fits else None))
    return found


def coming_home(store: Records) -> list[Coming]:
    """The ticked lines and what each will become on Review. Nothing is saved."""
    return _plan(store, [l for l in lines(store) if l.picked])


def entries(store: Records, coming: list[Coming], day: str) -> tuple[list[dict], dict[int, str]]:
    """The Review entries for these lines (as Bring in a receipt builds them) and a problem per line id."""
    movements, _owner, _rule = tables(store.registry)
    problems = {c.line.id: c.problem for c in coming if c.problem}
    if movements is None:
        return [], {0: "Stock is switched off, so there is nowhere for the shopping to go. Switch it on in Settings."}
    rule, when = movements.table.adjusts, receipts.date_column(movements)
    found = []
    for number, c in enumerate(coming, start=1):
        unit = c.line.item_unit if c.item is not None and c.line.item is not None else c.line.unit
        shown = c.line.words + (f", {c.line.amount}{' ' + unit if unit else ''}" if c.line.amount else "")
        source = {"line": shown[:proposals.MAX_SOURCE_LINE]}
        if c.item is not None:
            values = {rule["belongs_to"]: c.item, rule["direction"]: rule["adds"][0], rule["amount"]: c.line.amount}
            if when:
                values[when] = day
            found.append({"kind": "record", "table": movements.name, "values": values, "source": source,
                          "number": number, "line_id": c.line.id})
        else:
            hints = {"receipt_date": day}
            if c.line.amount:
                hints["quantity_hint"] = c.line.amount
                if c.line.unit:
                    hints["unit_hint"] = c.line.unit[:proposals.MAX_UNIT_HINT]
            found.append({"kind": "line", "table": movements.name, "values": hints, "source": source,
                          "number": number, "line_id": c.line.id})
    if not problems and found:
        positions, dry = intake._records(found)
        wrong = store.check_create(dry, "person", starting_amounts=True, resolve=proposals._resolve_refs)
        for position, fields in wrong.items():
            entry = found[positions[position]]
            problems[entry["line_id"]] = " ".join(
                f"{message[:1].upper()}{message[1:]}" if field.startswith("_")
                else with_label(field.replace("_", " ").capitalize(), message) for field, message in fields.items())
    return found, problems


def send(store: Records, found: list[dict], receipt: dict) -> int:
    """Put the lines on Review as one batch and take them off the list, in one go. Returns the batch's id.

    A second press, a refresh or another window sending the same lines finds them gone and sends nothing."""
    ids = [e["line_id"] for e in found]

    def taken(batch_id: int) -> None:
        marks = ",".join("?" * len(ids))
        moved = store.conn.execute(
            f"UPDATE main.core__shopping_lines SET sent_batch = ?, updated_at = ? WHERE id IN ({marks}) AND picked = 1 "
            f"AND sent_batch IS NULL AND removed_at IS NULL", (batch_id, _now(), *ids)).rowcount
        if moved != len(ids):
            raise PlainError("These lines were already brought in or changed. Check the list again.")

    clean_entries = [{k: v for k, v in e.items() if k != "line_id"} for e in found]
    return proposals.stage_receipt(store.conn, clean_entries, receipt, proposals.SHOPPING_LIST, then=taken)
