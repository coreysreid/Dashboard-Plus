"""Tests for Recent activity (decision 0338): the last 30 days newest first by day in plain sentences with links, never a stored value, private and health lists only after Show, removed with Undo, pages of 50, and the empty words."""
import re
import shutil
from datetime import date, timedelta

from support import ROOT, TempDirTestCase
from dashboard.core import daily, db, records, settings, startup
from dashboard.web.app import create_app

PORT = 5338
BASE = f"http://127.0.0.1:{PORT}"
ITEMS, VISITS, PEOPLE, LOANS = "stock__items", "person_visits__visits", "people__people", "lent_out__loans"
SECRET_NOTE = "Invented note giraffe 7712"
SECRET_REASON = "Invented reason zebra 4410"
SECRET_AMOUNT = "7321"
MODULES = ("people", "person_visits", "stock", "lent_out")


def words(page):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<style>.*?</style>", " ", page, flags=re.S)))


class RecentCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        for name in MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, daily.ZONE_KEY, "UTC")
        self.registry = records.build_registry(self.report.loaded)
        self.when = "2026-01-01T12:00:00+00:00"
        self.store = records.Records(self.conn, self.registry, clock=lambda: self.when)
        self.today = self.app_today()
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.rosa = self.make(PEOPLE, 40, name="Rosa Garcia", lives_here=True)

    def app_today(self):
        return date.today()

    def make(self, table, ago, **values):
        """Create a record as if `ago` days ago."""
        self.when = f"{(self.today - timedelta(days=ago)).isoformat()}T12:00:00+00:00"
        return self.store.create(table, values)

    def at(self, ago):
        self.when = f"{(self.today - timedelta(days=ago)).isoformat()}T12:00:00+00:00"

    def client(self):
        client = self.app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = self.app.config["CSRF_TOKEN"]
        return client

    def page(self, client=None, path="/recent"):
        reply = (client or self.client()).get(path, base_url=BASE)
        self.assertEqual(reply.status_code, 200)
        return reply.get_data(as_text=True)

    def shown(self, client=None, path="/recent"):
        client = client or self.client()
        reply = client.post(path, base_url=BASE, data={"_csrf": client.csrf})
        self.assertEqual(reply.status_code, 200)
        return reply.get_data(as_text=True)


class ListedTests(RecentCase):
    def test_added_changed_and_removed_are_plain_sentences_newest_first_with_links(self):
        beans = self.make(ITEMS, 3, name="Kidney beans", category="pantry", quantity=4)
        self.at(1)
        self.store.update(ITEMS, beans, {"minimum": 9})
        soup = self.make(ITEMS, 0, name="Tomato soup", category="pantry", quantity=2)
        self.at(0)
        self.store.delete(ITEMS, soup)
        text = words(self.page())
        self.assertIn("Added ‘Kidney beans’ to", text)
        self.assertIn("Changed ‘Kidney beans’ in", text)
        self.assertIn("Removed ‘Tomato soup’ from", text)
        self.assertNotIn("Added ‘Tomato soup’", text, "added and removed the same day is only the removal")
        self.assertLess(text.index("Removed ‘Tomato soup’"), text.index("Changed ‘Kidney beans’"))
        self.assertLess(text.index("Changed ‘Kidney beans’"), text.index("Added ‘Kidney beans’"))
        page = self.page()
        self.assertIn(f'href="/t/{ITEMS}/{beans}"', page)
        self.assertIn("Today ·", text)
        self.assertIn("Yesterday ·", text)

    def test_no_stored_value_is_on_the_page(self):
        item = self.make(ITEMS, 2, name="Rice", category="pantry", quantity=int(SECRET_AMOUNT), notes=SECRET_NOTE)
        self.at(1)
        self.store.update(ITEMS, item, {"notes": SECRET_NOTE + " again", "minimum": 8812})
        client = self.client()
        for page in (self.page(client), self.shown(client)):
            text = words(page)
            self.assertIn("Added ‘Rice’ to", text)
            for never in (SECRET_NOTE, SECRET_AMOUNT, "8812"):
                self.assertNotIn(never, page)

    def test_a_press_of_mark_returned_is_one_line_and_an_undone_one_is_left_out(self):
        loan = self.make(LOANS, 2, name="Ladder", borrower=self.rosa, due_back=self.today.isoformat())
        self.at(1)
        self.store.action(LOANS, loan, "returned", op="op-one-aaaaaaaaaaaaaaaa", today=self.today)
        text = words(self.page())
        self.assertIn("Marked ‘Ladder’ returned", text)
        self.assertEqual(text.count("Changed ‘Ladder"), 0, "the press is not also told as a change")

    def test_the_same_change_to_one_record_on_one_day_is_one_line(self):
        item = self.make(ITEMS, 1, name="Flour", category="pantry")
        self.at(0)
        for n in (2, 3, 4):
            self.store.update(ITEMS, item, {"minimum": n})
        text = words(self.page())
        self.assertEqual(text.count("Changed ‘Flour’ in Stock items (3 times)"), 1)
        self.assertEqual(text.count("(3 times)"), 1)

    def test_only_the_last_30_days_are_covered(self):
        self.make(ITEMS, 29, name="Inside item", category="pantry")
        self.make(ITEMS, 30, name="Outside item", category="pantry")
        text = words(self.page())
        self.assertIn("Inside item", text)
        self.assertNotIn("Outside item", text)

    def test_nothing_in_30_days_says_so(self):
        self.make(ITEMS, 45, name="Old item", category="pantry")
        text = words(self.page())
        self.assertIn("Nothing has happened in the last 30 days.", text)
        self.assertNotIn("Old item", text)


