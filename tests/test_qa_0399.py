"""Tests for the fourth check before desktop 2.0 (decision 0399), made by walking the journeys: programmer words stay out of every page, help page, label and message; Save says what it saved; times are this computer's own; Not yet comes back in a month; and a chart lists the household's notes."""
import ast
import os
import re
import time
import tomllib
import unittest
from datetime import date

from support import ROOT, freeze_today
from test_qa_0396 import BASE, SmithCase
from test_receipt_review import CONTEXT, ReceiptTestCase
from dashboard.core import csv_bring_in, dates, modules, questions, records, startup, units
from dashboard.errors import with_label

APP = ROOT / "src" / "dashboard"
# Words a household never needs. "Cache-Control" and SQL are not said to anybody; see `said_in_code`.
BANNED = re.compile(
    r"\b(sqlite|traceback|json|migrations?|schemas?|endpoints?|tokens?|hash(es|ed)?|caches?|cached|quer(y|ies)|null|"
    r"boolean|exceptions?|regex|payload|localhost|csrf|databases?|toml|invalid|illegal|you must|adr|decisions? \d{2,4})\b"
    r"|\(0\d{3}\)", re.IGNORECASE)
AMERICAN = re.compile(r"\b(colou?r(?<!colour)s?|organiz\w+|recogniz\w+|canceled|customiz\w+|favorites?|synchroniz\w+|centers?|"
                      r"license[ds]?|gray|neighbors?)\b", re.IGNORECASE)
# Read by a program, an assistant or a module's author, never by a household on a page.
FOR_PROGRAMS = ("connector/", "web/api", "web/helper_guide.py", "web/tls_door.py", "core/schema", "core/modules.py",
                "core/prompts.py", "core/fraud_guard.py", "core/country_packs.py", "core/pack_layers.py", "core/seasonal.py", "core/proposals")
ALLOWED = {  # each with its reason
    "manifest.json": "the name of a file in the export",
    "nothing here says what you must take": "a promise, not an order",
    "its sqlite is": "said to whoever has to update Python",
    "applied database change": "the program's own log",
    "aria-invalid": "a mark for a screen reader, not words",
    "get /api/v1/openapi.json lists": "said to a program",
    "its tables.toml describes": "a module's author", "a migration ends with": "a module's author",
    "migrations skip a number": "a module's author", "migration file": "a module's author",
    "migrations have two files": "a module's author", "its migrations do not create": "a module's author",
}
SQL = re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE FROM|CREATE|ALTER|PRAGMA|WHERE|IS NULL|IS NOT NULL|JOIN|ORDER BY|ASC)\b")


def blank(found) -> str:
    return re.sub(r"[^\n]", " ", found.group(0))


def said_in_page(source: str) -> list[str]:
    """The words of a template: its text, the names and hints in its tags, and sentences given to a macro."""
    source = re.sub(r"\{#.*?#\}|<!--.*?-->", blank, source, flags=re.S)
    given = [a or b for tag in re.findall(r"\{[{%].*?[}%]\}", source, re.S)
             for a, b in re.findall(r'"([^"\n]*)"|\'([^\'\n]*)\'', tag)]
    source = re.sub(r"\{%.*?%\}|<(script|style)\b.*?</\1>", blank, source, flags=re.S)
    source = re.sub(r"\{\{.*?\}\}", "…", source, flags=re.S)
    named = re.findall(r'\b(?:placeholder|title|aria-label|alt)="([^"]*)"', source)
    return [t for t in given if " " in t] + named + re.sub(r"</?(?:b|strong|em|a|span|code)\b[^>]*>", "", source
                                                           ).replace(">", "<").split("<")[::2]


def said_in_code(source: str) -> list[str]:
    """The sentences in a Python file: strings with a space that are not a docstring and not a question to the data."""
    tree, found = ast.parse(source), []
    skip = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Expr)}
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            skip.update(id(part) for part in node.values)
            found.append("".join(p.value if isinstance(p, ast.Constant) else "…" for p in node.values))
    found += [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
              and id(n) not in skip]
    return [t for t in found if " " in t.strip() and not SQL.search(t) and not t.lstrip().startswith("<")]


