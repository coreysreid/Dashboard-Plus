"""Tests for other devices at home over TLS (decision 0377): the home and server certificates, a client that trusts them and one that does not, the pairing code, what a device may open, Turn off access, http to https, this computer's own address unchanged, and no key anywhere it could leak. Every key here is made for one test in its own folder."""
import http.client
import io
import json
import logging
import os
import re
import socket
import ssl
import threading
import unittest
import zipfile
from datetime import timedelta
from unittest import mock
from urllib.parse import urlencode

from cryptography import x509
from cryptography.hazmat.primitives import serialization

from support import ROOT, TempDirTestCase
from test_server import request as plain_request, sign_in as open_here
from test_users_password_0367 import BASE, GOOD, OTHER, PasswordTestCase
from dashboard import server
from dashboard.core import backups, export, settings, tls, users, tls_devices as devices, users_password as passwords, users_sign_in as sign_in
from dashboard.web import display, tls_door
from dashboard.web.app import write_report

HERE = "127.0.0.1"


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind((HERE, 0))
        return probe.getsockname()[1]


class CertificateTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(tls.socket, "gethostname", lambda: "Garcia-Desk.example")
        patcher.start()
        self.addCleanup(patcher.stop)
        tls.make_home(self.tmp)

    def later(self, days):
        moment = tls.now() + timedelta(days=days)
        patcher = mock.patch.object(tls, "now", lambda: moment)
        patcher.start()
        self.addCleanup(patcher.stop)

    def server(self, addresses=("192.168.7.20",)):
        found = tls.serving(self.tmp, list(addresses))
        return found, x509.load_pem_x509_certificate(found.file.read_bytes())

    def test_the_home_certificate_vouches_only_for_addresses_inside_a_home(self):
        home = x509.load_der_x509_certificate(tls.home(self.tmp)["der"])
        self.assertTrue(home.extensions.get_extension_for_class(x509.BasicConstraints).value.ca)
        limits = home.extensions.get_extension_for_class(x509.NameConstraints)
        self.assertTrue(limits.critical)
        self.assertEqual({str(n.value) for n in limits.value.permitted_subtrees},
                         {*tls.HOME_NETWORKS, "local", "garcia-desk"})
        self.assertAlmostEqual((home.not_valid_after_utc - tls.now()).days, tls.HOME_DAYS, delta=1)

    def test_the_server_certificate_names_this_computer_and_is_signed_by_the_home_one(self):
        found, certificate = self.server()
        self.assertEqual(set(found.names), {"garcia-desk", "garcia-desk.local", "192.168.7.20"})
        certificate.verify_directly_issued_by(x509.load_der_x509_certificate(tls.home(self.tmp)["der"]))
        self.assertLessEqual((certificate.not_valid_after_utc - tls.now()).days, tls.SERVER_DAYS)
        self.assertFalse(certificate.extensions.get_extension_for_class(x509.BasicConstraints).value.ca)

    def test_it_is_kept_until_it_ends_soon_or_the_address_changes(self):
        first = self.server()[1]
        self.assertEqual(self.server()[1], first)
        moved = self.server(("192.168.7.99",))[1]
        self.assertNotEqual(moved, first)
        self.later(tls.SERVER_DAYS - tls.SERVER_RENEW_DAYS + 1)
        renewed = self.server(("192.168.7.99",))[1]
        self.assertGreater(renewed.not_valid_after_utc, moved.not_valid_after_utc)

    def test_near_the_home_certificates_end_nothing_outlives_it_and_after_it_nothing_is_served(self):
        self.later(tls.HOME_DAYS - 10)
        last = self.server()[1]
        self.assertEqual(last.not_valid_after_utc, tls.home(self.tmp)["ends"])
        self.assertEqual(self.server()[1], last, "not made again and again in its last days")
        self.later(20)
        self.assertIsNone(tls.serving(self.tmp, ["192.168.7.20"]))

    def test_a_public_address_is_never_covered(self):
        self.assertNotIn("203.0.113.9", self.server(("192.168.7.20", "203.0.113.9"))[0].names)
        for address in ("203.0.113.9", "8.8.8.8", "0.0.0.0", "::1", "nonsense"):
            self.assertFalse(tls.at_home(address), address)

    @unittest.skipUnless(os.name == "posix", "Windows keeps each user's files private already")
    def test_only_this_account_can_read_the_keys(self):
        self.server()
        self.assertEqual(tls.folder(self.tmp).stat().st_mode & 0o777, 0o700)
        for path in tls.folder(self.tmp).iterdir():
            self.assertEqual(path.stat().st_mode & 0o777, 0o600, path.name)

    def test_a_damaged_file_serves_nothing(self):
        (tls.folder(self.tmp) / tls.HOME_FILE).write_text("not a certificate", encoding="utf-8")
        self.assertIsNone(tls.home(self.tmp))
        self.assertIsNone(tls.serving(self.tmp, ["192.168.7.20"]))


