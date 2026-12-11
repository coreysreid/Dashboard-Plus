"""Tests for Undo on Review (decision 0164): one press takes off what an acceptance added, refused once anything was changed or used since, rejected rows put back, and the odometer check read inside the save."""
import re
from datetime import date
from unittest import mock
from urllib.parse import parse_qs, urlparse

from dashboard.core import db, helpers, proposals, proposals_undo, records, startup
from support import EXAMPLE_HOUSEHOLDS
from test_module_vehicle_running import BASE, LOWER, READINGS, ROOT, RunningTestCase

ITEMS, LOTS, MOVES = "stock__items", "stock__lots", "stock__movements"


class ReviewUndoTestCase(RunningTestCase):
    def setUp(self):
        super().setUp()
        self.helper, _ = helpers.issue(self.conn, self.data, "Pantry helper", "suggest",
                                       ["stock", "vehicles", "vehicle_running"])
        self.rice = self.records.create(ITEMS, {"name": "Demo rice", "unit": "kg"})
        self.keys = 0

    def send(self, *entries) -> list[int]:
        """Send one batch from the helper; return its suggestions' ids in order."""
        self.keys += 1
        result, _new = proposals.submit(self.conn, self.registry, self.helper,
                                  {"request_key": f"k{self.keys}", "why": "From the shopping list",
                                   "entries": [{"table": t, "values": v} for t, v in entries]})
        return [p["id"] for p in result["proposals"]]

    def stock_in(self, item, amount=2):
        return MOVES, {"item": item, "reason": "bought", "amount": amount, "happened_on": "2026-11-18"}

    def read(self, distance, at="2026-11-21T09:00"):
        return READINGS, {"vehicle": self.car, "read_at": at, "distance": distance, "unit": "km"}

    def status(self, proposal_id) -> str:
        return self.conn.execute("SELECT status FROM core__proposals WHERE id = ?", (proposal_id,)).fetchone()[0]

    def live(self, table) -> int:
        return self.conn.execute(f"SELECT COUNT(*) FROM {table} WHERE deleted_at IS NULL").fetchone()[0]

    def quantity(self, item=None) -> float:
        return self.conn.execute(f"SELECT quantity FROM {ITEMS} WHERE id = ?", (item or self.rice,)).fetchone()[0]

    @staticmethod
    def undo_ids(response) -> list[str]:
        return parse_qs(urlparse(response.headers["Location"]).query).get("u", [])

    def press_undo(self, client, ids):
        response = client.post("/review/undo", data={"_csrf": client.csrf, "u": ids}, base_url=BASE)
        return response.headers["Location"]


