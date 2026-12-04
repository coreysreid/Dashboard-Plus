"""Calculate a proposed water estimate and dependency trace without claiming site safety."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Iterable, Mapping


LITRE_UNITS = frozenset({"l", "litre", "litres", "liter", "liters"})
ZERO = Decimal("0")


@dataclass(frozen=True)
class WaterBatch:
    key: str
    quantity: Decimal
    unit: str
    drinking: bool
    place: str | None
    revision: str
    available_on: date | None = None


@dataclass(frozen=True)
class WaterPlan:
    as_of: date
    daily_litres: Decimal | None
    reserve_litres: Decimal | None
    duration_days: int | None
    confirmed_revisions: Mapping[str, str] | None = None
    plan_revision: str | None = None
    confirmed_plan_revision: str | None = None


@dataclass(frozen=True)
class WaterCover:
    as_of: date
    planned_days: int | None
    recorded_litres: Decimal
    located_litres: Decimal
    cover_days: Decimal | None
    planned_need_litres: Decimal | None
    shortfall_litres: Decimal | None
    status: str  # estimate, unknown, or review_needed; never a safety verdict
    issues: tuple[str, ...]
    exclusions: tuple[str, ...]
    sources: tuple[tuple[str, str], ...]
    plan_revision: str | None
    arithmetic: str | None


def _valid_amount(value: Decimal | None, *, positive: bool = False) -> bool:
    """Require finite Decimal values; a float must never enter unit arithmetic."""
    return isinstance(value, Decimal) and value.is_finite() and (value > ZERO if positive else value >= ZERO)


def calculate_water_cover(batches: Iterable[WaterBatch], plan: WaterPlan) -> WaterCover:
    """Return an inspectable estimate only when the chosen inputs are complete."""
    rows = tuple(batches)
    keys = [row.key for row in rows]
    if len(keys) != len(set(keys)):
        raise ValueError("Each water batch must have a distinct stable key.")
    if any(not key or not row.revision for key, row in zip(keys, rows)):
        raise ValueError("Every water batch needs a key and source revision.")

    issues: list[str] = []
    exclusions: list[str] = []
    recorded = ZERO
    located = ZERO
    for row in rows:
        if not _valid_amount(row.quantity):
            issues.append(f"invalid_quantity:{row.key}")
            continue
        if row.available_on is not None and row.available_on > plan.as_of:
            exclusions.append(f"not_available_on_date:{row.key}")
            continue
        if not row.drinking:
            exclusions.append(f"not_marked_drinking:{row.key}")
            continue
        if row.quantity == ZERO:
            exclusions.append(f"no_recorded_amount:{row.key}")
            continue
        if row.unit.strip().casefold() not in LITRE_UNITS:
            issues.append(f"incompatible_unit:{row.key}")
            continue
        recorded += row.quantity
        if row.place is None or not row.place.strip():
            issues.append(f"place_not_recorded:{row.key}")
        else:
            located += row.quantity

    if not _valid_amount(plan.daily_litres, positive=True):
        issues.append("daily_rate_missing_or_invalid")
    if not _valid_amount(plan.reserve_litres):
        issues.append("reserve_missing_or_invalid")
    elif plan.reserve_litres > located:
        issues.append("reserve_exceeds_located_amount")
    if type(plan.duration_days) is not int or plan.duration_days < 1:
        issues.append("duration_missing_or_invalid")
    if recorded == ZERO:
        # No eligible positive batch is an absence of evidence, not a confirmed stocktake of zero.
        issues.append("no_eligible_recorded_water")

    source_revisions = tuple(sorted((row.key, row.revision) for row in rows))
    if plan.confirmed_revisions is not None:
        current = dict(source_revisions)
        for key, revision in source_revisions:
            if key not in plan.confirmed_revisions:
                issues.append(f"new_source_to_review:{key}")
            elif plan.confirmed_revisions[key] != revision:
                issues.append(f"source_changed:{key}")
        for key in sorted(set(plan.confirmed_revisions) - set(current)):
            issues.append(f"source_removed:{key}")
    if plan.confirmed_plan_revision is not None:
        if not plan.plan_revision:
            issues.append("plan_revision_missing")
        elif plan.plan_revision != plan.confirmed_plan_revision:
            issues.append("plan_changed")

    planned_need = None
    if (_valid_amount(plan.daily_litres, positive=True) and _valid_amount(plan.reserve_litres)
            and type(plan.duration_days) is int and plan.duration_days >= 1):
        assert plan.daily_litres is not None and plan.reserve_litres is not None
        planned_need = plan.daily_litres * plan.duration_days + plan.reserve_litres

    if issues:
        status = "review_needed" if any(item.startswith(("new_source", "source_changed", "source_removed",
                                                       "plan_changed", "plan_revision_missing"))
                                       for item in issues) else "unknown"
        return WaterCover(plan.as_of, plan.duration_days, recorded, located, None, planned_need, None, status,
                          tuple(issues), tuple(exclusions), source_revisions, plan.plan_revision, None)
    assert plan.daily_litres is not None and plan.reserve_litres is not None
    assert planned_need is not None
    days = (located - plan.reserve_litres) / plan.daily_litres
    shortfall = max(planned_need - located, ZERO)
    arithmetic = (f"As of {plan.as_of}: ({located} L located - {plan.reserve_litres} L reserved) / "
                  f"{plan.daily_litres} L per day = {days} days; planned duration {plan.duration_days} days "
                  f"needs {planned_need} L including reserve; recorded shortfall {shortfall} L")
    return WaterCover(plan.as_of, plan.duration_days, recorded, located, days, planned_need, shortfall, "estimate", (),
                      tuple(exclusions), source_revisions, plan.plan_revision, arithmetic)


@dataclass(frozen=True)
class DependencyTrace:
    reachable: tuple[str, ...]
    missing: tuple[str, ...]
    cycles: tuple[tuple[str, ...], ...]


def trace_dependencies(root: str, graph: Mapping[str, Iterable[str]]) -> DependencyTrace:
    """List requirements from one capability, exposing missing links and cycles."""
    reachable: list[str] = []
    missing: set[str] = set()
    cycles: set[tuple[str, ...]] = set()
    seen: set[str] = set()
    active: list[str] = []

    def visit(key: str) -> None:
        if key not in graph:
            missing.add(key)
            return
        if key in active:
            cycles.add(tuple(active[active.index(key):] + [key]))
            return
        if key in seen:
            return
        active.append(key)
        seen.add(key)
        reachable.append(key)
        for required in sorted(set(graph[key])):
            visit(required)
        active.pop()

    visit(root)
    return DependencyTrace(tuple(reachable), tuple(sorted(missing)), tuple(sorted(cycles)))