class PairingCodeTests(unittest.TestCase):
    def setUp(self):
        self.pairing = devices.Pairing()
        self.code = self.pairing.make("Kitchen tablet")

    def test_a_code_works_once(self):
        self.assertRegex(self.code, r"^[A-Z2-9]{4}-[A-Z2-9]{4}$")
        self.assertEqual(self.pairing.use(self.code.lower().replace("-", " ")), ("Kitchen tablet", False))
        self.assertEqual(self.pairing.use(self.code), (None, False))

    def test_a_code_ends_after_some_minutes(self):
        moment = tls.now() + timedelta(minutes=devices.CODE_MINUTES, seconds=1)
        with mock.patch.object(tls, "now", lambda: moment):
            self.assertEqual(self.pairing.use(self.code), (None, False))
        self.assertIsNone(self.pairing.waiting())

    def test_wrong_tries_stop_it(self):
        for last in range(1, devices.CODE_TRIES + 1):
            self.assertEqual(self.pairing.use("AAAA-AAAA"), (None, last == devices.CODE_TRIES))
        self.assertEqual(self.pairing.use(self.code), (None, False), "the right code no longer works")

    def test_a_new_code_replaces_the_last_one(self):
        fresh = self.pairing.make("Hall tablet")
        self.assertEqual(self.pairing.use(self.code), (None, False))
        self.assertEqual(self.pairing.use(fresh), ("Hall tablet", False))

    def test_odd_input_is_only_a_wrong_try(self):
        for odd in (None, 7, "", "é" * 500):
            self.assertEqual(self.pairing.use(odd)[0], None)


