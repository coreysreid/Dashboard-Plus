"""Tests for decision 0312: sharing a person's records with another person who uses Dashboard Plus, by consent. An offer shows nothing until the other person says yes while signed in; sharing more needs every owner's yes, stopping works from any one owner or the receiver at once; a hand-over and a carer change need the receiver's yes; sign-in off, helpers and speed stay as before; a restore keeps the stricter."""
import html
import io
import zipfile
from datetime import date

from test_whose_records_0311 import BASE, INFO, OwnersCase, PEOPLE, VISITS, ACCOUNTS, MOVES, ROSA_PIN, LEO_PIN, opens
from dashboard.core import backups, db, helpers, ownership, records, restore, share_people
from dashboard.core import users_sign_in as sign_in
from dashboard.core import users
from dashboard.web.app import create_app

SAM_FIRST, SAM_PIN = "915372", "837261"
PAGE = "/settings/between-people"


class ShareCase(OwnersCase):
    """Rosa (first owner), Leo (member) and Sam (member), each with a PIN; Mia is a child."""

    def setUp(self):
        super().setUp()
        self.sam = users.add(self.connect(), "Sam Lee")["uid"]

    def pins(self, on=True):
        conn = self.connect()
        sign_in.first_owner_pin(conn, self.rosa, ROSA_PIN, ROSA_PIN)
        for uid, first, pin in ((self.leo, "582014", LEO_PIN), (self.sam, SAM_FIRST, SAM_PIN)):
            sign_in.give_first_pin(conn, self.rosa, uid, first, first)
            sign_in.sign_in(conn, uid, first)
            sign_in.choose_own_pin(conn, uid, pin, pin)
        if on:
            sign_in.turn_on(conn, self.data, self.rosa)

    def get(self, client, path, status=200):
        """The page's text with its HTML escapes undone, so an apostrophe reads as one."""
        return html.unescape(super().get(client, path, status))

    def people(self):
        """Signed-in pages for Rosa, Leo and Sam."""
        self.pins()
        return (self.client(self.rosa, ROSA_PIN), self.client(self.leo, LEO_PIN), self.client(self.sam, SAM_PIN))

    def add(self, client, table=INFO, **values):
        response = self.post(client, f"/t/{table}/new", **values)
        self.assertEqual(response.status_code, 302, response.get_data(as_text=True)[:600])
        return self.connect().execute(f"SELECT MAX(id) FROM {table}").fetchone()[0]

    def offer(self, client, receiver, scope="record", table=INFO, record=0, kind="see", status=302):
        response = self.post(client, f"{PAGE}/offer", scope=scope, table=table, id=str(record), receiver=receiver,
                             kind=kind)
        self.assertEqual(response.status_code, status, response.get_data(as_text=True)[:800])
        return self.connect().execute(f"SELECT MAX(id) FROM {share_people.SHARES}").fetchone()[0]

    def answer(self, client, share, word, status=302):
        response = self.post(client, f"{PAGE}/{share}/{word}")
        self.assertEqual(response.status_code, status, response.get_data(as_text=True)[:800])

    def state(self, share):
        return self.connect().execute(f"SELECT state FROM {share_people.SHARES} WHERE id = ?", (share,)).fetchone()[0]

    def lines(self):
        return [(r[0], r[1]) for r in self.connect().execute(
            "SELECT actor, action FROM core__audit WHERE table_name = ? ORDER BY id", (share_people.SHARES,))]

    def sees(self, client, record, table=INFO):
        return client.get(f"/t/{table}/{record}", base_url=BASE).status_code == 200


