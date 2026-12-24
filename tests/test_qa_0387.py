"""Tests for the check before desktop 2.0 (decision 0387): features used together, with nothing said of a list somebody may not see, on Home, in Read, on a paired device, after an erase and in the lines about sync and data health."""
import unittest
from contextlib import closing

from test_owners_groups_0375 import INFO, ITEMS, PAPERS, PEOPLE, OwnersTestCase
from test_read_edit_0382 import SmithTestCase
from test_sync_0381 import SyncTestCase
from test_tls_0377 import DoorTestCase
from test_users_password_0367 import GOOD
from dashboard.core import db, erase, integrity, read_mode, users, users_owners as owning
from dashboard.web.home import home_cards

WORDS = "Numbat Paperbark Ledger"  # invented, and looked for in every byte of the data file


class HiddenListTests(OwnersTestCase):
    def hidden_from_leo(self, *names):
        for name in names:
            self.only_rosa(name)

    def test_erase_for_good_clears_the_whole_file_while_a_list_is_hidden(self):
        self.hidden_from_leo(PAPERS, INFO)
        erase.set_allowed(self.conn, "on")
        item = self.store.create(ITEMS, {"name": WORDS, "category": "pantry", "notes": WORDS * 40})
        self.assertEqual(self.press(self.leo, f"/t/{ITEMS}/{item}/delete").status_code, 302)
        answer = self.press(self.leo, f"/t/{ITEMS}/{item}/erase", typed="ERASE")
        self.assertEqual(answer.headers["Location"], f"/t/{ITEMS}/{item}", "no ?traces=1: nothing was left behind")
        self.conn.close()
        self.assertNotIn(WORDS.encode(), (self.data / "dashboard.db").read_bytes())

    def test_what_hides_a_list_is_back_after_the_file_was_rebuilt(self):
        with closing(db.connect(self.data / "dashboard.db")) as conn:
            owning.shade(conn, {PAPERS}, reading=True)
            self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {PAPERS}").fetchone()[0], 0)
            self.assertTrue(erase._compact(conn))
            self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {PAPERS}").fetchone()[0], 0)
            self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM main.{PAPERS}").fetchone()[0], 1)

    def test_data_health_counts_a_broken_link_of_a_hidden_list_without_naming_it(self):
        self.conn.execute("PRAGMA foreign_keys = OFF")
        self.conn.execute(f"UPDATE {PAPERS} SET holder = 9999")
        self.conn.commit()
        everyone = integrity._links(self.conn, self.registry)
        self.assertIn(PAPERS, str(everyone))
        self.hidden_from_leo(PAPERS)
        seen = integrity._links(self.conn, owning.seen(self.conn, self.registry, owning.Viewer(self.leo)))
        self.assertEqual(seen.state, everyone.state)
        self.assertNotIn(PAPERS, str(seen))
        self.assertNotIn(PAPERS, self.see(self.leo, "/settings/health"))

    def test_the_menu_keeps_an_area_with_one_hidden_list_and_drops_one_named_like_it(self):
        self.hidden_from_leo(INFO)
        page = self.see(self.leo, "/to-do")
        self.assertIn(f'href="/t/{PEOPLE}"', page)
        self.assertNotIn("Important details", page)

    def test_a_refused_delete_says_what_is_in_the_way_and_does_not_name_a_hidden_list(self):
        place = self.store.create("stock__places", {"name": "Hall cupboard"})
        self.store.create("stock__places", {"name": "Top shelf", "inside": place})
        self.store.create(ITEMS, {"name": "Rice", "category": "pantry", "place": place, "quantity": 1})
        self.hidden_from_leo(ITEMS)
        page = self.press(self.leo, f"/t/stock__places/{place}/delete").get_data(as_text=True)
        self.assertIn("cannot be deleted yet. These still point at it:", page)
        self.assertIn("1 in Places", page)
        self.assertIn("something else that is kept", page)
        self.assertNotIn("in Batches", page)
        self.assertNotIn("record(s)", page)

    def test_sign_out_names_the_person_on_every_page(self):
        self.troop(self.leo)
        for path in ("/", "/settings/groups", "/settings/lists", f"/settings/lists/{PAPERS}"):
            self.assertIn("Sign out Rosa Garcia", self.see(self.rosa, path), path)

    def test_sign_in_asks_for_a_real_name_while_somebody_is_called_me(self):
        self.assertNotIn("data-unnamed", self.see(self.rosa, "/settings/sign-in"))
        users.rename(self.conn, self.rosa, users.FIRST_NAME)
        self.assertIn("data-unnamed", self.see(self.rosa, "/settings/sign-in"))

    def test_set_up_my_home_does_not_say_places_is_switched_off_when_it_is_somebody_elses(self):
        self.hidden_from_leo("stock__places")
        page = self.see(self.leo, "/set-up-home")
        self.assertIn("which you cannot open at the moment", page)
        self.assertNotIn("which is switched off", page)


