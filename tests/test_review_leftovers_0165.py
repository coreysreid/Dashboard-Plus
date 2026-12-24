"""Decision 0165: the review's smaller leftovers: whole repeats, health words kept out of routines, a kit's place that agrees with where it is kept, weights in kg or lb, Things to do's newer actions and Change unit at 320px."""
import html
import re
import shutil
from datetime import date, timedelta
from pathlib import Path

from support import ROOT, TempDirTestCase, freeze_today, pets_before_0385
from dashboard.core import bars_compare as compare, db, modules, records, settings, startup
from dashboard.web.app import create_app
from dashboard.web.bar_compare_pages import _missing
from test_bring_in_history import BringInTestCase
from test_compare_food_weight_0151 import CompareTestCase, week_of
import browser_check

PORT = 5165
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 11, 19)
JOBS, ROUTINES = "home_care__jobs", "routines__routines"
KITS, CHECKS, PLACES = "medical__kits", "medical__kit_checks", "stock__places"
PETS, TREATMENTS, GIVEN, WEIGHS = "pets__pets", "pets__treatments", "pets__given", "pets__weigh_ins"


def plain(page: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())


class LeftoversTestCase(TempDirTestCase):
    MODULES = ("people", "stock", "home_layout", "home_care", "routines", "medical", "pets")
    COUNTRY = "Australia"

    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "household.country", self.COUNTRY)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)

    def client(self):
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        app.config["TODAY"] = lambda: TODAY
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def post(self, client, path, **data):
        return client.post(path, base_url=BASE, data=dict(data, _csrf=client.csrf))

    def page(self, client, path):
        response = client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, 200, path)
        return response.get_data(as_text=True)


# ----- 1. Home care: a repeat is a number and its unit, or neither ----------------------------------------------
class WholeRepeats(LeftoversTestCase):
    def problems(self, table, values, record_id=None):
        with self.assertRaises(records.ValidationError) as caught:
            if record_id is None:
                self.store.create(table, values)
            else:
                self.store.update(table, record_id, values)
        return caught.exception.problems

    def test_half_a_repeat_is_refused_in_plain_words_and_both_or_neither_save(self):
        job = {"name": "Invented gutter clean", "kind": "gutters"}
        self.assertEqual(self.problems(JOBS, dict(job, repeat_count=3)),
                         {"repeat_unit": "is needed with Repeat every. Fill in both, or leave both blank."})
        self.assertEqual(self.problems(JOBS, dict(job, repeat_unit="months")),
                         {"repeat_count": "is needed with Weeks, months or years. Fill in both, or leave both blank."})
        self.store.create(JOBS, dict(job, repeat_count=3, repeat_unit="months"))
        self.store.create(JOBS, job)
        # Routines have the same pair, declared the same way.
        self.assertIn("repeat_unit", self.problems(ROUTINES, {"name": "Invented bins", "repeat_count": 1}))
        # The household's own form says it beside the field, and saves nothing.
        client = self.client()
        reply = self.post(client, f"/t/{JOBS}/new", name="Invented hot water service", kind="water_heater",
                          repeat_count="2")
        self.assertEqual(reply.status_code, 422)
        self.assertIn("is needed with Repeat every. Fill in both, or leave both blank.", plain(reply.get_data(as_text=True)))
        self.assertEqual(self.store.count(JOBS), 2)

    def test_an_older_half_filled_job_stays_editable_and_asks_only_when_its_repeat_changes(self):
        self.conn.execute(f"INSERT INTO {JOBS} (name, kind, repeat_count, next_due, created_at, updated_at) "
                          f"VALUES ('Invented old boiler check', 'other', 3, '2026-12-01', '', '')")
        self.conn.commit()
        job = self.conn.execute(f"SELECT id FROM {JOBS}").fetchone()[0]
        self.store.update(JOBS, job, {"notes": "Invented: the blue valve"})  # nothing about the repeat changed
        self.assertEqual(self.store.get(JOBS, job)["repeat_count"], 3)  # kept as it was, no unit guessed
        self.assertIn("repeat_unit", self.problems(JOBS, {"repeat_count": 4}, job))
        self.store.update(JOBS, job, {"repeat_count": None})  # clearing it is fine
        self.store.update(JOBS, job, {"repeat_count": 6, "repeat_unit": "months"})

    def test_a_pair_must_name_another_optional_column_of_the_same_table(self):
        folder = self.tmp / "bad"
        shutil.copytree(ROOT / "modules" / "home_care", folder / "home_care")
        tables = folder / "home_care" / "tables.toml"
        text = tables.read_text(encoding="utf-8").replace('goes_with = "repeat_unit"', 'goes_with = "name"')
        tables.write_text(text, encoding="utf-8")
        found, failures = modules.discover(folder)
        self.assertIn("goes_with must name one other optional column of this table", " ".join(failures["home_care"]))


