"""Tests for layered country packs (decision 0363): state and council layers as plain data files, shown only after the household picks, the pick kept on this computer only, with invented places and numbers."""
import shutil
from datetime import date

from support import ROOT, TempDirTestCase, freeze_today
from dashboard.core import country_packs, db, pack_layers, records, settings, startup
from dashboard.web.app import create_app
from test_sheets_country_packs_0193 import PACKS

PORT = 5363
BASE = f"http://127.0.0.1:{PORT}"
TODAY = date(2026, 12, 23)
SRC = ROOT / "src" / "dashboard"
NATIONAL = '''schema = 1
country = "Exampleland"
review_by = "2027-02-16"
local_question = "Have you checked your local emergency authority's advice for your address and current conditions?"
local_source = { url = "https://www.example.com/local", checked = "2026-11-16" }
reuse = "Links and short summaries in our own words only."

[[number]]
number = "100"
service = "Emergency services"
source = { url = "https://www.example.com/national-number", checked = "2026-11-16" }
'''
# Invented places only: two states and three councils, none real.
STATE = '''schema = 1
country = "Exampleland"
layer = "state"
area = "{area}"
review_by = "2027-02-16"
reuse = "Links and short summaries in our own words only."

[[number]]
number = "{number}"
service = "{area} state helpline"
source = {{ url = "https://www.example.com/{slug}", checked = "2026-11-20" }}
'''
COUNCIL = '''schema = 1
country = "Exampleland"
layer = "council"
area = "{area}"
within = "{within}"
review_by = "2027-02-16"
reuse = "Links and short summaries in our own words only."

[[body]]
name = "{area} duty office"
about = "The council's own page for emergencies."
source = {{ url = "https://www.example.com/{slug}", checked = "2026-11-21" }}
'''


def make_folder(root):
    folder = root / "packs"
    (folder / "states").mkdir(parents=True)
    (folder / "councils").mkdir()
    (folder / "exampleland.toml").write_text(NATIONAL, encoding="utf-8")
    for area, number in (("Northvale", "133"), ("Southmere", "144")):
        (folder / "states" / f"{area.lower()}.toml").write_text(
            STATE.format(area=area, number=number, slug=area.lower()), encoding="utf-8")
    for area, within in (("Riverton Council", "Northvale"), ("Hillford Council", "Northvale"),
                         ("Marsh End Council", "Southmere")):
        slug = area.split()[0].lower()
        (folder / "councils" / f"{slug}.toml").write_text(
            COUNCIL.format(area=area, within=within, slug=slug), encoding="utf-8")
    return folder


class DataTests(TempDirTestCase):
    def test_layers_load_and_the_lists_come_from_them(self):
        folder = make_folder(self.tmp)
        layers, problems = pack_layers.load_all(folder)
        self.assertEqual(problems, ())
        self.assertEqual(len(layers), 5)
        self.assertEqual(pack_layers.states("Exampleland", folder), ["Northvale", "Southmere"])
        self.assertEqual(pack_layers.councils("Exampleland", "Northvale", folder),
                         [("Northvale", "Hillford Council"), ("Northvale", "Riverton Council")])
        self.assertEqual(pack_layers.states("Elsewhere", folder), [])

    def test_nothing_shows_until_a_pick_and_a_council_needs_its_state(self):
        folder = make_folder(self.tmp)
        self.assertEqual(pack_layers.layers_for("Exampleland", "", "", folder), [])
        self.assertEqual(pack_layers.layers_for("Exampleland", "", "Riverton Council", folder), [])
        both = pack_layers.layers_for("Exampleland", "Northvale", "Riverton Council", folder)
        self.assertEqual([(l.kind, l.area) for l in both], [("state", "Northvale"), ("council", "Riverton Council")])
        wrong = pack_layers.layers_for("Exampleland", "Southmere", "Riverton Council", folder)
        self.assertEqual([l.area for l in wrong], ["Southmere"])
        self.assertEqual(pack_layers.layers_for("Exampleland", "Northvale", "Riverton Council", folder)[0].checked,
                         "2026-11-20")

    def test_a_broken_layer_is_left_out_whole_and_a_missing_folder_is_fine(self):
        folder = make_folder(self.tmp)
        good = (folder / "states" / "northvale.toml").read_text(encoding="utf-8")
        (folder / "states" / "a.toml").write_text(good.replace('"https://www.example.com/northvale"', '"http://x"')
                                                  .replace("Northvale", "Westby"), encoding="utf-8")
        (folder / "states" / "b.toml").write_text(good.replace('layer = "state"', 'layer = "council"')
                                                  .replace("Northvale", "Eastby"), encoding="utf-8")
        (folder / "councils" / "c.toml").write_text(
            COUNCIL.format(area="Lone Council", within="Northvale", slug="lone").replace('within = "Northvale"\n', ""),
            encoding="utf-8")
        (folder / "councils" / "d.toml").write_text((folder / "councils" / "riverton.toml").read_text(encoding="utf-8"),
                                                    encoding="utf-8")
        layers, problems = pack_layers.load_all(folder)
        self.assertEqual(len(layers), 5)
        self.assertEqual(len(problems), 5, problems)
        self.assertEqual(pack_layers.load_all(self.tmp / "nowhere"), ((), ()))

    def test_the_shipped_folder_has_no_layer_without_an_official_source(self):
        layers, problems = pack_layers.load_all()
        self.assertEqual(problems, ())
        for layer in layers:
            self.assertTrue(layer.sources(), layer.area)
            for source in layer.sources():
                self.assertTrue(source.url.startswith("https://"))
        self.assertEqual(sorted(p.name for p in PACKS.glob("*.toml")),
                         ["australia.toml", "new_zealand.toml", "united_kingdom.toml", "united_states.toml"])


class PageTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        freeze_today(self, TODAY)
        shutil.copytree(ROOT / "modules" / "people", self.tmp / "modules" / "people")
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        settings.put(self.conn, "household.country", "Exampleland")
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        app.config["TODAY"] = lambda: TODAY
        app.config["PACK_FOLDER"] = make_folder(self.tmp)
        self.app = app
        self.client = app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def page(self, path="/country-pack"):
        reply = self.client.get(path, base_url=BASE)
        self.assertEqual(reply.status_code, 200)
        return reply.get_data(as_text=True).replace("&#39;", "'")

    def pick(self, **form):
        return self.client.post("/country-pack/area", data={"_csrf": self.app.config["CSRF_TOKEN"], **form},
                                base_url=BASE)

    def test_only_the_national_layer_shows_until_a_household_picks(self):
        page = self.page()
        self.assertIn("<strong>100</strong> Emergency services.", page)
        self.assertNotIn("data-pack-layer", page)
        self.assertNotIn("Northvale state helpline", page)
        self.assertIn("Your state and council (optional)", page)
        self.assertIn("kept on this computer only", page)

    def test_picking_a_state_and_council_adds_their_layers_with_sources(self):
        reply = self.pick(state="Northvale", council="Northvale|Riverton Council")
        self.assertEqual(reply.status_code, 303)
        page = self.page(reply.headers["Location"])
        self.assertIn("Saved on this computer.", page)
        self.assertIn('data-pack-layer="state"', page)
        self.assertIn('data-pack-layer="council"', page)
        self.assertIn("<strong>133</strong> Northvale state helpline.", page)
        self.assertIn("Riverton Council duty office", page)
        self.assertIn('href="https://www.example.com/riverton"', page)
        self.assertIn("checked 20/11/26", page)
        self.assertNotIn("Southmere state helpline", page)
        self.assertLess(page.index("<strong>100</strong>"), page.index("<strong>133</strong>"))
        self.assertIn('<option value="Northvale|Riverton Council" selected>', page)
        self.assertEqual(settings.get(self.conn, "household.region"), "Northvale")
        self.assertEqual(settings.get(self.conn, "household.council"), "Riverton Council")

    def test_a_council_alone_sets_its_state_and_a_mismatch_is_refused(self):
        self.pick(council="Southmere|Marsh End Council")
        self.assertEqual(settings.get(self.conn, "household.region"), "Southmere")
        reply = self.pick(state="Northvale", council="Southmere|Marsh End Council")
        self.assertIn("not+in+that+state", reply.headers["Location"])
        self.assertEqual(settings.get(self.conn, "household.region"), "Southmere")
        reply = self.pick(state="Nowhere")
        self.assertIn("Choose", reply.headers["Location"])

    def test_picking_none_goes_back_to_national_only_and_a_new_state_drops_the_old_council(self):
        self.pick(state="Northvale", council="Northvale|Hillford Council")
        self.pick(state="Southmere")
        page = self.page()
        self.assertIn("Southmere state helpline", page)
        self.assertNotIn("Hillford Council duty office", page)
        self.pick(state="", council="")
        self.assertNotIn("data-pack-layer", self.page())

    def test_the_pick_is_kept_in_settings_only_never_in_shared_or_sent_files(self):
        self.pick(state="Northvale", council="Northvale|Riverton Council")
        users = {p.name for p in (SRC / "core").glob("*.py") if "COUNCIL_KEY" in p.read_text(encoding="utf-8")
                 or "household.council" in p.read_text(encoding="utf-8")}
        self.assertEqual(users, {"pack_layers.py"})  # no export, helper, share or sync code reads it
        audit = " ".join(str(tuple(row)) for row in self.conn.execute("SELECT * FROM core__audit"))
        self.assertNotIn("Riverton", audit)  # no history line, so nothing a backup of records or an export shows

    def test_a_country_with_no_layers_asks_nothing(self):
        settings.put(self.conn, "household.country", "Canada")
        self.assertNotIn("Your state and council", self.page())
