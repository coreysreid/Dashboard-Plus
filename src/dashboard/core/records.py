"""Create, change, delete and read records, checking every value and keeping a history."""
from __future__ import annotations

import difflib
import json
import re
import secrets
import sqlite3
from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Callable

from dashboard.core import dates, db, fraud_guard, settings, sync
from dashboard.core.modules import Column, Module, Table
from dashboard.core.schema import join_table_name, table_name, target_table
from dashboard.errors import PlainError

# Who made a change. `user:<uid>` names one person in Who uses Dashboard Plus (decision 0309); until sign-in is
# built nothing writes it, and a "person" line stays as it was: a change made before anyone could sign in.
# `computer:<uuid>` is a change that came from another computer of the household (decision 0381).
ACTOR = re.compile(r"^(person|system|agent:[a-z0-9_-]+|module:[a-z0-9_]+|import:[a-z0-9_.-]+"
                   r"|(user|computer):[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$")
TRUE_WORDS = {"true", "yes", "y", "1", "on"}
FALSE_WORDS = {"false", "no", "n", "0", "off"}
MAX_PAGE = 500
OPERATION = re.compile(r"^[A-Za-z0-9_-]{16,64}$")  # a form's one-use operation number (decision 0091)


class ValidationError(PlainError):
    """Some values could not be saved. `problems` maps a field to what is wrong with it."""

    def __init__(self, problems: dict[str, str]):
        self.problems = problems
        super().__init__(" ".join(f"{field}: {message}" for field, message in problems.items()))


class RecordNotFound(PlainError):
    """The record does not exist (or has been deleted)."""


class ActionNotAvailable(PlainError):
    """A one-step action no longer applies to the record (pressed twice, or from an old page); nothing changed."""


class ActionStale(ActionNotAvailable):
    """The record changed while an action's form was open (or since the operation to undo); nothing changed."""


class RecordChanged(PlainError):
    """Somebody saved this record between the page's own check and this save (decision 0404); nothing changed."""


class NeedsSplit(ValidationError):
    """A Stock out larger than the oldest batch but not than every batch it may use (decision 0370). It is refused
    exactly as before everywhere; the reviewed page reads `parts`, [(batch row, amount)] oldest use-by first."""

    def __init__(self, problems: dict[str, str], parts: list):
        super().__init__(problems)
        self.parts = parts


class CountOutOfDate(ValidationError):
    """A batch changed after its count was reviewed; `current` is the amount it holds now (decision 0070)."""

    def __init__(self, problems: dict[str, str], current: Decimal):
        self.current = current
        super().__init__(problems)


@dataclass
class TableInfo:
    """One real table: its module, its declaration and its database name."""
    module: Module
    table: Table

    @property
    def name(self) -> str:
        return table_name(self.module.name, self.table.name)


def _without_retired(info: TableInfo, row: dict) -> dict:
    """A stored row without its retired columns (decision 0141): only Tidy sensitive details ever reads those."""
    for name in info.table.retired:
        row.pop(name, None)
    return row


def switched_on(modules: list[Module], on: set[str]) -> list[Module]:
    """The modules that are switched on; one whose required module is switched off is off too."""
    kept = [m for m in modules if m.name in on]
    while True:
        names = {m.name for m in kept}
        fewer = [m for m in kept if all(r in names for r in m.requires)]
        if len(fewer) == len(kept):
            return kept
        kept = fewer


def build_registry(modules: list[Module]) -> dict[str, TableInfo]:
    """Map every real table name (e.g. pets__weights) to its declaration."""
    return {table_name(m.name, t.name): TableInfo(m, t) for m in modules for t in m.tables.values()}


def as_household_uses(registry: dict[str, TableInfo], chosen: dict[str, str]) -> dict[str, TableInfo]:
    """`registry` with the columns this household has not chosen to use (`used_when`, decision 0406) marked `unseen`:
    never asked, shown or offered, and what was saved in them is kept. `chosen` is the household's choices by name."""
    found = registry
    for name, info in registry.items():
        unused = {c.name for c in info.table.columns.values() if c.used_when
                  and chosen.get(c.used_when["choice"]) != c.used_when["is"]}
        if unused:
            found = dict(found) if found is registry else found
            found[name] = replace(info, table=replace(info.table, columns={
                n: replace(c, unseen=True) if n in unused else c for n, c in info.table.columns.items()}))
    return found


def resolve_default(column: Column):
    """A column's default value, with "today" and "now" turned into the actual date or time."""
    return resolve_word(column, column.default)


def resolve_word(column: Column, value):
    """"today" and "now" as the date or time on the household's computer; any other value as it is."""
    if column.type == "date" and value == "today":
        return date.today().isoformat()
    if column.type == "datetime" and value == "now":
        return datetime.now().isoformat(timespec="minutes")
    return value


