"""Tests for the printing choices (decision 0383): Print detailed on a view, private Notes on a sheet, and the detailed health download: each names what it adds before anything is read, asks every time, and never shows a list this person cannot see."""
import io
import json
import zipfile
from datetime import date

from test_owners_groups_0375 import OwnersTestCase
from test_users_password_0367 import GOOD, OTHER
from dashboard.core import export, my_views, users_owners as owning

INFO, PEOPLE, VISITS = "people__important_info", "people__people", "pets__vet_visits"
DETAIL, NOTE = "Quokka allergy, invented", "Invented note: spare key story"


class PrintingTestCase(OwnersTestCase):
    def setUp(self):
        super().setUp()
        self.app.config["TODAY"] = lambda: date(2026, 6, 1)
        self.person = self.store.create(PEOPLE, {"name": "Sofia Garcia", "lives_here": True, "phone": "555 0100",
                                                 "notes": NOTE})
        self.info = self.store.create(INFO, {"person": self.person, "kind": "allergy", "detail": DETAIL})

    def text(self, answer, status=200):
        self.assertEqual(answer.status_code, status)
        return answer.get_data(as_text=True)


class ViewTests(PrintingTestCase):
    def setUp(self):
        super().setUp()
        self.view = my_views.create(self.conn, "For the carer", panels=[
            {"kind": "table", "table": INFO, "columns": ["person", "kind", "detail"], "filter": None,
             "sort": {"column": "id", "desc": True}}])

    def test_it_names_what_is_added_reads_nothing_first_and_then_shows_it(self):
        page = self.see(self.rosa, f"/views/{self.view}")
        self.assertIn("data-print-detailed", page)
        self.assertNotIn(DETAIL, page)
        asked = self.text(self.press(self.rosa, f"/views/{self.view}/print"))
        self.assertIn("(Important details)", asked)
        self.assertNotIn(DETAIL, asked)
        answer = self.press(self.rosa, f"/views/{self.view}/print", confirm="yes")
        page = self.text(answer)
        self.assertEqual(answer.headers["Cache-Control"], "no-store")
        self.assertIn(DETAIL, page)
        self.assertIn("This page includes private details", page)
        self.assertNotIn(DETAIL, self.see(self.rosa, f"/views/{self.view}"))

    def test_a_view_with_nothing_private_has_no_such_button(self):
        plain = my_views.create(self.conn, "Phones", panels=[
            {"kind": "table", "table": PEOPLE, "columns": ["name", "phone"], "filter": None,
             "sort": {"column": "id", "desc": True}}])
        self.assertNotIn("data-print-detailed", self.see(self.rosa, f"/views/{plain}"))
        self.assertEqual(self.press(self.rosa, f"/views/{plain}/print", confirm="yes").status_code, 302)

    def test_nobody_prints_a_list_that_is_not_theirs_to_see(self):
        self.give(INFO, (owning.PERSON, self.rosa))
        answer = self.press(self.leo, f"/views/{self.view}/print", confirm="yes")
        self.assertNotIn(DETAIL, answer.get_data(as_text=True))
        self.assertIn(DETAIL, self.text(self.press(self.rosa, f"/views/{self.view}/print", confirm="yes")))


class NotesViewTests(PrintingTestCase):
    def test_private_notes_need_a_tick_of_their_own(self):
        found = next(i for i in self.registry.values() if i.name.startswith("stock__") and not i.table.private
                     and "notes" in i.table.columns and i.table.columns["notes"].sensitive
                     and i.table.columns["notes"].type == "text")
        from dashboard.web import my_view_panels as panels
        panel = {"kind": "table", "table": found.name, "columns": ["notes"], "filter": None,
                 "sort": {"column": "id", "desc": True}}
        self.view = my_views.create(self.conn, "Notes", panels=[panel])
        said = panels.printable(self.store, [panel], {found.name})
        self.assertEqual((said["details"], [n[:2] for n in said["notes"]]), ([], [(found.name, "notes")]))
        asked = self.text(self.press(self.rosa, f"/views/{self.view}/print"))
        self.assertRegex(asked, r'<input type="checkbox" name="notes" value="yes">\s*Also print private Notes')