# ----- 2. Routines: health words belong where their sharing choices protect them ---------------------------------
class RoutineHealthWords(LeftoversTestCase):
    def test_the_form_says_where_health_details_belong_and_never_blocks_saving(self):
        client = self.client()
        form = plain(self.page(client, f"/t/{ROUTINES}/new"))
        self.assertIn("Routines show in lists, calendars, exports and to connections you allow, so use general words for "
                      "a health task, like Morning tablets.", form)
        self.assertIn("Keep medicines and health details in People's Important details, where their sharing choice "
                      "protects them.", form)
        self.assertIn("Keep health details in People's Important details instead", form)
        reply = self.post(client, f"/t/{ROUTINES}/new", name="Give Example Person an invented treatment",
                          notes="Invented health note")
        self.assertEqual(reply.status_code, 302)  # a gentle word on the form, never a block
        self.assertEqual(self.store.count(ROUTINES), 1)


# ----- 3. Medical: where a kit is kept agrees with its place --------------------------------------------------
class KitPlaceAgrees(LeftoversTestCase):
    def setUp(self):
        super().setUp()
        self.car = self.store.create(PLACES, {"name": "Invented car", "floor": "off"})
        self.boot = self.store.create(PLACES, {"name": "Invented boot", "inside": self.car})
        self.hall = self.store.create(PLACES, {"name": "Invented hall", "floor": "street"})
        self.shed = self.store.create(PLACES, {"name": "Invented shed"})  # no floor chosen: says nothing

    def save(self, client, path="/t/medical__kits/new", **values):
        return self.post(client, path, **dict({"name": "Invented kit"}, **values))

    def test_an_at_home_kit_in_a_place_off_the_home_sketch_asks_first_then_saves_as_entered(self):
        client = self.client()
        held = self.save(client, kept="home", place=str(self.boot))  # read from the car it is inside
        text = held.get_data(as_text=True)
        self.assertEqual(held.status_code, 200)
        self.assertIn("This place is marked Leave off the sketch, like a car or somewhere away from home. Is this kit "
                      "really kept at home?", plain(text))
        self.assertEqual(self.store.count(KITS), 0)  # nothing saved until the household answers
        token = re.search(r'name="_confirm" value="(home_place-[^"]+)"', text).group(1)
        self.assertEqual(self.save(client, kept="home", place=str(self.boot), _confirm=token).status_code, 302)
        kit = self.conn.execute(f"SELECT id, kept FROM {KITS}").fetchone()
        self.assertEqual(kit["kept"], "home")  # the household's answer stands, and answers the at-home question
        # Editing its notes later does not ask again; changing its place does.
        again = self.save(client, f"/t/{KITS}/{kit['id']}", kept="home", place=str(self.boot), notes="Invented")
        self.assertEqual(again.status_code, 302)
        moved = self.save(client, f"/t/{KITS}/{kit['id']}", kept="home", place=str(self.car))
        self.assertEqual(moved.status_code, 200)

    def test_a_vehicle_kit_in_a_room_of_the_home_asks_and_matching_or_unknown_places_do_not(self):
        client = self.client()
        held = self.save(client, kept="vehicle", place=str(self.hall))
        self.assertEqual(held.status_code, 200)
        self.assertIn("This place is a room on your home's way-out sketch. Is this kit really kept in a vehicle or "
                      "somewhere else?", plain(held.get_data(as_text=True)))
        for kept, place in (("vehicle", self.boot), ("home", self.hall), ("home", self.shed), ("elsewhere", self.shed)):
            self.assertEqual(self.save(client, kept=kept, place=str(place)).status_code, 302, (kept, place))
        self.assertEqual(self.store.count(KITS), 4)

    def test_a_linked_check_must_read_a_choice_of_the_linked_list(self):
        folder = self.tmp / "bad"
        for name in ("people", "stock", "medical"):
            shutil.copytree(ROOT / "modules" / name, folder / name)
        tables = folder / "medical" / "tables.toml"
        tables.write_text(tables.read_text(encoding="utf-8").replace('reads = "floor"', 'reads = "name"', 1),
                          encoding="utf-8")
        report = startup.prepare(self.tmp / "bad_data", folder)
        self.assertIn("'reads' must name a choice column of the linked list",
                      " ".join(report.module_problems.get("medical", [])))


