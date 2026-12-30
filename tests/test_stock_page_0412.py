"""Tests for the Stock page and food categories (decisions 0412 and 0406): Needs action, By place, By category and Table with one filter and search, back to the same view, getting low with its unit, and the household's way of sorting food."""
import re
from datetime import date, timedelta
from html import unescape

from support import ROOT, TempDirTestCase
from dashboard.core import db, helpers, records, samples, settings, startup, stock_views, watch
from dashboard.web import stock_pages
from dashboard.web.app import create_app

PORT = 5412
BASE = f"http://127.0.0.1:{PORT}"
ITEMS, LOTS, PLACES = "stock__items", "stock__lots", "stock__places"
TODAY = date.today()


def day(ahead: int) -> str:
    return (TODAY + timedelta(days=ahead)).isoformat()


class StockCase(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, ROOT / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        self.full = records.build_registry(self.report.loaded)
        for info in self.full.values():
            settings.set_module_enabled(self.conn, info.module.name, True)
        self.store = records.Records(self.conn, self.full)
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def item(self, name, quantity=None, unit=None, minimum=None, category="pantry", **more):
        return self.store.create(ITEMS, {"name": name, "category": category, "quantity": quantity, "unit": unit,
                                         "minimum": minimum, **more})

    def page(self, path, status=200):
        answer = self.client.get(path, base_url=BASE)
        self.assertEqual(answer.status_code, status, path)
        return unescape(answer.get_data(as_text=True))

    def post(self, path, **data):
        return self.client.post(path, base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], **data})

    def groups(self, page):
        """{group title: [(name, [labels])]} as the page shows them, in order."""
        found = {}
        for section in re.findall(r"<section.*?</section>", page, re.S):
            title = re.sub(r"<[^>]+>|\(\d+\)", "", re.search(r"<h3.*?</h3>", section, re.S).group(0)).strip()
            found[title] = [(re.search(r'<a href="[^"]+">([^<]+)</a>', row).group(1), re.findall(r'stock-label">([^<]+)<', row))
                            for row in re.findall(r"<li data-stock-row>.*?</li>", section, re.S)]
        return found

    def chips(self, page):
        nav = re.search(r"<nav aria-label=\"Categories\".*?</nav>", page, re.S).group(0)
        return {words: (href, int(n)) for href, words, n in re.findall(r'<a class="chip" href="([^"]+)"[^>]*>(.*?) \((\d+)\)</a>', nav)}

    def way(self, way):
        self.assertEqual(self.post("/settings/food", way=way).status_code, 303)


class LowTests(StockCase):
    def test_each_line_says_its_own_unit_and_an_item_at_its_limit_is_getting_low(self):
        self.item("Rice", 0.5, "kg", 1)
        self.item("Tuna", 1, "tins", 1)
        self.item("Torches", 1, None, 2, "power")
        self.item("Salt", 3, "packs", 1)
        self.item("Nothing kept", 0, "packs", 0)
        low, getting = watch.low_and_getting_low(self.conn, self.full)
        self.assertEqual({i.name: i.detail for i in low}, {"Rice": "0.5 kg left, keep at least 1 kg",
                                                          "Torches": "1 left, keep at least 2"})
        self.assertEqual([(i.name, i.detail) for i in getting], [("Tuna", "1 tin left, keep at least 1 tin")])
        self.assertEqual(watch.running_low(self.conn, self.full), low)
        page = self.page("/attention")
        self.assertIn("Tuna</a>: 1 tin left, keep at least 1 tin", page[page.index('id="getting-low"'):])
        self.assertIn("2 running low · 1 getting low", self.page("/?home=1"))

    def test_a_connection_is_told_what_is_getting_low_apart_from_what_is_low(self):
        self.item("Tuna", 1, "tins", 1)
        _helper, key = helpers.issue(self.conn, self.data, "Test AI", "read", ["stock"])
        found = self.client.get("/api/v1/attention", base_url=BASE, headers={"Authorization": f"Bearer {key}"}).get_json()
        self.assertEqual((found["running_low"], [i["name"] for i in found["getting_low"]]), ([], ["Tuna"]))


