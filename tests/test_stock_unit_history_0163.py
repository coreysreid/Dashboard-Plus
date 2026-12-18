"""Decision 0163: a Stock item's unit changes only by a stated conversion or a new count, and saved amounts keep their unit."""
import csv
import io
import shutil
import zipfile
from datetime import date

from support import EXAMPLE_HOUSEHOLDS, ROOT, TempDirTestCase, freeze_today, stock_before_unit_history
from dashboard.core import actions, db, export, records, settings, startup, unit_change
from dashboard.web.app import create_app

PORT = 5164
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 11, 19)
ITEMS, LOTS, MOVES = "stock__items", "stock__lots", "stock__movements"


class UnitHistoryTests(TempDirTestCase):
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

    def rice(self):
        """Fictional rice: 2 kg bought on 1 November, 0.5 kg used on 10 November, keep at least 1 kg."""
        item = self.store.create(ITEMS, {"name": "Fictional rice", "unit": "kg", "minimum": 1})
        self.store.create(MOVES, {"item": item, "reason": "bought", "amount": 2, "happened_on": "2026-11-01"})
        self.store.create(MOVES, {"item": item, "reason": "used", "amount": 0.5, "happened_on": "2026-11-10"})
        return item

    def lots(self, item):
        return [(r["quantity"], r["unit"]) for r in self.conn.execute(
            "SELECT * FROM stock__lots WHERE item = ? AND deleted_at IS NULL ORDER BY id", (item,))]

    def moves(self, item):
        return [(r["reason"], r["amount"], r["unit"]) for r in self.conn.execute(
            "SELECT * FROM stock__movements WHERE item = ? AND deleted_at IS NULL ORDER BY id", (item,))]

    def change(self, item, new, how, **extra):
        rev = unit_change.revision(self.store, self.registry[ITEMS], item)
        return unit_change.apply(self.store, ITEMS, item, new, how, rev, actions.new_operation(), **extra)

    # ----- typing over the unit ----------------------------------------------------------------------------
    def test_a_new_item_with_no_stock_can_still_have_its_unit_typed_over(self):
        item = self.store.create(ITEMS, {"name": "Fictional rice", "unit": "kg"})
        self.store.update(ITEMS, item, {"unit": "bags"})
        self.assertEqual(self.store.get(ITEMS, item)["unit"], "bags")

    def test_typing_over_the_unit_is_refused_once_stock_is_recorded_and_nothing_changes(self):
        item = self.rice()
        before = self.store.get(ITEMS, item)
        with self.assertRaises(records.ValidationError) as caught:
            self.store.update(ITEMS, item, {"unit": "packs"})
        self.assertIn("Use Change unit", caught.exception.problems["unit"])
        self.assertEqual(self.store.get(ITEMS, item), before)
        self.assertEqual(self.lots(item), [(1.5, "kg")])

    def test_refused_even_after_every_batch_is_used_and_deleted(self):
        item = self.rice()
        lot = self.conn.execute("SELECT id FROM stock__lots WHERE item = ?", (item,)).fetchone()[0]
        self.store.create(MOVES, {"item": item, "reason": "used", "amount": 1.5, "lot": lot})
        self.store.delete(LOTS, lot)
        with self.assertRaises(records.ValidationError):
            self.store.update(ITEMS, item, {"unit": "packs"})

    def test_saved_rows_keep_the_unit_and_it_cannot_be_typed(self):
        item = self.rice()
        self.assertEqual(self.moves(item), [("bought", 2.0, "kg"), ("used", 0.5, "kg")])
        move = self.conn.execute("SELECT id FROM stock__movements WHERE item = ? LIMIT 1", (item,)).fetchone()[0]
        with self.assertRaises(records.ValidationError):
            self.store.update(MOVES, move, {"unit": "packs"})
        sent = self.store.create(MOVES, {"item": item, "reason": "used", "amount": 0.5, "unit": "tonnes"})
        self.assertEqual(self.store.get(MOVES, sent)["unit"], "kg")  # never typed: always the item's

    # ----- convert -------------------------------------------------------------------------------------------
    def test_convert_previews_then_converts_batches_and_keep_at_least_but_not_history(self):
        item = self.rice()
        preview = unit_change.plan(self.store, ITEMS, item, "packs", "convert", factor="4")
        self.assertEqual([(r["before"], r["after"]) for r in preview["batches"]], [(1.5, 6)])
        self.assertEqual(preview["scales"]["minimum"], (1, 4))
        self.assertEqual(preview["kept"], 2)
        self.assertEqual(self.lots(item), [(1.5, "kg")])  # a preview saves nothing
        result = self.change(item, "packs", "convert", factor="4")
        saved = self.store.get(ITEMS, item)
        self.assertEqual((saved["unit"], saved["quantity"], saved["minimum"]), ("packs", 6, 4))
        self.assertEqual(self.lots(item), [(6, "packs")])
        self.assertEqual(self.moves(item), [("bought", 2.0, "kg"), ("used", 0.5, "kg")])
        self.assertEqual(result["words"], "changed the unit from kg to packs: converted, 1 kg = 4 packs "
                                          "(1.5 kg became 6 packs)")
        self.store.create(MOVES, {"item": item, "reason": "used", "amount": 1})
        self.assertEqual(self.moves(item)[-1], ("used", 1.0, "packs"))
        self.assertEqual(self.store.get(ITEMS, item)["quantity"], 5)

    def test_an_old_entry_can_not_change_amounts_in_the_new_unit_but_its_notes_can(self):
        item = self.rice()
        used = self.conn.execute("SELECT id FROM stock__movements WHERE item = ? AND reason = 'used'",
                                 (item,)).fetchone()[0]
        self.change(item, "packs", "convert", factor="4")
        for attempt in (lambda: self.store.update(MOVES, used, {"amount": 1}),
                        lambda: self.store.delete(MOVES, used)):
            with self.assertRaises(records.ValidationError) as caught:
                attempt()
            self.assertIn("was saved in kg", " ".join(caught.exception.problems.values()))
        self.store.update(MOVES, used, {"notes": "Example note"})
        self.assertEqual(self.store.get(ITEMS, item)["quantity"], 6)

    def test_a_batch_deleted_before_the_change_cannot_come_back_in_the_new_unit(self):
        item = self.store.create(ITEMS, {"name": "Fictional beans", "unit": "tins", "quantity": 3})
        self.store.create(MOVES, {"item": item, "reason": "bought", "amount": 2})
        old = self.conn.execute("SELECT id FROM stock__lots WHERE item = ? ORDER BY id", (item,)).fetchone()[0]
        self.store.delete(LOTS, old)
        self.change(item, "packs", "convert", factor="1")
        with self.assertRaises(records.ValidationError) as caught:
            self.store.restore(LOTS, old)
        self.assertIn("was saved in tins", caught.exception.problems["restore"])
        self.assertEqual(self.store.get(ITEMS, item)["quantity"], 2)

    def test_deleting_the_whole_item_and_restoring_it_still_works(self):
        item = self.rice()
        self.change(item, "packs", "convert", factor="4")
        self.store.delete(ITEMS, item)
        self.store.restore(ITEMS, item)
        self.assertEqual(self.store.get(ITEMS, item)["quantity"], 6)

    # ----- count again --------------------------------------------------------------------------------------
    def test_count_again_sets_each_batch_and_asks_keep_at_least_again(self):
        item = self.rice()
        lot = self.conn.execute("SELECT id FROM stock__lots WHERE item = ?", (item,)).fetchone()[0]
        with self.assertRaises(records.ValidationError) as caught:
            unit_change.plan(self.store, ITEMS, item, "packs", "count")
        self.assertIn(f"count_{lot}", caught.exception.problems)
        self.change(item, "packs", "count", counts={lot: "3"}, scales={"minimum": ""})
        saved = self.store.get(ITEMS, item)
        self.assertEqual((saved["unit"], saved["quantity"], saved["minimum"]), ("packs", 3, None))
        self.assertEqual(self.moves(item), [("bought", 2.0, "kg"), ("used", 0.5, "kg")])

    def test_refusals_change_nothing(self):
        item = self.rice()
        for new, how, extra in (("kg", "convert", {"factor": "2"}), ("", "convert", {"factor": "2"}),
                                ("packs", "convert", {"factor": "0"}), ("packs", "convert", {"factor": "x"}),
                                ("packs", "guess", {})):
            with self.assertRaises(records.ValidationError):
                self.change(item, new, how, **extra)
        self.assertEqual(self.store.get(ITEMS, item)["unit"], "kg")

    def test_a_change_made_after_the_preview_saves_nothing(self):
        item = self.rice()
        rev = unit_change.revision(self.store, self.registry[ITEMS], item)
        self.store.create(MOVES, {"item": item, "reason": "used", "amount": 0.5})
        with self.assertRaises(records.ActionStale):
            unit_change.apply(self.store, ITEMS, item, "packs", "convert", rev, actions.new_operation(), factor="4")
        self.assertEqual(self.store.get(ITEMS, item)["unit"], "kg")

    # ----- Undo ---------------------------------------------------------------------------------------------
    def test_undo_puts_everything_back_and_is_refused_after_a_later_change(self):
        item = self.rice()
        before = self.store.get(ITEMS, item)
        result = self.change(item, "packs", "convert", factor="4")
        info = self.registry[ITEMS]
        self.assertTrue(unit_change.can_undo(self.store, info, item, result["operation"]))
        unit_change.undo(self.store, ITEMS, item, result["operation"])
        after = self.store.get(ITEMS, item)
        self.assertEqual({k: after[k] for k in ("unit", "quantity", "minimum")},
                         {k: before[k] for k in ("unit", "quantity", "minimum")})
        self.assertEqual(self.lots(item), [(1.5, "kg")])
        with self.assertRaises(records.ActionNotAvailable):
            unit_change.undo(self.store, ITEMS, item, result["operation"])
        again = self.change(item, "packs", "convert", factor="4")
        self.store.create(MOVES, {"item": item, "reason": "used", "amount": 1})
        self.assertFalse(unit_change.can_undo(self.store, info, item, again["operation"]))
        with self.assertRaises(records.ActionStale):
            unit_change.undo(self.store, ITEMS, item, again["operation"])
        self.assertEqual(self.store.get(ITEMS, item)["unit"], "packs")

    def test_saving_twice_with_one_form_changes_once(self):
        item = self.rice()
        rev, op = unit_change.revision(self.store, self.registry[ITEMS], item), actions.new_operation()
        unit_change.apply(self.store, ITEMS, item, "packs", "convert", rev, op, factor="4")
        repeated = unit_change.apply(self.store, ITEMS, item, "packs", "convert", rev, op, factor="4")
        self.assertTrue(repeated["repeated"])
        self.assertEqual(self.store.get(ITEMS, item)["quantity"], 6)

    # ----- export -------------------------------------------------------------------------------------------
    def test_the_export_keeps_each_entry_in_its_own_unit(self):
        item = self.rice()
        self.change(item, "packs", "convert", factor="4")
        self.store.create(MOVES, {"item": item, "reason": "used", "amount": 1})
        data = export.build(self.conn, self.registry, "test")
        with zipfile.ZipFile(io.BytesIO(data)) as zipped:
            rows = list(csv.DictReader(io.StringIO(zipped.read(f"{MOVES}.csv").decode("utf-8-sig"))))
            lots = list(csv.DictReader(io.StringIO(zipped.read(f"{LOTS}.csv").decode("utf-8-sig"))))
        self.assertEqual([(r["Amount to add or use"], r["Unit"]) for r in rows],
                         [("2", "kg"), ("0.5", "kg"), ("1", "packs")])
        self.assertEqual([(r["Amount in this batch"], r["Unit"]) for r in lots], [("5", "packs")])

    # ----- the screens --------------------------------------------------------------------------------------
    def client(self):
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        return app, client

    def test_change_unit_screens_preview_save_and_undo(self):
        item = self.rice()
        app, client = self.client()
        page = client.get(f"/t/{ITEMS}/{item}", base_url=BASE).get_data(as_text=True)
        self.assertIn(f'href="/t/{ITEMS}/{item}/unit"', page)
        form = client.get(f"/t/{ITEMS}/{item}/unit", base_url=BASE).get_data(as_text=True)
        self.assertIn("Convert the amounts", form)
        csrf = app.config["CSRF_TOKEN"]
        body = {"_csrf": csrf, "step": "preview", "unit": "packs", "how": "convert", "factor": "4"}
        preview = client.post(f"/t/{ITEMS}/{item}/unit", data=body, base_url=BASE).get_data(as_text=True)
        self.assertIn("1.5 kg", preview)
        self.assertIn("6 packs", preview)
        self.assertIn("2 earlier stock in and out entries keep their unit", preview)
        self.assertEqual(self.store.get(ITEMS, item)["unit"], "kg")
        rev = unit_change.revision(self.store, self.registry[ITEMS], item)
        op = actions.new_operation()
        done = client.post(f"/t/{ITEMS}/{item}/unit", data=dict(body, step="save", revision=rev, operation=op),
                           base_url=BASE)
        self.assertEqual(done.status_code, 200)
        text = done.get_data(as_text=True)
        self.assertIn("Changed the unit from kg to packs", text)
        self.assertEqual(self.store.get(ITEMS, item)["unit"], "packs")
        history = client.get(f"/t/{ITEMS}/{item}", base_url=BASE).get_data(as_text=True)
        self.assertIn("Someone using this computer (before sign-in) changed the unit from kg to packs", history)  # 0309
        undone = client.post(f"/t/{ITEMS}/{item}/unit/undo", data={"_csrf": csrf, "operation": op}, base_url=BASE)
        self.assertEqual(undone.status_code, 200)
        self.assertEqual(self.store.get(ITEMS, item)["unit"], "kg")
        refused = client.post(f"/t/{ITEMS}/{item}", data={"_csrf": csrf, "name": "Fictional rice", "unit": "tins",
                                                          "category": "pantry"}, base_url=BASE)
        self.assertIn("Use Change unit", refused.get_data(as_text=True))
        self.assertEqual(self.store.get(ITEMS, item)["unit"], "kg")


