"""Tests for short, clear connector answers (decision 0414): the short guide and tables, one part or list, tool names in refusals, new records in a list of links, where a Stock item's batches are, vehicle insurance said first, and an opening amount with its day."""
import json
from datetime import date, timedelta

from support import ROOT, TempDirTestCase
from dashboard.connector import tools
from dashboard.core import db, helpers, proposals, records, settings, startup
from dashboard.web.app import create_app

PORT = 5414
BASE = f"http://127.0.0.1:{PORT}"
ITEMS, LOTS, MOVES, PLACES = "stock__items", "stock__lots", "stock__movements", "stock__places"


def day(ahead: int) -> str:
    return (date.today() + timedelta(days=ahead)).isoformat()


class ApiCase(TempDirTestCase):
    PARTS = ["stock", "bills_insurance", "vehicles", "documents"]

    def setUp(self):
        super().setUp()
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, ROOT / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        self.registry = records.build_registry(self.report.loaded)
        for info in self.registry.values():
            settings.set_module_enabled(self.conn, info.module.name, True)
        self.store = records.Records(self.conn, self.registry)
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.helper, self.key = helpers.issue(self.conn, self.data, "Test AI", "suggest", self.PARTS)

    def get(self, path, status=200, key=None):
        answer = self.client.get("/api/v1" + path, base_url=BASE, headers={"Authorization": f"Bearer {key or self.key}"})
        self.assertEqual(answer.status_code, status, path)
        return answer.get_json()

    def send(self, *entries, key="one", status=201):
        answer = self.client.post("/api/v1/proposals", base_url=BASE, headers={"Authorization": f"Bearer {self.key}"},
                                  json={"request_key": key, "why": "Test", "entries": list(entries)})
        self.assertEqual(answer.status_code, status, answer.get_json())
        return answer.get_json()

    def ids(self):
        return [r["id"] for r in self.conn.execute("SELECT id FROM core__proposals ORDER BY id")]

    def review(self):
        self.client.get("/?key=k", base_url=BASE)
        return self.client.get("/review", base_url=BASE).get_data(as_text=True)


class ShortTests(ApiCase):
    def test_the_tools_ask_for_the_short_form_until_a_part_or_list_is_named(self):
        for name, path in (("dashboard_how_to_help", "/guide"), ("dashboard_tables", "/tables")):
            tool = tools.BY_NAME[name]
            self.assertEqual([tool.route(a) for a in ({}, {"table": ITEMS}, {"module": "stock"}, {"detail": "full"})],
                             [f"{path}?detail=summary", f"{path}?table={ITEMS}", f"{path}?module=stock", f"{path}?detail=full"])
            self.assertEqual(tools.problems(tool.schema, {"module": "stock", "table": ITEMS, "detail": "summary"}), [])

    def test_the_short_tables_and_guide_name_every_list_and_no_field(self):
        full = self.get("/tables")["tables"]
        short = self.get("/tables?detail=summary")["tables"]
        self.assertEqual([t["table"] for t in short], [t["table"] for t in full])
        self.assertEqual({(t["table"], t["can_suggest"]) for t in short}, {(t["table"], t["can_suggest"]) for t in full})
        self.assertNotIn("columns", short[0])
        whole, brief = self.get("/guide")["text"], self.get("/guide?detail=summary")["text"]
        for table in short:
            self.assertIn(table["table"], brief)
        self.assertLess(len(brief), len(whole) * 0.7)
        self.assertNotIn("minimum: ", brief)
        for rule in ("HOW IT WORKS", "NEVER GIVEN TO A CONNECTION", "HOW TO SEND", tools.NEVER_STORE, "with `table`"):
            self.assertIn(rule, brief)

    def test_one_list_or_one_part_gives_its_fields_and_what_goes_with_them(self):
        self.assertEqual([t["table"] for t in self.get(f"/tables?table={ITEMS}")["tables"]], [ITEMS])
        self.assertEqual({t["module"] for t in self.get("/tables?module=stock")["tables"]}, {"stock"})
        text = self.get(f"/guide?table={ITEMS}")["text"]
        for words in ("minimum: ", "AMOUNTS IN STOCK ITEMS", "opening_on", "The rules in the whole guide still hold"):
            self.assertIn(words, text)
        self.assertNotIn("bills_insurance__", text)

    def test_a_part_not_given_and_one_that_does_not_exist_are_answered_alike(self):
        for path in ("/tables", "/guide"):
            self.assertEqual(self.get(f"{path}?module=pets", 404), self.get(f"{path}?module=nothing", 404))
            self.assertEqual(self.get(f"{path}?table=pets__pets", 404), self.get(f"{path}?table=stock__items&module=vehicles", 404))
            self.get(f"{path}?detail=tiny", 400)
        self.assertIn("dashboard_tables tool", self.get("/tables?module=pets", 404)["message"])

    def test_refusals_name_the_tool(self):
        self.assertIn("dashboard_tables tool", self.get("/tables/pets__pets/records", 404)["message"])
        wrong = self.send({"table": ITEMS, "values": {"name": "Oats", "place": "Shelf"}}, status=422)
        self.assertIn("dashboard_list_records tool", wrong["problems"][0]["message"])


