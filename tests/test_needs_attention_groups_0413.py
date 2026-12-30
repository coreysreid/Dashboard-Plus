"""Tests for Needs attention by urgency (decision 0413): one thing to look at first by a stated rule, Overdue, This week, Later folded, Routine chores apart, the same first line on Home, and `when` and `chore` for a connection."""
import re
from datetime import date, timedelta
from html import unescape

from support import ROOT, TempDirTestCase
from dashboard.core import db, helpers, modules, records, settings, startup, watch
from dashboard.web.app import create_app

PORT = 5413
BASE = f"http://127.0.0.1:{PORT}"


def day(ahead: int) -> str:
    return (date.today() + timedelta(days=ahead)).isoformat()


class RuleTests(TempDirTestCase):
    def dated(self, name, days, **more):
        return watch.DatedItem("t", 1, name, "", days, watch._when(days), **more)

    def test_the_week_is_today_and_the_six_days_after(self):
        self.assertEqual([watch._when(d) for d in (-1, 0, 6, 7)], ["overdue", "this_week", "this_week", "later"])

    def test_what_comes_first_follows_the_stated_order(self):
        water = watch.Supply("s", "Water", "litres", 6, 9, 0.67, 3, 21, "", label="drinking water")
        low = watch.WatchItem("t", 2, "Rice", "", -1)
        order = watch.LateOrder("o", 3, "Filters", "", -9, None, 9)
        chore = self.dated("Gutters", -90, chore=True)
        steps = [self.dated("Alarm", -1, important=True), self.dated("Yoghurt", -30), order, water,
                 self.dated("Insurance", 5, important=True), self.dated("Milk", 1), low, chore, self.dated("Passport", 20, important=True)]
        seen = []
        while steps:
            found = watch.look_first([s for s in steps if isinstance(s, watch.DatedItem)], [s for s in steps if s is order],
                                     [s for s in steps if s is water], [s for s in steps if s is low])
            if found is None:
                break
            seen.append(found.name)
            steps = [s for s in steps if s is not found.item]
        self.assertEqual(seen, ["Alarm", "Yoghurt", "Filters", "Drinking water", "Insurance", "Milk", "Rice", "Gutters"])
        self.assertEqual([s.name for s in steps], ["Passport"])  # nothing later than this week is ever first

    def test_enough_water_or_an_unknown_household_is_never_first(self):
        self.assertIsNone(watch.look_first([], [], [watch.Supply("s", "W", "l", 90, 9, 10, 3, 0, ""),
                                                    watch.Supply("s", "W", "l", 9, 0, None, 3, 0, "")], []))

    def test_the_shipped_lists_say_what_is_a_chore_and_what_is_important(self):
        found, failures = modules.discover(ROOT / "modules")
        self.assertEqual(failures, {})
        said = {flag: {f"{m.name}.{n}" for m in found for n, t in m.tables.items() if t.watch.get("expiring", {}).get(flag)}
                for flag in ("chore", "important")}
        self.assertEqual(said, {"chore": {"routines.routines", "home_care.jobs", "garden.jobs"},
                                "important": {"home_layout.equipment", "medical.kits", "pets.treatments", "vehicles.vehicles",
                                              "vehicles.insurance", "bills_insurance.commitments"}})


class PageTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, ROOT / "modules")
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        registry = records.build_registry(self.report.loaded)
        for info in registry.values():
            settings.set_module_enabled(self.conn, info.module.name, True)
        self.store = records.Records(self.conn, registry)
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)

    def page(self, path="/attention"):
        answer = self.client.get(path, base_url=BASE)
        self.assertEqual(answer.status_code, 200)
        return unescape(answer.get_data(as_text=True))

    def item(self, name, ahead):
        return self.store.create("stock__items", {"name": name, "category": "pantry", "quantity": 1, "unit": "packs", "expires": day(ahead)})

    def group(self, page, anchor):
        body = page[page.index(f'<h2 id="{anchor}">'):]
        return re.findall(r'<a href="/t/[^"]+">([^<]+)</a>', body[:body.index("<h2", 5)])

    def household(self):
        for name, ahead in (("Yoghurt", -3), ("Ham", -8), ("Milk", 2), ("Pasta", 20)):
            self.item(name, ahead)
        self.store.create("routines__routines", {"name": "Clean gutters", "next_due": day(-40)})
        self.store.create("routines__routines", {"name": "Wash filters", "next_due": day(3)})

    def test_the_groups_their_order_and_their_counts(self):
        self.household()
        page = self.page()
        self.assertEqual({a: self.group(page, a) for a in ("overdue", "this-week", "later", "routine-chores")}, {
            "overdue": ["Ham, 1 pack", "Yoghurt, 1 pack"], "this-week": ["Milk, 1 pack"], "later": ["Pasta, 1 pack"], "routine-chores": ["Clean gutters", "Wash filters"]})
        places = [page.index(f'<h2 id="{a}">') for a in ("overdue", "this-week", "running-low", "later", "routine-chores", "worth-filling-in")]
        self.assertEqual(places, sorted(places))
        first = page[page.index("data-look-first"):page.index("data-attention-counts")]
        self.assertIn(">Ham, 1 pack</a>", first)
        chips = re.findall(r'<a class="chip" href="#([^"]+)">([^<]+)</a>', page)
        self.assertEqual([w for _a, w in chips][:4], ["Overdue (2)", "This week (1)", "Later (1)", "Routine chores (2, 1 overdue)"])
        for anchor, _words in chips:
            self.assertEqual(page.count(f'id="{anchor}"'), 1, anchor)
        self.assertIn("<details><summary>1 due or expiring after this week</summary>", page)

    def test_home_starts_with_the_same_thing_and_says_it_once(self):
        self.household()
        page = self.page("/?home=1")
        card = page[page.index("Needs attention<span"):]
        self.assertEqual(re.findall(r'<p class="attention-line[^>]*>([^:]+: [^,]+),', card)[0], "Overdue: Ham")
        self.assertEqual(card.count("Overdue: Ham"), 1)

    def test_an_empty_household_has_no_first_thing_and_says_nothing_is_due(self):
        page = self.page()
        self.assertNotIn("data-look-first", page)
        self.assertNotIn('id="overdue"', page)
        self.assertNotIn("overdue", page.lower())  # the word is only ever about something that is

    def test_a_connection_is_told_when_and_which_are_chores(self):
        self.household()
        _helper, key = helpers.issue(self.conn, self.data, "Test AI", "read", ["stock", "routines"])
        found = self.client.get("/api/v1/attention", base_url=BASE, headers={"Authorization": f"Bearer {key}"}).get_json()["expiring"]
        self.assertEqual({i["name"].split(",")[0]: (i["when"], i["chore"]) for i in found}, {
            "Clean gutters": ("overdue", True), "Ham": ("overdue", False), "Yoghurt": ("overdue", False),
            "Milk": ("this_week", False), "Wash filters": ("this_week", True), "Pasta": ("later", False)})
        self.assertNotIn("important", found[0])
