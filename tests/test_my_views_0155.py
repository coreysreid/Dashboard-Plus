"""Tests for My views (decision 0155): the migration, create, change, delete and Undo, every panel kind, table columns, filter and sort, private lists and columns behind Show, the name's fraud guard, stale definitions and the Home card."""
import json
import re
import sqlite3
import unittest

from support import ROOT, main_part
from test_bar_charts import BASE, TODAY, BarsTestCase
from dashboard.core import db, migrations, my_views
from dashboard.web import my_view_panels as panels

SECRET = "Zebra sentinel medicine 41"  # an invented medication detail: never on a page before Show
PEOPLE, INFO, DOSES = "people__people", "people__important_info", "medicine_doses__doses"
WEIGHS, TREATMENTS, FEED = "pets__weigh_ins", "pets__treatments", "pet_feeding__servings"


class MigrationTests(unittest.TestCase):
    def test_core_0013_makes_the_views_table_with_its_checks(self):
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        conn.row_factory = sqlite3.Row
        core = migrations.load_track(migrations.CORE_TRACK, migrations.CORE_FOLDER)
        self.assertEqual((core[12].number, core[12].name), (13, "my_views"))
        for migration in core:
            for statement in db.split_statements(migration.sql):
                conn.execute(statement)
        columns = [r["name"] for r in conn.execute("PRAGMA table_info(core__views)")]
        self.assertEqual(columns, ["id", "view_key", "version", "name", "on_home", "panels", "created_at",
                                   "updated_at", "deleted_at", "purpose", "who"])
        conn.execute("INSERT INTO core__views (view_key, name, created_at, updated_at) VALUES ('a', 'Rex', 'n', 'n')")
        for bad in ("('b', '', 0, '[]')", "('c', 'x', 2, '[]')", "('d', 'x', 0, '{}')", "('e', 'x', 0, 'not json')",
                    "('a', 'x', 0, '[]')", f"('f', '{'x' * 61}', 0, '[]')"):
            with self.assertRaises(sqlite3.IntegrityError, msg=bad):
                conn.execute(f"INSERT INTO core__views (view_key, name, on_home, panels, created_at, updated_at) "
                             f"VALUES {bad[:-1]}, 'n', 'n')")


class ViewsTestCase(BarsTestCase):
    MODULES = ("people", "stock", "pets", "pet_feeding", "routines", "medicine_doses")

    def setUp(self):
        super().setUp()
        self.web = self.client()
        self.rosa = self.store.create(PEOPLE, {"name": "Rosa Garcia", "lives_here": True})
        self.med = self.store.create(INFO, {"person": self.rosa, "kind": "medication", "detail": SECRET})
        for day, kg in (("2026-10-01", 30.1), ("2026-11-01", 30.4), ("2026-11-18", 30.2)):
            self.store.create(WEIGHS, {"pet": self.rex, "day": day, "weight": kg})
        self.flea = self.store.create(TREATMENTS, {"pet": self.rex, "name": "Flea chew", "kind": "flea",
                                                   "next_due": "2026-11-25"})
        self.worm = self.store.create(TREATMENTS, {"pet": self.rex, "name": "Worm tablet", "kind": "worming",
                                                   "next_due": "2027-02-01"})
        self.feed("2026-11-20T08:00:00", 120, "g")

    def post(self, path, data=None, status=302):
        response = self.web.post(path, data=dict(data or {}, _csrf=self.web.csrf), base_url=BASE)
        self.assertEqual(response.status_code, status, f"{path}: {response.get_data(as_text=True)[:400]}")
        return response

    def make(self, name="Rex this season", on_home=False) -> int:
        response = self.post("/views/new", {"name": name, **({"on_home": "1"} if on_home else {})})
        return int(re.search(r"/views/(\d+)/add", response.headers["Location"]).group(1))

    def add(self, view_id, status=302, **form):
        return self.post(f"/views/{view_id}/panels", form, status=status)

    def chart(self, view_id, period="3m"):
        return self.add(view_id, source=f"chart:{WEIGHS}:", subject=self.rex, period=period)

    def table(self, view_id, columns=("name", "next_due"), filter="", sort="next_due|0", table=TREATMENTS,
              status=302):
        return self.add(view_id, status, source=f"table:{table}:", column=list(columns), filter=filter, sort=sort)

    def op(self, response) -> str:
        return re.search(r"op=(\d+)", response.headers["Location"]).group(1)


