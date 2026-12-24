"""Tests for limited sharing and Shared with me (decision 0378): the owner of a list that is only theirs lets a person or a group read named details; every other detail, and the list itself, stays on no page, export, print, count or connection; a sensitive one needs a password and waits behind Show; and stopping, leaving, a new owner or a restore never leaves more shared than today."""
import html
import io
import json
import re
import zipfile

from support import before_sync
from test_owners_groups_0375 import HOME, INFO, ITEMS, PAPERS, PEOPLE, PETS, OwnersTestCase
from test_users_password_0367 import BASE, GOOD, OTHER, THIRD
from dashboard.core import (backups, connections, helpers, restore, sensitive, startup, users, users_owners as owning,
                            users_password as passwords, users_shares as sharing, users_sign_in as sign_in)

PLACE, NOTE, DOSE = "Wombat drawer", "Numbat reminder", "Bilby inhaler twice a day"  # invented, never shared or shared
PAGE = "/shared-with-me"


class SharingTestCase(OwnersTestCase):
    """Ines keeps the papers list to herself, Leo the important details; Rosa leads the invented Example Troop."""

    def setUp(self):
        super().setUp()
        self.store.update(PAPERS, self.paper, {"notes": NOTE})
        self.ana = self.store.create(PEOPLE, {"name": "Ana Example", "phone": "555 0100"})
        self.info = self.store.create(INFO, {"person": self.ana, "kind": "medication", "detail": DOSE})
        self.give(PAPERS, (owning.PERSON, self.ines))
        self.give(INFO, (owning.PERSON, self.leo))
        self.group = self.troop(self.leo, self.ines)
        self.troop_to = (owning.GROUP, self.group)

    def share(self, uid, name, to, *details):
        password = {self.rosa: GOOD, self.leo: OTHER, self.ines: THIRD}[uid]
        return sharing.set_share(self.conn, self.registry, owning.Viewer(uid), name, to, details, password)

    def parts(self, uid):
        return {p.name: set(p.details) for p in sharing.shared_with(self.conn, self.registry, owning.Viewer(uid))}

    def lines(self):
        return self.conn.execute("SELECT * FROM core__audit WHERE action = 'list_share' ORDER BY id").fetchall()


class GroupViewTests(SharingTestCase):
    def test_a_group_leader_sees_the_shared_details_of_each_member_on_one_screen(self):
        self.share(self.ines, PAPERS, self.troop_to, "name", "renew_by")
        self.share(self.leo, INFO, self.troop_to, "person", "kind", "detail")
        self.give(ITEMS, self.troop_to)
        beans = self.store.create(ITEMS, {"name": "Troop beans", "unit": "tin"})
        page = self.see(self.rosa, PAGE)
        for there in ("Quokka folder", "Ana Example", "Medication", "Troop beans", f'href="/t/{ITEMS}/{beans}"',
                      "1 date is coming up", "Ines Garcia shares this with the group Example Troop.", "Example Troop</a>"):
            self.assertIn(there, page)
        for absent in (NOTE, DOSE, "Whose document", f"/t/{PAPERS}", f"/t/{INFO}"):
            self.assertNotIn(absent, page)
        rows = re.findall(r'<tr data-whose="([^"]+)"><td><strong>\1</strong>', page)
        self.assertEqual(rows, ["Leo Garcia", "Ines Garcia", "Example Troop"])  # every row says whose it is
        self.assertEqual(page.count("<tr data-whose="), 3)

    def test_with_nothing_shared_it_says_so_and_the_menu_has_it_only_when_somebody_is_signed_in(self):
        self.assertIn("Nothing is shared with you yet.", self.see(self.leo, PAGE))
        self.assertIn(f'href="{PAGE}"', self.see(self.leo, "/"))
        self.assertIn(f'href="{PAGE}"', self.see(self.leo, "/all-modules"))
        self.share(self.ines, PAPERS, (owning.PERSON, self.leo), "name")
        sign_in.turn_off(self.conn, self.data, self.rosa, GOOD)
        self.assertNotIn(f'href="{PAGE}"', self.see(self.leo, "/"))
        page = self.see(self.leo, PAGE)
        self.assertIn("has to know who is looking", page)
        self.assertNotIn("Quokka", page)

    def test_a_record_with_none_of_the_shared_details_is_not_shown_or_counted(self):
        self.store.create(PAPERS, {"name": "Second folder", "kind": "other"})
        self.share(self.ines, PAPERS, (owning.PERSON, self.leo), "renew_by")
        page = self.see(self.leo, PAGE)
        self.assertIn("1 record in 1 list.", page)
        self.assertNotIn("folder", page)

    def test_a_long_list_is_cut_with_a_way_to_all_of_it(self):
        for n in range(105):
            self.store.create(PAPERS, {"name": f"Folder {n:03}", "kind": "other"})
        self.share(self.ines, PAPERS, (owning.PERSON, self.leo), "name")
        page = self.see(self.leo, PAGE)
        self.assertIn("Show all 106", page)
        self.assertNotIn("Folder 104", page)
        self.assertIn("Folder 104", self.see(self.leo, f"{PAGE}?all={PAPERS}"))

    def test_a_link_is_named_only_when_the_person_could_know_the_name(self):
        self.store.update(PAPERS, self.paper, {"holder": self.ana})
        leo = (owning.PERSON, self.leo)
        self.share(self.ines, PAPERS, leo, "name", "holder")
        self.assertIn("Ana Example", self.see(self.leo, PAGE))
        self.give(INFO, HOME, self.leo, OTHER)
        self.give(PEOPLE, (owning.PERSON, self.ines))
        self.assertNotIn("Ana Example", self.see(self.leo, PAGE))
        self.share(self.ines, PEOPLE, leo, "phone")
        page = self.see(self.leo, PAGE)
        self.assertIn("555 0100", page)
        self.assertNotIn("Ana Example", page)
        self.share(self.ines, PEOPLE, leo, "name")
        self.assertEqual(self.see(self.leo, PAGE).count("Ana Example"), 2)


