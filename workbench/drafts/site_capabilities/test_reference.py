"""Test the proposed water and dependency reference without touching shipped core."""
from datetime import date
from decimal import Decimal
import unittest

from reference import WaterBatch, WaterPlan, calculate_water_cover, trace_dependencies


TODAY = date(2026, 12, 2)


def batch(key="water-1", quantity="12", unit="L", drinking=True, place="Example store", revision="r1",
          available_on=None):
    """Make an invented water batch for one focused test."""
    return WaterBatch(key, Decimal(quantity), unit, drinking, place, revision, available_on)


def plan(rate="4", reserve="2", duration=3, confirmed=None, plan_revision="p1", confirmed_plan_revision=None):
    """Make a person-chosen invented plan; the figures are never defaults in the app."""
    return WaterPlan(TODAY, Decimal(rate) if rate is not None else None,
                     Decimal(reserve) if reserve is not None else None, duration, confirmed,
                     plan_revision, confirmed_plan_revision)


class WaterReferenceTests(unittest.TestCase):
    def test_normal_estimate_exposes_basis_without_safety_verdict(self):
        result = calculate_water_cover([batch(), batch("water-2", "6", revision="r3")], plan())
        self.assertEqual((result.recorded_litres, result.located_litres, result.cover_days),
                         (Decimal("18"), Decimal("18"), Decimal("4")))
        self.assertEqual(result.status, "estimate")
        self.assertIn("18 L located", result.arithmetic)
        self.assertIn("planned duration 3 days", result.arithmetic)
        self.assertEqual(result.planned_days, 3)
        self.assertEqual((result.planned_need_litres, result.shortfall_litres),
                         (Decimal("14"), Decimal("0")))
        self.assertEqual(result.sources, (("water-1", "r1"), ("water-2", "r3")))

    def test_shortfall_uses_chosen_duration_without_a_readiness_verdict(self):
        result = calculate_water_cover([batch(quantity="12")], plan(rate="4", reserve="2", duration=4))
        self.assertEqual((result.planned_need_litres, result.shortfall_litres),
                         (Decimal("18"), Decimal("6")))
        self.assertIn("planned duration 4 days needs 18 L", result.arithmetic)
        self.assertFalse(hasattr(result, "ready"))

    def test_missing_place_keeps_recorded_amount_but_blocks_cover(self):
        result = calculate_water_cover([batch(place=None)], plan())
        self.assertEqual((result.recorded_litres, result.located_litres), (Decimal("12"), Decimal("0")))
        self.assertEqual((result.status, result.cover_days), ("unknown", None))
        self.assertIn("place_not_recorded:water-1", result.issues)

    def test_mixed_unit_never_converts_or_hides_unknown_amount(self):
        result = calculate_water_cover([batch(), batch("water-2", "500", unit="ml")], plan())
        self.assertEqual(result.recorded_litres, Decimal("12"))
        self.assertIsNone(result.cover_days)
        self.assertIn("incompatible_unit:water-2", result.issues)

    def test_missing_rate_is_unknown_not_zero(self):
        result = calculate_water_cover([batch()], plan(rate=None))
        self.assertIsNone(result.cover_days)
        self.assertIn("daily_rate_missing_or_invalid", result.issues)

    def test_blank_reserve_is_unknown_but_explicit_zero_can_calculate(self):
        blank = calculate_water_cover([batch()], plan(reserve=None))
        zero = calculate_water_cover([batch()], plan(reserve="0"))
        self.assertEqual((blank.status, blank.cover_days), ("unknown", None))
        self.assertIn("reserve_missing_or_invalid", blank.issues)
        self.assertEqual((zero.status, zero.cover_days), ("estimate", Decimal("3")))

    def test_reserve_cannot_exceed_located_amount(self):
        result = calculate_water_cover([batch()], plan(reserve="13"))
        self.assertIsNone(result.cover_days)
        self.assertIn("reserve_exceeds_located_amount", result.issues)

    def test_duplicate_key_is_refused(self):
        with self.assertRaisesRegex(ValueError, "distinct stable key"):
            calculate_water_cover([batch(), batch()], plan())

    def test_changed_source_requires_review(self):
        result = calculate_water_cover([batch(revision="r2")], plan(confirmed={"water-1": "r1"}))
        self.assertEqual(result.status, "review_needed")
        self.assertIsNone(result.cover_days)
        self.assertIn("source_changed:water-1", result.issues)

    def test_changed_plan_revision_requires_review(self):
        result = calculate_water_cover([batch()], plan(plan_revision="p2", confirmed_plan_revision="p1"))
        self.assertEqual(result.status, "review_needed")
        self.assertIsNone(result.cover_days)
        self.assertIn("plan_changed", result.issues)

    def test_empty_source_is_unknown_not_a_confirmed_zero(self):
        result = calculate_water_cover([], plan(reserve="0"))
        self.assertEqual((result.status, result.cover_days), ("unknown", None))
        self.assertIn("no_eligible_recorded_water", result.issues)

    def test_later_purchase_does_not_count_for_earlier_date(self):
        result = calculate_water_cover([batch(available_on=date(2027, 1, 1))], plan(reserve="0"))
        self.assertEqual(result.recorded_litres, Decimal("0"))
        self.assertIsNone(result.cover_days)
        self.assertIn("not_available_on_date:water-1", result.exclusions)
        self.assertIn("no_eligible_recorded_water", result.issues)

    def test_non_drinking_water_is_excluded(self):
        result = calculate_water_cover([batch(drinking=False)], plan(reserve="0"))
        self.assertEqual(result.recorded_litres, Decimal("0"))
        self.assertIsNone(result.cover_days)
        self.assertIn("not_marked_drinking:water-1", result.exclusions)


class DependencyReferenceTests(unittest.TestCase):
    def test_cycle_and_missing_target_are_visible(self):
        trace = trace_dependencies("water", {"water": ["power"], "power": ["water", "unknown backup"]})
        self.assertEqual(trace.reachable, ("water", "power"))
        self.assertEqual(trace.missing, ("unknown backup",))
        self.assertEqual(trace.cycles, (("water", "power", "water"),))

    def test_no_automatic_status_follows_a_dependency(self):
        trace = trace_dependencies("contact", {"contact": ["power"], "power": []})
        self.assertEqual(trace.reachable, ("contact", "power"))
        self.assertFalse(hasattr(trace, "ready"))


if __name__ == "__main__":
    unittest.main()