class BuildTests(ViewsTestCase):
    def test_create_add_a_chart_and_a_table_change_and_undo(self):
        view = self.make()
        self.assertIn("Rex this season", self.page("/views", self.web))
        self.chart(view)
        self.table(view)
        saved = my_views.get(self.conn, view)
        self.assertEqual([p["kind"] for p in saved["panels"]], ["chart", "table"])
        self.assertEqual(saved["panels"][0]["subject"]["id"], self.rex)
        self.assertTrue(saved["panels"][0]["subject"]["gid"], "the subject is kept by its permanent ID too")
        page = self.page(f"/views/{view}", self.web)
        self.assertIn("Recorded weights · Rex", page)
        self.assertIn("Last 3 months", page)
        self.assertIn("30.2", page)
        self.assertIn("Flea chew", page)
        # Change the name; Undo puts it back.
        response = self.post(f"/views/{view}/edit", {"name": "Rex at a glance"})
        self.assertEqual(my_views.get(self.conn, view)["name"], "Rex at a glance")
        self.assertIn("Undo", self.page(response.headers["Location"].replace(BASE, ""), self.web))
        self.post(f"/views/{view}/undo", {"op": self.op(response)})
        self.assertEqual(my_views.get(self.conn, view)["name"], "Rex this season")
        # Move the table first, change its columns, remove the chart; each is one history line.
        self.post(f"/views/{view}/panels/1/earlier")
        self.assertEqual([p["kind"] for p in my_views.get(self.conn, view)["panels"]], ["table", "chart"])
        self.add(view, panel="0", source=f"table:{TREATMENTS}:", column=["name"], filter="", sort="name|0")
        self.assertEqual(my_views.get(self.conn, view)["panels"][0]["columns"], ["name"])
        response = self.post(f"/views/{view}/panels/1/remove")
        self.assertEqual(len(my_views.get(self.conn, view)["panels"]), 1)
        self.post(f"/views/{view}/undo", {"op": self.op(response)})
        self.assertEqual(len(my_views.get(self.conn, view)["panels"]), 2)
        actions = [h["action"] for h in my_views.history(self.conn, view)]
        self.assertEqual(actions, ["undo", "update", "update", "update", "undo", "update", "update", "update",
                                   "create"])

    def test_an_undo_after_a_later_change_does_nothing(self):
        view = self.make()
        first = self.op(self.post(f"/views/{view}/edit", {"name": "First"}))
        self.post(f"/views/{view}/edit", {"name": "Second"})
        response = self.post(f"/views/{view}/undo", {"op": first})
        self.assertIn("done=stale", response.headers["Location"])
        self.assertEqual(my_views.get(self.conn, view)["name"], "Second")

    def test_delete_and_undo_and_records_are_untouched(self):
        view = self.make()
        self.chart(view)
        before = self.store.count(WEIGHS)
        response = self.post(f"/views/{view}/delete")
        self.assertIsNone(my_views.get(self.conn, view))
        self.assertNotIn("Rex this season", self.page("/views", self.web).split("Make a new view")[0].split("<h1>")[1]
                         .replace("Undo", ""))
        self.page(f"/views/{view}", self.web, status=404)
        self.assertEqual(self.store.count(WEIGHS), before)
        listed = self.page(response.headers["Location"].replace(BASE, ""), self.web)
        self.assertIn("View deleted. No records were changed.", listed)
        self.post(f"/views/{view}/undo", {"op": self.op(response)})
        self.assertEqual(my_views.get(self.conn, view)["panels"][0]["kind"], "chart")
        self.assertIn("deleted_at", my_views.get(self.conn, view))  # the row was kept, not copied

    def test_at_most_twelve_tiles_and_no_repeats(self):
        view = self.make()
        self.chart(view)
        repeat = self.add(view, source=f"chart:{WEIGHS}:", subject=self.rex, period="all", status=400)
        self.assertIn("already has that panel", repeat.get_data(as_text=True))
        for _ in range(11):
            self.table(view)
        self.assertEqual(len(my_views.get(self.conn, view)["panels"]), my_views.MAX_PANELS)
        self.table(view, status=400)
        self.assertEqual(len(my_views.get(self.conn, view)["panels"]), 12)
        self.assertEqual(self.web.get(f"/views/{view}/add", base_url=BASE).status_code, 302)

    def test_two_tables_of_one_list_may_differ_in_their_filter(self):
        view = self.make()
        self.table(view, filter="kind|is|flea")
        self.table(view, filter="kind|is|worming")
        page = self.page(f"/views/{view}", self.web)
        self.assertEqual(page.count("data-view-table"), 2)
        self.table(view, columns=("name", "name"), status=400)

    def test_only_offered_choices_are_kept(self):
        view = self.make()
        self.add(view, source="chart:pets__nothing:", subject=self.rex, period="3m", status=400)
        self.add(view, source=f"chart:{WEIGHS}:", subject=self.rex, period="10y", status=400)
        self.add(view, source=f"chart:{WEIGHS}:", subject=99999, period="3m", status=400)
        self.table(view, columns=("name", "not_a_column"), status=400)
        self.add(view, source=f"table:{TREATMENTS}:", column=["name"], sort="dose; DROP TABLE x|1", status=400)
        self.add(view, source=f"table:{TREATMENTS}:", column=["name"], filter="name|is|Flea chew", status=400)
        self.add(view, source=f"table:{TREATMENTS}:", column=[], status=400)
        self.add(view, source=f"table:{TREATMENTS}:", column=["name", "kind", "dose", "every_days", "next_due",
                                                               "notes", "pet"], status=400)
        self.assertEqual(my_views.get(self.conn, view)["panels"], [])

    def test_the_name_goes_through_the_fraud_guard_and_is_never_echoed(self):
        for name in ("Card 4111 1111 1111 1111", "Alarm code: 4821", "Taxes TFN 123 456 782"):
            response = self.post("/views/new", {"name": name}, status=400)
            page = response.get_data(as_text=True)
            self.assertIn("never keeps", page)
            for part in re.findall(r"\d{3,}", name):
                self.assertNotIn(part, page)
        self.assertEqual(my_views.views(self.conn), [])
        self.post("/views/new", {"name": "   "}, status=400)
        view = self.make()
        self.post(f"/views/{view}/edit", {"name": "PIN is 4821"}, status=400)
        self.assertEqual(my_views.get(self.conn, view)["name"], "Rex this season")

    def test_forms_need_the_session_token(self):
        view = self.make()
        for path in ("/views/new", f"/views/{view}/edit", f"/views/{view}/panels", f"/views/{view}/delete",
                     f"/views/{view}/undo", f"/views/{view}/show"):
            self.assertEqual(self.web.post(path, data={"name": "x"}, base_url=BASE).status_code, 400, path)