class NothingElseTests(SharingTestCase):
    """Whatever is shared, the rest of the list is nowhere, and what is shared is on this one screen only."""

    def test_the_list_itself_stays_hidden_everywhere(self):
        self.share(self.ines, PAPERS, (owning.PERSON, self.leo), "name")
        self.assertNotIn(PAPERS, self.lists(self.leo))
        checked = 0
        for rule in self.app.url_map.iter_rules():
            if rule.endpoint == "share_pages.seeing":  # Stop seeing is about what is shared with them (0383)
                continue
            if rule.rule.startswith("/api/") or not re.search(r"<(table|name)>", rule.rule):
                continue
            path = re.sub(r"<(?:\w+:)?(\w+)>", lambda m: {"table": PAPERS, "name": PAPERS, "kind": "person", "uid": self.rosa,
                                                           "owner": self.ines}.get(m[1], str(self.paper)), rule.rule)
            for method in rule.methods & {"GET", "POST"}:
                data = {"_csrf": self.app.config["CSRF_TOKEN"], "name": "Changed", "detail": "notes", "column": "notes",
                        "password": OTHER} if method == "POST" else None
                answer = self.browsers[self.leo].open(path, method=method, base_url=BASE, data=data)
                self.assertEqual(answer.status_code, 404, f"{method} {path}")
                checked += 1
        self.assertGreater(checked, 40)
        self.assertEqual(self.store.get(PAPERS, self.paper)["name"], "Quokka folder")

    def test_no_page_reached_from_any_other_shows_more_than_was_shared(self):
        self.share(self.ines, PAPERS, (owning.PERSON, self.leo), "name")
        self.share(self.leo, INFO, (owning.PERSON, self.ines), "person", "detail")
        waiting, kinds, opened = {u: ["/", "/settings", PAGE, "/recent", "/views", "/review", "/attention", "/to-do"]
                                  for u in (self.leo, self.ines, self.rosa)}, set(), 0
        never = {self.leo: (NOTE, "Whose document", "Renew or review"), self.ines: (DOSE, INFO, "kind of detail"),
                 self.rosa: (NOTE, DOSE, "Quokka", PAPERS, INFO, "Whose document")}
        for uid, paths in waiting.items():
            while paths:
                path = html.unescape(paths.pop(0))
                kind = (uid, re.sub(r"\d+", "N", path.partition("?")[0]))
                if kind in kinds or kind[1].startswith(("/static", "/help", "/close", "/sign-out", "//")):
                    continue
                kinds.add(kind)
                answer = self.browsers[uid].get(path, base_url=BASE)
                self.assertLess(answer.status_code, 500, path)
                if not answer.content_type.startswith("text/"):
                    continue
                opened += 1
                page = html.unescape(answer.get_data(as_text=True))
                for words in never[uid]:
                    if not (path == PAGE and words == INFO):  # its Show button is addressed by the list
                        self.assertNotIn(words, page, path)
                if path != PAGE and uid == self.leo:
                    self.assertNotIn("Quokka", page, path)
                paths += re.findall(r'href="(/[^"#]*)', page)
        self.assertGreater(opened, 150)

    def test_not_in_an_export_or_through_any_connection(self):
        helper, _key = helpers.issue(self.conn, self.data, "Example program", "read", ["people", "documents"], owner=self.leo)
        self.share(self.ines, PAPERS, (owning.PERSON, self.leo), "name", "renew_by")
        self.share(self.ines, PAPERS, (owning.GROUP, owning.HOUSEHOLD), "name")
        answer = self.press(self.leo, "/settings/export", version="detailed", confirm="yes")
        with zipfile.ZipFile(io.BytesIO(answer.data)) as zipped:
            everything = b"".join(zipped.read(n) for n in zipped.namelist()) + " ".join(zipped.namelist()).encode()
        self.assertNotIn(b"Quokka", everything)
        self.assertNotIn(PAPERS.encode(), everything)
        link = next(c for c in connections.load(self.conn) if c.id == helper.id)
        self.assertNotIn(PAPERS, link.lists or ())
        client = self.app.test_client()
        for path in ("/api/v1/me", "/api/v1/tables", f"/api/v1/tables/{PAPERS}", f"/api/v1/records/{PAPERS}",
                     f"/api/v1/records/{PAPERS}/{self.paper}", "/api/v1/attention"):
            reply = client.get(path, base_url=BASE, headers={"Authorization": f"Bearer {_key}"})
            self.assertNotIn("Quokka", reply.get_data(as_text=True), path)
            if PAPERS in path:
                self.assertGreaterEqual(reply.status_code, 400)
                self.assertNotIn("Review", reply.get_data(as_text=True))
            else:
                self.assertNotIn(PAPERS, reply.get_data(as_text=True))
        self.assertEqual(client.get("/api/v1/me", base_url=BASE, headers={"Authorization": f"Bearer {_key}"}).status_code, 200)
        self.assertNotEqual(client.get(PAGE, base_url=BASE, headers={"Authorization": f"Bearer {_key}"}).status_code, 200)


