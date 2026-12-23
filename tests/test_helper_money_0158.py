"""Tests for decision 0158: a helper given Money, with any permission, never reads an amount, a bank file layout or a plan amount, never adds to Money, never sees My views, and is told so in the same words everywhere."""
import json
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.connector import mcp_server, tools
from dashboard.core import db, helpers, my_views, records, settings, startup
from dashboard.web.api import OPENAPI_FILE
from dashboard.web.app import create_app

PORT = 5158
BASE = f"http://127.0.0.1:{PORT}"
ACCOUNTS, MONEY, MOVES = "money__accounts", "money__transactions", "money__transfers"
TAGS, LAYOUTS, PLANS = "money__tags", "money__bank_layouts", "money__budgets"
OPENAPI = json.loads(OPENAPI_FILE.read_text(encoding="utf-8"))
# Invented private values: none of them, in any spelling, may reach a helper.
PRIVATE = ["1357.91", "135791", "86.42", "8642", "642.17", "64217", "318.27", "31827", "5309",
           "Example Corner Grocer", "under-the-stairs-note", "moved-for-the-trip-note", "plan-note-otter",
           "Txn Posted Zz", "Narrative Zz", "Debit Amt Zz", "Credit Amt Zz", "Otter season view"]


class HelperMoneyCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, date(2026, 11, 28))
        for name in ("money", "stock"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "Australia")
        settings.set_module_enabled(self.conn, "money", True)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.everyday = self.store.create(ACCOUNTS, {"name": "Everyday account", "kind": "everyday",
                                                    "starting_balance": "1357.91", "starting_on": "2026-11-01",
                                                    "last_digits": "5309", "notes": "under-the-stairs-note"})
        self.savings = self.store.create(ACCOUNTS, {"name": "Savings", "kind": "savings", "starting_balance": "0",
                                                   "starting_on": "2026-11-01"})
        self.tag = self.store.create(TAGS, {"name": "Holiday"})
        self.store.create(MONEY, {"account": self.everyday, "happened_on": "2026-11-05", "direction": "out",
                                  "amount": "86.42", "payee": "Example Corner Grocer", "category": "groceries_produce",
                                  "tags": [self.tag]})
        self.store.create(MOVES, {"from_account": self.everyday, "to_account": self.savings, "amount": "642.17",
                                  "happened_on": "2026-11-06", "notes": "moved-for-the-trip-note"})
        self.store.create(PLANS, {"scope": "group:groceries", "currency": "AUD", "amount": "318.27",
                                  "starts_on": "2026-11-01", "notes": "plan-note-otter"})
        self.store.create(LAYOUTS, {"account": self.everyday, "date_column": "Txn Posted Zz",
                                    "description_column": "Narrative Zz", "in_column": "Credit Amt Zz",
                                    "out_column": "Debit Amt Zz", "date_order": "dmy", "signs": "minus_out"})
        my_views.create(self.conn, "Otter season view", on_home=True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        self.client = app.test_client()
        self.keys = {}
        for name, access, parts in (("Money reader", "read", ["money"]), ("Money suggester", "suggest", ["money"]),
                                    ("Everything helper", "suggest", ["money", "stock"])):
            self.keys[name] = helpers.issue(self.conn, self.data, name, access, parts)[1]

    def get(self, path, key):
        return self.client.get(path, base_url=BASE, headers={"Authorization": f"Bearer {key}"})

    def post(self, body, key):
        return self.client.post("/api/v1/proposals", data=json.dumps(body), base_url=BASE,
                                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})

    def everything_a_helper_reads(self, key) -> str:
        """Every answer a helper can get with this key, from every route that reads, put together."""
        answers = [self.get(f"/api/v1/{path}", key) for path in ("me", "guide", "tables", "attention", "batches")]
        for spec in answers[2].get_json()["tables"]:
            page = self.get(f"/api/v1/tables/{spec['table']}/records?limit=200", key)
            answers.append(page)
            for record in page.get_json()["records"]:
                answers.append(self.get(f"/api/v1/tables/{spec['table']}/records/{record['id']}", key))
        for answer in answers:
            self.assertEqual(answer.status_code, 200, answer.get_data(as_text=True)[:300])
        return "\n".join(a.get_data(as_text=True) for a in answers)


class NothingPrivateIsReadTests(HelperMoneyCase):
    def test_no_helper_reads_an_amount_a_layout_a_plan_amount_or_a_view(self):
        for name, key in self.keys.items():
            text = self.everything_a_helper_reads(key)
            for value in PRIVATE:
                self.assertNotIn(value, text, f"{name} read {value}")

    def test_it_does_read_the_ordinary_details_it_was_given(self):
        text = self.everything_a_helper_reads(self.keys["Money reader"])
        for words in ("Everyday account", "Savings", "Holiday", "groceries_produce", "group:groceries", "2026-11-05"):
            self.assertIn(words, text)

    def test_bank_file_layouts_answer_like_a_list_that_does_not_exist(self):
        for key in self.keys.values():
            listed = [t["table"] for t in self.get("/api/v1/tables", key).get_json()["tables"]]
            self.assertIn(PLANS, listed)
            self.assertNotIn(LAYOUTS, listed)
            layout = self.get(f"/api/v1/tables/{LAYOUTS}/records", key)
            nothing = self.get("/api/v1/tables/money__no_such_list/records", key)
            self.assertEqual(layout.status_code, 404)
            self.assertEqual(layout.get_json(), nothing.get_json())
            self.assertEqual(self.get(f"/api/v1/tables/{LAYOUTS}/records/1", key).get_json(), nothing.get_json())
            self.assertNotIn("Bank file layouts", self.get("/api/v1/guide", key).get_json()["text"])

    def test_every_money_amount_is_private_so_none_can_ever_be_read(self):
        """The ledger checks at load make every amount private; this holds the shipped lists to it."""
        for name in (ACCOUNTS, MONEY, MOVES, PLANS):
            money = [c for c in self.registry[name].table.columns.values() if c.type == "money"]
            self.assertTrue(money)
            self.assertTrue(all(c.sensitive for c in money), name)


