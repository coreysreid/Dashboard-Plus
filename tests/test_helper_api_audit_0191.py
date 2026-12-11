"""Tests for decision 0191: the helper API audit's tidy-ups: limits held to the code, clearer refusals, and each suggestion's outcome."""
import inspect
import json
import re

from test_api_contract import SPEC, check
from test_helper_api import BASE, ApiTestCase
from dashboard.connector import tools
from dashboard.core import helpers, proposals
from dashboard.web import api
from dashboard.web.app import ROUTES_LISTED, UNKNOWN_HELPER_ADDRESS

SCHEMAS = SPEC["components"]["schemas"]


def query_parameters(path: str) -> dict:
    return {p["name"]: p["schema"] for p in SPEC["paths"][path]["get"].get("parameters", []) if p["in"] == "query"}


class LimitsAreHeldToTheCodeTests(ApiTestCase):
    """Every number the description and the connector tell a helper is the number the code enforces."""

    def test_the_request_limits_in_the_description_are_the_codes(self):
        request = SCHEMAS["ProposalRequest"]["properties"]
        self.assertEqual(request["entries"]["maxItems"], proposals.MAX_ENTRIES)
        self.assertEqual(request["why"]["maxLength"], proposals.MAX_WHY)
        self.assertEqual(request["request_key"]["maxLength"], proposals.MAX_KEY)
        self.assertEqual(request["request_key"]["pattern"], proposals.REQUEST_KEY.pattern)
        self.assertEqual(SCHEMAS["Source"]["properties"]["line"]["maxLength"], proposals.MAX_SOURCE_LINE)
        self.assertEqual(SCHEMAS["Source"]["properties"]["price"]["maxLength"], proposals.MAX_SOURCE_PRICE)
        hints = SCHEMAS["UnmatchedLine"]["properties"]
        self.assertEqual(hints["quantity_hint"]["maxLength"], proposals.MAX_QUANTITY_HINT)
        self.assertEqual(hints["unit_hint"]["maxLength"], proposals.MAX_UNIT_HINT)
        self.assertEqual(SCHEMAS["ReceiptContext"]["properties"]["shop_label"]["maxLength"], proposals.MAX_SHOP_LABEL)
        words = json.dumps(SPEC)
        self.assertIn(f"{api.MAX_BODY:,} bytes", words)
        self.assertIn(f"Up to {proposals.MAX_ENTRIES} entries", words)
        self.assertIn(f"{proposals.MAX_PER_DAY} suggested rows per helper per day", words)

    def test_the_paging_limits_in_the_description_are_the_codes(self):
        records = query_parameters("/api/v1/tables/{table}/records")["limit"]
        self.assertEqual((records["default"], records["maximum"]), (api.DEFAULT_PAGE, api.MAX_PAGE))
        batches = query_parameters("/api/v1/batches")["limit"]
        self.assertEqual((batches["default"], batches["maximum"]), (api.DEFAULT_BATCHES, api.MAX_BATCHES))
        over = self.api_get(f"/api/v1/batches?limit={api.MAX_BATCHES + 50}").get_json()
        self.assertIn("batches", over)  # brought into the range, as the description says, not refused

    def test_the_connectors_tools_carry_the_same_limits(self):
        new = tools.BY_NAME["dashboard_suggest_new_records"].schema["properties"]
        change = tools.BY_NAME["dashboard_suggest_changes"].schema["properties"]
        for schema in (new, change):
            self.assertEqual(schema["entries"]["maxItems"], proposals.MAX_ENTRIES)
            self.assertEqual(schema["why"]["maxLength"], proposals.MAX_WHY)
            self.assertEqual(schema["request_key"]["maxLength"], proposals.MAX_KEY)
            self.assertEqual(schema["request_key"]["pattern"], proposals.REQUEST_KEY.pattern)
        listed = tools.BY_NAME["dashboard_list_suggestion_batches"].schema["properties"]
        self.assertEqual(listed["limit"]["maximum"], api.MAX_BATCHES)
        self.assertEqual(listed["state"]["enum"], list(proposals.BATCH_STATES))
        records = tools.BY_NAME["dashboard_list_records"].schema["properties"]
        self.assertEqual(records["limit"]["maximum"], api.MAX_PAGE)

    def test_every_limit_me_reports_is_explained_and_matches_the_code(self):
        limits = SCHEMAS["Limits"]["properties"]
        self.assertEqual([n for n, item in limits.items() if not item.get("description")], [])
        reported = self.api_get("/api/v1/me").get_json()["limits"]
        self.assertEqual(set(reported), set(limits))
        self.assertEqual(reported["entries_per_call"], proposals.MAX_ENTRIES)
        self.assertEqual(reported["max_body_bytes"], api.MAX_BODY)
        self.assertEqual(reported["requests_per_minute"], api.REQUESTS_PER_MINUTE)
        self.assertEqual(reported["review_queue_limit"], proposals.MAX_WAITING)
        self.assertEqual(reported["suggestions_per_day"], proposals.MAX_PER_DAY)

    def test_every_query_value_a_route_reads_is_described_and_no_other(self):
        """The routes test (decision 0084) holds paths and methods; this holds what each GET reads after the `?`."""
        adapter = self.app.url_map.bind("127.0.0.1")
        for path, item in SPEC["paths"].items():
            if "get" not in item:
                continue
            url = re.sub(r"\{\w+\}", "1", path)
            endpoint, _ = adapter.match(url, method="GET")
            source = inspect.getsource(self.app.view_functions[endpoint])
            read = set(re.findall(r'_int_arg\("(\w+)"', source)) | set(re.findall(r'request\.args\.get\("(\w+)"', source))
            with self.subTest(path):
                self.assertEqual(read, set(query_parameters(path)))


