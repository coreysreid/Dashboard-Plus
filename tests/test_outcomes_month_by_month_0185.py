"""Tests for Month by month (decision 0185): an empty month without the household's word never reads 0, with it reads 0, take back and Undo, deleted entries left out, helpers refused, private and health lists refused, and no judgement words."""
import re
import shutil
import sqlite3
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, helpers, outcomes, records, settings, startup
from dashboard.web.app import create_app

PORT = 5185
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 12, 11)
STOCK, MOVES, GARDEN, WORK = "stock__movements.thrown_away", "stock__movements", "garden__jobs", "home_care__work_done"
NOT_COUNTED = "Not counted yet: you haven't said every entry is in"
JUDGEMENT = ("score", "streak", "target", "goal", "saved", "improv", "well done", "great", "good job", "bad", "missed",
             "failed", "better", "worse", "reduced")


class OutcomesTestCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        for name in ("people", "stock", "home_care", "garden"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "GB")  # dates typed day first
        self.item = self.store.create("stock__items", {"name": "Tinned tomatoes", "category": "pantry", "unit": "tins"})
        self.store.create(MOVES, {"item": self.item, "reason": "bought", "amount": 12, "happened_on": "2026-08-01"})
        self.measure = outcomes.find(self.registry, STOCK)

    def move(self, day, reason="thrown_away", amount=1):
        return self.store.create(MOVES, {"item": self.item, "reason": reason, "amount": amount, "happened_on": day})

    def month(self, year, month, key=STOCK):
        measure = outcomes.find(self.registry, key)
        found = outcomes.months(self.conn, measure, date(year, month, 1), TODAY, shown=1)
        return found[0]

    def client(self):
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        app.config["TODAY"] = lambda: TODAY
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def text(self, client=None, path="/outcomes"):
        response = (client or self.client()).get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200, path)
        page = response.get_data(as_text=True)
        main = page[page.index("<main"):page.index("</main>")] if "<main" in page else page
        main = re.sub(r"<style>.*?</style>", " ", main, flags=re.S)
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)).replace("&#39;", "'")

    def section(self, text, title):
        start = text.index(f" {title} ")
        ends = [text.find(t, start + 1) for t in (" Garden jobs done ", " Home care jobs done ", " Thrown away or expired ",
                                                  " Earlier months")]
        return text[start:min(e for e in ends if e > start)]

    def say(self, client, since, through, key=STOCK):
        return client.post("/outcomes/say", data={"_csrf": client.csrf, "measure": key, "since": since,
                                                  "through": through}, base_url=BASE)

    def rows(self):
        return self.conn.execute("SELECT * FROM core__complete_through ORDER BY id").fetchall()


class EmptyMonthTests(OutcomesTestCase):
    def test_an_empty_month_without_the_households_word_is_never_zero(self):
        month = self.month(2026, 10)
        self.assertFalse(month.counted)
        self.assertIsNone(month.count)
        stock = self.section(self.text(), "Thrown away or expired")
        self.assertIn(f"October 2026: {NOT_COUNTED}", stock)
        self.assertNotIn("0 entries", stock)
        self.assertNotRegex(stock, r"\b0\b")

    def test_entries_without_the_households_word_are_not_counted_either(self):
        self.move("2026-10-03")
        self.assertIsNone(self.month(2026, 10).count)
        self.assertIn(f"October 2026: {NOT_COUNTED}", self.text())

    def test_with_the_households_word_an_empty_month_reads_zero(self):
        outcomes.say(self.conn, STOCK, "2026-09-01", "2026-11-30", TODAY)
        month = self.month(2026, 10)
        self.assertTrue(month.counted)
        self.assertEqual(month.count, 0)
        stock = self.section(self.text(), "Thrown away or expired")
        self.assertIn("October 2026: 0 entries", stock)
        self.assertIn("September 2026: 0 entries", stock)
        self.assertIn(f"August 2026: {NOT_COUNTED}", stock)  # before the first day said
        self.assertIn(f"December 2026 (so far): {NOT_COUNTED}", stock)  # after the last day said

    def test_thrown_away_and_expired_count_as_entries_and_used_does_not(self):
        self.move("2026-10-03", amount=2)
        self.move("2026-10-20", reason="expired")
        self.move("2026-10-21", reason="used", amount=3)
        self.move("2026-10-22", reason="given_away")
        outcomes.say(self.conn, STOCK, "2026-10-01", "2026-10-31", TODAY)
        self.assertEqual(self.month(2026, 10).count, 2)
        self.assertIn("October 2026: 2 entries", self.text())

    def test_a_month_only_partly_covered_is_not_counted(self):
        outcomes.say(self.conn, STOCK, "2026-10-02", "2026-11-15", TODAY)
        self.assertFalse(self.month(2026, 10).counted)
        self.assertFalse(self.month(2026, 11).counted)
        outcomes.say(self.conn, STOCK, "2026-10-01", "2026-12-11", TODAY)
        self.assertTrue(self.month(2026, 11).counted)
        self.assertFalse(self.month(2026, 12).counted)  # this month has not ended

    def test_a_day_after_today_or_dates_the_wrong_way_round_are_refused_and_nothing_is_saved(self):
        client = self.client()
        response = self.say(client, "01/11/26", "31/12/26")
        self.assertEqual(response.status_code, 400)
        self.assertIn("The last day can&#39;t be after today.", response.get_data(as_text=True))
        response = self.say(client, "30/11/26", "01/11/26")
        self.assertIn("The first day must be on or before the last day.", response.get_data(as_text=True))
        self.assertIn('value="30/11/26"', response.get_data(as_text=True))  # what was typed stays in the form
        self.assertEqual(self.rows(), [])

    def test_dates_are_typed_the_households_way(self):
        client = self.client()
        response = self.say(client, "01/09/26", "30/11/26")
        self.assertEqual(response.status_code, 303)
        (row,) = self.rows()
        self.assertEqual((row["since"], row["through"], row["said_by"]), ("2026-09-01", "2026-11-30", "person"))
        text = self.text(client, response.headers["Location"])
        self.assertIn("You said everything thrown away or expired is in from 1 September 2026 through 30 November 2026",
                      text)


