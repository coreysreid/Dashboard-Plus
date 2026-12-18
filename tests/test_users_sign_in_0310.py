"""Tests for decision 0310: sign-in with a name and a PIN, kept as a hash only, off in a one-person home, turned on only once everyone who is on has a PIN, with a slow-down, recovery codes, an owner's reset, a reset file, a time-out, named history, and nothing in export, sync, helpers or a restore."""
import html
import io
import logging
import os
import re
import shutil
import sqlite3
import zipfile
from datetime import date, datetime, timedelta, timezone
from unittest import mock

from support import ROOT, TempDirTestCase
from dashboard import __version__
from dashboard.core import backups, db, export, helpers, records, restore, settings, startup, sync, users
from dashboard.core import users_sign_in as sign_in
from dashboard.web.app import create_app

PORT = 5172
BASE = f"http://127.0.0.1:{PORT}"
PEOPLE = "people__people"
ROSA_PIN, LEO_FIRST, LEO_PIN = "473920", "582014", "640317"
START = datetime(2026, 6, 1, 9, 0, tzinfo=timezone.utc)


class Clock:
    """A clock the test moves on by hand."""

    def __init__(self):
        self.at = START

    def __call__(self):
        return self.at

    def move(self, **amount):
        self.at += timedelta(**amount)


class SignInCase(TempDirTestCase):
    MODULES = ("people", "stock")

    def setUp(self):
        super().setUp()
        for name in self.MODULES:
            shutil.copytree(ROOT / "modules" / name, self.tmp / "modules" / name)
        self.data = self.tmp / "data"
        self.report = startup.prepare(self.data, self.tmp / "modules")
        self.registry = records.build_registry(self.report.loaded)
        conn = self.connect()
        records.Records(conn, self.registry).create(PEOPLE, {"name": "Rosa Garcia", "lives_here": True})
        settings.put(conn, "setup.done", True)
        self.rosa = users.ensure_owner(conn)["uid"]
        self.clock = Clock()
        patcher = mock.patch.object(sign_in, "now", self.clock)
        patcher.start()
        self.addCleanup(patcher.stop)

    def connect(self):
        conn = db.connect(self.data / "dashboard.db")
        self.addCleanup(conn.close)
        return conn

    def add_leo(self) -> str:
        return users.add(self.connect(), "Leo Garcia")["uid"]

    def client(self):
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        client.get("/help?key=k", base_url=BASE)
        client.csrf = app.config["CSRF_TOKEN"]
        return client

    def get(self, client, path):
        return client.get(path, base_url=BASE)

    def post(self, client, path, **data):
        return client.post(path, base_url=BASE, data={"_csrf": client.csrf, **data})

    def sign_in(self, client, uid, pin, **extra):
        return self.post(client, "/sign-in", person=uid, pin=pin, **extra)

    def set_up_two(self, on=True):
        """Rosa (owner) and Leo (member) with PINs; Leo has chosen his own; sign-in on unless told otherwise."""
        leo = self.add_leo()
        conn = self.connect()
        self.rosa_code = sign_in.first_owner_pin(conn, self.rosa, ROSA_PIN, ROSA_PIN)
        sign_in.give_first_pin(conn, self.rosa, leo, LEO_FIRST, LEO_FIRST)
        sign_in.sign_in(conn, leo, LEO_FIRST)
        self.leo_code = sign_in.choose_own_pin(conn, leo, LEO_PIN, LEO_PIN)
        if on:
            sign_in.turn_on(conn, self.data, self.rosa)
        return leo


