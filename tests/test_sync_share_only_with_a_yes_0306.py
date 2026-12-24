"""Tests for sharing only with a yes: every list starts not answered and stays on this computer until the household says yes (decision 0306)."""
import re
import shutil

from support import ROOT, TempDirTestCase
from dashboard.core import db, records, settings, startup, sync, sync_consent
from dashboard.core import sync_sharing as sharing
from dashboard.web.app import create_app

PORT = 5163
BASE = f"http://127.0.0.1:{PORT}"
PEOPLE, INFO, DOSES = "people__people", "people__important_info", "medicine_doses__doses"
ITEMS, PLACES, MOVES = "stock__items", "stock__places", "stock__movements"
CARS, SERVICES, ESTIMATES, READINGS = ("vehicles__vehicles", "vehicles__services", "vehicle_running__estimates",
                                       "vehicle_running__readings")
SECRET = "Invented brake quote words"


class EveryModuleTests(TempDirTestCase):
    """A fresh household with every shipped module: nothing is ready to go anywhere."""

    def setUp(self):
        super().setUp()
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, ROOT / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)

    def test_every_list_that_may_travel_starts_not_answered(self):
        now = sharing.current(self.conn, self.registry)
        travelling = [n for n, i in self.registry.items() if i.table.travels != "never"]
        self.assertGreater(len(travelling), 50)
        for name in travelling:
            self.assertEqual(now[name], sharing.ASK, name)
        for name, info in self.registry.items():
            if info.table.travels == "never":
                self.assertEqual(now[name], "local", name)  # its module keeps it here: Only on this computer
        self.assertEqual(sharing.unanswered(self.conn, self.registry), travelling)
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {sharing.TABLE}").fetchone()[0], 0)

    def test_no_detail_of_any_list_may_travel_and_private_details_start_kept_here(self):
        for name, info in self.registry.items():
            rules = sharing.rules(self.conn, info)
            for column in info.table.columns.values():
                self.assertFalse(rules.allows(column, {}), f"{name}.{column.name}")
                self.assertEqual(rules.status(column), 0, f"{name}.{column.name}")
        estimates = self.registry[ESTIMATES]
        for column in ("amount", "scope"):
            self.assertFalse(sharing.rules(self.conn, estimates).allows(estimates.table.columns[column], {}))

    def test_pairing_is_refused_and_the_first_copy_is_empty(self):
        blocks = sync.before_pairing(self.conn, self.registry)
        self.assertEqual(len(blocks), len(sharing.unanswered(self.conn, self.registry)))
        with self.assertRaises(sync_consent.ConsentError):
            sync_consent.record(self.conn, self.registry, "User 2's laptop", "User 1")
        copy = sync.snapshot(self.conn, self.registry)
        self.assertEqual((copy["records"], copy["pairs"], copy["reminder_moves"]), ([], [], []))


class ShareOnlyTestCase(TempDirTestCase):
    MODULES = ("people", "stock", "vehicles", "vehicle_running", "medicine_doses")

    def setUp(self):
        super().setUp()
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.start()
        settings.put(self.conn, "household.country", "Australia")

    def start(self):
        """Start the program (again), as a household opening it."""
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)

    def fill(self):
        """Invented records: a car with a service and an estimate, an item kept in a place, a person."""
        person = self.store.create(PEOPLE, {"name": "Rosa Garcia"})
        car = self.store.create(CARS, {"name": "Family car"})
        service = self.store.create(SERVICES, {"vehicle": car, "name": "Brakes"})
        self.store.create(ESTIMATES, {"service": service, "kind": "dealer", "provider": person,
                                      "quoted_on": "2026-12-01", "amount": "321.00", "scope": SECRET})
        place = self.store.create(PLACES, {"name": "Pantry"})
        self.store.create(ITEMS, {"name": "Kidney beans", "category": "pantry", "unit": "tins", "place": place})
        return car

    def lines(self, table=None):
        return [e for e in sync.changes(self.conn, limit=10_000) if table is None or e["table_name"] == table]

    def part(self, module):
        """A part's lists that "Share all of these" offers: not answered yet, and not a health list."""
        return [n for n in sharing.unanswered(self.conn, self.registry)
                if self.registry[n].module.name == module and not self.registry[n].table.health]

    def client(self):
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def post(self, client, path, data):
        return client.post(path, base_url=BASE, data=dict(data, _csrf=client.csrf))

    def page(self, client, path="/settings/sharing"):
        return client.get(path, base_url=BASE).get_data(as_text=True)


