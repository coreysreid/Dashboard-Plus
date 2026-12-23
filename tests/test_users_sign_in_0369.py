"""Tests for sign-in on a shared device (decision 0369): off changes nothing; on, no page or press works without somebody signed in; a PIN is this device's own, stops after five wrong tries and never approves anything; and a restore, a damaged file or a forgotten password neither opens the program nor locks everyone out."""
import io
import json
import re
import zipfile
from datetime import timedelta
from unittest import mock

from test_users_password_0367 import BASE, GOOD, OTHER, THIRD, PasswordTestCase
from dashboard.core import db, export, helpers, records, restore, startup, users, users_password as passwords, users_sign_in as sign_in
from dashboard.web.app import create_app, write_report

PIN = "739104"


class SignInTestCase(PasswordTestCase):
    def setUp(self):
        super().setUp()
        self.file = self.data / sign_in.FILE

    def passwords(self):
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        passwords.set_first(self.conn, self.leo, OTHER, OTHER)

    def on(self):
        self.passwords()
        sign_in.turn_on(self.conn, self.data, self.rosa, GOOD)

    def enter(self, person, password="", client=None, **more):
        client = client or self.client
        return client.post("/sign-in", base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], "person": person,
                                                            "password": password, **more})

    def browser(self):
        client = self.app.test_client()
        client.get("/?key=k", base_url=BASE)
        return client

    def open(self, path="/settings", client=None):
        return (client or self.client).get(path, base_url=BASE)

    def pin(self, uid=None, password=GOOD):
        sign_in.set_pin(self.conn, self.data, uid or self.rosa, password, PIN, PIN)

    def idle(self, minutes):
        moment = sign_in.now() + timedelta(minutes=minutes)
        patcher = mock.patch.object(sign_in, "now", lambda: moment)
        patcher.start()
        self.addCleanup(patcher.stop)


class OffTests(SignInTestCase):
    def test_a_household_that_never_turns_it_on_is_never_asked(self):
        self.passwords()
        for path in ("/", "/settings", "/settings/who-uses", "/settings/password", "/t/stock__items"):
            page = self.open(path)
            self.assertEqual(page.status_code, 200, path)
            self.assertNotIn("Sign out", page.get_data(as_text=True))
        self.assertFalse(self.file.exists())
        self.assertIn("Sign-in is off", self.get("/sign-in"))
        self.assertEqual(self.enter(self.rosa, GOOD).headers["Location"], "/")

    def test_it_needs_two_people_a_password_each_and_an_owner(self):
        def turn(by, password):
            return self.post("/settings/sign-in/on", by=by, password=password)
        passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        users.turn_off(self.conn, self.leo)
        self.assertIn("two or more people use", turn(self.rosa, GOOD).get_data(as_text=True))
        users.turn_on(self.conn, self.leo)
        self.assertIn("Still without one: Leo Garcia", turn(self.rosa, GOOD).get_data(as_text=True))
        passwords.set_first(self.conn, self.leo, OTHER, OTHER)
        for by, password in ((self.rosa, OTHER), (self.leo, OTHER), ("", GOOD)):
            self.assertEqual(turn(by, password).status_code, 422)
            self.assertFalse(sign_in.is_on(self.data))
        answer = turn(self.rosa, GOOD)
        self.assertEqual(answer.status_code, 302)
        self.assertTrue(sign_in.is_on(self.data))
        self.assertIn("Sign out Rosa Garcia", self.get("/settings"))  # whoever turned it on is signed in
        self.assertEqual(self.actions()[-1], "sign_in_on")