def said_in_labels(value, key: str = "") -> list[str]:
    if isinstance(value, dict):
        return [t for k, v in value.items() for t in said_in_labels(v, k)]
    if isinstance(value, list):
        return [t for v in value for t in said_in_labels(v, key)]
    return [value] if isinstance(value, str) else []


def household_words():
    for path in sorted(APP.rglob("*.html")):
        yield path, said_in_page(path.read_text(encoding="utf-8"))
    for path in sorted(APP.rglob("*.py")):
        if not path.relative_to(APP).as_posix().startswith(FOR_PROGRAMS):
            yield path, said_in_code(path.read_text(encoding="utf-8"))
    for name in ("labels", "prompts", "sheets", "module"):
        for path in sorted((ROOT / "modules").glob(f"*/{name}.toml")):
            yield path, said_in_labels(tomllib.loads(path.read_text(encoding="utf-8")))


class WordingTests(unittest.TestCase):
    def test_no_programmer_words_blame_or_american_spelling_reach_a_household(self):
        found, read = [], 0
        for path, words in household_words():
            for text in words:
                read += 1
                plain = " ".join(text.split())
                for word in ALLOWED:
                    plain = re.sub(re.escape(word), "", plain, flags=re.IGNORECASE)
                hit = BANNED.search(plain) or AMERICAN.search(plain)
                if hit:
                    found.append(f"{path.relative_to(ROOT).as_posix()}: {hit.group(0)!r} in {' '.join(text.split())[:140]!r}")
        self.assertEqual(found, [], "Say it in household words, or add it to ALLOWED with the reason.")
        self.assertGreater(read, 5000, "the pages, labels and messages were really read")

    def test_the_check_sees_a_banned_word_in_each_kind_of_place(self):
        page = said_in_page('<p class="help">Bad <b>token</b> {{ x("no such schema") }}</p><a title="JSON file">x</a>')
        for word in ("token", "schema", "JSON"):
            self.assertTrue(any(BANNED.search(t) and word in t for t in page), (word, page))
        self.assertTrue(BANNED.search(said_in_code('"""The cache."""\nraise E(f"The cache of {x} is old")')[0]))
        self.assertEqual(said_in_code('"""The cache."""'), [])
        self.assertTrue(BANNED.search("as decided (0123)"))
        self.assertFalse(BANNED.search("Restore a copy from 0400 000 001"))

    def test_a_whole_sentence_is_not_put_after_the_fields_name(self):
        self.assertEqual(with_label("Name", "is required."), "Name is required.")
        self.assertEqual(with_label("Date", "Is this on order?"), "Is this on order?")

    def test_units_are_written_as_units(self):
        found, _ = modules.discover(ROOT / "modules")
        choices = next(m for m in found if m.name == "pet_feeding").tables["servings"].columns["unit"].choices
        self.assertEqual([c.label for c in choices][:2], ["g", "ml"])
        self.assertEqual((units.unit_for(1, "bars"), units.unit_for(2, "bars")), ("bar", "bars"))


class ClockTests(unittest.TestCase):
    @unittest.skipUnless(hasattr(time, "tzset"), "this computer's time zone cannot be changed in a test")
    def test_a_saved_time_is_told_on_this_computers_clock(self):
        before = os.environ.get("TZ")

        def back():
            os.environ.pop("TZ", None) if before is None else os.environ.update(TZ=before)
            time.tzset()
        self.addCleanup(back)
        os.environ["TZ"] = "AEST-10"  # ten hours ahead of UTC, with no list of zones needed
        time.tzset()
        self.assertEqual(dates.saved_day("2026-11-26T20:15:00+00:00"), "2026-11-27")
        self.assertEqual(dates.saved_at("2026-11-26T20:15:00+00:00").strftime("%H:%M"), "06:15")
        self.assertEqual(dates.saved_day("2026-11-26T20:15:00"), "2026-11-26", "one with no zone is local already")
        self.assertEqual(dates.saved_day("not a time"), "not a time")


