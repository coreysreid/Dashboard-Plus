"""Tests for owners and groups (decision 0375): every list starts with the whole household; a private list is nowhere for anybody else, on no page, print, export, count or connection; a group's list is only for its members; and a restore, sign-in turned off or an older data file never opens one."""
import html
import io
import json
import re
import zipfile
from datetime import date
from unittest import mock

from support import ROOT, TempDirTestCase, before_sync, freeze_today
from test_users_password_0367 import BASE, GOOD, OTHER, PORT, THIRD
from test_users_sign_in_0369 import SignInTestCase
from dashboard.core import (backups, connections, db, helpers, proposals, records, restore, settings, startup, users, users_owners as owning,
                            users_password as passwords, users_sign_in as sign_in)
from dashboard.web.app import create_app

ITEMS, PEOPLE, INFO, PETS, CARE, PAPERS = ("stock__items", "people__people", "people__important_info", "pets__pets",
                                           "pets__treatments", "documents__documents")
HOME = (owning.GROUP, owning.HOUSEHOLD)
SECRET = "Quokka folder"  # an invented document only Rosa sees


class OwnersTestCase(SignInTestCase):
    """The invented Garcia household with sign-in on: Rosa, an owner, and Leo and Ines, members."""
    MODULES = ("people", "stock", "pets", "documents", "home_layout")

    def setUp(self):
        super().setUp()
        freeze_today(self, date(2026, 6, 1))
        self.ines = users.add(self.conn, "Ines Garcia")["uid"]
        self.on()
        self.store = records.Records(self.conn, self.registry)
        self.paper = self.store.create(PAPERS, {"name": SECRET, "kind": "other", "renew_by": "2026-06-03"})
        self.browsers = {}
        for uid, password in ((self.rosa, GOOD), (self.leo, OTHER), (self.ines, THIRD)):
            self.browsers[uid] = self.browser()
            self.assertEqual(self.enter(uid, password, self.browsers[uid]).status_code, 302)

    def passwords(self):
        super().passwords()
        passwords.set_first(self.conn, self.ines, THIRD, THIRD)

    def see(self, uid, path, status=200):
        answer = self.browsers[uid].get(path, base_url=BASE)
        self.assertEqual(answer.status_code, status, path)
        return answer.get_data(as_text=True)

    def press(self, uid, path, **data):
        return self.browsers[uid].post(path, base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], **data})

    def give(self, name, owner, by=None, password=GOOD):
        return owning.set_owner(self.conn, self.registry, owning.Viewer(by or self.rosa), name, owner, password)

    def only_rosa(self, name=PAPERS):
        self.give(name, (owning.PERSON, self.rosa))

    def troop(self, *members):
        """The invented Example Troop, led by Rosa."""
        rosa = owning.Viewer(self.rosa)
        group = owning.create_group(self.conn, rosa, "Example Troop")["uid"]
        for uid in members:
            owning.add_member(self.conn, self.registry, rosa, group, uid, GOOD)
        return group

    def lists(self, uid):
        return set(owning.seen(self.conn, self.registry, owning.Viewer(uid)))

    def says_no(self, words, call, *args, **kwargs):
        with self.assertRaises(owning.OwnerError) as caught:
            call(*args, **kwargs)
        self.assertIn(words, str(caught.exception))


