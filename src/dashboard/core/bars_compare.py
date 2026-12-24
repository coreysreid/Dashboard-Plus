"""Compare two things (decision 0151): one subject's amount put out per week beside its dated weights, a week counted only once a person checks it complete, and the minimum records before anything is put side by side."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from dashboard.core import bars, daily, db, units_custom
from dashboard.core.schema import table_name, target_table

# Lane B's display gate (workbench/drafts/correlations/PLAN.md): at least 12 checked complete weeks and six distinct
# weigh-in dates spanning 12 weeks within the dates both cover, with a weigh-in in the first and the last third of
# them. It is a minimum before drawing anything side by side, never a claim that 12 weeks prove a relationship.
MIN_WEEKS = 12
MIN_READINGS = 6
MIN_SPAN_DAYS = 84
SPANS = (26, 52)  # half a year or a year of weeks on one page
LINE_GAP_DAYS = 42  # the weight line breaks across a gap of more than six weeks between weigh-ins

# What a week is, in the order a week is judged. Only "complete" weeks can be compared. "changed" is a week checked
# complete whose entries were added to, edited or deleted since: it needs checking again (decision 0162).
NONE, SO_FAR, WAITING, UNCHECKED, CHANGED, UNMEASURED, OTHER_UNITS, COMPLETE = (
    "none", "so_far", "waiting", "unchecked", "changed", "unmeasured", "other_units", "complete")


@dataclass
class Week:
    """One week of one subject: its accepted entries, the amounts in the chosen unit, the household's checks that it
    is complete, the weigh-ins dated in it, and what it is (one of the words above)."""
    start: date
    end: date
    entries: list[dict] = field(default_factory=list)
    amounts: bars.Amounts = field(default_factory=bars.Amounts)
    checks: list[dict] = field(default_factory=list)
    readings: list[dict] = field(default_factory=list)
    so_far: bool = False
    waiting: int = 0
    status: str = NONE
    changed: bool = False  # an entry of this week changed after its latest check (decision 0162)
    used: bool = False  # counted in the comparison, once the minimum is met

    @property
    def days(self) -> int:
        """How many of the week's days have at least one entry."""
        return len({e["_day"] for e in self.entries})


@dataclass
class Gate:
    """Whether there is enough to put the two side by side, and the counts that say what is missing."""
    met: bool
    weeks: int
    readings: int
    span_days: int
    first_third: bool
    last_third: bool
    start: date | None  # the dates both the complete weeks and the weigh-ins cover
    end: date | None
    overlap: bool  # False when there are complete weeks and weigh-ins but on dates that never meet


@dataclass
class Comparison:
    weeks: list[Week]
    readings: list[dict]
    unit: str
    units: list[str]
    weight_unit: str
    gate: Gate
    # Weigh-ins in another unit than the latest one's (decision 0165), as {unit: how many}: left out of the
    # comparison and said so, never converted.
    weight_left_out: dict = field(default_factory=dict)


def parts(registry: dict, info) -> tuple[dict, dict, object, object] | None:
    """A table's compare rule, its bars rule, the compared list and the list of checked weeks, or None when one of
    them is switched off."""
    rule = info.table.compare
    if not rule or rule.get("by") == "month":  # month by month is compare_months' (decision 0197)
        return None
    bars_rule = next(b for b in info.table.bars if b["key"] == rule["bars"])
    module, dot, name = rule["with"].partition(".")
    other = registry.get(table_name(module, name) if dot else table_name(info.module.name, module))
    checks = registry.get(table_name(info.module.name, rule["confirm"]["table"]))
    if other is None or checks is None or not other.table.chart:
        return None
    return rule, bars_rule, other, checks


def subject_table(info, bars_rule: dict) -> str:
    return target_table(info.module.name, info.table.columns[bars_rule["per"]])


def week_list(last_day: date, count: int, first_day: str, today: date) -> list[Week]:
    """`count` weeks in time order, the last one holding `last_day`; the week holding today is "so far"."""
    found, start = [], bars.period_start(last_day, "week", first_day)
    for _ in range(count):
        end = start + timedelta(days=6)
        found.append(Week(start, end, so_far=start <= today <= end))
        start -= timedelta(days=7)
    return found[::-1]


