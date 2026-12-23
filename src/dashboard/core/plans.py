"""A household's own medicine plan (decisions 0184, 0329): planned times beside recorded doses, marked missed or not needed only by a person."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from dashboard.core import daily, db

WINDOW_MINUTES = 120  # a dose this close to a planned time meets it, unless its plan says otherwise (0329)
# Days read either side of the ones asked for, so a dose near midnight meets the same time on the day page, the
# calendar and the next month (decision 0209): which time it meets never depends on which page asked.
# Four days, as a plan's own window may be up to 12 hours (decision 0329).
AROUND_DAYS = 4
FULL_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
TIME = re.compile(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$")
EVERY_DAY = {"", "daily", "every day", "everyday", "each day"}
NOT_RECORDED = "Not recorded yet"
MARKS = {"not_needed": "Not needed this time", "missed": "Marked as missed"}  # only ever a person's own press (0329)
EXPLAIN = ("Not recorded yet only means no dose was written down near that time. Check the pack or care "
           "instructions; Dashboard Plus does not know whether a dose was needed.")


def parse_times(text) -> list[tuple[int, int]]:
    """"8:00 am, 8:00 pm" or "08:00, 20:30" as sorted (hour, minute) pairs; ValueError says what to fix."""
    parts = [p.strip().lower() for p in re.split(r"[,;]|\band\b", str(text or "")) if p.strip()]
    found = set()
    for part in parts:
        match = TIME.match(part)
        if not match:
            raise ValueError("Write times of day like 8:00 am, 8:00 pm, separated by commas.")
        hour, minute, ampm = int(match.group(1)), int(match.group(2) or 0), match.group(3)
        if ampm and not 1 <= hour <= 12 or not ampm and hour > 23 or minute > 59:
            raise ValueError(f"'{part}' is not a time of day. Write it like 8:00 am or 20:30.")
        if ampm:
            hour = hour % 12 + (12 if ampm == "pm" else 0)
        found.add((hour, minute))
    if not found:
        raise ValueError("Add at least one time of day, like 8:00 am.")
    if len(found) > 6:
        raise ValueError("A plan holds up to six times of day.")
    return sorted(found)


def parse_days(text) -> set[int]:
    """Weekdays as 0 (Monday) to 6; blank or "every day" means all seven. ValueError names a word it cannot read."""
    words = str(text or "").strip().lower()
    if words in EVERY_DAY:
        return set(range(7))
    found = set()
    for part in (p.strip() for p in re.split(r"[,;/]|\band\b|\s", words)):
        if not part:
            continue
        full = [n for n in FULL_DAYS if len(part) >= 3 and n.startswith(part)]
        if not full:
            raise ValueError(f"'{part}' is not a day of the week. Write days like Mon, Wed, Fri, or leave it blank for "
                             f"every day.")
        found.add(FULL_DAYS.index(full[0]))
    return found


def clock(moment: datetime) -> str:
    return f"{moment.hour % 12 or 12}:{moment.minute:02d} {'am' if moment.hour < 12 else 'pm'}"


@dataclass
class Planned:
    """One planned time on one day. `state` is "recorded" (a dose met it, `dose_id`), "planned" (its window is not
    over yet), "not_recorded" (the window is over and no dose was written down near it), or what a person marked it:
    "not_needed" or "missed" (decision 0329). A recorded dose always comes first."""
    day: date
    at: datetime
    plan_id: int
    group: int
    state: str
    dose_id: int | None = None
    dose_at: datetime | None = None
    amount: str = ""  # the plan's own amount and unit, as the household wrote them: private until Show
    table: str = ""  # the plan's own list


class MarkRefused(Exception):
    """A planned time that can't be marked now, with a plain sentence saying why. Nothing was changed."""


def plan_tables(registry: dict, log_info) -> list:
    """The plan tables that belong to this private log."""
    return [i for i in registry.values() if i.table.plan and i.table.plan["log"] == log_info.name]


def has_plan(conn, registry: dict, log_info, subject_id: int) -> bool:
    """Whether the person has a plan (live, any dates): decides if the legend and the day page mention plans."""
    for info in plan_tables(registry, log_info):
        rule = info.table.plan
        if conn.execute(f"SELECT 1 FROM {info.name} WHERE deleted_at IS NULL AND {rule['per']} = ? LIMIT 1",
                        (subject_id,)).fetchone():
            return True
    return False


