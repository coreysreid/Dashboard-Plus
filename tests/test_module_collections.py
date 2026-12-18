"""Tests for the Collections module: private money and notes, a sold item needs a date, a sale can be corrected, a total only after Show (0267).

These follow the 10 checks in the draft's ACCEPTANCE.md (now in git history) that a computer can run (decision 0174).
Reading a screen at 320 pixels wide is done in the browser check; printing on A4 and Letter in the screenshots."""
import io
import re
import shutil
import zipfile
from datetime import date, datetime, timezone

from support import ROOT, TempDirTestCase
from dashboard import __version__
from dashboard.core import db, export, helpers, modules, records, restore, settings, startup, sync, watch
from dashboard.core.schema import next_migration_sql
from dashboard.web.app import create_app
import load_example

PORT = 5174
BASE = f"http://127.0.0.1:{PORT}"
ITEMS, GROUPS = "collections__items", "collections__collections"
PAID, WORTH, SOLD_FOR, NOTE = "4321.50", "8765.25", "1357.75", "Zebra sentinel note 77"  # invented, never shown unasked
PRIVATE = (PAID, WORTH, SOLD_FOR, NOTE)
ASK = "This was sold, and you are saying you have it again."


class CollectionsTestCase(TempDirTestCase):
    MODULES = ("stock", "collections")

    def setUp(self):
        super().setUp()
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.records = records.Records(self.conn, self.registry)
        self.shed = self.records.create("stock__places", {"name": "Garage"})
        self.shelf = self.records.create("stock__places", {"name": "Top shelf", "inside": self.shed})
        self.group = self.records.create(GROUPS, {"name": "Building sets", "kind": "building_sets"})

    def item(self, name="Blue cottage set", **values):
        return self.records.create(ITEMS, {"collection": self.group, "name": name, **values})

    def sold(self, name="Red bridge set", **values):
        return self.item(name, status="sold", sold_on="2026-11-20", bought_for=PAID, sold_for=SOLD_FOR, notes=NOTE,
                         **values)

    def client(self):
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def page(self, path, client=None):
        return (client or self.client()).get(path, base_url=BASE).get_data(as_text=True)

    def post(self, client, path, **data):
        return client.post(path, base_url=BASE, data={"_csrf": client.csrf, **data})

    def get(self, item):
        return self.records.get(ITEMS, item)

    def gaps(self):
        return [g.message for g in watch.gaps(self.conn, self.registry) if g.table.startswith("collections__")]

    def form(self, item, **changes):
        """What the household's edit form posts for a saved item, as a person would leave it."""
        row = self.get(item) if item else {"name": "", "status": "owned", "sold_on": None}
        data = {"collection": str(self.group), "name": row["name"], "status": row["status"],
                "sold_on": "20/11/26" if row["sold_on"] else "", "place": "", "condition": "", "catalogue_number": "",
                "bought_for": "", "value_now": "", "sold_for": "", "notes": "",
                # private details the person did not open stay exactly as saved
                "_keep_private": ["bought_for", "value_now", "sold_for", "notes"]}
        data.update(changes)
        return data