def readings(conn: sqlite3.Connection, other, subject_id: int, start: date, end: date) -> list[dict]:
    """Accepted, undeleted weigh-ins of one subject dated from `start` to `end`, oldest first, each with `_day` and
    `_value`. Readings on the same day stay separate records; nothing is averaged or filled in."""
    chart = other.table.chart
    x = chart["x"]
    unit = f", {chart['unit']} AS unit" if chart.get("unit") else ""
    rows = db.kept_rows(
        conn, f"SELECT id, substr({x}, 1, 10) AS day, {chart['y']} AS value{unit} FROM {other.name} WHERE deleted_at IS NULL "
        f"AND review_status = 'confirmed' AND {chart['per']} = ? AND substr({x}, 1, 10) >= ? "
        f"AND substr({x}, 1, 10) <= ? AND {chart['y']} IS NOT NULL ORDER BY {x}, id",
        (subject_id, start.isoformat(), end.isoformat()))
    found = []
    for row in rows:
        try:
            found.append({"id": row["id"], "_day": date.fromisoformat(row["day"]),
                          "_value": Decimal(str(row["value"])), "_unit": row["unit"] if unit else None})
        except (TypeError, ValueError):
            continue
    return found


def checked(conn: sqlite3.Connection, checks, rule: dict, subject_id: int, start: date, end: date) -> list[dict]:
    """The household's accepted checks that a week of this subject is complete, dated in these weeks."""
    per, week = rule["confirm"]["per"], rule["confirm"]["week"]
    rows = db.kept_rows(conn, f"SELECT c.id, c.{week} AS day, c.created_at, (SELECT MAX(a.id) FROM core__audit a WHERE "
                        f"a.table_name = ? AND a.record_id = c.id) AS audit FROM {checks.name} c WHERE "
                        f"c.deleted_at IS NULL AND c.review_status = 'confirmed' AND c.{per} = ? AND c.{week} >= ? "
                        f"AND c.{week} <= ? ORDER BY c.id",
                        (checks.name, subject_id, start.isoformat(), end.isoformat()))
    found = []
    for row in rows:
        try:
            found.append({"id": row["id"], "_day": date.fromisoformat(str(row["day"])[:10]),
                          "created_at": row["created_at"], "audit": row["audit"] or 0})
        except ValueError:
            continue
    return found


def changes_since(conn: sqlite3.Connection, info, bars_rule: dict, subject_id: int, after: int, zone) -> list:
    """Every change to this subject's entries after history line `after`, as (history line, household day): an entry
    added (a backdated import or an accepted suggestion too), edited, moved, deleted, restored or undone counts on
    the day it is on now and on any day it was on before (decision 0162). Read from history, so nothing is stored."""
    per, when = bars_rule["per"], bars_rule["when"]
    timed = info.table.columns[when].type == "datetime"
    found, rows = [], {}
    lines = conn.execute("SELECT id, record_id, before, after FROM core__audit WHERE table_name = ? AND id > ? "
                         "ORDER BY id", (info.name, after)).fetchall()
    ids = sorted({line["record_id"] for line in lines if line["record_id"] is not None})
    for start in range(0, len(ids), 500):  # each entry as it is now, 500 at a time, not once each (decision 0207)
        chunk = ids[start:start + 500]
        for row in conn.execute(f"SELECT id, {per}, {when} FROM {info.name} WHERE id IN "
                                f"({', '.join('?' * len(chunk))})", chunk):
            rows[row["id"]] = {per: row[per], when: row[when]}
    for line in lines:
        states = [rows.get(line["record_id"], {})]
        for side in (line["before"], line["after"]):
            try:
                value = json.loads(side) if side else None
            except ValueError:
                value = None
            if isinstance(value, dict):
                states.append(value)
        if not any(str(s.get(per)) == str(subject_id) for s in states if s.get(per) is not None):
            continue
        for state in states:
            value = state.get(when)
            if value in (None, ""):
                continue
            try:
                moment = daily.local(value, zone) if timed else None
                day = moment.date() if moment is not None else date.fromisoformat(str(value)[:10])
            except (TypeError, ValueError):
                continue
            found.append((line["id"], day))
    return found


def judge(week: Week) -> str:
    """What a week is. A week with no entries is "none", never zero; a week is compared only once a person checked
    it complete, every entry has an amount and nothing for it waits on Review."""
    if not week.entries:
        return NONE
    if week.so_far:
        return SO_FAR
    if week.waiting:
        return WAITING
    if not week.checks:
        return UNCHECKED
    if week.changed:
        return CHANGED
    if week.amounts.unmeasured:
        return UNMEASURED
    if not week.amounts.added:
        return OTHER_UNITS
    return COMPLETE


