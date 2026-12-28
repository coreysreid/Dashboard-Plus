"""Tests for the second approval (decision 0368): a connection reads a sensitive detail only after an owner says yes with their password to exactly what was shown, only when it asks, never to suggest it, and never again once anything is taken back or restored."""
import dataclasses
import json
import re
from datetime import date
from unittest import mock

from test_users_password_0367 import BASE, GOOD, OTHER, PasswordTestCase
from dashboard.core import (connections, connections_approval as approval, connections_crossed as crossed, db, helpers,
                            records, restore, sensitive, users, users_password as passwords)

ITEMS, MOVES, INFO, EXITS = "stock__items", "stock__movements", "people__important_info", "home_layout__exits"
PRICE = (MOVES, "price")


class ApprovalTestCase(PasswordTestCase):
    MODULES = ("people", "stock", "home_layout", "medicine_doses", "pets")

    def setUp(self):
        super().setUp()
        self.registry = records.build_registry(self.report.loaded)
        store = records.Records(self.conn, self.registry)
        self.item = store.create(ITEMS, {"name": "Beans", "unit": "tin"})
        self.move = store.create(MOVES, {"item": self.item, "amount": "2", "reason": "bought", "happened_on": "2026-06-01",
                                         "price": "987.65", "price_basis": "total"})
        self.helper, self.key = helpers.issue(self.conn, self.data, "Pantry program", "suggest", ["stock"])

    def api(self, path, key=None):
        return self.client.get(f"/api/v1/{path}", base_url=BASE, headers={"Authorization": f"Bearer {key or self.key}"})

    def link(self, helper=None):
        return helpers.get(self.conn, (helper or self.helper).id)

    def tick(self, helper=None, sensitive_lists=(), lists=None, **more):
        """Save the form on a connection's card as the page would send it."""
        link = self.link(helper)
        given = helpers.given_lists(self.registry, link)
        boxes = [n for n in approval.possible_lists(self.registry, link)]
        return self.post(f"/settings/connections/{link.id}/consent", lists_shown="yes",
                         lists=sorted(given if lists is None else lists), sensitive_shown=boxes,
                         sensitive=list(sensitive_lists), **more)

    def answer(self, address, password=GOOD, by=None, answer="yes"):
        return self.post(address, answer=answer, by=by or self.rosa, password=password)

    def give_price(self):
        if not passwords.any_set(self.conn):
            passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        done = self.answer(self.tick(sensitive_lists=[MOVES]).headers["Location"])
        self.assertIn("saved=", done.headers["Location"])

    def price(self, include="?include=sensitive"):
        return self.api(f"tables/{MOVES}/records/{self.move}{include}").get_json()["record"]["values"].get("price")

    def lines(self, action):
        return [(r["actor"], json.loads(r["after"])) for r in self.conn.execute(
            "SELECT actor, after FROM core__audit WHERE table_name = 'core__helpers' AND action = ? ORDER BY id", (action,))]


