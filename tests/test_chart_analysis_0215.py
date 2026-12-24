"""Tests for Compare two measures (decision 0215): the arithmetic, which measures are offered, empty days, the lags and their correction, the page's words and the household's "every entry is in"."""
import re
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from support import ROOT, freeze_today, show_every_part
from dashboard.core import analysis, db, records, startup
from dashboard.web.app import create_app
import load_example

BASE = "http://127.0.0.1:5143"
TODAY = date(2026, 11, 21)
FOOD, WEIGHT = "bars.pet_feeding__servings.food", "dots.pets__weigh_ins"
BINS = "bars.routines__times.done"


def _series(values: dict) -> analysis.Series:
    return analysis.Series(values=dict(values), unit="g")


class ArithmeticTests(unittest.TestCase):
    def test_ranks_share_a_tie(self):
        self.assertEqual(analysis.ranks([10, 20, 20, 5]), [2, 3.5, 3.5, 1])

    def test_perfect_and_opposite_correlations(self):
        xs = [1, 2, 3, 4, 5]
        self.assertAlmostEqual(analysis.pearson(xs, [2, 4, 6, 8, 10]), 1.0)
        self.assertAlmostEqual(analysis.spearman(xs, [9, 7, 5, 3, 1]), -1.0)
        self.assertAlmostEqual(analysis.spearman(xs, [1, 8, 27, 64, 125]), 1.0)  # ranks, not a straight line

    def test_a_side_that_never_changes_is_not_tested(self):
        self.assertIsNone(analysis.spearman([1, 2, 3], [4, 4, 4]))
        self.assertIsNone(analysis.pearson([1, 2, 3], [4, 4, 4]))

    def test_p_values_match_the_t_distribution(self):
        # Checked against the t distribution with n - 2 degrees of freedom (scipy.stats.t.sf, to 4 places).
        self.assertAlmostEqual(analysis.p_value(0.5, 20), 0.0248, places=4)
        self.assertAlmostEqual(analysis.p_value(0.3, 30), 0.1072, places=3)
        self.assertEqual(analysis.p_value(1.0, 25), 0.0)

    def test_holm_steps_down_and_stays_in_order(self):
        self.assertEqual([round(p, 4) for p in analysis.holm([0.01, 0.04, 0.03, 0.2])], [0.04, 0.09, 0.09, 0.2])
        self.assertEqual(analysis.holm([0.6, 0.7]), [1.0, 1.0])

    def test_strength_words(self):
        self.assertEqual([analysis.strength(r) for r in (0.05, -0.2, 0.4, -0.8)],
                         ["almost no", "weak", "moderate", "strong"])


class LagTests(unittest.TestCase):
    start = date(2026, 1, 1)

    def days(self, n: int, value, offset: int = 0) -> dict:
        return {self.start + timedelta(days=i + offset): value(i) for i in range(n)}

    def test_fewer_than_twenty_days_with_both_are_never_tested(self):
        found = analysis.lags(_series(self.days(19, float)), _series(self.days(19, float)))
        self.assertFalse(any(lag.tested for lag in found))
        self.assertIsNone(analysis.best(found))

    def test_a_second_measure_three_days_behind_is_found_at_three(self):
        wobble = [5, 1, 4, 9, 2, 8, 3, 7, 6, 0] * 4
        first = self.days(40, lambda i: wobble[i])
        second = self.days(40, lambda i: wobble[i] * 2 + 1, offset=3)
        found = analysis.lags(_series(first), _series(second))
        self.assertEqual([lag.days for lag in found], list(range(8)))
        top = analysis.best(found)
        self.assertEqual(top.days, 3)
        self.assertTrue(top.clear)
        self.assertAlmostEqual(top.rho, 1.0)
        tested = [lag for lag in found if lag.tested]
        self.assertTrue(all(lag.adjusted >= lag.p for lag in tested))  # Holm only ever raises a p value

    def test_noise_is_not_called_clear_and_the_same_day_is_told(self):
        first = self.days(30, lambda i: (i * 7) % 11)
        second = self.days(30, lambda i: (i * 5 + 3) % 13)
        found = analysis.lags(_series(first), _series(second))
        top = analysis.best(found)
        self.assertEqual(top.days, 0)
        self.assertFalse(any(lag.clear for lag in found))

    def test_only_days_with_both_pair_up(self):
        first = self.days(30, float)
        second = {day: 1.0 for day in list(first)[::2]}
        same = analysis.lags(_series(first), _series(second))[0]
        self.assertEqual(len(same.pairs), 15)