def gate(weeks: list[Week], found: list[dict]) -> Gate:
    """Lane B's minimum, worked out from the actual dates (never a fitted line), within the dates both the complete
    weeks and the weigh-ins cover."""
    complete = [w for w in weeks if w.status == COMPLETE]
    days = sorted({r["_day"] for r in found})
    start = end = None
    in_weeks, in_days, overlap = complete, days, True
    if complete and days:
        start, end = max(days[0], complete[0].start), min(days[-1], complete[-1].end)
        if start <= end:
            in_weeks = [w for w in complete if w.end >= start and w.start <= end]
            in_days = [d for d in days if start <= d <= end]
        else:
            start = end = None
            overlap = False
    span = (in_days[-1] - in_days[0]).days if in_days else 0
    first_third = last_third = False
    if start is not None and in_days:
        third = timedelta(days=(end - start).days / 3)
        first_third = any(d <= start + third for d in in_days)
        last_third = any(d >= end - third for d in in_days)
    met = (overlap and len(in_weeks) >= MIN_WEEKS and len(in_days) >= MIN_READINGS and span >= MIN_SPAN_DAYS
           and first_third and last_third)
    if met:
        for week in in_weeks:
            week.used = True
    return Gate(met, len(in_weeks) if overlap else 0, len(in_days) if overlap else 0, span, first_third,
                last_third, start, end, overlap)


def build(conn: sqlite3.Connection, registry: dict, info, subject_id: int, count: int, last_day: date,
          first_day: str, today: date, unit: str | None = None) -> Comparison | None:
    """One subject's weeks, read fresh: entries by the household's own day, amounts in one unit only (the latest
    entry's unless another is chosen; other units are kept apart, never converted), the household's checks, the
    weigh-ins, and the minimum. Nothing is stored, so an edit, delete, Undo or a check taken back shows at once."""
    found_parts = parts(registry, info)
    if found_parts is None:
        return None
    rule, bars_rule, other, checks = found_parts
    weeks = week_list(last_day, count, first_day, today)
    zone = daily.household_zone(conn)
    first, last = weeks[0].start, weeks[-1].end
    periods = [bars.Period(w.start, w.end, so_far=w.so_far) for w in weeks]
    for entry in bars.entries(conn, info, bars_rule, subject_id, first, last, zone):
        for week, period in zip(weeks, periods):
            if week.start <= entry["_day"] <= week.end:
                week.entries.append(entry)
                period.entries.append(entry)
                break
    bars._count_waiting(conn, info, bars_rule, subject_id, periods, zone)
    units = bars.units(bars_rule, periods)
    chosen = unit if unit in units else (units[0] if units else "")
    for row in checked(conn, checks, rule, subject_id, first, last):
        week = next(w for w in weeks if w.start <= row["_day"] <= w.end)
        week.checks.append(row)
    checked_weeks = [w for w in weeks if w.checks]
    if checked_weeks:  # a checked week whose entries changed since its latest check needs checking again (0162)
        since = changes_since(conn, info, bars_rule, subject_id,
                              min(max(c["audit"] for c in w.checks) for w in checked_weeks), zone)
        for week in checked_weeks:
            latest = max(c["audit"] for c in week.checks)
            week.changed = any(line > latest and week.start <= day <= week.end for line, day in since)
    found = readings(conn, other, subject_id, first, last)
    weight_unit, left_out = _weight_unit(other, found)
    for row in found:  # each week lists every weigh-in in it, in its own unit
        next(w for w in weeks if w.start <= row["_day"] <= w.end).readings.append(row)
    if left_out:  # only the latest weigh-in's unit is compared; the others are named, never converted (0165)
        found = [r for r in found if r["_unit"] == found[-1]["_unit"]]
    turner = units_custom.turner(conn, info)  # a scoop counts as its grams where the household said so (0383)
    for week, period in zip(weeks, periods):
        week.waiting = period.waiting
        week.amounts = bars.amounts(bars_rule, period, chosen, turner)
        week.status = judge(week)
    return Comparison(weeks, found, chosen, units, weight_unit, gate(weeks, found), left_out)


def _weight_unit(other, found: list[dict]) -> tuple[str, dict]:
    """The weights' unit as a person reads it, and how many weigh-ins are in another unit than the latest one's. A
    fixed unit (decision 0151) leaves nothing out; a unit per weigh-in (decision 0165) keeps the latest one's."""
    chart = other.table.chart
    if not chart.get("unit"):
        return other.table.columns[chart["y"]].unit or "", {}
    column = other.table.columns[chart["unit"]]
    label = lambda key: next((c.label for c in column.choices if c.key == key), key or "no unit")  # noqa: E731
    if not found:
        return "", {}
    latest = found[-1]["_unit"]
    left_out: dict = {}
    for row in found:
        row["_label"] = label(row["_unit"])
        if row["_unit"] != latest:
            row["_left_out"] = True
            left_out[label(row["_unit"])] = left_out.get(label(row["_unit"]), 0) + 1
    return label(latest), left_out