class StartTests(OwnersTestCase):
    def test_every_list_starts_with_everyone_and_nothing_is_left_out(self):
        self.assertEqual(owning.owners(self.conn), {})
        for uid in (None, self.rosa, self.leo):
            self.assertIs(owning.seen(self.conn, self.registry, owning.Viewer(uid)), self.registry)
        household = owning.my_groups(self.conn, owning.EVERYONE)
        self.assertEqual([(g["uid"], g["kind"]) for g in household], [("household", "household")])
        self.assertEqual([(m["name"], m["role"]) for m in owning.members(self.conn, "household")],
                         [("Rosa Garcia", "leader"), ("Leo Garcia", "member"), ("Ines Garcia", "member")])
        self.assertIn(SECRET, self.see(self.leo, f"/t/{PAPERS}"))
        page = self.see(self.leo, "/settings/lists")
        self.assertIn("Everyone in the household", page)
        self.assertNotIn("Only me</td>", page)

    def test_an_older_data_file_starts_the_same_way(self):
        for table in ("core__unit_conversions", "core__list_offers", "core__shares_put_away",
                      "core__list_views", "core__list_shares", "core__list_owners", "core__group_members", "core__groups"):
            self.conn.execute(f"DROP TABLE {table}")
        self.conn.execute("ALTER TABLE core__connections DROP COLUMN owner_uid")
        before_sync(self.conn)
        self.conn.execute("DELETE FROM core__migrations WHERE track = 'core' AND number >= 32")
        self.conn.commit()
        self.assertNotIn("core__list_owners", [r[0] for r in self.conn.execute("SELECT name FROM sqlite_master")])
        startup.prepare(self.data, self.tmp / "modules")
        conn = self.connect()
        self.assertEqual(owning.owners(conn), {})
        self.assertEqual([g["uid"] for g in owning.my_groups(conn, owning.EVERYONE)], ["household"])
        self.assertEqual(conn.execute(f"SELECT name FROM {PAPERS}").fetchone()[0], SECRET)
        self.assertEqual({c.owner for c in connections.load(conn)}, set())

    def test_lists_that_work_as_one_have_one_owner_and_a_list_goes_with_one_it_needs(self):
        together = owning.sets(self.registry)[ITEMS]
        self.assertIn("stock__lots", together)
        self.assertIn("stock__movements", together)
        self.only_rosa(ITEMS)
        self.assertEqual(set(owning.owners(self.conn)), set(together))
        self.assertFalse(self.lists(self.leo) & set(together))
        self.only_rosa(PETS)
        self.assertNotIn(CARE, self.lists(self.leo))  # a treatment cannot be read without its pet
        self.assertIn(CARE, self.lists(self.rosa))
        self.assertIn("It needs Pets, so only people", self.see(self.rosa, f"/settings/lists/{CARE}"))
        self.assertIn("These lists need this one", self.see(self.rosa, f"/settings/lists/{PETS}"))


