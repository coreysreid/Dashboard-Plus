"""Work out what is running low, what expires soon, how many days of supplies are on hand, and what is worth filling in."""
from __future__ import annotations

import math
import re
import sqlite3
import string
from dataclasses import dataclass, field
from typing import NamedTuple
from datetime import date
from urllib.parse import urlencode

from dashboard.core import dates, db, naming, reminder_moves, samples, schema, settings, units_custom
from dashboard.core.records import TableInfo
from dashboard.core.units import unit_for

PEOPLE_TABLE = "people__people"


@dataclass
class WatchItem:
    """One record that needs attention."""
    table: str
    record_id: int
    name: str
    detail: str
    sort_key: float


@dataclass
class Household:
    people: int | None
    pets: int
    source: str  # where the people count came from, in plain words


@dataclass
class Supply:
    """Days of cover for one supply (for example water)."""
    table: str
    title: str
    unit: str
    total: float
    daily_need: float
    days: float | None
    target_days: float
    shortfall: float
    working: str
    needs_household: bool = False
    label: str = "supplies"
    rows: int = 0
    basis: str = ""  # the daily amounts the estimate assumes, e.g. "3 litres per person a day, 1 per pet"
    not_counted: float = 0  # amount that matches but is left out by `counts_only` (e.g. water for flushing)
    wrong_unit: list = field(default_factory=list)  # names of rows recorded in another unit (e.g. bottles)
    notes: list[str] = field(default_factory=list)
    items: list = field(default_factory=list)  # every SupplyRow behind the total, counted or left out (0109)
    household: Household | None = None  # the people and pets count the daily need was worked out from
    who: str = ""  # who the days are for, "3 people and 1 pet", when the household size is known (decision 0213)
    kept_at: list = field(default_factory=list)  # where the counted amount is kept, by place path (decision 0213)
    kept_unknown: bool = False  # some of the counted amount has no place recorded


def _name_column(info: TableInfo) -> str | None:
    texts = [c for c in info.table.columns.values() if c.type == "text" and not c.sensitive]
    required = [c for c in texts if c.required]
    chosen = (required or texts or [None])[0]
    return chosen.name if chosen else None


def _name(info: TableInfo, row, conn=None, registry=None, leave_out=()) -> str:
    mark = " (sample)" if samples.is_sample(row) else ""  # never taken for a real one (decision 0411)
    if conn is not None and info.table.record_name:
        return naming.record_name(conn, registry, info, row, leave_out=leave_out) + mark  # "Kidney beans, 3 tins"
    column = _name_column(info)
    value = row[column] if column else None
    return (str(value) if value not in (None, "") else f"{info.table.title} #{row['id']}") + mark


def _number(value) -> str:
    text = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return text or "0"


def _with_unit(value, unit: str) -> str:
    return f"{_number(value)} {unit_for(value, unit)}" if unit else _number(value)


@dataclass
class DatedItem(WatchItem):
    """A record whose date is past or coming up; `sort_key` is the days left (decision 0413)."""
    when: str = "later"  # "overdue", "this_week" (today and the six days after) or "later"
    chore: bool = False  # a routine job, listed apart
    important: bool = False  # comes first among those as late: a safety check, a treatment, insurance or a bill


def _when(days: float) -> str:
    return "overdue" if days < 0 else "this_week" if days < 7 else "later"


def low_and_getting_low(conn: sqlite3.Connection, registry: dict[str, TableInfo]) -> tuple[list[WatchItem], list[WatchItem]]:
    """(records below their minimum, biggest shortfall first; records exactly at it, A to Z), from one read. At the
    minimum is said before it runs out, never counted as running low (decision 0412)."""
    items, at_limit = [], []
    for info in registry.values():
        rule = info.table.watch.get("running_low")
        if not rule:
            continue
        q, m = rule["quantity"], rule["minimum"]
        rows = conn.execute(
            f"SELECT * FROM {info.name} WHERE deleted_at IS NULL AND {m} IS NOT NULL AND {m} > 0 "
            f"AND COALESCE({q}, 0) <= {m}")
        for row in rows:
            have, want = row[q] or 0, row[m]
            unit = ((row[rule["unit_from"]] if rule.get("unit_from") else "") or info.table.columns[q].unit or "").strip()
            (at_limit if have == want else items).append(WatchItem(
                info.name, row["id"], _name(info, row),
                f"{_with_unit(have, unit)} left, keep at least {_with_unit(want, unit)}", -(want - have)))
    return tuple(sorted(found, key=lambda i: (i.sort_key, i.name)) for found in (items, at_limit))