class UpgradeAndExampleTests(TempDirTestCase):
    """Saved rows take their item's unit when the update arrives; the example households keep their units."""

    def test_existing_batches_and_entries_take_their_item_unit(self):
        old = self.tmp / "old" / "stock"
        shutil.copytree(ROOT / "modules" / "stock", old)
        stock_before_unit_history(old)
        data = self.tmp / "data"
        report = startup.prepare(data, self.tmp / "old")
        self.assertEqual(report.module_problems, {})
        conn = db.connect(data / "dashboard.db")
        store = records.Records(conn, records.build_registry(report.loaded))
        item = store.create(ITEMS, {"name": "Fictional rice", "unit": "kg", "quantity": 2})
        store.create(MOVES, {"item": item, "reason": "used", "amount": 0.5})
        conn.close()
        shutil.rmtree(old)
        shutil.copytree(ROOT / "modules" / "stock", old)
        report = startup.prepare(data, self.tmp / "old")
        self.assertEqual(report.module_problems, {})
        conn = db.connect(data / "dashboard.db")
        self.addCleanup(conn.close)
        self.assertEqual([r[0] for r in conn.execute(f"SELECT unit FROM {LOTS}")], ["kg"])
        self.assertEqual([(r[0], r[1]) for r in conn.execute(f"SELECT amount, unit FROM {MOVES}")], [(0.5, "kg")])
        self.assertEqual(conn.execute(f"SELECT quantity FROM {ITEMS}").fetchone()[0], 1.5)

    def test_example_households_keep_each_entry_in_its_item_unit(self):
        import load_example
        for household in EXAMPLE_HOUSEHOLDS:
            load_example.load(household, self.tmp / household, today=TODAY)
            conn = db.connect(self.tmp / household / "dashboard.db")
            self.addCleanup(conn.close)
            for table in (LOTS, MOVES):
                mismatched = conn.execute(
                    f"SELECT COUNT(*) FROM {table} t JOIN {ITEMS} i ON i.id = t.item "
                    f"WHERE COALESCE(t.unit, '') != COALESCE(i.unit, '')").fetchone()[0]
                self.assertEqual(mismatched, 0, f"{household}: {table}")