class ClearerRefusalTests(ApiTestCase):
    def test_look_only_says_the_same_on_tables_and_on_a_refused_send(self):
        tables = self.api_get("/api/v1/tables", key=self.reader_key).get_json()["tables"]
        self.assertTrue(tables)
        self.assertEqual({t["reason"] for t in tables}, {helpers.LOOK_ONLY})
        refused = self.api_post("/api/v1/proposals", self.suggestion(), key=self.reader_key)
        self.assertEqual(refused.status_code, 403)
        self.assertEqual(refused.get_json(), {"error": "look_only", "message": helpers.LOOK_ONLY})
        self.assertIn(helpers.LOOK_ONLY, json.dumps(SPEC, ensure_ascii=False))
        self.assertIn("new records or changes", helpers.LOOK_ONLY)

    def test_an_address_no_route_answers_says_where_the_routes_are(self):
        for path in ("/api/v1/nothing", "/api/v1/tables/demo__items/records/not-a-number"):
            with self.subTest(path):
                response = self.api_get(path)
                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.get_json(), {"error": "not_found", "message": UNKNOWN_HELPER_ADDRESS})
                self.assertEqual(check(response.get_json(), SCHEMAS["Error"]), [])
        # Without a key, nothing is said about addresses at all.
        self.assertEqual(self.client.get("/api/v1/nothing", base_url=BASE).get_json()["error"], "no_key")

    def test_a_table_not_given_still_answers_like_one_that_does_not_exist(self):
        """Decision 0074 is untouched: the new words are only for addresses no route answers."""
        given_elsewhere = self.api_get("/api/v1/tables/stock__items/records").get_json()
        missing = self.api_get("/api/v1/tables/nowhere/records").get_json()
        self.assertEqual(given_elsewhere, missing)
        self.assertNotEqual(missing["message"], UNKNOWN_HELPER_ADDRESS)

    def test_a_wrong_method_names_the_ones_the_address_takes_and_never_repeats_the_one_sent(self):
        for method, path, takes in (("DELETE", "/api/v1/me", "GET"), ("PUT", "/api/v1/proposals", "POST"),
                                    ("BREWDPHCOFFEE", "/api/v1/tables", "GET")):
            with self.subTest(method):
                response = self.client.open(path, method=method, base_url=BASE, headers=self.auth())
                self.assertEqual(response.status_code, 405)
                body = response.get_json()
                self.assertEqual(body["error"], "method_not_allowed")
                self.assertEqual(body["message"], f"This address takes only {takes}. {ROUTES_LISTED}")
                self.assertNotIn(method, body["message"].replace(takes, ""))