class ModuleTests(CollectionsTestCase):
    def test_1_the_module_loads_and_its_first_migration_matches_its_tables(self):
        self.assertEqual(self.report.module_problems, {})
        self.assertIn("collections", self.report.modules)
        module = modules.load_module(ROOT / "modules" / "collections")
        self.assertEqual((module.version, module.requires), ("1.1.0", ["stock"]))
        self.assertEqual([m.name for m in module.migrations], ["first_tables"])
        self.assertIsNone(next_migration_sql(module))  # nothing left to generate: the file matches tables.toml
        self.assertEqual(module.tables["items"].columns["place"].to, "stock.places")

    def test_1_the_examples_carry_collection_rows(self):
        for household, expected in (("smith", 3), ("taylor", 1)):
            data = self.tmp / household
            load_example.load(household, data, today=date(2026, 6, 1))
            conn = db.connect(data / "dashboard.db")
            try:
                self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {ITEMS}").fetchone()[0], expected)
                self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {GROUPS}").fetchone()[0], 1)
            finally:
                conn.close()
        self.assertNotIn("collections", (ROOT / "examples" / "households" / "garcia.toml").read_text(encoding="utf-8")
                         .split("[[", 1)[0])  # the Garcias show the module switched off

    def test_2_a_first_record_needs_only_a_name_and_no_total_or_appraisal_is_claimed(self):
        mine = self.item("Plain set")
        row = self.get(mine)
        for blank in ("catalogue_number", "condition", "place", "bought_for", "value_now", "sold_for", "sold_on", "notes"):
            self.assertIsNone(row[blank], blank)
        client = self.client()
        pages = " ".join(self.page(p, client).lower() for p in (f"/t/{ITEMS}", f"/t/{ITEMS}/{mine}", f"/t/{ITEMS}/new",
                                                               f"/t/{GROUPS}", "/"))
        for claim in ("total value", "worth in total", "your estimated value now:", "appraisal value", "insured for"):
            self.assertNotIn(claim, pages)
        self.assertIn("not a sale price, appraisal or insurance replacement value", self.page(f"/t/{ITEMS}/new", client))
        with self.assertRaises(records.ValidationError):
            self.records.create(ITEMS, {"collection": self.group})  # a name is needed

    def test_3_an_owned_item_with_no_value_stays_findable_and_the_blank_is_not_zero(self):
        mine = self.item("Quiet set", place=self.shelf, status="owned")
        self.assertIsNone(self.get(mine)["value_now"])
        self.assertIn("Quiet set", self.page(f"/t/{ITEMS}"))
        self.records.update(ITEMS, mine, {"value_now": "0"})
        self.assertEqual(self.get(mine)["value_now"], 0)  # a typed zero is a zero; blank was never recorded
        self.records.update(ITEMS, mine, {"value_now": ""})
        self.assertIsNone(self.get(mine)["value_now"])

    def test_4_sold_needs_a_date_but_not_a_price_by_form_and_by_direct_post(self):
        with self.assertRaises(records.ValidationError) as caught:
            self.item("Sold set", status="sold", sold_for=SOLD_FOR)
        self.assertIn("sold_on", caught.exception.problems)
        self.assertNotIn(SOLD_FOR, str(caught.exception))
        unknown = self.item("Sold, price unknown", status="sold", sold_on="2026-11-20")
        self.assertIsNone(self.get(unknown)["sold_for"])
        client = self.client()
        data = self.form(0, name="Posted set", status="sold", sold_for=SOLD_FOR)
        answer = self.post(client, f"/t/{ITEMS}/new", **data)
        self.assertEqual(answer.status_code, 422)
        text = answer.get_data(as_text=True)
        self.assertIn("Sold on", text)
        self.assertNotIn(SOLD_FOR, re.sub(r'value="[^"]*"', "", text))  # the sentence echoes no private money; only
        # the person's own typing stays in the box so they need not type it again
        count = self.conn.execute(f"SELECT COUNT(*) FROM {ITEMS} WHERE name = 'Posted set'").fetchone()[0]
        self.assertEqual(count, 0)

    def test_9_an_owned_item_asks_where_it_is_but_sold_and_given_away_do_not(self):
        mine = self.item("Loose set")
        self.sold("Gone set")
        self.item("Gift set", status="given_away")
        self.assertEqual(self.gaps(), ["Where is Loose set kept? Add its place so it can be found."])
        self.records.update(ITEMS, mine, {"place": self.shelf})
        self.assertEqual(self.gaps(), [])
        self.records.delete("stock__places", self.shelf)  # removing the place clears the optional link visibly
        self.assertIsNone(self.get(mine)["place"])
        self.assertEqual(len(self.gaps()), 1)
        with self.assertRaises(records.ValidationError):
            self.records.delete(GROUPS, self.group)  # items still belong to it

    def test_sensitive_columns_are_private_and_start_on_this_computer(self):
        info = self.registry[ITEMS]
        for name in ("bought_for", "value_now", "sold_for", "notes"):
            column = info.table.columns[name]
            self.assertTrue(column.sensitive, name)
            self.assertEqual(column.travels, "never", name)
        self.assertEqual((info.table.travels, self.registry[GROUPS].table.travels), ("never", "never"))
        self.assertTrue(self.registry[GROUPS].table.columns["notes"].sensitive)
        self.assertEqual(sync.unreviewed(self.registry), [])
        self.sold()
        self.assertEqual([c for c in sync.changes(self.conn) if c["table_name"].startswith("collections__")], [])