class PrivateListTests(OwnersTestCase):
    def setUp(self):
        super().setUp()
        self.only_rosa()

    def test_nobody_else_finds_it_on_any_page(self):
        for path in (f"/t/{PAPERS}", f"/t/{PAPERS}/{self.paper}", f"/t/{PAPERS}/new",
                     f"/t/{PAPERS}/suggest?column=name&q=Quokka", f"/calendar/{PAPERS}", f"/timeline/{PAPERS}/{self.paper}",
                     f"/settings/lists/{PAPERS}", "/sheet/documents/document_review"):
            self.see(self.leo, path, 404)
        for path in ("/", "/attention", "/to-do", "/to-do/calendar", "/settings", "/settings/lists", "/settings/sharing",
                     "/settings/sensitive", "/settings/connections", "/recent", "/views", "/settings/export",
                     "/settings/groups", "/review", f"/t/{PEOPLE}"):
            page = self.see(self.leo, path)
            self.assertNotIn(SECRET, page, path)
            self.assertNotIn(PAPERS, page, path)
        self.assertIn(SECRET, self.see(self.rosa, f"/t/{PAPERS}"))
        self.assertIn(SECRET, self.see(self.rosa, "/attention"))
        self.assertIn(PAPERS, self.see(self.rosa, "/settings/lists"))

    def test_no_address_with_the_lists_name_opens_or_changes_it(self):
        checked = 0
        for rule in self.app.url_map.iter_rules():
            if rule.rule.startswith("/api/") or not ("<table>" in rule.rule or rule.rule == "/settings/lists/<name>"):
                continue
            path = re.sub(r"<(?:\w+:)?(\w+)>", lambda m: PAPERS if m[1] in ("table", "name") else str(self.paper), rule.rule)
            for method in rule.methods & {"GET", "POST"}:
                data = {"_csrf": self.app.config["CSRF_TOKEN"], "name": "Changed", "owner": f"person:{self.leo}",
                        "password": OTHER} if method == "POST" else None
                answer = self.browsers[self.leo].open(path, method=method, base_url=BASE, data=data)
                self.assertEqual(answer.status_code, 404, f"{method} {path}")
                checked += 1
        self.assertGreater(checked, 40)
        self.assertEqual(self.store.get(PAPERS, self.paper)["name"], SECRET)
        self.says_no("could not be found", self.give, PAPERS, HOME, self.leo, OTHER)

    def test_an_export_a_backup_preview_and_the_counts_leave_it_out(self):
        for uid, there in ((self.rosa, True), (self.leo, False)):
            answer = self.press(uid, "/settings/export", version="detailed", confirm="yes")
            self.assertEqual(answer.status_code, 200)
            with zipfile.ZipFile(io.BytesIO(answer.data)) as zipped:
                everything = b"".join(zipped.read(n) for n in zipped.namelist()) + " ".join(zipped.namelist()).encode()
            self.assertEqual(SECRET.encode() in everything, there)
            self.assertEqual(PAPERS.encode() in everything, there)
        backups.daily(self.data)
        copy = restore.find(restore.folders(self.data, None, self.conn))[0]
        for uid, there in ((self.rosa, True), (self.leo, False)):
            page = self.see(uid, f"/settings/backups/{copy.place}/{copy.name}")
            self.assertEqual("Important documents" in page, there)

    def test_a_link_into_it_is_kept_and_not_mentioned(self):
        owner = self.store.create(PEOPLE, {"name": "Ana Example"})
        pet = self.store.create(PETS, {"name": "Example Rex", "species": "dog", "owner": owner})
        self.only_rosa(PEOPLE)
        page = self.see(self.leo, f"/t/{PETS}/{pet}")
        self.assertIn("Example Rex", page)
        self.assertNotIn("Ana Example", page)
        self.assertNotIn(PEOPLE, page)
        form = self.see(self.leo, f"/t/{PETS}/{pet}?mode=edit")
        self.assertIn('name="name"', form)
        self.assertNotIn('name="owner"', form)
        lists = owning.seen(self.conn, self.registry, owning.Viewer(self.leo))
        records.Records(self.conn, lists).update(PETS, pet, {"name": "Example Rexy"})
        self.assertEqual(self.store.get(PETS, pet)["owner"], owner)
        with self.assertRaises(records.ValidationError):
            records.Records(self.conn, lists).update(PETS, pet, {"owner": None})

    def test_deleting_still_counts_what_the_person_cannot_see_without_naming_it(self):
        place = self.store.create("stock__places", {"name": "Example shelf"})
        self.store.create(ITEMS, {"name": "Hidden beans", "unit": "tin", "place": place})
        self.only_rosa(ITEMS)
        lists = owning.seen(self.conn, self.registry, owning.Viewer(self.leo))
        try:
            records.Records(self.conn, lists).delete("stock__places", place)
        except records.ValidationError as error:
            self.assertNotIn("tem", str(error.problems))
            self.assertIn("something else", str(error.problems))
        else:
            self.assertIsNone(self.conn.execute(f"SELECT place FROM {ITEMS}").fetchone()[0])

    def test_with_sign_in_off_it_is_shown_to_nobody_and_comes_back(self):
        sign_in.turn_off(self.conn, self.data, self.rosa, GOOD)
        self.assertNotIn(SECRET, self.see(self.rosa, "/attention"))
        self.see(self.rosa, f"/t/{PAPERS}", 404)
        self.assertIn("Turn on", self.see(self.rosa, "/settings/lists"))
        sign_in.turn_on(self.conn, self.data, self.rosa, GOOD)
        again = self.browser()
        self.enter(self.rosa, GOOD, again)
        self.assertIn(SECRET, again.get(f"/t/{PAPERS}", base_url=BASE).get_data(as_text=True))

    def test_what_home_keeps_each_day_is_not_kept_from_a_part_of_the_records(self):
        self.store.create(ITEMS, {"name": "Example rice", "unit": "bag", "minimum": 5})
        self.only_rosa(ITEMS)
        self.see(self.leo, "/")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__low_kept").fetchone()[0], 0)

    def test_somebody_turned_off_sees_nothing(self):
        users.turn_off(self.conn, self.leo)
        self.assertEqual(self.lists(self.leo), set())
        self.assertEqual(self.lists("nobody-there"), set())