class SuggestionOutcomeTests(ApiTestCase):
    def send(self, key, body):
        response = self.api_post("/api/v1/proposals", body, key=key)
        self.assertEqual(response.status_code, 201, response.get_data(as_text=True)[:200])
        return response.get_json()

    def detail(self, batch_id, key=None):
        response = self.api_get(f"/api/v1/batches/{batch_id}", key=key)
        schema = SPEC["paths"]["/api/v1/batches/{batch_id}"]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
        self.assertEqual(check(response.get_json(), schema), [])
        return response.get_json()

    def test_each_suggestion_says_what_happened_to_it_in_plain_words(self):
        batch = self.send(self.key, {"request_key": "shed-0191", "why": "Read off the shed list", "entries": [
            {"table": "demo__places", "values": {"name": "Shed"}},
            {"table": "demo__places", "values": {"name": "Loft"}},
            {"table": "demo__places", "values": {"name": "Porch"}}]})
        ids = [p["id"] for p in batch["proposals"]]
        self.assertNotIn("outcome", batch["proposals"][0])  # the send's own answer is unchanged
        waiting = self.detail(batch["batch_id"])["proposals"]
        self.assertEqual({p["outcome"] for p in waiting}, {"Waiting on Review. Nothing has been added yet."})
        _table, made = proposals.accept(self.conn, self.registry, ids[0])
        proposals.reject(self.conn, ids[1])
        found = self.detail(batch["batch_id"])["proposals"]
        self.assertEqual(found[0]["outcome"], f"Accepted: added as record {made}.")
        self.assertEqual(found[1]["outcome"], "Rejected by the household. Nothing was added.")
        self.assertEqual(found[2]["outcome"], "Waiting on Review. Nothing has been added yet.")

    def test_a_suggestion_that_could_not_be_added_says_so_and_still_waits(self):
        torch = self.store.create("stock__items", {"name": "Torch batteries", "unit": "each", "quantity": 2})
        batch = self.send(self.stock_key, {"request_key": "used-0191", "why": "Used two for the torch", "entries": [
            {"table": "stock__movements", "values": {"item": torch, "reason": "used", "amount": 2}}]})
        self.store.create("stock__movements", {"item": torch, "reason": "used", "amount": 1})  # only 1 left now
        with self.assertRaises(Exception):
            proposals.accept(self.conn, self.registry, batch["proposals"][0]["id"])
        row = self.detail(batch["batch_id"], key=self.stock_key)["proposals"][0]
        self.assertEqual(row["status"], "pending")
        self.assertTrue(row["outcome"].startswith("Waiting on Review. Nothing has been added yet. When it was last tried: "))
        self.assertTrue(row["outcome"].endswith(row["reason"]))

    def test_the_outcome_says_nothing_the_row_does_not_already_say(self):
        """Every number in an outcome is the row's own record id; each wording for changes and receipt lines."""
        cases = [
            ({"status": "pending", "kind": "change", "record": 6}, "Waiting on Review. Record 6 has not been changed yet."),
            ({"status": "accepted", "kind": "change", "record": 6}, "Accepted: record 6 was changed as suggested."),
            ({"status": "rejected", "kind": "change", "record": 6}, "Rejected by the household. Record 6 was not changed."),
            ({"status": "pending", "kind": proposals.UNMATCHED_LINE},
             "Waiting on Review for the household to choose which Stock item this line is."),
            ({"status": "accepted", "kind": proposals.UNMATCHED_LINE, "record_id": 9},
             "Accepted: the household added a Stock in for this line (record 9)."),
            ({"status": "rejected", "kind": proposals.UNMATCHED_LINE},
             "Left out by the household. Nothing was added for this line."),
            ({"status": "rejected", "reason": "Rejected with entry 0, which it needed."},
             "Rejected by the household. Nothing was added. Rejected with entry 0, which it needed."),
            ({"status": "pending", "reason": proposals.PERSON_STILL_DECIDING},
             "Waiting on Review. Nothing has been added yet."),
        ]
        for row, words in cases:
            with self.subTest(words):
                said = proposals.outcome(row)
                self.assertEqual(said, words)
                own = {str(row.get("record")), str(row.get("record_id"))}
                self.assertLessEqual(set(re.findall(r"\d+", said)) - set(re.findall(r"\d+", row.get("reason") or "")), own)


class OnlyWhatIsStillWaitingTests(ApiTestCase):
    def test_batches_can_be_narrowed_to_waiting_or_decided(self):
        first = self.api_post("/api/v1/proposals", self.suggestion(price=1)).get_json()
        second = self.api_post("/api/v1/proposals", self.suggestion(price=2)).get_json()
        proposals.reject(self.conn, first["proposals"][0]["id"])
        self.api_post("/api/v1/proposals", self.suggestion(price=3), key=self.stock_key)  # another helper's: refused
        listed = lambda q: [b["id"] for b in self.api_get(f"/api/v1/batches{q}").get_json()["batches"]]
        self.assertEqual(listed(""), [second["batch_id"], first["batch_id"]])
        self.assertEqual(listed("?state=waiting"), [second["batch_id"]])
        self.assertEqual(listed("?state=decided"), [first["batch_id"]])
        response = self.api_get("/api/v1/batches?state=waiting")
        schema = SPEC["paths"]["/api/v1/batches"]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
        self.assertEqual(check(response.get_json(), schema), [])

    def test_paging_still_works_with_a_state(self):
        made = [self.api_post("/api/v1/proposals", self.suggestion(price=n)).get_json()["batch_id"] for n in (1, 2, 3)]
        page = self.api_get("/api/v1/batches?state=waiting&limit=2").get_json()
        self.assertEqual([b["id"] for b in page["batches"]], made[:0:-1])
        rest = self.api_get(f"/api/v1/batches?state=waiting&limit=2&after={page['next_after']}").get_json()
        self.assertEqual([b["id"] for b in rest["batches"]], [made[0]])

    def test_another_state_is_refused_without_repeating_it(self):
        response = self.api_get("/api/v1/batches?state=dph_shouldnotecho")
        self.assertEqual(response.status_code, 400)
        body = response.get_json()
        self.assertEqual(body["error"], "bad_request")
        self.assertNotIn("dph_", body["message"])
        self.assertIn("400", SPEC["paths"]["/api/v1/batches"]["get"]["responses"])

    def test_the_connector_sends_the_state_it_was_given(self):
        tool = tools.BY_NAME["dashboard_list_suggestion_batches"]
        self.assertEqual(tool.route({"state": "waiting"}), "/batches?state=waiting")
        self.assertTrue(tools.problems(tool.schema, {"state": "everything"}))