class PrivacyTests(CollectionsTestCase):
    def export(self):
        raw = export.build(self.conn, self.registry, __version__, now=datetime(2026, 11, 20, tzinfo=timezone.utc))
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            return {n: archive.read(n).decode("utf-8-sig") for n in archive.namelist()}

    def make(self):
        self.records.update(GROUPS, self.group, {"notes": NOTE})
        owned = self.item("Blue cottage set", place=self.shelf, bought_for=PAID, value_now=WORTH, notes=NOTE,
                          condition="good")
        return owned, self.sold()

    def test_7_no_money_or_note_on_a_page_a_sheet_search_home_or_the_export_until_show(self):
        owned, sold = self.make()
        client = self.client()
        for path in ("/", f"/t/{ITEMS}", f"/t/{GROUPS}", f"/t/{ITEMS}/{owned}", f"/t/{ITEMS}/{sold}",
                     f"/t/{ITEMS}/{owned}?mode=edit", f"/t/{GROUPS}/{self.group}", "/search?q=Blue", "/attention",
                     "/sheet/collections/collection_list", "/settings/export", f"/t/{ITEMS}?sort=value_now",
                     f"/t/{ITEMS}?sort=bought_for&desc=1"):
            text = self.page(path, client)
            for secret in PRIVATE:
                self.assertNotIn(secret, text, path)
        shown = client.post(f"/t/{ITEMS}/{owned}/reveal", base_url=BASE, headers={"Accept": "application/json"},
                            data={"column": "value_now", "_csrf": client.csrf}).get_json()
        self.assertEqual(shown["value"], WORTH)  # only a pressed Show says it
        files = self.export()
        self.assertTrue(files)
        for name, text in files.items():
            for secret in PRIVATE:
                self.assertNotIn(secret, text, name)
        items = files[f"{ITEMS}.csv"]
        self.assertIn("Blue cottage set", items)
        for private in ("Bought for", "Your value now", "Sold for"):
            self.assertNotIn(private, items.splitlines()[0])

    def test_7_the_page_titles_and_the_order_never_depend_on_money(self):
        dear, cheap = self.item("Zzz set", value_now="99999.00"), self.item("Aaa set", value_now="1.00")
        text = self.page(f"/t/{ITEMS}?sort=value_now")
        self.assertLess(text.index("Zzz set"), text.index("Aaa set"))  # the order it was added, not by value
        for path in (f"/t/{ITEMS}/{cheap}", f"/t/{ITEMS}/{dear}"):
            title = re.search(r"<title>(.*?)</title>", self.page(path), re.S).group(1)
            self.assertNotRegex(title, r"\d{3}")

    def test_7_a_helper_given_collections_never_reads_or_writes_a_private_field(self):
        owned, sold = self.make()
        _, key = helpers.issue(self.conn, self.data, "Collection reader", "suggest", ["collections"])
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        auth = {"Authorization": f"Bearer {key}"}
        helper = app.test_client()
        reply = helper.get(f"/api/v1/tables/{ITEMS}/records", base_url=BASE, headers=auth)
        self.assertEqual(reply.status_code, 200)
        body = reply.get_data(as_text=True)
        self.assertIn("Blue cottage set", body)
        for secret in PRIVATE + ("bought_for", "value_now", "sold_for"):
            self.assertNotIn(secret, body)
        tables = helper.get("/api/v1/tables", base_url=BASE, headers=auth).get_data(as_text=True)
        for column in ("bought_for", "value_now", "sold_for"):
            self.assertNotIn(column, tables)
        attention = helper.get("/api/v1/attention", base_url=BASE, headers=auth).get_data(as_text=True)
        for secret in PRIVATE:
            self.assertNotIn(secret, attention)
        wrote = helper.post("/api/v1/suggestions", base_url=BASE, headers=auth, json={"suggestions": [
            {"table": ITEMS, "values": {"collection": self.group, "name": "Helper set", "value_now": WORTH}}]})
        self.assertNotEqual(wrote.status_code, 200, wrote.get_data(as_text=True))
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {ITEMS} WHERE name = 'Helper set'").fetchone()[0], 0)

    def test_8_the_sheet_prints_name_condition_full_place_and_status_without_money_or_notes(self):
        self.make()
        sheet = self.page("/sheet/collections/collection_list")
        for shown in ("Collection list", "Blue cottage set", "Good", "Garage", "Top shelf", "Sold"):
            self.assertIn(shown, sheet)
        for left_out in PRIVATE + ("Bought for", "Your value now", "Sold for"):
            self.assertNotIn(left_out, sheet)
        import tomllib
        sheet_file = tomllib.loads((ROOT / "modules" / "collections" / "sheets.toml").read_text(encoding="utf-8"))
        printed = {c for section in sheet_file["sheet"][0]["section"] for c in section["columns"]}
        self.assertEqual(printed & {"bought_for", "value_now", "sold_for", "notes", "sold_on"}, set())


