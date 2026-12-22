"""Set aside (decision 0326): what to put aside each week, fortnight or month for a cost that comes once a year, worked out from its amount and date and never saved."""
from __future__ import annotations

from datetime import date
from decimal import ROUND_CEILING, Decimal

from dashboard.core import dates

PERIODS = (("week", 1, "weeks"), ("fortnight", 2, "weeks"), ("month", 1, "months"))
PAST, TODAY, AHEAD = "past", "today", "ahead"


def _fits(start: date, end: date, count: int, unit: str) -> int:
    """How many whole periods fit from `start` to `end`, on the calendar; 0 when not even one does."""
    if unit == "weeks":
        return max(0, (end - start).days // (7 * count))
    found = 0
    while dates.add_period(start, (found + 1) * count, unit) <= end.isoformat():
        found += 1
    return found


def work_out(total: int, due: date, today: date, start: date | None = None) -> dict:
    """The share of `total` (whole cents) for each period so that it is all there by `due`, never below zero.

    Counted from `start`, the day the household chose, or from today when none was chosen. A start more than a year
    before the date belongs to an earlier year's payment, so the year before the date is used: next year's date
    needs no new start. The first amount goes aside on the first day and one more each whole period, rounded up to
    the next cent so they never add up to less than the cost. When less than one period is left, the whole amount
    is needed at once (`left` is 0). `by_now` is what the shares would add up to today, only with a chosen start:
    arithmetic, never a claim about money anyone has."""
    if due <= today:
        return {"state": TODAY if due == today else PAST, "due": due, "total": total, "rows": []}
    begin = today
    if start is not None:
        begin = max(start, date.fromisoformat(dates.add_period(due, -1, "years")))
        if begin >= due:
            start, begin = None, today
    rows = []
    for name, count, unit in PERIODS:
        left = _fits(begin, due, count, unit)
        shares = max(1, left)
        each = int((Decimal(total) / shares).to_integral_value(rounding=ROUND_CEILING))
        by_now = None
        if start is not None:
            paid = 0 if today < begin else min(shares, _fits(begin, today, count, unit) + 1)
            by_now = min(total, paid * each)
        rows.append({"period": name, "left": left, "each": each, "by_now": by_now})
    return {"state": AHEAD, "due": due, "total": total, "begin": begin, "chosen": start is not None, "rows": rows}


def is_yearly(info, record: dict) -> bool:
    """True for a record its list says comes once a year (tables.toml `set_aside`)."""
    rule = info.table.set_aside
    return bool(rule) and record.get(rule["how_often"]) == rule["yearly"] and not record.get("deleted_at")


def day_of(record: dict, column: str) -> date | None:
    value = record.get(column)
    return date.fromisoformat(str(value)[:10]) if value else None


def yearly_records(conn, registry: dict) -> list[tuple]:
    """Every confirmed once-a-year cost of the switched-on lists as (info, record), the soonest date first and one
    without a date last."""
    found = []
    for info in registry.values():
        rule = info.table.set_aside
        if rule:
            found += [(info, dict(row)) for row in conn.execute(
                f"SELECT * FROM {info.name} WHERE deleted_at IS NULL AND review_status = 'confirmed' AND "
                f"{rule['how_often']} = ? ORDER BY id", (rule["yearly"],))]
    return sorted(found, key=lambda pair: str(pair[1].get(pair[0].table.set_aside["due"]) or "9999"))