class ReadTests(SmithTestCase):
    def test_show_works_in_read_and_nothing_else_got_through(self):
        for path in ("/bars/people__important_info/kind", "/calendar/medicine_doses__doses", "/daily/pet_feeding__servings",
                     "/timeline/people__important_info/1", "/clinic/1", "/ledger/money", "/ledger/money/account/1",
                     "/shared-with-me/show/people__important_info/a/b/detail", "/views/1/print", "/settings/export/health"):
            self.assertTrue(read_mode.may_send(path), path)
        for path in ("/t/stock__items/new", "/t/stock__items/1/delete", "/t/stock__items/1/erase", "/views/1", "/views/1/delete",
                     "/settings/shares/people__people/group/household", "/shared-with-me/seeing/people__people/a",
                     "/settings/backups/undo", "/settings/sync/now"):
            self.assertFalse(read_mode.may_send(path), path)

    def test_the_words_of_read_do_not_contradict_each_other(self):
        self.post("/settings/read-edit", mode="read")
        self.assertIn("see what waits on Review, but nothing can be changed", self.get("/to-do"))

    def test_home_links_to_questions_and_practice_only_where_they_open(self):
        page = self.get("/")
        self.assertIn('href="/questions/readiness"', page)
        self.assertIn('href="/drills/readiness"', page)
        self.get("/drills/readiness")

    def test_no_decision_number_is_shown(self):
        for path in ("/", "/settings", "/settings/health", "/all-modules", "/help", "/help?page=private-and-show"):
            self.assertNotRegex(self.get(path).partition("<body")[2], r"decision 0\d\d\d", path)


class QuestionsOfSomebodyElseTests(OwnersTestCase):
    MODULES = (*OwnersTestCase.MODULES, "readiness")

    def test_home_does_not_offer_pages_that_are_not_there(self):
        lead = next(names[0] for names in owning.sets(self.registry).values() if "readiness__answers" in names)
        self.assertIn('href="/questions/readiness"', self.see(self.leo, "/"))
        self.only_rosa(lead)
        self.assertNotIn('href="/questions/readiness"', self.see(self.leo, "/"))


class StartHereTests(unittest.TestCase):
    def test_a_list_that_fills_up_by_itself_is_not_a_first_step(self):
        def cards(*tables):
            return [c for c in home_cards(tables=list(tables), suggestions=0, asked=[], to_do=None, daily_cards=[], my_home=None,
                                          attention=None, groups=[{"name": "stock", "title": "Household stock",
                                                                   "main": [tables[0]], "more": list(tables[1:])}])
                    if c["key"] == "start-here"]
        main, later = ({"name": n, "empty": "Add one.", "count": 0} for n in ("stock__items", "stock__refunds"))
        self.assertEqual(cards(main, later)[0]["item"]["name"], "stock__items")
        self.assertEqual(cards(dict(main, count=3), later), [])


class PairedDeviceTests(DoorTestCase):
    def test_a_device_has_the_areas_and_the_read_edit_switch_and_no_way_into_settings(self):
        self.turn_on()
        cookie = self.pair(person=self.leo)
        _, page = self.ask("/all-modules", cookie=cookie)
        self.assertIn("Your areas", page)
        listed = page.partition("<main")[2]
        for path in ("/settings", "/connections", "/close"):
            self.assertNotIn(f'<a href="{path}"', listed)
        token = self.app.config["CSRF_TOKEN"]
        answer, _ = self.ask("/settings/read-edit", "POST", {"_csrf": token, "mode": "read"}, cookie)
        self.assertEqual(answer.status, 302)
        self.assertIn("You are in Read", self.ask("/to-do", cookie=cookie)[1])
        self.assertEqual(self.ask("/settings/export", cookie=cookie)[0].status, 403)


class SyncTests(SyncTestCase):
    def test_what_happened_gives_no_counts_to_somebody_who_cannot_see_every_list(self):
        self.connected()
        self.laptop.store.create(PEOPLE, {"name": "Ana Example"})
        self.sync()
        self.assertRegex(self.desk.get("/settings/sync"), r"synced with [^<]*\d")
        owning.set_owner(self.desk.conn, self.desk.registry, owning.Viewer(self.desk.me), ITEMS,
                         (owning.PERSON, self.desk.me), GOOD)
        self.assertRegex(self.desk.get("/settings/sync"), r"synced with [^<]*\d")
        self.desk.post("/sign-out")
        self.desk.post("/sign-in", person=self.desk.people["Leo Garcia"], password=GOOD)
        page = self.desk.get("/settings/sync")
        self.assertIn("synced with", page)
        self.assertNotRegex(page, r"synced with [^<]*\d")


if __name__ == "__main__":
    unittest.main()