class PanelKindTests(ViewsTestCase):
    def test_each_display_kind_draws_with_its_sources_own_words(self):
        view = self.make()
        self.add(view, source=f"calendar:{FEED}:", subject=self.rex, period="this")
        self.add(view, source=f"bars:{FEED}:{self.rule()['key']}", subject=self.rex, period="week")
        self.add(view, source="timeline:pets__pets:", subject=self.rex, period="latest")
        page = self.page(f"/views/{view}", self.web)
        self.assertEqual(re.findall(r'data-panel="([a-z]+)"', page), ["calendar", "bars", "timeline"])
        self.assertIn("November 2026", page)
        self.assertIn("What happened · Rex", page)
        self.assertIn("By week", page)
        other = self.make("Compare")
        source = next(s for s in panels.display_sources(self.registry) if s["kind"] == "compare")
        self.add(other, source=source["id"], subject=self.rex, period="26")
        self.assertIn('data-panel="compare"', self.page(f"/views/{other}", self.web))
        self.assertIn("calendar", " ".join(s["kind"] for s in panels.display_sources(self.registry)))

    def test_last_month_is_the_month_before_the_households_today(self):
        view = self.make()
        self.add(view, source=f"calendar:{FEED}:", subject=self.rex, period="last")
        self.assertIn("October 2026", self.page(f"/views/{view}", self.web))

    def test_table_columns_filter_and_sort(self):
        view = self.make()
        self.table(view, columns=("name", "next_due"), filter="next_due|before|7", sort="next_due|0")
        page = self.page(f"/views/{view}", self.web)
        self.assertIn("Flea chew", page)
        self.assertNotIn("Worm tablet", page)
        self.assertIn("Give again by: in the next 7 days or earlier", page)
        other = self.make("All treatments")
        self.table(other, columns=("name",), filter=f"pet|is|{self.rex}", sort="next_due|1")
        page = self.page(f"/views/{other}", self.web)
        self.assertLess(page.index("Worm tablet"), page.index("Flea chew"), "latest first")
        self.assertIn("Pet is Rex", page)
        self.assertEqual(re.findall(r"<th scope=\"col\">([^<]+)</th>", page.split('data-view-table')[1])[:2],
                         ["Treatment or medicine", "Record"])
        kinds = self.make("Kinds")
        self.table(kinds, columns=("name", "kind"), filter="kind|is|worming")
        page = self.page(f"/views/{kinds}", self.web)
        self.assertIn("Worm tablet", page)
        self.assertNotIn("Flea chew", page)

    def test_a_table_never_counts_a_suggestion_waiting_on_review_or_a_deleted_record(self):
        self.conn.execute(f"UPDATE {TREATMENTS} SET review_status = 'pending' WHERE id = ?", (self.worm,))
        self.store.delete(TREATMENTS, self.flea)
        view = self.make()
        self.table(view)
        page = self.page(f"/views/{view}", self.web)
        self.assertNotIn("Worm tablet", page)
        self.assertNotIn("Flea chew", page)
        self.assertIn("Nothing in Treatments and medicine yet.", page)