class _Household(unittest.TestCase):
    """The nguyen example household, loaded once: a cat with feedings and weigh-ins, and a bins routine."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        data = Path(cls.dir.name) / "data"
        load_example.load("nguyen", data, today=TODAY)
        cls.report = startup.prepare(data, ROOT / "modules")
        cls.registry = records.build_registry(cls.report.loaded)
        cls.data = data

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def setUp(self):
        freeze_today(self, TODAY)
        show_every_part(self)
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.pet = self.conn.execute("SELECT id FROM pets__pets ORDER BY id").fetchone()[0]
        self.routine = self.conn.execute(
            "SELECT routine FROM routines__times WHERE deleted_at IS NULL GROUP BY routine ORDER BY count(*) DESC").fetchone()[0]
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = 5143
        self.client = app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def page(self, query: str, status: int = 200) -> str:
        response = self.client.get("/analysis" + query, base_url=BASE)
        self.assertEqual(response.status_code, status)
        return response.get_data(as_text=True)

    def text(self, page: str) -> str:
        main = page.split("<main", 1)[1].split("</main>")[0]
        main = re.sub(r"<svg.*?</svg>|<select.*?</select>", " ", main, flags=re.S)
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)).replace("&#39;", "'").replace("&quot;", '"')


class MeasuresTests(_Household):
    def test_offered_measures_leave_out_private_health_money_and_running_totals(self):
        keys = [m.key for m in analysis.measures(self.registry)]
        self.assertIn(FOOD, keys)
        self.assertIn(WEIGHT, keys)
        self.assertIn(BINS, keys)
        for m in analysis.measures(self.registry):
            self.assertFalse(m.info.table.private or m.info.table.health, m.key)
            self.assertFalse(m.rule.get("money") or m.rule.get("history"), m.key)
        self.assertNotIn("dots.vehicle_running__odometer", keys)  # an odometer only climbs (0197's running)
        self.assertFalse(any("vet_visits" in key or "spend" in key for key in keys))

    def test_food_days_add_up_and_empty_days_are_left_out(self):
        measure = analysis.find(self.registry, FOOD)
        start, end = TODAY - timedelta(days=364), TODAY
        part = analysis.series(self.conn, measure, self.pet, start, end)
        self.assertEqual(part.unit, "g")
        self.assertEqual(part.zero_days, 0)
        self.assertTrue(all(value > 0 for value in part.values.values()))
        total = self.conn.execute(
            "SELECT sum(amount) FROM pet_feeding__servings WHERE pet = ? AND deleted_at IS NULL AND unit = 'g' "
            "AND substr(given_at, 1, 10) BETWEEN ? AND ?", (self.pet, start.isoformat(), end.isoformat())).fetchone()[0]
        self.assertAlmostEqual(sum(part.values.values()), float(total))

    def test_said_complete_fills_empty_days_with_zero_only_inside_the_dates(self):
        measure = analysis.find(self.registry, BINS)
        start, end = TODAY - timedelta(days=60), TODAY - timedelta(days=1)
        plain = analysis.series(self.conn, measure, self.routine, start, end)
        said = {"since": (TODAY - timedelta(days=30)).isoformat(), "through": end.isoformat()}
        filled = analysis.series(self.conn, measure, self.routine, start, end, said)
        self.assertGreater(filled.zero_days, 0)
        self.assertEqual(len(filled.values), len(plain.values) + filled.zero_days)
        self.assertTrue(all(day >= TODAY - timedelta(days=30) for day, value in filled.values.items()
                            if day not in plain.values))

    def test_weights_are_never_filled(self):
        measure = analysis.find(self.registry, WEIGHT)
        said = {"since": "2020-01-01", "through": TODAY.isoformat()}
        part = analysis.series(self.conn, measure, self.pet, TODAY - timedelta(days=364), TODAY, said)
        self.assertEqual(part.zero_days, 0)
        self.assertEqual(part.unit, "kg")


class PageTests(_Household):
    def test_home_links_to_the_page_and_the_page_offers_each_record(self):
        home = self.client.get("/", base_url=BASE).get_data(as_text=True)
        self.assertIn('<a href="/analysis">Compare two measures</a>', home)
        page = self.page("")
        self.assertIn(f'value="{FOOD}:{self.pet}"', page)
        self.assertIn(f'value="{WEIGHT}:{self.pet}"', page)
        self.assertNotIn("analysis-headline", page)  # nothing is said before two are chosen

    def test_food_and_weight_line_up_without_saying_cause(self):
        page = self.page(f"?first={FOOD}:{self.pet}&second={WEIGHT}:{self.pet}&range=all")
        words = self.text(page)
        self.assertRegex(words, r"When “[^”]*Food put out” was higher, “[^”]*Weight” tended to be (higher|lower) "
                                r"(on the same day|\d days? later): a (weak|moderate|strong) association \(correlation -?\d\.\d\d\) over \d+ days\.")
        self.assertIn("It can't tell whether one caused the other", words)
        for word in ("caused by", "because", "leads to", "makes"):
            self.assertNotIn(word, words.split("It can't tell")[0])
        self.assertIn("How they lined up", words)
        self.assertIn('class="chart-dot chart-pair"', page)
        self.assertEqual(len(re.findall(r'id="analysis-pairs-row-\d+"', page)),
                         len(re.findall(r'class="chart-dot chart-pair"', page)))

    def test_a_count_that_is_always_one_says_there_is_nothing_to_compare(self):
        words = self.text(self.page(f"?first={FOOD}:{self.pet}&second={BINS}:{self.routine}&range=1y"))
        self.assertIn("Nothing to compare yet", words)
        self.assertIn("every entry is in", words)

    def test_the_same_measure_twice_and_unknown_choices_are_refused(self):
        same = self.text(self.page(f"?first={FOOD}:{self.pet}&second={FOOD}:{self.pet}", status=400))
        self.assertIn("Choose two different things", same)
        self.page("?first=bars.pets__vet_visits.x:1&second=" + f"{FOOD}:{self.pet}", status=400)

    def test_few_days_say_not_enough(self):
        words = self.text(self.page(f"?first={FOOD}:{self.pet}&second={WEIGHT}:{self.pet}&range=3m"))
        self.assertIn("Not enough days to compare yet: 3 days have both. At least 20 are needed, so 17 more.", words)
        self.assertIn("Not tested", words)  # nothing is tested below the minimum
        self.assertNotIn("Could be chance", words)
        self.assertNotIn("Clear after", words)

    def _token(self, page: str) -> str:
        return re.search(r'name="_csrf" value="([^"]+)"', page).group(1)

    def test_saying_every_entry_is_in_then_taking_it_back_and_undoing(self):
        query = f"?first={FOOD}:{self.pet}&second={BINS}:{self.routine}&range=1y"
        form = {"_csrf": self._token(self.page(query)), "first": f"{FOOD}:{self.pet}",
                "second": f"{BINS}:{self.routine}", "range": "1y", "which": "second"}
        missing = self.client.post("/analysis/say", data={k: v for k, v in form.items() if k != "_csrf"},
                                   base_url=BASE)
        self.assertEqual(missing.status_code, 400)
        bad = self.client.post("/analysis/say", data={**form, "since": "nonsense", "through": "20/11/26"},
                               base_url=BASE)
        self.assertEqual(bad.status_code, 400)
        said = self.client.post("/analysis/say", data={**form, "since": "01/12/25", "through": "20/11/26"},
                                base_url=BASE)
        self.assertEqual(said.status_code, 303)
        after = self.text(self.client.get(said.headers["Location"], base_url=BASE).get_data(as_text=True))
        self.assertIn("now count as 0", after)
        self.assertRegex(after, r"association over \d+ days|No clear association")
        self.assertRegex(after, r"\d+ empty days in these dates count as 0")
        row = int(re.search(r"row=(\d+)", said.headers["Location"]).group(1))
        taken = self.client.post("/analysis/take-back", data={**form, "row": row}, base_url=BASE)
        self.assertIn("done=taken", taken.headers["Location"])
        self.assertIn("Nothing to compare yet",
                      self.text(self.client.get(taken.headers["Location"], base_url=BASE).get_data(as_text=True)))
        undone = self.client.post("/analysis/put-back", data={**form, "row": row}, base_url=BASE)
        self.assertIn("done=undone", undone.headers["Location"])
        stale = self.client.post("/analysis/take-back", data={**form, "row": row + 999}, base_url=BASE)
        self.assertIn("done=stale", stale.headers["Location"])
        self.client.post("/analysis/take-back", data={**form, "row": row}, base_url=BASE)  # leave it as found

    def test_a_reading_side_has_no_every_entry_is_in_button(self):
        form = {"_csrf": self._token(self.page("")), "first": f"{WEIGHT}:{self.pet}",
                "second": f"{FOOD}:{self.pet}", "range": "1y", "which": "first",
                "since": "01/12/25", "through": "20/11/26"}
        self.assertEqual(self.client.post("/analysis/say", data=form, base_url=BASE).status_code, 404)


if __name__ == "__main__":
    unittest.main()