class DoorTestCase(PasswordTestCase):
    """The Garcias' program with its door on a throwaway port of 127.0.0.1, standing in for a home address."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(devices, "FIRST_PORT", free_port())
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addresses = [HERE]
        self.door = self.app.config["DOOR"] = tls_door.Door(self.app, self.data, lambda: list(self.addresses))
        self.addCleanup(self.door.stop)

    def sign_in_on(self):
        """Sign-in on, with this computer's browser signed in as Rosa, an owner: other devices need it (decision 0377)."""
        if not sign_in.is_on(self.data):
            passwords.set_first(self.conn, self.rosa, GOOD, GOOD)
            passwords.set_first(self.conn, self.leo, OTHER, OTHER)
            sign_in.turn_on(self.conn, self.data, self.rosa, GOOD)
            self.post("/sign-in", person=self.rosa, password=GOOD)

    def turn_on(self):
        self.sign_in_on()
        response = self.post("/settings/devices/on", by=self.rosa, password=GOOD)
        self.assertEqual((response.status_code, self.door.problem, self.door.open), (302, None, [HERE]))

    def trusting(self):
        found = tls.home(self.data)["der"]
        return ssl.create_default_context(cadata=ssl.DER_cert_to_PEM_cert(found))

    def ask(self, path, method="GET", form=None, cookie=None, context=None, headers=None, plain=False):
        if plain:
            conn = http.client.HTTPConnection(HERE, self.door.port, timeout=20)
        else:
            conn = http.client.HTTPSConnection(HERE, self.door.port, timeout=20, context=context or self.trusting())
        try:
            sent = {"Cookie": cookie} if cookie else {}
            body = None
            if form is not None:
                sent |= {"Content-Type": "application/x-www-form-urlencoded", "Origin": f"https://{HERE}:{self.door.port}"}
                body = urlencode(form)
            conn.request(method, path, body, sent | (headers or {}))
            response = conn.getresponse()
            return response, response.read().decode("utf-8", "replace")
        finally:
            conn.close()

    def make_code(self, name="Kitchen tablet", **more):
        more = {"by": self.rosa, "password": GOOD} | more
        page = self.post("/settings/devices/code", name=name, **more).get_data(as_text=True)
        found = re.search(r"<code>([A-Z2-9]{4}-[A-Z2-9]{4})</code>", page)
        return found.group(1) if found else None

    def pair(self, name="Kitchen tablet", person=None, **more):
        person = person or self.rosa
        response, _ = self.ask("/connect/code", "POST", {"code": self.make_code(name, **more)})
        self.assertEqual((response.status, response.getheader("Location")), (302, "/connect"))
        self.given = response.getheader("Set-Cookie")
        device = self.given.split(";")[0]
        entered, _ = self.ask("/sign-in", "POST", {"_csrf": self.app.config["CSRF_TOKEN"], "person": person,
                                                   "password": OTHER if person == self.leo else GOOD}, device)
        self.assertEqual(entered.status, 302)
        return f"{device}; {entered.getheader('Set-Cookie').split(';')[0]}"


