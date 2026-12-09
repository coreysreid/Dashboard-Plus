"""Do you know why? (decision 0171): Food and weight notices a change only in complete weeks above the minimum, asks once about those weeks, and remembers the household's answer."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from dashboard.core import bars_compare as compare
from dashboard.core.schema import table_name

# A change is noticed only when it is clear in the records, never a small wobble: the average food put out a week in
# the last half of the complete weeks differs from the first half by at least a tenth, or the last weigh-in differs
# from the first by at least a twentieth. These are thresholds for asking, never a verdict on the animal.
FOOD_SHARE = Decimal("0.10")
WEIGHT_SHARE = Decimal("0.05")
UP, DOWN, SAME = "up", "down", "same"
YES, NO, NOT_SURE, LOOKS_WRONG = "yes", "no", "not_sure", "looks_wrong"
NOTE_LIMIT = 200  # a short note, as the question asks


@dataclass
class Notice:
    """What the records say changed over a run of complete weeks: the food put out a week in the first and the last
    half of them, and the first and last weigh-in in the same dates. Never a cause."""
    start: date  # the first day of the first complete week used
    end: date  # the last day of the last complete week used
    weeks: int
    half: int
    food_before: Decimal
    food_after: Decimal
    food_way: str
    unit: str
    first: dict
    last: dict
    readings: int
    weight_way: str
    weight_unit: str


def table(registry: dict, info):
    """The list that keeps the answers, or None when this comparison asks nothing."""
    ask = (info.table.compare or {}).get("ask")
    return registry.get(table_name(info.module.name, ask["table"])) if ask else None


def answers(conn: sqlite3.Connection, registry: dict, info, subject_id: int) -> list[dict]:
    """The household's accepted, undeleted answers about one subject, newest first, each with `_from` and `_to`."""
    holder = table(registry, info)
    if holder is None:
        return []
    ask = info.table.compare["ask"]
    rows = conn.execute(f"SELECT * FROM {holder.name} WHERE deleted_at IS NULL AND review_status = 'confirmed' AND "
                        f"{ask['per']} = ? ORDER BY {ask['on']} DESC, id DESC", (subject_id,)).fetchall()
    found = []
    for row in rows:
        entry = dict(row)
        try:
            entry["_from"] = date.fromisoformat(str(entry[ask["from"]])[:10])
            entry["_to"] = date.fromisoformat(str(entry[ask["to"]])[:10])
        except (TypeError, ValueError):
            continue
        found.append(entry)
    return found


def _way(before: Decimal, after: Decimal, share: Decimal) -> str:
    if before <= 0:
        return SAME
    change = (after - before) / before
    return UP if change >= share else DOWN if change <= -share else SAME


def notice(conn: sqlite3.Connection, registry: dict, info, subject_id: int, first_day: str,
           today: date) -> Notice | None:
    """The change to ask about for one subject, or None: nothing below the minimum (decision 0151) or when nothing
    changed clearly. Only the half year up to today is read, in the latest entry's unit and the latest weigh-in's.
    Weeks up to the end of an answered run are never asked about again; "That doesn't look right" stops only the
    same run, so after a week is corrected the new run can be asked about."""
    if table(registry, info) is None:
        return None
    found = compare.build(conn, registry, info, subject_id, compare.SPANS[0], today, first_day, today)
    if found is None:
        return None
    said = answers(conn, registry, info, subject_id)
    after = max((a["_to"] for a in said if a[info.table.compare["ask"]["answer"]] != LOOKS_WRONG), default=None)
    weeks = [w for w in found.weeks if after is None or w.start > after]
    readings = [r for r in found.readings if after is None or r["_day"] > after]
    for week in found.weeks:
        week.used = False
    gate = compare.gate(weeks, readings)
    if not gate.met:
        return None
    used = [w for w in weeks if w.used]
    half = len(used) // 2
    before = sum((w.amounts.total for w in used[:half]), Decimal(0)) / half
    later = sum((w.amounts.total for w in used[-half:]), Decimal(0)) / half
    within = [r for r in readings if gate.start <= r["_day"] <= gate.end]
    first, last = within[0], within[-1]
    food_way = _way(before, later, FOOD_SHARE)
    weight_way = _way(first["_value"], last["_value"], WEIGHT_SHARE)
    if food_way == SAME and weight_way == SAME:
        return None
    start, end = used[0].start, used[-1].end
    if any(a["_from"] == start and a["_to"] == end for a in said):
        return None
    return Notice(start, end, len(used), half, before, later, food_way, found.unit, first, last, len(within),
                  weight_way, found.weight_unit)