class TakeBackTests(OutcomesTestCase):
    def test_take_back_then_undo(self):
        client = self.client()
        self.say(client, "01/10/26", "31/10/26")
        row = self.rows()[0]["id"]
        self.assertTrue(self.month(2026, 10).counted)
        response = client.post("/outcomes/take-back", data={"_csrf": client.csrf, "measure": STOCK, "row": row},
                               base_url=BASE)
        self.assertEqual(response.status_code, 303)
        self.assertFalse(self.month(2026, 10).counted)
        text = self.text(client, response.headers["Location"])
        self.assertIn("Taken back: Thrown away or expired.", text)
        self.assertIn(f"October 2026: {NOT_COUNTED}", text)
        self.assertIsNotNone(self.rows()[0]["taken_back_at"])  # kept in history
        client.post("/outcomes/put-back", data={"_csrf": client.csrf, "measure": STOCK, "row": row}, base_url=BASE)
        self.assertTrue(self.month(2026, 10).counted)
        self.assertIn("October 2026: 0 entries", self.text(client))

    def test_undo_straight_after_saying_takes_it_back(self):
        client = self.client()
        response = self.say(client, "01/10/26", "31/10/26")
        text = self.text(client, response.headers["Location"])
        self.assertIn("Saved: Thrown away or expired.", text)
        row = self.rows()[0]["id"]
        client.post("/outcomes/take-back", data={"_csrf": client.csrf, "measure": STOCK, "row": row}, base_url=BASE)
        self.assertFalse(self.month(2026, 10).counted)

    def test_a_second_press_or_an_old_page_changes_nothing(self):
        first = outcomes.say(self.conn, STOCK, "2026-09-01", "2026-09-30", TODAY)
        second = outcomes.say(self.conn, STOCK, "2026-09-01", "2026-10-31", TODAY)
        self.assertFalse(outcomes.take_back(self.conn, STOCK, first))  # not the one that holds now
        self.assertTrue(outcomes.take_back(self.conn, STOCK, second))
        self.assertFalse(outcomes.take_back(self.conn, STOCK, second))
        self.assertEqual(outcomes.current(self.conn, STOCK)["id"], first)  # the one said before holds again
        self.assertTrue(self.month(2026, 9).counted)
        self.assertFalse(self.month(2026, 10).counted)
        third = outcomes.say(self.conn, STOCK, "2026-11-01", "2026-11-30", TODAY)
        self.assertFalse(outcomes.put_back(self.conn, STOCK, second))  # Undo never goes behind a later word
        self.assertEqual(outcomes.current(self.conn, STOCK)["id"], third)

    def test_each_count_keeps_its_own_word(self):
        outcomes.say(self.conn, STOCK, "2026-10-01", "2026-10-31", TODAY)
        self.assertFalse(self.month(2026, 10, key=f"{GARDEN}.done").counted)
        self.assertFalse(self.month(2026, 10, key=f"{WORK}.done").counted)