class SensitiveTests(SharingTestCase):
    def test_a_sensitive_detail_needs_the_owners_own_password_and_waits_behind_show(self):
        to = (owning.PERSON, self.rosa)
        me = owning.Viewer(self.leo)
        for wrong in (None, "", GOOD):
            with self.assertRaises(passwords.PasswordError):
                sharing.set_share(self.conn, self.registry, me, INFO, to, ["detail"], wrong)
        self.assertEqual(self.parts(self.rosa), {})
        self.assertTrue(self.share(self.leo, INFO, to, "person", "detail"))
        page = self.see(self.rosa, PAGE)
        self.assertNotIn(DOSE, page)
        where = re.search(r'formaction="(/shared-with-me/show/[^"]+)"', page)[1]
        self.assertIn(DOSE, self.press(self.rosa, where, column="detail").get_data(as_text=True))
        self.assertNotIn(f"/t/{INFO}", self.press(self.rosa, where, column="detail").get_data(as_text=True))
        answer = self.browsers[self.rosa].post(where, base_url=BASE, headers={"Accept": "application/json"},
                                               data={"_csrf": self.app.config["CSRF_TOKEN"], "column": "detail"})
        self.assertEqual(answer.get_json(), {"text": DOSE})
        self.assertEqual(answer.headers["Cache-Control"], "no-store")
        for uid, column in ((self.rosa, "kind"), (self.rosa, "id"), (self.rosa, "nothing"), (self.ines, "detail")):
            self.assertEqual(self.press(uid, where, column=column).status_code, 404)
        self.assertEqual(self.browsers[self.rosa].get(where, base_url=BASE).status_code, 405)
        sharing.set_share(self.conn, self.registry, me, INFO, to, [])  # stopping never asks
        self.assertEqual(self.press(self.rosa, where, column="detail").status_code, 404)

    def test_a_detail_marked_sensitive_later_stops_until_the_password_is_given(self):
        to = (owning.PERSON, self.leo)
        me = owning.Viewer(self.ines)
        sharing.set_share(self.conn, self.registry, me, PAPERS, to, ["name", "notes"])  # nothing sensitive: no password
        self.assertIn(NOTE, self.see(self.leo, PAGE))
        sensitive.mark(self.conn, self.registry, {(PAPERS, "notes")})
        self.assertEqual(self.parts(self.leo), {PAPERS: {"name"}})
        self.assertNotIn("Notes", self.see(self.leo, PAGE))
        self.assertIn("Not shown to them now: Notes.", self.see(self.ines, "/settings/shares"))
        self.share(self.ines, PAPERS, to, "name", "notes")
        page = self.see(self.leo, PAGE)
        self.assertNotIn(NOTE, page)
        self.assertIn("Show notes", page)

    def test_adding_somebody_to_a_group_with_a_sensitive_share_asks_for_the_password(self):
        club = owning.create_group(self.conn, owning.Viewer(self.leo), "Example Club")["uid"]
        self.assertFalse(owning.joining_asks(self.conn, self.registry, club))
        self.share(self.leo, INFO, (owning.GROUP, club), "detail")
        with self.assertRaises(passwords.PasswordError):
            owning.add_member(self.conn, self.registry, owning.Viewer(self.leo), club, self.rosa)
        self.assertEqual(self.parts(self.rosa), {})
        owning.add_member(self.conn, self.registry, owning.Viewer(self.leo), club, self.rosa, OTHER)
        self.assertEqual(self.parts(self.rosa), {INFO: {"detail"}})