def running_low(conn: sqlite3.Connection, registry: dict[str, TableInfo]) -> list[WatchItem]:
    """Records whose quantity is below their minimum, biggest shortfall first."""
    return low_and_getting_low(conn, registry)[0]


def expiring(conn: sqlite3.Connection, registry: dict[str, TableInfo], today: date | None = None,
             until: date | None = None, only: set[str] | None = None) -> list[DatedItem]:
    """Records whose date is past or within the warning window, soonest first. `until` ends the window on that day
    instead of the list's own warning days (My views' due table reads a whole calendar month, decision 0187).
    `only` reads just those lists, so a caller that keeps a few never asks the others (decision 0199)."""
    today = today or date.today()
    style = dates.household_style(conn)
    items = []
    for info in registry.values():
        rule = info.table.watch.get("expiring")
        if not rule or (only is not None and info.name not in only):
            continue
        col, warn = rule["date"], rule["warn_days"]
        positive = f" AND {rule['only_positive']} > 0" if rule.get("only_positive") else ""  # used up: no warning
        clause, values = _where_sql(info, rule.get("where", {}))  # e.g. only loans still out (decision 0072)
        clause += reminder_moves.silent_clause(info.name)  # a reminder moved to another list (decision 0117)
        rows = db.kept_rows(conn, f"SELECT * FROM {info.name} WHERE deleted_at IS NULL AND {col} IS NOT NULL "
                            f"AND {col} != ''{positive}{clause}", values)
        for row in rows:
            try:
                when = date.fromisoformat(row[col])
            except ValueError:
                continue
            days = (when - today).days
            if (when > until) if until is not None else (days > warn):
                continue
            detail = _due_words(rule.get("wording", "expires"), what_for(rule, row), when, days, style)
            items.append(DatedItem(info.name, row["id"], _name(info, row, conn, registry, (col,)), detail, days, _when(days),
                                   bool(rule.get("chore")), bool(rule.get("important"))))
    return sorted(items, key=lambda i: (i.sort_key, i.name))


@dataclass
class LateOrder(WatchItem):
    """An order still on order after its expected day (decision 0410)."""
    supplier: str | None = None
    days_late: int = 0


def late_orders(conn: sqlite3.Connection, registry: dict[str, TableInfo], today: date | None = None) -> list[LateOrder]:
    """Orders past the day they were expected and not yet received or cancelled, latest first. It says how late, never
    why. An order whose item is in a list not in `registry` is told without the item's name."""
    from dashboard.core import on_order  # it reads records, which this file does not need to load
    today, style, found = today or date.today(), None, []
    for info in registry.values():
        rule = on_order.rule_of(info)
        if not rule:
            continue
        target = registry.get(schema.table_name(info.module.name, rule["target"]))
        supplier = info.table.columns.get("supplier")
        for row in db.kept_rows(conn, f"SELECT * FROM {info.name} WHERE deleted_at IS NULL AND {rule['status']} = 'ordered' "
                                      f"AND {rule['expected']} < ?", [today.isoformat()]):
            order = dict(row)
            late, name = on_order.days_late(order, rule, today), "An order"
            if not late:
                continue
            if target is not None:
                item = conn.execute(f"SELECT * FROM {target.name} WHERE id = ? AND deleted_at IS NULL",
                                    (order[rule["item"]],)).fetchone()
                if item is None:
                    continue
                name = _name(target, item)
            style = style or dates.household_style(conn)
            who = order.get("supplier") if supplier is not None and not supplier.sensitive else None
            words = on_order.amount_words(order[rule["amount"]], order.get(rule["unit"]))
            found.append(LateOrder(info.name, order["id"], name, f"{words}{f' from {who}' if who else ''}, "
                                   f"{on_order.when_words(order, rule, style, today)}", -late, who or None, late))
    return sorted(found, key=lambda i: (i.sort_key, i.name))


@dataclass
class First:
    """The one thing to look at first on Needs attention (decision 0413)."""
    href: str
    name: str
    detail: str
    kind: str  # "late", "expiring", "low" or "supply"
    item: object


def by_urgency(dated: list[DatedItem]) -> dict[str, list[DatedItem]]:
    """`dated` as overdue, this_week and later, soonest first, with the routine chores of every date apart."""
    found = {"overdue": [], "this_week": [], "later": [], "chores": []}
    for item in dated:
        found["chores" if item.chore else item.when].append(item)
    return found