class DoorTests(DoorTestCase):
    def test_off_until_the_household_turns_it_on(self):
        with mock.patch.object(self.door, "_addresses", side_effect=AssertionError("looked up while off")):
            self.door.look()
        self.assertEqual((self.door.open, self.door._listeners, self.door._inner), ([], {}, None))
        self.assertFalse(tls.folder(self.data).exists(), "no certificate is made before it is asked for")
        self.assertIn("This is off.", self.get("/settings/devices"))
        self.assertIn("On this computer only", self.get("/help"))
        self.turn_on()
        self.assertIn("Paired devices at home can connect", self.get("/help"))
        self.assertNotIn("Runs on this computer only", self.get("/help"))
        self.post("/settings/devices/off")
        self.assertEqual(self.door.open, [])
        with self.assertRaises(OSError):
            socket.create_connection((HERE, devices.read(self.data)["port"]), 2).close()

    def test_a_device_that_trusts_the_home_certificate_connects_with_tls_1_3_or_1_2(self):
        self.turn_on()
        with socket.create_connection((HERE, self.door.port), 20) as sock:
            with self.trusting().wrap_socket(sock, server_hostname=HERE) as secure:
                self.assertEqual(secure.version(), "TLSv1.3")
        self.assertEqual(self.door._settings.minimum_version, ssl.TLSVersion.TLSv1_2)
        older = self.trusting()
        older.maximum_version = ssl.TLSVersion.TLSv1_2
        response, body = self.ask("/connect/check", context=older)
        self.assertEqual(response.status, 200)
        self.assertIn("Secure connection OK", body)

    def test_a_device_that_does_not_trust_it_is_not_connected(self):
        self.turn_on()
        with self.assertRaises(ssl.SSLCertVerificationError):
            self.ask("/connect/check", context=ssl.create_default_context())
        other = self.tmp / "another-home"
        tls.make_home(other)
        wrong = ssl.create_default_context(cadata=ssl.DER_cert_to_PEM_cert(tls.home(other)["der"]))
        with self.assertRaises(ssl.SSLCertVerificationError):
            self.ask("/connect/check", context=wrong)

    def test_without_tls_only_the_steps_and_the_certificate_are_given_and_the_rest_goes_to_https(self):
        self.turn_on()
        response, body = self.ask("/connect", plain=True)
        self.assertEqual(response.status, 200)
        for words in ("iPhone or iPad", "Android", "Windows", "Mac", "Linux", "on the main computer's own screen"):
            self.assertIn(words, body)
        # Whoever could swap the certificate could swap this page too, so it never shows what to compare with.
        for secret in (tls.home(self.data)["fingerprint"], "Garcia", self.app.config["CSRF_TOKEN"], "PRIVATE KEY"):
            self.assertNotIn(secret, body)
        with socket.create_connection((HERE, self.door.port), 20) as sock:
            sock.sendall(b"GET /connect/home-certificate.crt HTTP/1.1\r\nHost: x\r\n\r\n")
            raw = b"".join(iter(lambda: sock.recv(65536), b""))
        self.assertEqual(raw.split(b"\r\n\r\n", 1)[1], tls.home(self.data)["der"])
        for path in ("/", "/t/people__people?q=1", "/settings", "//elsewhere.example/x"):
            response, body = self.ask(path, plain=True)
            self.assertEqual((response.status, response.getheader("Location"), body),
                             (307, f"https://{HERE}:{self.door.port}{path}", ""))
        response, _ = self.ask("/", plain=True, headers={"Host": "elsewhere.example"})
        self.assertEqual(response.getheader("Location"), f"https://{HERE}:{self.door.port}/")
        response, _ = self.ask("/connect/code", "POST", {"code": "x"}, plain=True)
        self.assertEqual(response.status, 403, "nothing typed is ever taken without TLS")

    def test_an_unpaired_device_reaches_no_record_and_no_page_token(self):
        self.turn_on()
        for path in ("/", "/t/people__people", "/settings", "/settings/devices", "/start", "/help", "/api/ping",
                     "/api/v1/me", "/sign-in", "/?key=k", "/close"):
            response, body = self.ask(path, cookie="dashboard_session=k")
            self.assertEqual((response.status, response.getheader("Location")), (302, "/connect"), path)
        for path in ("/connect", "/connect/check", "/connect/nothing", "/static/nothing.js"):
            body = self.ask(path)[1]
            self.assertNotIn(self.app.config["CSRF_TOKEN"], body)
            self.assertNotIn("Garcia", body)
        self.assertEqual(self.ask("/connect", headers={"Host": "elsewhere.example"})[0].status, 403)

    def test_a_paired_device_opens_records_with_a_cookie_only_tls_carries(self):
        self.turn_on()
        cookie = self.pair()
        for part in ("__Host-dashboard_device=", "Secure", "HttpOnly", "SameSite=Strict", "Path=/"):
            self.assertIn(part, self.given)
        self.assertNotIn("Domain", self.given)
        response, body = self.ask("/t/people__people", cookie=cookie)
        self.assertEqual(response.status, 200)
        self.assertIsNone(response.getheader("Strict-Transport-Security"), "it would break other ports of this name")
        self.assertNotIn('href="/close"', body)
        token = {"_csrf": self.app.config["CSRF_TOKEN"], "name": "Under the stairs"}
        self.assertEqual(self.ask("/t/stock__places/new", "POST", token, cookie)[0].status, 302)
        self.assertEqual(self.ask("/t/stock__places/new", "POST", dict(token, _csrf="no"), cookie)[0].status, 400)
        for origin in ("https://elsewhere.example", f"http://{HERE}:{self.door.port}", "null"):
            self.assertEqual(self.ask("/t/stock__places/new", "POST", token, cookie, headers={"Origin": origin})[0].status,
                             403, origin)

    def test_settings_backups_connections_and_closing_stay_on_the_main_computer(self):
        self.turn_on()
        cookie = self.pair()
        for path in ("/settings", "/settings/devices", "/settings/backups", "/settings/export", "/setup", "/close",
                     "/api/ping", "/api/v1/me", "/start", "/Settings/devices"):
            response, body = self.ask(path, cookie=cookie)
            self.assertEqual(response.status, 403, path)
            self.assertIn("Only on the main computer", body)
        self.assertNotEqual(self.ask("//settings/devices", cookie=cookie)[0].status, 200)
        token = {"_csrf": self.app.config["CSRF_TOKEN"], "name": "Another"}
        self.assertEqual(self.ask("/settings/devices/code", "POST", token, cookie)[0].status, 403)
        self.assertIsNone(self.app.config["PAIRING"].waiting())

    def test_a_code_works_once_and_five_wrong_tries_stop_it(self):
        self.turn_on()
        code = self.make_code()
        self.assertEqual(self.ask("/connect/code", "POST", {"code": code})[0].status, 302)
        self.assertEqual(self.ask("/connect/code", "POST", {"code": code})[0].status, 422)
        code = self.make_code()
        for _ in range(devices.CODE_TRIES):
            response, body = self.ask("/connect/code", "POST", {"code": "AAAA-AAAA"})
            self.assertEqual(response.status, 422)
            self.assertIn("That code did not work", body)
        self.assertEqual(self.ask("/connect/code", "POST", {"code": code})[0].status, 422)
        self.assertEqual(len(devices.listing(self.data)), 1)
        self.assertIn("stopped a pairing code after 5 wrong tries", self.get("/settings/devices"))

    def test_a_code_from_another_website_is_not_taken(self):
        self.turn_on()
        code = self.make_code()
        for headers in ({"Origin": "https://elsewhere.example"}, {"Origin": "null"}):
            self.assertEqual(self.ask("/connect/code", "POST", {"code": code}, headers=headers)[0].status, 403)
        conn = http.client.HTTPSConnection(HERE, self.door.port, timeout=20, context=self.trusting())
        self.addCleanup(conn.close)
        conn.request("POST", "/connect/code", urlencode({"code": code}), {"Content-Type": "application/x-www-form-urlencoded"})
        self.assertEqual(conn.getresponse().status, 403, "a press that does not say where it came from")
        self.assertIsNotNone(self.app.config["PAIRING"].waiting())

    def test_turn_off_access_works_from_the_next_press(self):
        self.turn_on()
        cookie, other = self.pair(), self.pair("Hall tablet")
        page = self.get("/settings/devices")
        self.assertIn("Turn off access for Kitchen tablet", page)
        device = next(d for d in devices.listing(self.data) if d["name"] == "Kitchen tablet")
        self.post(f"/settings/devices/{device['id']}/off")
        self.assertEqual(self.ask("/t/people__people", cookie=cookie)[0].status, 302)
        self.assertEqual(self.ask("/t/people__people", cookie=other)[0].status, 200)
        page = self.get("/settings/devices")
        self.assertIn("paired Kitchen tablet", page)
        self.assertIn("turned off access for Kitchen tablet", page)

    def test_a_new_home_certificate_takes_every_device_off(self):
        self.turn_on()
        cookie, before = self.pair(), self.trusting()
        self.post("/settings/devices/new-certificate", by=self.rosa, password=GOOD)
        self.assertEqual(devices.listing(self.data), [])
        with self.assertRaises(ssl.SSLCertVerificationError):
            self.ask("/connect", context=before)
        self.assertEqual(self.ask("/", cookie=cookie)[0].getheader("Location"), "/connect")

    def test_a_new_network_and_a_moved_data_folder_wait_for_a_yes(self):
        self.turn_on()
        self.addresses = ["192.168.44.9"]
        self.door.look()
        self.assertEqual(self.door.open, [])
        self.assertIn("a network you have not said yes to", self.get("/settings/devices"))
        self.addresses = [HERE]
        self.door.look()
        self.assertEqual(self.door.open, [HERE])
        with mock.patch.object(devices, "this_computer", lambda: "another computer"):
            self.door.look()
            self.assertEqual(self.door.open, [])
            self.assertIn("on another computer, so it stays off here", self.get("/settings/devices"))
            self.turn_on()

    def test_an_owners_password_is_asked_for(self):
        self.sign_in_on()
        self.assertEqual(self.post("/settings/devices/on").status_code, 422)
        self.assertEqual(self.post("/settings/devices/on", by=self.rosa, password="wrong one here").status_code, 422)
        self.assertEqual(self.door.open, [])
        self.assertEqual(self.post("/settings/devices/on", by=self.rosa, password=GOOD).status_code, 302)
        self.assertEqual(self.post("/settings/devices/code", name="Kitchen tablet").status_code, 422)
        self.assertIsNotNone(self.make_code())
        self.pair()
        self.assertEqual(self.post("/settings/devices/off").status_code, 302, "taking access back asks nobody")

    def test_turning_it_on_is_refused_while_sign_in_is_off_and_says_what_to_do(self):
        page = self.post("/settings/devices/on")
        self.assertEqual(page.status_code, 422)
        body = page.get_data(as_text=True)
        self.assertIn("Turn on Sign-in in Settings", body)  # the Garcias are two, but sign-in is off
        self.assertEqual((self.door.open, devices.read(self.data)["on"], tls.folder(self.data).exists()), ([], False, False))
        self.assertIn("Other devices at home needs Sign-in on first", self.get("/settings/devices"))
        self.assertNotIn("Turn on for this home network", self.get("/settings/devices"))
        self.assertEqual(self.post("/settings/devices/code", name="Kitchen tablet").status_code, 422)

    def test_with_fewer_people_than_sign_in_needs_the_page_says_so(self):
        users.turn_off(self.conn, self.leo)
        page = self.get("/settings/devices")
        self.assertIn("Sign-in needs two or more people, each with a password", page)
        self.assertIn("Add the other person", page)
        self.assertEqual(self.post("/settings/devices/code", name="Hall tablet").status_code, 422)
        self.assertEqual(self.post("/settings/devices/on").status_code, 422)
        self.assertFalse(devices.read(self.data)["on"])

    def test_with_two_people_but_sign_in_off_the_message_says_to_turn_it_on(self):
        self.assertEqual(devices.sign_in_problem(self.conn, self.data), devices.SIGN_IN_FIRST)
        users.turn_off(self.conn, self.leo)
        self.assertEqual(devices.sign_in_problem(self.conn, self.data), devices.ONE_PERSON)

    def test_it_is_allowed_once_sign_in_is_on(self):
        self.sign_in_on()
        self.assertIsNone(devices.sign_in_problem(self.conn, self.data))
        self.turn_on()
        self.assertEqual(self.door.open, [HERE])

    def test_a_paired_device_is_a_signed_in_person_never_an_owner_by_default(self):
        self.turn_on()
        cookie = self.pair(person=self.leo)
        bare = cookie.split(";")[0]
        self.assertTrue(self.ask("/t/people__people", cookie=bare)[0].getheader("Location").startswith("/sign-in"),
                        "a paired device alone is nobody")
        self.assertEqual(self.ask("/t/people__people", cookie=cookie)[0].status, 200)
        token = {"_csrf": self.app.config["CSRF_TOKEN"], "name": "Under the stairs"}
        self.assertEqual(self.ask("/t/stock__places/new", "POST", token, cookie)[0].status, 302)
        who = [display.actor_text(r["actor"], self.conn) for r in self.conn.execute(
            "SELECT actor FROM core__audit WHERE table_name = 'stock__places' ORDER BY id DESC LIMIT 1")]
        self.assertEqual(who, ["Leo Garcia"], "History says which person made the change")
        self.assertEqual(self.ask("/settings", cookie=cookie)[0].status, 403, "no settings, even for an owner's device")

    def test_turning_sign_in_off_closes_other_device_access_and_says_why(self):
        self.turn_on()
        cookie = self.pair()
        self.assertEqual(self.ask("/t/people__people", cookie=cookie)[0].status, 200)
        self.post("/settings/sign-in/off", by=self.rosa, password=GOOD)
        self.assertFalse(sign_in.is_on(self.data))
        self.assertEqual(self.door.open, [], "the door shuts at once")
        with self.assertRaises(OSError):
            socket.create_connection((HERE, devices.read(self.data)["port"]), 2).close()
        page = self.get("/settings/devices")
        self.assertIn("This is paused.", page)
        self.assertIn("Sign-in is off", page)
        self.assertEqual(len(devices.listing(self.data)), 1, "the list is kept")
        self.assertEqual(self.post("/settings/devices/code", name="Hall tablet").status_code, 422)
        # Even if a listener were still open, no request is answered while Sign-in is off.
        self.assertEqual(devices.known(self.data, cookie.split(";")[0].split("=", 1)[1]), None)
        # Turning Sign-in on again needs no new pairing.
        self.post("/settings/sign-in/on", by=self.rosa, password=GOOD)
        self.assertEqual(self.door.open, [HERE])
        again = self.ask("/sign-in", "POST", {"_csrf": self.app.config["CSRF_TOKEN"], "person": self.rosa, "password": GOOD},
                         cookie.split(";")[0])
        self.assertEqual(self.ask("/t/people__people", cookie=f"{cookie.split(';')[0]}; {again[0].getheader('Set-Cookie').split(';')[0]}")[0].status, 200)

    def test_a_request_while_sign_in_is_off_is_answered_with_why(self):
        self.turn_on()
        cookie = self.pair().split(";")[0]
        sign_in._forget(self.data)  # sign-in gone from under a still-open listener
        response, body = self.ask("/t/people__people", cookie=cookie)
        self.assertEqual(response.status, 403)
        self.assertIn("Sign-in is off on the main computer", body)

    def test_a_slow_or_silent_device_does_not_hold_up_another(self):
        self.turn_on()
        idle = [socket.create_connection((HERE, self.door.port), 5) for _ in range(5)]
        try:
            self.assertEqual(self.ask("/connect")[0].status, 200)
        finally:
            for sock in idle:
                sock.close()

    def test_no_key_code_or_cookie_in_the_log_history_exports_backups_or_a_report(self):
        (self.data / "logs").mkdir(exist_ok=True)
        handler = logging.FileHandler(self.data / "logs" / "dashboard.log", encoding="utf-8")
        root = logging.getLogger()
        before = root.level
        root.addHandler(handler)
        root.setLevel(logging.DEBUG)
        try:
            self.turn_on()
            code = self.make_code()
            response, _ = self.ask("/connect/code", "POST", {"code": code})
            device_key = response.getheader("Set-Cookie").split(";")[0].split("=", 1)[1]
            self.ask("/t/people__people", cookie=f"{self.app.name}=1")
        finally:
            root.removeHandler(handler)
            root.setLevel(before)
            handler.close()
        keys = []
        for name in (tls.HOME_FILE, tls.SERVER_FILE):
            text = (tls.folder(self.data) / name).read_text(encoding="utf-8")
            keys += [line for line in text.split("PRIVATE KEY-----")[1].splitlines() if len(line) > 30]
            key = serialization.load_pem_private_key(text.encode(), None)
            keys.append(f"{key.private_numbers().private_value:x}")
        secrets = [*keys, "PRIVATE KEY", code, code.replace("-", ""), device_key]
        self.assertGreater(len(keys), 3)
        backups.daily(self.data, self.tmp / "second")
        copies = [p for folder in (self.data / "backups", self.tmp / "second") for p in folder.rglob("*") if p.is_file()]
        self.assertTrue(copies)
        places = {str(p): p.read_bytes() for p in [*copies, self.data / "dashboard.db", self.data / "logs" / "dashboard.log",
                                                  write_report(self.data)]}
        with zipfile.ZipFile(io.BytesIO(export.build(self.conn, self.registry, "test", include_private=True,
                                                     include_health=True))) as archive:
            places |= {name: archive.read(name) for name in archive.namelist()}
        places["history"] = json.dumps(devices.history(self.conn)).encode()
        places["page"] = self.get("/settings/devices").encode()
        places["devices file"] = (tls.folder(self.data) / devices.FILE).read_bytes()
        for place, data in places.items():
            for secret in secrets:
                self.assertNotIn(secret.encode(), data, f"{secret[:6]}... in {place}")
        self.assertNotIn("tls", (ROOT / "config.example.toml").read_text(encoding="utf-8").lower())

    def test_pages_say_so_when_the_port_is_taken(self):
        with socket.socket() as other:
            other.bind((HERE, 0))
            other.listen(1)
            with mock.patch.object(devices, "FIRST_PORT", other.getsockname()[1]), mock.patch.object(devices, "PORTS", 1):
                self.sign_in_on()
                self.post("/settings/devices/on", by=self.rosa, password=GOOD)
                self.assertEqual((self.door.open, self.door.problem), ([], "port"))
                self.assertIn("Another program on this computer is using the same port", self.get("/settings/devices"))

    def test_the_connect_pages_are_not_for_this_computer(self):
        response = self.client.get("/connect", base_url=BASE)
        self.assertEqual((response.status_code, response.headers["Location"]), (302, "/settings/devices"))