class SaleCorrectionTests(CollectionsTestCase):
    """Sold to Owned: the edit page asks whether to clear the old sale date and price or keep them (decision 0174)."""

    def change_status(self, item, client, **extra):
        return self.post(client, f"/t/{ITEMS}/{item}", **self.form(item, status="owned", **extra))

    def test_5_going_back_to_owned_is_not_saved_until_the_person_chooses(self):
        sold = self.sold()
        client = self.client()
        answer = self.change_status(sold, client)  # a direct POST with no answer to the question
        self.assertEqual(answer.status_code, 200)
        text = answer.get_data(as_text=True)
        for shown in (ASK, "Clear the sale date and price", "Keep them saved", "Nothing is saved yet."):
            self.assertIn(shown, text)
        for secret in PRIVATE:
            self.assertNotIn(secret, text)
        row = self.get(sold)
        self.assertEqual((row["status"], row["sold_on"], str(row["sold_for"])), ("sold", "2026-11-20", "135775"))

    def test_5_clearing_removes_the_sale_details_and_history_keeps_them(self):
        sold = self.sold()
        client = self.client()
        answer = self.change_status(sold, client, _clear="sale_reversed")
        self.assertEqual(answer.status_code, 302)
        row = self.get(sold)
        self.assertEqual((row["status"], row["sold_on"], row["sold_for"]), ("owned", None, None))
        self.assertEqual(row["bought_for"], self.records.get(ITEMS, sold)["bought_for"])  # nothing else was touched
        change = [h for h in self.records.history(ITEMS, sold) if h["action"] == "update"][-1]
        self.assertEqual(change["before"]["sold_on"], "2026-11-20")  # the earlier sale is still in the history
        self.assertIsNotNone(change["before"]["sold_for"])
        self.assertIsNone(change["after"]["sold_on"])
        self.assertNotIn(SOLD_FOR, self.page(f"/t/{ITEMS}/{sold}", client))
        self.assertNotIn(ASK, self.page(f"/t/{ITEMS}/{sold}", client))

    def test_5_keeping_saves_the_item_as_owned_with_the_old_details_still_there(self):
        sold = self.sold()
        client = self.client()
        held = self.change_status(sold, client).get_data(as_text=True)
        token = re.search(r'name="_confirm" value="(sale_reversed-[0-9a-f]+)"', held).group(1)
        answer = self.change_status(sold, client, _confirm=token)
        self.assertEqual(answer.status_code, 302)
        row = self.get(sold)
        self.assertEqual((row["status"], row["sold_on"]), ("owned", "2026-11-20"))
        self.assertIsNotNone(row["sold_for"])
        self.assertEqual([h["action"] for h in self.records.history(ITEMS, sold)][-1], "update")

    def test_5_nothing_to_clear_means_no_question_and_other_edits_never_clear_a_sale(self):
        sold = self.sold()
        client = self.client()
        edit = self.post(client, f"/t/{ITEMS}/{sold}", **self.form(sold, name="Red bridge set, boxed"),
                         _clear="sale_reversed")  # still Sold: the Clear button asked for does nothing
        self.assertEqual(edit.status_code, 302)
        self.assertEqual(self.get(sold)["sold_on"], "2026-11-20")
        sold_again = self.sold("Second set")
        self.records.update(ITEMS, sold_again, {"status": "given_away"})  # not a reversal to Owned
        plain = self.item("Plain set")
        done = self.post(client, f"/t/{ITEMS}/{plain}", **self.form(plain, status="sold", sold_on="20/11/26"))
        self.assertEqual(done.status_code, 302)  # Owned to Sold needs only the date
        blank = self.item("Blank set", status="sold", sold_on="2026-11-20")  # no price, nothing private saved
        again = self.post(client, f"/t/{ITEMS}/{blank}", **self.form(blank, status="owned", sold_on=""))
        self.assertEqual(again.status_code, 302)  # nothing is left over, so nothing is asked
        self.assertEqual(self.get(blank)["status"], "owned")

    def test_5_undo_and_restore_put_a_corrected_sale_back_as_it_was(self):
        data = self.tmp / "smith"
        load_example.load("smith", data, today=date(2026, 6, 1))
        report = startup.prepare(data)
        from dashboard.core import backups
        backups.daily(data, today=date(2026, 6, 1))
        conn = db.connect(data / "dashboard.db")
        store = records.Records(conn, records.build_registry(report.loaded))
        row = conn.execute(f"SELECT id, sold_on FROM {ITEMS} WHERE status = 'sold'").fetchone()
        self.assertIsNotNone(row["sold_on"])
        store.update(ITEMS, row["id"], {"status": "owned", "sold_on": None, "sold_for": None})
        conn.close()
        chosen = restore.get({"data": data / "backups"}, "data", "daily-2026-06-01.db")
        restore.restore(data, chosen, report.loaded)
        restore.undo(data, report.loaded)
        c = db.connect(data / "dashboard.db")
        try:
            self.assertEqual(c.execute(f"SELECT status, sold_on FROM {ITEMS} WHERE id = ?", (row["id"],)).fetchone()[0], "owned")
        finally:
            c.close()

    def test_10_edit_delete_and_restore_keep_one_history(self):
        mine = self.item("Kept set", value_now="10.00")
        self.records.update(ITEMS, mine, {"value_now": "12.00"})
        self.records.delete(ITEMS, mine)
        self.records.restore(ITEMS, mine)
        actions = [h["action"] for h in self.records.history(ITEMS, mine)]
        self.assertEqual(actions, ["create", "update", "delete", "restore"])
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {ITEMS} WHERE name = 'Kept set'").fetchone()[0], 1)
        self.assertNotIn("12.00", self.page(f"/t/{ITEMS}/{mine}"))  # history says "(private)", never the amount


