"""Tests for decision 0173: a helper suggests a change to one record already there, Review shows Was and Suggested, accepts it only while the record is unchanged, and Undo puts the earlier values back. All data is invented."""
import json
import re
import shutil

from support import ROOT, TempDirTestCase
from dashboard.connector import tools
from dashboard.core import db, helpers, proposals_change, records, settings, startup
from dashboard.web.app import create_app
import make_migration

TABLES = '''[tables.places]
title = "Places"
columns.name = { type = "text", required = true }

[tables.items]
title = "Items"
columns.name = { type = "text", required = true }
columns.place = { type = "link", to = "places", on_delete = "restrict" }
columns.quantity = { type = "measure", unit = "each", min = 0 }
columns.minimum = { type = "measure", min = 0 }
columns.price = { type = "money" }
columns.notes = { type = "text" }
columns.secret = { type = "text", sensitive = true }
columns.old_ref = { type = "text", sensitive = true, travels = "never", retired = { note_to = "notes" } }
'''
LABELS = '''[tables.items]
title = "Shelf items"
columns.minimum = { label = "Keep at least" }
'''
PORT = 5123
BASE = f"http://127.0.0.1:{PORT}"
SECRET = "lichen-grey-5813"  # made-up private value used to check it never leaves
ITEMS, READINGS = "demo__items", "vehicle_running__readings"
LOWER = "This is lower than the last reading. Check the vehicle and unit before saving."


class ChangeTestCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        make_migration.make(self.make_module(tables=TABLES, labels=LABELS), "first_tables")
        for name in ("people", "stock", "vehicles", "vehicle_running"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(lambda: self.conn.close())
        settings.put(self.conn, "setup.done", True)
        self.app = create_app("shutdown-token", lambda: None, self.report, data_dir=self.data, session_key="session-key")
        self.app.config["PORT"] = PORT
        self.api = self.app.test_client()
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.helper, self.key = helpers.issue(self.conn, self.data, "Shelf helper", "suggest", ["demo"])
        self.reader, self.reader_key = helpers.issue(self.conn, self.data, "Look helper", "read", ["demo"])
        self.stock_helper, self.stock_key = helpers.issue(self.conn, self.data, "Pantry helper", "suggest", ["stock"])
        self.place = self.store.create("demo__places", {"name": "Garage shelf"})
        self.item = self.store.create(ITEMS, {"name": "Torch batteries", "quantity": 2, "minimum": 4, "price": "3.50",
                                              "place": self.place, "secret": SECRET, "notes": "Invented note"})

    # ----- helpers for the tests -----
    def get(self, path, key=None):
        return self.api.get(path, base_url=BASE, headers={"Authorization": f"Bearer {key or self.key}"})

    def post(self, body, key=None):
        return self.api.post("/api/v1/proposals", data=json.dumps(body), base_url=BASE,
                             headers={"Authorization": f"Bearer {key or self.key}", "Content-Type": "application/json"})

    def revision(self, table=ITEMS, record_id=None, key=None):
        return self.get(f"/api/v1/tables/{table}/records/{record_id or self.item}", key).get_json()["record"]["revision"]

    def change(self, values, request_key="c-1", table=ITEMS, record_id=None, revision=None, key=None):
        record_id = record_id or self.item
        if revision is None:
            revision = self.revision(table, record_id, key)
        return self.post({"request_key": request_key, "why": "The invented shelf label says so",
                          "entries": [{"kind": "change", "table": table, "id": record_id, "revision": revision,
                                       "set": values}]}, key)

    def waiting(self):
        return self.conn.execute("SELECT * FROM core__proposals WHERE status = 'pending' ORDER BY id").fetchall()

    def queued(self):
        return self.conn.execute("SELECT COUNT(*) FROM core__proposals").fetchone()[0]

    def person(self):
        client = self.app.test_client()
        client.get("/?key=session-key", base_url=BASE)
        client.csrf = self.app.config["CSRF_TOKEN"]
        return client

    def page(self, client, path="/review"):
        return client.get(path, base_url=BASE).get_data(as_text=True)

    def press(self, client, path, **form):
        return client.post(path, data={"_csrf": client.csrf, **form}, base_url=BASE)

    def item_row(self):
        return self.store.get(ITEMS, self.item)


class HappyPathTests(ChangeTestCase):
    def test_a_record_carries_its_revision_and_tables_say_what_may_change(self):
        one = self.get(f"/api/v1/tables/{ITEMS}/records/{self.item}").get_json()["record"]
        listed = self.get(f"/api/v1/tables/{ITEMS}/records").get_json()["records"][0]
        self.assertEqual(one["revision"], listed["revision"])
        self.assertGreaterEqual(one["revision"], 1)
        spec = {t["table"]: t for t in self.get("/api/v1/tables").get_json()["tables"]}[ITEMS]
        self.assertTrue(spec["can_suggest_changes"])
        self.assertEqual({c["name"] for c in spec["columns"] if c["can_change"]},
                         {"name", "place", "quantity", "minimum", "price", "notes"})
        self.assertNotIn("secret", json.dumps(spec))
        self.assertNotIn("old_ref", json.dumps(spec))
        reader = {t["table"]: t for t in self.get("/api/v1/tables", self.reader_key).get_json()["tables"]}[ITEMS]
        self.assertFalse(reader["can_suggest_changes"])
        stock = {t["table"]: t for t in self.get("/api/v1/tables", self.stock_key).get_json()["tables"]}
        self.assertTrue(stock["stock__items"]["can_suggest_changes"])
        self.assertFalse(stock["stock__movements"]["can_suggest_changes"])  # amounts move only by a new entry
        quantity = next(c for c in stock["stock__items"]["columns"] if c["name"] == "quantity")
        self.assertFalse(quantity["can_change"])  # worked out from its batches

    def test_a_change_waits_then_is_accepted_and_undone_on_review(self):
        response = self.change({"minimum": 6, "notes": "Keep six for the invented camping trip"})
        self.assertEqual(response.status_code, 201, response.get_data(as_text=True))
        batch = response.get_json()
        self.assertEqual(batch["state"], "waiting")
        self.assertEqual((batch["proposals"][0]["kind"], batch["proposals"][0]["record"]), ("change", self.item))
        self.assertEqual(self.item_row()["minimum"], 4)  # nothing changes before a person accepts
        again = self.change({"minimum": 6, "notes": "Keep six for the invented camping trip"})
        self.assertEqual((again.status_code, again.get_json()["batch_id"]), (200, batch["batch_id"]))
        client = self.person()
        page = self.page(client)
        self.assertIn("Shelf helper suggests changing <strong><bdi>Torch batteries</bdi></strong> in Shelf items", page)
        self.assertIn('Keep at least: <span class="hidden-words">was </span>', page)
        self.assertRegex(page, r'<bdi class="was">4</bdi> .*Suggested </span><strong><bdi>6</bdi></strong>')
        self.assertIn('<bdi class="was">Invented note</bdi>', page)
        self.assertNotIn(SECRET, page)
        proposal = self.waiting()[0]["id"]
        done = self.press(client, f"/review/{proposal}/accept")
        self.assertIn("done=changed", done.headers["Location"])
        after = self.page(client, done.headers["Location"].replace(BASE, ""))
        self.assertIn("Changed Torch batteries in Shelf items.", after)
        self.assertEqual((self.item_row()["minimum"], self.item_row()["notes"]),
                         (6, "Keep six for the invented camping trip"))
        self.assertEqual(self.item_row()["secret"], SECRET)  # a field not named is left alone
        history = self.store.history(ITEMS, self.item)
        self.assertEqual(history[-1]["actor"] if history[-1]["action"] == "update" else history[0]["actor"],
                         f"agent:{self.helper.slug}")
        status = self.get(f"/api/v1/batches/{batch['batch_id']}").get_json()["proposals"][0]
        self.assertEqual((status["status"], status["record_id"]), ("accepted", self.item))
        # Undo after Accept (decision 0164) puts the earlier values back and the change waits again.
        undo = re.findall(r'name="u" value="(\d+)"', after)
        self.assertTrue(undo)
        undone = self.press(client, "/review/undo", u=undo)
        self.assertIn("done=undone_changed", undone.headers["Location"])
        self.assertIn("the earlier values are back", self.page(client, undone.headers["Location"].replace(BASE, "")))
        self.assertEqual((self.item_row()["minimum"], self.item_row()["notes"]), (4, "Invented note"))
        self.assertEqual(self.waiting()[0]["id"], proposal)
        self.assertEqual(self.press(client, "/review/undo", u=undo).headers["Location"].count("undo_already"), 1)
        # The record is as the helper read it again, so the change can be accepted again.
        self.assertNotIn("data-change-stale", self.page(client))
        self.press(client, f"/review/{proposal}/accept")
        self.assertEqual(self.item_row()["minimum"], 6)

    def test_money_is_read_and_sent_in_whole_units_and_undo_keeps_the_cents(self):
        self.change({"price": 4.25})
        client = self.person()
        page = self.page(client)
        self.assertIn("3.50", page)
        self.assertIn("4.25", page)
        done = self.press(client, f"/review/{self.waiting()[0]['id']}/accept")
        self.assertEqual(self.item_row()["price"], 425)
        undo = re.findall(r'name="u" value="(\d+)"', self.page(client, done.headers["Location"].replace(BASE, "")))
        self.press(client, "/review/undo", u=undo)
        self.assertEqual(self.item_row()["price"], 350)

    def test_rejecting_changes_nothing_and_undo_puts_it_back(self):
        self.change({"minimum": 6})
        client = self.person()
        proposal = self.waiting()[0]["id"]
        done = self.press(client, f"/review/{proposal}/reject")
        self.assertIn("done=rejected", done.headers["Location"])
        self.assertEqual(self.item_row()["minimum"], 4)
        undo = re.findall(r'name="u" value="(\d+)"', self.page(client, done.headers["Location"].replace(BASE, "")))
        self.press(client, "/review/undo", u=undo)
        self.assertEqual([r["id"] for r in self.waiting()], [proposal])


class StaleTests(ChangeTestCase):
    def test_a_change_read_from_an_older_revision_is_refused_and_nothing_is_kept(self):
        old = self.revision()
        self.store.update(ITEMS, self.item, {"minimum": 5})
        response = self.change({"minimum": 6}, revision=old)
        self.assertEqual((response.status_code, response.get_json()["error"]), (409, "record_changed"))
        self.assertIn("changed since you read it", response.get_json()["message"])
        self.assertEqual(self.queued(), 0)
        self.assertEqual(self.change({"minimum": 6}, request_key="c-2").status_code, 201)

    def test_a_record_changed_after_sending_offers_nothing_to_apply(self):
        self.change({"minimum": 6})
        proposal = self.waiting()[0]["id"]
        self.store.update(ITEMS, self.item, {"minimum": 5})  # the person changed it in another window
        client = self.person()
        page = self.page(client)
        self.assertIn("This record changed since Shelf helper read it, so this change can no longer be applied.", page)
        self.assertIn("now <bdi>5</bdi>", page)
        self.assertNotIn(f'action="/review/{proposal}/accept"', page)
        self.assertIn(f'href="/t/{ITEMS}/{self.item}" data-look-again>Look again</a>', page)
        refused = self.press(client, f"/review/{proposal}/accept")
        self.assertIn("done=change_stale", refused.headers["Location"])
        self.assertIn("Nothing was changed: the record changed since the helper read it.",
                      self.page(client, refused.headers["Location"].replace(BASE, "")))
        self.assertEqual(self.item_row()["minimum"], 5)
        self.assertIn("done=rejected", self.press(client, f"/review/{proposal}/reject").headers["Location"])

    def test_an_unrelated_edit_still_makes_it_stale(self):
        self.change({"minimum": 6})
        self.store.update(ITEMS, self.item, {"notes": "A different invented note"})
        self.assertEqual(proposals_change.state(self.conn, self.registry, self.waiting()[0]), "changed")

    def test_a_deleted_record_can_only_be_rejected(self):
        self.change({"minimum": 6})
        self.store.delete(ITEMS, self.item)
        page = self.page(self.person())
        self.assertIn("This record has been deleted since Shelf helper suggested this.", page)
        self.assertNotIn("data-look-again", page)

    def test_accept_all_skips_stale_changes_and_says_how_many(self):
        second = self.store.create(ITEMS, {"name": "Candles", "minimum": 2})
        third = self.store.create(ITEMS, {"name": "Matches", "minimum": 1})
        entries = [{"kind": "change", "table": ITEMS, "id": i, "revision": self.revision(record_id=i),
                    "set": {"minimum": 9}} for i in (self.item, second, third)]
        response = self.post({"request_key": "three", "why": "Invented shelf count", "entries": entries})
        self.assertEqual(response.status_code, 201, response.get_data(as_text=True))
        self.store.update(ITEMS, second, {"name": "Tea lights"})
        client = self.person()
        page = self.page(client)
        self.assertIn("This changes 3 records as Shelf helper suggested", page)
        done = self.press(client, f"/review/batch/{response.get_json()['batch_id']}/accept-all")
        location = done.headers["Location"]
        self.assertIn("changed=2", location)
        self.assertIn("skipped=1", location)
        said = self.page(client, location.replace(BASE, ""))
        self.assertIn("Changed 2 records. 1 change was skipped because the record changed since the helper read it.",
                      said)
        minimums = {r["id"]: r["minimum"] for r in self.conn.execute(f"SELECT id, minimum FROM {ITEMS}")}
        self.assertEqual((minimums[self.item], minimums[second], minimums[third]), (9, 2, 9))
        self.assertEqual(len(self.waiting()), 1)
        undo = re.findall(r'name="u" value="(\d+)"', said)
        self.press(client, "/review/undo", u=undo)
        minimums = {r["id"]: r["minimum"] for r in self.conn.execute(f"SELECT id, minimum FROM {ITEMS}")}
        self.assertEqual((minimums[self.item], minimums[third]), (4, 1))
        self.assertEqual(len(self.waiting()), 3)

    def test_accept_ticked_takes_changes_too(self):
        self.change({"minimum": 7})
        proposal = self.waiting()[0]["id"]
        done = self.press(self.person(), "/review/ticked/accept", ids=str(proposal))
        self.assertIn("changed=1", done.headers["Location"])
        self.assertEqual(self.item_row()["minimum"], 7)

    def test_undo_is_refused_once_the_record_changed_again(self):
        self.change({"minimum": 6})
        client = self.person()
        done = self.press(client, f"/review/{self.waiting()[0]['id']}/accept")
        undo = re.findall(r'name="u" value="(\d+)"', self.page(client, done.headers["Location"].replace(BASE, "")))
        self.store.update(ITEMS, self.item, {"minimum": 8})
        refused = self.press(client, "/review/undo", u=undo)
        self.assertIn("done=undo_changed", refused.headers["Location"])
        self.assertEqual(self.item_row()["minimum"], 8)  # never an old value over a later change


class RefusalTests(ChangeTestCase):
    def assertRefused(self, response, status, code):
        self.assertEqual((response.status_code, response.get_json()["error"]), (status, code),
                         response.get_data(as_text=True))
        self.assertNotIn(SECRET, response.get_data(as_text=True))
        self.assertEqual(self.queued(), 0)

    def test_a_private_field_is_refused_before_anything_is_kept(self):
        self.assertRefused(self.change({"secret": "x", "minimum": 6}), 403, "private_detail")

    def test_a_retired_field_is_refused_in_plain_words(self):
        response = self.change({"old_ref": "x"})
        self.assertRefused(response, 422, "invalid")
        self.assertEqual(response.get_json()["problems"][0]["message"], proposals_change.RETIRED)

    def test_unknown_and_unchanged_fields_and_bad_values_are_named(self):
        response = self.change({"colour": "blue", "minimum": 4})
        self.assertRefused(response, 422, "invalid")
        problems = {p["field"]: p["message"] for p in response.get_json()["problems"]}
        self.assertEqual(problems["colour"], "is not a field of this table.")
        response = self.change({"minimum": 4}, request_key="c-2")
        self.assertEqual(response.get_json()["problems"][0]["message"], proposals_change.SAME)
        self.assertRefused(self.change({"minimum": -3}, request_key="c-3"), 422, "invalid")
        self.assertRefused(self.change({"name": ""}, request_key="c-4"), 422, "invalid")

    def test_a_link_into_a_part_not_given_is_refused_the_same_whatever_is_sent(self):
        car_helper, car_key = helpers.issue(self.conn, self.data, "Car helper", "suggest", ["vehicles"])
        car = self.store.create("vehicles__vehicles", {"name": "Invented hatchback"})
        person = self.store.create("people__people", {"name": "Invented roadside service"})
        answers = []
        for value in (person, 99999):
            response = self.change({"roadside_contact": value}, request_key=f"car-{value}", table="vehicles__vehicles",
                                   record_id=car, key=car_key)
            self.assertRefused(response, 403, "not_allowed")
            answers.append(response.get_json())
        self.assertEqual(answers[0], answers[1])

    def test_a_list_or_record_the_helper_was_not_given_answers_like_nothing_is_there(self):
        hidden = self.change({"minimum": 6}, key=self.stock_key, revision=1)
        self.assertRefused(hidden, 404, "not_found")
        missing = self.change({"minimum": 6}, record_id=99999, revision=1)
        self.assertRefused(missing, 404, "not_found")
        self.assertEqual(hidden.get_json()["message"], missing.get_json()["message"])
        self.assertRefused(self.change({"minimum": 6}, key=self.reader_key), 403, "look_only")

    def test_worked_out_amounts_and_movements_are_never_changed(self):
        beans = self.store.create("stock__items", {"name": "Invented beans", "unit": "tins", "quantity": 3})
        response = self.change({"quantity": 9}, table="stock__items", record_id=beans, key=self.stock_key)
        self.assertRefused(response, 422, "invalid")
        self.assertEqual(response.get_json()["problems"][0]["message"], proposals_change.WORKED_OUT)
        move = self.conn.execute("SELECT id FROM stock__movements").fetchone()
        if move is None:
            move = [self.store.create("stock__movements", {"item": beans, "reason": "bought", "amount": 1,
                                                           "happened_on": "2026-11-20"})]
        response = self.change({"amount": 2}, request_key="m-1", table="stock__movements", record_id=move[0],
                               key=self.stock_key)
        self.assertRefused(response, 422, "invalid")
        self.assertEqual(response.get_json()["problems"][0]["message"], proposals_change.MOVEMENTS)
        fine = self.change({"minimum": 4}, request_key="m-2", table="stock__items", record_id=beans, key=self.stock_key)
        self.assertEqual(fine.status_code, 201)

    def test_deleting_is_not_suggestible_and_kinds_are_not_mixed(self):
        rev = self.revision()
        for entry in ({"kind": "delete", "table": ITEMS, "id": self.item},
                      {"kind": "change", "table": ITEMS, "id": self.item, "revision": rev, "set": {}},
                      {"kind": "change", "table": ITEMS, "id": self.item, "revision": rev, "set": {"minimum": 6},
                       "delete": True}):
            with self.subTest(entry=entry):
                self.assertRefused(self.post({"request_key": "d-1", "why": "Invented", "entries": [entry]}),
                                   400, "bad_request")
        mixed = self.post({"request_key": "d-2", "why": "Invented", "entries": [
            {"table": ITEMS, "values": {"name": "Candles"}},
            {"kind": "change", "table": ITEMS, "id": self.item, "revision": rev, "set": {"minimum": 6}}]})
        self.assertRefused(mixed, 400, "bad_request")
        self.assertIn("request of their own", mixed.get_json()["message"])
        twice = self.post({"request_key": "d-3", "why": "Invented", "entries": [
            {"kind": "change", "table": ITEMS, "id": self.item, "revision": rev, "set": {"minimum": 6}},
            {"kind": "change", "table": ITEMS, "id": self.item, "revision": rev, "set": {"notes": "x"}}]})
        self.assertRefused(twice, 422, "invalid")

    def test_text_is_screened_as_in_a_new_record(self):
        self.assertRefused(self.change({"notes": "card 4111 1111 1111 1111"}), 400, "payment_detail")
        self.assertRefused(self.change({"notes": "a‮b"}, request_key="c-2"), 400, "hidden_characters")


class OdometerTests(ChangeTestCase):
    def setUp(self):
        super().setUp()
        self.car_helper, self.car_key = helpers.issue(self.conn, self.data, "Car helper", "suggest",
                                                      ["vehicles", "vehicle_running"])
        self.car = self.store.create("vehicles__vehicles", {"name": "Invented hatchback"})
        self.store.create(READINGS, {"vehicle": self.car, "read_at": "2026-11-10T09:00:00", "distance": 48000,
                                     "unit": "km"})
        self.later = self.store.create(READINGS, {"vehicle": self.car, "read_at": "2026-11-20T09:00:00",
                                                  "distance": 48500, "unit": "km"})

    def test_a_change_to_a_lower_reading_waits_for_save_as_entered(self):
        response = self.change({"distance": 4850}, table=READINGS, record_id=self.later, key=self.car_key)
        self.assertEqual(response.status_code, 201, response.get_data(as_text=True))
        proposal = self.waiting()[0]["id"]
        client = self.person()
        page = self.page(client)
        self.assertIn(LOWER, page)
        self.assertIn("Save as entered", page)
        self.assertIn("done=check", self.press(client, f"/review/{proposal}/accept").headers["Location"])
        batch = self.waiting()[0]["batch_id"]
        self.press(client, f"/review/batch/{batch}/accept-all")
        self.assertEqual(self.store.get(READINGS, self.later)["distance"], 48500)  # never past the check
        token = re.search(r'name="_confirm" value="([^"]+)"', self.page(client)).group(1)
        self.press(client, f"/review/{proposal}/accept", _confirm=token)
        self.assertEqual(self.store.get(READINGS, self.later)["distance"], 4850)

    def test_an_ordinary_correction_is_not_asked(self):
        self.change({"distance": 48600}, table=READINGS, record_id=self.later, key=self.car_key)
        page = self.page(self.person())
        self.assertNotIn(LOWER, page)
        self.assertNotIn("Save as entered", page)


class ConnectorWordsTests(ChangeTestCase):
    def test_the_connector_tool_says_what_a_change_is_and_checks_its_shape(self):
        tool = tools.BY_NAME["dashboard_suggest_changes"]
        for words in (tools.REVIEW_NOTE, tools.NEVER_STORE, tools.NO_MONEY):
            self.assertIn(words, tool.description)
        self.assertIn("never deleted", tool.description)
        self.assertEqual((tool.method, tool.route({})), ("POST", "/proposals"))
        good = {"request_key": "k", "why": "w", "entries": [
            {"kind": "change", "table": ITEMS, "id": 1, "revision": 1, "set": {"minimum": 6}}]}
        self.assertEqual(tools.problems(tool.schema, good), [])
        for wrong in ({"kind": "delete", "table": ITEMS, "id": 1, "revision": 1, "set": {"minimum": 6}},
                      {"kind": "change", "table": ITEMS, "id": 1, "set": {"minimum": 6}},
                      {"kind": "change", "table": ITEMS, "id": 1, "revision": 1, "set": {}}):
            with self.subTest(wrong=wrong):
                self.assertTrue(tools.problems(tool.schema, dict(good, entries=[wrong])))

    def test_the_guide_explains_changes_and_that_deleting_is_never_suggested(self):
        text = self.get("/api/v1/guide").get_json()["text"]
        self.assertIn("revision", text)
        self.assertIn("never delete", text)
        self.assertNotIn(SECRET, text)