class NothingIsAddedTests(HelperMoneyCase):
    def count(self):
        waiting = self.conn.execute("SELECT COUNT(*) FROM core__proposals").fetchone()[0]
        rows = sum(self.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                   for t in (ACCOUNTS, MONEY, MOVES, TAGS, LAYOUTS, PLANS, "money__categories"))
        return waiting, rows

    def test_no_helper_can_add_to_any_money_list(self):
        before = self.count()
        sends = {ACCOUNTS: {"name": "New account", "kind": "cash", "starting_on": "2026-11-20"},
                 MONEY: {"account": self.everyday, "happened_on": "2026-11-20", "direction": "out"},
                 MOVES: {"from_account": self.everyday, "to_account": self.savings, "happened_on": "2026-11-20"},
                 TAGS: {"name": "Birthday"},
                 "money__categories": {"key": "groceries_produce", "name": "Veg"},
                 PLANS: {"scope": "group:groceries", "starts_on": "2026-12-01", "carry": "no"}}
        for helper in ("Money suggester", "Everything helper"):
            for number, (table, values) in enumerate(sends.items()):
                answer = self.post({"request_key": f"{helper[:5]}-{number}", "why": "Typed from a receipt",
                                    "entries": [{"table": table, "values": values}]}, self.keys[helper])
                self.assertEqual(answer.status_code, 422, table)
                self.assertEqual(answer.get_json()["problems"][0]["message"], helpers.NOT_SUGGESTED_MONEY)
                with_amount = self.post({"request_key": f"{helper[:5]}-amount-{number}", "why": "With the amount",
                                         "entries": [{"table": table, "values": dict(values, amount="12.00")}]},
                                        self.keys[helper])
                self.assertIn(with_amount.status_code, (403, 422), table)
            layout = self.post({"request_key": f"{helper[:5]}-layout", "why": "A layout", "entries": [
                {"table": LAYOUTS, "values": {"account": self.everyday, "date_column": "Date", "date_order": "dmy"}}]},
                self.keys[helper])
            self.assertEqual((layout.status_code, layout.get_json()["error"]), (404, "not_found"))
        reader = self.post({"request_key": "look-1", "why": "x", "entries": [{"table": TAGS, "values": {"name": "A"}}]},
                           self.keys["Money reader"])
        self.assertEqual((reader.status_code, reader.get_json()["error"]), (403, "look_only"))
        self.assertEqual(self.count(), before)

    def test_tables_and_the_guide_say_why_in_the_same_words(self):
        for spec in self.get("/api/v1/tables", self.keys["Money suggester"]).get_json()["tables"]:
            self.assertFalse(spec["can_suggest"])
            self.assertEqual(spec["reason"], helpers.NOT_SUGGESTED_MONEY)
        guide = self.get("/api/v1/guide", self.keys["Money suggester"]).get_json()["text"]
        self.assertIn(f"Money plans ({PLANS}): look only. {helpers.NOT_SUGGESTED_MONEY}", guide)
        self.assertNotIn("you may suggest new records here", guide)


class TheWordsTests(HelperMoneyCase):
    def test_a_helper_given_money_is_told_what_it_reads_and_that_it_cannot_add(self):
        for name in ("Money reader", "Money suggester"):
            guide = self.get("/api/v1/guide", self.keys[name]).get_json()["text"]
            self.assertIn("\nMONEY\n", guide)
            self.assertIn("Money plans show which group or category and which months, never how much.", guide)
            self.assertIn("Connections cannot add to Money; ask the household.", guide)
            self.assertIn("Private, never given to a connection: Amount", guide)

    def test_every_helper_is_told_about_money_and_my_views_in_never_for_helpers(self):
        stock_only = helpers.issue(self.conn, self.data, "Pantry helper", "suggest", ["stock"])[1]
        guide = self.get("/api/v1/guide", stock_only).get_json()["text"]
        self.assertNotIn("\nMONEY\n", guide)
        never = guide.split("NEVER GIVEN TO A CONNECTION", 1)[1]
        self.assertIn("Connections cannot add to Money; ask the household.", never)
        self.assertIn("Calendars, bars, timelines, My views and how Home is arranged are only ways for a person", never)

    def test_the_connector_and_the_published_description_carry_the_money_rule_word_for_word(self):
        self.assertIn(tools.NO_MONEY, mcp_server.INSTRUCTIONS)
        for tool in ("dashboard_how_to_help", "dashboard_suggest_new_records", "dashboard_list_records",
                     "dashboard_get_record"):
            self.assertIn(tools.NO_MONEY, tools.BY_NAME[tool].description, tool)
        self.assertIn(tools.NO_MONEY, OPENAPI["info"]["description"])
        for path, method in (("/api/v1/guide", "get"), ("/api/v1/proposals", "post"), ("/api/v1/tables", "get"),
                             ("/api/v1/tables/{table}/records", "get"),
                             ("/api/v1/tables/{table}/records/{record_id}", "get")):
            self.assertIn(tools.NO_MONEY, OPENAPI["paths"][path][method]["description"], path)

    def test_settings_helpers_says_what_a_helper_sees_of_money(self):
        self.client.get("/?key=k", base_url=BASE)
        page = self.client.get("/settings/connections", base_url=BASE).get_data(as_text=True)
        self.assertIn("Money: a connection sees names, dates and categories only, never an amount", page)