class NothingGoesUntilAnsweredTests(ShareOnlyTestCase):
    def test_records_of_unanswered_lists_write_no_change_line_and_are_not_in_the_copy(self):
        self.fill()
        self.assertEqual(self.lines(), [])
        self.assertEqual(sync.snapshot(self.conn, self.registry)["records"], [])

    def test_a_shared_list_links_into_an_unanswered_one_only_as_kept_here(self):
        sharing.apply(self.conn, self.registry, {SERVICES: "shared"})
        self.fill()
        line = self.lines(SERVICES)[0]
        self.assertEqual(line["patch"]["vehicle"], sync.KEPT_LINK)  # the car's list is not answered yet
        self.assertEqual(self.lines(CARS), [])
        copied = [r for r in sync.snapshot(self.conn, self.registry)["records"]]
        self.assertEqual({r["table"] for r in copied}, {SERVICES})
        self.assertEqual(copied[0]["values"]["vehicle"], sync.KEPT_LINK)

    def test_lines_waiting_from_before_are_cleaned_at_start(self):
        sharing.apply(self.conn, self.registry, {ITEMS: "shared", PLACES: "shared"})
        self.fill()
        self.assertTrue(self.lines(ITEMS))
        # as a household from before this decision, whose lists started Shared with nothing saved
        self.conn.execute(f"DELETE FROM {sharing.TABLE}")
        self.conn.commit()
        self.conn.close()
        self.start()
        self.assertEqual(self.lines(ITEMS), [])
        self.assertEqual(self.lines(PLACES), [])

    def test_pairing_is_refused_until_every_list_is_answered(self):
        blocks = sync.before_pairing(self.conn, self.registry)
        for name in sharing.unanswered(self.conn, self.registry):
            self.assertTrue(any(name in b for b in blocks), name)
        self.assertTrue(any(ITEMS in b and "nobody in the household has said yet" in b for b in blocks))
        self.assertTrue(any(DOSES in b and "Share them or keep them here?" in b for b in blocks))
        with self.assertRaises(sync_consent.ConsentError):
            sync_consent.record(self.conn, self.registry, "User 2's laptop", "User 1")
        rest = sharing.unanswered(self.conn, self.registry)
        sharing.apply(self.conn, self.registry, {n: "local" for n in rest[1:]})
        self.assertEqual(len(sync.before_pairing(self.conn, self.registry)), 1)  # one left is still one too many
        sharing.apply(self.conn, self.registry, {rest[0]: "shared"})
        self.assertEqual(sync.before_pairing(self.conn, self.registry), [])
        consent = sync_consent.record(self.conn, self.registry, "User 2's laptop", "User 1")
        self.assertEqual(consent["rules"][rest[0]], "shared")


class SavedChoicesTests(ShareOnlyTestCase):
    def test_a_saved_shared_choice_survives_and_is_not_asked_again(self):
        now = "2026-12-01T00:00:00+00:00"
        self.conn.execute(f"INSERT INTO {sharing.TABLE} (table_name, column_name, choice, updated_at) VALUES "
                          f"(?, '', 'shared', ?), (?, '', 'shared_not_private', ?)", (ITEMS, now, ESTIMATES, now))
        self.conn.commit()
        self.conn.close()
        self.start()
        found = sharing.current(self.conn, self.registry)
        self.assertEqual((found[ITEMS], found[ESTIMATES]), ("shared", "shared_not_private"))
        self.assertNotIn(ITEMS, sharing.unanswered(self.conn, self.registry))

    def test_an_answer_of_shared_is_saved_so_it_outlives_a_new_usual(self):
        sharing.apply(self.conn, self.registry, {ITEMS: "shared"})
        row = self.conn.execute(f"SELECT choice FROM {sharing.TABLE} WHERE table_name = ? AND column_name = ''",
                                (ITEMS,)).fetchone()
        self.assertEqual(row[0], "shared")


class PrivateDetailsTests(ShareOnlyTestCase):
    def test_share_all_keeps_private_details_here_and_only_share_them_with_a_yes_sends_them(self):
        client = self.client()
        found = self.post(client, "/settings/sharing/share-all", {"part": "vehicle_running",
                                                                  "list": self.part("vehicle_running")})
        self.assertEqual(found.status_code, 200)  # a list with private details asks first
        self.assertIn("Start sharing these private things?", found.get_data(as_text=True))
        self.assertIn("Shared, but not the amount", found.get_data(as_text=True))
        form = {k: v for k, v in re.findall(r'name="((?:want|was):[^"]+)" value="([^"]*)"', found.get_data(as_text=True))}
        self.assertEqual(self.post(client, "/settings/sharing/confirm", dict(form, confirm="yes")).status_code, 303)
        self.assertEqual(sharing.current(self.conn, self.registry)[ESTIMATES], "shared_not_private")
        sharing.apply(self.conn, self.registry, {CARS: "shared", SERVICES: "shared", PEOPLE: "shared"})
        self.fill()
        line = self.lines(ESTIMATES)[0]
        self.assertNotIn("amount", line["patch"])
        self.assertNotIn("scope", line["patch"])
        self.assertIn("amount", line["withheld"])
        self.assertNotIn(SECRET, str(sync.snapshot(self.conn, self.registry)))
        # "Share them" on that list is the yes to its private details, after naming them
        answer = self.post(client, "/settings/sharing/answer", {"answer": f"{ESTIMATES}:shared"})
        self.assertEqual(answer.status_code, 409)  # already answered: the radio buttons change it, with a yes
        sharing.apply(self.conn, self.registry, {ESTIMATES: "shared"})
        self.assertIn(SECRET, str(sync.snapshot(self.conn, self.registry)))