# ----- 4. Pets: weights in kg or lb, each keeping its own unit ------------------------------------------------
class WeightUnits(LeftoversTestCase):
    COUNTRY = "United States"

    def setUp(self):
        super().setUp()
        self.rex = self.store.create(PETS, {"name": "Rex", "species": "dog"})

    def test_a_household_form_starts_in_its_own_unit_and_a_weight_sent_with_none_is_kg(self):
        self.assertEqual(settings.household_choice(self.conn, "weight_unit"), "lb")
        form = self.page(self.client(), f"/t/{WEIGHS}/new")
        self.assertRegex(form, r'<option value="lb"[^>]*selected')
        settings.put(self.conn, "household.weight_unit", "kg")  # Settings can choose otherwise
        self.assertRegex(self.page(self.client(), f"/t/{WEIGHS}/new"), r'<option value="kg"[^>]*selected')
        sent = self.store.create(WEIGHS, {"pet": self.rex, "day": "2026-11-01", "weight": 21.3})
        self.assertEqual(self.store.get(WEIGHS, sent)["unit"], "kg")  # as every weight was before

    def test_the_chart_draws_one_unit_and_never_converts(self):
        for day, weight, unit in (("2026-09-01", 21.0, "kg"), ("2026-10-01", 21.4, "kg"), ("2026-11-01", 47.5, "lb")):
            self.store.create(WEIGHS, {"pet": self.rex, "day": day, "weight": weight, "unit": unit})
        page = plain(self.page(self.client(), f"/charts/{WEIGHS}?subject={self.rex}&range=all"))
        self.assertIn("Not drawn: recorded in kg, not lb", page)
        self.assertIn("and 2 in another unit that is not drawn", page)
        self.assertNotIn("26.1", page)  # 47.5 lb less 21.4 kg: never worked out

    def test_settings_asks_for_the_usual_unit(self):
        client = self.client()
        page = self.page(client, "/settings/home")
        self.assertIn("Pet scales usually show", page)
        self.assertIn("Each weigh-in keeps the unit it was saved in; nothing is converted.", page)


def _without_notes(text):
    """The pets module's files as they were before notes on charts (0214)."""
    for head in ("[tables.chart_notes.timeline]", "[tables.chart_notes]"):
        if head in text:
            start = text.index(head)
            end = text.find("\n[", start + 1)
            text = text[:start] + (text[end + 1:] if end != -1 else "")
    return text


class OlderWeighInsSayKg(TempDirTestCase):
    def test_weigh_ins_saved_before_the_unit_existed_are_kg(self):
        freeze_today(self, TODAY)
        folder = self.tmp / "modules"
        for name in ("people", "pets"):
            shutil.copytree(ROOT / "modules" / name, folder / name)
        pets = folder / "pets"
        pets_before_0385(pets)  # nor a plan kept apart from its doses
        (pets / "migrations" / "0002_weight_unit_kept.sql").unlink()
        (pets / "migrations" / "0003_tell_me_if_the_weight_crosses.sql").unlink()  # the older module had neither (0183)
        (pets / "migrations" / "0004_notes_on_charts.sql").unlink()  # nor notes on charts (0214)
        (pets / "migrations" / "0005_leave_days_out.sql").unlink()  # nor leaving their days out (0218)
        (pets / "migrations" / "0006_target_weight_with_percent.sql").unlink()  # nor a target weight (0325)
        text = _without_notes((pets / "tables.toml").read_text(encoding="utf-8"))
        mark = text.index('# "Tell me if the weight goes below')
        text = text[:mark] + text[text.index("[tables.pets.watch]"):]
        start = text.index("# Each weigh-in keeps the unit")
        text = text[:start] + text[text.index("columns.notes", start):]
        text = text.replace('columns.weight = { type = "decimal", required = true, min = 0 }',
                            'columns.weight = { type = "decimal", required = true, min = 0, unit = "kg" }')
        text = text.replace('per = "pet", unit = "unit", what', 'per = "pet", what').replace(
            'words = "{weight} {unit}"', 'words = "{weight}"').replace('change_unit = "unit"\n', "")
        (pets / "tables.toml").write_text(text, encoding="utf-8")
        labels = _without_notes((pets / "labels.toml").read_text(encoding="utf-8")).replace('"weight", "unit", "notes"',
                                                                            '"weight", "notes"')
        labels = labels.replace(', "weight_below", "weight_above", "weight_target", "weight_percent", "weight_watch_unit"', "")
        labels = "\n".join(line for line in labels.splitlines() if not line.startswith(
            ('columns.unit = { label = "Unit"', "columns.weight_below", "columns.weight_above", "columns.weight_target", "columns.weight_percent", "columns.weight_watch_unit")))
        (pets / "labels.toml").write_text(labels + "\n", encoding="utf-8")
        data = self.tmp / "data"
        report = startup.prepare(data, folder)
        self.assertEqual(report.module_problems, {})
        conn = db.connect(data / "dashboard.db")
        store = records.Records(conn, records.build_registry(report.loaded))
        rex = store.create(PETS, {"name": "Rex", "species": "dog"})
        store.create(WEIGHS, {"pet": rex, "day": "2026-10-01", "weight": 21.3})
        conn.close()
        shutil.rmtree(pets)
        shutil.copytree(ROOT / "modules" / "pets", pets)
        report = startup.prepare(data, folder)
        self.assertEqual(report.module_problems, {})
        conn = db.connect(data / "dashboard.db")
        self.addCleanup(conn.close)
        self.assertEqual([tuple(r) for r in conn.execute(f"SELECT weight, unit FROM {WEIGHS}")], [(21.3, "kg")])


