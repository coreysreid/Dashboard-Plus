"""Tests for using stock across batches in one reviewed step (decision 0370): the preview, one Stock out per batch oldest first, one Undo, and the rules that stay."""
import re
import shutil
from datetime import date, timedelta

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, records, settings, startup
from dashboard.web.app import create_app

PORT = 5370
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date.today()
NEW = "/t/stock__movements/new"
CONFIRM = "/t/stock__movements/split"


def day(offset):
    return (TODAY + timedelta(days=offset)).isoformat()


class SplitCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        shutil.copytree(ROOT / "modules" / "stock", self.tmp / "modules" / "stock")
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.records = records.Records(self.conn, records.build_registry(self.report.loaded))
        self.item = self.records.create("stock__items", {"name": "Kidney beans", "unit": "tins"})
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "Australia")
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        self.web = app.test_client()
        self.web.get("/?key=k", base_url=BASE)
        self.csrf = app.config["CSRF_TOKEN"]

    def stock_in(self, amount, expires=None, came=-10):
        values = {"item": self.item, "reason": "bought", "amount": amount, "happened_on": day(came)}
        self.records.create("stock__movements", dict(values, **({"expires": day(expires)} if expires else {})))
        return self.conn.execute("SELECT MAX(id) FROM stock__lots").fetchone()[0]

    def post(self, path, **form):
        return self.web.post(path, data=dict(form, _csrf=self.csrf), base_url=BASE)

    def use(self, amount, on=0, **more):
        return self.post(NEW, item=self.item, reason="used", amount=amount, happened_on=day(on), **more)

    def fields(self, page):
        found = re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)">', page)
        return {k: v for k, v in found if k != "_csrf"}

    def confirm(self, page):
        return self.post(CONFIRM, **self.fields(page))

    def held(self):
        return [r[0] for r in self.conn.execute("SELECT quantity FROM stock__lots ORDER BY id")]

    def used(self):
        return [r[0] for r in self.conn.execute(
            "SELECT amount FROM stock__movements WHERE reason = 'used' AND deleted_at IS NULL ORDER BY id")]

    def text(self, response):
        return response.get_data(as_text=True)


