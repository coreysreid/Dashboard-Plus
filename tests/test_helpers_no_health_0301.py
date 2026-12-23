"""Tests that a helper key never reads, counts, lists or suggests into a health list, whatever parts it is given (decision 0301)."""
import json
from datetime import date, timedelta

from support import ROOT, TempDirTestCase
from dashboard.core import db, helpers, records, settings, startup
from dashboard.web.app import create_app

PORT = 5301
BASE = f"http://127.0.0.1:{PORT}"
# Every health list the shipped modules declare (decision 0145, grown since). A new one makes the first test fail, so
# it is added here and filled below, and so walked through every helper route.
HEALTH = {"people__important_info", "pets__treatments", "pets__given", "pets__vet_visits",
          "pet_feeding__compare_notes", "medicine_doses__doses", "medicine_plan__plans",
          "medicine_plan__marks", "person_visits__visits", "pet_treatment_plan__doses", "pet_treatment_plan__plans",
          "pet_treatment_plan__marks"}
# Made-up words written only into health records: none may appear in anything a helper is sent.
MARKS = ("Invented heart drops QZX1", "2 drops QZX2", "QZX3 treatment note", "QZX4 given note",
         "Invented seizure check QZX5", "QZX6 visit note", "QZX7 why the weight moved", "QZX8 noticed",
         "QZX9 doctor reason", "Invented tablet QZX11", "QZX12 doctor note", "987.65")
# Every route a helper key may call. A new route makes test_every_helper_route_is_walked fail until it is walked here.
WALKED = {"/api/v1/me", "/api/v1/guide", "/api/v1/tables", "/api/v1/tables/<table>/records",
          "/api/v1/tables/<table>/records/<int:record_id>", "/api/v1/attention", "/api/v1/proposals",
          "/api/v1/batches", "/api/v1/batches/<int:batch_id>", "/api/v1/hello", "/api/v1/openapi.json"}
ONE_LINE = "Health lists are never given to helpers, whichever parts you tick"


class NoHealthForHelpersTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, ROOT / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "household.country", "Australia")
        settings.put(self.conn, "setup.done", True)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        every = sorted(m.name for m in self.report.loaded)  # an invented helper given every part there is
        _helper, self.key = helpers.issue(self.conn, self.data, "Everything helper", "suggest", every)
        _reader, self.reader_key = helpers.issue(self.conn, self.data, "Everything reader", "read", every)
        self.ids = self.fill()

    def fill(self) -> dict:
        """One invented record in every health list, each carrying made-up words found nowhere else."""
        soon = (date.today() + timedelta(days=2)).isoformat()  # due soon, so Needs attention would list it
        person = self.store.create("people__people", {"name": "Rosa Garcia", "lives_here": True})
        pet = self.store.create("pets__pets", {"name": "Biscuit", "species": "dog"})
        ids = {}
        ids["people__important_info"] = med = self.store.create(
            "people__important_info", {"person": person, "kind": "medication", "detail": "Invented tablet QZX11"})
        ids["pets__treatments"] = treatment = self.store.create(
            "pets__treatments", {"pet": pet, "name": "Invented heart drops QZX1", "kind": "medicine",
                                 "dose": "2 drops QZX2", "next_due": soon, "notes": "QZX3 treatment note"})
        ids["pets__given"] = self.store.create("pets__given", {"treatment": treatment, "given_on": "2026-11-20",
                                                               "notes": "QZX4 given note"})
        ids["pets__vet_visits"] = self.store.create(
            "pets__vet_visits", {"pet": pet, "day": "2026-11-20", "reason": "Invented seizure check QZX5",
                                 "cost": "987.65", "notes": "QZX6 visit note"})
        ids["pet_feeding__compare_notes"] = self.store.create(
            "pet_feeding__compare_notes", {"pet": pet, "answer": "yes", "note": "QZX7 why the weight moved",
                                           "noticed": "QZX8 noticed", "from_week": "2026-11-02",
                                           "to_week": "2026-11-09"})
        ids["medicine_doses__doses"] = self.store.create(
            "medicine_doses__doses", {"recipient": person, "medication": med, "given_at": "2026-11-20T08:00:00",
                                      "amount": "2.5", "unit": "tablet"})
        ids["medicine_plan__plans"] = self.store.create(
            "medicine_plan__plans", {"person": person, "medication": med, "times": "7:15 am",
                                     "starts": "2026-11-20"})
        ids["medicine_plan__marks"] = self.store.create(
            "medicine_plan__marks", {"plan": ids["medicine_plan__plans"], "planned_for": "2026-11-20T07:15",
                                     "mark": "not_needed"})
        ids["pet_treatment_plan__doses"] = self.store.create(
            "pet_treatment_plan__doses", {"pet": pet, "treatment": treatment, "given_at": "2026-11-20T08:00:00",
                                          "amount": "2.5", "unit": "tablet"})
        ids["pet_treatment_plan__plans"] = self.store.create(
            "pet_treatment_plan__plans", {"pet": pet, "treatment": treatment, "times": "7:15 am",
                                          "starts": "2026-11-20"})
        ids["pet_treatment_plan__marks"] = self.store.create(
            "pet_treatment_plan__marks", {"plan": ids["pet_treatment_plan__plans"], "planned_for": "2026-11-20T07:15",
                                          "mark": "not_needed"})
        ids["person_visits__visits"] = self.store.create(
            "person_visits__visits", {"person": person, "day": "2026-11-20", "kind": "gp",
                                      "reason": "QZX9 doctor reason", "notes": "QZX12 doctor note"})
        return ids

    def get(self, path, key=None):
        return self.client.get(path, base_url=BASE, headers={"Authorization": f"Bearer {key or self.key}"})

    def post(self, path, body, key=None):
        return self.client.post(path, base_url=BASE, data=json.dumps(body),
                                headers={"Authorization": f"Bearer {key or self.key}",
                                         "Content-Type": "application/json"})

    def clean(self, response, where):
        """Nothing of a health list in this answer: no made-up words, no list's name, no title of one."""
        text = response.get_data(as_text=True)
        for mark in MARKS:
            self.assertNotIn(mark, text, where)
        for name in HEALTH:
            self.assertNotIn(name, text, where)
        return text

    def test_the_health_lists_are_the_ones_this_test_fills(self):
        self.assertEqual({n for n, i in self.registry.items() if i.table.health}, HEALTH)
        self.assertEqual(set(self.ids), HEALTH)

    def test_every_helper_route_is_walked(self):
        found = {str(rule) for rule in self.app.url_map.iter_rules() if rule.endpoint.startswith("helper_api.")}
        self.assertEqual(found, WALKED)

    def test_no_helper_route_shows_any_part_of_a_health_list(self):
        for key in (self.key, self.reader_key):
            for path in ("/api/v1/me", "/api/v1/guide", "/api/v1/tables", "/api/v1/attention", "/api/v1/batches",
                         "/api/v1/openapi.json"):
                response = self.get(path, key)
                self.assertEqual(response.status_code, 200, path)
                self.clean(response, path)
            tables = self.get("/api/v1/tables", key).get_json()["tables"]
            given = {t["table"] for t in tables}
            self.assertFalse(given & HEALTH)
            self.assertTrue({"pets__pets", "pets__weigh_ins", "people__people"} <= given)  # the rest is still given
            titles = {self.registry[n].table.title for n in HEALTH}
            self.assertFalse({t["title"] for t in tables} & titles)
            self.assertFalse({c.get("to") for t in tables for c in t["columns"]} & HEALTH)  # no link leads there
            nowhere = self.get("/api/v1/tables/nothing__here/records", key).get_data(as_text=True)
            nowhere_one = self.get("/api/v1/tables/nothing__here/records/1", key).get_data(as_text=True)
            for name, record_id in self.ids.items():
                listed = self.get(f"/api/v1/tables/{name}/records", key)
                one = self.get(f"/api/v1/tables/{name}/records/{record_id}", key)
                self.assertEqual((listed.status_code, one.status_code), (404, 404), name)
                # exactly the answer for a list that does not exist, so not even its existence is learned
                self.assertEqual(self.clean(listed, name), nowhere)
                self.assertEqual(self.clean(one, name), nowhere_one)

    def test_attention_lists_nothing_from_a_health_list_even_when_one_is_due(self):
        found = self.get("/api/v1/attention").get_json()
        self.assertFalse([item for group in found.values() for item in group
                          if item.get("table") in HEALTH or "QZX" in json.dumps(item)])

    def test_no_suggestion_or_change_reaches_a_health_list(self):
        nowhere = self.post("/api/v1/proposals", {"request_key": "nowhere", "why": "Read off a label",
                                                  "entries": [{"table": "nothing__here", "values": {"name": "x"}}]})
        self.assertEqual(nowhere.status_code, 404)
        for number, (name, record_id) in enumerate(sorted(self.ids.items())):
            new = self.post("/api/v1/proposals", {"request_key": f"new-{number}", "why": "Read off a label",
                                                  "entries": [{"table": name, "values": {"notes": "Invented"}}]})
            change = self.post("/api/v1/proposals", {"request_key": f"change-{number}", "why": "Read off a label",
                                                     "entries": [{"kind": "change", "table": name, "id": record_id,
                                                                  "revision": 1, "set": {"notes": "Invented"}}]})
            for response in (new, change):
                self.assertEqual(response.status_code, 404, name)
                self.assertEqual(response.get_json(), nowhere.get_json(), name)
                self.clean(response, name)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__proposals").fetchone()[0], 0)
        batches = self.get("/api/v1/batches")
        self.assertEqual(batches.get_json()["batches"], [])
        self.clean(batches, "batches")

    def test_the_guide_says_health_lists_are_never_given_and_lists_none(self):
        response = self.get("/api/v1/guide")
        text = self.clean(response, "guide") and response.get_json()["text"]
        self.assertIn("Health lists are never given to a connection, whichever parts the household ticks", text)
        for name in HEALTH:  # no list's heading, though a field's help may still point people to Important details
            self.assertNotIn(f"{self.registry[name].table.title} (", text, name)

    def test_the_helpers_page_gives_health_lists_only_by_a_tick_that_starts_off(self):
        # Decision 0305 (User 1: "Everything is consent based.") replaced 0301's line saying there was no way to give a
        # helper a health list with a tick for each helper, off until the household ticks it.
        self.client.get("/?key=k", base_url=BASE)
        page = self.client.get("/settings/connections", base_url=BASE).get_data(as_text=True)
        self.assertNotIn(ONE_LINE, page)
        self.assertNotIn(ONE_LINE.replace("helpers", "a connection"), page)  # nor in the new words (0354)
        self.assertIn('name="health"', page)
        self.assertNotRegex(page, r'name="health" value="yes"[^>]*checked')  # none ticked: these helpers have no yes