class ViewTests(StockCase):
    def household(self):
        kitchen = self.store.create(PLACES, {"name": "Kitchen"})
        self.fridge = self.store.create(PLACES, {"name": "Fridge", "inside": kitchen})
        self.garage = self.store.create(PLACES, {"name": "Garage"})
        self.milk = self.item("Milk", 1, "litres", 2, place=self.fridge, expires=day(2))  # both
        self.ham = self.item("Ham", 1, "packs", None, place=self.fridge, expires=day(-1))
        self.rice = self.item("Rice", 0.5, "kg", 1, place=self.garage)
        self.tuna = self.item("Tuna", 1, "tins", 1, place=self.garage)
        self.soap = self.item("Soap", 4, "bars", 1, "toiletries")
        self.item("Foil", 0, "rolls", None, "cleaning")

    def test_needs_action_is_what_to_use_then_what_to_buy_and_both_is_listed_once(self):
        self.household()
        page = self.page("/stock")
        self.assertEqual(self.groups(page), {
            "Use soon": [("Ham", ["Use soon"]), ("Milk", ["Use soon", "Buy more"])],
            "Buy more": [("Rice", ["Buy more"]), ("Tuna", ["Getting low"])]})
        self.assertIn('aria-current="page">Needs action (4)', page)
        self.assertIn("<strong>0.5 kg</strong> <span class=\"muted\">keep at least 1 kg", page)
        self.assertIn("Kitchen › Fridge", page)
        tabs = re.search(r'<nav aria-label="Stock views".*?</nav>', page, re.S).group(0)
        self.assertEqual(re.findall(r">([A-Z][a-zA-Z ]+?)(?: \(\d+\))?</a>", tabs), ["Needs action", "By place", "By category", "Table"])

    def test_the_bar_has_its_marker_at_the_limit(self):
        item = stock_views.Item(1, "Rice", "pantry", "Food", 0.5, 1, "kg")
        self.assertEqual(stock_pages._bar(item), {"fill": 25.0, "mark": 50.0})
        item.have = 8
        self.assertEqual(stock_pages._bar(item), {"fill": 100, "mark": 12.5})
        item.keep = None
        self.assertIsNone(stock_pages._bar(item))

    def test_by_place_says_how_much_is_in_each_and_what_has_no_place_or_is_gone(self):
        self.household()
        self.store.create(LOTS, {"item": self.rice, "quantity": 2, "place": self.fridge})
        page = self.page("/stock?view=place")
        found = self.groups(page)
        self.assertEqual({k: [n for n, _ in v] for k, v in found.items()}, {
            "Garage": ["Rice", "Tuna"], "Kitchen › Fridge": ["Ham", "Milk", "Rice"], "No place recorded": ["Soap"], "None left": ["Foil"]})
        self.assertIn("2 kg here", page)
        self.assertIn("0.5 kg here", page)

    def test_a_category_and_a_search_work_in_every_view_and_the_links_keep_them(self):
        self.household()
        for view in ("needs", "place", "category"):
            page = self.page(f"/stock?view={view}&category=pantry&q=r")
            self.assertEqual({n for rows in self.groups(page).values() for n, _ in rows}, {"Rice"}, view)
            self.assertEqual({k: n for k, (_h, n) in self.chips(page).items()}, {"All": 1, "Food": 1})
            self.assertIn("/t/stock__items?fc1=category&fo1=is&fv1=pantry&fc2=name&fo2=contains&fv2=r", page)
        table = self.page("/t/stock__items?fc1=category&fo1=is&fv1=pantry&fc2=name&fo2=contains&fv2=r")
        self.assertIn("Showing 1 of 6", table)
        self.assertIn('href="/stock?category=pantry&q=r"', table)
        self.assertIn('aria-current="page">Table', table)
        self.assertEqual({k: n for k, (_h, n) in self.chips(self.page("/stock?view=category")).items()},
                         {"All": 6, "Food": 4, "Toiletries": 1, "Cleaning": 1})
        self.assertIn("Nothing here matches", self.page("/stock?q=zzz"))
        answer = self.client.get("/stock?view=table&q=rice", base_url=BASE)
        self.assertEqual(answer.headers["Location"], "/t/stock__items?fc1=name&fo1=contains&fv1=rice")

    def test_an_items_page_leads_back_to_the_view_it_was_opened_from_even_after_a_save(self):
        self.household()
        page = self.page("/stock?view=place&category=pantry")
        link = re.search(r'<a href="([^"]+)">Rice</a>', page).group(1)
        item = self.page(link)
        self.assertIn('<a href="/stock?view=place&category=pantry">Back to Stock</a>', item)
        edit = self.page(re.search(r'href="([^"]+)" id="edit-record"', item).group(1))
        came = re.search(r'name="from" value="([^"]+)"', edit).group(1)
        self.assertEqual(came, "/stock?view=place&category=pantry")
        saved = self.post(f"/t/{ITEMS}/{self.rice}", name="Rice", category="pantry", unit="kg", minimum="1", **{"from": came})
        self.assertIn('<a href="/stock?view=place&category=pantry">Back to Stock</a>', self.page(saved.headers["Location"]))
        row = re.search(r'<a href="([^"]+)" aria-label="Open Rice"', self.page("/t/stock__items?fc1=name&fo1=contains&fv1=ri&sort=name")).group(1)
        self.assertIn('<a href="/t/stock__items?fc1=name&fo1=contains&fv1=ri&sort=name">Back to Stock</a>', self.page(row))
        self.assertIn('<a href="/stock">Stock items</a>', self.page(f"/t/{ITEMS}/{self.rice}"))

    def test_only_the_stock_page_is_ever_gone_back_to(self):
        for bad in ("https://example.com/stock", "//example.com/stock", "/settings", "javascript:alert(1)", "/stock/../close", "", None,
                    "/stock?q=" + "a" * 700):
            self.assertIsNone(stock_pages.came_from(bad), bad)

    def test_nothing_to_do_offers_by_place_and_an_empty_stock_says_so(self):
        self.assertIn("Nothing in Stock yet", self.page("/stock"))
        self.item("Soap", 4, "bars", 1, "toiletries")
        page = self.page("/stock")
        self.assertIn("Nothing to buy or use up.", page)
        self.assertIn('<a href="/stock?view=place">See what you have, by place</a>', page)

    def test_the_menu_home_all_modules_and_opening_on_stock_lead_to_needs_action(self):
        self.item("Soap", 4, "bars", 1, "toiletries")
        for path in ("/attention", "/all-modules", "/?home=1"):
            self.assertIn('href="/stock"', self.page(path), path)
        settings.put(self.conn, "household.landing_page", "stock")
        self.assertEqual(self.client.get("/", base_url=BASE).headers["Location"], "/stock")
        settings.set_module_enabled(self.conn, "stock", False)
        self.page("/stock", 404)

    def test_a_sample_says_so_and_a_long_list_opens_one_group_at_a_time(self):
        rice = self.item("Rice", 0, "kg", 1)
        with db.transaction(self.conn):
            samples.set_mark(self.store, self.store.info(ITEMS), rice, True)
        self.assertEqual(self.groups(self.page("/stock"))["Buy more"], [("Rice (sample)", ["Buy more"])])
        limit, stock_pages.OPEN_ALL = stock_pages.OPEN_ALL, 1
        self.addCleanup(setattr, stock_pages, "OPEN_ALL", limit)
        self.item("Soap", 4, "bars", 1, "toiletries")
        page = self.page("/stock?view=category")
        self.assertEqual(self.groups(page), {"Food": [], "Toiletries": []})
        opened = re.search(r'<h3 id="group-toiletries"><a href="([^"#]+)', page).group(1)
        self.assertEqual(self.groups(self.page(opened)), {"Food": [], "Toiletries": [("Soap", [])]})