class UndoAfterAcceptance(ReviewUndoTestCase):
    def test_undo_of_a_single_accept_takes_off_exactly_what_it_added(self):
        (pending,) = self.send(self.stock_in(self.rice))
        client = self.client()
        accepted = self.post(client, f"/review/{pending}/accept")
        ids = self.undo_ids(accepted)
        self.assertEqual(len(ids), 1)
        page = self.page(accepted.headers["Location"], client)
        self.assertIn("Added to Stock in and out.", page)
        self.assertIn("data-review-undo", page)
        self.assertEqual((self.live(MOVES), self.live(LOTS), self.quantity()), (1, 1, 2))
        where = self.press_undo(client, ids)
        self.assertIn("done=undone_accepted", where)
        self.assertIn("Undone. 1 suggestion is waiting on Review again", self.page(where, client))
        self.assertEqual((self.live(MOVES), self.live(LOTS), self.quantity()), (0, 0, 0))
        self.assertEqual(self.status(pending), "pending")
        self.assertIn("Demo rice", self.page("/review", client))  # waiting on Review again
        # Nothing is lost: the Stock in and its batch are kept in history as deleted, and can be read there.
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {MOVES}").fetchone()[0], 1)
        # The helper reads it as waiting again, with no record id.
        row = proposals.batch_result(self.conn, self.conn.execute(
            "SELECT batch_id FROM core__proposals WHERE id = ?", (pending,)).fetchone()[0], detail=True)["proposals"][0]
        self.assertEqual((row["status"], row["record_id"]), ("pending", None))
        # And it can be accepted again as usual.
        self.post(client, f"/review/{pending}/accept")
        self.assertEqual(self.quantity(), 2)

    def test_undo_of_accept_all_takes_off_every_group_and_its_new_records(self):
        item, stock, reading = self.send((ITEMS, {"name": "Demo oats", "unit": "packs"}),
                                         self.stock_in({"ref": 0}, 3), self.read(48600))
        self.reading(48500)
        client = self.client()
        batch = self.conn.execute("SELECT batch_id FROM core__proposals WHERE id = ?", (item,)).fetchone()[0]
        accepted = self.post(client, f"/review/batch/{batch}/accept-all")
        ids = self.undo_ids(accepted)
        self.assertEqual(len(ids), 2)  # one for each group, taken back by one press
        self.assertIn("data-review-undo", self.page(accepted.headers["Location"], client))
        self.assertEqual((self.live(ITEMS), self.live(MOVES), self.live(READINGS)), (2, 1, 2))
        self.assertIn("done=undone_accepted", self.press_undo(client, ids))
        self.assertEqual((self.live(ITEMS), self.live(LOTS), self.live(MOVES), self.live(READINGS)), (1, 0, 0, 1))
        self.assertEqual({self.status(i) for i in (item, stock, reading)}, {"pending"})

    def test_undo_of_accept_ticked(self):
        first, second = self.send(self.stock_in(self.rice, 1), self.stock_in(self.rice, 4))
        client = self.client()
        accepted = self.post(client, "/review/ticked/accept", ids=[str(first), str(second)])
        self.assertEqual(self.quantity(), 5)
        self.press_undo(client, self.undo_ids(accepted))
        self.assertEqual((self.quantity(), self.live(MOVES)), (0, 0))
        self.assertEqual((self.status(first), self.status(second)), ("pending", "pending"))

    def test_a_double_click_on_undo_changes_nothing_the_second_time(self):
        (pending,) = self.send(self.stock_in(self.rice))
        client = self.client()
        ids = self.undo_ids(self.post(client, f"/review/{pending}/accept"))
        self.press_undo(client, ids)
        again = self.press_undo(client, ids)
        self.assertIn("done=undo_already", again)
        self.assertIn("That was already undone. Nothing more changed.", self.page(again, client))
        self.assertEqual((self.status(pending), self.live(MOVES), self.quantity()), ("pending", 0, 0))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__audit WHERE action = 'unaccept'").fetchone()[0], 1)
        # Once undone, the address's Undo button is no longer offered.
        self.assertNotIn("data-review-undo", self.page(f"/review?done=added&table={MOVES}&u={ids[0]}", client))


class UndoRefusedOnceChanged(ReviewUndoTestCase):
    def test_undo_is_refused_after_an_edit_and_keeps_the_edit(self):
        (pending,) = self.send(self.read(48600))
        client = self.client()
        ids = self.undo_ids(self.post(client, f"/review/{pending}/accept"))
        reading = self.conn.execute(f"SELECT id FROM {READINGS}").fetchone()[0]
        self.records.update(READINGS, reading, {"distance": 48650})
        self.assertNotIn("data-review-undo", self.page(f"/review?done=added&table={READINGS}&u={ids[0]}", client))
        where = self.press_undo(client, ids)
        self.assertIn("done=undo_changed", where)
        page = self.page(where, client)
        self.assertIn("Nothing was undone: 1 record was added then has been changed, linked or used since", page)
        self.assertEqual(self.conn.execute(f"SELECT distance FROM {READINGS} WHERE deleted_at IS NULL").fetchone()[0],
                         48650)
        self.assertEqual(self.status(pending), "accepted")

    def test_undo_is_refused_after_a_stock_out_took_from_its_batch(self):
        (pending,) = self.send(self.stock_in(self.rice, 2))
        client = self.client()
        ids = self.undo_ids(self.post(client, f"/review/{pending}/accept"))
        self.records.create(MOVES, {"item": self.rice, "reason": "used", "amount": 1, "happened_on": "2026-11-19"})
        self.assertIn("done=undo_changed", self.press_undo(client, ids))
        self.assertEqual((self.quantity(), self.live(MOVES), self.live(LOTS)), (1, 2, 1))
        self.assertEqual(self.status(pending), "accepted")

    def test_undo_is_refused_once_another_record_points_at_a_new_one(self):
        (item,) = self.send((ITEMS, {"name": "Demo beans", "unit": "tins"}))
        client = self.client()
        ids = self.undo_ids(self.post(client, f"/review/{item}/accept"))
        beans = self.conn.execute(f"SELECT id FROM {ITEMS} WHERE name = 'Demo beans'").fetchone()[0]
        self.records.create(MOVES, {"item": beans, "reason": "bought", "amount": 3, "happened_on": "2026-11-19"})
        self.assertIsNotNone(proposals_undo.problem(self.records, ids))
        self.assertIn("done=undo_changed", self.press_undo(client, ids))
        self.assertEqual((self.live(ITEMS), self.quantity(beans)), (2, 3))  # nothing the person added is lost

    def test_undo_is_refused_after_the_record_was_deleted(self):
        (pending,) = self.send(self.read(48600))
        client = self.client()
        ids = self.undo_ids(self.post(client, f"/review/{pending}/accept"))
        reading = self.conn.execute(f"SELECT id FROM {READINGS}").fetchone()[0]
        self.records.delete(READINGS, reading)
        self.assertIn("done=undo_changed", self.press_undo(client, ids))
        self.assertEqual(self.status(pending), "accepted")

    def test_an_unknown_undo_changes_nothing(self):
        client = self.client()
        self.assertIn("done=undo_gone", self.press_undo(client, ["999999"]))
        self.assertIn("done=undo_gone", self.press_undo(client, []))


