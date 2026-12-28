"""Tests for decision 0205: Lane B's stock lots and stocktake drafts as regression checks: dates in every place, history in order, units kept, and corrections undone once."""
import html
import re
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import actions, db, on_order, records, settings, startup, unit_change
from dashboard.web.app import create_app

PORT = 5205
assert on_order  # loaded here, so freeze_today fixes its day too when this file runs alone
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2027, 4, 20)  # the draft's fixed household day
ITEMS, LOTS, MOVES = "stock__items", "stock__lots", "stock__movements"


class DraftStockTestCase(TempDirTestCase):
    """Invented Kidney beans: 3 tins on Shelf 3 use by 20/05/27, 10 in the garage use by 20/11/27."""

    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        shutil.copytree(ROOT / "modules" / "stock", self.tmp / "modules" / "stock")
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "Australia")
        place = lambda name, inside=None: self.store.create("stock__places", {"name": name, "inside": inside})  # noqa: E731
        self.shelf = place("Shelf 3", place("Pantry", place("Kitchen")))
        self.garage = place("Grey shelves", place("Garage"))

    def beans(self):
        item = self.store.create(ITEMS, {"name": "Kidney beans", "unit": "tins", "minimum": 6, "quantity": 3,
                                         "place": self.shelf, "expires": "2027-05-20"})
        self.store.create(MOVES, {"item": item, "reason": "bought", "amount": 10, "happened_on": "2027-04-01",
                                  "expires": "2027-11-20", "place": self.garage})
        return item

    def rice(self):
        """Invented rice: 3 kg bought on 1 October 2026 and 1 kg used from that batch the next day."""
        item = self.store.create(ITEMS, {"name": "Dry rice", "unit": "kg"})
        bought = self.store.create(MOVES, {"item": item, "reason": "bought", "amount": 3,
                                           "happened_on": "2026-10-01"})
        lot = self.store.get(MOVES, bought)["lot"]
        used = self.store.create(MOVES, {"item": item, "reason": "used", "amount": 1, "happened_on": "2026-10-02"})
        return item, lot, bought, used

    def lots(self, item):
        return [r["id"] for r in self.conn.execute(f"SELECT id FROM {LOTS} WHERE item = ? ORDER BY id", (item,))]

    def amount(self, table, record_id):
        return self.store.get(table, record_id)["quantity"]

    def audits(self):
        return self.conn.execute("SELECT COUNT(*) FROM core__audit").fetchone()[0]

    def client(self):
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        return client

    def page(self, client, path):
        response = client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200, path)
        return html.unescape(response.get_data(as_text=True))


class DatesEverywhere(DraftStockTestCase):
    """Stock lots checks 8 and 9: the five places a batch's use-by date shows, in each country's order."""

    def surfaces(self, client, item, may):
        return {"item page": self.page(client, f"/t/{ITEMS}/{item}"),
                "batch page": self.page(client, f"/t/{LOTS}/{may}"),
                "batch form": self.page(client, f"/t/{LOTS}/{may}?mode=edit"),
                "Needs attention": self.page(client, "/attention"),
                "supplies sheet": self.page(client, "/sheet/stock/supplies")}

    def test_every_place_shows_the_use_by_date_the_households_way_and_the_stored_date_never_moves(self):
        item = self.beans()
        may = self.lots(item)[0]
        client = self.client()
        for country, shown, hint in (("Australia", "20/05/27", "Day / month / year (DD/MM/YY)"),
                                     ("United Kingdom", "20/05/27", "Day / month / year (DD/MM/YY)"),
                                     ("New Zealand", "20/05/27", "Day / month / year (DD/MM/YY)"),
                                     ("United States", "05/20/27", "Month / day / year (MM/DD/YY)")):
            settings.put(self.conn, "household.country", country)
            for where, text in self.surfaces(client, item, may).items():
                self.assertIn(shown, text, f"{country}: {where}")
                self.assertNotIn("2027-05-20", re.sub(r'value="2027-05-20"|data-[\w-]+="[^"]*"', "", text)
                                 if where == "batch form" else text, f"{country}: {where}")
            self.assertIn(hint, self.surfaces(client, item, may)["batch form"])
            self.assertEqual(self.store.get(LOTS, may)["expires"], "2027-05-20")  # only how it is shown changed