class PrivacyTests(ViewsTestCase):
    def test_private_view_uses_neutral_saved_title_on_every_read_page_and_print(self):
        hidden = "Example Child doses"
        view = self.make(hidden, on_home=True)
        self.table(view, columns=("recipient", "medication"), table=DOSES, sort="id|1")
        for path in ("/", "/views", f"/views/{view}", f"/views/{view}?show=1", f"/views/{view}/edit",
                     f"/views/{view}/add", "/?mode=arrange"):
            page = self.page(path, self.web)
            self.assertNotIn(hidden, page, path)
            self.assertIn("Private view", page, path)
        shown = self.post(f"/views/{view}/show", status=200).get_data(as_text=True)
        self.assertNotIn(hidden, shown)
        self.assertIn("Printed Private view", shown)
        self.post(f"/views/{view}/edit", {"name": "", "on_home": "1"})
        self.assertEqual(my_views.get(self.conn, view)["name"], hidden)
        self.assertNotIn(hidden, self.page(f"/views/{view}", self.web))
        self.conn.execute("UPDATE core__modules SET enabled = 0 WHERE name = 'medicine_doses'")
        for path in ("/", "/views", f"/views/{view}"):
            self.assertNotIn(hidden, self.page(path, self.web), path)
        self.conn.execute("UPDATE core__views SET version = 99 WHERE id = ?", (view,))
        for path in ("/", "/views", f"/views/{view}"):
            self.assertNotIn(hidden, self.page(path, self.web), path)

    def test_public_view_still_uses_its_name(self):
        view = self.make("Example garden", on_home=True)
        self.chart(view)
        for path in ("/", "/views", f"/views/{view}", f"/views/{view}/edit"):
            self.assertIn("Example garden", self.page(path, self.web), path)

    def test_a_private_column_is_a_show_button_and_never_in_the_page(self):
        view = self.make()
        self.table(view, columns=("person", "kind", "detail"), table=INFO, sort="id|1")
        page = self.page(f"/views/{view}", self.web)
        self.assertNotIn(SECRET, page)
        self.assertIn(f'formaction="/t/{INFO}/{self.med}/reveal"', page)
        self.assertIn("view-private-cell", page)
        # A private column is never a filter or a sort: its words or order would give it away.
        tokens = [v for v, _ in panels.filter_choices(self.store, self.registry[INFO])]
        self.assertFalse(any(t.startswith("detail|") for t in tokens))
        self.assertNotIn("detail|0", dict(panels.sort_choices(self.registry[INFO], set())))
        self.add(view, source=f"table:{INFO}:", column=["kind"], sort="detail|0", status=400)

    def test_a_private_list_shows_a_count_until_a_pressed_show_never_cached_never_printed(self):
        self.dose()
        view = self.make("Doses", on_home=True)
        self.table(view, columns=("recipient", "medication", "given_at"), table=DOSES, sort="given_at|1")
        for path in (f"/views/{view}", "/views", "/"):
            page = self.page(path, self.web)
            self.assertNotIn(SECRET, page, path)
            self.assertNotIn("Rosa Garcia", page.split("<main>")[1], path)
        page = self.page(f"/views/{view}", self.web)
        self.assertIn("Private view", page)
        self.assertIn("1 record. Private list", page)
        self.assertIn("Show details", page)
        self.assertEqual(self.web.get(f"/views/{view}?show=1", base_url=BASE).get_data(as_text=True).count("Rosa Garcia"),
                         0, "an address never opens it")
        response = self.post(f"/views/{view}/show", status=200)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        shown = response.get_data(as_text=True)
        self.assertIn("Rosa Garcia", shown)
        self.assertIn('class="view-private"', shown)
        self.assertIn(".view-private { display: none; }", shown)  # print stays closed even after Show
        self.assertIn("not printed", shown)

    def dose(self):
        return self.store.create(DOSES, {"recipient": self.rosa, "medication": self.med,
                                         "given_at": "2026-11-20T08:00:00"})

    def test_show_on_a_view_with_nothing_private_is_not_offered(self):
        view = self.make()
        self.chart(view)
        self.assertNotIn(f'action="/views/{view}/show"', self.page(f"/views/{view}", self.web))
        self.post(f"/views/{view}/show", status=404)

    def test_a_private_display_keeps_its_own_closed_words_and_a_neutral_title(self):
        self.dose()
        source = next(s for s in panels.display_sources(self.registry) if s["table"] == DOSES
                      and s["kind"] == "calendar")
        self.assertTrue(source["private"])
        view = self.make("Doses calendar", on_home=True)
        self.add(view, source=source["id"], subject=self.rosa, period="this")
        for path in (f"/views/{view}", "/views", "/"):
            page = self.page(path, self.web)
            self.assertNotIn(SECRET, page, path)
            self.assertIn("Private view", page, path)
        home = self.page("/", self.web)
        self.assertNotIn("Rosa Garcia", home.split('data-home-view')[1].split("</section>")[0])

    def test_no_private_list_is_ever_a_subject(self):
        subject_tables = {s["subject_table"] for s in panels.display_sources(self.registry)
                          if s["kind"] != "due"}  # the due table is about no record (decision 0166)
        self.assertFalse(any(self.registry[t].table.private for t in subject_tables))