class PlaceTests(ApiCase):
    def setUp(self):
        super().setUp()
        kitchen = self.store.create(PLACES, {"name": "Kitchen"})
        self.fridge = self.store.create(PLACES, {"name": "Fridge", "inside": kitchen})
        self.rice = self.store.create(ITEMS, {"name": "Rice", "unit": "kg", "quantity": 2, "place": self.fridge})
        self.store.create(LOTS, {"item": self.rice, "quantity": 1.5, "place": self.fridge})
        self.store.create(LOTS, {"item": self.rice, "quantity": 4})
        self.store.create(LOTS, {"item": self.rice, "quantity": 0, "place": kitchen})

    def test_an_item_says_where_its_batches_are_and_how_much_is_in_each(self):
        want = [{"place": self.fridge, "path": "Kitchen › Fridge", "amount": 3.5}, {"place": None, "path": None, "amount": 4.0}]
        self.assertEqual(self.get(f"/tables/{ITEMS}/records")["records"][0]["kept_at"], want)
        self.assertEqual(self.get(f"/tables/{ITEMS}/records/{self.rice}")["record"]["kept_at"], want)
        self.assertNotIn("kept_at", self.get(f"/tables/{PLACES}/records")["records"][0])

    def test_nothing_marked_or_unticked_is_told_this_way(self):
        def told(*marked):
            helpers_marked = [f"{t}.{c}" for t, c in marked]
            self.client.get("/?key=k", base_url=BASE)
            answer = self.client.post("/settings/sensitive", base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], "detail": helpers_marked})
            self.assertEqual(answer.status_code, 302)
            return self.get(f"/tables/{ITEMS}/records")["records"][0].get("kept_at")
        self.assertEqual({(p["place"], p["path"]) for p in told((PLACES, "name"))}, {(self.fridge, None), (None, None)})
        for marked in ((ITEMS, "place"), (ITEMS, "quantity"), (LOTS, "place"), (LOTS, "quantity")):
            self.assertIsNone(told(marked), marked)


class SendTests(ApiCase):
    def test_a_list_of_links_may_point_at_new_records_beside_old_ones(self):
        target = next(t for t in self.registry if t == "documents__copy_places")
        kept = self.store.create(target, {"name": "Drawer"})
        document = {"table": "documents__documents", "values": {"name": "Test paper", "kind": "will", "copies": [{"ref": 0}, kept, {"ref": 1}]}}
        new = [{"table": target, "values": {"name": n}} for n in ("Safe place", "Cousin")]
        made = self.send(*new, document)
        self.assertEqual(made["proposals"][2]["depends_on"], [0, 1])
        page = self.review()
        for words in ("Safe place (new, suggested above)", "Cousin (new, suggested above)", "Drawer"):
            self.assertIn(words, page)
        _table, record, also = proposals.accept_counted(self.conn, self.registry, self.ids()[2])
        self.assertEqual(also, 2)
        names = {self.store.get(target, i)["name"] for i in self.store.get("documents__documents", record)["copies"]}
        self.assertEqual(names, {"Drawer", "Safe place", "Cousin"})
        self.send(*new, document, key="two")
        self.assertEqual(proposals.reject_counted(self.conn, self.ids()[3])[1], 1)  # the paper that needs it goes too

    def test_a_link_sent_the_wrong_way_says_the_right_one(self):
        place = {"table": "documents__copy_places", "values": {"name": "Safe place"}}
        for copies, words in (({"ref": 0}, "send a list"), ([{"ref": 5}], "earlier entry"), ([{"ref": 0, "x": 1}], "must be a record id")):
            wrong = self.send(place, {"table": "documents__documents", "values": {"name": "Test paper", "kind": "will", "copies": copies}}, status=422)
            self.assertIn(words, wrong["problems"][0]["message"])

    def test_vehicle_insurance_is_said_first_only_while_the_household_has_not_chosen(self):
        path = "/guide?table=bills_insurance__commitments"
        self.assertNotIn("Ask the household before suggesting one with", self.get(path)["text"])
        car = self.store.create("vehicles__vehicles", {"name": "Test car"})
        self.store.create("vehicles__insurance", {"vehicle": car, "name": "Test cover", "renew_by": day(40)})
        said = "Ask the household before suggesting one with kind policy, category vehicle"
        self.assertIn(said, self.get(path)["text"])
        self.assertIn(said, self.get("/guide")["text"])
        self.send({"table": "bills_insurance__commitments", "values": {"name": "Cover", "kind": "policy", "category": "vehicle", "vehicle": car}}, status=422)

    def opening(self, counted, bought, key):
        item = {"table": ITEMS, "values": {"name": f"Rice {key}", "unit": "kg", "quantity": 5}}
        if counted:
            item["opening_on"] = counted
        return self.send(item, {"table": MOVES, "values": {"item": {"ref": 0}, "amount": 5, "happened_on": bought}}, key=key)

    def test_an_opening_amount_with_its_day_warns_only_for_what_is_not_after_it(self):
        self.assertNotIn("warnings", self.opening(day(-10), day(-3), "after"))
        self.assertIn("The starting amount was counted on", self.review())
        self.assertNotIn("would count the amount twice", self.review())
        for bought in (-10, -12):
            self.assertIn("not after that day", self.opening(day(-10), day(bought), f"b{bought}")["warnings"][0]["message"])
        self.assertIn("would count the amount twice", self.opening(None, day(-3), "none")["warnings"][0]["message"])

    def test_an_opening_day_is_refused_where_it_means_nothing(self):
        for entry, status in (({"table": ITEMS, "values": {"name": "A", "quantity": 1}, "opening_on": day(1)}, 400),
                              ({"table": ITEMS, "values": {"name": "A", "quantity": 1}, "opening_on": "last week"}, 400),
                              ({"table": ITEMS, "values": {"name": "A"}, "opening_on": day(-1)}, 422),
                              ({"table": PLACES, "values": {"name": "A"}, "opening_on": day(-1)}, 422)):
            self.assertIn("opening_on", json.dumps(self.send(entry, status=status)))

    def test_accepting_it_adds_the_starting_amount_and_the_later_one(self):
        self.opening(day(-10), day(-3), "after")
        proposals.accept_counted(self.conn, self.registry, self.ids()[1])
        self.assertEqual(self.store.every(ITEMS)[0]["quantity"], 10)
