"""Tests for suggestions while typing: matching, the household's own records first, and module catalogues."""
import shutil

from support import ROOT, TempDirTestCase
from dashboard.core import db, modules, records, settings, startup, suggest
from dashboard.web.app import create_app

PORT = 5129
BASE = f"http://127.0.0.1:{PORT}"
CATALOGUE = [
    {"name": "Kidney beans", "also": ["canned kidney beans", "tinned kidney beans"], "fills": {"unit": "tins"}},
    {"name": "Baked beans", "also": [], "fills": {}},
    {"name": "Bell pepper", "also": ["capsicum"], "fills": {}},
    {"name": "Crème fraîche", "also": [], "fills": {}},
]


class MatchingTests(TempDirTestCase):
    def names(self, typed, own=()):
        return [s["name"] for s in suggest.suggestions(typed, list(own), CATALOGUE)]

    def test_start_of_name_then_any_word_then_other_names(self):
        self.assertEqual(self.names("kid"), ["Kidney beans"])
        self.assertEqual(self.names("beans"), ["Baked beans", "Kidney beans"])
        self.assertEqual(self.names("capsicum"), ["Bell pepper"])
        self.assertEqual(self.names("tinned kid"), ["Kidney beans"])

    def test_an_exact_name_or_other_name_comes_first(self):
        # Decision 0272: "capsicum" is exactly another name for Bell pepper, so it beats names that only start so.
        catalogue = CATALOGUE + [{"name": "Capsicum spray", "also": [], "fills": {}}]
        self.assertEqual([s["name"] for s in suggest.suggestions("capsicum", [], catalogue)],
                         ["Bell pepper", "Capsicum spray"])

    def test_extra_words_before_a_name_still_find_it(self):
        # Decision 0272: "rolled oats" found nothing when the list only had "Oats"; now it is offered last.
        catalogue = CATALOGUE + [{"name": "Oats", "also": ["porridge oats"], "fills": {"unit": "kg"}},
                                 {"name": "Oat milk", "also": [], "fills": {}}]
        names = [s["name"] for s in suggest.suggestions("rolled oats", [], catalogue)]
        self.assertEqual(names, ["Oats"])
        self.assertEqual(self.names("organic kidney beans"), ["Kidney beans"])
        self.assertEqual(self.names("bean"), ["Baked beans", "Kidney beans"])  # one word: unchanged

    def test_case_accents_and_punctuation_do_not_matter(self):
        self.assertEqual(self.names("CREME-FRAICHE"), ["Crème fraîche"])
        self.assertEqual(self.names(""), [])

    def test_the_households_own_record_comes_first_and_is_not_offered_twice(self):
        found = suggest.suggestions("kid", [{"id": 7, "name": "Kidney beans"}], CATALOGUE)
        self.assertEqual(found, [{"name": "Kidney beans", "existing_id": 7}])


class StockCatalogueTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        for name in ("people", "stock"):
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        self.registry = records.build_registry(self.report.loaded)
        self.records = records.Records(self.conn, self.registry)
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        self.client = app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def get(self, path):
        return self.client.get(path, base_url=BASE)

    def test_the_stock_catalogue_loads_and_fills_category_unit_and_drinking(self):
        catalogue = self.registry["stock__items"].module.catalogues[("items", "name")]
        self.assertGreater(len(catalogue), 700)
        found = self.get("/t/stock__items/suggest?column=name&q=kid").get_json()
        self.assertEqual(found[0]["name"], "Kidney beans")
        self.assertEqual(found[0]["fills"]["category"], "pantry")
        water = self.get("/t/stock__items/suggest?column=name&q=distilled").get_json()[0]
        self.assertFalse(water["fills"]["drinking"])

    def test_the_newcomer_trial_names_find_a_good(self):
        # Names typed in the 20-item trial (decision 0272); water fills bottles with their size (decision 0271).
        for typed, name in (("Rolled oats", "Oats"), ("Red lentils", "Dried red lentils"),
                            ("Bottled water", "Bottled drinking water"), ("water", "Bottled drinking water"),
                            ("toilet roll", "Toilet paper"), ("passata", "Passata")):
            found = self.get(f"/t/stock__items/suggest?column=name&q={typed}").get_json()
            self.assertEqual(found[0]["name"], name, typed)
        water = self.get("/t/stock__items/suggest?column=name&q=bottled water").get_json()[0]["fills"]
        self.assertEqual(water, {"category": "water", "unit": "bottles of 2 L", "drinking": True})

    def test_brand_names_and_picked_goods_find_the_plain_good(self):
        # Brands people type find the plain good, and the goods User 1 picked are on the list (decision 0273).
        for typed, name in (("Weet-Bix", "Wheat biscuits"), ("milo", "Hot chocolate mix"), ("glad wrap", "Cling film"),
                            ("blu tack", "Adhesive putty"), ("wd-40", "Lubricant spray"), ("fly spray", "Fly spray"),
                            ("dummy", "Dummies"), ("jumper leads", "Jumper leads"), ("vitamins", "Multivitamins"),
                            ("golden syrup", "Golden syrup")):
            found = self.get(f"/t/stock__items/suggest?column=name&q={typed}").get_json()
            self.assertEqual(found[0]["name"], name, typed)

    def test_an_item_already_recorded_is_offered_first(self):
        item = self.records.create("stock__items", {"name": "Kidney beans", "quantity": 3})
        found = self.get("/t/stock__items/suggest?column=name&q=kidn").get_json()
        self.assertEqual(found[0], {"name": "Kidney beans", "existing_id": item})

    def test_the_form_offers_suggestions_and_long_lists_get_a_find_box(self):
        form = self.get("/t/stock__items/new").get_data(as_text=True)
        self.assertIn('data-suggest="/t/stock__items/suggest?column=name"', form)
        for i in range(10):
            self.records.create("stock__items", {"name": f"Thing {i}"})
        form = self.get("/t/stock__movements/new").get_data(as_text=True)
        self.assertIn('data-find-for="f-item"', form)
        self.assertIn('data-add-new="/t/stock__items/new?name="', form)

    def test_suggestions_only_for_text_columns(self):
        self.assertEqual(self.get("/t/stock__items/suggest?column=quantity&q=1").status_code, 404)

    def test_a_catalogue_must_be_a_csv_in_the_module(self):
        labels = self.tmp / "modules" / "stock" / "labels.toml"
        labels.write_text(labels.read_text(encoding="utf-8").replace('suggest_from = "catalogue.csv"',
                                                                     'suggest_from = "../secrets.csv"'),
                          encoding="utf-8")
        _, failures = modules.discover(self.tmp / "modules")
        self.assertIn("suggest_from must name a .csv file in the module folder", " ".join(failures["stock"]))

    def test_places_are_suggested_while_typing(self):
        found = self.get("/t/stock__places/suggest?column=name&q=pan").get_json()
        self.assertIn("Pantry", [f["name"] for f in found])
