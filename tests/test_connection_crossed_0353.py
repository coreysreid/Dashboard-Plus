"""Tests for What crossed (decision 0353): each read and suggestion is counted by list and day before the reply is sent, never with a value or a name, in a record that stays small, survives a restore and that no helper can see."""
import json
import sqlite3
from datetime import date, timedelta
from unittest import mock

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import backups, connections_crossed as crossed, db, export, helpers, proposals_change, records, restore, settings, startup
from dashboard.web.app import create_app

PORT = 5353
BASE = f"http://127.0.0.1:{PORT}"
ITEMS, PLACES, WEIGHTS, PETS = "stock__items", "stock__places", "pets__weigh_ins", "pets__pets"
LOTS = "stock__lots"  # an item is sent with where its batches are, so those are read too (decision 0414)
DAY = date(2026, 11, 20)


class CrossedTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, DAY)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, ROOT / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "household.country", "Australia")
        settings.put(self.conn, "setup.done", True)
        self.registry = records.build_registry(self.report.loaded)
        store = records.Records(self.conn, self.registry)
        place = store.create(PLACES, {"name": "QZPLACE cupboard"})
        self.items = [store.create(ITEMS, {"name": f"QZITEM {n}", "unit": "tin", "quantity": "1", "minimum": "5",
                                           "place": place}) for n in range(3)]
        self.pet = store.create(PETS, {"name": "QZPET", "species": "dog"})
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)
        self.helper, self.key = helpers.issue(self.conn, self.data, "Pantry helper", "suggest", ["stock"])

    def get(self, path):
        return self.client.get("/api/v1/" + path, base_url=BASE, headers={"Authorization": f"Bearer {self.key}"})

    def send(self, key, *entries):
        return self.client.post("/api/v1/proposals", base_url=BASE, headers={
            "Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
            data=json.dumps({"request_key": key, "why": "QZWHY", "entries": list(entries)}))

    def page(self, path):
        return self.client.get(path, base_url=BASE).get_data(as_text=True)

    def today(self, helper=None) -> dict:
        return {line["list"]: (line["read"], line["suggested"])
                for line in crossed.lines(self.conn, (helper or self.helper).id, DAY.isoformat())}

    def rows(self) -> list[tuple]:
        return [tuple(r) for r in self.conn.execute(f"SELECT * FROM {crossed.TABLE}")]

    # ----- what is counted ----------------------------------------------------------------------------------

    def test_reads_are_counted_by_list_and_day(self):
        self.assertEqual(self.get(f"tables/{ITEMS}/records?limit=2").status_code, 200)
        self.assertEqual(self.today(), {ITEMS: (2, None), LOTS: (2, None)})
        self.get(f"tables/{ITEMS}/records/{self.items[0]}")
        self.get(f"tables/{PLACES}/records")
        self.assertEqual(self.today(), {ITEMS: (3, None), LOTS: (3, None), PLACES: (1, None)})

    def test_what_needs_attention_is_counted_as_the_lines_it_sends(self):
        sent = self.get("attention").get_json()
        lines = [line["table"] for group in sent.values() if isinstance(group, list) for line in group]
        self.assertIn(ITEMS, lines)
        self.assertEqual(self.today(), {name: (lines.count(name), None) for name in set(lines)})

    def test_suggestions_and_changes_are_counted_once_even_when_sent_again(self):
        new = {"table": ITEMS, "values": {"name": "QZNEW"}}
        self.assertEqual(self.send("r1", new, dict(new, values={"name": "QZNEW2"})).status_code, 201)
        self.assertEqual(self.send("r1", new, dict(new, values={"name": "QZNEW2"})).status_code, 200)  # the same again
        self.assertEqual(self.send("r2", {"kind": "change", "table": ITEMS, "id": self.items[0],
                                          "revision": proposals_change.revision(self.conn, ITEMS, self.items[0]),
                                          "set": {"notes": "QZNOTE"}}).status_code, 201)
        self.assertEqual(self.today(), {ITEMS: (None, 3)})

    def test_nothing_is_counted_when_nothing_crossed(self):
        for path in (f"tables/{PETS}/records", "tables/nothing__here/records", f"tables/{ITEMS}/records/999",
                     "me", "guide", "tables", "batches"):
            self.get(path)
        self.assertEqual(self.send("r1", {"table": ITEMS, "values": {"nothing": "x"}}).status_code // 100, 4)
        self.assertEqual(self.rows(), [])

    def test_every_route_that_sends_records_is_counted(self):
        """A new helper route must be added here, and counted if it sends records."""
        routes = {str(r) for r in self.app.url_map.iter_rules() if r.endpoint.startswith("helper_api.")}
        counted = {"/api/v1/tables/<table>/records", "/api/v1/tables/<table>/records/<int:record_id>",
                   "/api/v1/attention", "/api/v1/proposals"}
        no_records = {"/api/v1/me", "/api/v1/guide", "/api/v1/tables", "/api/v1/batches",
                      "/api/v1/batches/<int:batch_id>", "/api/v1/hello", "/api/v1/openapi.json"}
        self.assertEqual(routes, counted | no_records)

    def test_if_it_cannot_be_kept_nothing_is_sent_or_saved(self):
        with mock.patch.object(crossed, "_add", side_effect=sqlite3.OperationalError("no room")):
            for path in (f"tables/{ITEMS}/records", f"tables/{ITEMS}/records/{self.items[0]}", "attention"):
                with self.assertLogs(level="ERROR"):
                    answer = self.get(path)
                self.assertEqual(answer.status_code, 500, path)
                self.assertNotIn("QZITEM", answer.get_data(as_text=True))
            with self.assertLogs(level="ERROR"):
                self.assertEqual(self.send("r1", {"table": ITEMS, "values": {"name": "QZNEW"}}).status_code, 500)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__proposals").fetchone()[0], 0)

    # ----- never a value or a name ----------------------------------------------------------------------------

    def test_no_line_holds_a_value_or_a_records_name(self):
        for path in (f"tables/{ITEMS}/records", f"tables/{PLACES}/records", "attention"):
            self.assertIn("QZ", self.get(path).get_data(as_text=True))
        self.send("r1", {"table": ITEMS, "values": {"name": "QZNEW"}})
        self.assertTrue(self.rows())
        for link, span, name, what, count, requests in self.rows():
            self.assertEqual((link, span), (self.helper.id, DAY.isoformat()))
            self.assertIn(name, self.registry)
            self.assertIn(what, (crossed.READ, crossed.SUGGESTED))
            self.assertIsInstance(count, int)
            self.assertIsInstance(requests, int)
        page = self.page(f"/settings/connections/{self.helper.id}/crossed")
        self.assertIn("Stock items", page)
        for marker in ("QZITEM", "QZPLACE", "QZPET", "QZNEW", "QZNOTE", "QZWHY"):  # whole words: a bare "QZ" can sit in a random token
            self.assertNotIn(marker, page)

    def test_only_a_lists_own_name_can_be_kept(self):
        for wrong in ("QZITEM beans", "stock items", "", "stock__items; x", "Stock__Items"):
            with self.assertRaises(ValueError), db.transaction(self.conn):
                crossed.note(self.conn, self.helper, crossed.READ, {wrong: 1})
        self.assertEqual(self.rows(), [])
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(f"INSERT INTO {crossed.TABLE} VALUES (?, '2026-11-20', ?, 'a value', 1, 1)",
                              (self.helper.id, ITEMS))

    def test_no_helper_and_no_export_can_see_it(self):
        self.get(f"tables/{ITEMS}/records")
        self.assertEqual(self.get(f"tables/{crossed.TABLE}/records").status_code, 404)
        self.assertNotIn(crossed.TABLE, self.get("tables").get_data(as_text=True))
        self.assertNotIn(b"crossings", export.build(self.conn, self.registry, "0"))
        keyed = self.app.test_client().get(f"/settings/connections/{self.helper.id}/crossed", base_url=BASE,
                                           headers={"Authorization": f"Bearer {self.key}"})
        self.assertNotEqual(keyed.status_code, 200)

    # ----- its size -------------------------------------------------------------------------------------------

    def fill(self, first: date, last: date, records_a_day: int = 2):
        with db.transaction(self.conn):
            day = first
            while day <= last:
                crossed._add(self.conn, self.helper.id, day.isoformat(), ITEMS, crossed.READ, records_a_day, 1)
                day += timedelta(days=1)

    def test_old_days_become_months_then_one_total_and_no_count_is_lost(self):
        self.fill(date(2019, 1, 1), date(2026, 11, 19))
        total = sum(r[4] for r in self.rows())
        self.get(f"tables/{ITEMS}/records")
        spans = crossed.spans(self.conn, self.helper.id)
        days, months = [s for s in spans if len(s) == 10], [s for s in spans if len(s) == 7 and s != crossed.EARLIER]
        self.assertEqual((days[0], days[-1]), ("2026-11-20", "2025-11-01"))  # whole months only: a year and a bit
        self.assertEqual((months[0], months[-1]), ("2025-10", "2021-11"))
        self.assertEqual(spans[-1], crossed.EARLIER)
        self.assertLess(len(self.rows()), 450)
        self.assertEqual(sum(r[4] for r in self.rows()), total + 6)  # three items and their three batches

    def test_ten_years_of_use_stay_small(self):
        with db.transaction(self.conn):
            for year in range(2026, 2037):
                freeze_today(self, date(year, 11, 20))
                self.fill_plain(date(year, 1, 1), 365)
                crossed.add_up_older(self.conn, self.helper.id, date(year, 11, 20))
        self.assertLess(len(self.rows()), 800)

    def fill_plain(self, first: date, days: int):
        for n in range(days):
            crossed._add(self.conn, self.helper.id, (first + timedelta(days=n)).isoformat(), ITEMS, crossed.READ, 1, 1)

    # ----- where it is shown ------------------------------------------------------------------------------------

    def test_the_card_and_the_page_show_it_and_page_through_older_days(self):
        self.assertIn("Crossed today: nothing read or suggested.", self.page("/settings/connections"))
        self.assertIn("Nothing has crossed yet.", self.page(f"/settings/connections/{self.helper.id}/crossed"))
        self.fill(date(2026, 9, 1), date(2026, 11, 19))
        self.get(f"tables/{ITEMS}/records")
        self.send("r1", {"table": ITEMS, "values": {"name": "QZNEW"}})
        card = self.page("/settings/connections")
        self.assertIn("Crossed today: 6 records read, 1 suggested.", card)
        self.assertIn(f'href="/settings/connections/{self.helper.id}/crossed"', card)
        first = self.page(f"/settings/connections/{self.helper.id}/crossed")
        self.assertIn("20 November 2026", first)
        self.assertRegex(first, r"Stock items</th><td>3</td><td>1</td>")
        self.assertIn("Older days", first)
        self.assertNotIn("Newer days", first)
        last = self.page(f"/settings/connections/{self.helper.id}/crossed?page=3")
        self.assertIn("1 September 2026", last)
        self.assertNotIn("Older days", last)
        self.assertEqual(self.client.get("/settings/connections/999/crossed", base_url=BASE).status_code, 404)

    def test_a_helper_turned_off_keeps_its_record_and_each_helper_has_its_own(self):
        other, _key = helpers.issue(self.conn, self.data, "Other helper", "read", ["stock"])
        self.get(f"tables/{ITEMS}/records")
        helpers.turn_off(self.conn, self.data, self.helper.id)
        self.assertEqual(self.get(f"tables/{ITEMS}/records").status_code, 401)
        self.assertEqual(self.today(), {ITEMS: (3, None), LOTS: (3, None)})
        self.assertEqual(self.today(other), {})
        self.assertIn("off. This record is kept.", self.page(f"/settings/connections/{self.helper.id}/crossed"))

    # ----- a restore --------------------------------------------------------------------------------------------

    def test_a_restore_and_its_undo_never_make_less_look_read(self):
        self.get(f"tables/{ITEMS}/records")
        backups.daily(self.data, today=date(2026, 6, 1))
        self.get(f"tables/{ITEMS}/records")
        self.get(f"tables/{PLACES}/records")
        wanted = {ITEMS: (6, None), LOTS: (6, None), PLACES: (1, None)}
        self.assertEqual(self.today(), wanted)
        self.conn.close()
        restore.restore(self.data, restore.get({"data": self.data / "backups"}, "data", "daily-2026-06-01.db"),
                        self.report.loaded)
        self.conn = db.connect(self.data / "dashboard.db")
        self.assertEqual(self.today(), wanted)
        self.conn.close()
        restore.undo(self.data, self.report.loaded)
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.assertEqual(self.today(), wanted)