class CompareKeepsOneWeightUnit(CompareTestCase):
    def test_weigh_ins_in_another_unit_are_listed_counted_and_left_out(self):
        self.enough()
        self.weigh(week_of(0) + timedelta(days=1), 46.9, unit="lb")  # the latest, in pounds
        found = self.build()
        self.assertEqual(found.weight_unit, "lb")
        self.assertEqual(found.weight_left_out, {"kg": 7})
        self.assertEqual([r["_value"] for r in found.readings], [compare.Decimal("46.9")])
        self.assertFalse(found.gate.met)  # one weigh-in in lb is not enough; the kg ones are never converted
        said = " ".join(_missing(found))
        self.assertIn("Only weigh-ins in lb, the unit of the latest one, are compared. 7 in kg are left out; nothing "
                      "is converted.", said)
        page = plain(self.page(f"/compare/pet_feeding__servings/weight?subject={self.rex}", self.client()))
        self.assertIn("kg on", page)
        self.assertIn("(another unit, not compared)", page)

    def test_one_unit_throughout_compares_as_before(self):
        self.enough()
        found = self.build()
        self.assertTrue(found.gate.met)
        self.assertEqual((found.weight_unit, found.weight_left_out), ("kg", {}))


class BringInWeightUnits(BringInTestCase):
    def test_a_weight_may_say_kg_or_lb_and_one_with_none_shows_the_usual_unit(self):
        settings.put(self.conn, "household.weight_unit", "lb")
        text = "Pet,Date,Weight\nBiscuit,20/01/26,21.3 kg\nBiscuit,21/01/26,47 lb\nBiscuit,22/01/26,46.8\n" \
               "Biscuit,23/01/26,3 stone\n"
        _reply, page = self.check("pets__weigh_ins", text)
        said = plain(page)
        self.assertIn("“stone” is not one of this list's units (kg, lb). Nothing is converted", said)
        self.assertIn("3 weigh-ins to bring in", said)
        self.assertIn("Unit", said)  # the unit of every row is shown before anything is added
        self.add("pets__weigh_ins", page)
        rows = [tuple(r) for r in self.conn.execute("SELECT day, weight, unit FROM pets__weigh_ins ORDER BY day")]
        self.assertEqual(rows, [("2026-01-20", 21.3, "kg"), ("2026-01-21", 47.0, "lb"), ("2026-01-22", 46.8, "lb")])

    def test_this_unit_list_is_the_one_the_class_relies_on(self):
        self.assertIn("lb", [c.key for c in self.registry["pets__weigh_ins"].table.columns["unit"].choices])