class OnTests(SignInTestCase):
    def setUp(self):
        super().setUp()
        self.on()

    def test_no_page_and_no_press_works_until_somebody_signs_in(self):
        store = records.Records(self.conn, self.registry)
        item = store.create("stock__items", {"name": "Invented beans", "unit": "tin"})
        free = {"/sign-in", "/sign-in/forgotten", "/sign-out", "/close", "/help", "/start", "/api/ping"}
        checked = 0
        for rule in self.app.url_map.iter_rules():
            path = re.sub(r"<(?:\w+:)?(\w+)>", "1", rule.rule)
            if path in free or path.startswith(("/api/", "/static/", "/help/")):
                continue
            if "GET" in rule.methods:
                answer = self.open(path)
                self.assertTrue(answer.headers.get("Location", "").startswith("/sign-in"), path)
                checked += 1
            if "POST" in rule.methods:
                answer = self.post(path, name="Changed")
                self.assertTrue(answer.headers.get("Location", "").startswith("/sign-in"), path)
        self.assertGreater(checked, 80)
        self.assertEqual(store.get("stock__items", item)["name"], "Invented beans")
        helper, _key = helpers.issue(self.conn, self.data, "Invented program", "read", ["stock"])
        for path in ("/sign-in", "/sign-in/forgotten", "/close", "/help"):
            page = self.get(path)
            self.assertNotIn("Invented", page)
            self.assertNotIn("waiting)", page)

    def test_the_right_password_opens_the_page_that_was_asked_for(self):
        answer = self.open("/settings/who-uses?a=b")
        self.assertIn("next=%2Fsettings%2Fwho-uses", answer.headers["Location"])
        for person, password in ((self.rosa, OTHER), (self.rosa, ""), ("nobody", GOOD)):
            refused = self.enter(person, password)
            self.assertEqual(refused.status_code, 422)
            self.assertNotIn("Set-Cookie", refused.headers)
        entered = self.enter(self.rosa, GOOD, next="/settings/who-uses")
        self.assertEqual(entered.headers["Location"], "/settings/who-uses")
        cookie = next(c for c in entered.headers.getlist("Set-Cookie") if c.startswith("dashboard_person="))
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)
        self.assertEqual(self.open().status_code, 200)
        for other in ("https://example.com/", "//example.com", "/\\example.com", "/sign-out", "\n/x"):
            self.assertEqual(self.enter(self.rosa, GOOD, next=other).headers["Location"], "/")

    def test_it_ends_after_half_an_hour_on_signing_out_and_on_closing(self):
        self.enter(self.rosa, GOOD)
        self.idle(29)
        self.assertEqual(self.open().status_code, 200)
        self.idle(29)
        self.assertEqual(self.open().status_code, 200)  # used in between
        self.idle(31)
        self.assertIn("why=ended", self.open().headers["Location"])
        self.assertEqual(self.open().status_code, 302)
        self.enter(self.rosa, GOOD)
        old = self.client.get_cookie("dashboard_person", domain="127.0.0.1").value
        self.open("/sign-out")
        self.client.set_cookie("dashboard_person", old, domain="127.0.0.1")
        self.assertEqual(self.open().status_code, 302)  # the old cookie is worth nothing
        self.enter(self.rosa, GOOD)
        again = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        again.config["PORT"] = self.app.config["PORT"]
        client = again.test_client()
        client.get("/?key=k", base_url=BASE)
        client.set_cookie("dashboard_person", self.client.get_cookie("dashboard_person", domain="127.0.0.1").value,
                          domain="127.0.0.1")
        self.assertEqual(self.open(client=client).status_code, 302)

    def test_a_new_password_or_turning_a_person_off_ends_their_sign_in(self):
        leo = self.browser()
        self.enter(self.leo, OTHER, leo)
        self.assertEqual(self.open(client=leo).status_code, 200)
        passwords.give_first(self.conn, self.rosa, GOOD, self.leo, THIRD, THIRD)
        self.assertEqual(self.open(client=leo).status_code, 302)
        self.enter(self.leo, THIRD, leo)
        self.assertEqual(self.open(client=leo).headers["Location"], "/settings/password")  # theirs to change first
        done = leo.post(f"/settings/password/{self.leo}/change", base_url=BASE, data={
            "_csrf": self.app.config["CSRF_TOKEN"], "current": THIRD, "password": OTHER, "again": OTHER})
        self.assertEqual(done.status_code, 201)
        self.assertEqual(self.open(client=leo).status_code, 200)  # the browser that changed it stays
        users.turn_off(self.conn, self.leo)
        self.assertEqual(self.open(client=leo).status_code, 302)
        self.assertEqual(self.enter(self.leo, OTHER, leo).status_code, 422)

    def test_history_names_who_was_signed_in_and_records_stay_the_same(self):
        self.enter(self.leo, OTHER)
        self.post("/t/stock__items/new", name="Rice", unit="kg")
        row = self.connect().execute("SELECT actor, record_id FROM core__audit WHERE table_name = 'stock__items' "
                                     "AND action = 'create'").fetchone()
        self.assertEqual(row["actor"], f"user:{self.leo}")
        self.assertIn("Leo Garcia", self.get(f"/t/stock__items/{row['record_id']}/history"))

    def test_only_an_owner_changes_who_may_sign_in(self):
        self.enter(self.leo, OTHER)
        self.assertEqual(self.post("/settings/who-uses/add", name="Invented Person").status_code, 403)
        self.assertEqual(self.post(f"/settings/who-uses/{self.rosa}/off").status_code, 403)
        self.assertEqual(self.post("/settings/sign-in/off", by=self.leo, password=OTHER).status_code, 422)
        self.enter(self.rosa, GOOD)
        self.post("/settings/who-uses/add", name="Mia Garcia")
        mia = next(u["uid"] for u in users.listing(self.conn) if u["name"] == "Mia Garcia")
        self.enter(self.leo, OTHER)
        self.assertEqual(self.post(f"/settings/password/{mia}/set", password=THIRD, again=THIRD).status_code, 422)
        self.assertEqual(self.post(f"/settings/password/{self.leo}/remove", current=OTHER).status_code, 422)
        self.assertEqual([p["has_password"] for p in passwords.people(self.conn)], [True, True, False])

    def test_connections_keep_working_with_their_own_key_and_gain_nothing(self):
        _helper, key = helpers.issue(self.conn, self.data, "Pantry program", "read", ["stock"])
        head = {"Authorization": f"Bearer {key}"}
        answer = self.app.test_client().get("/api/v1/me", base_url=BASE, headers=head)
        self.assertEqual(answer.status_code, 200)
        self.assertNotIn("Garcia", answer.get_data(as_text=True))
        self.assertEqual(self.open("/settings").status_code, 302)

    def test_turning_it_off_needs_an_owners_password(self):
        self.pin()
        self.enter(self.rosa, GOOD)
        self.assertEqual(self.post("/settings/sign-in/off", by=self.rosa, password=PIN).status_code, 422)
        self.assertTrue(sign_in.is_on(self.data))
        self.post("/settings/sign-in/off", by=self.rosa, password=GOOD)
        self.assertFalse(self.file.exists())
        self.assertEqual(self.open(client=self.browser()).status_code, 200)


