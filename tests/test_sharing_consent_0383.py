"""Tests for consent between people (decision 0383, reworked from two older pull requests): a list handed to somebody waits for their yes and moves only then; an offer can be refused or taken back; and Stop seeing puts away what somebody shares, for that person only."""
from test_owners_groups_0375 import INFO, ITEMS, PAPERS, SECRET, OwnersTestCase
from test_users_password_0367 import GOOD, OTHER
from dashboard.core import users, users_offers as offers, users_owners as owning, users_shares as sharing


class OfferTests(OwnersTestCase):
    def ask(self, uid=None, name=PAPERS, password=GOOD):
        return self.press(self.rosa, f"/settings/lists/{name}", owner=f"person:{uid or self.leo}", password=password)

    def answer(self, uid, said, name=PAPERS, by=None):
        return self.press(uid, f"/shared-with-me/offer/{name}", answer=said, by=by or self.rosa)

    def owner(self, name=PAPERS):
        return owning.owners(self.conn).get(name)

    def test_a_list_moves_only_when_the_other_person_says_yes(self):
        self.only_rosa()
        self.assertEqual(self.ask().headers["Location"], "/settings/lists?done=offered")
        self.assertEqual(self.owner(), (owning.PERSON, self.rosa))
        self.assertIn("Waiting for Leo Garcia to say yes", self.see(self.rosa, "/settings/lists"))
        self.assertIn("waiting for your yes", self.see(self.leo, "/"))
        self.assertNotIn("waiting for your yes", self.see(self.ines, "/"))
        page = self.see(self.leo, "/shared-with-me")
        self.assertIn("Waiting for your yes", page)
        self.assertNotIn(SECRET, page)
        self.see(self.leo, f"/t/{PAPERS}", 404)
        self.assertEqual(self.answer(self.ines, "yes").status_code, 404)
        self.assertEqual(self.answer(self.leo, "yes").status_code, 302)
        self.assertEqual(self.owner(), (owning.PERSON, self.leo))
        self.assertIn(SECRET, self.see(self.leo, f"/t/{PAPERS}"))
        self.see(self.rosa, f"/t/{PAPERS}", 404)
        self.assertEqual(self.answer(self.leo, "yes").status_code, 404)

    def test_no_changes_nothing_and_is_in_history_for_the_two_of_them(self):
        self.only_rosa()
        self.ask()
        self.answer(self.leo, "no")
        self.assertEqual(self.owner(), (owning.PERSON, self.rosa))
        self.assertIn("said no to taking over Important documents", self.see(self.rosa, "/settings/lists"))
        self.assertIn("asked you to take over", self.see(self.leo, "/settings/lists"))
        self.assertNotIn("take over", self.see(self.ines, "/settings/lists"))

    def test_an_offer_can_be_taken_back_and_is_void_when_things_changed(self):
        self.only_rosa()
        self.ask()
        self.assertEqual(self.press(self.leo, f"/settings/lists/{PAPERS}/take-back").status_code, 404)
        self.assertEqual(self.press(self.rosa, f"/settings/lists/{PAPERS}/take-back").status_code, 302)
        self.assertEqual(self.answer(self.leo, "yes").status_code, 404)
        self.ask()
        self.give(PAPERS, (owning.GROUP, owning.HOUSEHOLD))
        self.assertEqual(offers.waiting(self.conn, self.registry, owning.Viewer(self.leo)), [])
        self.assertEqual(self.answer(self.leo, "yes").status_code, 404)
        self.assertIsNone(self.owner())

    def test_asking_needs_the_same_password_and_the_same_right(self):
        self.assertEqual(self.ask(name=INFO, password="not the password").status_code, 422)
        self.assertEqual(offers.offered(self.conn, self.registry, owning.Viewer(self.rosa)), {})
        self.only_rosa(INFO)
        self.assertEqual(self.press(self.leo, f"/settings/lists/{INFO}", owner=f"person:{self.ines}",
                                    password=OTHER).status_code, 404)
        self.ask(name=INFO)
        users.turn_off(self.conn, self.leo)
        self.assertEqual(offers.offered(self.conn, self.registry, owning.Viewer(self.rosa)), {})

    def test_keeping_it_after_all_drops_the_offer(self):
        self.ask()
        self.press(self.rosa, f"/settings/lists/{PAPERS}", owner=f"person:{self.rosa}", password=GOOD)
        self.assertEqual(self.owner(), (owning.PERSON, self.rosa))
        self.assertEqual(self.answer(self.leo, "yes").status_code, 404)

    def test_a_restore_never_brings_an_offer_back_and_keeps_what_was_put_away(self):
        self.only_rosa()
        self.ask()
        sharing.set_share(self.conn, self.registry, owning.Viewer(self.rosa), PAPERS, (owning.PERSON, self.leo), {"name"}, GOOD)
        offers.stop_seeing(self.conn, owning.Viewer(self.leo), PAPERS, self.rosa)
        today = owning.rows(self.conn)
        self.conn.execute(f"DELETE FROM {offers.AWAY}")
        self.conn.commit()
        owning.put_rows(self.conn, today, "system:restore")
        self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {offers.OFFERS}").fetchone()[0], 0)
        self.assertEqual(offers.put_away(self.conn, self.leo), {(PAPERS, self.rosa)})


class StopSeeingTests(OwnersTestCase):
    def setUp(self):
        super().setUp()
        self.only_rosa()
        for to in (self.leo, self.ines):
            sharing.set_share(self.conn, self.registry, owning.Viewer(self.rosa), PAPERS, (owning.PERSON, to), {"name"}, GOOD)

    def seeing(self, uid, **data):
        return self.press(uid, f"/shared-with-me/seeing/{PAPERS}/{self.rosa}", **data)

    def test_it_is_gone_for_that_person_only_and_comes_back(self):
        self.assertIn(SECRET, self.see(self.leo, "/shared-with-me"))
        self.assertEqual(self.seeing(self.leo).status_code, 302)
        page = self.see(self.leo, "/shared-with-me")
        self.assertNotIn(SECRET, page)
        self.assertIn("What you stopped seeing", page)
        self.assertIn(SECRET, self.see(self.ines, "/shared-with-me"))
        self.assertEqual(self.seeing(self.leo, see="again").status_code, 302)
        self.assertIn(SECRET, self.see(self.leo, "/shared-with-me"))
        said = [r[0] for r in self.conn.execute("SELECT action FROM core__audit WHERE table_name = ? ORDER BY id", (offers.AWAY,))]
        self.assertEqual(said, ["share_put_away", "share_seen_again"])

    def test_only_what_is_shared_with_you_can_be_put_away(self):
        answer = self.press(self.leo, f"/shared-with-me/seeing/{ITEMS}/{self.rosa}")
        self.assertEqual(answer.status_code, 404)
        self.assertEqual(self.seeing(self.leo, see="again").status_code, 404)