class GivingTests(ApprovalTestCase):
    def test_nothing_is_given_until_an_owner_types_the_password(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        passwords.set_first(self.conn, self.leo, OTHER, OTHER)  # a member
        address = self.tick(sensitive_lists=[MOVES]).headers["Location"]
        page = self.get(address)
        self.assertIn("Let Pantry program read this?", page)
        self.assertIn("What you paid (optional): money", page)
        self.assertNotIn("987", page)
        self.assertNotIn(GOOD, page)
        self.assertNotIn("Leo Garcia", page)  # only an owner can say yes
        for by, password in ((self.rosa, OTHER), (self.rosa, ""), (self.leo, OTHER), ("nobody", GOOD)):
            answer = self.answer(address, password, by)
            self.assertEqual(answer.status_code, 422)
            self.assertIsNone(self.price())
        self.assertEqual(self.link().sensitive_yes, frozenset())
        self.assertEqual(self.lines(approval.ACTION), [])
        self.assertEqual(self.answer(address).status_code, 302)
        self.assertEqual(self.price(), 987.65)
        (actor, after), = self.lines(approval.ACTION)
        self.assertEqual(actor, f"user:{self.rosa}")
        self.assertTrue(after["password"])
        self.assertIn("stock__movements.price", after["given"])
        self.assertNotIn("987", json.dumps(after))
        self.assertEqual(self.answer(address).status_code, 409)  # used once

    def test_without_any_password_a_sensitive_detail_cannot_be_given_at_all(self):
        address = self.tick(sensitive_lists=[MOVES]).headers["Location"]
        page = self.get(address)
        self.assertIn("No owner has a password yet", page)
        self.assertNotIn('type="password"', page)
        self.assertEqual(self.answer(address, "").status_code, 422)
        self.assertIsNone(self.price())
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        self.assertEqual(self.answer(address).status_code, 302)  # the page waited while one was set
        self.assertEqual(self.price(), 987.65)

    def test_no_gives_nothing_and_forgets_it(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        address = self.tick(sensitive_lists=[MOVES]).headers["Location"]
        self.assertEqual(self.answer(address, answer="no").status_code, 302)
        self.assertEqual(self.answer(address).status_code, 409)
        self.assertIsNone(self.price())

    def test_a_program_that_does_not_ask_sees_what_it_always_did(self):
        paths = ("me", "tables", "attention", f"tables/{MOVES}/records", f"tables/{MOVES}/records/{self.move}")
        before = {p: self.api(p).get_data(as_text=True) for p in paths}
        self.assertEqual(before[paths[4]], self.api(paths[4] + "?include=sensitive").get_data(as_text=True))  # no yes yet
        self.give_price()
        for path in paths:
            self.assertEqual(self.api(path).get_data(as_text=True), before[path], path)
        self.assertFalse(self.api("me").get_json()["private_details"])
        self.assertTrue(self.api("me?include=sensitive").get_json()["private_details"])
        for word in ("yes", "SENSITIVE", "", "all"):
            self.assertIsNone(self.price(f"?include={word}"))

    def test_only_the_list_ticked_and_only_that_connection(self):
        other, key = helpers.issue(self.conn, self.data, "Other program", "read", ["stock"])
        self.give_price()
        answer = self.api(f"tables/{MOVES}/records/{self.move}?include=sensitive", key).get_json()
        self.assertNotIn("price", answer["record"]["values"])
        for info in self.registry.values():
            link = self.link()
            with_yes = connections.may_cross(link, self.registry, info.name, include_sensitive=True)
            without = connections.may_cross(link, self.registry, info.name)
            if info.name != MOVES:
                self.assertEqual((with_yes.yes, with_yes.details, with_yes.kept), (without.yes, without.details, without.kept))
            self.assertEqual(without.sensitive, frozenset())
        self.assertEqual(self.link(other).sensitive_yes, frozenset())

    def test_a_sensitive_detail_is_read_and_never_suggested(self):
        self.give_price()
        spec = next(t for t in self.api("tables?include=sensitive").get_json()["tables"] if t["table"] == MOVES)
        column = next(c for c in spec["columns"] if c["name"] == "price")
        self.assertEqual((column["sensitive"], column["can_suggest"], column["can_change"]), (True, False, False))
        body = {"request_key": "r1", "why": "Invented", "entries": [{"table": MOVES, "values": {
            "item": self.item, "amount": "1", "reason": "bought", "price": "3.00"}}]}
        answer = self.client.post("/api/v1/proposals?include=sensitive", base_url=BASE, headers={
            "Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}, data=json.dumps(body))
        self.assertEqual(answer.status_code // 100, 4)
        self.assertIn("private", answer.get_data(as_text=True).lower())
        guide = self.api("guide").get_json()["text"]
        self.assertIn("Sensitive, to read only when asked for:", guide)
        self.assertNotIn("987", guide)

    def test_what_changed_since_the_page_was_shown_asks_again(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)

        def turn_off():
            helpers.turn_off(self.conn, self.data, self.helper.id)
        changes = (lambda: sensitive.mark(self.conn, self.registry, {(MOVES, "notes")}),
                   lambda: helpers.set_lists(self.conn, self.helper.id, self.registry, {ITEMS}, set()),
                   lambda: helpers.set_lists(self.conn, self.helper.id, self.registry, {MOVES}, set()), turn_off)
        for change in changes:
            address = self.tick(sensitive_lists=[MOVES]).headers.get("Location")
            change()
            answer = self.answer(address)
            self.assertEqual(answer.status_code, 409)
            self.assertIn("changed since this page was made", answer.get_data(as_text=True))
            self.assertEqual(self.link().sensitive_yes, frozenset())
            if self.link().active:
                helpers.set_lists(self.conn, self.helper.id, self.registry, {ITEMS, MOVES}, {ITEMS, MOVES})

    def test_a_yes_waits_half_an_hour_and_no_longer(self):
        from dashboard.web import users_approval_page as page
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        address = self.tick(sensitive_lists=[MOVES]).headers["Location"]
        late = page.time.monotonic() + page.SECONDS + 1
        with mock.patch.object(page.time, "monotonic", lambda: late):
            self.assertEqual(self.answer(address).status_code, 409)
        self.assertEqual(self.link().sensitive_yes, frozenset())

    def test_no_connection_can_approve_or_see_that_one_waits(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        address = self.tick(sensitive_lists=[MOVES]).headers["Location"]
        stranger, head = self.app.test_client(), {"Authorization": f"Bearer {self.key}"}
        self.assertEqual(stranger.get(address, base_url=BASE, headers=head).status_code, 302)
        self.assertEqual(stranger.post(address, base_url=BASE, headers=head, data={
            "answer": "yes", "by": self.rosa, "password": GOOD}).status_code, 302)
        self.assertEqual(self.client.post(address, base_url=BASE, data={
            "answer": "yes", "by": self.rosa, "password": GOOD}).status_code, 400)  # no page token
        self.assertEqual(self.link().sensitive_yes, frozenset())
        token = address.rsplit("/", 1)[1]
        for path in ("me", "guide", "tables", "batches"):
            self.assertNotIn(token, self.api(path).get_data(as_text=True))


class HealthAndHintTests(ApprovalTestCase):
    def setUp(self):
        super().setUp()
        self.helper, self.key = helpers.issue(self.conn, self.data, "House program", "read",
                                              ["people", "home_layout", "medicine_doses"])

    def test_with_no_password_they_are_ticked_as_before(self):
        self.assertIn("saved=", self.tick(health="yes", access_hints="yes").headers["Location"])
        self.assertTrue(self.link().reads_health and self.link().reads_access_hints)

    def test_once_anyone_has_a_password_an_owner_says_yes(self):
        passwords.set_first(self.conn, self.leo, OTHER, OTHER)  # even only a member's
        address = self.tick(health="yes", access_hints="yes").headers["Location"]
        self.assertFalse(self.link().reads_health or self.link().reads_access_hints)
        self.assertEqual(self.answer(address, OTHER, self.leo).status_code, 422)
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        page = self.get(address)
        for words in ("Health lists", "Access hints", "Important details"):
            self.assertIn(words, page)
        self.answer(address)
        self.assertTrue(self.link().reads_health and self.link().reads_access_hints)
        self.assertEqual([a for a, _after in self.lines("helper_health_yes")], [f"user:{self.rosa}"])

    def test_a_new_connection_gets_its_key_and_waits_for_the_yes(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        form = re.search(r'name="form_token" value="([^"]+)"', self.get("/settings/connections")).group(1)
        answer = self.post("/settings/connections", form_token=form, name="Clinic program", access="read",
                           modules=["people"], health="yes")
        self.assertEqual(answer.status_code, 201)
        made = helpers.all_helpers(self.conn)
        link = next(h for h in made if h.name == "Clinic program")
        self.assertFalse(link.reads_health)
        address = re.search(r'href="(/settings/connections/approve/[^"]+)"', answer.get_data(as_text=True)).group(1)
        self.answer(address)
        self.assertTrue(helpers.get(self.conn, link.id).reads_health)

    def test_a_health_list_ticked_later_waits_too(self):
        helpers.set_lists(self.conn, self.helper.id, self.registry, {INFO}, set())
        helpers.set_yes(self.conn, self.helper.id, "health", True)
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        given = helpers.given_lists(self.registry, self.link())
        address = self.tick(lists=given | {INFO}, health="yes").headers["Location"]
        self.assertNotIn(INFO, helpers.allowed_registry(self.registry, self.link()))
        self.answer(address)
        self.assertIn(INFO, helpers.allowed_registry(self.registry, self.link()))

    def test_health_details_need_the_health_yes_and_go_with_it(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        saved = self.tick(sensitive_lists=[INFO]).headers["Location"]  # no health yes: nothing to ask, and it says so
        self.assertIn("saved=", saved)
        self.assertIn("sensitive details of a health list were not given", self.get(saved))
        self.assertNotIn("were not given", self.get(self.tick().headers["Location"]))
        self.answer(self.tick(sensitive_lists=[INFO], health="yes").headers["Location"])
        self.assertIn((INFO, "detail"), self.link().sensitive_yes)
        self.tick(sensitive_lists=[INFO])  # health unticked
        self.assertEqual(self.link().sensitive_yes, frozenset())
        passwords.remove(self.conn, self.rosa, GOOD)
        self.tick(health="yes")  # ticked again with no password about: the details do not come back with it
        self.assertEqual(connections.may_cross(self.link(), self.registry, INFO, include_sensitive=True).sensitive,
                         frozenset())

    def test_everything_never_means_what_no_connection_is_given(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        helpers.set_lists(self.conn, self.helper.id, self.registry, {"people__people"}, set())
        address = self.post(f"/settings/connections/{self.helper.id}/consent", everything="yes").headers["Location"]
        self.assertNotIn("people__people", helpers.given_lists(self.registry, self.link()))  # waits with the rest
        self.assertIn("Dashboard Plus cannot check that for you", self.get(address))
        self.answer(address)
        link = self.link()
        crossing = {n: connections.may_cross(link, self.registry, n, include_sensitive=True) for n in self.registry}
        self.assertTrue(link.reads_health and link.reads_access_hints and crossing["people__people"].yes)
        for name, info in self.registry.items():
            if info.table.private or info.module.name not in link.modules:
                self.assertFalse(crossing[name].yes, name)
        self.assertIn("access_hint", crossing[EXITS].details)
        for name in self.registry:  # an old code stays unseen, whatever is ticked (0140, 0141)
            self.assertNotIn("access_details", crossing[name].details, name)
        self.assertNotIn("access_details", json.dumps(sorted(link.sensitive_yes)))

    def test_a_detail_the_program_says_never_leaves_stays_even_with_a_yes_in_the_file(self):
        self.helper, self.key = helpers.issue(self.conn, self.data, "Pantry two", "read", ["stock"])
        self.give_price()
        info = self.registry[MOVES]
        price = dataclasses.replace(info.table.columns["price"], travels_fixed="Invented: never leaves.")
        fixed = dataclasses.replace(info, table=dataclasses.replace(
            info.table, columns={**info.table.columns, "price": price}))
        registry = {**self.registry, MOVES: fixed}
        self.assertIn(PRICE, self.link().sensitive_yes)
        self.assertIn("price", connections.may_cross(self.link(), registry, MOVES, include_sensitive=True).kept)
        self.assertNotIn("price", approval.details(registry, frozenset(), MOVES))


class TakingBackTests(ApprovalTestCase):
    def test_unticking_takes_it_back_at_once_with_no_password(self):
        self.give_price()
        self.assertIn("saved=", self.tick().headers["Location"])
        self.assertIsNone(self.price())
        self.assertEqual(self.lines(approval.ACTION)[-1][1]["given"], [])

    def test_a_list_taken_back_and_ticked_again_does_not_bring_it_back(self):
        self.give_price()
        self.tick(sensitive_lists=[MOVES], lists={ITEMS})
        self.assertNotIn(MOVES, helpers.given_lists(self.registry, self.link()))
        self.tick(lists={ITEMS, MOVES})
        self.assertIsNone(self.price())

    def test_what_is_taken_back_holds_even_when_the_rest_waits(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        self.tick(sensitive_lists=[MOVES], lists={MOVES})
        self.assertEqual(helpers.given_lists(self.registry, self.link()), {MOVES})

    def test_a_detail_marked_later_is_not_covered_by_the_old_yes(self):
        self.give_price()
        sensitive.mark(self.conn, self.registry, {(MOVES, "notes")})
        crossing = connections.may_cross(self.link(), self.registry, MOVES, include_sensitive=True)
        self.assertIn("notes", crossing.kept)
        self.assertIn("price", crossing.details)
        self.assertIn("Not included yet: ", self.get("/settings/connections"))
        address = self.tick(sensitive_lists=[MOVES]).headers["Location"]  # saving asks about the new one only
        self.assertNotIn("What you paid", self.get(address))
        self.answer(address, answer="no")
        self.assertEqual(self.price(), 987.65)  # what was given stays

    def test_taking_a_mark_off_needs_the_password_once_there_is_one(self):
        key = f"{MOVES}.notes"
        for password_set in (False, True):
            sensitive.mark(self.conn, self.registry, {(MOVES, "notes")})
            if password_set:
                passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
                for bad in ({}, {"by": self.rosa, "password": OTHER}, {"by": self.leo, "password": GOOD}):
                    self.assertEqual(self.post("/settings/sensitive/take-off", detail=key, sure="yes", **bad).status_code, 422)
                    self.assertIn((MOVES, "notes"), sensitive.marks(self.conn))
            more = {"by": self.rosa, "password": GOOD} if password_set else {}
            self.assertEqual(self.post("/settings/sensitive/take-off", detail=key, sure="yes", **more).status_code, 302)
            self.assertNotIn((MOVES, "notes"), sensitive.marks(self.conn))

    def test_a_restore_and_its_undo_take_every_yes_back(self):
        self.give_price()
        name = db.backup_to(self.conn, self.data / "backups" / "daily-2026-01-01.db").name
        self.conn.close()
        copy = restore.get({"data": self.data / "backups"}, "data", name)
        restore.restore(self.data, copy, self.report.loaded)
        self.conn = self.connect()
        self.assertEqual(self.link().sensitive_yes, frozenset())
        self.assertIsNone(self.price())
        self.conn.close()
        restore.undo(self.data, self.report.loaded)
        self.conn = self.connect()
        self.assertEqual(self.link().sensitive_yes, frozenset())
        self.assertEqual({line["list"]: line["sensitive"] for line in crossed.lines(
            self.conn, self.helper.id, date.today().isoformat())}, {MOVES: 0})  # what crossed today is kept


class RecordedTests(ApprovalTestCase):
    def test_what_crossed_says_how_many_held_a_sensitive_detail_and_never_a_value(self):
        self.give_price()
        records.Records(self.conn, self.registry).create(MOVES, {"item": self.item, "amount": "1", "reason": "bought",
                                                                 "happened_on": "2026-06-02"})  # nothing paid
        self.api(f"tables/{MOVES}/records")
        self.api(f"tables/{MOVES}/records?include=sensitive")
        line, = crossed.lines(self.conn, self.helper.id, date.today().isoformat())
        self.assertEqual((line["read"], line["sensitive"]), (4, 1))
        page = self.get(f"/settings/connections/{self.helper.id}/crossed")
        self.assertIn("4 (1 with sensitive details)", page)
        self.assertRegex(page, r"Rosa Garcia let it read the sensitive details of [^<]+ \(with a password\)")
        self.tick()
        page = self.get(f"/settings/connections/{self.helper.id}/crossed")
        self.assertIn("took back the sensitive details of", page)
        for value in ("987", "Beans", GOOD):
            self.assertNotIn(value, page)

    def test_if_it_cannot_be_kept_nothing_is_sent(self):
        self.give_price()
        with mock.patch.object(crossed, "_add_sensitive", side_effect=OSError("no room")), self.assertLogs(level="ERROR"):
            answer = self.api(f"tables/{MOVES}/records?include=sensitive")
        self.assertEqual(answer.status_code, 500)
        self.assertNotIn("987", answer.get_data(as_text=True))
        self.assertEqual(crossed.lines(self.conn, self.helper.id, date.today().isoformat()), [])

    def test_its_record_stays_small(self):
        with db.transaction(self.conn):
            for span in ("2020-01-05", "2020-01-06", "2025-02-01", "2025-02-02"):
                crossed._add(self.conn, self.helper.id, span, MOVES, crossed.READ, 3, 1)
                crossed._add_sensitive(self.conn, self.helper.id, span, MOVES, 2)
            crossed.add_up_older(self.conn, self.helper.id, date(2026, 12, 1))
        self.assertEqual({s: crossed.lines(self.conn, self.helper.id, s)[0]["sensitive"]
                          for s in crossed.spans(self.conn, self.helper.id)}, {"2025-02": 4, "earlier": 4})

    def test_only_a_uid_is_kept_as_who_said_yes(self):
        self.give_price()
        for row in self.conn.execute(f"SELECT * FROM {connections.SENSITIVE}"):
            self.assertEqual((row["list_name"], row["given_by"]), (MOVES, self.rosa))
            self.assertIn(row["detail"], self.registry[MOVES].table.columns)
        users.rename(self.conn, self.rosa, "Rosa Invented")
        self.assertIn("Rosa Invented", self.get(f"/settings/connections/{self.helper.id}/crossed"))


DOSES, PEOPLE = "medicine_doses__doses", "people__people"


class PrivateMedicalListTests(ApprovalTestCase):
    """A private medical list, such as medicine doses, can be read once an owner says yes to it by name (decision 0408)."""

    def setUp(self):
        super().setUp()
        store = records.Records(self.conn, self.registry)
        person = store.create(PEOPLE, {"name": "Invented Person"})
        medicine = store.create(INFO, {"person": person, "kind": "medication", "detail": "Inventamol"})
        self.dose = store.create(DOSES, {"recipient": person, "medication": medicine, "given_at": "2026-06-01T08:00",
                                         "amount": 2, "unit": "tablet"})
        self.reader, self.reader_key = helpers.issue(self.conn, self.data, "Care program", "suggest", ["people"])
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)

    def dose_answer(self, include="?include=sensitive"):
        return self.api(f"tables/{DOSES}/records/{self.dose}{include}", self.reader_key)

    def ask(self, **more):
        link = self.link(self.reader)
        return self.post(f"/settings/connections/{link.id}/consent", lists_shown="yes", lists=[PEOPLE, INFO],
                         sensitive_shown=[DOSES], **more)

    def give(self):
        done = self.answer(self.ask(sensitive=[DOSES], health="yes").headers["Location"])
        self.assertIn("saved=", done.headers["Location"])

    def test_it_starts_off_labelled_and_needs_an_owners_password(self):
        page = self.get("/settings/connections")
        self.assertRegex(page, rf'value="{DOSES}" >[^<]*Medicine doses <strong[^>]*>Sensitive: medical</strong>')
        address = self.ask(sensitive=[DOSES], health="yes").headers["Location"]
        self.assertEqual(self.dose_answer().status_code, 404)  # waiting is not giving
        self.assertIn("<strong>Medicine doses</strong> (Medicine doses): the whole list, a health list", self.get(address))
        self.assertEqual(self.answer(address, OTHER).status_code, 422)
        self.assertEqual(self.dose_answer().status_code, 404)
        self.answer(address)
        self.assertEqual(self.dose_answer().get_json()["record"]["values"]["amount"], 2)
        self.assertIn("let it read the sensitive details of Medicine doses",
                      self.get(f"/settings/connections/{self.reader.id}/crossed"))

    def test_only_a_request_that_asks_is_answered_and_nothing_else_repeats_it(self):
        self.give()
        self.assertEqual(self.dose_answer("").status_code, 404)
        tables = [t["table"] for t in self.api("tables", self.reader_key).get_json()["tables"]]
        self.assertNotIn(DOSES, tables)
        spec, = [t for t in self.api("tables?include=sensitive", self.reader_key).get_json()["tables"] if t["table"] == DOSES]
        self.assertFalse(spec["can_suggest"] or spec["can_suggest_changes"])
        for path in ("attention", "attention?include=sensitive", "guide?include=sensitive"):
            self.assertNotIn("Inventamol", self.api(path, self.reader_key).get_data(as_text=True))
        self.assertIn(f"Medicine doses ({DOSES}): look only.", self.api("guide", self.reader_key).get_json()["text"])
        self.assertEqual(self.api(f"tables/{DOSES}/records?include=sensitive").status_code, 404)  # another connection

    def test_nothing_can_be_suggested_into_it(self):
        self.give()
        for entry in ({"table": DOSES, "values": {"amount": 1}},
                      {"kind": "change", "table": DOSES, "id": self.dose, "revision": 1, "set": {"amount": 1}}):
            answer = self.client.post("/api/v1/proposals?include=sensitive", base_url=BASE,
                                      headers={"Authorization": f"Bearer {self.reader_key}"},
                                      json={"request_key": "k", "why": "x", "entries": [entry]})
            self.assertGreaterEqual(answer.status_code, 400)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM core__proposals").fetchone()[0], 0)

    def test_taking_back_the_list_or_health_lists_stops_it_at_once_and_ticking_health_again_does_not_return_it(self):
        self.give()
        self.ask(health="yes")  # the list's own box unticked, no password
        self.assertEqual(self.dose_answer().status_code, 404)
        self.give_again()
        self.ask(sensitive=[DOSES])  # health lists unticked
        self.assertEqual(self.dose_answer().status_code, 404)
        self.answer(self.ask(health="yes").headers["Location"])
        self.assertEqual(self.dose_answer().status_code, 404)

    def give_again(self):
        self.answer(self.ask(sensitive=[DOSES], health="yes").headers["Location"])
        self.assertEqual(self.dose_answer().status_code, 200)

    def test_saving_other_ticks_keeps_it_and_a_restore_takes_it_back(self):
        self.give()
        helpers.set_lists(self.conn, self.reader.id, self.registry, {INFO}, set())  # another list taken back
        self.assertEqual(self.dose_answer().status_code, 200)
        self.assertNotIn("medication", self.dose_answer().get_json()["record"]["values"])  # a link to a list it lost
        approval.clear(self.conn)  # what a restore does
        self.assertEqual(self.dose_answer().status_code, 404)

    def test_give_it_everything_never_includes_it(self):
        waiting = approval.everything(self.registry, self.link(self.reader))
        self.assertNotIn(DOSES, set(waiting.lists) | {n for n, _d in waiting.details})

    def test_a_bank_file_layout_can_never_be_named(self):
        for info in self.registry.values():
            self.assertEqual(connections.by_name_only(info), bool(info.table.private and info.table.health))