class RejectedRowsComeBack(ReviewUndoTestCase):
    def test_a_rejection_and_the_rows_rejected_with_it_wait_again(self):
        item, stock = self.send((ITEMS, {"name": "Demo pasta", "unit": "packs"}), self.stock_in({"ref": 0}))
        client = self.client()
        rejected = self.post(client, f"/review/{item}/reject")
        ids = self.undo_ids(rejected)
        self.assertIn("data-review-undo", self.page(rejected.headers["Location"], client))
        self.assertEqual((self.status(item), self.status(stock)), ("rejected", "rejected"))
        self.assertIn("done=undone_rejected", self.press_undo(client, ids))
        self.assertEqual((self.status(item), self.status(stock)), ("pending", "pending"))
        self.assertIsNone(self.conn.execute("SELECT reason FROM core__proposals WHERE id = ?", (stock,)).fetchone()[0])
        self.assertIn("done=undo_already", self.press_undo(client, ids))
        self.assertEqual(self.live(ITEMS), 1)  # nothing was ever added

    def test_reject_all_and_reject_ticked_can_be_undone(self):
        a, b = self.send(self.stock_in(self.rice, 1), self.stock_in(self.rice, 2))
        client = self.client()
        batch = self.conn.execute("SELECT batch_id FROM core__proposals WHERE id = ?", (a,)).fetchone()[0]
        self.press_undo(client, self.undo_ids(self.post(client, f"/review/batch/{batch}/reject-all")))
        self.assertEqual((self.status(a), self.status(b)), ("pending", "pending"))
        self.press_undo(client, self.undo_ids(self.post(client, "/review/ticked/reject", ids=[str(b)])))
        self.assertEqual(self.status(b), "pending")