class HashTests(SignInCase):
    def test_only_a_salted_scrypt_hash_is_kept(self):
        first, second = sign_in.hash_secret(ROSA_PIN), sign_in.hash_secret(ROSA_PIN)
        self.assertTrue(first.startswith("scrypt$16384$8$1$"))
        self.assertNotEqual(first, second)  # a random salt each time
        self.assertNotIn(ROSA_PIN, first)
        self.assertTrue(sign_in.matches(ROSA_PIN, first))
        self.assertFalse(sign_in.matches("473921", first))
        self.assertFalse(sign_in.matches(ROSA_PIN, None))
        self.assertFalse(sign_in.matches(ROSA_PIN, "plain$text"))

    def test_the_pin_rules(self):
        for typed, words in (("12345", "6 to 12 digits"), ("12a456", "6 to 12 digits"), ("1" * 13, "6 to 12 digits"),
                             ("٤٧٣٩٢٠", "6 to 12 digits"), ("111111", "too easy"), ("123456", "too easy"),
                             ("987654", "too easy"), ("890123", "too easy")):
            with self.subTest(typed), self.assertRaises(sign_in.SignInError) as refused:
                sign_in.check_pin(typed, typed)
            self.assertIn(words, str(refused.exception))
        with self.assertRaises(sign_in.SignInError) as refused:
            sign_in.check_pin(ROSA_PIN, "473929")
        self.assertIn("not the same", str(refused.exception))
        self.assertEqual(sign_in.check_pin(" 473920 ", "473920"), ROSA_PIN)

    def test_no_pin_or_code_is_in_the_data_file_or_the_log(self):
        with self.assertLogs("dashboard", level="DEBUG") as logged:
            logging.getLogger("dashboard").debug("start")
            leo = self.set_up_two()
            client = self.client()
            self.sign_in(client, leo, "906151")
        conn = self.connect()
        dump = "\n".join(conn.iterdump())
        for secret in (ROSA_PIN, LEO_FIRST, LEO_PIN, "906151", self.rosa_code, self.leo_code.replace("-", "")):
            self.assertNotIn(secret, dump)
            self.assertNotIn(secret, "\n".join(logged.output))
        columns = {r[1] for r in conn.execute("PRAGMA table_info(core__users)")}
        self.assertNotIn("pin_hash", columns)  # the list of people stays as in decision 0309