class SavedMessageTests(SmithCase):
    def setUp(self):
        super().setUp()
        self.csrf = self.app.config["CSRF_TOKEN"]
        self.registry = records.build_registry(startup.prepare(self.data, ROOT / "modules").loaded)
        self.store = records.Records(self.conn, self.registry)

    def save(self, table, **values):
        response = self.client.post(f"/t/{table}/new", data=dict(values, _csrf=self.csrf), base_url=BASE)
        self.assertEqual(response.status_code, 302, response.get_data(as_text=True)[:200])
        return response.headers["Location"]

    def test_save_says_what_was_saved_and_where(self):
        page = self.page(self.save("stock__items", name="Lentils", unit="kg"))
        self.assertIn("Saved &#34;Lentils&#34; in Stock items.", page)
        self.assertRegex(page, r'data-just-added>[^<]*<a href="/t/stock__items/\d+">Open it</a>')
        self.assertNotIn("data-just-added", self.page("/t/stock__items?added=stock__items:99999"))
        self.assertNotIn("data-just-added", self.page("/t/stock__items?added=nothing:1"))

    def test_a_private_lists_entry_is_not_named(self):
        private = next(i for i in self.registry.values() if i.table.private and self.conn.execute(
            f"SELECT 1 FROM {i.name} WHERE deleted_at IS NULL").fetchone())
        number = self.conn.execute(f"SELECT MIN(id) FROM {private.name} WHERE deleted_at IS NULL").fetchone()[0]
        page = self.page(f"/?added={private.name}:{number}")
        self.assertRegex(page, r"data-just-added>Saved in [^<\"]+\. <a")

    def test_restore_says_so(self):
        item = self.store.create("stock__items", {"name": "Lentils", "unit": "kg"})
        self.store.delete("stock__items", item)
        response = self.client.post(f"/t/stock__items/{item}/restore", data={"_csrf": self.csrf}, base_url=BASE)
        self.assertIn("Restored. It is back in its list", self.page(response.headers["Location"]))

    def test_using_from_a_batch_fills_in_its_item(self):
        lot = self.conn.execute("SELECT id, item FROM stock__lots WHERE deleted_at IS NULL LIMIT 1").fetchone()
        page = self.page(f"/t/stock__movements/new?lot={lot['id']}")
        self.assertRegex(page, rf'<option value="{lot["item"]}"[^>]* selected')

    def test_food_bars_list_the_notes_of_the_days_they_show(self):
        def bars():
            return self.page("/bars/pet_feeding__servings/food?subject=2&by=week")
        self.assertIn("Add a note to this chart", bars())
        self.assertNotIn("Different kibble", bars())
        self.save("pets__chart_notes", pet="2", from_day="20/11/26", note="Different kibble")
        self.assertRegex(bars(), r"data-own-notes>(?s:.)*20/11/26:</span> Different kibble")

    def test_the_link_the_program_fills_in_is_not_offered_for_bringing_in(self):
        info = self.registry["pet_feeding__servings"]
        self.assertNotIn(info.table.takes_from["link"], [c.name for c in csv_bring_in.fields(self.store, info)])


class NotYetTests(SmithCase):
    def test_not_yet_comes_back_in_a_month(self):
        today = freeze_today(self, date(2026, 12, 1))
        self.assertEqual(questions.not_yet_again(today), "2027-01-01")


class ReviewWordsTests(ReceiptTestCase):
    def test_a_receipt_partly_accepted_is_not_said_to_have_added_nothing(self):
        result = self.send([self.bought(self.beans, 2), self.line()], context=CONTEXT)
        self.assertIn("Nothing has been added.", self.page())
        self.post(f"/review/{result['proposals'][0]['id']}/accept")
        page = self.page()
        self.assertIn("1 row added already.", page)
        self.assertNotIn("Nothing has been added.", page)
        self.assertNotIn("Accept ticked", page)


if __name__ == "__main__":
    unittest.main()
