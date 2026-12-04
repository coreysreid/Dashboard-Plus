"""Tests for Compare two things (decision 0151): food put out per week beside recorded weights, weekly sums by the household's day, a week with no entries never zero, partial weeks, units kept apart, the minimum before comparing, the equal table, checking a week, privacy and the pages."""
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone

from support import ROOT
from dashboard.core import bars_compare as compare, modules, proposals, settings
from dashboard.core.checklist import week_start
from test_module_pet_feeding import BASE, FeedingTestCase
import load_example

SVG = "{http://www.w3.org/2000/svg}"
FEED, WEIGH, CHECKS = "pet_feeding__servings", "pets__weigh_ins", "pet_feeding__complete_weeks"
NOW = datetime(2026, 11, 20, 1, 0, tzinfo=timezone.utc)  # Friday 20 Nov 2026, 12:00 in Sydney
THIS_WEEK = date(2026, 11, 16)  # Monday: Australian households start the week on Monday
CAPTION = ("These records happened in the same period. Food put out is not food eaten. This chart cannot tell why "
           "Rex's weight changed.")


def words(page: str) -> str:
    main = page[page.index("<main>"):page.index("</main>")] if "<main>" in page else page
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)).replace("&#39;", "'")


def week_of(n: int) -> date:
    """The Monday n weeks before this week."""
    return THIS_WEEK - timedelta(weeks=n)