def look_first(dated: list[DatedItem], late: list[LateOrder], supplies: list[Supply], low: list[WatchItem]) -> First | None:
    """What to look at first, by a rule the page states and never a guess: an important thing overdue, anything else
    overdue, supplies below their aim, an important thing due this week, anything else due this week, what is running
    low, then an overdue chore. Within each, the longest overdue or soonest due. None when nothing presses."""
    ranked = [((0 if i.important else 1) if i.when == "overdue" else 3 if i.important else 4, i.sort_key, "expiring", i)
              for i in dated if i.when != "later" and not i.chore]
    ranked += [(6, i.sort_key, "expiring", i) for i in dated if i.when == "overdue" and i.chore]
    ranked += [(1, i.sort_key, "late", i) for i in late]
    ranked += [(2, s.days, "supply", s) for s in supplies if s.days is not None and s.shortfall > 0]
    ranked += [(5, n, "low", i) for n, i in enumerate(low)]  # in its own order, biggest shortfall first
    if not ranked:
        return None
    _rank, _key, kind, item = min(ranked, key=lambda r: r[:2])
    if kind == "supply":
        return First(f"/supplies/{item.table}", item.label[:1].upper() + item.label[1:],
                     f"about {_number(round(item.days, 1))} days of cover, your aim is {_number(item.target_days)}", kind, item)
    return First(f"/t/{item.table}/{item.record_id}", item.name, item.detail, kind, item)


def other_tables(registry: dict[str, TableInfo]) -> list[TableInfo]:
    """The lists whose watched date is not a due date for Things to do: a use-by date (Household stock batches)."""
    return [info for info in registry.values() if isinstance(info.table.watch, dict)
            and info.table.watch.get("expiring") and info.table.watch["expiring"].get("wording") != "due"]


def kept_private(info: TableInfo) -> bool:
    """Whether a list's watched date is private: the list is private, or the date is a private detail (0120, 0121)."""
    return bool(info.table.private or info.table.columns[info.table.watch["expiring"]["date"]].sensitive)


def other_dates(conn: sqlite3.Connection, registry: dict[str, TableInfo], today: date, until: date,
                with_private: bool = False) -> list[WatchItem]:
    """Needs attention's watched dates that are not Things to do's due dates (a use-by date), up to `until`, past
    ones included, soonest first. A private list or private date is left out unless `with_private`: This week at
    a glance never reads one (0179); My views' due table only counts it until a pressed Show (0187)."""
    wanted = {info.name for info in other_tables(registry) if with_private or not kept_private(info)}
    return expiring(conn, registry, today, until=until, only=wanted) if wanted else []


def coming_up(conn: sqlite3.Connection, registry: dict[str, TableInfo], info: TableInfo, record_id: int,
              today: date | None = None, limit: int | None = 3) -> list[WatchItem]:
    """What is next or due for one record, soonest first, for the top of its page (decision 0148): its own watched
    date, such as a pet's vaccinations, and those of the records that link straight to it, such as the pet's flea
    treatment. Any distance ahead counts, not only the Needs attention window. A private list or a private date is
    never read here: it stays behind its own Show. `limit=None` returns every date (decision 0168)."""
    today = today or date.today()
    style = dates.household_style(conn)
    items = []
    for other in registry.values():
        rule = other.table.watch.get("expiring")
        if not rule or other.table.private or other.table.columns[rule["date"]].sensitive:
            continue
        links = [c.name for c in other.table.columns.values() if c.type == "link"
                 and schema.target_table(other.module.name, c) == info.name] if other.name != info.name else ["id"]
        col = rule["date"]
        positive = f" AND {rule['only_positive']} > 0" if rule.get("only_positive") else ""
        clause, values = _where_sql(other, rule.get("where", {}))
        clause += reminder_moves.silent_clause(other.name)
        for link in links:
            rows = conn.execute(f"SELECT * FROM {other.name} WHERE deleted_at IS NULL AND {link} = ? "
                                f"AND {col} IS NOT NULL AND {col} != ''{positive}{clause}", [record_id, *values])
            for row in rows:
                try:
                    when = date.fromisoformat(row[col])
                except ValueError:
                    continue
                days = (when - today).days
                own = other.name == info.name  # the record's own date sits beside its label, so no "what" is needed
                what = "" if own else what_for(rule, row)
                detail = _due_words(rule.get("wording", "expires"), what, when, days, style)
                name = "" if own else _name(other, row, conn, registry, (col, link))
                items.append(WatchItem(other.name, row["id"], name, detail, days))
    return sorted(items, key=lambda i: (i.sort_key, i.name))[:limit]