class FoodTests(StockCase):
    def test_the_old_name_pantry_is_still_taken_so_an_older_export_comes_in(self):
        for typed in ("Pantry", "pantry", "Food"):
            self.assertEqual(self.store.get(ITEMS, self.item(f"Rice {typed}", category=typed))["category"], "pantry")

    def test_a_household_starts_with_one_food_category_and_chooses_its_way(self):
        self.item("Rice", 2, "kg")
        self.assertEqual(settings.household_choice(self.conn, "food_sorting"), "one")
        form = self.page(f"/t/{ITEMS}/new")
        self.assertNotIn("Kind of food", form)
        self.assertIn(">Food</option>", form)
        self.assertEqual(self.post("/settings/food", way="mine").status_code, 400)
        self.way("group")
        form = self.page(f"/t/{ITEMS}/new")
        self.assertEqual((form.count('id="f-food_group"'), form.count('id="f-food_type"')), (1, 0))
        self.assertIn("1 food item is not sorted yet", self.page("/settings/food?saved=1"))

    def test_sorting_keeps_places_amounts_and_history_and_going_back_brings_it_back(self):
        shelf = self.store.create(PLACES, {"name": "Freezer"})
        peas = self.item("Peas", 2, "bags", place=shelf)
        rice = self.item("Rice", 1, "kg")
        before = len(self.store.history(ITEMS, peas))
        lots = [tuple(r) for r in self.conn.execute(f"SELECT * FROM {LOTS} ORDER BY id")]
        self.way("group")
        self.assertIn("Food, not sorted yet", self.page("/stock?view=category"))
        self.assertEqual(self.post("/stock/sort-food").status_code, 400)
        self.assertEqual(self.post("/stock/sort-food", **{f"kind_{peas}": "frozen", f"kind_{rice}": ""}).headers["Location"],
                         "/stock/sort-food?sorted=1")
        self.assertEqual(self.groups(self.page("/stock?view=category")),
                         {"Frozen food": [("Peas", [])], "Food, not sorted yet": [("Rice", [])]})
        self.assertEqual([tuple(r) for r in self.conn.execute(f"SELECT * FROM {LOTS} ORDER BY id")], lots)
        self.assertEqual(len(self.store.history(ITEMS, peas)), before + 1)
        self.way("type")
        self.assertEqual(list(self.groups(self.page("/stock?view=category"))), ["Food, not sorted yet"])
        self.way("one")
        self.assertEqual(list(self.groups(self.page("/stock?view=category"))), ["Food"])
        self.post(f"/t/{ITEMS}/{peas}", name="Peas", category="pantry", unit="bags")  # an edit keeps what it does not show
        self.way("group")
        self.assertEqual(self.store.get(ITEMS, peas)["food_group"], "frozen")
        self.assertIn("Frozen food", self.page("/stock?view=category"))

    def test_the_finer_kinds_filter_every_view_and_the_table(self):
        self.way("type")
        self.item("Tuna", 1, "tins", food_type="tins")
        self.item("Rice", 1, "kg")
        chips = self.chips(self.page("/stock?view=category"))
        self.assertEqual({k: n for k, (_h, n) in chips.items()}, {"All": 2, "Tins and jars": 1, "Food, not sorted yet": 1})
        for words, name in (("Tins and jars", "Tuna"), ("Food, not sorted yet", "Rice")):
            page = self.page(chips[words][0])
            self.assertEqual([n for rows in self.groups(page).values() for n, _ in rows], [name])
            table = self.page(re.search(r'href="(/t/stock__items\?[^"]+)">Table', page).group(1) + "&fc3=name&fo3=contains&fv3=" + name)
            self.assertIn("Showing 1 of 2", table)
            self.assertRegex(table, rf'aria-current="true">{words}')

    def test_a_kind_sorted_by_somebody_else_meanwhile_is_left_alone(self):
        self.way("group")
        rice = self.item("Rice", 1, "kg", food_group="dry")
        self.post("/stock/sort-food", **{f"kind_{rice}": "fresh"})
        self.assertEqual(self.store.get(ITEMS, rice)["food_group"], "dry")

    def test_a_connection_is_offered_only_the_way_in_use(self):
        _helper, key = helpers.issue(self.conn, self.data, "Test AI", "suggest", ["stock"])
        auth = {"Authorization": f"Bearer {key}"}

        def columns():
            tables = self.client.get("/api/v1/tables", base_url=BASE, headers=auth).get_json()["tables"]
            return {c["name"]: c for c in next(t for t in tables if t["table"] == ITEMS)["columns"]}

        def send(key, **values):
            return self.client.post("/api/v1/proposals", base_url=BASE, headers=auth, json={
                "request_key": key, "why": "Test", "entries": [{"table": ITEMS, "values": {"name": "Peas", **values}}]})
        self.assertFalse({"food_group", "food_type"} & set(columns()))
        self.assertEqual(send("a", food_group="frozen").status_code, 422)
        self.way("group")
        self.assertIn("food_group", columns())
        self.assertNotIn("food_type", columns())
        self.assertIn("category is pantry", columns()["food_group"]["note"])
        self.assertEqual(send("b", food_group="frozen").status_code, 201)
        refused = send("c", food_type="tins")
        self.assertIn("does not use", str(refused.get_json()["problems"]))
        self.item("Rice", 1, "kg", food_group="dry", food_type="grains")
        got = self.client.get(f"/api/v1/tables/{ITEMS}/records", base_url=BASE, headers=auth).get_json()["records"][0]["values"]
        self.assertEqual((got["food_group"], "food_type" in got), ("dry", False))