class PrivateTests(RecentCase):
    def test_private_and_health_rows_wait_for_show_and_only_a_count_is_told(self):
        self.make(ITEMS, 1, name="Plain item", category="pantry")
        visit = self.make(VISITS, 1, person=self.rosa, day="2026-11-20", kind="mental_health",
                          reason=SECRET_REASON, notes=SECRET_NOTE)
        client = self.client()
        page = self.page(client)
        text = words(page)
        self.assertIn("Plain item", text)
        self.assertIn("1 change in private, health or money lists is not listed.", text)
        self.assertNotIn(f"/t/{VISITS}/{visit}", page)
        self.assertNotIn(SECRET_REASON, page)
        self.assertIn("press Show", text)
        after = self.shown(client)
        self.assertIn(f'href="/t/{VISITS}/{visit}"', after)
        self.assertNotIn(SECRET_REASON, after)
        self.assertNotIn(SECRET_NOTE, after)
        self.assertNotIn(f"/t/{VISITS}/{visit}", self.page(client), "a new request is closed again")

    def test_only_private_changes_still_says_how_many_and_offers_show(self):
        self.make(VISITS, 1, person=self.rosa, day="2026-11-20", kind="mental_health", reason=SECRET_REASON)
        text = words(self.page())
        self.assertIn("is not listed", text)
        self.assertNotIn("Nothing has happened", text)


class RemovedTests(RecentCase):
    def test_a_removed_record_has_undo_that_puts_it_back_once(self):
        item = self.make(ITEMS, 0, name="Candles", category="pantry")
        self.store.delete(ITEMS, item)
        client = self.client()
        page = self.page(client)
        self.assertIn("(removed)", words(page))
        self.assertIn(f'action="/t/{ITEMS}/{item}/restore"', page)
        reply = client.post(f"/t/{ITEMS}/{item}/restore", base_url=BASE, data={"_csrf": client.csrf})
        self.assertEqual(reply.status_code, 302)
        text = words(self.page(client))
        self.assertIn("Put back ‘Candles’", text)
        self.assertNotIn(f'action="/t/{ITEMS}/{item}/restore"', self.page(client))


class PagingTests(RecentCase):
    def test_pages_of_50_with_newer_and_older(self):
        for n in range(120):
            self.make(ITEMS, 0, name=f"Thing {n:03d}", category="pantry")
        client = self.client()
        first = self.page(client)
        self.assertIn("Changes 1 to 50 of 120", words(first))
        self.assertEqual(words(first).count("Added ‘Thing"), 50)
        self.assertIn("Thing 119", first)
        self.assertIn('href="/recent?page=2"', first)
        self.assertNotIn(">Newer<", first)
        third = self.page(client, "/recent?page=3")
        self.assertIn("Changes 101 to 120 of 120", words(third))
        self.assertEqual(words(third).count("Added ‘Thing"), 20)
        self.assertNotIn(">Older<", third)
        past = self.page(client, "/recent?page=99")
        self.assertIn("101 to 120 of 120", words(past))
        self.assertIn("1 to 50 of 120", words(self.page(client, "/recent?page=abc")))

    def test_paging_after_show_keeps_pressed_buttons(self):
        for n in range(60):
            self.make(ITEMS, 0, name=f"Thing {n:03d}", category="pantry")
        self.make(VISITS, 0, person=self.rosa, day="2026-11-20", kind="mental_health", reason=SECRET_REASON)
        shown = self.shown()
        self.assertIn("1 to 50 of 61", words(shown))
        self.assertIn('<form method="post" action="/recent?page=2"', shown)
        self.assertNotIn(SECRET_REASON, shown)


class ReachTests(RecentCase):
    def test_home_links_to_it_and_help_has_the_section(self):
        client = self.client()
        self.assertIn('href="/recent"', self.page(client, "/"))
        page = self.page(client)
        self.assertIn('href="/help/month-by-month#recent-activity"', page)
        self.assertIn('id="recent-activity"', self.page(client, "/help/month-by-month"))

    def test_the_page_is_an_equal_two_column_table_and_history_is_not_changed(self):
        self.make(ITEMS, 0, name="Salt", category="pantry")
        before = self.conn.execute("SELECT COUNT(*) FROM core__audit").fetchone()[0]
        page = self.page()
        self.assertEqual(page.count('<th scope="col" style="width: 50%">'), 2)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__audit").fetchone()[0], before)