class ShareAllTests(ShareOnlyTestCase):
    def test_share_all_of_these_answers_only_the_lists_it_named(self):
        client = self.client()
        stock = self.part("stock")
        self.assertIn(ITEMS, stock)
        found = self.post(client, "/settings/sharing/share-all", {"part": "stock", "list": stock})
        if found.status_code == 200:  # Stock in and out has private details, so it asks first
            form = dict(re.findall(r'name="((?:want|was):[^"]+)" value="([^"]*)"', found.get_data(as_text=True)))
            self.assertEqual(set(k[5:] for k in form if k.startswith("want:")), set(stock))
            found = self.post(client, "/settings/sharing/confirm", dict(form, confirm="yes"))
        self.assertEqual(found.status_code, 303)
        now = sharing.current(self.conn, self.registry)
        for name in stock:
            self.assertIn(now[name], ("shared", "shared_not_private"), name)
        self.assertEqual(now[MOVES], "shared_not_private")  # its private details stay here
        for name, info in self.registry.items():
            if info.module.name != "stock" and info.table.travels != "never":
                self.assertEqual(now[name], sharing.ASK, name)  # another part's lists, and health lists, untouched
        entry = sharing.history(self.conn)[0]
        self.assertEqual(set(entry["after"]), set(stock))
        sharing.undo(self.conn, self.registry, entry["id"])
        now = sharing.current(self.conn, self.registry)
        self.assertTrue(all(now[n] == sharing.ASK for n in stock))

    def test_share_all_refuses_a_list_the_page_did_not_offer(self):
        client = self.client()
        for extra in (DOSES, PEOPLE, "nothing__here"):  # a health list, another part's list, an unknown one
            found = self.post(client, "/settings/sharing/share-all", {"part": "stock", "list": self.part("stock") + [extra]})
            self.assertEqual(found.status_code, 409, extra)
        found = self.post(client, "/settings/sharing/share-all", {"part": "stock", "list": self.part("stock")[1:]})
        self.assertEqual(found.status_code, 409)  # the page showed more than was sent: changed while open
        self.assertEqual(sharing.history(self.conn), [])
        sharing.apply(self.conn, self.registry, {ITEMS: "local"})
        found = self.post(client, "/settings/sharing/share-all", {"part": "stock", "list": [ITEMS]})
        self.assertEqual(found.status_code, 409)  # answered meanwhile: never overwritten
        self.assertEqual(sharing.current(self.conn, self.registry)[ITEMS], "local")

    def test_the_page_groups_unanswered_lists_by_part_with_nothing_ticked(self):
        client = self.client()
        text = self.page(client)
        self.assertIn("Not answered yet", text)
        card = text[text.index("data-sharing-questions"):text.index("</div>", text.index("data-sharing-questions"))]
        self.assertNotIn("checked", card)
        self.assertIn('name="part" value="stock"', text)
        self.assertIn("Share all of these", text)
        forms = re.findall(r'<form[^>]*share-all.*?</form>', text, re.S)
        self.assertTrue(forms)
        for form in forms:
            self.assertNotIn(f'value="{DOSES}"', form)  # a health list is answered on its own
            self.assertNotIn(f'value="{INFO}"', form)
        self.assertIn("Share, but not the amount", text)  # a per-list answer for Service estimates
        settings_page = self.page(client, "/settings/home")
        self.assertIn("not been answered yet", settings_page)

    def test_a_per_list_answer_saves_just_that_list(self):
        client = self.client()
        found = self.post(client, "/settings/sharing/answer", {"answer": f"{ITEMS}:shared"})
        self.assertEqual(found.status_code, 303)
        now = sharing.current(self.conn, self.registry)
        self.assertEqual(now[ITEMS], "shared")
        self.assertEqual(now[PLACES], sharing.ASK)
        found = self.post(client, "/settings/sharing/answer", {"answer": f"{PLACES}:local"})
        self.assertEqual(sharing.current(self.conn, self.registry)[PLACES], "local")