class OfferTests(ShareCase):
    def test_an_offer_waits_and_shows_nothing_until_the_other_person_says_yes(self):
        rosa, leo, _ = self.people()
        allergy = self.add(rosa, person=str(self.rosa_p), kind="allergy", detail="Rosa peanut allergy")
        offer_page = self.get(rosa, f"{PAGE}/offer?scope=record&table={INFO}&id={allergy}")
        self.assertIn("Let them see it", offer_page)
        share = self.offer(rosa, self.leo, record=allergy)
        self.assertEqual(self.state(share), "receiver")
        self.assertFalse(self.sees(leo, allergy))
        self.assertNotIn("Rosa peanut allergy", self.get(leo, f"/t/{INFO}"))
        home = self.get(leo, "/")
        self.assertIn("Waiting for your yes", home)
        self.assertNotIn("Rosa peanut allergy", home)
        waiting = self.get(leo, PAGE)
        self.assertIn("Rosa Garcia offers to let you see 1 record in Important details", waiting)
        self.assertNotIn("Rosa peanut allergy", waiting)  # what it holds is shown only after a yes
        self.assertNotIn("Waiting for your yes", self.get(rosa, "/"))

    def test_offer_and_yes_then_the_record_shows_to_see_only(self):
        rosa, leo, sam = self.people()
        allergy = self.add(rosa, person=str(self.rosa_p), kind="allergy", detail="Rosa peanut allergy")
        share = self.offer(rosa, self.leo, record=allergy)
        self.answer(leo, share, "yes")
        self.assertEqual(self.state(share), "active")
        self.assertTrue(self.sees(leo, allergy))
        self.assertIn(allergy, opens(self.get(leo, f"/t/{INFO}"), INFO))
        shown = self.post(leo, f"/t/{INFO}/{allergy}/reveal", column="detail").get_data(as_text=True)
        self.assertIn("Rosa peanut allergy", shown)
        self.assertIn("Shared with you by Rosa Garcia to see only", self.get(leo, f"/t/{INFO}/{allergy}"))
        self.assertFalse(self.sees(sam, allergy))  # nobody else
        # read-only: no change, delete or restore by the receiver
        self.assertIn(self.post(leo, f"/t/{INFO}/{allergy}", detail="changed by Leo").status_code, (409, 422))
        self.assertEqual(self.post(leo, f"/t/{INFO}/{allergy}/delete").status_code, 409)
        row = self.connect().execute(f"SELECT detail, deleted_at FROM {INFO} WHERE id = ?", (allergy,)).fetchone()
        self.assertEqual(tuple(row), ("Rosa peanut allergy", None))
        self.assertEqual(self.owner(INFO, allergy), "user:" + self.rosa)
        page = self.get(rosa, PAGE)
        self.assertIn("What I share", page)
        self.assertIn("Leo Garcia", page)
        self.assertIn("Rosa Garcia lets you see 1 record in Important details", self.get(leo, PAGE))
        self.assertEqual(self.lines(), [("user:" + self.rosa, "share_offered"), ("user:" + self.leo, "share_yes")])

    def test_offer_and_no(self):
        rosa, leo, _ = self.people()
        allergy = self.add(rosa, person=str(self.rosa_p), kind="allergy", detail="Rosa peanut allergy")
        share = self.offer(rosa, self.leo, record=allergy)
        self.answer(leo, share, "no")
        self.assertEqual(self.state(share), "declined")
        self.assertFalse(self.sees(leo, allergy))
        self.assertNotIn("Waiting for your yes", self.get(leo, "/"))
        self.answer(leo, share, "yes", status=409)  # a no stays a no
        self.assertFalse(self.sees(leo, allergy))
        self.assertEqual(self.lines(), [("user:" + self.rosa, "share_offered"), ("user:" + self.leo, "share_no")])

    def test_only_your_own_records_can_be_offered_and_only_to_someone_else_who_is_on(self):
        rosa, leo, _ = self.people()
        allergy = self.add(rosa, person=str(self.rosa_p), kind="allergy", detail="Rosa peanut allergy")
        self.offer(leo, self.sam, record=allergy, status=404)  # Leo cannot see it, so cannot offer it
        self.offer(rosa, self.rosa, record=allergy, status=409)
        users.turn_off(self.connect(), self.sam)
        self.offer(rosa, self.sam, record=allergy, status=409)
        self.assertEqual(self.connect().execute(f"SELECT COUNT(*) FROM {share_people.SHARES}").fetchone()[0], 0)

    def test_a_shared_records_cannot_be_added_to_by_the_receiver(self):
        rosa, leo, _ = self.people()
        account = self.add(rosa, ACCOUNTS, name="Rosa savings jar", kind="savings", currency="AUD",
                           starting_on="2026-05-01", status="open")
        moved = self.add(rosa, MOVES, account=str(account), direction="out", amount="4.50", happened_on="2026-05-02")
        share = self.offer(rosa, self.leo, scope="subject", table=ACCOUNTS, record=account)
        self.answer(leo, share, "yes")
        self.assertTrue(self.sees(leo, account, ACCOUNTS))
        self.assertTrue(self.sees(leo, moved, MOVES))
        response = self.post(leo, f"/t/{MOVES}/new", account=str(account), direction="out", amount="9.00",
                             happened_on="2026-05-03")
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.connect().execute(f"SELECT COUNT(*) FROM {MOVES}").fetchone()[0], 1)


