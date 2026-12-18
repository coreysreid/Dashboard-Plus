"""Amount on hand by day (decision 0320): a record's amount at the end of each day its records changed, read from its own history, each day in the unit it had then."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import date, tzinfo
from decimal import Decimal

from dashboard.core import daily

DAYS = 366  # the year up to today, as the balance by day (decision 0260)


@dataclass
class Day:
    """One day the records changed: the amount at its end and the unit it was counted in then."""
    day: date
    amount: Decimal
    unit: str | None


def rule_of(info) -> dict:
    """The record's checked `level` declaration, or {} when it has none."""
    return getattr(info.table, "level", None) or {}


def by_day(conn: sqlite3.Connection, info, record_id: int, zone: tzinfo | None, today: date,
           days: int = DAYS) -> list[Day]:
    """The amount at the end of each day the record's history changed its amount or unit, oldest first.

    The day is the household's day the change was saved, never the day a Stock in or out says it happened. The whole
    history is replayed, so the first day in the window starts from the right amount; days before the window and
    after today are left out. A day with no saved change has no entry: the amount stayed as the day before."""
    rule = rule_of(info)
    if not rule:
        return []
    amount_col, unit_col = rule["amount"], rule.get("unit")
    amount, unit = None, None
    ends: dict[str, tuple] = {}
    for row in conn.execute("SELECT at, action, after FROM core__audit WHERE table_name = ? AND record_id = ? "
                            "AND action IN ('create', 'update') ORDER BY id", (info.name, record_id)):
        try:
            after = json.loads(row["after"] or "{}")
        except ValueError:
            continue
        if not isinstance(after, dict) or not (amount_col in after or (unit_col and unit_col in after)):
            continue
        if amount_col in after:
            amount = after[amount_col]
        if unit_col and unit_col in after:
            unit = after[unit_col] or None
        if amount is not None:
            ends[daily.local_day(row["at"], zone)] = (Decimal(str(amount)), unit)
    found = []
    for day in sorted(ends):
        when = date.fromisoformat(day)
        if 0 <= (today - when).days < days:
            found.append(Day(when, *ends[day]))
    return found


def drawn(found: list[Day], unit: str | None) -> list[Day]:
    """The days drawn: the latest run counted in today's unit, so a unit change never puts tins and packs on one
    scale (decision 0163). Earlier days are only in the table, in their own unit, never converted."""
    run: list[Day] = []
    for day in reversed(found):
        if (day.unit or None) != (unit or None):
            break
        run.append(day)
    return run[::-1]