class RefusedPageTests(OwnersTestCase):
    def test_a_page_refused_early_does_not_count_a_hidden_list(self):
        """The count beside Review is on error pages too, also when a press is refused before the page is worked out."""
        helper, _key = helpers.issue(self.conn, self.data, "Example program", "suggest", ["documents"])
        proposals.submit(self.conn, self.registry, helper, {"request_key": "invented-2", "why": "Invented", "entries": [
            {"table": PAPERS, "values": {"name": "Quokka suggestion", "kind": "other"}}]})
        self.only_rosa()
        for answer in (self.browsers[self.leo].post(f"/t/{PEOPLE}/new", base_url=BASE, data={"_csrf": "wrong"}),
                       self.browsers[self.leo].get("/start", base_url=BASE)):
            self.assertNotIn(' waiting">', answer.get_data(as_text=True))


class WholeHouseholdTests(TempDirTestCase):
    def test_no_page_reached_from_any_other_names_a_hidden_record(self):
        """Follow the links of a full example household, with several lists given to one person, as anybody else."""
        import load_example
        data = self.tmp / "data"
        load_example.load("nguyen", data, ROOT / "modules")
        report = startup.prepare(data, ROOT / "modules")
        registry, conn = records.build_registry(report.loaded), db.connect(data / "dashboard.db")
        self.addCleanup(conn.close)
        settings.put(conn, "setup.done", True)
        owner = users.listing(conn)[0]["uid"]
        for lead in (PEOPLE, ITEMS, "vehicles__vehicles", "home_care__jobs"):
            conn.executemany("INSERT INTO core__list_owners VALUES (?, 'person', ?, '2026-01-01')",
                             [(name, owner) for name in owning.sets(registry)[lead]])
        conn.commit()
        out = owning.hidden(conn, registry, owning.EVERYONE)

        def words(names):
            return {value for name in names for c in registry[name].table.columns.values() if c.type in ("text", "longtext")
                    for (value,) in conn.execute(f"SELECT {c.name} FROM {name}") if value and len(value) >= 9}
        shown = "\n".join(words(set(registry) - out))
        secret = {word for word in words(out) if word not in shown}
        self.assertGreater(len(secret), 25)
        app = create_app("t", lambda: None, report, data_dir=data, session_key="k")
        app.config["PORT"] = PORT
        client, opened, kinds = app.test_client(), 0, set()
        client.get("/?key=k", base_url=BASE)
        waiting = ["/", "/settings", "/recent", "/views", "/review", "/tidy", "/to-do", "/settings/usefulness",
                   *(f"/t/{name}/{r[0]}" for name in registry if name not in out
                     for r in conn.execute(f"SELECT id FROM {name} LIMIT 1"))]
        while waiting:
            path = html.unescape(waiting.pop(0))
            kind = re.sub(r"\d+", "N", path.partition("?")[0])
            if kind in kinds or kind.startswith(("/static", "/help", "/close", "/sign-out", "//")):
                continue
            kinds.add(kind)
            answer = client.get(path, base_url=BASE)
            self.assertLess(answer.status_code, 500, path)
            if not answer.content_type.startswith("text/"):
                continue
            opened += 1
            page = html.unescape(answer.get_data(as_text=True))
            for found in (*secret, *out):
                self.assertNotRegex(page, rf"(?<!\w){re.escape(found)}(?!\w)", path)
            waiting += re.findall(r'href="(/[^"#]*)', page)
        self.assertGreater(opened, 100)