def what_for(rule: dict, row) -> str:
    """What a due date is about for this row: the first `what_when` whose filter it matches, else `what` (0117)."""
    for option in rule.get("what_when", ()):
        if all(row[k] == v for k, v in option["where"].items()):
            return option["what"]
    return rule.get("what", "")


def _where_sql(info: TableInfo, filters: dict) -> tuple[str, list]:
    """SQL for equality filters like { status = "out" }. A blank yes/no counts as no, as the form shows it."""
    clause, values = "", []
    for name, value in filters.items():
        if info.table.columns[name].type == "boolean":
            clause += f" AND COALESCE({name}, 0) = ?"
            values.append(int(value))
        else:
            clause += f" AND {name} = ?"
            values.append(value)
    return clause, values


def _due_words(wording: str, what: str, when: date, days: int, style: str = dates.DAY_FIRST) -> str:
    """How a date reads under Needs attention: "expires …" for use-by dates, "due …" for things to do."""
    plural = lambda n: f"{n} day{'s' if n != 1 else ''}"  # noqa: E731
    if wording == "due":
        if days < 0:
            words = f"overdue since {dates.show(when, style)} ({plural(-days)} ago)"
        elif days == 0:
            words = "due today"
        else:
            words = f"due {dates.show(when, style)} (in {plural(days)})"
    elif days < 0:
        words = f"expired {dates.show(when, style)} ({plural(-days)} ago)"
    elif days == 0:
        words = "expires today"
    else:
        words = f"expires {dates.show(when, style)} (in {plural(days)})"
    return f"{what} {words}" if what else words


def household(conn: sqlite3.Connection, registry: dict[str, TableInfo]) -> Household:
    """How many people and pets the household has, for days-of-cover sums."""
    pets = int(settings.get(conn, "household.pets", 0) or 0)
    if "pets__pets" in registry:  # the Pets module is switched on: count the pets recorded there
        pets = db.kept_rows(conn, f"SELECT COUNT(*) FROM pets__pets WHERE deleted_at IS NULL{samples.REAL}")[0][0]
    info = registry.get(PEOPLE_TABLE)
    if info and "lives_here" in info.table.columns:
        count = db.kept_rows(conn, f"SELECT COUNT(*) FROM {PEOPLE_TABLE} WHERE deleted_at IS NULL AND lives_here = 1{samples.REAL}"
                             )[0][0]
        if count:
            return Household(count, pets, "people marked as living here")
    people = settings.get(conn, "household.people")
    if people:
        return Household(int(people), pets, "the household size from setup")
    return Household(None, pets, "not set yet")


@dataclass
class SupplyRow:
    """One record a `supply` rule looked at, and whether its amount was added up (the working behind Home's days)."""
    record_id: int
    name: str
    amount: float | None  # None: no amount recorded (unknown, never zero)
    unit: str | None
    answer: object  # the stored `counts_only` answer (for water: safe to drink now), None if not answered
    counted: float  # what this row adds to the total: its amount when counted, otherwise 0
    status: str  # "counted", "no_amount", "not_counted" (counts_only says no or is blank) or "wrong_unit"
    updated_at: str = ""
    each: float = 1.0  # how much of the supply's unit one of its own is: 1.5 for bottles of 1.5 L


def size_each(unit: str | None, sizes: dict) -> float | None:
    """How much of the supply's unit one of these holds, read from a size in the unit (decision 0271):
    "bottles of 1.5 L" -> 1.5, "600 ml bottles" -> 0.6, "10 litre casks" -> 10. None without exactly one size."""
    if not sizes or not unit:
        return None
    text = unit.strip().lower()
    if len(re.findall(r"\d+(?:[.,]\d+)?", text)) != 1:  # "24 x 600 ml" is a slab, not one bottle: left out
        return None
    words = "|".join(re.escape(w) for w in sorted(sizes, key=len, reverse=True))
    found = re.findall(rf"(\d+(?:[.,]\d+)?)\s*({words})(?![a-z])", text)
    if len(found) != 1:
        return None
    number, word = found[0]
    return round(float(number.replace(",", ".")) * sizes[word], 6) or None


