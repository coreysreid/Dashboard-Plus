"""Tests for "Tell me if the weight goes below or above" (decision 0183): both bounds, an episode starting, clearing and being stopped with Undo, exact kg and lb comparison, no line without weigh-ins, plain words with no advice, and the pet weight privacy rule."""
import re
import shutil
from datetime import date

from support import ROOT, TempDirTestCase
from dashboard.core import dates, db, records, settings, startup, weight_watch
from dashboard.web.app import create_app

PORT = 5183
BASE = f"http://127.0.0.1:{PORT}"
PETS, WEIGHTS = "pets__pets", "pets__weigh_ins"
ADVICE = ("should", "vet", "healthy", "unhealthy", "diet", "danger", "risk", "concern", "worry", "overweight",
          "underweight", "obese", "normal", "recommend", "advice", "too ", "lose", "gain", "ill", "sick", "check with")


class WatchTestCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        for name in ("people", "pets"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        settings.put(self.conn, "setup.done", True)

    def pet(self, below=None, above=None, unit="kg", name="Rex"):
        values = {"name": name, "species": "dog", "weight_watch_unit": unit}
        if below is not None:
            values["weight_below"] = below
        if above is not None:
            values["weight_above"] = above
        return self.store.create(PETS, values)

    def weigh(self, pet, day, weight, unit="kg"):
        return self.store.create(WEIGHTS, {"pet": pet, "day": day, "weight": weight, "unit": unit})

    def lines(self):
        return weight_watch.lines(self.conn, self.registry)

    def show(self, day):
        return dates.show(date.fromisoformat(day), dates.household_style(self.conn))

    def client(self):
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def page(self, path, client=None):
        response = (client or self.client()).get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200, path)
        return response.get_data(as_text=True)

    def text(self, page):
        main = page[page.index("<main>"):page.index("</main>")] if "<main>" in page else page
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)).replace("&#39;", "'")


