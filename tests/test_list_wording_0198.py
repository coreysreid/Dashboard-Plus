"""Tests for decision 0198: one wording for every empty list, offer to add and nothing due; the sharing confirmation names the household's things; Home care's count says one and many."""
import html
import re
import shutil

from support import ROOT, TempDirTestCase, share_as_before_0306
from test_bar_charts import BASE, PORT, SYDNEY_NOON, TODAY
from dashboard.core import db, records, settings, startup
from dashboard.core import sync_sharing as sharing
from dashboard.web import bar_pages, checklist, display, sharing_page
from dashboard.web.app import create_app

OLD_WORDS = ("Nothing here yet", "None recorded yet", "Add the first one", "No records match",
             "Nothing you recorded falls due", "Nothing is due or late", "No recorded dates fall",
             "No dated work is recorded", "Nothing expires or falls due")
TEMPLATES = ROOT / "src" / "dashboard" / "web" / "templates"


def text_of(page: str) -> str:
    main = page[page.index("<main>"):page.index("</main>")]
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", main)))


class ShippedListsTestCase(TempDirTestCase):
    """Every shipped module switched on, with no records at all."""

    def setUp(self):
        super().setUp()
        for folder in sorted((ROOT / "modules").iterdir()):
            if folder.is_dir():
                shutil.copytree(folder, self.tmp / "modules" / folder.name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.assertEqual(self.report.module_problems, {})
        self.conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(self.conn.close)
        share_as_before_0306(self.conn, self.report.loaded)  # decision 0306: about lists already shared
        self.registry = records.build_registry(self.report.loaded)
        self.store = records.Records(self.conn, self.registry)

    def client(self):
        settings.put(self.conn, "setup.done", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config.update(PORT=PORT, NOW=lambda: SYDNEY_NOON, TODAY=lambda: TODAY)
        client = app.test_client()
        client.get("/?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def page(self, client, path, status=200):
        response = client.get(path, base_url=BASE)
        self.assertEqual(response.status_code, status, path)
        return response.get_data(as_text=True)


class EmptyListTests(ShippedListsTestCase):
    def test_every_shipped_list_says_it_is_empty_the_same_way(self):
        client = self.client()
        self.assertGreater(len(self.registry), 40)
        own_pages = set()
        for name, info in self.registry.items():
            with self.subTest(list=name):
                response = client.get(f"/t/{name}", base_url=BASE)
                if response.status_code == 404:  # Money's lists live on its own pages (decision 0147)
                    own_pages.add(info.module.name)
                    continue
                self.assertEqual(response.status_code, 200)
                page = response.get_data(as_text=True)
                words = text_of(page)
                title = display.table_title(info)
                self.assertIn(f"Nothing in {title} yet.", words)
                self.assertIn("data-empty-list", page)
                hint = display.empty_hint(info)
                if hint:  # the module's own friendly words stay, after the one pattern
                    self.assertIn(f"Nothing in {title} yet. {hint}", words)
                    self.assertFalse(re.match(r"(No|Nothing)\b", hint), "the module's words repeat the empty line")
                if not info.table.private and "data-guided" not in page:
                    self.assertIn(f'href="/t/{name}/new">{html.escape(display.add_words(info), quote=False)}</a>',
                                  page)
                for old in OLD_WORDS:
                    self.assertNotIn(old, words)
        self.assertLessEqual(own_pages, {"money"})

    def test_every_add_form_is_headed_by_the_same_words_as_its_add_button(self):
        client = self.client()
        for name, info in self.registry.items():
            response = client.get(f"/t/{name}/new", base_url=BASE)
            if response.status_code != 200:
                continue  # a list added only from its record's own page
            with self.subTest(list=name):
                self.assertIn(f"<h1>{html.escape(display.add_words(info), quote=False)}</h1>",
                              response.get_data(as_text=True))

    def test_lists_named_after_what_was_done_say_what_is_added(self):
        self.assertEqual(display.add_words(self.registry["home_care__work_done"]), "Add a time the work was done")
        self.assertEqual(display.add_words(self.registry["routines__times"]), "Add a time it was done or skipped")
        self.assertEqual(display.add_words(self.registry["pets__pets"]), "Add to Pets")

    def test_a_record_page_with_an_empty_list_names_the_list_and_the_record(self):
        car = self.store.create("vehicles__vehicles", {"name": "Family car"})
        service = self.store.create("vehicles__services", {"vehicle": car, "name": "Yearly service"})
        page = text_of(self.page(self.client(), f"/t/vehicles__services/{service}"))
        self.assertIn("Nothing in Service estimates for Family car: Yearly service yet.", page)
        for old in OLD_WORDS:
            self.assertNotIn(old, page)

    def test_no_template_still_carries_an_old_empty_wording(self):
        for path in TEMPLATES.rglob("*.html"):
            if path.parent.name == "help":
                continue
            text = path.read_text(encoding="utf-8")
            for old in OLD_WORDS + ("Add to {{",):
                self.assertNotIn(old, text, path.name)


class NothingDueTests(ShippedListsTestCase):
    def test_every_things_to_do_page_says_nothing_due_one_way(self):
        client = self.client()
        for path, window in (("/to-do", "today"), ("/to-do/week", "week"), ("/to-do/month", "month"),
                             ("/to-do/year", "year")):
            words = text_of(self.page(client, path))
            self.assertIn(checklist.empty_words(window), words)
            self.assertTrue(checklist.empty_words(window).startswith("Nothing due "))
            if window != "week":  # the empty week points to Things to do instead (decision 0325)
                self.assertIn("from the dates you recorded.", checklist.empty_words(window))
        self.assertIn(display.nothing_due("or expiring in the coming weeks"), text_of(self.page(client, "/attention")))

    def test_one_list_chosen_is_named(self):
        self.assertEqual(checklist.empty_words("month", "Home care"),
                         "Nothing due this month in Home care, from the dates you recorded. Add a date to a task you "
                         "want to see here.")
        self.assertEqual(checklist.empty_words("undated", "Home care"), "Every task in Home care has a date recorded.")

    def test_a_filter_that_leaves_nothing_says_so(self):
        self.assertEqual(display.filtered_words("Treatments and medicine", "Kind is Worming"),
                         "Nothing in Treatments and medicine matches “Kind is Worming”.")


class SharingWordsTests(ShippedListsTestCase):
    def found(self, wanted):
        return sharing_page._starts_words(self.store, sharing.starts(self.conn, self.registry, wanted))

    def test_a_list_starting_to_be_shared_names_the_households_things(self):
        rex = self.store.create("pets__pets", {"name": "Rex", "species": "dog"})
        bella = self.store.create("pets__pets", {"name": "Bella", "species": "cat"})
        for pet in (rex, rex, bella):
            self.store.create("pets__treatments", {"pet": pet, "name": "Example flea chew", "kind": "flea"})
        (line,) = self.found({"pets__treatments": "shared"})
        self.assertEqual(line["title"], "Treatments and medicine")
        self.assertEqual(line["words"], "Rex's treatments and medicine and Bella's treatments and medicine.")

    def test_a_record_with_no_name_of_its_own_is_named_by_what_it_belongs_to(self):
        beans = self.store.create("stock__items", {"name": "Kidney beans", "category": "pantry", "unit": "tins"})
        bought = self.store.create("stock__movements", {"item": beans, "reason": "bought", "amount": 2,
                                                         "happened_on": "2026-11-18", "price": "3.80",
                                                         "price_basis": "total", "currency": "AUD"})
        self.store.create("stock__refunds", {"movement": bought, "amount": "1.20", "happened_on": "2026-11-19"})
        (line,) = self.found({"stock__refunds": "shared"})
        # The Stock in it belongs to is named with its amount since decision 0213.
        self.assertTrue(line["words"].startswith("Money back for Kidney beans: Bought or added, 2 tins."), line["words"])
        self.assertIn("stay on this computer: ", line["words"])
        self.assertNotIn("Which Stock in", line["words"])  # a field's name is not the thing

    def test_a_private_detail_names_the_records_it_is_for(self):
        for name in ("Kidney beans", "Rice"):
            item = self.store.create("stock__items", {"name": name, "category": "pantry", "unit": "kg"})
            self.store.create("stock__movements", {"item": item, "reason": "bought", "amount": 1,
                                                   "happened_on": "2026-11-18"})
        (line,) = self.found({"stock__movements.price": "shared"})
        self.assertEqual(line["words"], "What you paid (optional) (private), in Stock in and out for Kidney beans and Rice.")

    def test_an_empty_list_says_only_what_is_added_from_now_on(self):
        (line,) = self.found({"pets__treatments": "shared"})
        self.assertEqual(line["words"], "nothing in it yet, only what is added from now on.")

    def test_a_private_list_is_counted_never_named(self):
        person = self.store.create("people__people", {"name": "Sofia Garcia"})
        med = self.store.create("people__important_info", {"person": person, "kind": "medication", "detail": "Invented tablet"})
        self.store.create("medicine_doses__doses", {"recipient": person, "medication": med,
                                                     "given_at": "2026-11-21T08:00:00"})
        (line,) = self.found({"medicine_doses__doses": "shared"})
        self.assertTrue(line["words"].startswith("1 entry"), line["words"])
        self.assertNotIn("Sofia", line["words"])
        self.assertNotIn("Invented", line["words"])

    def test_the_words_change_nothing_that_is_shared(self):
        before = sharing.current(self.conn, self.registry)
        self.found({"stock__refunds": "shared", "pets__treatments": "shared"})
        self.assertEqual(sharing.current(self.conn, self.registry), before)


class HomeCareCountTests(TempDirTestCase):
    def test_home_care_counts_say_one_and_many(self):
        report = startup.prepare(self.tmp / "data", ROOT / "modules")
        rule = records.build_registry(report.loaded)["home_care__work_done"].table.bars[0]
        self.assertEqual(bar_pages._recorded(1, rule), "1 time recorded as done")
        self.assertEqual(bar_pages._recorded(3, rule), "3 times recorded as done")