class EstimateTotalTests(CollectionsTestCase):
    """Decision 0267, User 1's answer to 0174 and 0210: a total of Your value now for owned items, only after Show."""

    def test_nothing_is_added_up_before_show(self):
        self.item("Kept set", value_now=WORTH)
        client = self.client()
        page = self.page(f"/t/{ITEMS}/total", client)
        self.assertNotIn("8,765.25", page)
        self.assertIn("data-show-total", page)
        self.assertIn(f'href="/t/{ITEMS}/total"', self.page(f"/t/{ITEMS}", client))
        self.assertNotIn("8,765.25", self.page("/", client))

    def test_show_adds_owned_estimates_and_counts_the_blanks_apart(self):
        settings.put(self.conn, "household.currency", "AUD")
        self.item("Kept set", value_now=WORTH)
        self.item("Second set", value_now="100")
        self.item("Blank set")
        self.sold("Gone set", value_now="5000")
        self.item("Given set", status="given_away", value_now="7000")
        gone = self.item("Deleted set", value_now="9000")
        self.records.delete(ITEMS, gone)
        client = self.client()
        page = self.post(client, f"/t/{ITEMS}/total").get_data(as_text=True)
        self.assertIn("8,865.25 AUD", page)
        self.assertIn("2 items", page)
        no_estimate = page[page.index("data-no-estimate"):]
        self.assertIn("1 item", no_estimate[:no_estimate.index("</dd>")])
        self.assertIn("not a valuation", page)
        self.assertNotIn("8,865.25", self.page(f"/t/{ITEMS}/total", client))  # this time only

    def test_a_typed_zero_counts_as_an_estimate(self):
        self.item("Zero set", value_now="0")
        page = self.post(self.client(), f"/t/{ITEMS}/total").get_data(as_text=True)
        self.assertIn("0.00", page)
        no_estimate = page[page.index("data-no-estimate"):]
        self.assertIn("0 items", no_estimate[:no_estimate.index("</dd>")])

    def test_show_needs_the_session_check_and_other_lists_have_no_total(self):
        client = self.client()
        self.assertEqual(client.post(f"/t/{ITEMS}/total", base_url=BASE, data={}).status_code, 400)  # refused without the session check
        self.assertEqual(client.get(f"/t/{GROUPS}/total", base_url=BASE).status_code, 404)

    def test_the_declaration_must_name_a_private_money_column(self):
        problems = []
        table = self.registry[ITEMS].table
        good = {"amount": "value_now", "where": {"status": "owned"}, "title": "T", "entry": ["item", "items"]}
        self.assertTrue(modules._check_estimate_total("tables.toml", table, good, problems))
        self.assertEqual(problems, [])
        for bad in ({**good, "amount": "name"}, {**good, "amount": "nope"}, {**good, "where": {"status": "lost"}},
                    {**good, "where": {"name": "x"}}, {**good, "title": ""}, {**good, "entry": ["item"]},
                    {**good, "extra": 1}):
            problems = []
            modules._check_estimate_total("tables.toml", table, bad, problems)
            self.assertTrue(problems, bad)