class PinTests(SignInTestCase):
    def setUp(self):
        super().setUp()
        self.on()

    def test_a_pin_needs_the_password_and_signs_in_on_this_device(self):
        self.enter(self.rosa, GOOD)
        for pin, again, password in (("12345", "12345", GOOD), ("123456", "123456", GOOD), ("111111", "111111", GOOD),
                                     ("73910a", "73910a", GOOD), (PIN, "739105", GOOD), (PIN, PIN, OTHER)):
            self.assertEqual(self.post("/settings/sign-in/pin", pin=pin, again=again, password=password).status_code, 422)
        self.assertNotIn("Or your PIN", self.get("/sign-in"))
        self.assertEqual(self.post("/settings/sign-in/pin", pin=PIN, again=PIN, password=GOOD).status_code, 302)
        other = self.browser()
        self.assertIn("Or your PIN", other.get("/sign-in", base_url=BASE).get_data(as_text=True))
        self.assertEqual(self.enter(self.leo, "", other, pin=PIN).status_code, 422)
        self.assertEqual(self.enter(self.rosa, "", other, pin=PIN).status_code, 302)
        self.assertEqual(self.open(client=other).status_code, 200)

    def test_it_stops_after_five_wrong_tries_until_the_password_is_used(self):
        self.pin()
        for _ in range(sign_in.PIN_TRIES):
            self.assertEqual(self.enter(self.rosa, "", pin="000000").status_code, 422)
        self.assertEqual(self.enter(self.rosa, "", pin=PIN).status_code, 422)
        self.assertEqual(self.actions()[-1], "pin_stopped")
        self.assertEqual(json.loads(self.file.read_text(encoding="utf-8"))["pins"][self.rosa]["tries"], 5)
        self.enter(self.rosa, GOOD)
        self.assertEqual(self.enter(self.rosa, "", self.browser(), pin=PIN).status_code, 302)

    def test_a_try_that_cannot_be_counted_is_refused(self):
        self.pin()
        with mock.patch.object(sign_in, "_write", side_effect=OSError("no room")), self.assertRaises(OSError):
            sign_in.with_pin(self.conn, self.data, self.rosa, PIN)

    def test_it_never_approves_anything(self):
        self.pin()
        for call in (lambda: passwords.check(self.conn, self.rosa, PIN),
                     lambda: passwords.change(self.conn, self.rosa, PIN, THIRD, THIRD),
                     lambda: passwords.new_recovery_code(self.conn, self.rosa, PIN)):
            with self.assertRaises(passwords.PasswordError):
                call()

    def test_a_new_password_removes_it_and_so_does_the_button(self):
        self.pin()
        passwords.change(self.conn, self.rosa, GOOD, THIRD, THIRD)
        self.assertFalse(sign_in.has_pin(self.conn, self.data, self.rosa))
        self.pin(password=THIRD)
        self.enter(self.rosa, THIRD)
        self.post("/settings/sign-in/pin", answer="remove")
        self.assertNotIn(self.rosa, json.loads(self.file.read_text(encoding="utf-8"))["pins"])

    def test_the_pin_is_kept_nowhere_but_as_a_hash_in_this_devices_own_file(self):
        with self.assertNoLogs("dashboard", level="INFO"):
            self.pin()
        text = self.file.read_text(encoding="utf-8")
        self.assertNotIn(PIN, text)
        self.assertIn("scrypt$", text)
        hashed = json.loads(text)["pins"][self.rosa]["hash"]
        self.assertNotIn(hashed, "\n".join(self.conn.iterdump()))
        copy = db.backup_to(self.conn, self.data / "backups" / "daily-2026-01-01.db")
        self.assertNotIn(hashed.encode(), copy.read_bytes())
        self.assertNotIn(self.file.name, [p.name for p in (self.data / "backups").rglob("*")])