class ChangingTests(OwnersTestCase):
    def test_the_page_gives_a_list_and_keeps_one_line_of_history(self):
        answer = self.press(self.rosa, f"/settings/lists/{PAPERS}", owner=f"person:{self.rosa}")
        self.assertEqual(answer.status_code, 302)
        self.assertEqual(owning.owners(self.conn)[PAPERS], (owning.PERSON, self.rosa))
        lines = self.conn.execute("SELECT actor, before, after FROM core__audit WHERE action = 'list_owner'").fetchall()
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["actor"], f"user:{self.rosa}")
        self.assertEqual(json.loads(lines[0]["before"])["owner"], list(HOME))
        page = self.see(self.rosa, "/settings/lists")
        self.assertIn("Everyone in the household before, Only me now", page)
        self.assertNotIn("changed who sees", self.see(self.leo, "/settings/lists"))
        self.assertEqual(self.give(PAPERS, (owning.PERSON, self.rosa)), [])
        self.press(self.rosa, f"/settings/lists/{PAPERS}", owner="group:household")
        self.assertEqual(owning.owners(self.conn), {})
        self.assertIn(SECRET, self.see(self.leo, f"/t/{PAPERS}"))

    def test_only_whoever_looks_after_a_list_changes_it(self):
        self.assertIn("Only Rosa Garcia can change this", self.see(self.leo, f"/settings/lists/{PAPERS}"))
        answer = self.press(self.leo, f"/settings/lists/{PAPERS}", owner=f"person:{self.leo}", password=OTHER)
        self.assertEqual(answer.status_code, 422)
        self.assertEqual(owning.owners(self.conn), {})
        self.says_no("has to know who you are", owning.set_owner, self.conn, self.registry, owning.EVERYONE, PAPERS,
                     (owning.PERSON, self.rosa))
        for odd in ((owning.GROUP, "not-a-group"), (owning.PERSON, "nobody"), ("", ""), ("robot", self.rosa)):
            self.says_no("Choose who", self.give, PAPERS, odd)
        self.give(PAPERS, (owning.PERSON, self.leo))
        self.assertNotIn(PAPERS, self.lists(self.rosa))  # an owner does not see a member's own list
        self.says_no("could not be found", self.give, PAPERS, HOME)
        self.give(PAPERS, HOME, self.leo, OTHER)

    def test_a_sensitive_list_asks_for_the_password(self):
        page = self.see(self.rosa, f"/settings/lists/{INFO}")
        self.assertIn("Asked because this holds sensitive details", page)
        for password in ("", OTHER):
            answer = self.press(self.rosa, f"/settings/lists/{INFO}", owner=f"person:{self.rosa}", password=password)
            self.assertEqual(answer.status_code, 422)
        self.assertEqual(owning.owners(self.conn), {})
        self.press(self.rosa, f"/settings/lists/{INFO}", owner=f"person:{self.rosa}", password=GOOD)
        self.assertEqual(owning.owners(self.conn)[INFO], (owning.PERSON, self.rosa))


class GroupTests(OwnersTestCase):
    def test_a_groups_list_is_seen_and_changed_by_its_members_only(self):
        group = self.troop(self.leo)
        self.give(PAPERS, (owning.GROUP, group))
        self.assertIn(SECRET, self.see(self.leo, f"/t/{PAPERS}"))
        self.see(self.ines, f"/t/{PAPERS}", 404)
        self.assertIn("Example Troop", self.see(self.leo, "/settings/groups"))
        self.assertNotIn("Example Troop", self.see(self.ines, "/settings/groups"))
        self.assertNotIn("Example Troop", self.see(self.ines, "/settings/lists"))
        records.Records(self.conn, owning.seen(self.conn, self.registry, owning.Viewer(self.leo))).update(
            PAPERS, self.paper, {"name": "Renamed by Leo"})
        self.says_no("Only Rosa Garcia", self.give, PAPERS, HOME, self.leo, OTHER)
        owning.remove_member(self.conn, owning.Viewer(self.rosa), group, self.leo)
        self.see(self.leo, f"/t/{PAPERS}", 404)

    def test_the_page_makes_names_and_fills_a_group(self):
        self.assertEqual(self.press(self.rosa, "/settings/groups", name="Example Club").status_code, 302)
        group = next(g["uid"] for g in owning.my_groups(self.conn, owning.Viewer(self.rosa)) if g["kind"] == "group")
        self.press(self.rosa, f"/settings/groups/{group}/add", person=self.leo)
        self.press(self.rosa, f"/settings/groups/{group}/rename", name="Example Garden Club")
        self.press(self.rosa, f"/settings/groups/{group}/role", person=self.leo, role="leader")
        page = self.see(self.leo, "/settings/groups")
        for words in ("Example Garden Club", "added Leo Garcia", "made Leo Garcia a leader"):
            self.assertIn(words, page)
        self.press(self.rosa, f"/settings/groups/{group}/remove", person=self.rosa)
        self.assertEqual([m["name"] for m in owning.members(self.conn, group)], ["Leo Garcia"])
        self.assertEqual(self.press(self.leo, f"/settings/groups/{group}/nonsense").status_code, 404)

    def test_what_a_group_refuses(self):
        group, rosa, leo, ines = self.troop(self.leo), *map(owning.Viewer, (self.rosa, self.leo, self.ines))
        self.says_no("Only a leader", owning.rename_group, self.conn, leo, group, "Other")
        self.says_no("Only a leader", owning.add_member, self.conn, self.registry, leo, group, self.ines)
        self.says_no("could not be found", owning.rename_group, self.conn, ines, group, "Other")
        self.says_no("could not be found", owning.remove_member, self.conn, ines, group, self.leo)
        self.says_no("needs a leader", owning.remove_member, self.conn, rosa, group, self.rosa)
        self.says_no("needs a leader", owning.set_role, self.conn, rosa, group, self.rosa, "member")
        self.says_no("in that group already", owning.add_member, self.conn, self.registry, rosa, group, self.leo)
        self.says_no("with that name already", owning.create_group, self.conn, rosa, "example troop")
        self.says_no("could not be found", owning.rename_group, self.conn, rosa, "household", "Other")
        self.says_no("has to know who you are", owning.create_group, self.conn, owning.EVERYONE, "Other")
        owning.create_group(self.conn, ines, "Example Troop")  # a name she cannot see says nothing about the other group
        owning.remove_member(self.conn, leo, group, self.leo)  # anyone may leave

    def test_adding_somebody_to_a_group_with_sensitive_lists_asks_for_the_password(self):
        group = self.troop(self.leo)
        self.give(INFO, (owning.GROUP, group))
        self.assertEqual(self.press(self.rosa, f"/settings/groups/{group}/add", person=self.ines).status_code, 422)
        self.assertNotIn(INFO, self.lists(self.ines))
        self.press(self.rosa, f"/settings/groups/{group}/add", person=self.ines, password=GOOD)
        self.assertIn(INFO, self.lists(self.ines))


