"""Tests for dragging a card into place (decision 0227): before another card or at the end, hidden and absent cards keep their places, a drop on itself or before a card gone since changes nothing, one history line, the script only in arrange mode, and the buttons still there."""
import json
import sqlite3
import unittest

from support import ROOT
from test_arrange_home_0153 import keys
from test_bar_charts import BASE, BarsTestCase
from dashboard.core import db, migrations, page_layouts

PETS = page_layouts.record_kind("pets__pets")
SCRIPT = ROOT / "src" / "dashboard" / "web" / "static" / "arrange-drag.js"


class PlaceTests(unittest.TestCase):
    DEFAULTS = [("summary", 2), ("chart:w", 2), ("timeline", 1), ("details", 1), ("history", 1)]

    def setUp(self):
        self.conn = sqlite3.connect(":memory:", isolation_level=None)
        self.addCleanup(self.conn.close)
        self.conn.row_factory = sqlite3.Row
        for migration in migrations.load_track(migrations.CORE_TRACK, migrations.CORE_FOLDER):
            for statement in db.split_statements(migration.sql):
                self.conn.execute(statement)

    def order(self, defaults=None, hidden=False):
        return [c["key"] for c in page_layouts.arrange(defaults or self.DEFAULTS, page_layouts.saved(self.conn, PETS))
                if c["hidden"] == hidden]

    def place(self, key, before, defaults=None):
        return page_layouts.change(self.conn, PETS, defaults or self.DEFAULTS, key, before=before)

    def test_a_card_goes_just_before_another_or_to_the_end(self):
        self.assertTrue(self.place("history", "chart:w"))
        self.assertEqual(self.order(), ["summary", "history", "chart:w", "timeline", "details"])
        self.assertTrue(self.place("summary", ""))
        self.assertEqual(self.order(), ["history", "chart:w", "timeline", "details", "summary"])
        self.assertTrue(self.place("details", "history"))
        self.assertEqual(self.order(), ["details", "history", "chart:w", "timeline", "summary"])

    def test_a_drop_where_it_already_is_changes_nothing(self):
        self.assertFalse(self.place("timeline", "details"))  # timeline is already just before details
        self.assertFalse(self.place("history", ""))  # history is already last
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__audit").fetchone()[0], 0)

    def test_hidden_and_absent_cards_keep_their_places(self):
        page_layouts.change(self.conn, PETS, self.DEFAULTS, "timeline", hidden=True)
        self.place("summary", "")
        self.assertEqual(self.order(), ["chart:w", "details", "history", "summary"])
        page_layouts.change(self.conn, PETS, self.DEFAULTS, "timeline", hidden=False)
        self.assertEqual(self.order(), ["chart:w", "timeline", "details", "history", "summary"])
        without_chart = [d for d in self.DEFAULTS if d[0] != "chart:w"]  # its list switched off for now
        self.place("history", "timeline", without_chart)
        self.assertEqual(self.order(), ["chart:w", "history", "timeline", "details", "summary"])

    def test_before_a_hidden_or_unknown_card_is_refused_and_a_hidden_card_does_not_move(self):
        page_layouts.change(self.conn, PETS, self.DEFAULTS, "timeline", hidden=True)
        for before in ("timeline", "nothing"):
            with self.assertRaises(page_layouts.LayoutError):
                self.place("summary", before)
        self.assertFalse(self.place("timeline", ""))

    def test_one_history_line_says_it_was_placed(self):
        self.place("history", "summary")
        row = self.conn.execute("SELECT before, after FROM core__audit ORDER BY id DESC").fetchone()
        after = json.loads(row["after"])
        self.assertEqual((after["moved"], after["card"]), ("placed", "history"))
        self.assertEqual([c[0] for c in after["cards"]][:2], ["history", "summary"])