class ScopeTests(ShareCase):
    def test_everything_about_a_person_and_a_whole_list_are_what_was_there_when_offered(self):
        rosa, leo, _ = self.people()
        allergy = self.add(rosa, person=str(self.rosa_p), kind="allergy", detail="Rosa peanut allergy")
        visit = self.add(rosa, VISITS, person=str(self.rosa_p), day="2026-12-01", kind="dentist", reason="Check")
        other = self.add(rosa, person=str(self.leo_p), kind="allergy", detail="Rosa note about Leo")
        about = self.offer(rosa, self.leo, scope="subject", table=PEOPLE, record=self.rosa_p)
        self.assertIn("everything about Rosa Garcia", self.get(leo, PAGE))
        self.answer(leo, about, "yes")
        self.assertTrue(self.sees(leo, allergy) and self.sees(leo, visit, VISITS))
        self.assertFalse(self.sees(leo, other))
        later = self.add(rosa, person=str(self.rosa_p), kind="allergy", detail="Rosa later allergy")
        self.assertFalse(self.sees(leo, later))  # added after the yes: not shared until offered too
        whole = self.offer(rosa, self.sam, scope="list", table=INFO)
        sam = self.client(self.sam, SAM_PIN)
        self.answer(sam, whole, "yes")
        self.assertEqual(opens(self.get(sam, f"/t/{INFO}"), INFO), {allergy, other, later})
        self.assertFalse(self.sees(sam, visit, VISITS))


class StopTests(ShareCase):
    def shared(self):
        rosa, leo, sam = self.people()
        allergy = self.add(rosa, person=str(self.rosa_p), kind="allergy", detail="Rosa peanut allergy")
        share = self.offer(rosa, self.leo, record=allergy)
        self.answer(leo, share, "yes")
        self.assertTrue(self.sees(leo, allergy))
        return rosa, leo, sam, allergy, share

    def test_the_sharer_stops_at_once_with_no_yes_needed(self):
        rosa, leo, _, allergy, share = self.shared()
        self.answer(rosa, share, "stop")
        self.assertEqual(self.state(share), "stopped")
        self.assertFalse(self.sees(leo, allergy))
        self.assertNotIn(allergy, opens(self.get(leo, f"/t/{INFO}"), INFO))
        self.assertEqual(self.lines()[-1], ("user:" + self.rosa, "share_stopped"))

    def test_the_receiver_stops_seeing_it(self):
        rosa, leo, _, allergy, share = self.shared()
        self.assertIn("Stop seeing", self.get(leo, PAGE))
        self.answer(leo, share, "stop")
        self.assertFalse(self.sees(leo, allergy))
        self.assertTrue(self.sees(rosa, allergy))
        self.assertEqual(self.lines()[-1], ("user:" + self.leo, "share_stopped"))

    def test_someone_else_cannot_stop_or_answer_it(self):
        _, leo, sam, allergy, share = self.shared()
        self.answer(sam, share, "stop", status=404)
        self.answer(sam, share, "yes", status=404)
        self.assertEqual(self.state(share), "active")
        self.assertTrue(self.sees(leo, allergy))

    def test_a_waiting_offer_can_be_taken_back(self):
        rosa, leo, _ = self.people()
        allergy = self.add(rosa, person=str(self.rosa_p), kind="allergy", detail="Rosa peanut allergy")
        share = self.offer(rosa, self.leo, record=allergy)
        self.answer(rosa, share, "stop")
        self.answer(leo, share, "yes", status=409)
        self.assertFalse(self.sees(leo, allergy))