def supply_each(conn: sqlite3.Connection, info: TableInfo, rule: dict, unit: str | None, record_id) -> float | None:
    """How much of the supply's unit one of these holds: by the size in its unit, else by a standard conversion or one
    the household added, for this item or for everything (decision 0383). None when nobody has said."""
    each = size_each(unit, rule.get("sized_units") or {})
    if each is None and rule.get("sized_units"):
        times = units_custom.load(conn).factor(unit, rule["unit"], (info.name, record_id))
        each = float(times) if times is not None else None
    return each


def supply_rows(conn: sqlite3.Connection, info: TableInfo, rule: dict) -> list[SupplyRow]:
    """Every record a supply rule looks at, each sorted into counted or left out, in one read (decision 0109)."""
    filters = rule["where"]
    clause = "".join(f" AND {name} = ?" for name in filters)
    only = rule.get("counts_only") or {}
    accepted = None
    if rule.get("unit_from"):
        # Only rows in the supply's own unit are added up; "6 bottles" is not 6 litres.
        accepted = {"", rule["unit"].lower(), rule["unit"].lower().rstrip("s"), *rule.get("unit_words", [])}
    name_column = _name_column(info) or "id"
    picked = ["id", f"{name_column} AS _name", f"{rule['quantity']} AS _amount", "updated_at"]
    if rule.get("unit_from"):
        picked.append(f"{rule['unit_from']} AS _unit")
    picked += [f"{name} AS _only_{i}" for i, name in enumerate(only)]
    rows = []
    for row in conn.execute(f"SELECT {', '.join(picked)} FROM {info.name} WHERE deleted_at IS NULL{samples.REAL}{clause} "
                            f"ORDER BY id", list(filters.values())):
        amount = None if row["_amount"] is None else float(row["_amount"])
        unit = row["_unit"] if rule.get("unit_from") else rule["unit"]
        answers = [row[f"_only_{i}"] for i in range(len(only))]
        each = 1.0
        if accepted is not None and (unit or "").strip().lower() not in accepted:
            each = supply_each(conn, info, rule, unit, row["id"])  # 12 "bottles of 1.5 L" are 18 litres
        if not all((a or 0) == int(v) for a, v in zip(answers, only.values())):
            status = "not_counted"
        elif each is None:
            status = "wrong_unit"
        elif amount is None:
            status = "no_amount"
        else:
            status = "counted"
        rows.append(SupplyRow(row["id"], str(row["_name"]), amount, unit, answers[0] if answers else None,
                              amount * each if status == "counted" else 0.0, status, row["updated_at"] or "",
                              each or 1.0))
    return rows


def supplies(conn: sqlite3.Connection, registry: dict[str, TableInfo]) -> list[Supply]:
    """Days of cover for every table with a `supply` rule, with the working shown."""
    home = household(conn, registry)
    results = []
    for info in registry.values():
        rule = info.table.watch.get("supply")
        if not rule:
            continue
        rows = supply_rows(conn, info, rule)
        count = len(rows)
        total = math.fsum(r.counted for r in rows)
        not_counted = math.fsum((r.amount or 0) * r.each for r in rows if r.status == "not_counted")
        wrong_unit = [f"{r.name} ({_number(r.amount or 0)} {r.unit})" for r in rows if r.status == "wrong_unit"]
        unit = rule["unit"]
        u = f" {unit}" if unit else ""
        basis = f"{_number(rule['per_person_per_day'])}{u} per person a day"
        if rule["per_pet_per_day"] and home.pets:
            basis += f", {_number(rule['per_pet_per_day'])} per pet"
        title = info.module.labels.get("tables", {}).get(info.table.name, {}).get("title") or info.table.title
        if home.people is None:
            results.append(Supply(info.name, title, unit, total, 0, None, rule["target_days"], 0,
                                  "Tell the program how many people live here to work out days of cover.",
                                  needs_household=True, rows=count, label=rule["label"], basis=basis,
                                  not_counted=not_counted, wrong_unit=wrong_unit, items=rows, household=home))
            continue
        need = home.people * rule["per_person_per_day"] + home.pets * rule["per_pet_per_day"]
        target = rule["target_days"]
        who = f"{home.people} {'person' if home.people == 1 else 'people'}"
        if home.pets and rule["per_pet_per_day"]:
            who += f" and {home.pets} pet{'s' if home.pets != 1 else ''}"
        if need <= 0:
            results.append(Supply(info.name, title, unit, total, 0, None, target, 0,
                                  "The daily need works out as zero, so days of cover cannot be calculated.", rows=count,
                                  label=rule["label"], basis=basis, not_counted=not_counted, wrong_unit=wrong_unit,
                                  items=rows, household=home))
            continue
        days = total / need
        kept_at, kept_unknown = where_kept(conn, registry, info, rule, rows)
        shortfall = max(0.0, target * need - total)
        working = (f"{_number(total)}{u} on hand ÷ {_number(need)}{u} a day for {who} "
                   f"= about {_number(round(days, 1))} days (aim: {_number(target)} days).")
        notes = ["The daily figures are a starting point. Your local authority's advice comes first."]
        if wrong_unit:
            sized = " or its unit gives each one's size, like bottles of 1.5 L, or you say what one holds in My own conversions" if rule.get("sized_units") else ""
            notes.insert(0, f"Not counted until its total is entered in {unit}{sized}: {', '.join(wrong_unit)}.")
        if not_counted:
            notes.insert(0, f"Not counted: {_number(not_counted)}{u} not marked as {rule['label']} "
                            f"(for example water for washing or flushing).")
        results.append(Supply(info.name, title, unit, total, need, days, target, shortfall, working,
                              rows=count, notes=notes, label=rule["label"], basis=basis, not_counted=not_counted,
                              wrong_unit=wrong_unit, items=rows, household=home, who=who, kept_at=kept_at,
                              kept_unknown=kept_unknown))
    return results