class DragPagesTests(BarsTestCase):
    MODULES = ("people", "stock", "pets", "pet_feeding", "routines", "medicine_doses")

    def setUp(self):
        super().setUp()
        self.store.create("pets__weigh_ins", {"pet": self.rex, "day": "2026-11-12", "weight": "31.2"})
        self.web = self.client()
        self.address = f"/t/pets__pets/{self.rex}"

    def drop(self, card, before, status=302):
        data = {"_csrf": self.web.csrf, "record": str(self.rex), "card": card, "do": "place", "before": before}
        reply = self.web.post("/t/pets__pets/arrange", base_url=BASE, data=data)
        self.assertEqual(reply.status_code, status, reply.get_data(as_text=True)[:300])
        return reply

    def test_a_drop_on_a_record_page_moves_the_card_and_lands_on_it(self):
        before = keys(self.page(self.address, self.web))
        reply = self.drop("history", before[0])
        self.assertTrue(reply.headers["Location"].endswith(f"{self.address}?mode=arrange#sec-history"))
        self.assertEqual(keys(self.page(self.address, self.web)), ["history"] + [k for k in before if k != "history"])
        self.drop("history", "")
        self.assertEqual(keys(self.page(self.address, self.web)), [k for k in before if k != "history"] + ["history"])

    def test_a_drop_on_home_moves_the_card_with_another_hidden(self):
        start = keys(self.page("/?mode=arrange", self.web))
        data = {"_csrf": self.web.csrf, "card": start[0], "do": "hide"}
        self.web.post("/arrange-home", base_url=BASE, data=data)
        shown = keys(self.page("/?mode=arrange", self.web))
        self.assertEqual(shown, start[1:])
        data = {"_csrf": self.web.csrf, "card": shown[-1], "do": "place", "before": shown[0]}
        reply = self.web.post("/arrange-home", base_url=BASE, data=data)
        self.assertEqual(reply.status_code, 302)
        self.assertEqual(keys(self.page("/?mode=arrange", self.web)), [shown[-1]] + shown[:-1])

    def test_a_drop_on_itself_or_before_a_card_gone_since_changes_nothing(self):
        before = keys(self.page(self.address, self.web))
        self.drop("history", "history")
        self.drop("history", "chart:a list switched off since")
        self.drop("a card gone since", before[0])
        self.assertEqual(keys(self.page(self.address, self.web)), before)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__page_layouts").fetchone()[0], 0)

    def test_a_drop_without_the_session_check_is_refused(self):
        reply = self.web.post("/t/pets__pets/arrange", base_url=BASE,
                              data={"record": str(self.rex), "card": "history", "do": "place", "before": ""})
        self.assertIn(reply.status_code, (400, 403))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__page_layouts").fetchone()[0], 0)

    def test_the_script_comes_only_in_arrange_mode_and_the_buttons_stay(self):
        self.assertNotIn("arrange-drag.js", self.page(self.address, self.web))
        arranging = self.page(self.address + "?mode=arrange", self.web)
        self.assertIn('<script src="/static/arrange-drag.js" defer></script>', arranging)
        self.assertIn("drag a card to where you want it", arranging)
        self.assertIn('value="later" aria-label="Move Summary later"', arranging)
        script = self.web.get("/static/arrange-drag.js", base_url=BASE)
        self.addCleanup(script.close)
        self.assertEqual(script.status_code, 200)
        home = self.page("/?mode=arrange", self.web)
        self.assertIn('<script src="/static/arrange-drag.js" defer></script>', home)
        self.assertNotIn("arrange-drag.js", self.page("/", self.web))

    def test_the_script_sends_the_same_form_as_the_buttons(self):
        script = SCRIPT.read_text(encoding="utf-8")
        for part in ("form.arrange-tools", "part.draggable = false", "add('do', 'place')", "add('before'", "form.submit()",
                     'input[type="hidden"]'):
            self.assertIn(part, script)
        self.assertNotIn("fetch(", script)  # the page always comes back from the program
        self.assertNotIn("innerHTML", script)