class SheetNotesTests(PrintingTestCase):
    SHEET = "/sheet/people/emergency"

    def test_notes_are_left_off_until_asked_for_and_confirmed(self):
        page = self.see(self.rosa, self.SHEET)
        self.assertIn("data-add-notes", page)
        self.assertNotIn(NOTE, page)
        asked = self.text(self.press(self.rosa, self.SHEET, notes="yes"))
        self.assertIn("data-notes-warning", asked)
        self.assertIn("Notes (People)", asked)
        self.assertNotIn(NOTE, asked)
        page = self.text(self.press(self.rosa, self.SHEET, notes="yes", confirm="yes"))
        self.assertIn(NOTE, page)
        self.assertIn("Notes (private)", page)
        self.assertIn("This sheet includes private Notes", page)
        self.assertNotIn(NOTE, self.see(self.rosa, self.SHEET))

    def test_a_sheet_with_private_details_has_an_unticked_tick(self):
        sheet = "/sheet/people/emergency_medical"
        choice = self.see(self.rosa, sheet)
        self.assertIn('<input type="checkbox" name="notes" value="yes">', choice)
        self.assertNotIn(NOTE, self.text(self.press(self.rosa, sheet, version="detailed", confirm="yes")))
        self.assertNotIn(NOTE, self.text(self.press(self.rosa, sheet, version="redacted", notes="yes", confirm="yes")))
        page = self.text(self.press(self.rosa, sheet, version="detailed", notes="yes", confirm="yes"))
        self.assertIn(NOTE, page)
        self.assertIn(DETAIL, page)

    def test_an_address_alone_never_opens_notes(self):
        self.assertNotIn(NOTE, self.see(self.rosa, self.SHEET + "?notes=yes&confirm=yes"))


class HealthExportTests(PrintingTestCase):
    HREF = "/settings/export/health"

    def files(self, data):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            return {n: archive.read(n).decode("utf-8-sig") for n in archive.namelist()}

    def yes(self, by, password, lists=(INFO,), uid=None):
        return self.press(uid or by, self.HREF, answer="yes", by=by, password=password, list=list(lists))

    def lines(self):
        return self.conn.execute("SELECT actor, after FROM core__audit WHERE action = 'export_health'").fetchall()

    def test_it_needs_a_tick_and_then_a_password_every_time(self):
        page = self.see(self.rosa, "/settings/export")
        self.assertIn(f'name="list" value="{INFO}">', page)
        self.assertEqual(self.press(self.rosa, self.HREF).status_code, 422)
        asked = self.text(self.press(self.rosa, self.HREF, list=INFO))
        self.assertIn("Who is saying yes?", asked)
        self.assertNotIn(DETAIL, asked)
        for by, password in ((self.rosa, "wrong password here"), (self.leo, OTHER), ("", ""), (self.rosa, "")):
            answer = self.yes(by, password, uid=self.rosa)
            self.assertEqual((answer.status_code, answer.mimetype), (422, "text/html"))
        self.assertEqual(self.lines(), [])
        answer = self.yes(self.rosa, GOOD)
        self.assertEqual((answer.status_code, answer.mimetype), (200, "application/zip"))
        found = self.files(answer.data)
        self.assertEqual(sorted(found), ["README.txt", "manifest.json", f"{INFO}.csv"])
        self.assertIn(DETAIL, found[f"{INFO}.csv"])
        self.assertIn("Rosa Garcia said yes", found["README.txt"])
        line, = self.lines()
        self.assertEqual((line[0], json.loads(line[1])["health_lists"]), (f"user:{self.rosa}", [INFO]))
        self.assertNotIn(DETAIL, line[1])
        self.assertIn("Rosa Garcia said yes: Important details", self.see(self.rosa, "/settings/export"))
        self.assertIn("Who is saying yes?", self.text(self.press(self.rosa, self.HREF, list=INFO)))

    def test_an_ordinary_export_never_has_private_health_details(self):
        for private in (False, True):
            for health in (False, True):
                data = export.build(self.conn, self.registry, "test", include_health=health, include_private=private)
                self.assertNotIn(DETAIL, "".join(self.files(data).values()), (private, health))

    def test_only_who_looks_after_a_list_says_yes_and_nobody_else_sees_it(self):
        self.give(INFO, (owning.PERSON, self.rosa))
        self.assertNotIn(INFO, self.see(self.leo, "/settings/export"))
        self.assertEqual(self.press(self.leo, self.HREF, list=INFO).status_code, 422)
        self.assertEqual(self.yes(self.leo, OTHER).status_code, 422)
        self.assertEqual([p["uid"] for p in export.health_approvers(self.conn, self.registry, [INFO])], [self.rosa])
        self.assertEqual(self.yes(self.rosa, GOOD).status_code, 200)
        self.assertNotIn("data-health-done", self.see(self.leo, "/settings/export"))

    def test_private_history_is_not_offered(self):
        for info in self.registry.values():
            if info.table.private:
                self.assertNotIn(info.name, [i.name for i in export.health_lists(self.registry)])
        answer = self.press(self.rosa, self.HREF, answer="yes", by=self.rosa, password=GOOD, list=[INFO, "stock__items"])
        self.assertEqual(answer.status_code, 422)

    def test_with_no_password_it_leads_to_setting_one(self):
        self.conn.execute("DELETE FROM core__passwords")
        self.conn.commit()
        from dashboard.core import users_password
        self.assertEqual(export.health_approvers(self.conn, self.registry, [INFO]), [])
        self.assertFalse(users_password.any_set(self.conn))