def _plain_number(value) -> str:
    text = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return text or "0"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Records:
    """The only way the program writes records. Every write is checked and recorded in history."""

    def __init__(self, conn: sqlite3.Connection, registry: dict[str, TableInfo],
                 clock: Callable[[], str] = _now):
        self.conn = conn
        self.registry = registry
        # Every list that is on, also one this person may not see (decision 0375): only for the rules about what else a
        # delete, a restore or a change reaches. Nothing from it is ever shown or named.
        self._every = getattr(registry, "every", registry)
        self.clock = clock
        self.moving = False  # True only while a reminder is moved or moved back (decision 0117)
        self.changing_unit = False  # True only while Change unit saves (decision 0163)
        self.receiving = False  # True only while Received on an order saves or is undone (decision 0324)
        self.dry_run = False  # True only while check_create tries entries without keeping them
        self.taking_stock = False  # True only while food put out is taken from, or put back in, Stock (decision 0182)

    # ----- looking things up -------------------------------------------------
    def info(self, name: str) -> TableInfo:
        if name not in self.registry:
            hint = difflib.get_close_matches(name, list(self.registry), n=1)
            raise RecordNotFound(f"There is no table called '{name}'." + (f" Did you mean '{hint[0]}'?" if hint else ""))
        return self.registry[name]

    def _row(self, info: TableInfo, record_id: int, include_deleted: bool = False) -> dict:
        row = db.row_by_id(self.conn, info.name, record_id)
        if row is None or (row["deleted_at"] and not include_deleted):
            raise RecordNotFound(f"That {info.table.title.lower()} record does not exist or has been deleted.")
        result = _without_retired(info, dict(row))
        for column in info.table.columns.values():
            if column.type == "links":
                join = join_table_name(info.module.name, info.table.name, column.name)
                result[column.name] = [r[0] for r in self.conn.execute(
                    f"SELECT to_id FROM {join} WHERE from_id = ? ORDER BY to_id", (record_id,))]
        return result

    def get(self, name: str, record_id: int, include_deleted: bool = False) -> dict:
        """Return one record as a dict, with many-to-many links as lists of ids."""
        return self._row(self.info(name), record_id, include_deleted)

    def count(self, name: str, include_deleted: bool = False) -> int:
        info = self.info(name)
        where = "" if include_deleted else " WHERE deleted_at IS NULL"
        sql = f"SELECT COUNT(*) FROM {info.name}{where}"
        return db.kept_read(self.conn, ("count", sql), lambda: self.conn.execute(sql).fetchone()[0])

    def page(self, name: str, offset: int = 0, limit: int = 50, order_by: str = "id",
             descending: bool = False, include_deleted: bool = False, order=None) -> list[dict]:
        """Return one page of records, for the grid that loads a page at a time. `order` is up to three
        (column, backwards) levels to sort by, as a person sorts a sheet (decision 0380); it replaces `order_by`."""
        info = self.info(name)
        allowed = {"id", "created_at", "updated_at"} | {c.name for c in info.table.columns.values() if c.type != "links"}
        if order is not None:
            from dashboard.core import list_sorting
            for column, _ in order:
                if column not in allowed:
                    raise ValidationError({"order_by": f"cannot sort by '{column}'."})
            sort = list_sorting.order_by(self.registry, info, list(order)[:list_sorting.MAX_LEVELS])
        else:
            if order_by not in allowed:
                raise ValidationError({"order_by": f"cannot sort by '{order_by}'."})
            sort = f"{order_by} {'DESC' if descending else 'ASC'}, id {'DESC' if descending else 'ASC'}"
        limit = max(1, min(int(limit), MAX_PAGE))
        where = "" if include_deleted else " WHERE deleted_at IS NULL"
        rows = db.kept_rows(
            self.conn, f"SELECT * FROM {info.name}{where} ORDER BY {sort} LIMIT ? OFFSET ?",
            (limit, max(0, int(offset))))
        return [_without_retired(info, dict(r)) for r in rows]

    def every(self, name: str) -> list[dict]:
        """Every record of a table that is not deleted, oldest first, read a page at a time, for a page that needs
        them all at once, such as every place's full path (decision 0202: a page of 500 used to be all there was)."""
        info = self.info(name)
        found: list[dict] = []
        last = 0
        while True:  # from where the last page ended, by id: a very long list is not counted over again for each page (0398)
            rows = db.kept_rows(self.conn, f"SELECT * FROM {info.name} WHERE deleted_at IS NULL AND id > ? ORDER BY id "
                                f"LIMIT ?", (last, MAX_PAGE))
            found += [_without_retired(info, dict(r)) for r in rows]
            if len(rows) < MAX_PAGE:
                return found
            last = rows[-1]["id"]

    def after(self, name: str, after_id: int = 0, limit: int = 50) -> list[dict]:
        """Records with an id above `after_id`, oldest first, deleted ones left out (for paging by id)."""
        info = self.info(name)
        limit = max(1, min(int(limit), MAX_PAGE))
        ids = [r[0] for r in self.conn.execute(
            f"SELECT id FROM {info.name} WHERE deleted_at IS NULL AND id > ? ORDER BY id LIMIT ?",
            (max(0, int(after_id)), limit))]
        return [self._row(info, record_id) for record_id in ids]

    def history(self, name: str, record_id: int) -> list[dict]:
        """Every change to one record, oldest first."""
        info = self.info(name)
        rows = self.conn.execute(
            "SELECT at, actor, action, before, after FROM core__audit WHERE table_name = ? AND record_id = ? "
            "ORDER BY id", (info.name, record_id))
        return [{"at": r["at"], "actor": r["actor"], "action": r["action"],
                 "before": json.loads(r["before"]) if r["before"] else None,
                 "after": json.loads(r["after"]) if r["after"] else None} for r in rows]

    # ----- checking values ---------------------------------------------------
    def _clean_value(self, info: TableInfo, column: Column, value):
        """Return the stored form of a value, or raise ValueError with a plain message."""
        kind = column.type
        if isinstance(value, str):
            value = value.strip()
        if value is None or value == "" or value == []:
            return [] if kind == "links" else None
        if kind in ("text", "longtext"):
            # Decision 0141: a full card number anywhere, and a guarded field's own rule, are refused; the message
            # never repeats what was typed. A guard that depends on another field is checked with the whole record.
            refused = fraud_guard.check(str(value), None if column.guard_when else column.guard)
            if refused:
                raise ValueError(refused)
            return fraud_guard.stored_last_digits(str(value)) if column.guard == "last_digits" else str(value)
        if kind == "file":
            text = str(value).replace("\\", "/")
            if text.startswith("/") or ".." in text.split("/") or re.match(r"^[A-Za-z]:", text):
                raise ValueError("must be a file inside the data folder's attachments.")
            return text
        if kind == "boolean":
            if isinstance(value, bool):
                return int(value)
            word = str(value).lower()
            if word in TRUE_WORDS:
                return 1
            if word in FALSE_WORDS:
                return 0
            raise ValueError("must be yes or no.")
        if kind in ("integer", "decimal", "measure", "money"):
            try:
                number = Decimal(str(value).replace(",", ""))
            except InvalidOperation:
                raise ValueError("must be a number.") from None
            if not number.is_finite():
                raise ValueError("must be a number.")
            if abs(number) >= Decimal("1e12"):
                raise ValueError("is too large.")
            if kind == "integer" and number != number.to_integral_value():
                raise ValueError("must be a whole number.")
            if column.min is not None and number < Decimal(str(column.min)):
                raise ValueError(f"must be at least {column.min}.")
            if column.max is not None and number > Decimal(str(column.max)):
                raise ValueError(f"must be at most {column.max}.")
            if kind == "integer":
                return int(number)
            if kind == "money":
                return int((number * 100).quantize(Decimal("1")))  # stored as whole cents
            return float(round(number, 6))
        if kind == "date":
            try:
                return date.fromisoformat(str(value)).isoformat()
            except ValueError:
                raise ValueError("must be a date like 2026-06-03.") from None
        if kind == "datetime":
            try:
                return datetime.fromisoformat(str(value)).isoformat(timespec="seconds")
            except ValueError:
                raise ValueError("must be a date and time like 2026-06-03T18:30.") from None
        if kind == "choice":
            keys = {c.key: c.key for c in column.choices}
            labels = {**{c.key: c.key for c in column.choices}, **{c.label.lower(): c.key for c in column.choices}}
            text = str(value)
            if text in keys:
                return text
            if text.lower() in labels:
                return labels[text.lower()]
            raise ValueError("must be one of: " + ", ".join(c.label for c in column.choices) + ".")
        if kind == "link":
            return self._existing_id(info, column, value)
        if kind == "links":
            items = value if isinstance(value, (list, tuple)) else [value]
            return sorted({self._existing_id(info, column, v) for v in items})
        raise ValueError(f"has an unsupported type '{kind}'.")  # pragma: no cover - checked when loading

    def _existing_id(self, info: TableInfo, column: Column, value) -> int:
        try:
            record_id = int(value)
        except (TypeError, ValueError):
            raise ValueError("must point at a record.") from None
        target = target_table(info.module.name, column)
        row = db.row_by_id(self.conn, target, record_id)  # kept for one page, so Review asks once (decision 0207)
        if row is None or row["deleted_at"]:
            raise ValueError("points at a record that does not exist or has been deleted.")
        return record_id

    def off_links(self, info: TableInfo) -> set[str]:
        """Link columns of `info` into an optional module that is switched off or not installed (decision 0115), or into
        a list this person may not see (decision 0375).

        Their saved value is kept exactly as it is: nobody can set, change or clear it until that module is on."""
        return {c.name for c in info.table.columns.values()
                if c.optional and target_table(info.module.name, c) not in self.registry}

    def _keep_off_links(self, info: TableInfo, values: dict, current: dict | None) -> dict:
        """Take out of `values` the off links (decision 0115) that would leave the saved value as it is, such as
        a blank on a new record; refuse any that would set, change or clear one. The rest are checked as usual."""
        off = self.off_links(info) & set(values)
        if not off:
            return values
        values, problems = dict(values), {}
        for name in sorted(off):
            given = values.pop(name)
            given = given.strip() if isinstance(given, str) else given
            saved = None if current is None else current.get(name)
            if isinstance(saved, list) or isinstance(given, (list, tuple)):
                same = sorted(str(v) for v in (given or [])) == sorted(str(v) for v in (saved or []))
            else:
                same = (given in (None, "") and saved is None) or (saved is not None and str(given) == str(saved))
            if not same:
                problems[name] = ("can't be set, changed or cleared while the list it links to is switched off. "
                                  "The saved link is kept as it is.")
        if problems:
            raise ValidationError(problems)
        return values

    def clean(self, info: TableInfo, values: dict, creating: bool) -> dict:
        """Check and convert values; raise ValidationError listing every problem."""
        problems: dict[str, str] = {}
        columns = info.table.columns
        cleaned: dict = {}
        off = self.off_links(info)
        for field, value in values.items():
            if field not in columns:
                hint = difflib.get_close_matches(field, list(columns), n=1)
                problems[field] = "is not a field of this table." + (f" Did you mean '{hint[0]}'?" if hint else "")
                continue
            if field in off:  # never looked up in a list that is off (decision 0115)
                problems[field] = ("can't be set, changed or cleared while the list it links to is switched off. "
                                   "The saved link is kept as it is.")
                continue
            if isinstance(value, dict) and info.table.ledger and field == "tags":
                cleaned[field] = value  # tags typed by name (0147): checked and made into ids when saved
                continue
            try:
                cleaned[field] = self._clean_value(info, columns[field], value)
            except ValueError as error:
                problems[field] = str(error)
        if creating:
            for column in columns.values():
                if cleaned.get(column.name) in (None, []) and column.default is not None and column.name not in problems:
                    default = resolve_default(column)
                    try:
                        cleaned[column.name] = self._clean_value(info, column, default)
                    except ValueError as error:
                        problems[column.name] = f"has a default that {error}"
        for column in columns.values():
            missing = (creating and cleaned.get(column.name) in (None, [])) or \
                      (not creating and column.name in cleaned and cleaned[column.name] in (None, []))
            if column.required and missing and column.name not in problems:
                problems[column.name] = "is required."
        if problems:
            raise ValidationError(problems)
        return cleaned

    # ----- writing ------------------------------------------------------------
    def _audit(self, actor: str, action: str, info: TableInfo, record_id: int, before, after,
               batch_id: int | None = None, effect: bool = False) -> None:
        """Write one history entry and, for a record change, its line in the change log (decision 0100).

        The history (core__audit) keeps everything, for this computer only. The change log keeps the
        record's permanent ID, revision and changed field names, with only the values that may travel."""
        at = self.clock()
        self.conn.execute(
            "INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after, batch_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (at, actor, action, info.name, record_id,
             json.dumps(before, sort_keys=True) if before is not None else None,
             json.dumps(after, sort_keys=True) if after is not None else None, batch_id))
        sync.record(self.conn, info, record_id, action, before, after, effect=effect, at=at,
                    registry=self.registry)

    @staticmethod
    def _check_actor(actor: str) -> None:
        if not ACTOR.match(actor):
            raise ValueError(f"Unknown actor '{actor}'.")

    def _write_links(self, info: TableInfo, record_id: int, values: dict) -> None:
        for column in info.table.columns.values():
            if column.type == "links" and column.name in values:
                join = join_table_name(info.module.name, info.table.name, column.name)
                self.conn.execute(f"DELETE FROM {join} WHERE from_id = ?", (record_id,))
                self.conn.executemany(f"INSERT INTO {join} (from_id, to_id) VALUES (?, ?)",
                                      [(record_id, to) for to in values[column.name]])

    def _effect(self, info: TableInfo, row: dict) -> tuple[int, Decimal] | None:
        """What a record adds to (or takes from) its linked quantity: (linked id, signed amount)."""
        rule = info.table.adjusts
        if not rule or row.get("deleted_at") or row.get(rule["link"]) is None or row.get(rule["amount"]) is None:
            return None
        amount = Decimal(str(row[rule["amount"]]))
        return row[rule["link"]], amount if row[rule["direction"]] in rule["adds"] else -amount

    def _adjust(self, info: TableInfo, row: dict, sign: int, actor: str, skip: set | None = None) -> None:
        """Apply (sign=+1) or undo (sign=-1) a record's effect on a linked quantity.

        Used for tables with an `adjusts` section, such as stock in and out: buying
        adds to an item's quantity, using takes from it. Refuses to go below zero.
        """
        effect = self._effect(info, row)
        if effect is not None:
            target = table_name(info.module.name, info.table.adjusts["target"])
            problem = None if skip and (target, effect[0]) in skip else self._unit_kept_problem(info, row)
            if problem:
                raise ValidationError({info.table.adjusts["amount"]: problem})
            self._shift(info, effect[0], sign * effect[1], actor, skip, undoing=sign < 0)

    def _shift(self, info: TableInfo, target_id: int, delta: Decimal, actor: str, skip: set | None = None,
               undoing: bool = True) -> None:
        """Change the linked quantity by `delta`, in exact decimals, refusing to go below zero."""
        rule = info.table.adjusts
        target = self.registry[table_name(info.module.name, rule["target"])]
        if skip and (target.name, target_id) in skip:
            return  # the linked record is itself being deleted
        current = self.conn.execute(f"SELECT {rule['quantity']}, deleted_at FROM {target.name} WHERE id = ?",
                                    (target_id,)).fetchone()
        if current is None or current["deleted_at"] or not delta:
            return
        before = current[rule["quantity"]] or 0
        after = Decimal(str(before)) + delta
        if after < 0:
            label = self._label(target, rule["quantity"])
            raise ValidationError({rule["amount"]: f"is more than there is: only {_plain_number(before)} "
                                   f"{'would remain' if undoing else 'left'}. If the count was wrong, correct "
                                   f"“{label}” on the {target.table.title.lower()} record first."})
        after = int(after) if target.table.columns[rule["quantity"]].type == "integer" else float(round(after, 6))
        assignments = {rule["quantity"]: after, "updated_at": self.clock()}
        if actor == "person" or actor.startswith("user:"):  # a person, signed in or not (0309)
            assignments["edited_by_person"] = 1
        self.conn.execute(f"UPDATE {target.name} SET {', '.join(f'{k} = ?' for k in assignments)} WHERE id = ?",
                          list(assignments.values()) + [target_id])
        self._audit(actor, "update", target, target_id, {rule["quantity"]: before}, {rule["quantity"]: after},
                    effect=True)
        if target.table.total:
            owner = self.conn.execute(f"SELECT {target.table.total['link']} FROM {target.name} WHERE id = ?",
                                      (target_id,)).fetchone()[0]
            self._retotal(target, owner, actor)

    MAX_DEPTH = 8  # how deep nested records (Kitchen › Pantry › Shelf 3 › Box) may go

    def ancestors(self, info: TableInfo, record_id: int | None) -> list[dict]:
        """The chain of records `record_id` sits inside, outermost first (for a table with `parent`)."""
        chain, seen = [], set()
        while record_id is not None and record_id not in seen and len(chain) <= self.MAX_DEPTH + 1:
            seen.add(record_id)
            row = db.row_by_id(self.conn, info.name, record_id)  # kept for one page (decision 0202)
            if row is None:
                break
            chain.append(dict(row))
            record_id = row[info.table.parent]
        return list(reversed(chain))

    def prime(self, info: TableInfo, record_ids) -> list[dict]:
        """Read these records in one go, and for a table whose records nest the places around them one level at a
        time, so a page that then names each of them asks nothing more (decision 0202). Returns the records found,
        deleted ones too. Does nothing, and returns [], where the connection does not keep reads."""
        if not db.keeps_reads(self.conn):
            return []
        wanted = {int(r) for r in record_ids if isinstance(r, int) or (isinstance(r, str) and r.isdecimal())}
        db.prime_rows(self.conn, info.name, wanted)
        found = [dict(r) for r in (db.row_by_id(self.conn, info.name, i) for i in sorted(wanted)) if r is not None]
        parent, seen, level = info.table.parent, set(wanted), found
        for _ in range(self.MAX_DEPTH + 1 if parent else 0):
            above = {r[parent] for r in level if isinstance(r.get(parent), int)} - seen
            if not above:
                break
            seen |= above
            db.prime_rows(self.conn, info.name, above)
            level = [dict(r) for r in (db.row_by_id(self.conn, info.name, i) for i in sorted(above)) if r is not None]
        return found

    def _check_nesting(self, info: TableInfo, record_id: int | None, cleaned: dict) -> None:
        """Refuse putting a record inside itself, or nesting deeper than MAX_DEPTH."""
        parent = info.table.parent
        if not parent or cleaned.get(parent) in (None, ""):
            return
        chain = self.ancestors(info, int(cleaned[parent]))
        if record_id is not None and any(row["id"] == record_id for row in chain):
            raise ValidationError({parent: "can't be this place itself, or a place inside it."})
        if len(chain) + self._levels_below(info, record_id) >= self.MAX_DEPTH:
            raise ValidationError({parent: f"is too deep; places can go {self.MAX_DEPTH} levels deep."})

    def _levels_below(self, info: TableInfo, record_id: int | None) -> int:
        """How many levels of records sit inside this one (0 when none), so moving a branch stays in bounds."""
        levels, current = 0, [record_id] if record_id is not None else []
        while current and levels <= self.MAX_DEPTH:
            marks = ", ".join("?" * len(current))
            current = [r[0] for r in self.conn.execute(
                f"SELECT id FROM {info.name} WHERE deleted_at IS NULL AND {info.table.parent} IN ({marks})", current)]
            levels += 1 if current else 0
        return levels

    def _check_price(self, info: TableInfo, cleaned: dict, current: dict | None) -> None:
        """A typed purchase price (decision 0128): refuse one that does not say what it means or sits on the wrong
        record, and put its worked-out line total and currency into `cleaned`, so they are saved with it."""
        if not info.table.price:
            return
        from dashboard.core import records_prices
        try:
            worked_out = records_prices.fill(self.conn, info, dict(current or {}, **cleaned), current)
        except records_prices.PriceProblems as error:
            raise ValidationError(error.problems) from None
        for column, value in worked_out.items():
            if current is None or current.get(column) != value or column in cleaned:
                cleaned[column] = value

    def _check_refund(self, info: TableInfo, cleaned: dict, current: dict | None, record_id: int | None) -> None:
        """Money back on a priced Stock in (decision 0133): refuse one for a Stock in with no price, above what was
        paid without the person's yes, or in another currency, and put the Stock in's currency into `cleaned`."""
        if not info.table.refund:
            return
        from dashboard.core import records_refunds
        try:
            worked_out = records_refunds.fill(self.conn, info, self.registry, dict(current or {}, **cleaned),
                                              record_id)
        except records_refunds.RefundProblems as error:
            raise ValidationError(error.problems) from None
        cleaned.update(worked_out)
        from dashboard.core import records_ledger_money_back as money_back  # linked to a Money in (decision 0161)
        problems = money_back.check_stock_side(self.conn, self.registry, info, dict(current or {}, **cleaned),
                                               current, record_id)
        if problems:
            raise ValidationError(problems)

    def _check_linked_stock_in(self, info: TableInfo, cleaned: dict, current: dict, record_id: int) -> None:
        """A priced Stock in whose money back is linked to Money keeps its price and currency (decision 0167)."""
        if not info.table.price:
            return
        from dashboard.core import records_ledger_money_back as money_back
        problems = money_back.check_stock_in(self.conn, self.registry, info, dict(current, **cleaned), current,
                                             record_id)
        if problems:
            raise ValidationError(problems)

    def _ledger_part(self, info: TableInfo) -> bool:
        """True for a table that is part of a money ledger (decision 0147)."""
        return any(other.table.ledger and other.module.name == info.module.name for other in self.registry.values())

    def _ledger_tags(self, info: TableInfo, values: dict, actor: str) -> dict:
        """Tags typed by name on a ledger's transaction, as tag ids: a new tag is made in this same save."""
        if not info.table.ledger:
            return values
        from dashboard.core import records_ledger as ledger
        try:
            return ledger.resolve_tags(self.conn, self.registry, info, values,
                                       lambda tags, row: self._create(tags, row, actor))
        except ledger.LedgerProblems as error:
            raise ValidationError(error.problems) from None

    def _check_ledger(self, info: TableInfo, cleaned: dict, current: dict | None, record_id: int | None) -> None:
        """A money ledger's own checks (decision 0147): an account's currency from Settings, never changed under
        recorded money; no new entry on a closed account; a known category; a move between two different accounts
        in one currency; a category's key that never changes; one tag per name."""
        if not self._ledger_part(info):
            return
        from dashboard.core import records_ledger as ledger
        try:
            cleaned.update(ledger.check(self.conn, self.registry, info, cleaned, current, record_id))
        except ledger.LedgerProblems as error:
            raise ValidationError(error.problems) from None

    def _check_ledger_restore(self, info: TableInfo, row: dict, record_id: int) -> None:
        """A money back link brought back is checked again against the records as they are now (decision 0161):
        never counted twice, never across currencies, never above its purchase without the person's yes."""
        from dashboard.core import records_ledger as ledger
        found = ledger.role_of(self.registry, info)
        if found is None or found[1] != "money_back":
            return
        from dashboard.core import records_ledger_money_back as money_back
        problems = money_back.check(self.conn, self.registry, found[0], row, record_id)
        if problems:
            raise ValidationError({"restore": "can't be done: the records it linked have changed since. Link them "
                                              "again on the Money in's page, after Review."})

    @staticmethod
    def _check_guard_when(info: TableInfo, record: dict, changed: dict) -> None:
        """A guard that applies only while another field holds a listed choice (decision 0141), such as an access
        detail, which says who to ask and never the code. Checked when the value or that choice changes."""
        problems = {}
        for column in info.table.columns.values():
            if not column.guard_when or record.get(column.name) in (None, ""):
                continue
            (other, allowed), = column.guard_when.items()
            if record.get(other) in allowed and (column.name in changed or other in changed):
                refused = fraud_guard.check(str(record[column.name]), column.guard)
                if refused:
                    problems[column.name] = refused
        if problems:
            raise ValidationError(problems)

    def _check_goes_with(self, info: TableInfo, record: dict, changed) -> None:
        """Two fields filled in together or not at all (`goes_with`, decision 0165), like a repeat's number and its
        weeks or months. Checked only when one of them is saved or changed, so an older record already half filled
        in can still have its name or notes edited; changing either then asks for both."""
        problems = {}
        for column in info.table.columns.values():
            other = column.goes_with
            if other is None or (column.name not in changed and other not in changed):
                continue
            blank = [name for name in (column.name, other) if record.get(name) in (None, "")]
            if len(blank) == 1:
                missing = blank[0]
                given = other if missing == column.name else column.name
                problems[missing] = (f"is needed with {self._label(info, given)}. Fill in both, or leave both blank.")
        if problems:
            raise ValidationError(problems)

    @staticmethod
    def _check_required_when(info: TableInfo, record: dict, current: dict | None = None) -> None:
        """Refuse a record that leaves blank a field its other answers make necessary (e.g. "Safe to drink")."""
        problems = {}
        for column in info.table.columns.values():
            if not column.required_when or record.get(column.name) is not None or not all(
                    record.get(k) == v for k, v in column.required_when.items()):
                continue
            # A pre-0129 Garden job can already be Done with no Done on. Editing its title or notes must not
            # force a guessed day. A new Done answer, or clearing a previously entered day, still needs one.
            legacy_boolean_date = current is not None and column.type == "date" and \
                current.get(column.name) is None and all(
                    info.table.columns[k].type == "boolean" and current.get(k) == v
                    for k, v in column.required_when.items())
            if not legacy_boolean_date:
                problems[column.name] = "Please enter a date for this answer." if column.type == "date" else \
                    "Please choose one."
        daily = info.table.daily  # an amount and its unit go together, so totals never guess one (decision 0110)
        if daily and (record.get(daily["amount"]) is None) != (record.get(daily["unit"]) in (None, "")):
            if record.get(daily["amount"]) is None:
                problems[daily["amount"]] = "is needed with a unit. Enter both, or leave both blank."
            else:
                problems[daily["unit"]] = "is needed with an amount. Choose one, or leave the amount blank."
        if problems:
            raise ValidationError(problems)

    @staticmethod
    def _fits(rule: dict, target: dict, record: dict) -> bool:
        """True if the linked record `target` is one `record` may point at under a column's `link_rule` (0120)."""
        if any(target.get(name) != value for name, value in rule["where"].items()):
            return False
        for name, local in rule["same"].items():
            mine, theirs = record.get(local), target.get(name)
            if mine in (None, "") or theirs in (None, "") or int(mine) != int(theirs):
                return False
        return True

    def _rule_words(self, info: TableInfo, column: Column) -> str:
        """Why a linked record does not fit a column's `link_rule`: labels.toml `mismatch`, or plain words."""
        own = info.module.labels.get("tables", {}).get(info.table.name, {}).get("columns", {}) \
            .get(column.name, {}).get("mismatch")
        if own:
            return own
        target = self.registry.get(target_table(info.module.name, column))
        parts = []
        for name, value in column.link_rule["where"].items():
            choice = target.table.columns[name].choices if target is not None else []
            parts.append(f"a “{next((c.label for c in choice if c.key == value), value)}” one")
        parts += [f"one for the same “{self._label(info, local)}”" for local in column.link_rule["same"].values()]
        return "must be " + " and ".join(parts) + ". Choose one that fits."

    def link_rule_problems(self, info: TableInfo, record: dict) -> dict[str, str]:
        """Links that point at a record their `link_rule` does not allow (decision 0120), such as a dose's medicine
        that is another person's, or an allergy rather than a medication. Checked on every save, never trusted to
        the form's list: a crafted form, an old page or a changed record are all refused the same way."""
        problems = {}
        for column in info.table.columns.values():
            value = record.get(column.name)
            if not column.link_rule or value in (None, ""):
                continue
            target = self.registry.get(target_table(info.module.name, column))
            row = self.conn.execute(f"SELECT * FROM {target.name} WHERE id = ?", (int(value),)).fetchone() \
                if target is not None else None
            if target is None:
                problems[column.name] = "can't be checked while the list it links to is switched off."
            elif row is None or not self._fits(column.link_rule, dict(row), record):
                problems[column.name] = self._rule_words(info, column)
        return problems

    def _check_link_rules(self, info: TableInfo, record: dict) -> None:
        problems = self.link_rule_problems(info, record)
        if problems:
            raise ValidationError(problems)

    def _check_rule_dependents(self, info: TableInfo, record_id: int, current: dict, changed: dict) -> None:
        """Refuse a change to a record that would leave records pointing at it outside their `link_rule`, such as
        a medication detail moved to another person or turned into an allergy while doses point at it (0120)."""
        for other, column in self._dependents(info, every=True):
            rule = column.link_rule
            watched = sorted((set(rule.get("where", {})) | set(rule.get("same", {}))) & set(changed)) if rule else []
            if not watched:
                continue
            after = dict(current, **changed)
            rows = [dict(r) for r in self.conn.execute(
                f"SELECT * FROM {other.name} WHERE {column.name} = ? AND deleted_at IS NULL", (record_id,))]
            bad = [r for r in rows if not self._fits(rule, after, r)]
            if bad and other.name not in self.registry:
                raise ValidationError({watched[0]: "can't change while something else points at it."})
            if bad:
                raise ValidationError({watched[0]: f"can't change while something still points at it: {len(bad)} in "
                                                   f"{other.table.title}. Those entries keep it as it was; "
                                                   f"add a new detail instead."})

    def _check_date_order(self, info: TableInfo, record: dict) -> None:
        """Refuse a date before the date it may not come before, like "Returned on" before "Lent on"."""
        problems = {}
        for column in info.table.columns.values():
            first = record.get(column.not_before) if column.not_before else None
            if first and record.get(column.name) and str(record[column.name]) < str(first):
                problems[column.name] = (f"{self._label(info, column.name)} can't be before "
                                         f"{self._label(info, column.not_before)}.")
        if problems:
            raise ValidationError(problems)

    def _check_on_order(self, info: TableInfo, cleaned: dict, current: dict | None) -> None:
        """On order (decision 0324): an order becomes received only through Received, and a bought Stock in dated
        after today is refused with a pointer to On order."""
        from dashboard.core import on_order
        on_order.check_order(self, info, cleaned, current)
        on_order.check_future_stock_in(self, info, cleaned, current)

    def _check_plan_words(self, info: TableInfo, record: dict) -> None:
        """A medicine plan's times of day and weekdays must be readable, so a plan never silently shows nothing (0184),
        and a marked time must be one of its plan's own (0329)."""
        from dashboard.core import plans
        rule = info.table.plan
        if not rule:
            plans.check_mark(self, info, record)
            return
        problems = {}
        for key, read in (("times", plans.parse_times), ("days", plans.parse_days)):
            if rule.get(key):
                try:
                    read(record.get(rule[key]))
                except ValueError as error:
                    problems[rule[key]] = str(error)
        if problems:
            raise ValidationError(problems)

    def pair_problems(self, info: TableInfo, record_id: int | None, record: dict) -> dict[str, str]:
        """What is wrong with a record that joins two others (`pair` in tables.toml, decision 0103): a place
        joined to itself, a pair already joined (either way round), or the second left blank when it may not be."""
        rule = info.table.pair
        if not rule:
            return {}
        first, second = rule["columns"]
        one, two = record.get(first), record.get(second)
        if two in (None, ""):
            blank = rule["blank_when"]
            if blank and one is not None and not all(record.get(k) == v for k, v in blank.items()):
                (key, value), = blank.items()
                label = next(c.label for c in info.table.columns[key].choices if c.key == value)
                return {second: f"is needed. Leave it blank only for “{label}”."}
            return {}
        if one is None:
            return {}
        if int(one) == int(two):
            return {second: f"can't be the same as “{self._label(info, first)}”. Choose a different one."}
        clash = self.conn.execute(
            f"SELECT id FROM {info.name} WHERE deleted_at IS NULL AND id != ? AND "
            f"(({first} = ? AND {second} = ?) OR ({first} = ? AND {second} = ?)) LIMIT 1",
            (record_id or 0, one, two, two, one)).fetchone()
        if clash is not None:
            return {second: "is already joined to it. Change that one instead of adding another."}
        return {}

    def _check_pair(self, info: TableInfo, record_id: int | None, record: dict) -> None:
        problems = self.pair_problems(info, record_id, record)
        if problems:
            raise ValidationError(problems)

    def create(self, name: str, values: dict, actor: str = "person", review_status: str = "confirmed",
               batch_id: int | None = None) -> int:
        """Save a new record and return its id."""
        self._check_actor(actor)
        info = self.info(name)
        with db.transaction(self.conn):
            return self._create(info, values, actor, review_status, batch_id)

    def create_in(self, name: str, values: dict, actor: str = "person", review_status: str = "confirmed",
                  batch_id: int | None = None) -> int:
        """Save a new record inside a transaction the caller has already opened; return its id."""
        self._check_actor(actor)
        return self._create(self.info(name), values, actor, review_status, batch_id)

    def check_create(self, entries: list[tuple[str, dict]], actor: str,
                     starting_amounts: bool = False, resolve=None,
                     review_status: str = "confirmed") -> dict[int, dict[str, str]]:
        """Try creating each (table, values) in order without keeping anything; return what is wrong.

        A full dry run: the real create path runs for every entry (so stock that would go below zero, links
        that point nowhere and required fields are all caught, and an earlier entry's effects count for the
        later ones), then everything is rolled back. The result maps an entry's position to {field: problem};
        an empty result means every entry would be saved.

        Amounts worked out from batches are refused, except that `starting_amounts` lets a new record start its
        first batch the way the add form does (a spreadsheet import, decision 0080, and a helper's suggested new
        item, decision 0102). Afterwards the amount changes only through its batches.

        `resolve(values, made)` may swap a value that points at an earlier entry for that entry's new record id;
        `made` maps each earlier position that was added to its id, and it raises ValidationError if it cannot."""
        self._check_actor(actor)
        problems: dict[int, dict[str, str]] = {}
        made: dict[int, int] = {}
        self.conn.execute("BEGIN IMMEDIATE")
        self.dry_run = True
        try:
            with db.operation(self.conn):  # a dry run is one operation too; all of it is rolled back below
                for position, (name, values) in enumerate(entries):
                    self._check_one(position, name, values, actor, starting_amounts, resolve, made, problems,
                                    review_status)
        finally:
            self.dry_run = False
            self.conn.execute("ROLLBACK")
        return problems

    def _check_one(self, position, name, values, actor, starting_amounts, resolve, made, problems,
                   review_status) -> None:
        """One entry of `check_create`, inside its own savepoint."""
        self.conn.execute("SAVEPOINT check_entry")
        try:
            info = self.info(name)
            derived = self._derived(info)
            if starting_amounts:
                derived -= {c for other in self._totals_into(info) for c in other.table.total["starts_from"]}
            clash = sorted(set(values) & derived)
            if clash:
                problems[position] = {c: "is worked out from its batches; suggest a Stock in instead."
                                      for c in clash}
                self.conn.execute("ROLLBACK TO check_entry")
            else:
                if resolve is not None:
                    values = resolve(values, made)
                made[position] = self._create(info, values, actor, review_status, None)
        except ValidationError as error:
            problems[position] = dict(error.problems)
            self.conn.execute("ROLLBACK TO check_entry")
        except PlainError as error:
            problems[position] = {"": str(error)}
            self.conn.execute("ROLLBACK TO check_entry")
        self.conn.execute("RELEASE check_entry")

    def _keep_from_link(self, info: TableInfo, cleaned: dict, current: dict | None) -> None:
        """Fill what an entry keeps from the record it links to (tables.toml `keeps`, decision 0385), such as the
        treatment and amount of a dose given. It is copied once, when the entry is made or moved to another record, so
        changing the plan later never changes a dose. What a person typed always wins."""
        rule = info.table.keeps
        if not rule or not cleaned.get(rule["link"]) or (current and current.get(rule["link"]) == cleaned[rule["link"]]):
            return
        row = self.conn.execute(f"SELECT * FROM {table_name(info.module.name, rule['table'])} WHERE id = ?",
                                (cleaned[rule["link"]],)).fetchone()
        if row is None:
            return
        given = {**(current or {}), **cleaned}
        # A plan with no first day is only known from the day it was saved, so an old dose brought in copies no amount.
        since = (row[rule["since"]] or row["created_at"]) if rule["dated"] else None
        early = bool(since and given.get(rule["when"]) and str(given[rule["when"]])[:10] < str(since)[:10])
        for own, theirs in rule["columns"].items():
            typed = cleaned.get(own)
            if typed in (None, "") or current and typed == current.get(own):
                cleaned[own] = None if early and own in rule["dated"] else row[theirs]

    def _create(self, info: TableInfo, values: dict, actor: str, review_status: str = "confirmed",
                batch_id: int | None = None) -> int:
        values = self._keep_off_links(info, dict(values), None)
        first_batch = None
        for rule_info in self._totals_into(info):  # an item typed in with an amount starts its first batch
            start = {c: values.pop(c) for c in rule_info.table.total["starts_from"]
                     if c in values and values[c] not in (None, "")}
            if start:
                first_batch = (rule_info, start)
        for column in self._derived(info):
            values.pop(column, None)  # worked out from the batches
        values = self._ledger_tags(info, values, actor)
        cleaned = self.clean(info, values, creating=True)
        self._keep_from_link(info, cleaned, None)
        self._check_ledger(info, cleaned, None, None)
        self._check_price(info, cleaned, None)
        self._check_refund(info, cleaned, None, None)
        self._check_required_when(info, cleaned)
        self._check_goes_with(info, cleaned, cleaned)
        self._check_guard_when(info, cleaned, cleaned)
        self._check_date_order(info, cleaned)
        self._check_on_order(info, cleaned, None)
        self._check_plan_words(info, cleaned)
        self._check_nesting(info, None, cleaned)
        self._check_pair(info, None, cleaned)
        self._check_link_rules(info, cleaned)
        self._check_moves(info, None, None, cleaned)
        self._check_takes_from(info, cleaned, None, None)
        from dashboard.core import samples  # a record about a sample is one too (decision 0411)
        review_status = samples.status_for(self, info, cleaned, review_status)
        self._choose_batch(info, cleaned, None, actor, review_status, batch_id)
        kept = self._unit_owner(info)
        if kept is not None:  # the unit it is saved in is the item's unit now, never typed (decision 0163)
            units = self._owner_unit(info, cleaned)
            cleaned[kept[2]] = units[1] if units else None
        stored = {k: v for k, v in cleaned.items() if info.table.columns[k].type != "links"}
        now = self.clock()
        fields = ["created_at", "updated_at", "source", "review_status", "batch_id"] + list(stored)
        params = [now, now, actor, review_status, batch_id] + list(stored.values())
        if sync.has_identity(self.conn, info.name):  # its permanent ID, made with it (decision 0100)
            fields.append(sync.ID)
            params.append(sync.new_id())
        cursor = self.conn.execute(
            f"INSERT INTO {info.name} ({', '.join(fields)}) VALUES ({', '.join('?' * len(fields))})", params)
        record_id = cursor.lastrowid
        self._write_links(info, record_id, cleaned)
        self._audit(actor, "create", info, record_id, None, cleaned, batch_id)
        self._adjust(info, self._row(info, record_id), +1, actor)
        self._retotal(info, cleaned.get(info.table.total.get("link")) if info.table.total else None, actor)
        if first_batch:
            batch_info, start = first_batch
            rule = batch_info.table.total
            batch_values = dict(start, **{rule["link"]: record_id})
            batch_values.setdefault(rule["amount"], 0)
            self._create(batch_info, batch_values, actor, review_status, batch_id)
        return record_id

    # ----- batches: an item's amount is the sum of its batches (DESIGN.md 5.7) --------------

    def _totals_into(self, info: TableInfo):
        """Tables whose records (batches) add up into `info` (such as stock items)."""
        for other in self.registry.values():
            rule = other.table.total
            if rule and table_name(other.module.name, rule["target"]) == info.name:
                yield other

    def _has_movements(self, info: TableInfo, record_id: int) -> bool:
        """True if any stock in or out (deleted or not) is recorded against this batch."""
        for other in self.registry.values():
            rule = other.table.adjusts
            if rule and rule.get("belongs_to") and table_name(other.module.name, rule["target"]) == info.name:
                if self.conn.execute(f"SELECT 1 FROM {other.name} WHERE {rule['link']} = ? LIMIT 1",
                                     (record_id,)).fetchone():
                    return True
        return False

    # ----- the unit an amount was saved in (decision 0163) ----------------------------------------------------

    def _unit_owner(self, info: TableInfo):
        """(owner table, link column, unit column) when `info`'s rows keep the unit they were saved in, else None."""
        for owner in self.registry.values():
            rule = owner.table.unit_change
            if rule and owner.module.name == info.module.name:
                for name, link in rule["kept_on"]:
                    if table_name(info.module.name, name) == info.name:
                        return owner, link, rule["unit"]
        return None

    @staticmethod
    def _same_unit(a, b) -> bool:
        return (a or "").strip() == (b or "").strip()

    def _owner_unit(self, info: TableInfo, row: dict):
        """(the row's saved unit, its owner's unit now), or None when the row keeps no unit or has no owner."""
        found = self._unit_owner(info)
        if found is None or row.get(found[1]) is None:
            return None
        owner, link, unit = found
        current = self.conn.execute(f"SELECT {unit} FROM {owner.name} WHERE id = ?", (row[link],)).fetchone()
        return None if current is None else (row.get(unit), current[0])

    def _unit_kept_problem(self, info: TableInfo, row: dict) -> str | None:
        """Why this row's amount can no longer change its item's amounts: it was saved in another unit."""
        units = self._owner_unit(info, row)
        if units is None or self._same_unit(*units):
            return None
        return (f"was saved in {units[0] or 'no unit'}, before the item's unit changed to {units[1] or 'no unit'}, "
                f"so it can no longer change the item's amounts. Its notes can still change. Record a new entry "
                f"in {units[1] or 'the new unit'} instead.")

    def _has_unit_history(self, info: TableInfo, record_id: int) -> bool:
        """True once any row (deleted or not) keeps this record's unit, such as a batch or a stock in."""
        for name, link in (info.table.unit_change or {}).get("kept_on", []):
            other = self.registry[table_name(info.module.name, name)]
            if self.conn.execute(f"SELECT 1 FROM {other.name} WHERE {link} = ? LIMIT 1", (record_id,)).fetchone():
                return True
        return False

    def _label(self, info: TableInfo, column: str) -> str:
        """A column's friendly label from labels.toml, for messages."""
        labels = info.module.labels.get("tables", {}).get(info.table.name, {}).get("columns", {})
        return labels.get(column, {}).get("label") or column.replace("_", " ").capitalize()

    def _derived(self, info: TableInfo) -> set[str]:
        """Columns of `info` that are worked out from its batches, never typed in."""
        derived = set()
        for other in self._totals_into(info):
            rule = other.table.total
            derived.add(rule["into"])
            if rule["earliest"]:
                derived.add(rule["earliest"]["into"])
        return derived

    def _retotal(self, info: TableInfo, owner_id, actor: str) -> None:
        """Work out the owner's amount (and earliest date) again from its batches."""
        rule = info.table.total
        if not rule or owner_id in (None, ""):
            return
        target = self.registry[table_name(info.module.name, rule["target"])]
        current = self.conn.execute(f"SELECT * FROM {target.name} WHERE id = ?", (owner_id,)).fetchone()
        if current is None or current["deleted_at"]:
            return
        amounts = [Decimal(str(r[0])) for r in self.conn.execute(
            f"SELECT {rule['amount']} FROM {info.name} WHERE deleted_at IS NULL AND {rule['link']} = ? "
            f"AND {rule['amount']} IS NOT NULL", (owner_id,))]
        total = sum(amounts, Decimal(0))
        into = target.table.columns[rule["into"]]
        new = {rule["into"]: int(total) if into.type == "integer" else float(round(total, 6))}
        if rule["earliest"]:
            date_col = rule["earliest"]["date"]
            new[rule["earliest"]["into"]] = self.conn.execute(
                f"SELECT MIN({date_col}) FROM {info.name} WHERE deleted_at IS NULL AND {rule['link']} = ? "
                f"AND {rule['amount']} > 0 AND {date_col} IS NOT NULL AND {date_col} != ''", (owner_id,)).fetchone()[0]
        changed = {k: v for k, v in new.items() if current[k] != v}
        if not changed:
            return
        self.conn.execute(f"UPDATE {target.name} SET {', '.join(f'{k} = ?' for k in changed)}, updated_at = ? "
                          f"WHERE id = ?", list(changed.values()) + [self.clock(), owner_id])
        self._audit(actor, "update", target, owner_id, {k: current[k] for k in changed}, changed, effect=True)

    def _batch_has_stock_by(self, info: TableInfo, batches: TableInfo, batch: sqlite3.Row, day: str,
                            rule: dict) -> bool:
        """Whether a batch can be used on `day` (decision 0160): it started with an amount typed in, or a
        positive Stock in on it is dated on or before that day.

        An amount typed in when the batch was made has no day of its own, so it counts for any day. A batch
        carried over from before batches existed (no "create" line in its history) counts the same way when it
        started with some: its first recorded change remembers that amount. Only a batch whose stock all came
        in after `day` is left out. This is not a balance on that day: later stock in and out are not replayed."""
        created = self.conn.execute(
            "SELECT after FROM core__audit WHERE table_name = ? AND record_id = ? AND action = 'create' "
            "ORDER BY id LIMIT 1", (batches.name, batch["id"])).fetchone()
        if created is not None:
            opening = json.loads(created["after"] or "{}").get(rule["quantity"])
        else:
            first_change = self.conn.execute(
                "SELECT json_extract(before, ?) AS amount FROM core__audit WHERE table_name = ? AND record_id = ? "
                "AND action = 'update' AND json_type(before, ?) IS NOT NULL ORDER BY id LIMIT 1",
                (f"$.{rule['quantity']}", batches.name, batch["id"], f"$.{rule['quantity']}")).fetchone()
            opening = first_change["amount"] if first_change is not None else batch[rule["quantity"]]
        if Decimal(str(opening or 0)) > 0:
            return True
        adds = tuple(rule["adds"])
        return self.conn.execute(
            f"SELECT 1 FROM {info.name} WHERE deleted_at IS NULL AND {rule['link']} = ? "
            f"AND {rule['direction']} IN ({', '.join('?' for _ in adds)}) AND {rule['amount']} > 0 "
            f"AND {rule['dated_by']} <= ? LIMIT 1", (batch["id"], *adds, day)).fetchone() is not None

    def _outs_with_stock(self, info: TableInfo, row: dict, record_id: int) -> tuple | None:
        """Before a Stock in changes or goes (decision 0205): the batch it is on and the Stock outs on that batch
        that had stock by their day. None when there is nothing to keep in order."""
        rule = info.table.adjusts
        if not rule or not rule.get("dated_by") or not rule.get("belongs_to") or row.get(rule["link"]) is None \
                or row.get(rule["direction"]) not in rule["adds"]:
            return None
        batches = self.registry[table_name(info.module.name, rule["target"])]
        outs = self.conn.execute(
            f"SELECT id, {rule['dated_by']} AS day FROM {info.name} WHERE deleted_at IS NULL AND {rule['link']} = ? "
            f"AND id != ? AND {rule['direction']} NOT IN ({', '.join('?' for _ in rule['adds'])}) "
            f"AND {rule['dated_by']} IS NOT NULL ORDER BY {rule['dated_by']}, id",
            (row[rule["link"]], record_id, *rule["adds"])).fetchall()
        if not outs:
            return None
        batch = self.conn.execute(f"SELECT * FROM {batches.name} WHERE id = ?", (row[rule["link"]],)).fetchone()
        return batch["id"], [o for o in outs if self._batch_has_stock_by(info, batches, batch, o["day"], rule)]

    def _check_outs_keep_stock(self, info: TableInfo, before: tuple | None, field: str) -> None:
        """After a Stock in changed or went: refuse if a Stock out that had stock by its day now has none, so a
        history never says something was used before it came in (decision 0205)."""
        if not before or not before[1]:
            return
        rule = info.table.adjusts
        batches = self.registry[table_name(info.module.name, rule["target"])]
        batch = self.conn.execute(f"SELECT * FROM {batches.name} WHERE id = ?", (before[0],)).fetchone()
        for out in before[1]:
            if not self._batch_has_stock_by(info, batches, batch, out["day"], rule):
                shown = dates.show(out["day"], dates.household_style(self.conn))
                start = "can't be done" if field == "delete" else "can't be changed this way"
                raise ValidationError({field: f"{start}: stock from this batch was used on {shown}, and nothing else "
                                              f"in the batch came in by then. Change that Stock out's day or batch "
                                              f"first."})

    def _check_restored_out_had_stock(self, info: TableInfo, row: dict) -> None:
        """A Stock out brought back must still have had stock by its day, as when it was first saved (0205)."""
        rule = info.table.adjusts
        if not rule or not rule.get("dated_by") or not rule.get("belongs_to") or row.get(rule["link"]) is None \
                or row.get(rule["direction"]) in rule["adds"] or not row.get(rule["dated_by"]):
            return
        batches = self.registry[table_name(info.module.name, rule["target"])]
        batch = self.conn.execute(f"SELECT * FROM {batches.name} WHERE id = ?", (row[rule["link"]],)).fetchone()
        if batch is not None and not self._batch_has_stock_by(info, batches, batch, row[rule["dated_by"]], rule):
            raise ValidationError({"restore": "can't be done: its batch had no stock yet on that day, because what "
                                              "came in has moved to a later day since. Add a new entry instead."})

    def _choose_batch(self, info: TableInfo, cleaned: dict, current: dict | None, actor: str,
                      review_status: str = "confirmed", batch_id: int | None = None) -> None:
        """For stock in and out: check the chosen batch is the item's, or choose one.

        Stock in with no batch chosen starts a new batch (with its use-by date and place).
        Using some with no batch chosen takes from the batch with the earliest known use-by date;
        if that batch holds too little, the person is asked to record it batch by batch."""
        rule = info.table.adjusts
        if not rule or not rule.get("belongs_to"):
            return
        link, owner_col = rule["link"], rule["belongs_to"]
        batches = self.registry[table_name(info.module.name, rule["target"])]
        merged = dict(current or {}, **cleaned)
        if current is not None and link in cleaned and cleaned[link] is None:
            cleaned[link] = merged[link] = current.get(link)  # left blank when editing: keep the batch it had
        owner = merged.get(owner_col)
        day = None  # a Stock out's day, checked when it is new or its day, batch or reason changes (decision 0160)
        dated = rule.get("dated_by")
        if dated and merged.get(rule["direction"]) not in rule["adds"] and (
                current is None or any(merged.get(k) != current.get(k) for k in (dated, link, rule["direction"]))):
            day = merged.get(dated) or None
        if merged.get(link) is not None:
            batch = self.conn.execute(f"SELECT * FROM {batches.name} WHERE id = ?",
                                      (merged[link],)).fetchone()
            if batch is not None and owner is not None and batch[owner_col] != owner:
                raise ValidationError({link: "is a batch of a different item. Choose one of this item's batches, "
                                             "or leave it blank."})
            if day and batch is not None and not self._batch_has_stock_by(info, batches, batch, day, rule):
                raise ValidationError({link: "had no stock yet on that day: it all came in later. Choose a batch "
                                             "you had by then, or check the day."})
            return
        if current is not None or owner is None:
            return
        counts = rule.get("counts")
        if counts and merged.get(rule["direction"]) in (counts["more"], counts["less"]):
            raise ValidationError({link: "is needed for a stocktake correction: it changes one batch. Choose the "
                                         "batch, or open it and use Count this batch."})
        if merged.get(rule["direction"]) in rule["adds"]:
            new_values = {owner_col: owner, rule["quantity"]: 0}
            new_values.update({k: merged.get(v) for k, v in rule["new_batch"].items()
                               if merged.get(v) not in (None, "")})
            cleaned[link] = self._create(batches, new_values, actor, review_status, batch_id)
            return
        oldest = rule.get("oldest_first")
        order = f"{oldest} IS NULL OR {oldest} = '', {oldest}, id" if oldest else "id"
        candidates = self.conn.execute(
            f"SELECT * FROM {batches.name} WHERE deleted_at IS NULL AND {owner_col} = ? "
            f"AND {rule['quantity']} > 0 ORDER BY {order}", (owner,)).fetchall()
        if not candidates:
            raise ValidationError({rule["amount"]: "is more than there is: none of this item is recorded. "
                                                   "Record what you have first."})
        eligible = [batch for batch in candidates
                    if not day or self._batch_has_stock_by(info, batches, batch, day, rule)]
        if not eligible:
            raise ValidationError({link: "has no batch you had by that day: all of this item came in later. "
                                         "Check the day, or record the earlier Stock in first."})
        found = eligible[0]
        amount = merged.get(rule["amount"])
        held = sum((Decimal(str(r[rule["quantity"]])) for r in eligible), Decimal(0))
        if amount is not None and Decimal(str(amount)) > held:
            if len(eligible) != len(candidates):  # stock that came in later is not counted for this day
                raise ValidationError({rule["amount"]: f"is more than the batches you had by that day hold now "
                                                       f"({_plain_number(held)}). Stock that came in later can't "
                                                       f"be used on an earlier day: check the day."})
            raise ValidationError({rule["amount"]: f"is more than there is: only {_plain_number(held)} left."})
        if amount is not None and Decimal(str(amount)) > Decimal(str(found[rule["quantity"]])):
            when = f", use by {dates.show(found[oldest], dates.household_style(self.conn))}" \
                if oldest and found[oldest] else ""
            problems = {rule["amount"]: f"is more than the batch to use first holds "
                        f"({_plain_number(found[rule['quantity']])}{when}). Record that batch first, "
                        f"then the rest from the next one, or choose a batch."}
            left, parts = Decimal(str(amount)), []  # oldest first, undated last: the same order as one batch
            for batch in eligible:
                take = min(left, Decimal(str(batch[rule["quantity"]])))
                parts.append((dict(batch), take))
                left -= take
            raise NeedsSplit(problems, parts)
        cleaned[link] = found["id"]

    # ----- stocktake: counting one batch (decision 0070, DESIGN.md 5.7) ------------------------

    def count_table(self, batch_table: str) -> TableInfo | None:
        """The table (such as stock in and out) whose `counts` reasons record a count of `batch_table`."""
        for other in self.registry.values():
            rule = other.table.adjusts
            if rule and rule.get("counts") and table_name(other.module.name, rule["target"]) == batch_table:
                return other
        return None

    def check_count(self, batch_table: str, batch_id: int, counted) -> dict:
        """What counting one batch would change, without saving anything.

        Returns the amount recorded, the amount counted, the difference, the item it belongs to, the
        item's amount before and after, and how many of the item's batches would still hold some."""
        movements = self.count_table(batch_table)
        if movements is None:
            raise RecordNotFound("These records cannot be counted.")
        rule = movements.table.adjusts
        batches = self.info(batch_table)
        row = self._row(batches, batch_id)
        column = batches.table.columns[rule["quantity"]]
        try:
            number = self._clean_value(batches, column, counted)
        except ValueError as error:
            raise ValidationError({"counted": str(error)}) from None
        if number is None:
            raise ValidationError({"counted": "is needed: type how many you counted, or 0 if there are none."})
        if Decimal(str(counted).strip().replace(",", "")) != Decimal(str(number)):
            raise ValidationError({"counted": "has more decimal places than can be kept (6 at most)."})
        recorded, counted_now = Decimal(str(row[rule["quantity"]] or 0)), Decimal(str(number))
        owner_col, total = rule["belongs_to"], batches.table.total
        owner = row[owner_col]
        others = [Decimal(str(r[0])) for r in self.conn.execute(
            f"SELECT {rule['quantity']} FROM {batches.name} WHERE deleted_at IS NULL AND {owner_col} = ? "
            f"AND id != ? AND {rule['quantity']} > 0", (owner, batch_id))]
        owner_before = None
        if total:
            owner_info = self.registry[table_name(batches.module.name, total["target"])]
            value = self.conn.execute(f"SELECT {total['into']} FROM {owner_info.name} WHERE id = ?",
                                      (owner,)).fetchone()
            owner_before = Decimal(str(value[0] or 0)) if value else None
        difference = counted_now - recorded
        return {"batch": batch_id, "owner": owner, "recorded": recorded, "counted": counted_now,
                "difference": difference, "owner_before": owner_before,
                "owner_after": None if owner_before is None else owner_before + difference,
                "batches_holding": len(others) + (1 if counted_now > 0 else 0)}

    def check_count_day(self, batch_table: str, batch_id: int, day) -> None:
        """Refuse a count dated after today, or before the batch's latest stock in or out (decision 0333)."""
        movements = self.count_table(batch_table)
        if movements is None:
            raise RecordNotFound("These records cannot be counted.")
        date_col = next((c.name for c in movements.table.columns.values()
                         if c.type == "date" and c.default == "today"), None)
        self._check_count_day(movements, movements.table.adjusts, batch_id, date_col, day)

    def _check_count_day(self, movements, rule, batch_id: int, date_col: str | None, day) -> None:
        """A count is saved as a correction on its day. A day after today is refused; so is a day before the batch's
        latest movement, because the batch's amount at that earlier day would have to be guessed."""
        if not isinstance(day, str) or not dates.is_stored(day):
            raise ValidationError({"day": "is not a day we can read. Pick a day from the calendar."})
        from dashboard.core import daily  # the household's own today, not this computer's (a Sydney morning is still last night here)
        if day > daily.today(self.conn).isoformat():
            raise ValidationError({"day": "is after today. A count is for something you have already counted: "
                                          "pick today or an earlier day."})
        if date_col is None:
            return
        latest = self.conn.execute(
            f"SELECT MAX({date_col}) FROM {movements.name} WHERE deleted_at IS NULL AND {rule['link']} = ?",
            (batch_id,)).fetchone()[0]
        if latest and day < latest:
            shown = dates.show(latest, dates.household_style(self.conn))
            raise ValidationError({"day": f"is before {shown}, the last time stock came in or went out of this "
                                          f"batch. Pick {shown} or a later day."})

    def count_batch(self, batch_table: str, batch_id: int, counted, recorded, actor: str = "person",
                    happened_on: str | None = None) -> dict:
        """Save a stocktake count of one batch as one stock correction (decision 0070).

        `recorded` is the amount the person saw when they reviewed the count. The difference is saved
        as its own stock in or out record ("counted more" or "counted less"), never as the count added on
        top and never by typing over the amount. If the batch already holds what was counted, nothing is
        saved (so a second click on Save adds nothing). If it changed since the review, CountOutOfDate."""
        self._check_actor(actor)
        movements = self.count_table(batch_table)
        with db.transaction(self.conn):
            plan = self.check_count(batch_table, batch_id, counted)
            if not plan["difference"]:
                return dict(plan, status="same", movement=None)
            try:
                seen = Decimal(str(recorded).strip())
            except (InvalidOperation, AttributeError):
                seen = None
            if seen != plan["recorded"]:
                raise CountOutOfDate({"counted": f"is out of date: this batch now shows "
                                                 f"{_plain_number(plan['recorded'])}. Check the count again."},
                                     plan["recorded"])
            rule = movements.table.adjusts
            counts = rule["counts"]
            values = {rule["belongs_to"]: plan["owner"], rule["link"]: batch_id,
                      rule["direction"]: counts["more"] if plan["difference"] > 0 else counts["less"],
                      rule["amount"]: str(abs(plan["difference"]))}
            if counts.get("note"):
                values[counts["note"]] = (f"Stocktake: counted {_plain_number(plan['counted'])}; "
                                          f"{_plain_number(plan['recorded'])} were recorded.")
            if happened_on:
                date_col = next((c.name for c in movements.table.columns.values()
                                 if c.type == "date" and c.default == "today"), None)
                self._check_count_day(movements, rule, batch_id, date_col, happened_on)
                if date_col:
                    values[date_col] = happened_on
            movement = self._create(movements, values, actor)
            return dict(plan, status="saved", movement=movement)

    def update(self, name: str, record_id: int, values: dict, actor: str = "person", seen: dict | None = None) -> dict:
        """Change some fields of a record; return what changed as {field: [before, after]}. `seen` is the record the
        caller checked: if one of these fields was saved since, RecordChanged is raised and nothing changes (0404)."""
        self._check_actor(actor)
        info = self.info(name)
        with db.transaction(self.conn):
            return self._update(info, record_id, values, actor, seen)

    def action(self, name: str, record_id: int, key: str, actor: str = "person", op: str | None = None,
               today: date | None = None) -> dict:
        """Press a one-step button declared in tables.toml, such as "Mark returned" (decision 0075).

        Its fields are saved through the same checks, history and totals as any change, all in one go, and one
        named `action` entry in history records the press with its operation number `op` (a fresh one when not
        given), the fields before and after, and the day it was pressed (decision 0112), so Things to do can list
        it as done and Undo can put it back. If the record no longer matches the action's `show_when` (pressed
        twice, or from an old page), ActionNotAvailable is raised and nothing changes. Returns what changed,
        like `update`."""
        self._check_actor(actor)
        info = self.info(name)
        action = next((a for a in info.table.actions if a["key"] == key), None)
        if action is None:
            raise RecordNotFound(f"There is no '{key}' action for {info.table.title.lower()}.")
        if op is None:
            op = secrets.token_urlsafe(18)
        if not isinstance(op, str) or not OPERATION.match(op):
            raise ActionNotAvailable("This button is out of date. Open the record's page again.")
        with db.transaction(self.conn):
            current = self._row(info, record_id)
            if any(current.get(k) != v for k, v in action["show_when"].items()):
                raise ActionNotAvailable("That was already done, or the record changed since this page was opened. "
                                         "Nothing was changed.")
            if self.conn.execute("SELECT 1 FROM core__audit WHERE action = 'action' AND "
                                 "json_extract(after, '$.operation') = ? LIMIT 1", (op,)).fetchone():
                raise ActionNotAvailable("That button was already used. Nothing was changed.")
            # "today" is the same day the press is dated by, so the date it sets and the press agree (0112, 0129)
            values = {k: today.isoformat() if today and v == "today" and info.table.columns[k].type == "date"
                      else resolve_word(info.table.columns[k], v) for k, v in action["set"].items()}
            changed = self._update(info, record_id, values, actor)
            saved = self._row(info, record_id)
            before = {k: current.get(k) for k in values}
            self._audit(actor, "action", info, record_id, before,
                        {"key": key, "operation": op, "one_step": True, "added_table": None, "added": None,
                         "before": before, "after": {k: saved.get(k) for k in values}, "next": None,
                         "answers": {}, "copied": {}, "counts_as": "done", "missed": False,
                         "on": (today or date.today()).isoformat()})
            return changed

    def _update(self, info: TableInfo, record_id: int, values: dict, actor: str, seen: dict | None = None) -> dict:
        """`update` inside a transaction the caller has already started."""
        current = self._row(info, record_id)
        if seen is not None and any(current.get(k) != seen.get(k) for k in values if k in info.table.columns):
            raise RecordChanged("This record was changed a moment ago. Nothing was saved.")
        values = self._keep_off_links(info, values, current)
        values = self._ledger_tags(info, values, actor)
        cleaned = self.clean(info, values, creating=False)
        self._keep_from_link(info, cleaned, current)
        self._check_ledger(info, cleaned, current, record_id)
        self._check_price(info, cleaned, current)
        self._check_refund(info, cleaned, current, record_id)
        self._check_linked_stock_in(info, cleaned, current, record_id)
        self._check_required_when(info, dict(current, **cleaned), current)
        self._check_goes_with(info, dict(current, **cleaned), {k for k, v in cleaned.items() if current.get(k) != v})
        self._check_guard_when(info, dict(current, **cleaned),
                               {k: v for k, v in cleaned.items() if current.get(k) != v})
        self._check_date_order(info, dict(current, **cleaned))
        self._check_on_order(info, cleaned, current)
        self._check_plan_words(info, dict(current, **cleaned))
        self._check_nesting(info, record_id, cleaned)
        self._check_pair(info, record_id, dict(current, **cleaned))
        self._check_link_rules(info, dict(current, **cleaned))
        self._choose_batch(info, cleaned, current, actor)
        changed = {k: v for k, v in cleaned.items() if current.get(k) != v}
        if changed:
            self._check_moves(info, record_id, current, changed)
            self._check_rule_dependents(info, record_id, current, changed)
            self._check_takes_from(info, changed, current, record_id)
        kept = self._unit_owner(info)
        if kept is not None and kept[2] in changed and not self.changing_unit:
            raise ValidationError({kept[2]: "is the unit this was saved in, so it can't be changed."})
        rule = info.table.unit_change
        if rule and rule["unit"] in changed and not self.changing_unit and self._has_unit_history(info, record_id):
            raise ValidationError({rule["unit"]: "can't be typed over once stock is recorded, because amounts already "
                                                 "saved would change meaning. Use Change unit on the item's page: "
                                                 "it converts them, or starts again from a count."})
        total = info.table.total
        if total and total["link"] in changed and self._has_movements(info, record_id):
            raise ValidationError({total["link"]: "can't change once stock in or out is recorded for this "
                                                  "batch. Record it as used or given away here, and as bought "
                                                  "on the other item."})
        derived = self._derived(info) & set(changed)
        if derived:
            raise ValidationError({c: "is worked out from its batches. Change a batch, or record stock in "
                                      "or out." for c in derived})
        if not changed:
            return {}
        adjusts = info.table.adjusts
        in_order = self._outs_with_stock(info, current, record_id) if adjusts and any(
            k in changed for k in (adjusts["link"], adjusts["amount"], adjusts["direction"],
                                   adjusts.get("dated_by"))) else None
        stored = {k: v for k, v in changed.items() if info.table.columns[k].type != "links"}
        assignments = dict(stored, updated_at=self.clock())
        if actor == "person" or actor.startswith("user:"):  # a person, signed in or not (0309)
            assignments["edited_by_person"] = 1
        self.conn.execute(
            f"UPDATE {info.name} SET {', '.join(f'{k} = ?' for k in assignments)} WHERE id = ?",
            list(assignments.values()) + [record_id])
        self._write_links(info, record_id, changed)
        self._audit(actor, "update", info, record_id, {k: current.get(k) for k in changed}, changed)
        from dashboard.core import samples
        samples.follow(self, info, record_id, changed, actor)
        rule = info.table.adjusts
        if rule and any(k in changed for k in (rule["link"], rule["amount"], rule["direction"])):
            problem = self._unit_kept_problem(info, current)  # saved in an earlier unit (decision 0163)
            if problem and self._effect(info, current):
                raise ValidationError({rule["amount"]: problem})
            old, new = self._effect(info, current), self._effect(info, self._row(info, record_id))
            if old and new and old[0] == new[0]:
                self._shift(info, new[0], new[1] - old[1], actor, undoing=False)  # one net change
            else:
                self._adjust(info, current, -1, actor)
                self._adjust(info, self._row(info, record_id), +1, actor)
        if in_order:
            dated = adjusts.get("dated_by")
            self._check_outs_keep_stock(info, in_order, dated if dated in changed else adjusts["amount"])
        if info.table.total:
            link = info.table.total["link"]
            self._retotal(info, current.get(link), actor)
            if changed.get(link, current.get(link)) != current.get(link):
                self._retotal(info, changed[link], actor)
        if info.table.takes_from:  # its own Stock out follows the change, once, in this same save (decision 0182)
            from dashboard.core import takes_from
            takes_from.follow(self, info, record_id, current, changed, actor)
        return {k: [current.get(k), v] for k, v in changed.items()}

    def _check_takes_from(self, info: TableInfo, values: dict, current: dict | None, record_id: int | None) -> None:
        """Taken from Stock (decision 0182): an entry's own Stock out is filled in only by the program, a Stock out
        taken for an entry changes only through it, and a food is chosen for one Stock item only."""
        from dashboard.core import takes_from
        rule = info.table.takes_from
        if rule and rule["link"] in values and not self.taking_stock and \
                values[rule["link"]] != (current or {}).get(rule["link"]):
            raise ValidationError({rule["link"]: takes_from.FILLED_IN})
        if current is not None:
            takes_from.guard_change(self, info, record_id, values)
        takes_from.check_choice(self, info, dict(current or {}, **values), record_id)

    def _check_moves(self, info: TableInfo, record_id: int | None, current: dict | None, changed: dict) -> None:
        """One reminder per policy (decision 0117): no second reminder, and no edit of a record that no longer reminds."""
        from dashboard.core import reminder_moves
        reminder_moves.check_write(self, info, record_id, current, changed)

    def _dependents(self, info: TableInfo, every: bool = False):
        """Yield (other table info, column) for every link column that points at `info`."""
        for other in (self._every if every else self.registry).values():
            for column in other.table.columns.values():
                if column.type == "link" and target_table(other.module.name, column) == info.name:
                    yield other, column

    def delete(self, name: str, record_id: int, actor: str = "person") -> None:
        """Mark a record as deleted (it stays in history and can be restored).

        Records that link to it are handled as their column says: 'restrict' refuses,
        'cascade' deletes them too, 'clear' empties the link.
        """
        self._check_actor(actor)
        info = self.info(name)
        with db.transaction(self.conn):
            self._delete(info, record_id, actor, set(), f"{info.name}:{record_id}")

    def _delete(self, info: TableInfo, record_id: int, actor: str, seen: set, root: str) -> None:
        """Delete one record and what its links say should go with it.

        Everything deleted or cleared along with the record is tagged with `root` (the record the
        person deleted), so restoring that record brings it all back (decision 0050)."""
        if (info.name, record_id) in seen:
            return
        seen.add((info.name, record_id))
        row = self._row(info, record_id)
        from dashboard.core import reminder_moves  # the earlier record of a moved reminder is kept (0117)
        reminder_moves.check_delete(self, info, record_id, direct=root == f"{info.name}:{record_id}")
        from dashboard.core import records_ledger_money_back as money_back  # a linked entry stays (decision 0161)
        if money_back.blocks_delete(self.registry, info, record_id, self.conn):
            raise ValidationError({"delete": money_back.UNDO_FIRST})
        from dashboard.core import takes_from  # a Stock out taken for food put out goes with its entry (0182)
        takes_from.guard_delete(self, info, record_id, direct=root == f"{info.name}:{record_id}")
        if info.table.takes_from:
            takes_from.delete_owned(self, info, row, actor, seen, root)
        blocking = []
        for other, column in self._dependents(info, every=True):
            ids = [r[0] for r in self.conn.execute(
                f"SELECT id FROM {other.name} WHERE {column.name} = ? AND deleted_at IS NULL", (record_id,))]
            if not ids:
                continue
            if column.on_delete == "restrict":
                blocking.append(f"{len(ids)} in {other.table.title}" if other.name in self.registry
                                else "something else that is kept")
            elif column.on_delete == "cascade":
                for child in ids:
                    self._delete(other, child, actor, seen, root)
            else:  # clear
                for child in ids:
                    self.conn.execute(f"UPDATE {other.name} SET {column.name} = NULL, updated_at = ? WHERE id = ?",
                                      (self.clock(), child))
                    self._audit(actor, "update", other, child, {column.name: record_id},
                                {column.name: None, "_cleared_with": root})
        if blocking:
            raise ValidationError({"delete": "cannot be deleted yet. These still point at it: " + ", ".join(blocking) +
                                   ". Change or delete those first."})
        rule = info.table.adjusts
        # Nothing to undo (its batch was deleted first and its link cleared): restoring must not add it again.
        kept = bool(rule and (self._effect(info, row) is None or
                              (table_name(info.module.name, rule["target"]), row[rule["link"]]) in seen))
        in_order = self._outs_with_stock(info, row, record_id) if root == f"{info.name}:{record_id}" else None
        self._adjust(info, row, -1, actor, skip=seen)
        now = self.clock()
        self.conn.execute(f"UPDATE {info.name} SET deleted_at = ?, updated_at = ? WHERE id = ?", (now, now, record_id))
        self._check_outs_keep_stock(info, in_order, "delete")
        # kept_effect: a stock movement deleted with its item still counts in the item's amount.
        self._audit(actor, "delete", info, record_id, None, {"with": root, "kept_effect": kept})
        if info.table.total:
            self._retotal(info, row.get(info.table.total["link"]), actor)

    def restore(self, name: str, record_id: int, actor: str = "person") -> None:
        """Bring back a deleted record, with everything that was deleted or cleared along with it."""
        self._check_actor(actor)
        info = self.info(name)
        with db.transaction(self.conn):
            self._restore(info, record_id, actor)

    def _restore(self, info: TableInfo, record_id: int, actor: str) -> None:
        """`restore` inside a transaction the caller has already started."""
        row = self._row(info, record_id, include_deleted=True)
        if not row["deleted_at"]:
            return
        from dashboard.core import erase  # erased for good: nothing is left to bring back (decision 0335)
        if problem := erase.restore_problem(self, info, row):
            raise ValidationError({"restore": problem})
        from dashboard.core import takes_from  # a Stock out taken for food put out comes back with it (0182)
        if info.table.adjusts and takes_from.ever_owned(self, info, record_id):
            raise ValidationError({"restore": takes_from.OWNED_RESTORE})
        for column in info.table.columns.values():  # it can't come back pointing at something deleted
            if column.type == "link" and row.get(column.name) is not None:
                target = self.registry.get(target_table(info.module.name, column))
                linked = self.conn.execute(f"SELECT deleted_at FROM {target.name} WHERE id = ?",
                                           (row[column.name],)).fetchone() if target else None
                if linked is not None and linked["deleted_at"]:
                    raise ValidationError({"restore": f"needs its “{self._label(info, column.name)}” back "
                                           f"first: restore that record in {target.table.title}, and this "
                                           f"one comes back with it."})
        if info.table.total and (problem := self._unit_kept_problem(info, row)):  # decision 0163
            raise ValidationError({"restore": f"can't be done: this batch {problem}"})
        self._check_ledger_restore(info, row, record_id)
        self._check_restored_out_had_stock(info, row)
        if self.link_rule_problems(info, row):  # its linked record changed since (decision 0120)
            raise ValidationError({"restore": "can't be done: a record it links to has changed so that this "
                                              "entry no longer fits it. Add a new entry instead."})
        clash = self.pair_problems(info, record_id, row)
        if clash:  # the same two places were joined again since: keep that one (decision 0103)
            raise ValidationError({"restore": "can't be done: these two are joined again already, by another "
                                              "record. Change that one instead."})
        self._restore_one(info, record_id, actor)
        key = f"{info.name}:{record_id}"
        for other, other_id in self._coming_back(info, record_id, key):
            self._restore_one(other, other_id, actor)
        for entry in self.conn.execute(
                "SELECT table_name, record_id, before FROM core__audit WHERE action = 'update' "
                "AND json_extract(after, '$._cleared_with') = ?", (key,)).fetchall():
            other = self._every.get(entry["table_name"])
            if other is None:
                continue
            for column, value in json.loads(entry["before"]).items():
                if self._link_gone(other, column, value):  # what it linked to did not come back (0335)
                    continue
                self.conn.execute(f"UPDATE {other.name} SET {column} = ?, updated_at = ? "
                                  f"WHERE id = ? AND {column} IS NULL", (value, self.clock(), entry["record_id"]))
                self._audit(actor, "update", other, entry["record_id"], {column: None}, {column: value})

    def _coming_back(self, info: TableInfo, record_id: int, root: str) -> list[tuple[TableInfo, int]]:
        """The records deleted along with `root` (just restored) that come back with it.

        One that was erased for good stays out, and so does any whose link points at a record that is not live once
        this restore is done, at any depth: nothing comes back attached to an erased or deleted record (0335)."""
        from dashboard.core import erase
        coming: dict[tuple[str, int], dict] = {}
        for entry in self.conn.execute(
                "SELECT table_name, record_id FROM core__audit WHERE action = 'delete' AND id IN ("
                "SELECT MAX(id) FROM core__audit WHERE action = 'delete' GROUP BY table_name, record_id) "
                "AND json_extract(after, '$.with') = ? AND NOT (table_name = ? AND record_id = ?)",
                (root, info.name, record_id)).fetchall():
            other = self._every.get(entry["table_name"])
            if other is None or self._pair_taken(other, entry["record_id"]):
                continue
            row = self.conn.execute(f"SELECT * FROM {other.name} WHERE id = ?", (entry["record_id"],)).fetchone()
            if row is not None and row["deleted_at"] and not erase.restore_problem(self, other, dict(row)):
                coming[(other.name, row["id"])] = dict(row)
        left_out = True
        while left_out:  # leaving one out can leave out what links to it, until nothing more changes
            left_out = [key for key, row in coming.items() if any(
                column.type == "link" and self._link_gone(self._every[key[0]], column.name, row.get(column.name),
                                                          coming)
                for column in self._every[key[0]].table.columns.values())]
            for key in left_out:
                del coming[key]
        return [(self._every[name], number) for name, number in coming]

    def _link_gone(self, info: TableInfo, column: str, value, coming=()) -> bool:
        """True if this link's value is a deleted record that is not among those `coming` back."""
        declared = info.table.columns.get(column)
        if value is None or declared is None or declared.type != "link":
            return False
        target = self._every.get(target_table(info.module.name, declared))
        if target is None or (target.name, value) in coming:
            return False
        row = self.conn.execute(f"SELECT deleted_at FROM {target.name} WHERE id = ?", (value,)).fetchone()
        return row is not None and bool(row["deleted_at"])

    def _pair_taken(self, info: TableInfo, record_id: int) -> bool:
        """True if bringing back this joining record would join a pair that is joined again already."""
        if not info.table.pair:
            return False
        row = self.conn.execute(f"SELECT * FROM {info.name} WHERE id = ?", (record_id,)).fetchone()
        return row is not None and bool(self.pair_problems(info, record_id, dict(row)))

    def _restore_one(self, info: TableInfo, record_id: int, actor: str) -> None:
        row = self.conn.execute(f"SELECT * FROM {info.name} WHERE id = ?", (record_id,)).fetchone()
        if row is None or not row["deleted_at"]:
            return
        last = self.conn.execute("SELECT after FROM core__audit WHERE action = 'delete' AND table_name = ? "
                                 "AND record_id = ? ORDER BY id DESC LIMIT 1", (info.name, record_id)).fetchone()
        kept = bool(last and last["after"] and json.loads(last["after"]).get("kept_effect"))
        self.conn.execute(f"UPDATE {info.name} SET deleted_at = NULL, updated_at = ? WHERE id = ?",
                          (self.clock(), record_id))
        self._audit(actor, "restore", info, record_id, None, None)
        if not kept:
            self._adjust(info, self._row(info, record_id), +1, actor)
        if info.table.total:
            self._retotal(info, row[info.table.total["link"]], actor)