class CompareTestCase(FeedingTestCase):
    def setUp(self):
        super().setUp()
        self.today = date(2026, 11, 20)

    def feed_week(self, n: int, grams=300, days=7, unit="g", pet=None, **values):
        for d in range(days):
            day = week_of(n) + timedelta(days=d)
            self.feed(pet=pet, at=f"{day.isoformat()}T07:30:00", amount=grams, unit=unit, **values)

    def weigh(self, day: date, weight: float, pet=None, **values):
        return self.records.create(WEIGH, {"pet": pet or self.rex, "day": day.isoformat(), "weight": weight, **values})

    def check(self, n: int, pet=None):
        return self.records.create(CHECKS, {"pet": pet or self.rex, "week_of": (week_of(n) + timedelta(days=3)).isoformat()})

    def build(self, span=26, unit=None, end=None):
        return compare.build(self.conn, self.registry, self.info, self.rex, span, end or self.today,
                             week_start(self.conn), self.today, unit)

    def week(self, n: int, **args) -> compare.Week:
        return next(w for w in self.build(**args).weeks if w.start == week_of(n))

    def enough(self, weeks=14, readings=7):
        """Weeks 1..weeks fed and checked, and weigh-ins spread evenly over them."""
        for n in range(1, weeks + 1):
            self.feed_week(n, 300 if n > weeks // 2 else 250)
            self.check(n)
        first, last = week_of(weeks), week_of(1) + timedelta(days=6)
        step = (last - first).days / (readings - 1)
        for i in range(readings):
            self.weigh(first + timedelta(days=round(step * i)), 21.0 + i * 0.1)

    def section(self, page: str) -> str:
        begin = page.index('data-card="compare:pet_feeding__servings:weight"') if 'data-card="compare:pet_feeding__servings:weight"' in page else page.index('class="chart-page compare"')
        return page[begin:page.index("</section>", page.index("data-compare-advice", begin))]


class WeeksTests(CompareTestCase):
    def test_a_week_adds_its_entries_by_the_households_day(self):
        self.feed_week(2)
        week = self.week(2)
        self.assertEqual((week.amounts.total, week.amounts.added, week.days), (2100, 7, 7))
        self.assertEqual(week.status, compare.UNCHECKED, "seven entries are not a checked week")
        self.check(2)
        self.assertEqual(self.week(2).status, compare.COMPLETE)
        # 23:30 on Sunday in Sydney is still that week; a time with an offset counts on the household's own day.
        self.feed(at="2026-11-01T12:45:00+00:00", amount=50)  # Sunday 1 Nov 23:45 in Sydney
        self.assertEqual(self.week(3).amounts.total, 50)
        self.assertEqual(self.week(2).amounts.total, 2100)

    def test_a_week_with_no_entries_is_never_zero(self):
        self.feed_week(3)
        self.check(3)
        week = self.week(2)
        self.assertEqual((week.status, week.entries, week.amounts.added), (compare.NONE, [], 0))
        page = words(self.page(f"/compare/{FEED}/weight?subject={self.rex}", self.client(NOW)))
        row = re.search(r"Week from 02/11/26 to 08/11/26 (.*?) Week from", page).group(1)
        self.assertIn("No entries", row)
        self.assertNotIn("0 g", row)
        self.check(2)  # a check of a week with no entries still compares nothing
        self.assertEqual(self.week(2).status, compare.NONE)

    def test_partial_weeks_are_said_and_never_compared(self):
        self.feed_week(4, days=6)  # six days written down, nobody checked it
        self.feed_week(3)
        self.feed(at="2026-10-28T08:00:00", amount=None, unit=None)  # week 3 now has an entry with no amount
        self.check(3)  # checked after that entry, so the week is not "changed since checked" (decision 0162)
        self.feed_week(2)
        self.check(2)
        helper, _ = self.helper()
        self.suggest(helper, {"given_at": "2026-11-04T07:30:00"})  # waiting on Review in week 2
        found = {w.start: w.status for w in self.build().weeks}
        self.assertEqual(found[week_of(4)], compare.UNCHECKED)
        self.assertEqual(found[week_of(3)], compare.UNMEASURED)
        self.assertEqual(found[week_of(2)], compare.WAITING)
        self.feed_week(0, days=4)
        self.assertEqual(self.week(0).status, compare.SO_FAR)
        page = words(self.page(f"/compare/{FEED}/weight?subject={self.rex}", self.client(NOW)))
        self.assertIn("6 feedings on 6 of 7 days 1,800 g put out Not checked yet", page)  # the subtotal stays
        self.assertIn("6 feedings on 6 of 7 days", page)
        self.assertIn("Partial — not compared", page)
        self.assertIn("1 with no amount", page)
        self.assertIn("1 waiting on Review, not counted yet", page)
        self.assertIn("No: this week is still going on", page)

    def test_units_are_kept_apart_and_never_converted(self):
        for n in (2, 5):  # written down before the weeks are checked (decision 0162)
            self.feed(at=f"{week_of(n).isoformat()}T19:00:00", kind="treat", food="Biscuit", amount=3, unit="piece")
        self.enough()
        week = self.week(2)
        self.assertEqual((week.amounts.total, week.amounts.others), (1750, {"piece": 3}))
        self.assertEqual(week.status, compare.COMPLETE)
        page = self.page(f"/compare/{FEED}/weight?subject={self.rex}", self.client(NOW))
        self.assertIn("also 3 pieces, not in this chart", words(page))
        food, weight = (ET.fromstring(page[page.index("<svg", page.index(f'id="{part}"') - 400):
                                           page.index("</svg>", page.index(f'id="{part}"')) + 6])
                        for part in (f"compare-{FEED}-weight-{self.rex}-food-title",
                                     f"compare-{FEED}-weight-{self.rex}-weight-title"))
        food_text = " ".join(t.text or "" for t in food.iter(f"{SVG}text"))
        weight_text = " ".join(t.text or "" for t in weight.iter(f"{SVG}text"))
        self.assertIn("(g)", food_text)
        self.assertNotIn("kg", food_text)
        self.assertIn("(kg)", weight_text)
        self.assertNotRegex(weight_text, r"\bg\b")
        self.assertIn("In piece", page)  # the other unit is its own chart, never added in
        pieces = self.build(unit="piece")
        self.assertEqual(next(w for w in pieces.weeks if w.start == week_of(2)).status, compare.COMPLETE)
        self.assertEqual(next(w for w in pieces.weeks if w.start == week_of(3)).status, compare.OTHER_UNITS)


class MinimumTests(CompareTestCase):
    def test_below_the_minimum_says_what_is_missing_and_draws_nothing_side_by_side(self):
        for n in (1, 2, 3):
            self.feed_week(n)
            self.check(n)
        self.weigh(week_of(3), 21.3)
        self.weigh(week_of(1), 21.5)
        self.assertFalse(self.build().gate.met)
        page = self.page(f"/compare/{FEED}/weight?subject={self.rex}", self.client(NOW))
        text = words(page)
        self.assertIn("Not enough complete weeks and dated weights to compare yet. Food: 3 of 12 complete weeks; "
                      "weight: 2 of 6 dated weigh-ins. Nothing is being counted as zero.", text)
        self.assertIn("The weigh-ins need to cover at least 12 weeks from first to last; these cover 2 weeks.", text)
        self.assertNotIn("<svg", self.section(page))
        self.assertIn("Not yet: not enough records to compare", text)

    def test_weigh_ins_bunched_at_one_end_do_not_pass(self):
        for n in range(1, 15):
            self.feed_week(n)
            self.check(n)
        for i in range(6):  # six dates, all in the first few weeks, then one at the end
            self.weigh(week_of(14) + timedelta(days=i * 3), 21.0)
        gate = self.build().gate
        self.assertEqual((gate.met, gate.readings), (False, 6))
        self.weigh(week_of(1), 21.2)
        self.assertTrue(self.build().gate.met)
        self.records.delete(WEIGH, self.weigh(week_of(7), 21.1))  # a deleted reading never counts
        self.assertEqual(self.build().gate.readings, 7)

    def test_eleven_complete_weeks_are_not_enough_and_a_pending_one_never_helps(self):
        self.enough(weeks=14)
        checks = [r["id"] for r in self.conn.execute(f"SELECT id FROM {CHECKS} ORDER BY id")]
        for record_id in checks[:3]:
            self.records.delete(CHECKS, record_id)
        self.assertEqual(self.build().gate.weeks, 11)
        self.assertFalse(self.build().gate.met)
        self.records.restore(CHECKS, checks[0])
        self.assertTrue(self.build().gate.met)

    def test_at_the_minimum_the_charts_and_the_words_show_with_no_number(self):
        self.enough()
        found = self.build()
        self.assertTrue(found.gate.met)
        page = self.page(f"/compare/{FEED}/weight?subject={self.rex}", self.client(NOW))
        part = self.section(page)
        self.assertEqual(part.count("<svg"), 2)
        text = words(page)
        self.assertIn(CAPTION, text)
        self.assertIn("For Rex, recorded food put out was 2,100 g in each of 7 complete weeks from 10/08/26 to "
                      "27/09/26 and 1,750 g in each of 7 complete weeks from 28/09/26 to 15/11/26.", text)
        self.assertIn("Rex weighed 21 kg on 10/08/26 and 21.6 kg on 15/11/26. Rex's recorded weight was 0.6 kg "
                      "higher than on 10/08/26.", text)
        self.assertIn("The records moved in the same period; they do not tell us what Rex ate or why Rex's weight "
                      "changed.", text)
        self.assertIn("Based on 14 complete weeks and 7 weigh-ins.", text)
        self.assertIn("not feeding or medical advice", text)
        for word in ("correlat", "caused", "because", "healthy", "should", "r =", "coefficient"):
            self.assertNotIn(word, text.lower())
        weight = part[part.index(f'id="compare-{FEED}-weight-{self.rex}-weight-title"'):]
        self.assertEqual(len(re.findall(r"<circle", weight[:weight.index("</svg>")])), 7)


class TableTests(CompareTestCase):
    def test_the_table_lists_every_week_with_both_measures_and_its_coverage(self):
        self.enough()
        self.weigh(week_of(1), 21.9, notes="SENTINEL weigh note")
        page = self.page(f"/compare/{FEED}/weight?subject={self.rex}", self.client(NOW))
        table = page[page.index('<table class="grid chart-table compare-table">'):page.index("</table>")]
        self.assertEqual(table.count("<tr id="), 26)
        for heading in ("Week starting", "Feedings", "Food put out (g)", "Food log complete?",
                        "Weigh-in date and weight (kg)", "Used in comparison?"):
            self.assertIn(f">{heading}</th>", table)
        text = words(page)
        self.assertIn("No weigh-in recorded", text)
        self.assertIn("Yes, checked on ", text)
        self.assertIn("21.9 kg on 09/11/26", text)
        self.assertEqual(table.count("data-check-week"), 0)
        self.assertEqual(table.count("data-uncheck-week"), 14)

    def test_check_and_take_back_a_week_are_pressed_buttons_with_history(self):
        self.feed_week(2)
        client = self.client(NOW)
        reply = client.post(f"/compare/{FEED}/weight/check", base_url=BASE,
                            data={"_csrf": client.csrf, "subject": self.rex, "week": week_of(2).isoformat()})
        self.assertEqual(reply.status_code, 302)
        self.assertIn("done=checked", reply.headers["Location"])
        self.assertEqual(self.week(2).status, compare.COMPLETE)
        client.post(f"/compare/{FEED}/weight/check", base_url=BASE,  # a second press saves nothing more
                    data={"_csrf": client.csrf, "subject": self.rex, "week": week_of(2).isoformat()})
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {CHECKS}").fetchone()[0], 1)
        self.assertIn("Checked as complete: the week from 02/11/26.",
                      words(self.page(reply.headers["Location"].replace(BASE, ""), client)))
        client.post(f"/compare/{FEED}/weight/uncheck", base_url=BASE,
                    data={"_csrf": client.csrf, "subject": self.rex, "week": week_of(2).isoformat()})
        self.assertEqual(self.week(2).status, compare.UNCHECKED)
        row = self.conn.execute(f"SELECT id, deleted_at FROM {CHECKS}").fetchone()
        self.assertIsNotNone(row["deleted_at"])
        self.assertEqual([h["action"] for h in self.records.history(CHECKS, row["id"])], ["create", "delete"])
        refused = client.post(f"/compare/{FEED}/weight/check", base_url=BASE,
                              data={"subject": self.rex, "week": week_of(2).isoformat()})
        self.assertEqual(refused.status_code, 400)  # no session token: nothing saved
        self.feed_week(0, days=3)  # the week still going on, and a week with no entries, cannot be checked
        for n in (0, 5):
            client.post(f"/compare/{FEED}/weight/check", base_url=BASE,
                        data={"_csrf": client.csrf, "subject": self.rex, "week": week_of(n).isoformat()})
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {CHECKS} WHERE deleted_at IS NULL").fetchone()[0], 0)


class PrivacyTests(CompareTestCase):
    TABLES = '''[tables.pets]
title = "Pets"
columns.name = { type = "text", required = true }

[tables.weighs]
title = "Weighs"
columns.pet = { type = "link", to = "pets", required = true, on_delete = "cascade" }
columns.day = { type = "date", required = true }
columns.weight = { type = "decimal", required = true, unit = "kg" }
chart = { kind = "dots", x = "day", y = "weight", per = "pet", what = ["weight", "weights"], entry = ["weigh-in", "weigh-ins"], subject = "pet" }

[tables.checks]
title = "Checks"
suggestions = false
columns.pet = { type = "link", to = "pets", required = true, on_delete = "cascade" }
columns.week = { type = "date", required = true }

[tables.log]
title = "Log"
columns.pet = { type = "link", to = "pets", required = true, on_delete = "cascade" }
columns.at = { type = "datetime", required = true }
columns.amount = { type = "decimal" }
columns.unit = { type = "choice", choices = ["g", "pouch"] }

[[tables.log.bars]]
key = "food"
title = "Food put out"
when = "at"
per = "pet"
measure = "sum"
amount = "amount"
unit = "unit"
verb = "put out"
by = ["day", "week"]
entry = ["feeding", "feedings"]
subject = "pet"
'''
    GOOD = '''
[tables.log.compare]
key = "weight"
title = "Food and weight"
bars = "food"
with = "weighs"
confirm = { table = "checks", per = "pet", week = "week" }
explain = "Food put out does not say what {name} ate."
caption = "This cannot tell why {name}'s weight changed."
closing = "They do not tell us why."
advice = "Not advice."
'''

    def load(self, tables: str):
        return modules.load_module(self.make_module(tables=tables, labels=None))

    def problems(self, tables: str) -> str:
        with self.assertRaises(modules.ModuleError) as caught:
            self.load(tables)
        return str(caught.exception)

    def test_the_checker_refuses_private_lists_helpers_and_odd_words(self):
        self.assertEqual(self.load(self.TABLES + self.GOOD).tables["log"].compare["with"], "weighs")
        private = self.TABLES.replace('title = "Log"', 'title = "Log"\nprivate = true\nsuggestions = false')
        self.assertIn("a private table can't be compared", self.problems(private + self.GOOD))
        helped = self.TABLES.replace('title = "Checks"\nsuggestions = false', 'title = "Checks"')
        self.assertIn("only a person can say a week is complete", self.problems(helped + self.GOOD))
        odd = self.GOOD.replace("why {name}'s", "why {secret}'s")
        self.assertIn("'caption' must be a plain sentence, with {name}", self.problems(self.TABLES + odd))
        by_day = self.TABLES.replace('by = ["day", "week"]', 'by = ["day"]')
        self.assertIn("'bars' must name this table's bars that add up an amount for one subject by week",
                      self.problems(by_day + self.GOOD))
        # The compared list must be a dots chart of the same pet in one fixed unit, checked across modules too.
        found, failed = modules.discover(ROOT / "modules")
        self.assertEqual(failed, {})
        feeding = next(m for m in found if m.name == "pet_feeding")
        pets = next(m for m in found if m.name == "pets")
        self.assertEqual(modules._cross_module_compare_problems(feeding, {"pets": pets, "pet_feeding": feeding}), [])
        feeding.tables["servings"].compare = {**feeding.tables["servings"].compare, "with": "pets.vet_visits"}
        self.assertIn("must have a dots chart of the same subject",
                      modules._cross_module_compare_problems(feeding, {"pets": pets, "pet_feeding": feeding})[0])

    def test_notes_never_show_and_no_helper_can_check_a_week(self):
        self.enough()
        self.feed(at=f"{week_of(1).isoformat()}T19:00:00", amount=10, notes="SENTINEL feeding note")
        self.weigh(week_of(1), 21.6, notes="SENTINEL weigh note")
        client = self.client(NOW)
        for path in (f"/compare/{FEED}/weight?subject={self.rex}", f"/t/pets__pets/{self.rex}"):
            self.assertNotIn("SENTINEL", self.section(self.page(path, client)))
        helper, _ = self.helper()
        with self.assertRaises(proposals.ProposalError):
            proposals.submit(self.conn, self.registry, helper, {
                "request_key": "c1", "why": "Looks complete", "entries": [
                    {"table": CHECKS, "values": {"pet": self.rex, "week_of": "2026-11-02"}}]})
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM core__proposals WHERE table_name = ?",
                                           (CHECKS,)).fetchone()[0], 0)

    def test_the_checked_weeks_have_their_own_sharing_choice(self):
        from dashboard.core import sync_sharing
        self.assertEqual(sync_sharing.current(self.conn, self.registry)[CHECKS], "shared")
        page = self.page("/settings/sharing", self.client(NOW))
        self.assertIn("Weeks checked complete", page)