# ----- 5. Things to do offers Record a check and Record it given from their rows ------------------------------
class ThingsToDoOffersNewerActions(LeftoversTestCase):
    def form_fields(self, page):
        return dict(re.findall(r'name="(operation|revision)" value="([^"]*)"', page))

    def test_record_a_check_and_record_it_given_from_things_to_do(self):
        kit = self.store.create(KITS, {"name": "Invented hall kit", "kept": "home", "next_check": "2026-11-18"})
        rex = self.store.create(PETS, {"name": "Rex", "species": "dog"})
        drops = self.store.create(TREATMENTS, {"pet": rex, "name": "Invented flea drops", "next_due": "2026-11-17"})
        client = self.client()
        todo = self.page(client, "/to-do")
        self.assertIn(f'href="/t/{KITS}/{kit}/do/check?back=/to-do"', todo)
        self.assertIn(f'href="/t/{TREATMENTS}/{drops}/do/given?back=/to-do"', todo)
        for table, record, key, answers, done in (
                (KITS, kit, "check", {"checked_on": "19/11/26"}, "Check recorded for"),
                (TREATMENTS, drops, "given", {"given_on": "19/11/26"}, "Recorded as given on")):
            form = self.page(client, f"/t/{table}/{record}/do/{key}?back=/to-do")
            self.assertIn('name="back" value="/to-do"', form)
            sent = dict(answers, next_choice="date", next_date="19/05/27", back="/to-do", **self.form_fields(form))
            reply = self.post(client, f"/t/{table}/{record}/do/{key}", **sent)
            self.assertEqual(reply.status_code, 302, plain(reply.get_data(as_text=True))[-400:])
            location = reply.headers["Location"]
            self.assertTrue(location.startswith(f"/to-do?table={table}&record={record}&op="), location)
            after = plain(self.page(client, location))
            self.assertIn(done, after)
            self.assertIn("Undo", after)
        self.assertEqual(self.store.count(CHECKS), 1)
        self.assertEqual(self.store.count(GIVEN), 1)
        self.assertEqual(self.store.get(KITS, kit)["next_check"], "2027-05-19")
        self.assertEqual(self.store.get(TREATMENTS, drops)["next_due"], "2027-05-19")
        self.assertNotIn(f"/t/{KITS}/{kit}/do/check", self.page(client, "/to-do"))


# ----- 6. Change unit is in the 320px sweep -------------------------------------------------------------------
class ChangeUnitAtPhoneWidth(TempDirTestCase):
    def test_the_sweep_names_change_unit_for_an_item_that_holds_some(self):
        import load_example
        data = self.tmp / "data"
        load_example.load("taylor", data)
        pages = browser_check.phone_pages(data)
        from dashboard.web.help_page import TOPICS
        self.assertEqual(len(pages), 18 + len(TOPICS))  # The Settings tiles and the household form (0389), My own conversions and Show all (0383), and What I share and Shared with me (0378), and Who sees each list, one list there and Groups (0375), the Help index with every Help page (decision 0189), and Scatter plot (0339)
        self.assertRegex(pages[0], r"^/t/stock__items/\d+/unit$")
        self.assertEqual(pages[1], "/receipt")  # Bring in a receipt at 320px too (decision 0170)
        self.assertEqual(pages[2:4], ["/settings/backups",  # and the backup list with a preview (decision 0186)
                                      f"/settings/backups/data/daily-{date.today().isoformat()}.db"])
        self.assertEqual(pages[4], "/to-do/seasonal")  # and the seasonal checklists (decision 0188)
        helps = ["/help"] + [f"/help/{t.slug}" for t in TOPICS]
        self.assertEqual(pages[5:8], ["/settings/lists", "/settings/lists/stock__items", "/settings/groups"])  # 0375
        self.assertEqual(pages[8:10], ["/settings/shares", "/shared-with-me"])  # 0378
        self.assertEqual(pages[10:12], ["/settings/conversions", "/settings/sharing?all=1"])  # 0383
        self.assertEqual(pages[12:12 + len(helps)], helps)
        self.assertTrue(pages[12 + len(helps)].startswith("/analysis/scatter-plot"))  # Scatter plot (decision 0339)
        self.assertEqual(pages[-2:], ["/settings", "/settings/home"])  # the Settings tiles (decision 0389)
        self.assertRegex(pages[-4], r"^/t/stock__items/\d+$")  # an item with a late order on it (decision 0324)
        self.assertRegex(pages[-3], r"^/t/stock__orders/\d+/received$")
        driver = (ROOT / "tools" / "browser_check.js").read_text(encoding="utf-8")
        self.assertIn("plan.widthPages", driver)
        self.assertIn("The 320px sweep should have opened", driver)
        source = Path(browser_check.__file__).read_text(encoding="utf-8")
        self.assertEqual(source.count("widthPages"), 4)  # Australia, the United States, the United Kingdom and the Nguyens (decision 0332)
        # The sweep's page limit leaves room for as many other pages as before the named ones grew (0194, 0195).
        limits = [int(n) for n in re.findall(r'widths"?[=:] ?(\d+)', source)]
        self.assertEqual(len(limits), 4)
        for limit in limits:
            self.assertGreaterEqual(limit - len(pages), 55)