class ConnectionTests(OwnersTestCase):
    def setUp(self):
        super().setUp()
        self.links = {}
        for uid in (None, self.rosa, self.leo):
            link, key = helpers.issue(self.conn, self.data, f"Example program {len(self.links)}", "suggest",
                                      ["documents", "stock"], owner=uid)
            self.links[uid] = (link.id, key)

    def api(self, uid, path):
        return self.client.get(f"/api/v1/{path}", base_url=BASE,
                               headers={"Authorization": f"Bearer {self.links[uid][1]}"})

    def tick(self, uid, lists):
        with db.transaction(self.conn):
            connections.write_lists(self.conn, self.links[uid][0], sorted(lists))

    def test_a_connection_reads_only_what_its_person_sees(self):
        for uid in self.links:
            self.assertEqual(self.api(uid, f"tables/{PAPERS}/records").status_code, 200)
        self.only_rosa()
        for uid in self.links:
            self.tick(uid, {PAPERS, ITEMS})  # even a tick that is still there gives nothing
            seen = self.api(uid, f"tables/{PAPERS}/records").status_code
            self.assertEqual(seen, 200 if uid == self.rosa else 404)
            for path in ("tables", "guide", "attention", "openapi.json", "me"):
                text = self.api(uid, path).get_data(as_text=True)
                self.assertEqual(PAPERS in text and path == "tables", uid == self.rosa and path == "tables", path)
                if uid != self.rosa:
                    self.assertNotIn(SECRET, text)
                    self.assertNotIn(PAPERS, text)
        users.turn_off(self.conn, self.leo)
        self.assertEqual(self.api(self.leo, "tables").get_json()["tables"], [])

    def test_a_new_connection_belongs_to_whoever_makes_it_and_a_new_owner_clears_the_ticks(self):
        page = self.see(self.leo, "/settings/connections")
        token = page.split('name="form_token" value="')[1].split('"')[0]
        self.press(self.leo, "/settings/connections", form_token=token, name="Made by Leo", access="read",
                   modules="documents", lists_shown="yes", lists=PAPERS)
        made = next(c for c in connections.load(self.conn) if c.name == "Made by Leo")
        self.assertEqual((made.owner, set(made.lists)), (self.leo, {PAPERS}))
        self.only_rosa()
        made = next(c for c in connections.load(self.conn) if c.name == "Made by Leo")
        self.assertEqual(set(made.lists), set())
        self.assertNotIn(PAPERS, self.see(self.leo, f"/settings/connections/{made.id}/crossed"))

    def test_nobody_else_widens_it_and_anyone_turns_it_off(self):
        link = self.links[self.rosa][0]
        page = self.see(self.leo, "/settings/connections")
        self.assertIn("Belongs to Rosa Garcia", page)
        self.assertNotIn(f"/settings/connections/{link}/consent", page)
        self.see(self.leo, f"/settings/connections/{link}/crossed", 404)
        for what in ("consent", "new-key"):
            self.assertEqual(self.press(self.leo, f"/settings/connections/{link}/{what}", lists_shown="yes",
                                        lists=ITEMS, health="yes").status_code, 403)
        self.assertEqual(self.press(self.leo, f"/settings/connections/{link}/turn-off").status_code, 302)
        self.assertFalse(helpers.get(self.conn, link).active)

    def test_a_tick_for_a_list_the_person_cannot_see_is_not_taken(self):
        self.only_rosa()
        link = self.links[self.leo][0]
        self.press(self.leo, f"/settings/connections/{link}/consent", lists_shown="yes", lists=[ITEMS, PAPERS])
        body = {"request_key": "invented-3", "why": "Invented", "entries": [
            {"table": PAPERS, "values": {"name": "Example", "kind": "other"}}]}
        answer = self.client.post("/api/v1/proposals", base_url=BASE, json=body,
                                  headers={"Authorization": f"Bearer {self.links[self.leo][1]}"})
        self.assertGreaterEqual(answer.status_code, 400)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__proposals").fetchone()[0], 0)
        self.assertNotIn(PAPERS, helpers.get(self.conn, link).lists or ())
        self.assertEqual(self.api(self.leo, f"tables/{PAPERS}/records").status_code, 404)

    def test_a_suggestion_for_it_is_not_on_review_or_in_the_count(self):
        rosa = helpers.get(self.conn, self.links[self.rosa][0])
        proposals.submit(self.conn, self.registry, rosa, {"request_key": "invented-1", "why": "Invented", "entries": [
            {"table": PAPERS, "values": {"name": "Quokka suggestion", "kind": "other"}}]})
        self.assertIn("Quokka suggestion", self.see(self.leo, "/review"))
        self.only_rosa()
        self.assertIn("Quokka suggestion", self.see(self.rosa, "/review"))
        self.assertIn("(1", self.see(self.rosa, "/"))
        self.assertNotIn("Quokka", self.see(self.leo, "/review"))
        self.assertNotIn(' waiting">', self.see(self.leo, "/"))