class PageTests(CompareTestCase):
    def test_the_pets_page_has_the_card_and_the_full_page_renders(self):
        self.feed_week(1)
        client = self.client(NOW)
        pet = self.page(f"/t/pets__pets/{self.rex}", client)
        card = self.section(pet)
        self.assertIn("<h2", pet[pet.index('data-card="compare:pet_feeding__servings:weight"') - 10:pet.index('data-card="compare:pet_feeding__servings:weight"') + 300])
        self.assertIn(CAPTION, words(card))
        self.assertIn("Food put out is what you recorded placing in a bowl or giving as a treat. It does not say "
                      "what Rex ate.", words(card))
        self.assertIn(f'href="/compare/{FEED}/weight?subject={self.rex}"', card)
        self.assertNotIn("<table", card)  # the table is on the full page
        self.assertIn('href="#sec-compare-1">Food and weight</a>', pet)
        page = self.page(f"/compare/{FEED}/weight?subject={self.luna}", client)
        self.assertIn('<strong aria-current="page">Luna</strong>', page)
        self.assertIn("Food: 0 of 12 complete weeks; weight: 0 of 6 dated weigh-ins.", words(page))
        self.page(f"/compare/{FEED}/nope?subject={self.rex}", client, status=404)
        self.assertIn("A year", page)
        year = self.page(f"/compare/{FEED}/weight?subject={self.rex}&weeks=52", client)
        self.assertEqual(year.count('<tr id="compare-'), 52)
        earlier = self.page(f"/compare/{FEED}/weight?subject={self.rex}&end=2026-01-31", client)
        self.assertIn("26 weeks, 04/08/25 to 01/02/26", words(earlier))

    def test_the_card_can_be_moved_hidden_and_widened_like_any_other(self):
        key = f"compare:{FEED}:weight"
        client = self.client(NOW)
        address = f"/t/pets__pets/{self.rex}"

        def keys(page):
            return re.findall(r'data-card="([^"]+)"', page)

        def press(**form):
            reply = client.post("/t/pets__pets/arrange", base_url=BASE,
                                data={"_csrf": client.csrf, "record": str(self.rex), "card": key, **form})
            self.assertEqual(reply.status_code, 302)

        before = keys(self.page(address, client))
        self.assertIn(key, before)
        self.assertIn('href="#sec-compare-1">Food and weight</a>', self.page(address, client))
        self.assertIn('aria-label="Hide Food and weight"', self.page(address + "?mode=arrange", client))
        press(do="earlier")
        self.assertEqual(keys(self.page(address, client)).index(key), before.index(key) - 1)
        press(width="3")
        self.assertIn('class="card span-3" id="sec-compare-1"', self.page(address, client))
        press(do="hide")
        page = self.page(address, client)
        self.assertNotIn(f'data-card="{key}"', page)
        self.assertNotIn('href="#sec-compare-1"', page)

    def test_switched_off_there_is_no_page_or_card_and_records_are_kept(self):
        self.feed_week(1)
        self.check(1)
        settings.set_module_enabled(self.conn, "pet_feeding", False)
        client = self.client(NOW)
        self.page(f"/compare/{FEED}/weight?subject={self.rex}", client, status=404)
        self.assertNotIn('data-card="compare:pet_feeding__servings:weight"', self.page(f"/t/pets__pets/{self.rex}", client))
        settings.set_module_enabled(self.conn, "pet_feeding", True)
        self.assertEqual(self.week(1).status, compare.COMPLETE)

    def test_the_smith_example_has_enough_for_whiskers(self):
        data = self.tmp / "smith"
        load_example.load("smith", data, ROOT / "modules", today=date(2026, 11, 20))
        from dashboard.core import db, records, startup
        report = startup.prepare(data, ROOT / "modules")
        conn = db.connect(data / "dashboard.db")
        self.addCleanup(conn.close)
        registry = records.build_registry(report.loaded)
        whiskers = conn.execute("SELECT id FROM pets__pets WHERE name = 'Whiskers'").fetchone()[0]
        found = compare.build(conn, registry, registry[FEED], whiskers, 26, date(2026, 11, 20), week_start(conn),
                              date(2026, 11, 20))
        self.assertTrue(found.gate.met)
        statuses = [w.status for w in found.weeks]
        self.assertIn(compare.NONE, statuses)  # the fortnight away: no entries, never zero
        self.assertIn(compare.UNCHECKED, statuses)  # a partial week either side of it
        self.assertEqual(found.units, ["g", "piece"])
        rex = conn.execute("SELECT id FROM pets__pets WHERE name = 'Rex'").fetchone()[0]
        self.assertFalse(compare.build(conn, registry, registry[FEED], rex, 26, date(2026, 11, 20),
                                       week_start(conn), date(2026, 11, 20)).gate.met)