class BoundTests(WatchTestCase):
    def test_below_the_lower_bound_says_the_number_the_date_and_the_bound(self):
        pet = self.pet(below=9.5, above=14)
        self.weigh(pet, "2026-12-03", 9.1)
        (line,) = self.lines()
        self.assertEqual(line.words, f"Rex weighed 9.1 kg on {self.show('2026-12-03')}, below the target weight of 9.5 kg")

    def test_above_the_upper_bound(self):
        pet = self.pet(below=9.5, above=14)
        self.weigh(pet, "2026-12-03", 14.6)
        (line,) = self.lines()
        self.assertEqual(line.words, f"Rex weighed 14.6 kg on {self.show('2026-12-03')}, above the target weight of 14 kg")

    def test_either_bound_alone_and_exactly_on_a_bound_is_inside(self):
        low, high = self.pet(below=9.5, name="Low"), self.pet(above=14, name="High")
        self.weigh(low, "2026-12-03", 20)  # no upper bound chosen: nothing to cross
        self.weigh(high, "2026-12-03", 3)  # no lower bound chosen
        self.assertEqual(self.lines(), [])
        self.weigh(low, "2026-12-04", 9.5)
        self.weigh(high, "2026-12-04", 14)
        self.assertEqual(self.lines(), [])

    def test_no_line_without_weigh_ins_or_without_bounds(self):
        self.pet(below=9.5, above=14)
        other = self.pet(name="Luna")
        self.weigh(other, "2026-12-03", 4.2)
        self.assertEqual(self.lines(), [])

    def test_only_accepted_weigh_ins_count(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-12-01", 10)
        wrong = self.weigh(pet, "2026-12-03", 9.1)
        self.assertEqual(len(self.lines()), 1)
        self.store.delete(WEIGHTS, wrong)
        self.assertEqual(self.lines(), [])


class EpisodeTests(WatchTestCase):
    def test_one_line_for_a_crossing_however_many_weigh_ins_follow(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-11-20", 10)
        for day, weight in (("2026-12-01", 9.4), ("2026-12-03", 9.1), ("2026-12-05", 9.0)):
            self.weigh(pet, day, weight)
        (line,) = self.lines()
        self.assertTrue(line.key.endswith("2026-12-01"))
        self.assertIn("9 kg", line.words)  # the latest weigh-in's own number
        for forbidden in ("times", "streak", "in a row", "again"):
            self.assertNotIn(forbidden, line.words)

    def test_a_later_weigh_in_inside_clears_it_and_a_new_crossing_is_a_new_episode(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-12-01", 9.1)
        first = self.lines()[0].key
        self.weigh(pet, "2026-12-08", 9.8)
        self.assertEqual(self.lines(), [])
        self.weigh(pet, "2026-12-15", 9.2)
        (line,) = self.lines()
        self.assertNotEqual(line.key, first)
        self.assertTrue(line.key.endswith("2026-12-15"))

    def test_stopping_applies_to_this_episode_only_and_undo_puts_it_back(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-12-01", 9.1)
        client = self.client()
        key = self.lines()[0].key
        self.assertIn("Rex weighed 9.1 kg", self.text(self.page("/attention", client)))
        self.assertIn("Stop telling me about this one", self.page("/attention", client))
        response = client.post(f"/weight-watch/{pet}/stop", data={"_csrf": client.csrf, "key": key}, base_url=BASE)
        self.assertEqual(response.status_code, 303)
        page = self.page(response.headers["Location"].split("#")[0], client)
        self.assertNotIn("Rex weighed", self.text(page))
        self.assertIn("data-weight-undo", page)
        self.assertTrue(self.lines()[0].stopped)
        self.weigh(pet, "2026-12-02", 9.0)  # the same episode goes on: still quiet
        self.assertTrue(self.lines()[0].stopped)
        client.post(f"/weight-watch/{pet}/undo", data={"_csrf": client.csrf, "key": key}, base_url=BASE)
        self.assertIn("Rex weighed 9 kg", self.text(self.page("/attention", client)))
        client.post(f"/weight-watch/{pet}/stop", data={"_csrf": client.csrf, "key": key}, base_url=BASE)
        self.weigh(pet, "2026-12-09", 9.9)  # back inside
        self.weigh(pet, "2026-12-16", 9.3)  # a new crossing is told again
        self.assertFalse(self.lines()[0].stopped)

    def test_a_stale_or_made_up_key_stops_nothing(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-12-01", 9.1)
        client = self.client()
        client.post(f"/weight-watch/{pet}/stop", data={"_csrf": client.csrf, "key": "below:9 kg:2020-01-01"},
                    base_url=BASE)
        self.assertFalse(self.lines()[0].stopped)
        response = client.post(f"/weight-watch/{pet}/stop", data={"key": self.lines()[0].key}, base_url=BASE)
        self.assertEqual(response.status_code, 400)  # no session check, no change
        self.assertFalse(self.lines()[0].stopped)

    def test_changing_the_chosen_bound_is_a_fresh_decision(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-12-01", 9.1)
        client = self.client()
        client.post(f"/weight-watch/{pet}/stop", data={"_csrf": client.csrf, "key": self.lines()[0].key}, base_url=BASE)
        self.store.update(PETS, pet, {"weight_below": 9.4})
        self.assertFalse(self.lines()[0].stopped)


class UnitTests(WatchTestCase):
    def test_kg_bounds_and_a_weigh_in_in_lb_show_both_units(self):
        pet = self.pet(below=9.5, unit="kg")
        self.weigh(pet, "2026-12-03", 20, unit="lb")  # 20 lb is exactly 9.0718474 kg
        (line,) = self.lines()
        self.assertEqual(line.words, f"Rex weighed 20 lb (about 9.07 kg) on {self.show('2026-12-03')}, "
                                     f"below the target weight of 9.5 kg")

    def test_lb_bounds_and_a_weigh_in_in_kg(self):
        pet = self.pet(above=40, unit="lb")
        self.weigh(pet, "2026-12-03", 19, unit="kg")  # 19 kg is about 41.89 lb
        (line,) = self.lines()
        self.assertEqual(line.words, f"Rex weighed 19 kg (about 41.89 lb) on {self.show('2026-12-03')}, "
                                     f"above the target weight of 40 lb")

    def test_the_conversion_is_exact_at_the_edge(self):
        pet = self.pet(above=0.453593, unit="kg")
        self.weigh(pet, "2026-12-03", 1, unit="lb")  # 1 lb is exactly 0.45359237 kg: just under 0.453593
        self.assertEqual(self.lines(), [])
        self.store.update(PETS, pet, {"weight_above": 0.453592})  # and just over 0.453592, shown as typed
        (line,) = self.lines()
        self.assertIn("above the target weight of 0.453592 kg", line.words)
        self.assertEqual(weight_watch.convert(1, "lb", "kg"), weight_watch.LB_IN_KG)
        self.assertEqual(weight_watch.convert(weight_watch.convert(7, "kg", "lb"), "lb", "kg"), 7)

    def test_a_unit_that_cannot_be_compared_is_said_plainly(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-12-03", 9.1)
        self.conn.execute(f"UPDATE {WEIGHTS} SET unit = 'stone'")
        (line,) = self.lines()
        self.assertIn("cannot be compared", line.words)
        self.assertEqual(line.key, "")  # nothing to stop: it is a question about the unit
        self.conn.execute(f"UPDATE {WEIGHTS} SET unit = 'kg'")
        self.conn.execute(f"UPDATE {PETS} SET weight_watch_unit = NULL")
        (line,) = self.lines()
        self.assertIn("no unit yet", line.words)
        self.assertIn("cannot be compared", line.words)


class WordsAndPrivacyTests(WatchTestCase):
    def test_no_line_gives_advice_or_a_conclusion(self):
        pet = self.pet(below=9.5, above=14)
        low, high = self.pet(below=9.5, unit="kg", name="Luna"), self.pet(above=20, unit="lb", name="Max")
        self.weigh(pet, "2026-12-03", 9.1)
        self.weigh(low, "2026-12-03", 15, unit="lb")
        self.weigh(high, "2026-12-03", 15, unit="kg")
        self.assertEqual(len(self.lines()), 3)
        every = " ".join(line.words for line in self.lines()).lower() + " " + self.text(self.page("/attention")).lower()
        every += self.text(self.page("/")).lower()
        weights = every[every.index("rex weighed"):]
        for word in ADVICE:
            self.assertNotRegex(" ".join(line.words for line in self.lines()).lower(), re.escape(word), word)
        self.assertIn("rex weighed", weights)

    def test_the_line_is_on_needs_attention_and_home_and_is_not_a_private_list(self):
        pet = self.pet(below=9.5)
        self.weigh(pet, "2026-12-03", 9.1)
        # Pet weights are an ordinary list (decision 0145 lists only treatments, given and vet visits as health), so
        # the line is ordinary too: it shows with the rest of Needs attention.
        for name in (PETS, WEIGHTS):
            self.assertFalse(self.registry[name].table.health, name)
            self.assertFalse(self.registry[name].table.private, name)
        client = self.client()
        self.assertIn("Weights you asked about", self.text(self.page("/attention", client)))
        self.assertIn("Rex weighed 9.1 kg", self.text(self.page("/", client)))

    def test_nothing_is_said_when_no_weight_is_chosen(self):
        pet = self.pet()
        self.weigh(pet, "2026-12-03", 9.1)
        client = self.client()
        self.assertNotIn("Weights you asked about", self.text(self.page("/attention", client)))