def _window(rule: dict, row) -> timedelta:
    """How near a dose must be to a time of this plan: the plan's own hours, or two hours if it says none (0329)."""
    hours = row[rule["window"]] if rule.get("window") else None
    return timedelta(minutes=WINDOW_MINUTES if hours is None else float(hours) * 60)


def _marks(conn, info, start: date, end: date) -> dict[tuple[int, str], str]:
    """What a person marked, by plan and planned time; the latest if two computers each marked one."""
    if not info.table.plan.get("marks"):
        return {}
    return {(r["plan"], str(r["planned_for"])[:16]): r["mark"] for r in conn.execute(
        f"SELECT plan, planned_for, mark FROM {info.table.plan['marks']} WHERE deleted_at IS NULL AND planned_for >= ? "
        f"AND planned_for < ? ORDER BY id", (start.isoformat(), (end + timedelta(days=1)).isoformat()))}


@dataclass
class _Wanted:
    """One planned time before it is matched with a dose."""
    day: date
    at: datetime
    plan_id: int
    group: int
    amount: str
    window: timedelta
    mark: str | None
    table: str


def _expand(conn, info, subject_id: int, start: date, end: date) -> list[_Wanted]:
    rule = info.table.plan
    out = []
    ends = f"AND ({rule['ends']} IS NULL OR {rule['ends']} >= ?)" if rule["ends"] else ""
    rows = conn.execute(
        f"SELECT * FROM {info.name} WHERE deleted_at IS NULL AND {rule['per']} = ? AND {rule['starts']} <= ? "
        f"{ends} ORDER BY id", (subject_id, end.isoformat()) + ((start.isoformat(),) if ends else ())).fetchall()
    marked = _marks(conn, info, start, end) if rows else {}
    for row in rows:
        try:
            times, weekdays = parse_times(row[rule["times"]]), parse_days(row[rule["days"]] if rule["days"] else "")
            first, last = date.fromisoformat(str(row[rule["starts"]])[:10]), None
            if rule["ends"] and row[rule["ends"]]:
                last = date.fromisoformat(str(row[rule["ends"]])[:10])
        except ValueError:
            continue
        day = max(start, first)
        while day <= end and (last is None or day <= last):
            if day.weekday() in weekdays:
                words = (daily.amount_words(row[rule["amount"]], row[rule["unit"]] or "")
                         if rule["amount"] and row[rule["amount"]] is not None else "")
                for h, m in times:
                    at = datetime(day.year, day.month, day.day, h, m)
                    out.append(_Wanted(day, at, row["id"], row[rule["group"]], words, _window(rule, row),
                                       marked.get((row["id"], at.isoformat(timespec="minutes"))), info.name))
            day += timedelta(days=1)
    return out


def between(conn, registry: dict, log_info, subject_id: int, start: date, end: date, now: datetime) -> list[Planned]:
    """Every planned time from `start` to `end` (the household's days) with what became of it. A dose of the same
    medicine within the plan's window (two hours unless it says otherwise) meets the nearest planned time, one dose to one time; nothing else is worked out and
    a time with no dose says why only if a person marked it (0329). `now` is the household's clock. The days either side are read
    too and then left out, so a dose near midnight meets the same planned time whichever range a page asks for."""
    around = timedelta(days=AROUND_DAYS)
    asked = (start, end)
    start, end = start - around, end + around
    wanted = [t for info in plan_tables(registry, log_info) for t in _expand(conn, info, subject_id, start, end)]
    if not any(asked[0] <= t.day <= asked[1] for t in wanted):
        return []
    wanted.sort(key=lambda t: (t.at, t.plan_id))
    zone = daily.household_zone(conn)
    rule = log_info.table.daily
    doses = daily.entries(conn, log_info, subject_id, (start - timedelta(days=1)).isoformat(),
                          (end + timedelta(days=1)).isoformat(), zone)
    pairs = sorted((abs((d["_local"] - t.at).total_seconds()), i, j)
                   for i, t in enumerate(wanted) for j, d in enumerate(doses)
                   if d.get(rule["group"]) == t.group and abs(d["_local"] - t.at) <= t.window)
    met: dict[int, int] = {}
    used: set[int] = set()
    for _, i, j in pairs:
        if i not in met and j not in used:
            met[i] = j
            used.add(j)
    found = []
    for i, t in enumerate(wanted):
        if not asked[0] <= t.day <= asked[1]:
            continue
        dose = doses[met[i]] if i in met else None
        state = "recorded" if dose else t.mark or ("planned" if t.at + t.window > now else "not_recorded")
        found.append(Planned(t.day, t.at, t.plan_id, t.group, state, dose["id"] if dose else None,
                             dose["_local"] if dose else None, t.amount, t.table))
    return found


