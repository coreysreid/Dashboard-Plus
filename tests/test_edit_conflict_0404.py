"""Tests for two people editing one record (decision 0404): the second save asks, and nobody's change is lost."""
import re
import threading
import unittest
from functools import partial
from html import unescape

from dashboard.core import db, records, settings, startup
from dashboard.web import edit_conflict
from dashboard.web.app import create_app
from tests.support import ROOT, TempDirTestCase

BASE = "http://127.0.0.1:5123"


class EditConflictTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.report = startup.prepare(self.tmp / "data", ROOT / "modules")
        self.conn = db.connect(self.tmp / "data" / "dashboard.db")
        self.addCleanup(self.conn.close)
        settings.put(self.conn, "setup.done", True)
        self.store = records.Records(self.conn, records.build_registry(self.report.loaded))
        self.app = create_app("t", lambda: None, self.report, data_dir=self.tmp / "data", session_key="k")
        self.app.testing = True
        self.app.config["PORT"] = 5123
        self.client = self.browser()
        self.person = self.store.create("people__people", {"name": "Ana", "notes": "First"})

    def browser(self):
        client = self.app.test_client()
        client.get, client.post = partial(client.get, base_url=BASE), partial(client.post, base_url=BASE)
        client.get("/?key=k")
        return client

    def page(self, path):
        return unescape(self.client.get(path).get_data(as_text=True))

    def form(self, table, record_id, show=False):
        """Every answer the edit form would send, read from the page itself."""
        path = f"/t/{table}/{record_id}"
        if show:
            text = self.client.post(path + "/show", data={"_csrf": self.app.config["CSRF_TOKEN"]}).get_data(as_text=True)
        else:
            text = self.client.get(path + "?mode=edit").get_data(as_text=True)
        return self.read(text)

    def read(self, text):
        body = text.split('id="record-form"', 1)[1].split("</form>", 1)[0]
        found = {}
        for tag in re.findall(r"<input[^>]*>", body):
            name, value = re.search(r' name="([^"]*)"', tag), re.search(r' value="([^"]*)"', tag)
            if not name or ('type="checkbox"' in tag or 'type="radio"' in tag) and " checked" not in tag:
                continue
            found.setdefault(name[1], []).append(unescape(value[1]) if value else "")
        for name, words in re.findall(r'<textarea[^>]* name="([^"]*)"[^>]*>(.*?)</textarea>', body, re.S):
            found[name] = [unescape(words)]
        for name, options in re.findall(r'<select[^>]* name="([^"]*)"[^>]*>(.*?)</select>', body, re.S):
            chosen = [v for v, rest in re.findall(r'<option value="([^"]*)"([^>]*)>', options) if "selected" in rest]
            found[name] = chosen or [""]
        return found

    def save(self, table, record_id, form, **changes):
        return self.client.post(f"/t/{table}/{record_id}", data={**form, **changes})

    def note(self):
        return self.store.get("people__people", self.person)["notes"]

    def test_the_second_save_asks_and_the_first_is_kept(self):
        one, two = self.form("people__people", self.person), self.form("people__people", self.person)
        self.assertEqual(self.save("people__people", self.person, one, notes="From one").status_code, 302)
        answer = self.save("people__people", self.person, two, notes="From two")
        text = unescape(answer.get_data(as_text=True))
        self.assertEqual(answer.status_code, 409)
        self.assertEqual(self.note(), "From one")
        self.assertIn("Nothing is saved yet. This record was changed while you had it open.", text)
        self.assertIn("saved now is “From one”; you typed “From two”", text)
        again = self.read(answer.get_data(as_text=True))
        self.assertEqual(again["notes"], ["From two"])  # nothing typed is lost
        self.assertEqual(self.save("people__people", self.person, again).status_code, 302)  # asked once, then saved
        self.assertEqual(self.note(), "From two")

    def test_different_answers_are_both_kept(self):
        one, two = self.form("people__people", self.person), self.form("people__people", self.person)
        self.save("people__people", self.person, one, notes="From one")
        answer = self.save("people__people", self.person, two, name="Ana B")
        text = unescape(answer.get_data(as_text=True))
        self.assertEqual(answer.status_code, 409)
        self.assertIn("Their change is kept in the form below for: Notes", text)
        self.save("people__people", self.person, self.read(answer.get_data(as_text=True)))
        saved = self.store.get("people__people", self.person)
        self.assertEqual((saved["name"], saved["notes"]), ("Ana B", "From one"))

    def test_a_third_change_while_the_question_is_open_is_asked_again(self):
        two = self.form("people__people", self.person)
        self.store.update("people__people", self.person, {"notes": "One"})
        again = self.read(self.save("people__people", self.person, two, notes="Two").get_data(as_text=True))
        self.store.update("people__people", self.person, {"notes": "Three"})
        self.assertEqual(self.save("people__people", self.person, again).status_code, 409)
        self.assertEqual(self.note(), "Three")

    def test_a_mistake_put_right_is_still_checked(self):
        two = self.form("people__people", self.person)
        self.store.update("people__people", self.person, {"notes": "One"})
        refused = self.save("people__people", self.person, two, name="", notes="Two")
        self.assertEqual(refused.status_code, 422)
        answer = self.save("people__people", self.person, self.read(refused.get_data(as_text=True)), name="Ana")
        self.assertEqual(answer.status_code, 409)
        self.assertEqual(self.note(), "One")

    def test_no_question_for_a_double_press_or_the_same_answer(self):
        one = self.form("people__people", self.person)
        for _ in range(2):
            self.assertEqual(self.save("people__people", self.person, one, notes="Same").status_code, 302)

    def test_saving_right_after_opening_never_asks(self):
        """An item's amounts, choices and links read back from the form as the same answers: no false alarm."""
        item = self.store.create("stock__items", {"name": "Rice", "category": "pantry", "quantity": "2.50", "unit": "kg"})
        form = self.form("stock__items", item)
        self.assertEqual(self.save("stock__items", item, form, name="Rice, white").status_code, 302)
        self.assertEqual(self.store.get("stock__items", item)["name"], "Rice, white")

    def test_a_private_answer_is_never_written_on_the_page(self):
        table = "home_inventory__belongings"
        thing = self.store.create(table, {"name": "Drill", "serial": "OLD-MADE-UP"})
        opened = self.form(table, thing)
        self.assertEqual(opened["_keep_private"], ["serial"])
        shown = {k: v for k, v in opened.items() if k != "_keep_private"}  # what Show leaves in the form
        self.store.update(table, thing, {"serial": "NEW-MADE-UP"})
        answer = self.save(table, thing, shown, serial="TYPED-MADE-UP")
        text = answer.get_data(as_text=True)
        self.assertEqual(answer.status_code, 409)
        self.assertIn("a private detail", text)
        self.assertNotIn("NEW-MADE-UP", text)
        kept = self.save(table, thing, shown, serial="OLD-MADE-UP")  # opened with Show, not changed
        self.assertNotIn("NEW-MADE-UP", kept.get_data(as_text=True))
        self.assertEqual(self.save(table, thing, self.read(kept.get_data(as_text=True))).status_code, 302)
        self.assertEqual(self.store.get(table, thing)["serial"], "NEW-MADE-UP")

    def test_the_marks_on_the_page_say_nothing_about_the_answers(self):
        marks = self.form("people__people", self.person)["_opened"][0]
        self.assertNotIn("First", marks)
        with self.app.test_request_context():
            info, record = self.store.registry["people__people"], self.store.get("people__people", self.person)
            before = edit_conflict.opened(self.store, info, record)
            self.app.config["CSRF_TOKEN"] = "another run"
            self.assertNotEqual(before, edit_conflict.opened(self.store, info, record))

    def test_a_change_between_the_check_and_the_save_is_refused(self):
        seen = self.store.get("people__people", self.person)
        self.store.update("people__people", self.person, {"notes": "One"})
        with self.assertRaises(records.RecordChanged):
            self.store.update("people__people", self.person, {"notes": "Two"}, seen=seen)
        self.assertEqual(self.note(), "One")
        self.store.update("people__people", self.person, {"name": "Ana B"}, seen=seen)  # another answer: no clash

    def test_people_saving_at_the_same_moment_never_overwrite_silently(self):
        clients = [self.browser() for _ in range(6)]
        form, gate, codes = self.form("people__people", self.person), threading.Barrier(6), []

        def press(n):
            gate.wait()
            codes.append(clients[n].post(f"/t/people__people/{self.person}", data={**form, "notes": f"P{n}"}).status_code)
        threads = [threading.Thread(target=press, args=(n,)) for n in range(6)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(sorted(codes), [302] + [409] * 5)

    def test_a_place_renamed_by_somebody_else_is_not_renamed_back(self):
        place = self.store.create("stock__places", {"name": "Pantry"})
        page = self.page(f"/set-up-home/places/{place}")
        marks = re.search(r'name="_opened" value="([^"]*)"', page)[1]
        self.store.update("stock__places", place, {"name": "Larder"})
        send = {"_csrf": self.app.config["CSRF_TOKEN"], "inside": "", "_opened": marks}
        answer = self.client.post(f"/set-up-home/places/{place}", data={**send, "name": "Cellar"})
        self.assertEqual(answer.status_code, 409)
        self.assertIn("Nothing was changed. Larder was renamed or moved", unescape(answer.get_data(as_text=True)))
        self.assertEqual(self.store.get("stock__places", place)["name"], "Larder")

    def test_every_form_that_saves_a_whole_record_carries_the_marks(self):
        folder = ROOT / "src" / "dashboard" / "web" / "templates"
        for path in folder.rglob("*.html"):
            for form in re.findall(r"<form[^>]*>.*?</form>", path.read_text(encoding="utf-8"), re.S):
                if re.search(r'action="/set-up-home/places/\{\{ p\.id \}\}"|id="record-form"', form):
                    self.assertIn('name="_opened"', form, path.name)


if __name__ == "__main__":
    unittest.main()