class StaleTests(ViewsTestCase):
    def test_a_deleted_subject_explains_itself_and_never_shows_another_record(self):
        bo = self.store.create("pets__pets", {"name": "Bo", "species": "dog"})
        self.store.create(WEIGHS, {"pet": bo, "day": "2026-11-18", "weight": 12.5})
        view = self.make()
        self.add(view, source=f"chart:{WEIGHS}:", subject=bo, period="all")
        self.assertIn("12.5", self.page(f"/views/{view}", self.web))
        self.store.delete("pets__pets", bo)
        twin = self.store.create("pets__pets", {"name": "Bo", "species": "dog"})
        self.store.create(WEIGHS, {"pet": twin, "day": "2026-11-18", "weight": 30.2})
        self.assertNotEqual(twin, bo)
        page = self.page(f"/views/{view}", self.web)
        self.assertIn(my_views.GONE_RECORD, page)
        self.assertNotIn("30.2", page)
        self.assertIn(my_views.GONE_RECORD, self.page(f"/views/{view}/edit", self.web))

    def test_a_record_with_the_same_number_but_another_permanent_id_is_not_used(self):
        panel = {"table": "pets__pets", "id": self.rex, "gid": "not-the-same"}
        self.assertIsNone(my_views.find_subject(self.conn, panel))

    def test_a_switched_off_module_explains_itself_and_keeps_the_view(self):
        view = self.make(on_home=True)
        self.chart(view)
        self.table(view)
        self.conn.execute("UPDATE core__modules SET enabled = 0 WHERE name = 'pets'")
        page = self.page(f"/views/{view}", self.web)
        self.assertEqual(page.count(my_views.OFF), 2)
        self.assertIn("A panel that needs a look", self.page("/", self.web))
        self.assertEqual(len(my_views.get(self.conn, view)["panels"]), 2)

    def test_a_column_or_choice_no_longer_declared_explains_itself(self):
        view = self.make()
        self.table(view)
        saved = my_views.get(self.conn, view)
        saved["panels"][0]["columns"] = ["name", "gone_column"]
        self.conn.execute("UPDATE core__views SET panels = ? WHERE id = ?", (json.dumps(saved["panels"]), view))
        self.assertIn(my_views.GONE_CHOICE, self.page(f"/views/{view}", self.web))
        saved["panels"][0].update(columns=["name"], filter={"column": "kind", "op": "is", "value": "no-such-kind"})
        self.conn.execute("UPDATE core__views SET panels = ? WHERE id = ?", (json.dumps(saved["panels"]), view))
        self.assertIn(my_views.GONE_CHOICE, self.page(f"/views/{view}", self.web))
        saved["panels"][0].update(filter={"column": "pet", "op": "is", "value": str(self.rex), "gid": "other"})
        self.conn.execute("UPDATE core__views SET panels = ? WHERE id = ?", (json.dumps(saved["panels"]), view))
        self.assertIn(my_views.GONE_RECORD, self.page(f"/views/{view}", self.web))

    def test_a_view_saved_by_a_newer_program_is_not_guessed_at(self):
        view = self.make()
        self.conn.execute("UPDATE core__views SET version = 99, panels = '[{\"kind\": \"sparkle\"}]' WHERE id = ?",
                          (view,))
        self.conn.execute("UPDATE core__views SET on_home = 1 WHERE id = ?", (view,))
        page = self.page(f"/views/{view}", self.web)
        self.assertIn(my_views.NEWER, page)
        self.assertIn("A panel that needs a look", self.page("/views", self.web))
        self.assertIn("A panel that needs a look", self.page("/", self.web))

    def test_a_removed_declaration_is_not_a_switched_off_one(self):
        view = self.make()
        self.chart(view)
        saved = my_views.get(self.conn, view)
        saved["panels"][0]["table"] = "pets__retired_list"
        self.conn.execute("UPDATE core__views SET panels = ? WHERE id = ?", (json.dumps(saved["panels"]), view))
        self.assertIn(my_views.GONE_SOURCE, self.page(f"/views/{view}", self.web))