class OfferedTests(SignInCase):
    def test_off_in_a_one_person_home(self):
        client = self.client()
        self.assertEqual(self.get(client, "/").status_code, 200)
        page = self.get(client, "/settings/sign-in").get_data(as_text=True)
        self.assertIn("Sign-in is off.", page)
        self.assertIn("Not offered yet", page)
        self.assertNotIn('action="/settings/sign-in/owner-pin"', page)
        response = self.post(client, "/settings/sign-in/owner-pin", person=self.rosa, pin=ROSA_PIN, again=ROSA_PIN)
        self.assertEqual(response.status_code, 422)
        self.assertIn("two or more people who are on", response.get_data(as_text=True))
        self.assertIsNone(self.connect().execute("SELECT pin_hash FROM core__sign_in").fetchone())
        self.assertIn('href="/settings/sign-in"', self.get(client, "/settings").get_data(as_text=True))

    def test_offered_with_two_and_the_owner_goes_first(self):
        leo = self.add_leo()
        client = self.client()
        page = self.get(client, "/settings/sign-in").get_data(as_text=True)
        self.assertIn("1. An owner chooses a PIN", page)
        self.assertIn("Owner: <strong>Rosa Garcia</strong>", page)
        self.assertIn("Signing in hides only what is one person's.", page)  # decision 0311 changed these words
        self.assertIn("Sign-in is off.", self.get(client, "/settings/who-uses").get_data(as_text=True))
        with self.assertRaises(sign_in.SignInError):  # a first PIN for Leo before the owner has one
            sign_in.give_first_pin(self.connect(), self.rosa, leo, LEO_FIRST, LEO_FIRST)
        with self.assertRaises(sign_in.SignInError):  # a member cannot be the first
            sign_in.first_owner_pin(self.connect(), leo, LEO_PIN, LEO_PIN)
        response = self.post(client, "/settings/sign-in/owner-pin", person=self.rosa, pin=ROSA_PIN, again=ROSA_PIN)
        self.assertEqual(response.status_code, 200)
        shown = response.get_data(as_text=True)
        code = re.search(r"data-recovery-code>([A-Z0-9-]+)<", shown).group(1)
        self.assertRegex(code, r"^[A-Z2-9]{4}-[A-Z2-9]{4}-[A-Z2-9]{4}$")
        self.assertIn("It is shown only now.", shown)
        self.assertNotIn(code, self.get(client, "/settings/sign-in").get_data(as_text=True))
        with self.assertRaises(sign_in.SignInError):  # only one first owner PIN, then it is the owner's own to change
            sign_in.first_owner_pin(self.connect(), self.rosa, "902714", "902714")
        line = self.connect().execute("SELECT actor, action, user_uid FROM core__sign_in_log").fetchone()
        self.assertEqual(tuple(line), ("person", "owner_pin", self.rosa))

    def test_cannot_turn_on_until_every_person_who_is_on_has_a_pin(self):
        leo = self.add_leo()
        conn = self.connect()
        sign_in.first_owner_pin(conn, self.rosa, ROSA_PIN, ROSA_PIN)
        with self.assertRaises(sign_in.SignInError) as refused:
            sign_in.turn_on(conn, self.data, self.rosa)
        self.assertIn("Still without one: Leo Garcia", str(refused.exception))
        with self.assertRaises(sign_in.SignInError):  # a member can never turn it on
            sign_in.turn_on(conn, self.data, leo)
        client = self.client()
        self.sign_in(client, self.rosa, ROSA_PIN)
        page = self.get(client, "/settings/sign-in").get_data(as_text=True)
        self.assertIn("Still without one: Leo Garcia.", page)
        self.assertNotIn('action="/settings/sign-in/on"', page)
        self.assertEqual(self.post(client, "/settings/sign-in/on").status_code, 409)
        self.assertFalse(sign_in.is_on(self.data))
        self.post(client, f"/settings/sign-in/{leo}/first-pin", pin=LEO_FIRST, again=LEO_FIRST)
        mia = users.add(self.connect(), "Mia Garcia")["uid"]
        users.turn_off(self.connect(), mia)  # someone turned off needs no PIN
        page = self.get(client, "/settings/sign-in").get_data(as_text=True)
        self.assertIn('action="/settings/sign-in/on"', page)
        response = self.post(client, "/settings/sign-in/on")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(sign_in.is_on(self.data))
        users.turn_on(self.connect(), mia)  # turned back on with no PIN: only Mia waits for one, nobody else
        self.assertEqual(sign_in.missing(sign_in.people(self.connect())), ["Mia Garcia"])
        self.assertEqual(self.get(client, "/").status_code, 200)

    def test_every_existing_page_works_as_before_while_sign_in_is_off(self):
        self.set_up_two(on=False)
        client = self.client()
        for path in ("/", "/settings", f"/t/{PEOPLE}", "/settings/who-uses", "/attention"):
            self.assertEqual(self.get(client, path).status_code, 200, path)
        self.assertEqual(self.post(client, "/settings/who-uses/add", name="Invented Friend").status_code, 302)