def where_kept(conn: sqlite3.Connection, registry: dict[str, TableInfo], info: TableInfo, rule: dict,
               rows: list[SupplyRow]) -> tuple[list[str], bool]:
    """Where the counted amount is kept, as place paths in name order, and whether some of it has no place (0213).

    A row with batches that still hold something (a stock item's batches) is kept where those batches are; a row
    without any is kept at its own `kept_at` place. Only counted rows are read, never water left out of the count."""
    column = rule.get("kept_at")
    counted = [r.record_id for r in rows if r.status == "counted" and (r.amount or 0) > 0]
    if not column or not counted:
        return [], False
    marks = ",".join("?" * len(counted))
    places: set[int] = set()
    unknown = False
    batched: set[int] = set()
    places_table = schema.target_table(info.module.name, info.table.columns[column])
    for other in registry.values():  # batches that add up into this table and say where they are
        total, theirs = other.table.total, other.table.columns.get(column)
        if not total or schema.table_name(other.module.name, total["target"]) != info.name or theirs is None \
                or theirs.type != "link" or schema.target_table(other.module.name, theirs) != places_table:
            continue
        for row in conn.execute(f"SELECT {total['link']} AS owner, {column} AS place FROM {other.name} "
                                f"WHERE deleted_at IS NULL AND {total['amount']} > 0 AND {total['link']} IN ({marks})",
                                counted):
            batched.add(row["owner"])
            if row["place"] is None:
                unknown = True
            else:
                places.add(int(row["place"]))
    rest = [i for i in counted if i not in batched]
    if rest:
        for row in conn.execute(f"SELECT {column} AS place FROM {info.name} WHERE id IN "
                                f"({','.join('?' * len(rest))})", rest):
            if row["place"] is None:
                unknown = True
            else:
                places.add(int(row["place"]))
    names = []
    for place_id in places:
        name = naming.linked_name(conn, registry, info, info.table.columns[column], place_id)
        if name:
            names.append(name)
        else:
            unknown = True
    return sorted(names, key=str.lower), unknown


@dataclass
class Gap:
    """A detail worth filling in, asked as a question, with where to fill it in."""
    table: str
    record_id: int | None
    message: str
    fix: str  # the page where the detail can be added


def _blank(value) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _filter_value(value):
    return int(value) if isinstance(value, bool) else value


def _show(info: TableInfo, registry: dict[str, TableInfo], conn: sqlite3.Connection, column: str, value) -> str:
    """A value as a person would read it inside a gap message."""
    col = info.table.columns[column]
    if _blank(value):
        return "(not filled in)"
    if col.type == "choice":
        return next((c.label for c in col.choices if c.key == value), str(value))
    if col.type == "boolean":
        return "yes" if int(value) else "no"
    if col.type == "link":
        target = registry.get(schema.target_table(info.module.name, col))
        row = conn.execute(f"SELECT * FROM {target.name} WHERE id = ?", (value,)).fetchone() if target else None
        if target is None:
            return "(in another list)"  # a part this reader may not see: never its name (decision 0067)
        return _name(target, row) if row is not None else "(deleted)"
    if col.type in ("integer", "decimal", "measure"):
        return _number(value)
    return str(value)


