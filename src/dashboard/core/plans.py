"""A household's own medicine plan (decision 0184): planned times beside recorded doses, never called missed, late or overdue."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from dashboard.core import daily

WINDOW_MINUTES = 120  # a dose this close to a planned time meets it; the same two hours as the repeat question
# Days read either side of the ones asked for, so a dose near midnight meets the same time on the day page, the
# calendar and the next month (decision 0209): which time it meets never depends on which page asked.
AROUND_DAYS = 2
FULL_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
TIME = re.compile(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$")
EVERY_DAY = {"", "daily", "every day", "everyday", "each day"}
NOT_RECORDED = "Not recorded yet"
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
    over yet) or "not_recorded" (the window is over and no dose was written down near it)."""
    day: date
    at: datetime
    plan_id: int
    group: int
    state: str
    dose_id: int | None = None
    dose_at: datetime | None = None
    amount: str = ""  # the plan's own amount and unit, as the household wrote them: private until Show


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


def _expand(conn, info, subject_id: int, start: date, end: date) -> list[tuple[date, datetime, int, int, str]]:
    rule = info.table.plan
    out = []
    ends = f"AND ({rule['ends']} IS NULL OR {rule['ends']} >= ?)" if rule["ends"] else ""
    rows = conn.execute(
        f"SELECT * FROM {info.name} WHERE deleted_at IS NULL AND {rule['per']} = ? AND {rule['starts']} <= ? "
        f"{ends} ORDER BY id", (subject_id, end.isoformat()) + ((start.isoformat(),) if ends else ())).fetchall()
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
                out += [(day, datetime(day.year, day.month, day.day, h, m), row["id"], row[rule["group"]], words)
                        for h, m in times]
            day += timedelta(days=1)
    return out


def between(conn, registry: dict, log_info, subject_id: int, start: date, end: date, now: datetime) -> list[Planned]:
    """Every planned time from `start` to `end` (the household's days) with what became of it. A dose of the same
    medicine within two hours meets the nearest planned time, one dose to one time; nothing else is worked out and
    nothing is ever said about why a time has no dose. `now` is the household's clock. The days either side are read
    too and then left out, so a dose near midnight meets the same planned time whichever range a page asks for."""
    around = timedelta(days=AROUND_DAYS)
    asked = (start, end)
    start, end = start - around, end + around
    wanted = [t for info in plan_tables(registry, log_info) for t in _expand(conn, info, subject_id, start, end)]
    if not any(asked[0] <= t[0] <= asked[1] for t in wanted):
        return []
    wanted.sort(key=lambda t: (t[1], t[2]))
    zone = daily.household_zone(conn)
    rule = log_info.table.daily
    doses = daily.entries(conn, log_info, subject_id, (start - timedelta(days=1)).isoformat(),
                          (end + timedelta(days=1)).isoformat(), zone)
    pairs = sorted((abs((d["_local"] - at).total_seconds()), i, j)
                   for i, (_, at, _, group, _) in enumerate(wanted) for j, d in enumerate(doses)
                   if d.get(rule["group"]) == group and abs((d["_local"] - at).total_seconds()) <= WINDOW_MINUTES * 60)
    met: dict[int, int] = {}
    used: set[int] = set()
    for _, i, j in pairs:
        if i not in met and j not in used:
            met[i] = j
            used.add(j)
    window = timedelta(minutes=WINDOW_MINUTES)
    found = []
    for i, (day, at, plan_id, group, amount) in enumerate(wanted):
        if not asked[0] <= day <= asked[1]:
            continue
        if i in met:
            found.append(Planned(day, at, plan_id, group, "recorded", doses[met[i]]["id"], doses[met[i]]["_local"],
                                 amount))
        else:
            found.append(Planned(day, at, plan_id, group, "planned" if at + window > now else "not_recorded",
                                 amount=amount))
    return found


def counts_words(items: list[Planned]) -> list[tuple[str, str, int]]:
    """(look, words, how many) for the planned times not yet met, before Show: only how many, never which medicine."""
    out = []
    for state, tail in (("not_recorded", "not recorded yet"), ("planned", "still to come")):
        n = sum(1 for p in items if p.state == state)
        if n:
            out.append((state, f"{n} planned time{'' if n == 1 else 's'}, {tail}", n))
    return out