class TheCheckIsInsideTheSave(ReviewUndoTestCase):
    def test_a_lower_reading_that_appears_just_before_the_save_is_still_asked(self):
        """Two windows: the higher reading is accepted in the moment between the second press and its save."""
        self.reading(48000)
        higher, lower = self.send(self.read(49000, "2026-11-21T08:00")), self.send(self.read(48500))
        real, fired = proposals.receipts.guard, []

        def other_window(conn, registry, batch_id):
            if not fired and not conn.in_transaction:
                fired.append(True)
                proposals.accept(conn, registry, higher[0])  # the other window wins the race
            return real(conn, registry, batch_id)

        with mock.patch.object(proposals.receipts, "guard", side_effect=other_window):
            with self.assertRaises(proposals.ConfirmHeld):
                proposals.accept(self.conn, self.registry, lower[0])
        self.assertEqual(fired, [True])
        self.assertEqual(self.live(READINGS), 2)  # the earlier reading and the higher one; the lower one waits
        self.assertEqual(self.status(lower[0]), "pending")

    def test_the_group_save_reads_the_check_inside_its_transaction_too(self):
        self.reading(48000)
        higher, lower = self.send(self.read(49000, "2026-11-21T08:00")), self.send(self.read(48500))
        real, fired = proposals.receipts.guard, []

        def other_window(conn, registry, batch_id):
            if not fired and not conn.in_transaction:
                fired.append(True)
                proposals.accept(conn, registry, higher[0])
            return real(conn, registry, batch_id)

        batch = self.conn.execute("SELECT batch_id FROM core__proposals WHERE id = ?", (lower[0],)).fetchone()[0]
        with mock.patch.object(proposals.receipts, "guard", side_effect=other_window):
            added, reasons = proposals.accept_batch(self.conn, self.registry, batch)
        self.assertEqual((added, reasons), (0, [proposals.CHECK_FIRST]))
        self.assertEqual((self.live(READINGS), self.status(lower[0])), (2, "pending"))

    def test_two_sequential_accepts_after_a_lower_reading_appears_and_save_as_entered(self):
        self.reading(48000)
        higher, lower = self.send(self.read(49000, "2026-11-21T08:00")), self.send(self.read(48500))
        client = self.client()
        self.assertNotIn(LOWER, self.page("/review", client))  # both look fine on the page opened first
        self.post(client, f"/review/{higher[0]}/accept")
        self.assertIn("done=check", self.post(client, f"/review/{lower[0]}/accept").headers["Location"])
        self.assertEqual(self.live(READINGS), 2)
        token = re.search(r'name="_confirm" value="([^"]+)"', self.page("/review", client)).group(1)
        saved = self.post(client, f"/review/{lower[0]}/accept", _confirm=token)
        self.assertIn("done=added", saved.headers["Location"])  # Save as entered still works as before
        self.assertEqual(self.live(READINGS), 3)
        self.press_undo(client, self.undo_ids(saved))  # and its Undo takes only that reading off
        self.assertEqual((self.live(READINGS), self.status(lower[0]), self.status(higher[0])),
                         (2, "pending", "accepted"))


class ExampleHouseholds(RunningTestCase):
    def test_accept_and_undo_leave_each_example_household_as_it_was(self):
        import load_example
        for household in EXAMPLE_HOUSEHOLDS:
            data = self.tmp / household
            load_example.load(household, data, today=date(2026, 11, 19))
            conn = db.connect(data / "dashboard.db")
            self.addCleanup(conn.close)
            registry = records.build_registry(startup.prepare(data, ROOT / "modules").loaded)
            store = records.Records(conn, registry)
            item = conn.execute(f"SELECT id, quantity FROM {ITEMS} WHERE deleted_at IS NULL ORDER BY id").fetchone()
            self.assertIsNotNone(item, household)
            before = conn.execute("SELECT COUNT(*) FROM core__audit WHERE action = 'create'").fetchone()[0]
            batch = proposals.stage_import(conn, "pantry.csv", [(2, MOVES, {"item": item["id"], "reason": "bought",
                                                                            "amount": 1, "happened_on": "2026-11-18"})])
            (pending,) = [r[0] for r in conn.execute("SELECT id FROM core__proposals WHERE batch_id = ?", (batch,))]
            undo: list = []
            proposals.accept_counted(conn, registry, pending, undo=undo)
            self.assertEqual(conn.execute(f"SELECT quantity FROM {ITEMS} WHERE id = ?", (item["id"],)).fetchone()[0],
                             item["quantity"] + 1, household)
            self.assertEqual(proposals_undo.undo(store, undo), ("accepted", 1))
            self.assertEqual(conn.execute(f"SELECT quantity FROM {ITEMS} WHERE id = ?", (item["id"],)).fetchone()[0],
                             item["quantity"], household)
            self.assertEqual(conn.execute("SELECT status FROM core__proposals WHERE id = ?", (pending,)).fetchone()[0],
                             "pending")
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM core__audit WHERE action = 'create'").fetchone()[0],
                             before + 2, household)  # the Stock in and its new batch, both kept in history
