"""Tests for a day on Count this batch and the wording on Review (decision 0333): a count for an earlier day, a day after today refused, and "If you accept, it will say 6 tins" with Change then accept."""
import shutil
from datetime import date, datetime, timedelta, timezone
from unittest import mock

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import db, helpers, proposals, records, settings, startup
from dashboard.web.app import create_app

PORT = 5333
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date.today()


def day(offset):
    return (TODAY + timedelta(days=offset)).isoformat()


class StockCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        shutil.copytree(ROOT / "modules" / "stock", self.tmp / "modules" / "stock")
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.records = records.Records(self.conn, self.registry)
        self.item = self.records.create("stock__items", {"name": "Kidney beans", "unit": "tins"})
        self.records.create("stock__movements", {"item": self.item, "reason": "bought", "amount": 4,
                                                 "happened_on": day(-10)})
        self.lot = self.conn.execute("SELECT id FROM stock__lots WHERE item = ?", (self.item,)).fetchone()[0]
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "Australia")
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        self.web = app.test_client()
        self.web.get("/?key=k", base_url=BASE)
        self.csrf = app.config["CSRF_TOKEN"]

    def post(self, path, **form):
        return self.web.post(path, data=dict(form, _csrf=self.csrf), base_url=BASE)

    def get(self, path):
        response = self.web.get(path, base_url=BASE)
        return response.status_code, response.get_data(as_text=True)

    def total(self):
        return self.records.get("stock__items", self.item)["quantity"]

    def corrections(self):
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM stock__movements WHERE reason LIKE 'counted_%' AND deleted_at IS NULL")]

    count_path = property(lambda self: f"/t/stock__lots/{self.lot}/count")


class CountDayTests(StockCase):

    def test_the_form_asks_for_a_day_with_today_filled_in(self):
        status, page = self.get(self.count_path)
        self.assertEqual(status, 200)
        self.assertIn('name="day"', page)
        today = date.fromisoformat(day(0))
        self.assertIn(f'value="{today:%d/%m/%y}"', page)  # Australia reads day first

    def test_a_count_with_a_day_is_saved_on_that_day(self):
        review = self.post(self.count_path, step="review", counted="6", recorded="4", day=day(-3))
        self.assertEqual(review.status_code, 200)
        self.assertIn("It will be dated", review.get_data(as_text=True))
        saved = self.post(self.count_path, step="save", counted="6", recorded="4", day=day(-3))
        self.assertEqual(saved.status_code, 302)
        [movement] = self.corrections()
        self.assertEqual((movement["happened_on"], movement["amount"], movement["reason"]),
                         (day(-3), 2, "counted_more"))
        self.assertEqual(self.total(), 6)
        self.assertEqual(self.records.get("stock__lots", self.lot)["quantity"], 6)

    def test_no_day_means_today(self):
        self.post(self.count_path, step="save", counted="5", recorded="4")
        self.assertEqual([m["happened_on"] for m in self.corrections()], [day(0)])

    def test_a_day_after_today_is_refused_in_a_sentence(self):
        for step in ("review", "save"):
            response = self.post(self.count_path, step=step, counted="6", recorded="4", day=day(1))
            self.assertEqual(response.status_code, 422)
            self.assertIn("is after today", response.get_data(as_text=True))
        self.assertEqual((self.corrections(), self.total()), ([], 4))

    def test_a_day_before_the_batchs_latest_movement_is_refused(self):
        response = self.post(self.count_path, step="save", counted="6", recorded="4", day=day(-20))
        self.assertEqual(response.status_code, 422)
        self.assertIn("the last time stock came in or went out of this batch", response.get_data(as_text=True))
        with self.assertRaises(records.ValidationError):
            self.records.count_batch("stock__lots", self.lot, "6", 4, happened_on=day(-11))
        self.assertEqual((self.corrections(), self.total()), ([], 4))

    def test_an_earlier_count_never_reorders_later_movements(self):
        self.post(self.count_path, step="save", counted="6", recorded="4", day=day(-3))
        self.records.create("stock__movements", {"item": self.item, "reason": "used", "amount": 1, "lot": self.lot,
                                                 "happened_on": day(-1)})
        self.assertEqual(self.total(), 5)
        # the latest movement is now day(-1), so a count for day(-3) is refused rather than guessed
        response = self.post(self.count_path, step="save", counted="3", recorded="5", day=day(-3))
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.total(), 5)
        self.post(self.count_path, step="save", counted="3", recorded="5", day=day(0))
        self.assertEqual(self.total(), 3)

    def test_nothing_private_is_added(self):
        _status, page = self.get(self.count_path)
        self.assertNotIn("password", page.lower())


class ReviewWordsTests(StockCase):
    def setUp(self):
        super().setUp()
        self.helper, _ = helpers.issue(self.conn, self.data, "Pantry helper", "suggest", ["stock"])
        result, _new = proposals.submit(self.conn, self.registry, self.helper, {
            "request_key": "k1", "why": "From the shopping list",
            "entries": [{"table": "stock__movements", "values": {
                "item": self.item, "reason": "bought", "amount": 2, "happened_on": day(-1)}}]})
        self.pending = result["proposals"][0]["id"]

    def test_review_says_what_accepting_will_say(self):
        _status, page = self.get("/review")
        self.assertIn("If you accept, it will say 6 tins", page)
        self.assertIn("Change then accept", page)
        self.assertEqual(self.total(), 4)  # looking changes nothing

    def test_change_then_accept_uses_the_changed_amount_and_day(self):
        status, page = self.get(f"/review/{self.pending}/change")
        self.assertEqual(status, 200)
        self.assertIn('value="2"', page)
        response = self.post(f"/review/{self.pending}/change", amount="3", day=day(-2))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.total(), 7)
        row = self.conn.execute("SELECT amount, happened_on FROM stock__movements WHERE amount = 3").fetchone()
        self.assertEqual((row[0], row[1]), (3, day(-2)))

    def test_a_bad_change_keeps_the_suggestion_waiting(self):
        for form in ({"amount": "0", "day": day(0)}, {"amount": "x", "day": day(0)}, {"amount": "2", "day": day(2)}):
            self.assertEqual(self.post(f"/review/{self.pending}/change", **form).status_code, 422)
        self.assertEqual(self.total(), 4)
        self.assertIn("If you accept, it will say 6 tins", self.get("/review")[1])

    def test_plain_accept_still_works(self):
        self.post(f"/review/{self.pending}/accept")
        self.assertEqual(self.total(), 6)


class HouseholdTodayCase(StockCase):
    def test_a_count_for_the_households_today_is_accepted_when_this_computer_is_a_day_behind(self):
        """Late evening on this computer is already tomorrow in Sydney: the household's today is what counts."""
        settings.put(self.conn, "household.timezone", "Australia/Sydney")
        evening = datetime(TODAY.year, TODAY.month, TODAY.day, 23, 30, tzinfo=timezone.utc)

        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return evening if tz is None else evening.astimezone(tz)

        with mock.patch("dashboard.core.daily.datetime", Clock):
            sydney_today = (TODAY + timedelta(days=1)).isoformat()
            self.records.check_count_day("stock__lots", self.lot, sydney_today)  # not "after today"
            with self.assertRaises(records.ValidationError):
                self.records.check_count_day("stock__lots", self.lot, (TODAY + timedelta(days=2)).isoformat())