class SignedInTests(SignInCase):
    def test_every_page_needs_a_person_but_sign_in_help_and_static(self):
        self.set_up_two()
        client = self.client()
        response = self.get(client, f"/t/{PEOPLE}?sort=name")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/sign-in?next=%2Ft%2Fpeople__people%3Fsort%3Dname")
        for path in ("/", "/settings", "/settings/sign-in", "/close", "/attention"):
            self.assertTrue(self.get(client, path).location.startswith("/sign-in"), path)
        self.assertEqual(self.post(client, "/settings/who-uses/add", name="Sneaky").status_code, 302)
        self.assertEqual(len(users.listing(self.connect())), 2)
        for path in ("/sign-in", "/sign-in/forgot", "/help", "/help/sharing", "/static/common.js"):
            self.assertEqual(self.get(client, path).status_code, 200, path)
        page = self.get(client, "/sign-in").get_data(as_text=True)
        self.assertIn("Rosa Garcia", page)
        self.assertNotIn("Sign out", page)
        response = self.sign_in(client, self.rosa, ROSA_PIN, next="/t/people__people?sort=name")
        self.assertEqual(response.location, "/t/people__people?sort=name")
        page = self.get(client, "/").get_data(as_text=True)
        self.assertIn("Signed in as Rosa Garcia", page)
        self.assertIn('<a href="/sign-out">Sign out</a>', page)
        self.assertEqual(self.get(client, "/sign-out").location, "/sign-in?out=1")
        self.assertIn("Signed out.", self.get(client, "/sign-in?out=1").get_data(as_text=True))
        self.assertTrue(self.get(client, "/").location.startswith("/sign-in"))

    def test_another_site_is_never_the_next_page(self):
        self.set_up_two()
        client = self.client()
        for wanted in ("https://example.com/", "//example.com/", "/\\example.com"):
            self.assertEqual(self.sign_in(client, self.rosa, ROSA_PIN, next=wanted).location, "/", wanted)
            self.get(client, "/sign-out")

    def test_the_launch_cookie_and_page_token_are_still_needed(self):
        self.set_up_two()
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        stranger = app.test_client()
        self.assertEqual(stranger.post("/sign-in", base_url=BASE, data={"person": self.rosa, "pin": ROSA_PIN}
                                       ).location, "/start")
        client = self.client()
        self.assertEqual(client.post("/sign-in", base_url=BASE, data={"person": self.rosa, "pin": ROSA_PIN}
                                     ).status_code, 400)

    def test_history_names_the_person_signed_in(self):
        self.set_up_two()
        client = self.client()
        self.sign_in(client, self.rosa, ROSA_PIN)
        response = self.post(client, f"/t/{PEOPLE}/new", name="Invented Neighbour")
        self.assertEqual(response.status_code, 302)
        conn = self.connect()
        made = conn.execute(f"SELECT id, source FROM {PEOPLE} WHERE name = 'Invented Neighbour'").fetchone()
        self.assertEqual(made["source"], "person")  # the record's own source is unchanged: helpers read it
        actor = conn.execute("SELECT actor FROM core__audit WHERE table_name = ? AND record_id = ?",
                             (PEOPLE, made["id"])).fetchone()[0]
        self.assertEqual(actor, f"user:{self.rosa}")
        page = self.get(client, f"/t/{PEOPLE}/{made['id']}").get_data(as_text=True)
        self.assertIn("Rosa Garcia added this", page)
        self.post(client, "/settings/who-uses/add", name="Invented Friend")
        who = conn.execute("SELECT actor FROM core__audit WHERE table_name = 'core__users' ORDER BY id DESC"
                           ).fetchone()[0]
        self.assertEqual(who, f"user:{self.rosa}")

    def test_a_member_cannot_change_the_list_or_anyone_elses_pin(self):
        leo = self.set_up_two()
        client = self.client()
        self.sign_in(client, leo, LEO_PIN)
        self.assertEqual(self.get(client, "/settings/who-uses").status_code, 200)
        response = self.post(client, "/settings/who-uses/add", name="Invented Friend")
        self.assertEqual(response.status_code, 403)
        self.assertIn("Only an owner who is signed in", response.get_data(as_text=True))
        self.assertEqual(self.post(client, f"/settings/who-uses/{self.rosa}/rename", name="X").status_code, 403)
        response = self.post(client, f"/settings/sign-in/{self.rosa}/first-pin", pin="902714", again="902714")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.post(client, "/settings/sign-in/off", pin=LEO_PIN).status_code, 403)
        self.assertTrue(sign_in.matches(ROSA_PIN, self.connect().execute(
            "SELECT pin_hash FROM core__sign_in WHERE user_uid = ?", (self.rosa,)).fetchone()[0]))
        self.assertEqual(len(users.listing(self.connect())), 2)

    def test_turn_off_needs_the_owners_pin_and_keeps_every_pin(self):
        self.set_up_two()
        client = self.client()
        self.sign_in(client, self.rosa, ROSA_PIN)
        self.assertEqual(self.post(client, "/settings/sign-in/off", pin="902714").status_code, 422)
        self.assertTrue(sign_in.is_on(self.data))
        self.assertEqual(self.post(client, "/settings/sign-in/off", pin=ROSA_PIN).status_code, 302)
        self.assertFalse(sign_in.is_on(self.data))
        self.assertEqual(len(sign_in.missing(sign_in.people(self.connect()))), 0)
        page = self.get(client, "/settings/sign-in").get_data(as_text=True)
        self.assertIn("Rosa Garcia turned sign-in off", page)
        self.assertIn("Rosa Garcia turned sign-in on", page)


