"""Tests for sample records (decision 0411): a sample never answers a safety check or is printed, what is about a sample is one, a connection can say it sends samples, and all of them go in one step and can be put back."""
import re
from datetime import date

from support import ROOT, TempDirTestCase
from dashboard.core import db, drills, exit_sketch, helpers, proposals, questions, records, samples, settings, startup, watch
from dashboard.web.app import create_app

PORT = 5411
BASE = f"http://127.0.0.1:{PORT}"
PLACES, ITEMS, LOTS, MOVES, DOORS = "stock__places", "stock__items", "stock__lots", "stock__movements", "stock__connections"
PETS, PEOPLE, ROLES, ALARMS = "pets__pets", "people__people", "people__roles", "home_layout__equipment"


class SampleCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.data = self.tmp / "data"
        report = startup.prepare(self.data, ROOT / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        self.registry = records.build_registry(report.loaded)
        for info in self.registry.values():
            settings.set_module_enabled(self.conn, info.module.name, True)
        self.store = records.Records(self.conn, self.registry)
        self.app = create_app("t", lambda: None, report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def mark(self, table, record_id, sample=True):
        with db.transaction(self.conn):
            return samples.set_mark(self.store, self.store.info(table), record_id, sample)

    def status(self, table, record_id):
        return self.conn.execute(f"SELECT review_status FROM {table} WHERE id = ?", (record_id,)).fetchone()[0]

    def page(self, path):
        answer = self.client.get(path, base_url=BASE)
        self.assertEqual(answer.status_code, 200, path)
        return answer.get_data(as_text=True)

    def post(self, path, **data):
        return self.client.post(path, base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], **data})

    def gaps(self):
        return [g.message for g in watch.gaps(self.conn, self.registry)]