class ApprovalTests(OwnersTestCase):
    def test_only_the_person_says_yes_for_their_own_list(self):
        from dashboard.core import connections_approval as approval
        link, _key = helpers.issue(self.conn, self.data, "Example program", "read", ["people"], owner=self.leo)
        yes = approval.Yes(frozenset({INFO}), True, False, frozenset(), False)
        self.assertEqual([p["uid"] for p in approval.approvers(self.conn, self.registry, link, yes)], [self.rosa])
        self.give(INFO, (owning.PERSON, self.leo))
        self.assertEqual([p["uid"] for p in approval.approvers(self.conn, self.registry, link, yes)], [self.leo])


class RestoreTests(OwnersTestCase):
    def back(self, before):
        backups.daily(self.data)
        before()
        copies = restore.find(restore.folders(self.data, None, self.conn))
        copy = restore.check(copies[0], restore.known_tracks(self.report.loaded), full=True)
        self.conn.close()
        restore.restore(self.data, copy, self.report.loaded, seen=copy.stamp)
        self.conn = self.connect()

    def test_an_older_backup_does_not_open_a_list_or_a_group(self):
        def later():
            self.only_rosa()
            self.group = self.troop(self.leo)
            self.give(ITEMS, (owning.GROUP, self.group))
        self.back(later)
        self.assertEqual(owning.owners(self.conn)[PAPERS], (owning.PERSON, self.rosa))
        self.assertNotIn(PAPERS, self.lists(self.leo))
        self.assertIn(ITEMS, self.lists(self.leo))
        self.assertNotIn(ITEMS, self.lists(self.ines))

    def test_a_list_that_was_private_then_stays_so(self):
        self.only_rosa()
        self.back(lambda: self.give(PAPERS, HOME))
        self.assertNotIn(PAPERS, self.lists(self.leo))


if __name__ == "__main__":
    import unittest
    unittest.main()