# ----- a person's own mark on a planned time (decision 0329) ---------------------------------------------------------

def choices(item: Planned, now: datetime) -> list[str]:
    """What a person may press for this planned time: nothing once a dose is recorded, Undo once it is marked, and
    Mark as missed only when the time has come."""
    if item.state == "recorded" or not item.table:
        return []
    if item.state in MARKS:
        return ["undo"]
    return ["not_needed"] + (["missed"] if item.at <= now else [])


def mark(store, log_info, subject_id: int, plan_id: int, at: datetime, do: str, now: datetime) -> None:
    """Save a person's own press on one planned time: "not_needed", "missed" or "undo". Pressing the same one twice
    changes nothing more. Raises MarkRefused with a plain sentence when the time can't be marked that way now."""
    with db.transaction(store.conn):
        item = next((p for p in between(store.conn, store.registry, log_info, subject_id, at.date(), at.date(), now)
                     if p.plan_id == plan_id and p.at == at and store.registry[p.table].table.plan.get("marks")), None)
        if item is None:
            raise MarkRefused("That time is no longer in the medicine plan. Nothing was changed.")
        if do == item.state or do == "undo" and item.state in ("planned", "not_recorded"):
            return
        if item.state == "recorded":
            raise MarkRefused("A dose is recorded near that time, so there is nothing to mark. Nothing was changed.")
        if do not in choices(item, now):
            raise MarkRefused("That time was already marked. Press Undo first to change it. Nothing was changed."
                              if item.state in MARKS else "That time has not come yet. Nothing was changed.")
        marks = store.registry[item.table].table.plan["marks"]
        if do != "undo":
            store.create_in(marks, {"plan": plan_id, "planned_for": at.isoformat(timespec="seconds"), "mark": do})
            return
        for (mark_id,) in store.conn.execute(
                f"SELECT id FROM {marks} WHERE deleted_at IS NULL AND plan = ? AND substr(planned_for, 1, 16) = ?",
                (plan_id, at.isoformat(timespec="minutes"))).fetchall():
            store._delete(store.info(marks), mark_id, "person", set(), f"{marks}:{mark_id}")


def check_mark(store, info, record: dict) -> None:
    """A mark typed on its own list's form must be for one of its plan's own days and times (decision 0329)."""
    owner = next((i for i in store.registry.values() if i.table.plan and i.table.plan.get("marks") == info.name), None)
    if owner is None or not record.get("plan") or not record.get("planned_for"):
        return
    from dashboard.core.records import ValidationError
    rule, at = owner.table.plan, datetime.fromisoformat(record["planned_for"])
    row = store.get(owner.name, record["plan"], include_deleted=True)
    if not any(t.plan_id == row["id"] and t.at == at
               for t in _expand(store.conn, owner, row[rule["per"]], at.date(), at.date())):
        raise ValidationError({"planned_for": "must be one of this plan's own days and times."})


def not_recorded_today(conn, registry: dict, now: datetime) -> tuple[int, str | None]:
    """How many planned times today have no dose written down yet, across every plan (people and pets), and the first
    plan list that has one, for Home's one calm line (decision 0348). Nothing but a number leaves here: no name, no
    medicine, no time. A time a person marked, or that a dose met, is not counted."""
    total, first = 0, None
    for info in registry.values():
        rule = info.table.plan
        log_info = registry.get(rule["log"]) if rule else None
        if log_info is None:
            continue
        subjects = [r[0] for r in conn.execute(f"SELECT DISTINCT {rule['per']} FROM {info.name} WHERE deleted_at IS NULL")]
        found = sum(1 for subject in subjects
                    for p in between(conn, registry, log_info, subject, now.date(), now.date(), now)
                    if p.state in ("planned", "not_recorded"))
        if found:
            total += found
            first = first or info.name
    return total, first


def counts_words(items: list[Planned]) -> list[tuple[str, str, int]]:
    """(look, words, how many) for the planned times not yet met, before Show: only how many, never which medicine."""
    out = []
    for state, tail in (("not_recorded", "not recorded yet"), ("planned", "still to come"), ("marked", "marked")):
        # before Show a marked time never says which way it was marked (decision 0329)
        n = sum(1 for p in items if ("marked" if p.state in MARKS else p.state) == state)
        if n:
            out.append((state, f"{n} planned time{'' if n == 1 else 's'}, {tail}", n))
    return out