def gaps(conn: sqlite3.Connection, registry: dict[str, TableInfo]) -> list[Gap]:
    """Details worth filling in, from every table's `gaps` rules, in the order they are declared."""
    found = []
    for info in registry.values():
        # A link to a sample is as good as blank: a sample clinic is nobody to call (decision 0411). Every rule of a
        # list asks for the same columns, so they share one read.
        asked = [info.table.columns.get(rule.get("missing", "")) for rule in info.table.watch.get("gaps", [])]
        into = {c.name: schema.target_table(info.module.name, c) for c in asked if c is not None and c.type == "link"}
        into = {name: target for name, target in into.items() if target in registry}
        also = "".join(f", (SELECT l.review_status FROM {target} l WHERE l.id = {info.name}.{name}) AS _linked_{name}"
                       for name, target in into.items())
        for rule in info.table.watch.get("gaps", []):
            if "none" in rule:
                filters = rule["none"]
                clause = "".join(f" AND {name} = ?" for name in filters)
                exists = conn.execute(f"SELECT 1 FROM {info.name} WHERE deleted_at IS NULL{samples.REAL}{clause} LIMIT 1",
                                      [_filter_value(v) for v in filters.values()]).fetchone()
                if not exists:
                    prefill = urlencode({k: ("yes" if v is True else "" if v is False else v) for k, v in filters.items()})
                    found.append(Gap(info.name, None, rule["message"],
                                     f"/t/{info.name}/new" + (f"?{prefill}" if prefill else "")))
                continue
            filters = rule["where"]
            clause = "".join(f" AND {name} = ?" for name in filters)
            rows = [r for r in db.kept_rows(conn, f"SELECT *{also} FROM {info.name} WHERE deleted_at IS NULL{clause} ORDER BY id",
                                            [_filter_value(v) for v in filters.values()]) if not samples.is_sample(r)]
            if "missing_all" in rule:
                paths = rule["missing_all"]
                link, _, first_field = paths[0].partition(".")
                target = registry.get(schema.target_table(info.module.name, info.table.columns[link]))
                if target is None:
                    continue
                seen: set[int] = set()
                for row in rows:
                    person_id = row[link]
                    if person_id is None or person_id in seen:
                        continue
                    linked = conn.execute(f"SELECT * FROM {target.name} WHERE id = ? AND deleted_at IS NULL",
                                          (person_id,)).fetchone()
                    if linked is not None and all(_blank(linked[path.partition(".")[2]]) for path in paths):
                        seen.add(person_id)
                        found.append(Gap(info.name, row["id"], _message(info, registry, conn, rule, row),
                                         f"/t/{target.name}/{person_id}?mode=edit#f-{first_field}"))
                continue
            link, _, field_name = rule["missing"].rpartition(".")
            target = None
            if link:
                target = registry.get(schema.target_table(info.module.name, info.table.columns[link]))
                if target is None:
                    continue
            elif info.table.columns[field_name].type in ("link", "links") and schema.target_table(
                    info.module.name, info.table.columns[field_name]) not in registry:
                continue  # a link into a list this reader may not see: even whether it is filled in stays hidden
            seen: set[str] = set()
            for row in rows:
                if target is None:
                    sample = field_name in into and row[f"_linked_{field_name}"] == samples.SAMPLE
                    if _blank(row[field_name]) or sample:
                        found.append(Gap(info.name, row["id"], _message(info, registry, conn, rule, row)
                                         + (" The one linked is a sample." if sample else ""),
                                         f"/t/{info.name}/{row['id']}?mode=edit#f-{field_name}"))
                    continue
                if row[link] is None:
                    continue
                linked = conn.execute(f"SELECT * FROM {target.name} WHERE id = ? AND deleted_at IS NULL",
                                      (row[link],)).fetchone()
                fix = f"/t/{target.name}/{row[link]}?mode=edit#f-{field_name}"  # straight to the form (0148)
                if linked is not None and _blank(linked[field_name]) and fix not in seen:
                    seen.add(fix)  # one question per person, even if they have several roles
                    found.append(Gap(info.name, row["id"], _message(info, registry, conn, rule, row),
                                     fix))
    return found


def _message(info, registry, conn, rule, row) -> str:
    names = {f for _, f, _, _ in string.Formatter().parse(rule["message"]) if f}
    fields = {name: _show(info, registry, conn, name, row[name]) for name in names}
    return rule["message"].format(**fields)