class FirstPinTests(SignInCase):
    def test_a_first_pin_must_be_changed_at_the_first_sign_in(self):
        leo = self.add_leo()
        conn = self.connect()
        sign_in.first_owner_pin(conn, self.rosa, ROSA_PIN, ROSA_PIN)
        sign_in.give_first_pin(conn, self.rosa, leo, LEO_FIRST, LEO_FIRST)
        sign_in.turn_on(conn, self.data, self.rosa)
        client = self.client()
        self.assertEqual(self.sign_in(client, leo, LEO_FIRST).location, "/sign-in/new-pin")
        for path in ("/", "/settings", "/settings/sign-in"):
            self.assertEqual(self.get(client, path).location, "/sign-in/new-pin", path)
        self.assertEqual(self.get(client, "/help").status_code, 200)
        page = self.get(client, "/sign-in/new-pin").get_data(as_text=True)
        self.assertIn("Choose your own PIN", page)
        self.assertEqual(self.post(client, "/sign-in/new-pin", pin=LEO_FIRST[:4], again=LEO_FIRST[:4]).status_code, 422)
        response = self.post(client, "/sign-in/new-pin", pin=LEO_PIN, again=LEO_PIN)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Your recovery code", response.get_data(as_text=True))
        self.assertEqual(self.get(client, "/").status_code, 200)  # still signed in, now with their own PIN
        with self.assertRaises(sign_in.SignInError):
            sign_in.sign_in(self.connect(), leo, LEO_FIRST)
        self.assertEqual(sign_in.sign_in(self.connect(), leo, LEO_PIN)["name"], "Leo Garcia")


class SlowDownTests(SignInCase):
    def test_wrong_pins_wait_longer_and_a_right_one_clears_the_count(self):
        self.set_up_two()
        conn = self.connect()
        for _ in range(4):
            with self.assertRaises(sign_in.SignInError) as refused:
                sign_in.sign_in(conn, self.rosa, "902714")
            self.assertEqual(str(refused.exception), "That PIN is not right for Rosa Garcia.")
        with self.assertRaises(sign_in.SignInError) as refused:
            sign_in.sign_in(conn, self.rosa, "902714")
        self.assertIn("wait 30 seconds before the next try", str(refused.exception))
        with self.assertRaises(sign_in.SignInError) as refused:  # even the right PIN waits, unchecked
            sign_in.sign_in(conn, self.rosa, ROSA_PIN)
        self.assertIn("Wait 30 seconds", str(refused.exception))
        self.clock.move(seconds=31)
        with self.assertRaises(sign_in.SignInError) as refused:
            sign_in.sign_in(conn, self.rosa, "902714")
        self.assertIn("wait 1 minute", str(refused.exception))
        self.assertEqual([sign_in.wait_for(n) for n in range(4, 14)],
                         [0, 30, 60, 120, 240, 480, 960, 1920, 3600, 3600])
        self.clock.move(seconds=61)
        self.assertEqual(sign_in.sign_in(conn, self.rosa, ROSA_PIN)["name"], "Rosa Garcia")
        row = conn.execute("SELECT wrong_tries, wait_until FROM core__sign_in WHERE user_uid = ?", (self.rosa,)).fetchone()
        self.assertEqual(tuple(row), (0, None))
        line = conn.execute("SELECT actor, action FROM core__sign_in_log WHERE action = 'wait_started'").fetchone()
        self.assertEqual(tuple(line), ("system", "wait_started"))

    def test_the_page_shows_the_wait_and_keeps_the_count(self):
        self.set_up_two()
        client = self.client()
        for _ in range(5):
            response = self.sign_in(client, self.rosa, "902714")
        self.assertEqual(response.status_code, 422)
        self.assertIn("wait 30 seconds", response.get_data(as_text=True))
        self.assertNotIn("902714", response.get_data(as_text=True))
        response = self.sign_in(client, self.rosa, ROSA_PIN)
        self.assertEqual(response.status_code, 422)
        self.assertTrue(self.get(client, "/").location.startswith("/sign-in"))
        self.assertEqual(self.connect().execute("SELECT wrong_tries FROM core__sign_in WHERE user_uid = ?",
                                                (self.rosa,)).fetchone()[0], 5)