class WayBackInTests(SignInTestCase):
    def test_a_recovery_code_works_without_signing_in(self):
        code = passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
        passwords.set_first(self.conn, self.leo, OTHER, OTHER)
        sign_in.turn_on(self.conn, self.data, self.rosa, GOOD)
        send = dict(person=self.rosa, password=THIRD, again=THIRD)
        self.assertEqual(self.post("/sign-in/forgotten", code="AAAA-AAAA-AAAA-AAAA", **send).status_code, 422)
        self.assertEqual(self.open().status_code, 302)
        answer = self.post("/sign-in/forgotten", code=code, **send)
        self.assertEqual(answer.status_code, 201)
        self.assertEqual(self.open().status_code, 200)

    def test_the_reset_file_clears_passwords_and_turns_it_off(self):
        self.on()
        self.conn.close()
        (self.data / passwords.RESET_FILE).write_text("", encoding="utf-8")
        with self.assertLogs("dashboard", level="WARNING"):
            startup.prepare(self.data, self.tmp / "modules")
        self.assertFalse(sign_in.is_on(self.data))
        self.assertEqual(self.actions()[-2:], ["reset_file", "sign_in_off_alone"])

    def test_a_damaged_file_keeps_it_on(self):
        self.on()
        self.pin()
        for text in ("", "{", "[]", '{"since": 1}', '{"since": "x", "pins": {"a": 1}}'):
            self.file.write_text(text, encoding="utf-8")
            self.assertEqual(self.open(client=self.browser()).status_code, 302, text)
            self.assertEqual(self.enter(self.rosa, "", self.browser(), pin=PIN).status_code, 422)
            self.assertEqual(self.enter(self.rosa, GOOD, self.browser()).status_code, 302)

    def restored(self):
        name = "daily-2026-01-01.db"
        self.conn.close()
        restore.restore(self.data, restore.get({"data": self.data / "backups"}, "data", name), self.report.loaded)
        self.conn = self.connect()

    def test_a_restore_leaves_it_on_with_todays_passwords(self):
        db.backup_to(self.conn, self.data / "backups" / "daily-2026-01-01.db")  # before anyone had a password
        self.on()
        self.restored()
        self.assertTrue(sign_in.is_on(self.data))
        self.assertEqual(self.open(client=self.browser()).status_code, 302)
        self.assertEqual(self.enter(self.rosa, GOOD).status_code, 302)

    def test_a_restore_that_leaves_no_owner_able_to_sign_in_turns_it_off(self):
        self.on()
        db.backup_to(self.conn, self.data / "backups" / "daily-2026-01-01.db")
        self.conn.execute(f"DELETE FROM {passwords.TABLE} WHERE user_uid = ?", (self.rosa,))
        with self.assertLogs("dashboard", level="WARNING"):
            self.restored()
        self.assertFalse(sign_in.is_on(self.data))
        self.assertEqual(self.actions()[-1], "sign_in_off_alone")

    def test_an_export_a_report_and_a_connection_hold_nothing_of_it(self):
        self.on()
        self.pin()
        self.enter(self.rosa, GOOD)
        secrets = [PIN, json.loads(self.file.read_text(encoding="utf-8"))["pins"][self.rosa]["hash"],
                   self.client.get_cookie("dashboard_person", domain="127.0.0.1").value]
        _helper, key = helpers.issue(self.conn, self.data, "Pantry program", "suggest", ["stock", "people"])
        with zipfile.ZipFile(io.BytesIO(export.build(self.conn, self.registry, "0"))) as archive:
            texts = [archive.read(name).decode("utf-8", "replace") for name in archive.namelist()]
        (self.data / "logs").mkdir(exist_ok=True)
        texts += [write_report(self.data).read_text(encoding="utf-8"), "\n".join(self.conn.iterdump())]
        texts += [self.get(p) for p in ("/settings/sign-in", "/settings/password", "/settings/restore", "/sign-in/forgotten")]
        texts += [self.app.test_client().get(f"/api/v1/{path}", base_url=BASE, headers={"Authorization": f"Bearer {key}"})
                  .get_data(as_text=True) for path in ("me", "guide", "tables")]
        for text in texts:
            for secret in secrets:
                self.assertNotIn(secret, text)