class DeletedTests(OutcomesTestCase):
    def test_deleted_entries_are_not_counted_and_a_restore_counts_again(self):
        keep = self.move("2026-10-03")
        gone = self.move("2026-10-04")
        outcomes.say(self.conn, STOCK, "2026-10-01", "2026-10-31", TODAY)
        self.assertEqual(self.month(2026, 10).count, 2)
        self.store.delete(MOVES, gone)
        self.assertEqual(self.month(2026, 10).count, 1)
        self.assertIn("October 2026: 1 entry", self.text())
        self.store.restore(MOVES, gone)
        self.assertEqual(self.month(2026, 10).count, 2)
        self.assertTrue(keep)

    def test_a_change_after_the_households_word_is_said_beside_the_month(self):
        self.move("2026-10-03")
        said = outcomes.say(self.conn, STOCK, "2026-10-01", "2026-10-31", TODAY)
        self.conn.execute("UPDATE core__complete_through SET said_at = '2000-01-01T00:00:00+00:00' WHERE id = ?",
                          (said,))
        self.conn.commit()
        self.assertEqual(self.month(2026, 10).changed, 1)
        self.assertIn("1 added, changed or deleted after you said this", self.text())

    def test_garden_jobs_count_only_jobs_marked_done_and_home_care_counts_work_done(self):
        self.store.create(GARDEN, {"title": "Weed the onions", "done": True, "done_on": "2026-10-05"})
        self.store.create(GARDEN, {"title": "Sow broad beans", "done": False})
        outcomes.say(self.conn, f"{GARDEN}.done", "2026-10-01", "2026-10-31", TODAY)
        self.assertEqual(self.month(2026, 10, key=f"{GARDEN}.done").count, 1)
        self.assertIn("October 2026: 1 job done", self.section(self.text(), "Garden jobs done"))
        job = self.store.create("home_care__jobs", {"name": "Clear gutters", "kind": "gutters"})
        self.store.create(WORK, {"job": job, "done_on": "2026-10-09"})
        self.store.create(WORK, {"job": job, "done_on": "2026-10-23"})
        outcomes.say(self.conn, f"{WORK}.done", "2026-10-01", "2026-10-31", TODAY)
        self.assertEqual(self.month(2026, 10, key=f"{WORK}.done").count, 2)
        self.assertIn("October 2026: 2 jobs done", self.section(self.text(), "Home care jobs done"))


class HelperTests(OutcomesTestCase):
    def test_a_helper_cannot_say_every_entry_is_in(self):
        _helper, key = helpers.issue(self.conn, self.data, "Kitchen helper", "suggest", ["stock"])
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        web = app.test_client()
        auth = {"Authorization": f"Bearer {key}"}
        response = web.post("/outcomes/say", data={"measure": STOCK, "since": "01/10/26", "through": "31/10/26"},
                            headers=auth, base_url=BASE)
        self.assertIn(response.status_code, (302, 303, 400, 403))
        for path in ("/api/v1/outcomes", "/api/v1/outcomes/say"):
            self.assertEqual(web.post(path, json={"measure": STOCK}, headers=auth, base_url=BASE).status_code, 404)
        self.assertEqual(self.rows(), [])

    def test_only_a_person_is_stored_as_saying_it(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO core__complete_through (measure, since, through, said_at, said_by) "
                              "VALUES (?, '2026-10-01', '2026-10-31', 'now', 'helper')", (STOCK,))


class DeclarationTests(OutcomesTestCase):
    def outcome(self, extra=""):
        return f'''[tables.log]
title = "Log"
suggestions = false
{extra}
columns.day = {{ type = "date", required = true }}
columns.kind = {{ type = "choice", choices = ["a", "b"] }}
columns.note = {{ type = "text", sensitive = true }}

[[tables.log.outcomes]]
key = "a"
title = "A entries"
when = "day"
where = {{ kind = "a" }}
every = "every a entry"
entry = ["entry", "entries"]
'''

    def problems(self, tables):
        from dashboard.core import modules
        self.make_module("demo_out", tables=tables, labels=None, root="other")
        return modules.discover(self.tmp / "other")[1]

    def test_an_ordinary_list_may_declare_a_count(self):
        self.assertEqual(self.problems(self.outcome()), {})

    def test_private_and_health_lists_are_refused(self):
        for extra in ("private = true", "health = true"):
            found = self.problems(self.outcome(extra))
            self.assertIn("a private or health list can't be counted", " ".join(found.get("demo_out", [])), extra)
            shutil.rmtree(self.tmp / "other")

    def test_a_private_column_cannot_narrow_a_count(self):
        found = self.problems(self.outcome().replace('where = { kind = "a" }', 'where = { note = "a" }'))
        self.assertIn("in 'where', 'note' must be a choice column that is not private", " ".join(found["demo_out"]))


class PageTests(OutcomesTestCase):
    def test_home_links_the_page_quietly(self):
        page = self.client().get("/", base_url=BASE).get_data(as_text=True)
        self.assertIn('href="/outcomes"', page)
        self.assertEqual(page.count('href="/outcomes"'), 1)

    def test_no_scores_streaks_targets_or_judgement_words(self):
        self.move("2026-10-03")
        outcomes.say(self.conn, STOCK, "2026-09-01", "2026-11-30", TODAY)
        text = self.text().lower()
        for word in JUDGEMENT:
            self.assertNotIn(word, text, word)
        self.assertNotIn("%", text)

    def test_earlier_months_page_back(self):
        outcomes.say(self.conn, STOCK, "2026-01-01", "2026-06-30", TODAY)
        text = self.text(path="/outcomes?to=2026-06")
        self.assertIn("June 2026: 0 entries", text)
        self.assertIn("January 2026: 0 entries", text)
        self.assertIn("Later months", text)