class SplitTests(SplitCase):
    def test_two_batches_are_shown_oldest_first_and_saved_on_confirm(self):
        self.stock_in(3, expires=200)
        self.stock_in(2, expires=30)  # the later Stock in has the earlier use-by date
        review = self.text(self.use(4))
        self.assertRegex(review, r"This takes 2 tins from the batch used by [\d/]+ and 2 tins from the batch used by")
        self.assertIn("Use the oldest first.", review)
        self.assertEqual((self.used(), self.held()), ([], [3, 2]))  # the preview changes nothing
        done = self.confirm(review)
        self.assertEqual(done.status_code, 303)
        self.assertEqual((self.used(), self.held()), ([2, 2], [1, 0]))
        self.assertEqual(self.records.get("stock__items", self.item)["quantity"], 1)

    def test_three_batches_with_an_undated_one_last(self):
        self.stock_in(5)  # no use-by date, the first one in
        self.stock_in(1, expires=90)
        self.stock_in(2, expires=20)
        review = self.text(self.use(6))
        self.assertRegex(review, r"takes 2 tins from the batch used by [\d/]+, 1 tin from the batch used by [\d/]+ "
                                 r"and 3 tins from the batch with no use-by date\.")
        self.confirm(review)
        self.assertEqual((self.used(), self.held()), ([2, 1, 3], [2, 0, 0]))

    def test_going_back_keeps_the_form_and_saves_nothing(self):
        self.stock_in(2, expires=30)
        self.stock_in(3, expires=60)
        review = self.text(self.use(4))
        self.assertIn("Confirm and record", review)
        back = self.post("/t/stock__movements/split/back", **self.fields(review))
        self.assertEqual(back.status_code, 200)
        self.assertIn('value="4"', self.text(back))
        self.assertEqual(self.used(), [])

    def test_a_double_press_saves_once(self):
        self.stock_in(2, expires=30)
        self.stock_in(3, expires=60)
        review = self.text(self.use(4))
        first, second = self.confirm(review), self.confirm(review)
        self.assertEqual(first.headers["Location"], second.headers["Location"])
        self.assertEqual((self.used(), self.held()), ([2, 2], [0, 1]))

    def test_one_undo_reverses_every_part(self):
        self.stock_in(2, expires=30)
        self.stock_in(3, expires=60)
        where = self.confirm(self.text(self.use(4))).headers["Location"]
        page = self.web.get(where, base_url=BASE).get_data(as_text=True)
        self.assertIn("Used across batches: 2 tins from the batch used by", page)
        self.assertEqual(self.post(where + "/undo").status_code, 303)
        self.assertEqual((self.used(), self.held()), ([], [2, 3]))
        self.assertEqual(self.post(where + "/undo").status_code, 409)  # already undone: nothing more changes
        self.assertEqual(self.held(), [2, 3])

    def test_a_stale_preview_is_refused(self):
        self.stock_in(2, expires=30)
        self.stock_in(3, expires=60)
        review = self.text(self.use(4))
        self.use(1, on=0, lot=1)  # meanwhile one tin comes from the first batch
        self.assertEqual(self.confirm(review).status_code, 409)
        self.assertEqual((self.used(), self.held()), ([1], [1, 3]))

    def test_a_day_before_a_later_batch_came_in_leaves_it_out(self):
        self.stock_in(2, expires=30)
        self.stock_in(2, expires=60)
        self.stock_in(5, expires=90, came=-1)  # arrived yesterday: no use on an earlier day can come from it
        review = self.text(self.use(3, on=-5))
        self.assertIn("takes 2 tins from the batch used by", review)
        self.confirm(review)
        self.assertEqual(self.held(), [0, 1, 5])
        refused = self.use(5, on=-5)
        self.assertEqual(refused.status_code, 422)
        self.assertIn("Stock that came in later", self.text(refused))

    def test_more_than_the_total_is_still_refused(self):
        self.stock_in(2, expires=30)
        self.stock_in(3, expires=60)
        refused = self.use(6)
        self.assertEqual(refused.status_code, 422)
        self.assertIn("only 5 left", self.text(refused))
        self.assertEqual(self.used(), [])

    def test_a_chosen_batch_is_never_split(self):
        first = self.stock_in(2, expires=30)
        self.stock_in(3, expires=60)
        refused = self.use(4, lot=first)
        self.assertEqual(refused.status_code, 422)
        self.assertNotIn("Confirm and record", self.text(refused))
        self.assertEqual((self.used(), self.held()), ([], [2, 3]))

    def test_a_use_that_fits_the_oldest_batch_is_saved_at_once(self):
        self.stock_in(2, expires=30)
        self.stock_in(3, expires=60)
        self.assertEqual(self.use(2).status_code, 302)
        self.assertEqual((self.used(), self.held()), ([2], [0, 3]))

    def test_history_and_recent_activity_show_the_parts(self):
        self.stock_in(2, expires=30)
        self.stock_in(3, expires=60)
        self.confirm(self.text(self.use(4)))
        ids = [r[0] for r in self.conn.execute("SELECT id FROM stock__movements WHERE reason = 'used' ORDER BY id")]
        page = self.web.get(f"/t/stock__movements/{ids[0]}", base_url=BASE).get_data(as_text=True)
        self.assertIn("used across batches: 2 tins from the batch used by", page)
        recent = self.web.get("/recent", base_url=BASE).get_data(as_text=True)
        self.assertGreaterEqual(recent.count("to Stock in and out"), 4)  # two Stock ins and the two parts

    def test_the_review_works_without_scripts_and_shows_no_money(self):
        self.stock_in(2, expires=30)
        self.stock_in(3, expires=60)
        review = self.text(self.use(4))
        self.assertIn(f'<form method="post" action="{CONFIRM}"', review)
        self.assertIn('formaction="/t/stock__movements/split/back"', review)
        self.assertNotRegex(review, r"onclick|<script(?![^>]*\ssrc=)")
        self.assertNotRegex(review.lower(), r"price|cost|paid")