class EveryOwnerTests(ShareCase):
    def test_a_childs_record_needs_the_carers_yes_too_and_either_can_stop_it(self):
        rosa, leo, sam = self.people()
        ownership.name_carer(self.connect(), self.gid(PEOPLE, self.mia_p), self.rosa)
        asthma = self.add(leo, person=str(self.mia_p), kind="condition", detail="Mia asthma by Leo")
        self.assertEqual(self.owner(INFO, asthma), "user:" + self.leo)  # stays Leo's (0311)
        share = self.offer(leo, self.sam, record=asthma)
        self.assertEqual(self.state(share), "owners")
        self.assertNotIn("Waiting for your yes", self.get(sam, "/"))  # Sam hears nothing until every owner says yes
        self.assertFalse(self.sees(sam, asthma))
        self.assertIn("Waiting for your yes", self.get(rosa, "/"))
        self.assertIn("Leo Garcia offers to let Sam Lee see 1 record in Important details about Mia Garcia",
                      self.get(rosa, PAGE))
        self.answer(rosa, share, "yes")
        self.assertEqual(self.state(share), "receiver")
        self.assertFalse(self.sees(rosa, asthma))  # the carer's yes does not show it to the carer
        self.answer(sam, share, "yes")
        self.assertTrue(self.sees(sam, asthma))
        self.answer(rosa, share, "stop")  # any one owner stops it, at once
        self.assertFalse(self.sees(sam, asthma))
        self.assertEqual([a for _, a in self.lines()], ["share_offered", "share_yes", "share_yes", "share_stopped"])

    def test_one_owners_no_ends_the_offer(self):
        rosa, leo, sam = self.people()
        ownership.name_carer(self.connect(), self.gid(PEOPLE, self.mia_p), self.rosa)
        asthma = self.add(leo, person=str(self.mia_p), kind="condition", detail="Mia asthma by Leo")
        share = self.offer(leo, self.sam, record=asthma)
        self.answer(rosa, share, "no")
        self.assertEqual(self.state(share), "declined")
        self.answer(sam, share, "yes", status=404)
        self.assertFalse(self.sees(sam, asthma))


class HandOverTests(ShareCase):
    def test_a_hand_over_needs_the_receivers_yes_and_the_giver_loses_sight(self):
        rosa, leo, _ = self.people()
        allergy = self.add(rosa, person=str(self.rosa_p), kind="allergy", detail="Rosa peanut allergy")
        seen = self.offer(rosa, self.sam, record=allergy)
        sam = self.client(self.sam, SAM_PIN)
        self.answer(sam, seen, "yes")
        share = self.offer(rosa, self.leo, record=allergy, kind="hand")
        self.assertIn("Rosa Garcia offers to hand over to you 1 record in Important details", self.get(leo, PAGE))
        self.assertTrue(self.sees(rosa, allergy))
        self.assertFalse(self.sees(leo, allergy))
        self.answer(leo, share, "yes")
        self.assertEqual(self.state(share), "done")
        self.assertEqual(self.owner(INFO, allergy), "user:" + self.leo)
        self.assertFalse(self.sees(rosa, allergy))
        self.assertTrue(self.sees(leo, allergy))
        self.assertFalse(self.sees(sam, allergy))  # the new owner never said yes to Sam seeing it
        response = self.post(leo, f"/t/{INFO}/{allergy}", person=str(self.rosa_p), kind="allergy", detail="Now Leo's")
        self.assertEqual(response.status_code, 302)
        # Sam's share of it stopped by itself, because Leo never said yes to it
        self.assertEqual([a for _, a in self.lines()][-3:], ["share_yes", "share_handed", "share_stopped"])

    def test_a_carer_change_is_a_hand_over_that_needs_the_new_carers_yes(self):
        rosa, leo, _ = self.people()
        mia = self.gid(PEOPLE, self.mia_p)
        ownership.name_carer(self.connect(), mia, self.rosa)
        milk = self.add(rosa, person=str(self.mia_p), kind="allergy", detail="Mia milk")
        self.assertEqual(self.owner(INFO, milk), "child:" + mia)
        with self.assertRaises(ownership.OwnershipError) as refused:
            ownership.name_carer(self.connect(), mia, self.leo)
        self.assertIn("Sharing between people", str(refused.exception))
        response = self.post(rosa, f"{PAGE}/carer", child=mia, receiver=self.leo)
        self.assertEqual(response.status_code, 302, response.get_data(as_text=True)[:600])
        share = self.connect().execute(f"SELECT MAX(id) FROM {share_people.SHARES}").fetchone()[0]
        self.assertIn("Rosa Garcia offers to make you Mia Garcia's carer", self.get(leo, PAGE))
        self.assertTrue(self.sees(rosa, milk))
        self.assertFalse(self.sees(leo, milk))
        self.answer(leo, share, "yes")
        self.assertEqual([r[:2] for r in ownership.carer_rows(self.connect())], [(mia, self.leo)])
        self.assertFalse(self.sees(rosa, milk))
        self.assertTrue(self.sees(leo, milk))
        self.assertIn("Cared for by Leo Garcia", self.get(rosa, "/settings/who-uses"))

    def test_only_the_carer_offers_a_carer_change(self):
        _, leo, sam = self.people()
        mia = self.gid(PEOPLE, self.mia_p)
        ownership.name_carer(self.connect(), mia, self.rosa)
        response = self.post(leo, f"{PAGE}/carer", child=mia, receiver=self.sam)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.connect().execute(f"SELECT COUNT(*) FROM {share_people.SHARES}").fetchone()[0], 0)