class HomeAndPageTests(ViewsTestCase):
    def test_a_pinned_view_is_a_card_on_home_with_open_view(self):
        view = self.make(on_home=True)
        self.chart(view)
        home = self.page("/", self.web)
        self.assertIn(f'href="/views/{view}"', home)
        self.assertIn("Recorded weights · Rex", home)
        self.post(f"/views/{view}/edit", {"name": "Rex this season"})  # unticked: off Home again
        self.assertNotIn("data-home-view", self.page("/", self.web))  # the menu may still list it (decision 0340)

    def test_a_pinned_view_is_an_arrangeable_home_card_keyed_by_its_number(self):
        view = self.make(on_home=True)
        self.chart(view)
        cards = lambda: re.findall(r'data-card="([^"]+)"', self.page("/", self.web))  # noqa: E731
        self.assertIn(f"view:{view}", cards())
        self.assertIn('aria-label="Move Rex this season earlier"', self.page("/?mode=arrange", self.web))
        before = cards().index(f"view:{view}")
        self.post("/arrange-home", {"card": f"view:{view}", "do": "earlier"})
        self.assertEqual(cards().index(f"view:{view}"), before - 1)
        self.post(f"/views/{view}/edit", {"name": "Rex at a glance", "on_home": "1"})  # a rename keeps its place
        self.assertEqual(cards().index(f"view:{view}"), before - 1)
        self.post("/arrange-home", {"card": f"view:{view}", "do": "hide"})
        self.assertNotIn(f"view:{view}", cards())
        self.assertNotIn(f'id="my-view-{view}"', self.page("/", self.web))

    def test_pages_have_no_inline_script_and_the_nav_links_my_views(self):
        view = self.make()
        self.chart(view)
        self.table(view)
        for path in ("/views", f"/views/{view}", f"/views/{view}/edit", f"/views/{view}/add",
                     f"/views/{view}/add?source=table:{TREATMENTS}:", f"/views/{view}/add?source=chart:{WEIGHS}:"):
            page = self.page(path, self.web)
            self.assertNotRegex(page, r"<script(?![^>]*\bsrc=)", path)
            self.assertNotRegex(page, r"\son[a-z]+=", path)
            self.assertRegex(page, r'<a href="/views"[^>]*><svg [^>]*>.*?</svg><span>My views</span></a>', path)

    def test_the_builder_offers_only_declared_sources(self):
        page = self.page(f"/views/{self.make()}/add", self.web)
        offered = re.findall(r'<option value="([^"]+)"', page)
        self.assertIn(f"chart:{WEIGHS}:", offered)
        self.assertIn(f"table:{TREATMENTS}:", offered)
        for source in offered:
            kind, table, _ = source.split(":", 2)
            if kind != "due":  # every list's due dates together names no list (decision 0166)
                self.assertIn(table, self.registry, source)

    def test_the_example_household_has_an_invented_saved_view(self):
        import load_example
        from dashboard.core import modules, records
        folder = self.tmp / "smith"
        load_example.load("smith", folder)
        conn = db.connect(folder / "dashboard.db")
        self.addCleanup(conn.close)
        found, _ = modules.discover(ROOT / "modules")
        store = records.Records(conn, records.build_registry(found))
        saved = my_views.views(conn, home_only=True)
        self.assertEqual([v["name"] for v in saved], ["Rex and the pets' treatments"])
        self.assertEqual([p["kind"] for p in saved[0]["panels"]], ["chart", "table"])
        known = panels.known_tables(found)
        self.assertEqual([panels.check(store, p, known)[1] for p in saved[0]["panels"]], [None, None])
        self.assertEqual(panels.title(store, saved[0]["panels"][0], known), "Recorded weights · Rex")


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:", isolation_level=None)
        self.addCleanup(self.conn.close)
        self.conn.row_factory = sqlite3.Row
        for migration in migrations.load_track(migrations.CORE_TRACK, migrations.CORE_FOLDER):
            for statement in db.split_statements(migration.sql):
                self.conn.execute(statement)

    def test_the_key_is_random_and_a_definition_holds_no_values(self):
        one = my_views.create(self.conn, "Rex")
        two = my_views.create(self.conn, "Rex")
        keys = {my_views.get(self.conn, v)["key"] for v in (one, two)}
        self.assertEqual(len(keys), 2)
        self.assertFalse(any("Rex" in k for k in keys))
        with self.assertRaises(my_views.ViewProblem):
            my_views.change(self.conn, one, panels=[{"kind": "sql", "table": "x"}])
        with self.assertRaises(my_views.ViewProblem):
            my_views.change(self.conn, one, panels=[{"kind": "table", "table": "x", "columns": ["a"] * 2}])
        my_views.change(self.conn, one, panels=[{"kind": "table", "table": "x", "columns": ["a"], "rows": [1, 2],
                                                 "html": "<b>"}])
        self.assertEqual(set(my_views.get(self.conn, one)["panels"][0]), {"kind", "table", "columns", "filter", "sort"})

    def test_a_change_that_changes_nothing_is_not_a_history_line(self):
        view = my_views.create(self.conn, "Rex")
        self.assertIsNone(my_views.change(self.conn, view, name="Rex"))
        self.assertEqual(len(my_views.history(self.conn, view)), 1)