class SafetyTests(SampleCase):
    def test_every_list_a_missing_warning_looks_at_still_warns_when_it_holds_only_samples(self):
        checked = 0
        for info in self.registry.values():
            for rule in info.table.watch.get("gaps", []):
                if "none" not in rule or info.table.adjusts or info.table.total:
                    continue
                message = rule["message"]
                self.assertIn(message, self.gaps(), info.name)
                needed = [c for c in info.table.columns.values() if c.required and c.name not in rule["none"]]
                values = dict(rule["none"])
                for column in needed:
                    if column.type == "link":
                        target = records.target_table(info.module.name, column)
                        values[column.name] = self.store.create(target, {"name": f"Example {target}"})
                    elif column.type == "choice":
                        values[column.name] = next(iter(column.choices))
                    elif column.type == "date":
                        values[column.name] = "2026-11-20"
                    else:
                        values[column.name] = "Example"
                made = self.store.create(info.name, values)
                self.assertNotIn(message, self.gaps(), info.name)
                self.mark(info.name, made)
                self.assertIn(message, self.gaps(), info.name)
                checked += 1
        self.assertGreater(checked, 2)

    def test_a_real_pet_linked_to_a_sample_clinic_still_needs_a_vet(self):
        clinic = self.store.create(PEOPLE, {"name": "Invented Clinic", "phone": "555 0150"})
        pet = self.store.create(PETS, {"name": "Example cat", "species": "cat", "vet": clinic})
        self.assertFalse([m for m in self.gaps() if "vet" in m.lower()])
        self.mark(PEOPLE, clinic)
        self.assertTrue([m for m in self.gaps() if "vet" in m.lower() and "sample" in m])
        self.assertEqual(self.status(PETS, pet), "confirmed")  # a link that may be blank does not make it a sample
        sheet = self.post("/sheet/pets/pets", version="redacted").get_data(as_text=True)
        self.assertIn("Example cat", sheet)
        self.assertNotIn("Invented Clinic", sheet)
        self.assertNotIn("555 0150", sheet)

    def test_sample_water_and_people_do_not_change_days_of_cover(self):
        self.store.create(PEOPLE, {"name": "Rosa Example", "lives_here": True})
        water = {"category": "water", "unit": "litres", "drinking": True}
        self.store.create(ITEMS, {"name": "Casks", "quantity": 20, **water})
        before = next(s for s in watch.supplies(self.conn, self.registry) if s.table == ITEMS)
        extra = self.store.create(ITEMS, {"name": "Invented casks", "quantity": 500, **water})
        person = self.store.create(PEOPLE, {"name": "Invented person", "lives_here": True})
        self.mark(ITEMS, extra)
        self.mark(PEOPLE, person)
        after = next(s for s in watch.supplies(self.conn, self.registry) if s.table == ITEMS)
        self.assertGreater(before.total, 0)
        self.assertEqual((after.total, after.days, after.working), (before.total, before.days, before.working))

    def test_a_sample_never_answers_a_question_nor_does_a_record_kept_in_a_sample_place(self):
        looked = 0
        for prompt_set in questions.prompt_sets(self.registry).values():
            for prompt in prompt_set.prompts:
                if not prompt.match or prompt.match.table != "home_layout.equipment":
                    continue
                place = self.store.create(PLACES, {"name": f"Hall {prompt.id}"})
                made = self.store.create(ALARMS, dict(prompt.match.where, name="Example", place=place, last_tested="2026-11-20"))

                def offered():
                    return [c.row["id"] for c in questions.candidates(self.conn, self.registry, prompt)]
                self.assertEqual(offered(), [made])
                self.mark(ALARMS, made)
                self.assertEqual(offered(), [])
                self.mark(ALARMS, made, False)
                self.assertEqual(offered(), [made])
                self.mark(PLACES, place)
                self.assertEqual(offered(), [])
                looked += 1
        self.assertGreater(looked, 0)

    def test_a_sample_door_or_room_is_not_a_way_out(self):
        hall = self.store.create(PLACES, {"name": "Hall", "floor": "street"})
        door = self.store.create(DOORS, {"place": hall, "kind": "outside_door", "destination": "outside"})
        self.assertTrue(exit_sketch.read(self.conn, self.registry).rooms[0].links)
        self.mark(DOORS, door)
        found = exit_sketch.read(self.conn, self.registry)
        self.assertEqual((found.rooms[0].links, found.samples), ([], 1))
        self.assertIn("a sample is not a way out", self.page("/exit-sketch/text"))
        self.mark(PLACES, hall)
        self.assertEqual(exit_sketch.read(self.conn, self.registry).rooms, [])

    def test_a_drill_that_needs_a_record_is_not_offered_for_a_sample_and_a_sheet_leaves_it_off(self):
        wanted = [(s, p) for p in drills.drill_sets(self.registry).values() for s in p.scenarios
                  if s.fits.get("has_records") == "vehicles.vehicles"]
        car = self.store.create("vehicles__vehicles", {"name": "Invented van"})
        person = self.store.create(PEOPLE, {"name": "Invented contact", "phone": "555 0151"})
        role = self.store.create(ROLES, {"person": person, "role": "emergency_contact"})
        self.assertIn("Invented contact", self.page("/sheet/people/emergency"))
        self.assertTrue(wanted)
        for scenario, _set in wanted:
            self.assertFalse(any("recorded" in r for r in drills.scenario_fits(self.conn, self.registry, scenario, {})))
        self.mark("vehicles__vehicles", car)
        self.mark(PEOPLE, person)
        self.assertEqual(self.status(ROLES, role), "sample")
        for scenario, _set in wanted:
            self.assertTrue(any("recorded" in r for r in drills.scenario_fits(self.conn, self.registry, scenario, {})))
        sheet = self.page("/sheet/people/emergency")
        self.assertNotIn("Invented contact", sheet)
        self.assertIn("left off this sheet", sheet)

    def test_needs_attention_says_which_lines_are_samples(self):
        item = self.store.create(ITEMS, {"name": "Invented batteries", "quantity": 1, "minimum": 4})
        self.mark(ITEMS, item)
        self.assertEqual([i.name for i in watch.running_low(self.conn, self.registry)], ["Invented batteries (sample)"])


