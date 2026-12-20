"""Fuel and distance (decision 0197): month by month, the amount put in between a month's first and last reading of a running total beside the distance between them, a month counted only once a person checks it complete, converted exactly into the household's units."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from dashboard.core import bars, bars_compare, calendars, daily, settings
from dashboard.core.schema import table_name, target_table

SPANS = (6, 12)  # half a year or a year of months on one page

# What a month is, in the order a month is judged. Only "complete" months are compared. A month with no entries is
# "none", never zero; "changed" is a month checked complete whose entries changed since (as decision 0162's weeks).
(NONE, SO_FAR, WAITING, UNCHECKED, CHANGED, UNMEASURED, FEW_READINGS, NOT_UP, NOTHING_BETWEEN, COMPLETE) = (
    "none", "so_far", "waiting", "unchecked", "changed", "unmeasured", "few_readings", "not_up", "nothing_between",
    "complete")


@dataclass
class Month:
    """One calendar month of one subject: its accepted entries, the readings dated in it, the household's checks
    that it is complete, and, for a complete month, the amount put in between its first and last reading, the
    distance between them and the two side by side. Amounts and distances are exact, in the household's units."""
    start: date
    end: date
    entries: list[dict] = field(default_factory=list)
    readings: list[dict] = field(default_factory=list)
    checks: list[dict] = field(default_factory=list)
    so_far: bool = False
    waiting: int = 0
    changed: bool = False
    status: str = NONE
    total: Decimal | None = None  # every entry of the month, in the household's volume unit
    between: Decimal | None = None  # entries after the first reading, up to and including the last one
    between_litres: Decimal | None = None  # the same fuel in exact litres, for the rate (decision 0322)
    between_count: int = 0
    distance: Decimal | None = None  # last reading minus first, in the household's distance unit
    distance_km: Decimal | None = None  # the same distance in exact kilometres, for the rate (decision 0322)
    rate: Decimal | None = None

    @property
    def first(self) -> dict | None:
        return self.readings[0] if self.readings else None

    @property
    def last(self) -> dict | None:
        return self.readings[-1] if self.readings else None


@dataclass
class Comparison:
    months: list[Month]
    distance_unit: str  # the household's: km or mi
    volume_unit: str  # the household's: litres, us_gallons or uk_gallons
    economy: str  # how the rate is said (decision 0322): l_per_100km, km_per_l, mpg_us or mpg_uk

    @property
    def compared(self) -> list[Month]:
        return [m for m in self.months if m.status == COMPLETE]


def parts(registry: dict, info) -> tuple[dict, dict, object, object] | None:
    """A table's month-by-month compare rule, its bars rule, the list of readings and the list of checked months, or
    None when it has none or one of them is switched off."""
    rule = info.table.compare
    if not rule or rule.get("by") != "month":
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


def month_list(last_day: date, count: int, today: date) -> list[Month]:
    """`count` calendar months in time order, the last one holding `last_day`; the month holding today is "so far"."""
    found, year, month = [], last_day.year, last_day.month
    for _ in range(count):
        start = date(year, month, 1)
        end = bars.period_end(start, "month")
        found.append(Month(start, end, so_far=start <= today <= end))
        year, month = calendars.shift(year, month, -1)
    return found[::-1]


def units(conn: sqlite3.Connection) -> tuple[str, str]:
    """The household's distance and volume units (Settings, else the country's usual ones)."""
    return settings.household_choice(conn, "distance_unit"), settings.household_choice(conn, "fuel_unit")


def exact(value, unit: str | None, kind: str) -> Decimal | None:
    """A value in km or litres, by the exact size of its unit; None for an unknown unit or no value."""
    size = settings.EXACT_SIZES[kind].get(unit or "")
    if value is None or size is None:
        return None
    try:
        return Decimal(str(value)) * size
    except ArithmeticError:
        return None


def _moment(entry: dict) -> datetime:
    """When an entry happened on the household's own clock; a date alone counts as its first minute."""
    return entry["_local"] or datetime.combine(entry["_day"], time())


def readings(conn: sqlite3.Connection, other, subject_id: int, start: date, end: date, zone) -> list[dict]:
    """Accepted, undeleted readings of one subject from `start` to `end` by the household's day, oldest first, each
    with its value in km (`_km`, exact); a reading with no value or an unknown unit is left out."""
    chart = other.table.chart
    rule = {"when": chart["x"], "per": chart["per"]}
    found = []
    for row in bars.entries(conn, other, rule, subject_id, start, end, zone):
        km = exact(row.get(chart["y"]), row.get(chart.get("unit") or ""), "distance")
        if km is not None:
            found.append({**row, "_km": km, "_value": Decimal(str(row[chart["y"]])),
                          "_unit": row.get(chart["unit"])})
    found.sort(key=lambda r: (_moment(r), r["id"]))
    return found