if __name__ == "__main__":
    unittest.main()


class ManyViewsTests(ViewsTestCase):
    """Decision 0340: any number of named views, each with a purpose, listed on the index and in the app menu."""

    def test_a_view_has_a_purpose_shown_on_the_index_and_the_view(self):
        response = self.post("/views/new", {"name": "Family", "purpose": "What the family needs this week"})
        view = int(re.search(r"/views/(\d+)/add", response.headers["Location"]).group(1))
        self.assertEqual(my_views.get(self.conn, view)["purpose"], "What the family needs this week")
        self.assertIn("What the family needs this week", self.page("/views", self.web))
        self.assertIn("What the family needs this week", self.page(f"/views/{view}", self.web))
        saved = self.post(f"/views/{view}/edit", {"name": "Family", "purpose": "Just the weekend"})
        self.assertEqual(my_views.get(self.conn, view)["purpose"], "Just the weekend")
        self.post(f"/views/{view}/undo", {"op": self.op(saved)})
        self.assertEqual(my_views.get(self.conn, view)["purpose"], "What the family needs this week")

    def test_the_purpose_goes_through_the_guard_and_has_a_length(self):
        for purpose in ("Alarm code: 4821", "x" * 101):
            page = self.post("/views/new", {"name": "Family", "purpose": purpose}, status=400).get_data(as_text=True)
            self.assertNotIn("4821", page)
        self.assertEqual(my_views.views(self.conn), [])

    def test_views_are_in_the_app_menu_and_a_household_may_have_twenty(self):
        names = [f"Pet {n}" for n in range(my_views.MAX_VIEWS)]
        for name in names:
            self.make(name)
        menu = self.page("/", self.web).split('class="nav-views"')[1].split("</details>")[0]
        for name in names:
            self.assertIn(name, menu)
        again = self.post("/views/new", {"name": "One too many"}, status=400).get_data(as_text=True)
        self.assertIn("the most there can be", again)
        self.assertEqual(len(my_views.views(self.conn)), 20)

    def test_a_view_made_before_purpose_existed_keeps_working(self):
        view = my_views.create(self.conn, "Older view")
        self.conn.execute("UPDATE core__views SET purpose = '' WHERE id = ?", (view,))
        self.assertEqual(my_views.get(self.conn, view)["purpose"], "")
        old = self.conn.execute("SELECT id FROM core__audit WHERE record_id = ? AND table_name = 'core__views'",
                                (view,)).fetchone()["id"]
        self.conn.execute("UPDATE core__audit SET after = ? WHERE id = ?",
                          ('{"name": "Older view", "on_home": false, "panels": []}', old))
        op = my_views.change(self.conn, view, name="Newer name")
        self.assertTrue(my_views.undo(self.conn, view, op))
        self.assertEqual(my_views.get(self.conn, view)["name"], "Older view")

    def test_views_are_in_no_export_and_no_list_a_helper_can_read(self):
        """Decisions 0340 and 0342: a view is the household's own page, so no export or helper read carries it."""
        import io
        import zipfile
        from dashboard.core import export
        my_views.create(self.conn, "Zebra family view", purpose="Zebra purpose line")
        raw = export.build(self.conn, self.registry, "0.0.0")
        with zipfile.ZipFile(io.BytesIO(raw)) as zipped:
            for name in zipped.namelist():
                self.assertNotIn("views", name)
                self.assertNotIn(b"Zebra", zipped.read(name), name)
        self.assertNotIn("core__views", self.registry, "no list a helper may be given is a view")