# The "Go back by" nudge (decision 0350): visits whose Go back by date is near or past, as a count only.
GO_BACK_TABLE, GO_BACK_COLUMN = "person_visits__visits", "follow_up"
GO_BACK_DISMISSED = "household.go_back_dismissed"  # {visit id: the Go back by date that was dismissed}


class GoBack(NamedTuple):
    """How many visits to go back to soon, and how many Go back by days have passed. Counts, never a name."""
    soon: int
    passed: int

    @property
    def total(self) -> int:
        return self.soon + self.passed


def go_back_open(conn: sqlite3.Connection, registry: dict[str, TableInfo], today: date,
                 days: int) -> list[tuple[int, int]]:
    """(visit id, days from today) for each visit not deleted whose Go back by date is today, past or within `days`,
    leaving out one dismissed for that same date. Only the Needs attention page reads this (the list is private: no
    helper, export, sheet, Home card or My views tile does); the caller shows counts only."""
    if GO_BACK_TABLE not in registry or days < 0:
        return []
    dismissed = settings.get(conn, GO_BACK_DISMISSED, {}) or {}
    found = []
    for row in db.kept_rows(conn, f"SELECT id, {GO_BACK_COLUMN} FROM {GO_BACK_TABLE} WHERE deleted_at IS NULL "
                                  f"AND {GO_BACK_COLUMN} IS NOT NULL AND {GO_BACK_COLUMN} != ''"):
        try:
            gap = (date.fromisoformat(row[GO_BACK_COLUMN]) - today).days
        except ValueError:
            continue
        if gap <= days and dismissed.get(str(row["id"])) != row[GO_BACK_COLUMN]:
            found.append((row["id"], gap))
    return found


def go_back_soon(conn: sqlite3.Connection, registry: dict[str, TableInfo], today: date, days: int) -> GoBack:
    """Counts of visits to go back to within `days` days, and of Go back by days that have passed (decision 0350)."""
    return go_back_counts(go_back_open(conn, registry, today, days))


def go_back_counts(found: list[tuple[int, int]]) -> GoBack:
    """The two counts for the visits go_back_open found."""
    return GoBack(sum(1 for _, gap in found if gap >= 0), sum(1 for _, gap in found if gap < 0))


def go_back_words(counts: GoBack) -> str:
    """The one calm line: no person, clinic, reason or date, and nothing for a count of zero."""
    parts = []
    if counts.soon:
        parts.append(f"{counts.soon} visit{'' if counts.soon == 1 else 's'} to go back to soon")
    if counts.passed:
        parts.append("1 visit's Go back by day has passed" if counts.passed == 1
                     else f"{counts.passed} visits' Go back by days have passed")
    return ", and ".join(parts)


def go_back_lines(found: list[tuple[int, int]]) -> list[dict]:
    """One line for each visit, soonest first, so each has its own Dismiss (decision 0385). A line names no person,
    clinic, reason or date; the visit's own page stays closed until Show."""
    return [{"id": visit, "href": f"/t/{GO_BACK_TABLE}/{visit}",
             "words": "A visit to go back to soon" if gap >= 0 else "A visit's Go back by day has passed"}
            for visit, gap in sorted(found, key=lambda one: (one[1], one[0]))]


def go_back_dismiss(conn: sqlite3.Connection, registry: dict[str, TableInfo], today: date, days: int,
                    visit: int | None) -> int | None:
    """Remember a dismissal for this one visit, by its present date (one at a time, decision 0385); returns its id for
    Undo, or None when it is not one of the visits now counted. Every other visit stays on the page."""
    if visit not in [i for i, _ in go_back_open(conn, registry, today, days)]:
        return None
    dismissed = dict(settings.get(conn, GO_BACK_DISMISSED, {}) or {})
    dismissed[str(visit)] = conn.execute(f"SELECT {GO_BACK_COLUMN} FROM {GO_BACK_TABLE} WHERE id = ?",
                                         (visit,)).fetchone()[0]
    settings.put(conn, GO_BACK_DISMISSED, dismissed)
    return visit


def go_back_undo(conn: sqlite3.Connection, ids: list[int]) -> None:
    """Take the dismissal back for these visits. A visit that is gone, or never dismissed, changes nothing."""
    dismissed = dict(settings.get(conn, GO_BACK_DISMISSED, {}) or {})
    if [dismissed.pop(str(i), None) for i in ids if str(i) in dismissed]:
        settings.put(conn, GO_BACK_DISMISSED, dismissed)