class ChangingTests(SharingTestCase):
    def test_settings_shares_changes_and_stops_with_one_line_of_history_each(self):
        where = f"/settings/shares/{INFO}/person/{self.rosa}"
        page = self.see(self.leo, where)
        self.assertNotIn(" checked", page)  # nothing is ticked before the owner ticks it
        self.assertIn("Sensitive details", page)
        refused = self.press(self.leo, where, detail=["person", "detail"], password="wrong wrong wrong")
        self.assertEqual(refused.status_code, 422)
        self.assertEqual(refused.get_data(as_text=True).count(" checked"), 2)
        self.assertEqual(self.press(self.leo, where, detail=["person", "detail"], password=OTHER).status_code, 302)
        self.assertEqual(self.parts(self.rosa), {INFO: {"person", "detail"}})
        self.press(self.leo, where, detail=["person", "detail"])  # the same again: nothing to say
        self.press(self.leo, where, detail=["person"])
        self.press(self.leo, where, stop="yes")
        self.assertEqual(self.parts(self.rosa), {})
        lines = self.lines()
        self.assertEqual([json.loads(r["after"])["details"] for r in lines], [["detail", "person"], ["person"], []])
        self.assertEqual({r["actor"] for r in lines}, {f"user:{self.leo}"})
        self.assertNotIn(DOSE, "".join(r["before"] + r["after"] for r in lines))
        page = self.see(self.leo, "/settings/shares")
        self.assertIn("Rosa Garcia can now read Person", page)
        self.assertIn("stopped sharing Important details with Rosa Garcia", page)
        self.assertNotIn("stopped sharing", self.see(self.rosa, "/settings/shares"))

    def test_only_the_one_person_a_list_belongs_to_shares_it_and_only_with_somebody_here(self):
        for uid, name, to, details, words in (
                (self.rosa, PAPERS, (owning.PERSON, self.leo), ["name"], "only yours"),  # an owner of the household
                (self.rosa, PETS, (owning.PERSON, self.leo), ["name"], "only yours"),  # the household's list
                (self.ines, PAPERS, (owning.PERSON, self.ines), ["name"], "Choose who"),
                (self.ines, PAPERS, (owning.PERSON, "nobody"), ["name"], "Choose who"),
                (self.ines, PAPERS, (owning.GROUP, "not-a-group"), ["name"], "Choose who"),
                (self.ines, PAPERS, (owning.PERSON, self.leo), ["name", "global_id"], "Choose the details"),
                (None, PAPERS, (owning.PERSON, self.leo), ["name"], "Turn on Sign-in")):
            self.says_no(words, sharing.set_share, self.conn, self.registry, owning.Viewer(uid), name, to, details, GOOD)
        self.assertEqual(self.lines(), [])
        club = owning.create_group(self.conn, owning.Viewer(self.leo), "Example Club")["uid"]
        self.says_no("Choose who", self.share, self.ines, PAPERS, (owning.GROUP, club), "name")  # not in that group

    def test_it_stops_with_a_new_owner_and_when_the_owner_leaves_the_group_or_is_turned_off(self):
        self.share(self.ines, PAPERS, self.troop_to, "name")
        self.share(self.ines, PAPERS, (owning.PERSON, self.leo), "renew_by")
        self.assertEqual(self.parts(self.leo), {PAPERS: {"name", "renew_by"}})
        owning.remove_member(self.conn, owning.Viewer(self.ines), self.group, self.ines)
        self.assertEqual((self.parts(self.leo), self.parts(self.rosa)), ({PAPERS: {"renew_by"}}, {}))
        users.turn_off(self.conn, self.ines)
        self.assertEqual(self.parts(self.leo), {})
        users.turn_on(self.conn, self.ines)
        self.assertEqual(self.parts(self.leo), {PAPERS: {"renew_by"}})
        self.give(PAPERS, (owning.PERSON, self.rosa), self.ines, THIRD)
        self.assertEqual(self.parts(self.leo), {})
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__list_shares").fetchone()[0], 0)
        self.assertEqual([json.loads(r["after"])["details"] for r in self.lines()], [["name"], ["renew_by"], [], []])

    def test_somebody_taken_out_of_the_group_reads_nothing_more(self):
        self.share(self.ines, PAPERS, self.troop_to, "name")
        owning.remove_member(self.conn, owning.Viewer(self.rosa), self.group, self.leo)
        self.assertEqual(self.parts(self.leo), {})
        self.assertNotIn("Quokka", self.see(self.leo, PAGE))