class RecoveryTests(SignInCase):
    def test_a_recovery_code_sets_a_new_pin_once(self):
        leo = self.set_up_two()
        client = self.client()
        page = self.get(client, "/sign-in/forgot").get_data(as_text=True)
        self.assertIn("Forgot your PIN?", page)
        response = self.post(client, "/sign-in/forgot", person=leo, code="AAAA-BBBB-CCCC", pin="719305", again="719305")
        self.assertEqual(response.status_code, 422)
        self.assertIn("recovery code is not right", response.get_data(as_text=True))
        response = self.post(client, "/sign-in/forgot", person=leo, code=self.leo_code.lower().replace("-", " "),
                             pin="719305", again="719305")
        self.assertEqual(response.status_code, 200)
        fresh = re.search(r"data-recovery-code>([A-Z0-9-]+)<", response.get_data(as_text=True)).group(1)
        self.assertNotEqual(fresh, self.leo_code)
        self.assertEqual(self.get(client, "/").status_code, 200)  # signed in
        conn = self.connect()
        self.assertEqual(sign_in.sign_in(conn, leo, "719305")["name"], "Leo Garcia")
        with self.assertRaises(sign_in.SignInError):  # the old code is spent
            sign_in.use_code(conn, leo, self.leo_code, "802416", "802416")
        self.assertEqual(sign_in.use_code(conn, leo, fresh, "802416", "802416").count("-"), 2)

    def test_wrong_codes_count_towards_the_wait(self):
        leo = self.set_up_two()
        conn = self.connect()
        for _ in range(5):
            with self.assertRaises(sign_in.SignInError):
                sign_in.use_code(conn, leo, "AAAA-BBBB-CCCC", "719305", "719305")
        with self.assertRaises(sign_in.SignInError) as refused:
            sign_in.use_code(conn, leo, self.leo_code, "719305", "719305")
        self.assertIn("Wait", str(refused.exception))

    def test_a_new_recovery_code_replaces_the_old_one(self):
        leo = self.set_up_two()
        client = self.client()
        self.sign_in(client, leo, LEO_PIN)
        response = self.post(client, "/settings/sign-in/new-code", pin=LEO_PIN)
        fresh = re.search(r"data-recovery-code>([A-Z0-9-]+)<", response.get_data(as_text=True)).group(1)
        with self.assertRaises(sign_in.SignInError):
            sign_in.use_code(self.connect(), leo, self.leo_code, "719305", "719305")
        sign_in.use_code(self.connect(), leo, fresh, "719305", "719305")


class OwnerResetTests(SignInCase):
    def test_an_owner_resets_a_pin_and_their_sessions_end(self):
        leo = self.set_up_two()
        leo_client, rosa_client = self.client(), self.client()
        self.sign_in(leo_client, leo, LEO_PIN)
        self.assertEqual(self.get(leo_client, "/").status_code, 200)
        self.sign_in(rosa_client, self.rosa, ROSA_PIN)
        page = self.get(rosa_client, "/settings/sign-in").get_data(as_text=True)
        self.assertIn("Reset Leo Garcia's PIN", page)
        self.assertNotIn(f'action="/settings/sign-in/{self.rosa}/first-pin"', page)  # not your own: Change my PIN
        response = self.post(rosa_client, f"/settings/sign-in/{leo}/first-pin", pin="719305", again="719305")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.get(leo_client, "/").location.startswith("/sign-in"))  # signed out
        with self.assertRaises(sign_in.SignInError):
            sign_in.sign_in(self.connect(), leo, LEO_PIN)
        with self.assertRaises(sign_in.SignInError):  # the recovery code went with the reset
            sign_in.use_code(self.connect(), leo, self.leo_code, "802416", "802416")
        self.assertTrue(sign_in.sign_in(self.connect(), leo, "719305")["first_pin"])
        page = html.unescape(self.get(rosa_client, "/settings/sign-in").get_data(as_text=True))
        self.assertIn("Rosa Garcia reset Leo Garcia's PIN", page)

    def test_changing_your_own_pin_keeps_you_signed_in(self):
        self.set_up_two()
        client = self.client()
        self.sign_in(client, self.rosa, ROSA_PIN)
        response = self.post(client, "/settings/sign-in/change-pin", current=ROSA_PIN, pin="902714", again="902714")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.get(client, "/").status_code, 200)
        self.assertEqual(sign_in.sign_in(self.connect(), self.rosa, "902714")["name"], "Rosa Garcia")