class WhoSeesItTests(ViewsTestCase):
    """Decision 0342: a Household or Only me mark; both behave the same today. Whole lists have an owner instead (0375)."""

    def test_the_mark_starts_as_household_and_is_chosen_on_make_and_change(self):
        old = self.make("Made without a choice")
        self.assertEqual(my_views.get(self.conn, old)["who"], "household")
        response = self.post("/views/new", {"name": "Mine", "who": "only_me"})
        mine = int(re.search(r"/views/(\d+)/add", response.headers["Location"]).group(1))
        self.assertEqual(my_views.get(self.conn, mine)["who"], "only_me")
        index = self.page("/views", self.web)
        self.assertIn("Only me", index)
        self.assertIn("Household", index)
        self.assertIn("Who sees it: Only me", self.page(f"/views/{mine}", self.web))
        saved = self.post(f"/views/{old}/edit", {"name": "Made without a choice", "who": "only_me"})
        self.assertEqual(my_views.get(self.conn, old)["who"], "only_me")
        self.post(f"/views/{old}/undo", {"op": self.op(saved)})
        self.assertEqual(my_views.get(self.conn, old)["who"], "household")

    def test_only_the_two_marks_are_kept_and_the_page_says_the_truth_about_them(self):
        self.post("/views/new", {"name": "Odd", "who": "everyone"}, status=400)
        self.assertEqual(my_views.views(self.conn), [])
        page = self.page("/views", self.web)
        self.assertIn("Only me is a mark for now", page)
        self.assertIn("Who sees each list", page)
        view = self.make("Plain")
        self.post(f"/views/{view}/edit", {"name": "Plain", "who": "nobody"}, status=400)
        self.assertEqual(my_views.get(self.conn, view)["who"], "household")

    def test_both_marks_show_the_same_content_on_this_computer(self):
        a, b = self.make("Alpha"), self.make("Beta")
        my_views.change(self.conn, b, who="only_me")
        for view in (a, b):
            my_views.change(self.conn, view, panels=[{"kind": "card", "table": "", "key": "things-to-do"}])
        pages = [re.sub(r"Alpha|Beta|Household|Only me", "", main_part(self.page(f"/views/{v}", self.web))) for v in (a, b)]
        self.assertEqual(re.sub(r"/views/\d+", "", pages[0]), re.sub(r"/views/\d+", "", pages[1]))

    def test_the_mark_is_in_no_export(self):
        import io
        import zipfile
        from dashboard.core import export
        my_views.create(self.conn, "Zebra", who="only_me")
        with zipfile.ZipFile(io.BytesIO(export.build(self.conn, self.registry, "0.0.0"))) as zipped:
            for name in zipped.namelist():
                self.assertNotIn(b"only_me", zipped.read(name), name)
