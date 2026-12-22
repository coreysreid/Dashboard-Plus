"""Tell me if the weight goes below or above: one line on Needs attention when a pet's latest weigh-in crosses a number the household chose or is a chosen percent from its target, with the real numbers and no conclusion (decisions 0183, 0325)."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from fractions import Fraction

from dashboard.core import dates
from dashboard.core.records import TableInfo
from dashboard.core.schema import table_name

LB_IN_KG = Fraction(45359237, 100000000)  # the pound is defined as exactly 0.45359237 kg
UNITS = ("kg", "lb")
BELOW, ABOVE = "below", "above"


@dataclass
class WeightLine:
    """One plain line for one pet: what the latest weigh-in says against a bound. `key` names the crossing episode
    (side, bound, first day), so Stop applies to this episode and not to a later one."""
    pet_id: int
    name: str
    words: str
    key: str  # empty for a line that is only about units, which cannot be stopped
    stopped: bool = False


def _fraction(value) -> Fraction:
    if isinstance(value, Fraction):
        return value
    return Fraction(Decimal(str(value)))


def convert(value, source: str, target: str) -> Fraction:
    """An amount in `source` as exactly the same weight in `target`; nothing is rounded."""
    amount = _fraction(value)
    if source == target:
        return amount
    return amount * LB_IN_KG if source == "lb" else amount / LB_IN_KG


def number(value, places: int = 6) -> str:
    """A weight as a person writes it, no trailing zeros. What the household typed keeps all its places (records keep
    six); only a converted figure is rounded, to two, and is then always said as "about"."""
    exact = Decimal(value.numerator) / Decimal(value.denominator) if isinstance(value, Fraction) else Decimal(str(value))
    text = f"{exact:.{places}f}"
    return text.rstrip("0").rstrip(".") or "0"


def _checks(pet, rule: dict) -> list[tuple[str, Fraction, str]]:
    """What the household asked about, as (side, the number a weight is compared with, the number to say). The two
    fixed numbers come first; a target weight with a percent (decision 0325) adds the numbers that far under and over it.
    A target with no percent, or a percent with no target, asks nothing."""
    found = []
    for side, key in ((BELOW, "below"), (ABOVE, "above")):
        if pet[rule[key]] is not None:
            found.append((side, _fraction(pet[rule[key]]), number(pet[rule[key]])))
    target, percent = pet[rule["target"]] if "target" in rule else None, pet[rule["percent"]] if "percent" in rule else None
    if target is not None and percent is not None:
        target_text, fraction, share = number(target), _fraction(target), _fraction(percent) / 100
        found.append((BELOW, fraction * (1 - share), target_text))
        found.append((ABOVE, fraction * (1 + share), target_text))
    return found


def _side(weight: Fraction, checks) -> tuple[str, Fraction, str] | None:
    """The first thing asked about that this weight is outside of, exactly at a number being inside it."""
    for side, bound, shown in checks:
        if (weight < bound) if side == BELOW else (weight > bound):
            return side, bound, shown
    return None


def _setup(info: TableInfo) -> dict | None:
    return info.table.weight_watch or None


def lines(conn: sqlite3.Connection, registry: dict[str, TableInfo], today: date | None = None) -> list[WeightLine]:
    """One line for each pet whose latest accepted weigh-in is outside a bound it was given. A pet with no bounds, no
    weigh-ins, or a latest weigh-in inside its bounds has none. The episode is the run of latest weigh-ins on the
    same side; once a later weigh-in is inside, the line is gone, and a new crossing is a new episode. Lines the
    household stopped come back with `stopped` set, so Needs attention can leave them out."""
    style = dates.household_style(conn)
    found = []
    for info in registry.values():
        rule = _setup(info)
        entries = registry.get(table_name(info.module.name, rule["weigh_ins"])) if rule else None
        if entries is None:
            continue
        asked = [f"{rule['below']} IS NOT NULL", f"{rule['above']} IS NOT NULL"]
        if rule.get("target") and rule.get("percent"):
            asked.append(f"({rule['target']} IS NOT NULL AND {rule['percent']} IS NOT NULL)")
        pets = conn.execute(f"SELECT * FROM {info.name} WHERE deleted_at IS NULL AND "
                            f"({' OR '.join(asked)}) ORDER BY id").fetchall()
        for pet in pets:
            line = _line(conn, entries, rule, pet, style)
            if line is not None:
                found.append(line)
    return sorted(found, key=lambda line: (line.name.lower(), line.pet_id))


def _line(conn, entries: TableInfo, rule: dict, pet, style: str) -> WeightLine | None:
    name = pet["name"] if "name" in pet.keys() and pet["name"] else f"Pet #{pet['id']}"
    rows = conn.execute(
        f"SELECT * FROM {entries.name} WHERE deleted_at IS NULL AND review_status = 'confirmed' AND "
        f"{rule['per']} = ? AND {rule['weight']} IS NOT NULL ORDER BY {rule['day']}, id", (pet["id"],)).fetchall()
    if not rows:
        return None
    bounds_unit = pet[rule["bounds_unit"]]
    latest = rows[-1]
    when = dates.show(latest[rule["day"]], style)
    if bounds_unit not in UNITS:  # a weight with no kg or lb beside it cannot be compared
        return WeightLine(pet["id"], name, f"{name}'s weights to watch have no unit yet, kg or lb, so {name}'s weigh-in "
                          f"on {when} cannot be compared. Choose kg or lb on {name}'s page.", "")
    checks = _checks(pet, rule)
    # A weigh-in saved with no unit is in kg, as every weight was before units were kept (decision 0165).
    unit_of = lambda row: row[rule["unit"]] or "kg"  # noqa: E731
    if unit_of(latest) not in UNITS:
        return WeightLine(pet["id"], name, f"{name}'s weigh-in on {when} is in {unit_of(latest)}, which cannot be "
                          f"compared with the {bounds_unit} you chose. Nothing was converted.", "")
    side_of = lambda row: _side(convert(row[rule["weight"]], unit_of(row), bounds_unit), checks)  # noqa: E731
    outside = side_of(latest)
    if outside is None:
        return None
    side, bound, kept = outside
    first, before = latest, None
    for row in reversed(rows[:-1]):  # the episode runs back through weigh-ins on the same side
        if unit_of(row) not in UNITS:
            continue
        if (side_of(row) or (None,))[0] != side:
            before = row
            break
        first = row
    key = f"{side}:{number(bound)} {bounds_unit}:{first[rule['day']]}"
    weighed = f"{number(latest[rule['weight']])} {unit_of(latest)}"
    if unit_of(latest) != bounds_unit:  # both units, so nothing is hidden by the conversion
        weighed += f" (about {number(convert(latest[rule['weight']], unit_of(latest), bounds_unit), 2)} {bounds_unit})"
    words = (f"{name} weighed {weighed} on {when}, {side} the target weight of {kept} {bounds_unit}")
    return WeightLine(pet["id"], name, words, key, stopped=_stopped(pet[rule["stopped"]], key, before, rule))


def _stopped(saved, key: str, before, rule: dict) -> bool:
    """Whether the household stopped this crossing. Fixing or removing an earlier weigh-in of the same run moves the
    run's first day, so a saved name for the same side and bound still counts when the weigh-in just before the run is
    older than the crossing's saved first day: nothing went back inside in between, so it is the same crossing."""
    if not saved:
        return False
    if saved == key:
        return True
    head, _, day = str(saved).rpartition(":")
    return head == key.rpartition(":")[0] and (before is None or str(before[rule["day"]]) < day)