class SignInOffTests(ShareCase):
    def test_with_sign_in_off_nothing_changes_and_nothing_can_be_offered(self):
        rosa, leo, _ = self.people()
        allergy = self.add(rosa, person=str(self.rosa_p), kind="allergy", detail="Rosa peanut allergy")
        visit = self.add(leo, VISITS, person=str(self.leo_p), day="2026-12-01", kind="dentist", reason="Check")
        share = self.offer(rosa, self.leo, record=allergy)
        self.answer(leo, share, "yes")
        sign_in.turn_off(self.connect(), self.data, self.rosa, ROSA_PIN)
        anyone = self.client()
        self.assertEqual(opens(self.get(anyone, f"/t/{INFO}"), INFO), {allergy})
        self.assertTrue(self.sees(anyone, visit, VISITS))
        for path in ("/", f"/t/{INFO}/{allergy}", f"/t/{PEOPLE}/{self.rosa_p}", "/settings"):
            page = self.get(anyone, path)
            self.assertNotIn("Waiting for your yes", page)
            self.assertNotIn(PAGE, page)
        self.assertIn("works while sign-in is on", self.get(anyone, PAGE))
        refused = self.post(anyone, f"{PAGE}/offer", scope="record", table=INFO, id=str(allergy), receiver=self.leo,
                            kind="see")
        self.assertEqual(refused.status_code, 403)


class RestoreTests(ShareCase):
    """Every connection is closed before a restore, so Windows lets it replace the data file."""

    def connect(self):
        conn = db.connect(self.data / "dashboard.db")
        self.__dict__.setdefault("open_now", []).append(conn)
        return conn

    def close_all(self):
        for conn in self.__dict__.pop("open_now", []):
            conn.close()

    def tearDown(self):
        self.close_all()
        super().tearDown()

    def test_a_restore_keeps_the_stricter_of_the_backup_and_today(self):
        rosa, leo, sam = self.people()
        made = {n: self.add(rosa, person=str(self.rosa_p), kind="allergy", detail=f"Rosa {n}")
                for n in ("both", "stopped", "copy_only", "today_only", "waiting")}
        both = self.offer(rosa, self.leo, record=made["both"])
        stopped = self.offer(rosa, self.leo, record=made["stopped"])
        copy_only = self.offer(rosa, self.sam, record=made["copy_only"])
        for share, client in ((both, leo), (stopped, leo), (copy_only, sam)):
            self.answer(client, share, "yes")
        self.close_all()
        backups.daily(self.data, today=date(2026, 6, 4))
        self.answer(rosa, stopped, "stop")  # stopped today
        today_only = self.offer(rosa, self.leo, record=made["today_only"])
        self.answer(leo, today_only, "yes")  # made after the copy
        waiting = self.offer(rosa, self.leo, record=made["waiting"])  # still waiting today
        conn = self.connect()
        conn.execute(f"DELETE FROM {share_people.ITEMS} WHERE share_id = ?", (copy_only,))  # today has lost it
        conn.execute(f"DELETE FROM {share_people.OWNERS} WHERE share_id = ?", (copy_only,))
        conn.execute(f"DELETE FROM {share_people.SHARES} WHERE id = ?", (copy_only,))
        conn.commit()
        self.close_all()
        restore.restore(self.data, restore.get({"data": self.data / "backups"}, "data", "daily-2026-06-04.db"),
                        self.report.loaded)
        leo, sam = self.client(self.leo, LEO_PIN), self.client(self.sam, SAM_PIN)
        self.assertTrue(self.sees(leo, made["both"]))
        self.assertFalse(self.sees(leo, made["stopped"]))
        self.assertFalse(self.sees(leo, made["today_only"]))
        self.assertFalse(self.sees(sam, made["copy_only"]))
        conn = self.connect()
        states = {r[0]: r[1] for r in conn.execute(f"SELECT global_id, state FROM {share_people.SHARES}")}
        self.assertEqual(sorted(states.values()), ["active", "stopped", "stopped", "stopped"])  # the offer waiting is dropped
        self.assertNotIn("Waiting for your yes", self.get(leo, "/"))
        self.assertTrue(waiting)