class RealProgramTests(TempDirTestCase):
    """The whole program: http on 127.0.0.1 is the same whether the door is shut or open, and a safe close shuts both."""

    def run_program(self, use):
        ready = threading.Event()
        with mock.patch.object(tls, "home_addresses", lambda: [HERE]), \
                mock.patch.object(tls_door.Door.__init__, "__defaults__", (lambda: [HERE],)):
            thread = threading.Thread(target=server.serve, args=(self.tmp / "data", False, ready), daemon=True)
            thread.start()
            self.assertTrue(ready.wait(90), "the program did not start")
            try:
                use(server.read_state(self.tmp / "data"))
            finally:
                self.assertTrue(server.close_running(self.tmp / "data"))
                thread.join(20)
        self.assertFalse(thread.is_alive())

    def test_local_http_is_unchanged_and_the_door_opens_again_by_itself(self):
        port = free_port()

        def local(state):
            self.assertTrue(state.url.startswith("http://127.0.0.1:"))
            cookie = open_here(state)
            status, body = plain_request(state.port, path="/help", cookie=cookie)
            self.assertEqual(status, 200)
            return body

        def shut(state):
            self.assertIn("Runs on this computer only", local(state))
            with self.assertRaises(OSError):
                socket.create_connection((HERE, port), 2).close()

        def opened(state):
            self.assertIn("devices paired with it", local(state))
            context = ssl.create_default_context(cadata=ssl.DER_cert_to_PEM_cert(tls.home(self.tmp / "data")["der"]))
            conn = http.client.HTTPSConnection(HERE, port, timeout=20, context=context)
            conn.request("GET", "/connect/check")
            self.assertEqual(conn.getresponse().status, 200)
            conn.close()

        with mock.patch.object(devices, "FIRST_PORT", port):
            self.run_program(shut)
            from dashboard.core import db, users
            conn = db.connect(self.tmp / "data" / "dashboard.db")
            settings.put(conn, "setup.done", True)
            rosa = users.ensure_owner(conn)["uid"]
            leo = users.add(conn, "Leo Garcia")["uid"]
            passwords.set_first(conn, rosa, GOOD, GOOD)
            passwords.set_first(conn, leo, OTHER, OTHER)
            sign_in.turn_on(conn, self.tmp / "data", rosa, GOOD)
            devices.turn_on(conn, self.tmp / "data", [HERE])
            conn.close()
            self.run_program(opened)
        with self.assertRaises(OSError):
            socket.create_connection((HERE, port), 2).close()


if __name__ == "__main__":
    unittest.main()