class ResetFileTests(SignInCase):
    def test_the_reset_file_turns_sign_in_off_and_clears_every_pin(self):
        self.set_up_two()
        (self.data / sign_in.RESET_FILE).write_text("", encoding="utf-8")
        startup.prepare(self.data, self.tmp / "modules")
        conn = self.connect()
        self.assertFalse(sign_in.is_on(self.data))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM core__sign_in WHERE pin_hash IS NOT NULL "
                                      "OR recovery_hash IS NOT NULL").fetchone()[0], 0)
        self.assertFalse((self.data / sign_in.RESET_FILE).exists())
        self.assertEqual(conn.execute("SELECT actor, action FROM core__sign_in_log ORDER BY id DESC").fetchone()[:],
                         ("system", "reset_file"))
        client = self.client()
        self.assertEqual(self.get(client, "/").status_code, 200)
        page = self.get(client, "/settings/sign-in").get_data(as_text=True)
        self.assertIn("1. An owner chooses a PIN", page)
        self.assertIn("The program turned sign-in off with the reset file", page)
        self.assertIn("anyone who can reach the data folder can read everything in it anyway", page)
        startup.prepare(self.data, self.tmp / "modules")  # no file: nothing more happens
        self.assertEqual(self.connect().execute("SELECT COUNT(*) FROM core__sign_in_log WHERE action = 'reset_file'"
                                                ).fetchone()[0], 1)


class TimeOutTests(SignInCase):
    def test_a_session_ends_after_thirty_minutes_without_use(self):
        self.set_up_two()
        client = self.client()
        self.sign_in(client, self.rosa, ROSA_PIN)
        self.clock.move(minutes=29)
        self.assertEqual(self.get(client, "/").status_code, 200)  # use keeps it going
        self.clock.move(minutes=29)
        self.assertEqual(self.get(client, "/").status_code, 200)
        self.clock.move(minutes=31)
        response = self.get(client, "/settings")
        self.assertEqual(response.location, "/sign-in?next=%2Fsettings&ended=1")
        self.assertIn("signed out after 30 minutes without use", self.get(client, response.location).get_data(as_text=True))
        self.assertTrue(self.get(client, "/").location.startswith("/sign-in"))

    def test_a_turned_off_person_is_signed_out(self):
        leo = self.set_up_two()
        client = self.client()
        self.sign_in(client, leo, LEO_PIN)
        users.turn_off(self.connect(), leo)
        self.assertTrue(self.get(client, "/").location.startswith("/sign-in"))
        self.assertEqual(self.sign_in(client, leo, LEO_PIN).status_code, 422)

    def test_the_cookie_key_is_kept_in_the_data_folder_only(self):
        key = self.data / sign_in.SECRET_FILE
        self.client()
        self.assertTrue(key.exists())
        first = key.read_bytes()
        self.client()
        self.assertEqual(key.read_bytes(), first)  # made once
        if os.name == "posix":
            self.assertEqual(key.stat().st_mode & 0o777, 0o600)
        self.assertNotIn(first.hex(), "\n".join(self.connect().iterdump()))