def checked(conn: sqlite3.Connection, checks, rule: dict, subject_id: int, start: date, end: date) -> list[dict]:
    """The household's accepted checks that a month of this subject is complete, dated in these months."""
    per, month = rule["confirm"]["per"], rule["confirm"]["month"]
    rows = conn.execute(f"SELECT c.id, c.{month} AS day, c.created_at, (SELECT MAX(a.id) FROM core__audit a WHERE "
                        f"a.table_name = ? AND a.record_id = c.id) AS audit FROM {checks.name} c WHERE "
                        f"c.deleted_at IS NULL AND c.review_status = 'confirmed' AND c.{per} = ? AND c.{month} >= ? "
                        f"AND c.{month} <= ? ORDER BY c.id",
                        (checks.name, subject_id, start.isoformat(), end.isoformat())).fetchall()
    found = []
    for row in rows:
        try:
            found.append({"id": row["id"], "_day": date.fromisoformat(str(row["day"])[:10]),
                          "created_at": row["created_at"], "audit": row["audit"] or 0})
        except ValueError:
            continue
    return found


def judge(month: Month) -> str:
    """What a month is: compared only once a person checked it complete, nothing for it waits on Review, every entry
    has an amount in a known unit, and there are two readings in it, the last higher, with fuel put in between."""
    if not month.entries:
        return NONE
    if month.so_far:
        return SO_FAR
    if month.waiting:
        return WAITING
    if not month.checks:
        return UNCHECKED
    if month.changed:
        return CHANGED
    if month.total is None:
        return UNMEASURED
    if len(month.readings) < 2:
        return FEW_READINGS
    if month.last["_km"] <= month.first["_km"]:
        return NOT_UP
    if not month.between_count:
        return NOTHING_BETWEEN
    return COMPLETE


def build(conn: sqlite3.Connection, registry: dict, info, subject_id: int, count: int, last_day: date,
          today: date) -> Comparison | None:
    """One subject's months, read fresh: entries and readings by the household's own day and clock, the household's
    checks, and for each complete month the amount and distance converted exactly into the household's units.
    Nothing is stored, so an edit, delete, Undo or a check taken back shows at once."""
    found_parts = parts(registry, info)
    if found_parts is None:
        return None
    rule, bars_rule, other, checks = found_parts
    distance_unit, volume_unit = units(conn)
    economy = settings.household_choice(conn, "fuel_economy")
    months = month_list(last_day, count, today)
    zone = daily.household_zone(conn)
    first, last = months[0].start, months[-1].end
    periods = [bars.Period(m.start, m.end, so_far=m.so_far) for m in months]
    by_month = lambda day: next(m for m in months if m.start <= day <= m.end)  # noqa: E731
    for entry in bars.entries(conn, info, bars_rule, subject_id, first, last, zone):
        entry["_litres"] = exact(entry.get(bars_rule["amount"]), entry.get(bars_rule["unit"]), "volume")
        by_month(entry["_day"]).entries.append(entry)
    for row in readings(conn, other, subject_id, first, last, zone):
        by_month(row["_day"]).readings.append(row)
    bars._count_waiting(conn, info, bars_rule, subject_id, periods, zone)
    for row in checked(conn, checks, rule, subject_id, first, last):
        by_month(row["_day"]).checks.append(row)
    checked_months = [m for m in months if m.checks]
    if checked_months:  # a checked month whose entries changed since its latest check needs checking again
        since = bars_compare.changes_since(conn, info, bars_rule, subject_id,
                                           min(max(c["audit"] for c in m.checks) for m in checked_months), zone)
        for month in checked_months:
            latest = max(c["audit"] for c in month.checks)
            month.changed = any(line > latest and month.start <= day <= month.end for line, day in since)
    volume = settings.EXACT_SIZES["volume"][volume_unit]
    length = settings.EXACT_SIZES["distance"][distance_unit]
    for month, period in zip(months, periods):
        month.waiting = period.waiting
        litres = [e["_litres"] for e in month.entries]
        month.total = sum(litres, Decimal(0)) / volume if month.entries and None not in litres else None
        if len(month.readings) >= 2:
            low, high = _moment(month.first), _moment(month.last)
            inside = [e for e in month.entries if low < _moment(e) <= high]
            month.between_count = len(inside)
            if None not in (e["_litres"] for e in inside):
                month.between_litres = sum((e["_litres"] for e in inside), Decimal(0))
                month.between = month.between_litres / volume
            month.distance_km = month.last["_km"] - month.first["_km"]
            month.distance = month.distance_km / length
        month.status = judge(month)
        if month.status == COMPLETE:
            month.rate = rate(month.between_litres, month.distance_km, economy)
    return Comparison(months, distance_unit, volume_unit, economy)


def rate(litres: Decimal, km: Decimal, economy: str) -> Decimal:
    """Fuel economy in the household's chosen way (decision 0322), from exact litres and exact kilometres by the
    definitions in settings.EXACT_SIZES alone; never rounded here, only when shown."""
    if economy == "l_per_100km":
        return litres * 100 / km
    if economy == "km_per_l":
        return km / litres
    sizes = settings.EXACT_SIZES
    gallons = litres / sizes["volume"]["us_gallons" if economy == "mpg_us" else "uk_gallons"]
    return km / sizes["distance"]["mi"] / gallons