class MarkTests(SampleCase):
    def test_what_is_about_a_sample_is_one_whenever_it_is_added_and_the_mark_comes_off_together(self):
        pet = self.store.create(PETS, {"name": "Invented dog", "species": "dog"})
        first = self.store.create("pets__weigh_ins", {"pet": pet, "weight": 8, "day": "2026-11-20"})
        self.assertEqual(self.mark(PETS, pet), 2)
        later = self.store.create("pets__weigh_ins", {"pet": pet, "weight": 9, "day": "2026-11-21"})
        self.assertEqual([self.status("pets__weigh_ins", i) for i in (first, later)], ["sample", "sample"])
        with self.assertRaises(samples.SampleRefused):
            self.mark("pets__weigh_ins", first, False)
        self.mark(PETS, pet, False)
        self.assertEqual([self.status("pets__weigh_ins", i) for i in (first, later)], ["confirmed", "confirmed"])
        real = self.store.create(PETS, {"name": "Example cat", "species": "cat"})
        self.mark(PETS, pet)
        moved = self.store.create("pets__weigh_ins", {"pet": real, "weight": 4, "day": "2026-11-20"})
        self.store.update("pets__weigh_ins", moved, {"pet": pet})
        self.assertEqual(self.status("pets__weigh_ins", moved), "sample")

    def test_a_sample_never_changes_the_amount_of_a_real_item(self):
        item = self.store.create(ITEMS, {"name": "Beans", "quantity": 3})
        move = self.store.create(MOVES, {"item": item, "reason": "bought", "amount": 2, "happened_on": "2026-11-20"})
        with self.assertRaises(samples.SampleRefused):
            self.mark(MOVES, move)
        with self.assertRaises(records.ValidationError):
            self.store.create(MOVES, {"item": item, "reason": "bought", "amount": 9, "happened_on": "2026-11-20"},
                              review_status="sample")
        self.assertEqual(self.store.get(ITEMS, item)["quantity"], 5)
        self.assertEqual(samples.mark_many(self.store, [(MOVES, move), (ITEMS, item)])[1], 0)  # with its item, it can
        self.assertEqual(self.status(MOVES, move), "sample")

    def test_the_buttons_on_a_record_and_the_mark_in_its_list_and_history(self):
        item = self.store.create(ITEMS, {"name": "Beans"})
        self.assertIn("This is a sample", self.page(f"/t/{ITEMS}/{item}?mode=edit"))
        self.assertEqual(self.post("/settings/samples/record", table=ITEMS, record=item, sample="yes").status_code, 302)
        shown = self.page(f"/t/{ITEMS}/{item}")
        self.assertIn("This is a sample.", shown)
        self.assertIn("marked this as a sample", shown)
        self.assertIn("(sample)", self.page(f"/t/{ITEMS}"))
        self.post("/settings/samples/record", table=ITEMS, record=item, sample="no")
        self.assertEqual(self.status(ITEMS, item), "confirmed")
        self.assertEqual(self.post("/settings/samples/record", table="core__settings", record=1).status_code, 404)


class RemoveTests(SampleCase):
    def everything(self):
        return {name: [tuple(r) for r in self.conn.execute(
            f"SELECT id, review_status, deleted_at IS NULL FROM {name} ORDER BY id")] for name in self.registry}

    def household(self):
        clinic = self.store.create(PEOPLE, {"name": "Sample clinic", "phone": "555 0150"})
        self.real = self.store.create(PETS, {"name": "Example cat", "species": "cat", "vet": clinic})
        room = self.store.create(PLACES, {"name": "Sample room"})
        shelf = self.store.create(PLACES, {"name": "Sample shelf", "inside": room})
        item = self.store.create(ITEMS, {"name": "Sample beans", "quantity": 4, "place": shelf})
        self.store.create(MOVES, {"item": item, "reason": "used", "amount": 1, "happened_on": date.today().isoformat()})
        pet = self.store.create(PETS, {"name": "Sample dog", "species": "dog"})
        self.store.create("pets__weigh_ins", {"pet": pet, "weight": 8, "day": "2026-11-20"})
        return clinic, room

    def test_the_page_finds_them_marks_them_removes_them_all_and_puts_them_back(self):
        clinic, room = self.household()
        real_item = self.store.create(ITEMS, {"name": "Beans", "quantity": 2})
        page = self.page("/settings/samples")
        ticks = re.findall(r'name="record" value="([^"]+)"', page)
        self.assertEqual(len(ticks), 5)  # clinic, room, shelf, beans, dog: never the batch or the Stock out
        self.assertNotIn(" checked", page)
        self.assertEqual(self.post("/settings/samples/mark").status_code, 400)
        self.post("/settings/samples/mark", record=ticks)
        before = self.everything()
        look = self.page("/settings/samples/remove")
        self.assertIn("Example cat", look)  # its vet will be emptied, and it stays
        self.assertEqual(self.everything(), before)  # looking changes nothing
        self.assertEqual(self.post("/settings/samples/remove").status_code, 302)
        self.assertEqual(samples.listed(self.store), [])
        self.assertIsNone(self.store.get(PETS, self.real)["vet"])
        self.assertEqual(self.store.get(ITEMS, real_item)["quantity"], 2)
        self.assertTrue(list((self.data / "backups").glob("before-tidy-*")))
        self.post("/settings/samples/put-back")
        self.assertEqual(self.everything(), before)
        self.assertEqual(self.store.get(PETS, self.real)["vet"], clinic)
        self.assertNotIn("Put the samples back", self.page("/settings/samples"))

    def test_a_sample_something_real_still_needs_is_kept_and_named(self):
        _clinic, room = self.household()
        self.store.create(ITEMS, {"name": "Real torch", "quantity": 1, "place": room})
        samples.mark_many(self.store, [(i.name, r["id"]) for i, r in samples.by_name(self.store)])
        look = samples.look(self.store)
        self.assertEqual([r["name"] for _i, r, _why in look.kept], ["Sample room"])
        self.assertIn("still point at it", look.kept[0][2])
        self.assertIn("Sample room", self.page("/settings/samples/remove"))
        samples.remove(self.store)
        self.assertEqual([r["name"] for _i, rows in samples.listed(self.store) for r in rows], ["Sample room"])
        self.assertTrue(self.conn.execute(f"SELECT 1 FROM {ITEMS} WHERE name = 'Real torch' AND deleted_at IS NULL").fetchone())