class HelperAndExportTests(ShareCase):
    def test_the_helper_api_reads_as_before(self):
        rosa, leo, _ = self.people()
        allergy = self.add(rosa, person=str(self.rosa_p), kind="allergy", detail="Rosa peanut allergy")
        mine = self.add(leo, person=str(self.leo_p), kind="allergy", detail="Leo pollen")
        share = self.offer(rosa, self.leo, record=allergy)
        self.answer(leo, share, "yes")
        conn = self.connect()
        helper, key = helpers.issue(conn, self.data, "Reader", "read", sorted(m.name for m in self.report.loaded))
        helpers.set_yes(conn, helper.id, "health", True)
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = 5173
        response = app.test_client().get(f"/api/v1/tables/{INFO}/records", base_url=BASE,
                                          headers={"Authorization": f"Bearer {key}"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual({r["id"] for r in response.get_json()["records"]}, {allergy, mine})

    def test_an_export_has_what_others_share_only_when_ticked(self):
        rosa, leo, _ = self.people()
        allergy = self.add(rosa, person=str(self.rosa_p), kind="allergy", detail="Rosa peanut allergy")
        mine = self.add(leo, person=str(self.leo_p), kind="allergy", detail="Leo pollen")
        share = self.offer(rosa, self.leo, record=allergy)
        self.answer(leo, share, "yes")
        self.assertIn("Also include what others share with me", self.get(leo, "/settings/export"))
        for ticked, wanted in ((False, {mine}), (True, {mine, allergy})):
            data = {"include_health": "yes", **({"include_shared": "yes"} if ticked else {})}
            response = self.post(leo, "/settings/export", **data)
            self.assertEqual(response.status_code, 200)
            with zipfile.ZipFile(io.BytesIO(response.data)) as kept:
                rows = kept.read(f"{INFO}.csv").decode("utf-8-sig").splitlines()[1:]
            self.assertEqual({int(r.split(",")[0]) for r in rows}, wanted)
        self.assertNotIn("Also include what others share with me", self.get(rosa, "/settings/export"))


class SpeedTests(ShareCase):
    def count(self, client, path) -> int:
        from unittest import mock
        asked = []
        real = db.connect

        def counting(where):
            conn = real(where)
            conn.set_trace_callback(asked.append)
            return conn
        with mock.patch.object(db, "connect", counting):
            self.get(client, path)
        return len(asked)

    def test_shares_add_no_question_and_none_per_record(self):
        from unittest import mock
        rosa, leo, _ = self.people()
        for n in range(3):
            self.add(rosa, person=str(self.rosa_p), kind="allergy", detail=f"Rosa {n}")
        self.add(leo, person=str(self.leo_p), kind="allergy", detail="Leo pollen")  # so Leo's lists are not empty
        paths = (f"/t/{INFO}", "/", f"/t/{PEOPLE}/{self.rosa_p}")
        before = {p: self.count(leo, p) for p in paths}
        share = self.offer(rosa, self.leo, scope="list", table=INFO)
        self.answer(leo, share, "yes")
        few = {p: self.count(leo, p) for p in paths}
        self.assertEqual(few, before)  # the shares come in the same question as whom this person sees
        store = self.store()
        conn = store.conn
        for n in range(60):
            made = store.create(INFO, {"person": self.rosa_p, "kind": "allergy", "detail": f"Rosa more {n}"})
            conn.execute(f"INSERT INTO {share_people.ITEMS} (share_id, table_name, record_id, record_gid) "
                         f"VALUES (?, ?, ?, NULL)", (share, INFO, made))
        conn.commit()
        self.assertEqual({p: self.count(leo, p) for p in paths}, few)
        owned = len(ownership.owned_names(records.build_registry(self.report.loaded)))
        hiding = self.count(leo, f"/t/{INFO}")
        with mock.patch.object(ownership, "hide", lambda *a: None):
            plain = self.count(leo, f"/t/{INFO}")
        self.assertLessEqual(hiding - plain, 1 + owned)