class NeverLeavesTests(SignInCase):
    def test_export_holds_no_pin_hash_or_sign_in_line(self):
        self.set_up_two()
        data = export.build(self.connect(), self.registry, __version__)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = archive.namelist()
            everything = b"".join(archive.read(n) for n in names).decode("utf-8", "replace")
        self.assertFalse([n for n in names if "sign" in n])
        self.assertNotIn("scrypt$", everything)

    def test_sign_in_writes_no_change_line_for_other_computers(self):
        conn = self.connect()
        waiting = conn.execute("SELECT COUNT(*) FROM core__sync_changes").fetchone()[0]
        self.set_up_two()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM core__sync_changes").fetchone()[0], waiting)
        self.assertEqual(sync.check(conn, self.registry), [])

    def test_the_helper_api_works_as_before_while_sign_in_is_on(self):
        self.set_up_two()
        conn = self.connect()
        helper, key = helpers.issue(conn, self.data, "Invented helper", "suggest", [m.name for m in self.report.loaded])
        self.assertFalse([n for n in helpers.allowed_registry(self.registry, helper) if "sign_in" in n])
        app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        app.config["PORT"] = PORT
        client = app.test_client()
        response = client.get("/api/v1/tables", base_url=BASE, headers={"Authorization": f"Bearer {key}"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("sign_in", response.get_data(as_text=True))
        response = client.get(f"/api/v1/tables/{PEOPLE}/records", base_url=BASE,
                              headers={"Authorization": f"Bearer {key}"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("Rosa Garcia", response.get_data(as_text=True))
        for path in ("/api/v1/tables/core__sign_in/records", "/api/v1/tables/core__sign_in/records/1"):
            self.assertIn(client.get(path, base_url=BASE, headers={"Authorization": f"Bearer {key}"}).status_code,
                          (403, 404))


class RestoreTests(SignInCase):
    def connect(self):
        """A connection closed before the next restore or undo, so Windows lets them replace the data file."""
        conn = db.connect(self.data / "dashboard.db")
        self.__dict__.setdefault("open_now", []).append(conn)
        return conn

    def close_all(self):
        for conn in self.__dict__.pop("open_now", []):
            conn.close()

    def tearDown(self):
        self.close_all()
        super().tearDown()

    def undo(self):
        self.close_all()
        return restore.undo(self.data, self.report.loaded)

    def back_up(self, day):
        backups.daily(self.data, today=date(2026, 6, day))
        return f"daily-2026-06-0{day}.db"

    def restore(self, name):
        self.close_all()
        return restore.restore(self.data, restore.get({"data": self.data / "backups"}, "data", name),
                               self.report.loaded)

    def hash_of(self, uid):
        return self.connect().execute("SELECT pin_hash FROM core__sign_in WHERE user_uid = ?", (uid,)).fetchone()[0]

    def test_a_restore_keeps_todays_pins_and_sign_in(self):
        leo = self.set_up_two()
        old = self.back_up(1)
        copy = sqlite3.connect(self.data / "backups" / old)
        held = copy.execute("SELECT COUNT(*) FROM core__sign_in WHERE pin_hash IS NOT NULL").fetchone()[0]
        copy.close()
        self.assertTrue(held)  # backups hold the hashes
        conn = self.connect()
        sign_in.change_pin(conn, self.rosa, ROSA_PIN, "902714", "902714")
        sign_in.turn_off(conn, self.data, self.rosa, "902714")
        today = self.hash_of(self.rosa)
        self.restore(old)
        self.assertEqual(self.hash_of(self.rosa), today)  # the old PIN never comes back
        self.assertFalse(sign_in.is_on(self.data))  # nor does the backup's "on"
        with self.assertRaises(sign_in.SignInError):
            sign_in.sign_in(self.connect(), self.rosa, ROSA_PIN)
        self.assertEqual(sign_in.sign_in(self.connect(), leo, LEO_PIN)["name"], "Leo Garcia")
        self.undo()
        self.assertEqual(self.hash_of(self.rosa), today)

    def test_a_backup_from_before_sign_in_leaves_it_on(self):
        old = self.back_up(1)
        self.set_up_two()
        self.restore(old)
        self.assertTrue(sign_in.is_on(self.data))  # Leo is not in the backup's list; Rosa can still sign in
        self.assertEqual(sign_in.sign_in(self.connect(), self.rosa, ROSA_PIN)["name"], "Rosa Garcia")

    def test_a_restore_never_locks_the_household_out(self):
        leo = self.set_up_two()
        name = self.back_up(1)
        path = self.data / "backups" / name
        conn = sqlite3.connect(path)
        conn.execute("UPDATE core__users SET uid = '00000000-0000-4000-8000-000000000001' WHERE role = 'owner'")
        conn.commit()
        conn.close()
        self.restore(name)
        conn = self.connect()
        self.assertFalse(sign_in.is_on(self.data))  # no owner who is on has a PIN, so sign-in turned off
        self.assertEqual(conn.execute("SELECT action FROM core__sign_in_log ORDER BY id DESC").fetchone()[0],
                         "off_no_owner_pin")
        self.assertIsNotNone(leo)