class HistoryInOrder(DraftStockTestCase):
    """Stock lots: the chronology defect from Lane B's PR #281 review, after the guard of decision 0160."""

    def test_a_stock_in_cannot_move_after_a_use_that_took_from_it(self):
        item, lot, bought, used = self.rice()
        before, history = self.store.get(MOVES, bought), self.audits()
        with self.assertRaises(records.ValidationError) as caught:
            self.store.update(MOVES, bought, {"happened_on": "2026-11-01"})
        self.assertEqual(caught.exception.problems["happened_on"],
                         "can't be changed this way: stock from this batch was used on 02/10/26, and nothing else in "
                         "the batch came in by then. Change that Stock out's day or batch first.")
        self.assertEqual((self.store.get(MOVES, bought), self.audits()), (before, history))
        self.store.update(MOVES, bought, {"happened_on": "2026-10-02"})  # the same day as the use is fine
        self.store.update(MOVES, bought, {"happened_on": "2026-09-01"})  # and earlier is fine

    def test_a_stock_in_cannot_be_deleted_or_turned_into_a_use_while_an_earlier_use_needs_it(self):
        item, lot, bought, used = self.rice()
        self.store.create(MOVES, {"item": item, "reason": "bought", "amount": 3, "happened_on": "2026-11-01",
                                  "lot": lot})
        with self.assertRaises(records.ValidationError) as caught:
            self.store.delete(MOVES, bought)
        self.assertIn("can't be done: stock from this batch was used on 02/10/26", caught.exception.problems["delete"])
        with self.assertRaises(records.ValidationError):
            self.store.update(MOVES, bought, {"reason": "given_away", "amount": 1})
        self.assertEqual(self.amount(LOTS, lot), 5)
        self.store.delete(MOVES, used)  # once the use is gone, the stock in may go too
        self.store.delete(MOVES, bought)
        self.assertEqual(self.amount(LOTS, lot), 3)

    def test_a_use_cannot_come_back_before_its_stock_came_in(self):
        item, lot, bought, used = self.rice()
        self.store.delete(MOVES, used)
        self.store.update(MOVES, bought, {"happened_on": "2026-11-01"})
        with self.assertRaises(records.ValidationError) as caught:
            self.store.restore(MOVES, used)
        self.assertIn("its batch had no stock yet on that day", caught.exception.problems["restore"])
        self.assertEqual(self.amount(LOTS, lot), 3)
        self.store.update(MOVES, bought, {"happened_on": "2026-10-01"})
        self.store.restore(MOVES, used)
        self.assertEqual(self.amount(LOTS, lot), 2)

    def test_deleting_the_whole_item_still_works(self):
        item, lot, bought, used = self.rice()
        self.store.delete(ITEMS, item)
        self.store.restore(ITEMS, item)
        self.assertEqual(self.amount(ITEMS, item), 2)

    def test_a_typed_starting_amount_still_lets_an_earlier_use_stand(self):  # decision 0160 kept
        item = self.store.create(ITEMS, {"name": "Dry rice", "unit": "kg", "quantity": 2})
        lot = self.lots(item)[0]
        self.store.create(MOVES, {"item": item, "reason": "used", "amount": 1, "happened_on": "2026-09-01"})
        bought = self.store.create(MOVES, {"item": item, "reason": "bought", "amount": 1,
                                           "happened_on": "2026-08-01", "lot": lot})
        self.store.update(MOVES, bought, {"happened_on": "2026-12-01"})  # the typed amount covers the use
        self.assertEqual(self.amount(LOTS, lot), 2)


class CorrectionsAndUnits(DraftStockTestCase):
    """Stocktake checks 9 and 11 again, and the unit relabel defect from PR #281 together with a count."""

    def test_a_correction_is_undone_once_restored_once_and_keeps_its_count_day(self):
        item = self.beans()
        may = self.lots(item)[0]
        result = self.store.count_batch(LOTS, may, "5", "3")
        movement = self.store.get(MOVES, result["movement"])
        self.assertEqual((movement["reason"], movement["amount"], movement["happened_on"]),
                         ("counted_more", 2, "2027-04-20"))
        self.assertEqual(self.store.get(LOTS, may)["expires"], "2027-05-20")  # the batch keeps its own date
        self.store.delete(MOVES, result["movement"])
        self.assertEqual((self.amount(LOTS, may), self.amount(ITEMS, item)), (3, 13))
        with self.assertRaises(records.RecordNotFound):  # a second delete changes nothing more
            self.store.delete(MOVES, result["movement"])
        for _ in range(2):  # nor does a second restore
            self.store.restore(MOVES, result["movement"])
            self.assertEqual((self.amount(LOTS, may), self.amount(ITEMS, item)), (5, 15))

    def test_a_lower_count_cannot_be_moved_before_its_batch_came_in(self):
        item = self.beans()
        garage = self.lots(item)[1]
        result = self.store.count_batch(LOTS, garage, "8", "10")
        with self.assertRaises(records.ValidationError) as caught:
            self.store.update(MOVES, result["movement"], {"happened_on": "2027-03-01"})
        self.assertIn("had no stock yet on that day", caught.exception.problems["lot"])
        self.assertEqual(self.store.get(MOVES, result["movement"])["happened_on"], "2027-04-20")

    def test_a_count_after_a_unit_change_is_in_the_new_unit_and_older_entries_keep_theirs(self):
        item = self.store.create(ITEMS, {"name": "Dry rice", "unit": "kg"})
        bought = self.store.create(MOVES, {"item": item, "reason": "bought", "amount": 2, "happened_on": "2027-04-01"})
        lot = self.store.get(MOVES, bought)["lot"]
        revision = unit_change.revision(self.store, self.registry[ITEMS], item)
        unit_change.apply(self.store, ITEMS, item, "packs", "convert", revision, actions.new_operation(), factor="4")
        plan = self.store.check_count(LOTS, lot, "6")
        self.assertEqual((plan["recorded"], plan["difference"]), (8, -2))
        result = self.store.count_batch(LOTS, lot, "6", "8")
        self.assertEqual(self.store.get(MOVES, result["movement"])["unit"], "packs")
        self.assertEqual(self.store.get(MOVES, bought)["unit"], "kg")
        self.store.delete(MOVES, result["movement"])  # Undo of the count, in its own unit
        self.assertEqual(self.amount(LOTS, lot), 8)
        with self.assertRaises(records.ValidationError):
            self.store.delete(MOVES, bought)  # 2 kg can never be taken off 8 packs