class ConnectionTests(SampleCase):
    def setUp(self):
        super().setUp()
        self.helper, self.key = helpers.issue(self.conn, self.data, "Test AI", "suggest", ["stock", "people", "pets"])
        self.auth = {"Authorization": f"Bearer {self.key}"}

    def send(self, entries, key="a", **more):
        return self.client.post("/api/v1/proposals", base_url=BASE, headers=self.auth,
                                json={"request_key": key, "why": "To try it out", "entries": entries, **more})

    def accept(self):
        for r in self.conn.execute("SELECT id FROM core__proposals WHERE status = 'pending' ORDER BY id").fetchall():
            if self.conn.execute("SELECT status FROM core__proposals WHERE id = ?", (r[0],)).fetchone()[0] == "pending":
                proposals.accept(self.conn, self.registry, r[0])

    def test_a_send_of_samples_is_said_on_review_and_accepted_as_samples_and_told_when_read(self):
        sent = self.send([{"table": ITEMS, "values": {"name": "Invented rice", "quantity": 3}},
                          {"table": MOVES, "values": {"item": {"ref": 0}, "reason": "bought", "amount": 2,
                                                      "happened_on": "2026-11-20"}}], sample=True)
        self.assertEqual(sent.status_code, 201, sent.get_data(as_text=True))
        self.assertIn("data-sample-send", self.page("/review"))
        self.accept()
        self.assertEqual({self.status(t, r[0]) for t in (ITEMS, LOTS, MOVES)
                          for r in self.conn.execute(f"SELECT id FROM {t}").fetchall()}, {"sample"})
        real = self.store.create(ITEMS, {"name": "Rice"})
        found = self.client.get(f"/api/v1/tables/{ITEMS}/records", base_url=BASE, headers=self.auth).get_json()["records"]
        self.assertEqual([(r["id"] == real, r.get("sample")) for r in found], [(False, True), (True, None)])

    def test_a_sample_for_a_real_item_a_receipt_or_a_word_for_true_is_refused(self):
        item = self.store.create(ITEMS, {"name": "Rice"})
        move = {"table": MOVES, "values": {"item": item, "reason": "bought", "amount": 2, "happened_on": "2026-11-20"}}
        self.assertEqual(self.send([move], sample=True).status_code, 422)
        self.assertEqual(self.send([move], sample="yes").status_code, 400)
        self.assertEqual(self.send([move], sample=True, receipt_context={"purchase_date": "2026-11-20"}).status_code, 400)
        self.assertEqual(self.send([move], sample=False).status_code, 201)
        self.assertEqual(self.send([move]).status_code, 200)  # false is the same request as leaving it out

    def test_everything_one_send_added_before_can_be_marked_with_one_tick(self):
        self.send([{"table": ITEMS, "values": {"name": n, "quantity": 1}} for n in ("Rice", "Oats")])
        self.accept()
        self.assertIn("To try it out", self.page("/settings/samples"))
        batch = self.conn.execute("SELECT id FROM core__helper_batches").fetchone()[0]
        self.post("/settings/samples/mark", send=batch)
        self.assertEqual([len(rows) for _i, rows in samples.listed(self.store)], [2, 2])  # each with its first batch
        self.assertEqual(samples.sends(self.store), [])