class DataFileTests(SharingTestCase):
    def test_an_older_data_file_starts_with_nothing_shared(self):
        before_sync(self.conn)
        for table in ("core__unit_conversions", "core__list_offers", "core__shares_put_away",
                      "core__list_views", "core__list_shares"):
            self.conn.execute(f"DROP TABLE {table}")
        self.conn.execute("DELETE FROM core__migrations WHERE track = 'core' AND number >= 33")
        self.conn.commit()
        self.assertEqual(owning.rows(self.conn)[owning.SHARES], [])
        startup.prepare(self.data, self.tmp / "modules")
        conn = self.connect()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM core__list_shares").fetchone()[0], 0)
        self.assertEqual(owning.owners(conn)[PAPERS], (owning.PERSON, self.ines))
        self.assertEqual(sharing.shared_with(conn, self.registry, owning.Viewer(self.leo)), [])

    def back(self, later):
        backups.daily(self.data)
        later()
        copy = restore.check(restore.find(restore.folders(self.data, None, self.conn))[0],
                             restore.known_tracks(self.report.loaded), full=True)
        self.conn.close()
        restore.restore(self.data, copy, self.report.loaded, seen=copy.stamp)
        self.conn = self.connect()

    def test_a_restore_keeps_exactly_what_is_shared_today(self):
        leo = (owning.PERSON, self.leo)
        self.share(self.ines, PAPERS, leo, "name", "notes")

        def later():
            self.share(self.ines, PAPERS, leo, "name")
            self.share(self.leo, INFO, (owning.PERSON, self.rosa), "detail")
        self.back(later)
        self.assertEqual(self.parts(self.leo), {PAPERS: {"name"}})
        self.assertEqual(self.parts(self.rosa), {INFO: {"detail"}})
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__audit WHERE action = 'list_share_kept'").fetchone()[0], 1)


if __name__ == "__main__":
    import unittest
    unittest.main()
