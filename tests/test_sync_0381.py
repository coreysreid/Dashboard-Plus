"""Tests for sync between a household's computers (decision 0381): two in-process households over a real encrypted door, both ways, deletions, choices on Review, stock counted once, nothing private sent to another person's computer, a stopped sync that goes on, a restored backup, an older data file and the joining code."""
import json
import re
import shutil
import unittest
from unittest import mock

from support import ROOT, before_sync, freeze_today, pets_chosen
from test_tls_0377 import HERE, free_port
from test_users_password_0367 import BASE, GOOD, PORT, PasswordTestCase
from dashboard.core import backups, db, encryption_store, records, restore, settings, startup, sync_consent, sync_exchange as exchange
from dashboard.core import sync_link as links, sync_merge as merging, sync_sharing as sharing, tls, tls_devices as devices
from dashboard.core import users, users_owners as owning, users_password as passwords, users_sign_in as sign_in
from dashboard.web import tls_door
from dashboard.web.app import create_app


class Home:
    """One computer of the invented Garcia household, with its own folder, records, sign-in and browser."""

    def __init__(self, test, folder, people, me):
        self.test, self.data = test, folder / "data"
        for name in test.PARTS:
            shutil.copytree(ROOT / "modules" / name, folder / "modules" / name)
        self.report = startup.prepare(self.data, folder / "modules")
        self.loaded = self.report.loaded
        self.registry = records.build_registry(self.loaded)
        self.conn = self.connect()
        settings.put(self.conn, "household.country", "Australia")
        settings.put(self.conn, "setup.done", True)
        self.people = {}
        for name in people:
            first = not self.people
            uid = (users.ensure_owner(self.conn) if first else users.add(self.conn, name))["uid"]
            if first:
                users.rename(self.conn, uid, name)
            passwords.set_first(self.conn, uid, GOOD, GOOD)
            self.people[name] = uid
        self.me = self.people[me]
        self.store = records.Records(self.conn, self.registry)
        self.app = create_app("t", lambda: None, self.report, data_dir=self.data, session_key="k")
        self.app.config["PORT"] = PORT
        self.client = self.app.test_client()
        self.client.get("/?key=k", base_url=BASE)
        sign_in.turn_on(self.conn, self.data, self.people[people[0]], GOOD)
        self.post("/sign-in", person=self.me, password=GOOD)

    def connect(self):
        conn = db.connect(self.data / "dashboard.db")
        self.test.addCleanup(conn.close)
        return conn

    def reopen(self):
        self.conn.close()
        self.conn = self.connect()
        self.store = records.Records(self.conn, self.registry)

    def get(self, path):
        return self.client.get(path, base_url=BASE).get_data(as_text=True)

    def post(self, path, **data):
        return self.client.post(path, base_url=BASE, data={"_csrf": self.app.config["CSRF_TOKEN"], **data})

    def answer(self, choice="shared", **kept):
        """Answer every list; `kept` names what differs, such as people__people="local"."""
        for name, info in self.registry.items():
            if sharing.list_default(info) == sharing.ASK or name in kept:
                sharing.apply(self.conn, self.registry, {name: kept.get(name, choice)})

    def names(self, table, column="name"):
        return sorted(r[column] for r in self.store.every(table))

    def one(self, table, name, deleted=False):
        return next(dict(r) for r in self.conn.execute(f"SELECT * FROM {table}") if r["name"] == name and (deleted or not r["deleted_at"]))

    def choices(self):
        return merging.waiting(self.conn, self.registry)

    def everything(self) -> str:
        """Every byte of the records as text, to look for something that must not be there."""
        return "\n".join(self.conn.iterdump())


class SyncTestCase(unittest.TestCase):
    PARTS = ("people", "stock", "pets")

    def setUp(self):
        import tempfile
        from pathlib import Path
        freeze_today(self)
        pets_chosen(self)  # both computers chose Pets (decision 0385)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        for target, name, value in ((passwords, "SCRYPT_N", 16), (passwords, "SCRYPT_P", 1), (devices, "FIRST_PORT", free_port())):
            patcher = mock.patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def two(self, people=("Rosa Garcia", "Leo Garcia"), me="Rosa Garcia", **kept):
        """The desk computer (the main one) and the study laptop, both answered and on, not connected yet."""
        self.desk = Home(self, self.tmp / "desk", ["Rosa Garcia", "Leo Garcia"], "Rosa Garcia")
        self.laptop = Home(self, self.tmp / "laptop", list(people), me)
        for home in (self.desk, self.laptop):
            home.answer(**kept)
        self.door = self.desk.app.config["DOOR"] = tls_door.Door(self.desk.app, self.desk.data, lambda: [HERE])
        self.addCleanup(self.door.stop)
        self.assertEqual(self.desk.post("/settings/devices/on", by=self.desk.me, password=GOOD).status_code, 302)
        for home in (self.desk, self.laptop):
            self.assertEqual(home.post("/settings/sync/on", password=GOOD).status_code, 302)

    def code(self, whose="Rosa Garcia"):
        page = self.desk.post("/settings/sync/code", name="Study laptop", person=self.desk.people[whose], agree="yes",
                              password=GOOD).get_data(as_text=True)
        found = re.search(r"<code>([A-Z2-9]{4}(?:-[A-Z2-9]{4}){5})</code>", page)
        self.assertTrue(found, page)
        return found.group(1)

    def join(self, code):
        return self.laptop.post("/settings/sync/join", address=f"{HERE}:{self.door.port}", code=code, agree="yes", password=GOOD)

    def connected(self, whose="Rosa Garcia", **more):
        self.two(**more)
        answer = self.join(self.code(whose))
        self.assertEqual(answer.status_code, 302, answer.get_data(as_text=True))

    def sync(self):
        return exchange.run(self.laptop.loaded, self.laptop.data)

    def item(self, home, name="Rice", quantity=5, **more):
        return home.store.create("stock__items", {"name": name, "category": "Pantry", "quantity": quantity, "unit": "kg", **more})


class BothWaysTests(SyncTestCase):
    def test_records_and_changes_go_both_ways_and_a_repeat_changes_nothing(self):
        self.connected()
        shelf = self.desk.store.create("stock__places", {"name": "Pantry shelf"})
        self.item(self.desk, place=shelf)
        self.laptop.store.create("pets__pets", {"name": "Biscuit", "species": "dog"})
        self.assertEqual(self.sync()["waiting"], 0)
        self.assertEqual(self.laptop.names("stock__items"), ["Rice"])
        self.assertEqual(self.desk.names("pets__pets"), ["Biscuit"])
        rice = self.laptop.one("stock__items", "Rice")
        self.assertEqual(self.laptop.store.get("stock__places", self.laptop.store.every("stock__lots")[0]["place"])["name"], "Pantry shelf")
        before = [home.conn.execute("SELECT COUNT(*) FROM core__audit WHERE table_name NOT LIKE 'core%'").fetchone()[0]
                  for home in (self.desk, self.laptop)]
        self.assertEqual(self.sync(), {"saved": 0, "sent": 0, "waiting": 0})
        self.assertEqual(before, [home.conn.execute("SELECT COUNT(*) FROM core__audit WHERE table_name NOT LIKE 'core%'")
                                  .fetchone()[0] for home in (self.desk, self.laptop)])
        self.laptop.store.update("stock__items", rice["id"], {"notes": "Long grain"})
        self.desk.store.update("stock__items", self.desk.one("stock__items", "Rice")["id"], {"minimum": 2})
        self.sync()
        for home in (self.desk, self.laptop):
            found = home.one("stock__items", "Rice")
            self.assertEqual((found["notes"], found["minimum"]), ("Long grain", 2))

    def test_a_delete_and_a_restore_cross(self):
        self.connected()
        for name in ("Biscuit", "Pepper"):
            self.desk.store.create("pets__pets", {"name": name, "species": "dog"})
        self.sync()
        self.laptop.store.delete("pets__pets", self.laptop.one("pets__pets", "Biscuit")["id"])
        self.sync()
        self.assertEqual(self.desk.names("pets__pets"), ["Pepper"])
        self.desk.store.restore("pets__pets", self.desk.one("pets__pets", "Biscuit", deleted=True)["id"])
        self.sync()
        self.assertEqual(self.laptop.names("pets__pets"), ["Biscuit", "Pepper"])

    def test_stock_in_and_out_on_both_computers_counts_once_each(self):
        self.connected()
        self.item(self.desk, quantity=10)
        self.sync()
        for home, amount in ((self.desk, 2), (self.laptop, 3)):
            home.store.create("stock__movements", {"item": home.one("stock__items", "Rice")["id"], "reason": "used",
                                                   "amount": amount, "happened_on": "2026-12-01"})
        self.sync()
        self.sync()
        for home in (self.desk, self.laptop):
            self.assertEqual(home.one("stock__items", "Rice")["quantity"], 5)
            self.assertEqual(len(home.store.every("stock__movements")), 2)
            self.assertEqual(home.choices(), [])

    def test_the_page_tells_how_it_went(self):
        self.connected()
        self.item(self.desk)
        self.assertIn("Not synced yet.", self.laptop.get("/settings/sync"))
        self.assertEqual(self.laptop.post("/settings/sync/now").status_code, 302)
        page = self.laptop.get("/settings/sync")
        self.assertIn("Everything both computers share is the same on both.", page)
        self.assertRegex(page, r"synced with [^<]*: \d changes came in, 0 went out")
        self.assertNotIn("status-issue", page)
        self.assertIn("On this computer, with Sync", page)
        self.assertRegex(self.desk.get("/settings/sync"), r"synced with Study laptop: 0 changes came in, \d went out")
        rice = self.laptop.one("stock__items", "Rice")
        self.assertIn("in a sync", self.laptop.get(f"/t/stock__items/{rice['id']}"))
        self.assertTrue(list((self.laptop.data / "backups").glob("*before-sync*")))


class ChoiceTests(SyncTestCase):
    def conflict(self):
        self.connected()
        self.desk.store.create("pets__pets", {"name": "Biscuit", "species": "dog", "breed": "Kelpie"})
        self.sync()
        self.desk.store.update("pets__pets", self.desk.one("pets__pets", "Biscuit")["id"], {"breed": "Border collie"})
        self.laptop.store.update("pets__pets", self.laptop.one("pets__pets", "Biscuit")["id"], {"breed": "Mixed"})
        self.assertEqual(self.sync()["waiting"], 1)

    def breeds(self):
        return [home.one("pets__pets", "Biscuit")["breed"] for home in (self.desk, self.laptop)]

    def press(self, home, which):
        answer = home.post(f"/review/computers/{home.choices()[0]['id']}/{which}")
        self.assertEqual(answer.status_code, 302)

    def test_the_same_detail_changed_on_both_waits_on_both_and_loses_nothing(self):
        self.conflict()
        self.sync()
        self.assertEqual(self.breeds(), ["Border collie", "Mixed"])
        for home in (self.desk, self.laptop):
            page = home.get("/review")
            self.assertIn("Needs a choice", page)
            self.assertIn("Border collie", page)
            self.assertIn("Mixed", page)
            self.assertIn("1 needs a choice on Review", home.get("/settings/sync"))

    def test_either_answer_on_either_computer_settles_it_on_both(self):
        for home, which, wanted in (("desk", "mine", "Border collie"), ("desk", "theirs", "Mixed"),
                                    ("laptop", "mine", "Mixed"), ("laptop", "theirs", "Border collie")):
            with self.subTest(home=home, which=which):
                self.tmp = self.tmp / f"{home}-{which}"
                with mock.patch.object(devices, "FIRST_PORT", free_port()):
                    self.conflict()
                self.press(getattr(self, home), which)
                self.assertEqual(self.sync()["waiting"], 0)
                self.assertEqual(self.breeds(), [wanted, wanted])
                self.assertEqual((self.desk.choices(), self.laptop.choices()), ([], []))

    def test_deleted_on_one_and_changed_on_the_other_waits_too(self):
        self.connected()
        for name in ("Biscuit", "Pepper"):
            self.desk.store.create("pets__pets", {"name": name, "species": "dog"})
        self.sync()
        for name in ("Biscuit", "Pepper"):
            self.desk.store.delete("pets__pets", self.desk.one("pets__pets", name)["id"])
            self.laptop.store.update("pets__pets", self.laptop.one("pets__pets", name)["id"], {"breed": "Mixed"})
        self.assertEqual(self.sync()["waiting"], 2)
        self.assertEqual(self.laptop.names("pets__pets"), ["Biscuit", "Pepper"])
        by_name = {self.laptop.store.get("pets__pets", c["record_id"])["name"]: c["id"] for c in self.laptop.choices()}
        self.laptop.post(f"/review/computers/{by_name['Biscuit']}/mine")
        self.laptop.post(f"/review/computers/{by_name['Pepper']}/theirs")
        self.assertEqual(self.sync()["waiting"], 0)
        for home in (self.desk, self.laptop):
            self.assertEqual(home.names("pets__pets"), ["Biscuit"])
            self.assertEqual(home.one("pets__pets", "Biscuit")["breed"], "Mixed")

    def test_a_deleted_place_that_got_something_in_it_meanwhile_waits(self):
        self.connected()
        self.desk.store.create("stock__places", {"name": "Garage"})
        self.sync()
        self.desk.store.delete("stock__places", self.desk.one("stock__places", "Garage")["id"])
        self.item(self.laptop, "Torch", 1, place=self.laptop.one("stock__places", "Garage")["id"])
        self.sync()
        self.assertEqual(self.laptop.names("stock__places"), ["Garage"])
        self.assertEqual(self.laptop.store.get("stock__places", self.laptop.store.every("stock__lots")[0]["place"])["name"], "Garage")
        self.assertIn("other records", self.laptop.get("/review"))

    def test_a_private_choice_waits_behind_show(self):
        self.connected()
        rosa = self.desk.store.create("people__people", {"name": "Rosa Garcia"})
        self.desk.store.create("people__important_info", {"person": rosa, "kind": "allergy", "detail": "Peanuts"})
        self.sync()
        for home, words in ((self.desk, "Cashews"), (self.laptop, "Walnuts")):
            home.store.update("people__important_info", home.store.every("people__important_info")[0]["id"], {"detail": words})
        self.sync()
        page = self.desk.get("/review")
        self.assertIn("is private", page)
        self.assertNotIn("Walnuts", page)
        shown = self.desk.post(f"/review/computers/{self.desk.choices()[0]['id']}/show").get_data(as_text=True)
        self.assertIn("Walnuts", shown)


class LeakTests(SyncTestCase):
    def give(self, home, table, who):
        viewer = owning.Viewer(home.me)
        owning.set_owner(home.conn, home.registry, viewer, table, who, GOOD)

    def sent(self, call):
        """Every answer of the main computer and every question of the joined one during `call`, as text."""
        said, real_pack, real_ask = [], exchange.pack, exchange._ask

        def ask(*args, **kwargs):
            said.append(json.dumps(args[4]))
            return real_ask(*args, **kwargs)
        with mock.patch.object(exchange, "_ask", ask), \
                mock.patch.object(exchange, "pack", lambda found: said.append(json.dumps(found)) or real_pack(found)):
            call()
        return "\n".join(said)

    def test_another_persons_computer_never_gets_or_hears_of_a_private_list(self):
        self.two(people=("Leo Garcia", "Rosa Garcia"), me="Leo Garcia")
        self.desk.store.create("pets__pets", {"name": "Secret parrot", "species": "bird"})
        self.item(self.desk)
        self.give(self.desk, "pets__pets", (owning.PERSON, self.desk.me))
        self.assertEqual(self.join(self.code("Leo Garcia")).status_code, 302)
        said = self.sent(self.sync)
        self.assertIn("Rice", said)
        self.assertNotIn("Secret parrot", said)
        self.assertNotIn("pets__", said.split('"lists"')[2])  # the main computer's own list of what it offers
        self.assertNotIn("Secret parrot", self.laptop.everything())
        self.assertEqual(self.laptop.names("stock__items"), ["Rice"])

    def test_a_persons_own_list_goes_only_when_it_is_theirs_on_both(self):
        self.connected()
        self.desk.store.create("pets__pets", {"name": "Secret parrot", "species": "bird"})
        self.give(self.desk, "pets__pets", (owning.PERSON, self.desk.me))
        self.sync()
        self.assertEqual(self.laptop.names("pets__pets"), [])
        self.give(self.laptop, "pets__pets", (owning.PERSON, self.laptop.me))
        self.sync()
        self.assertEqual(self.laptop.names("pets__pets"), ["Secret parrot"])

    def test_an_owner_cannot_say_yes_for_somebody_elses_own_list(self):
        self.two(people=("Leo Garcia", "Rosa Garcia"), me="Leo Garcia")
        self.desk.store.create("pets__pets", {"name": "Leo's gecko", "species": "reptile"})
        self.give(self.desk, "pets__pets", (owning.PERSON, self.desk.people["Leo Garcia"]))
        self.give(self.laptop, "pets__pets", (owning.PERSON, self.laptop.me))
        self.assertEqual(self.join(self.code("Leo Garcia")).status_code, 302)
        self.assertNotIn("gecko", self.sent(self.sync))
        computer = links.read(self.desk.data)["computers"][0]
        refused = self.desk.post(f"/settings/sync/{computer['id']}/yes", include="mine", password=GOOD)
        self.assertEqual(refused.status_code, 422)
        self.desk.post("/sign-out")
        self.desk.post("/sign-in", person=self.desk.people["Leo Garcia"], password=GOOD)
        self.assertEqual(self.desk.post(f"/settings/sync/{computer['id']}/yes", include="mine", password=GOOD).status_code, 302)
        self.sync()
        self.assertEqual(self.laptop.names("pets__pets"), ["Leo's gecko"])

    def test_a_group_list_stays(self):
        self.connected()
        self.desk.store.create("pets__pets", {"name": "Group goat", "species": "other"})
        viewer = owning.Viewer(self.desk.me)
        self.give(self.desk, "pets__pets", (owning.GROUP, owning.create_group(self.desk.conn, viewer, "Farm")["uid"]))
        self.assertNotIn("Group goat", self.sent(self.sync))

    def test_a_list_or_detail_kept_here_and_prices_never_cross(self):
        self.connected(people__people="local")
        person = self.desk.store.create("people__people", {"name": "Neighbour Kim", "phone": "555 0100"})
        self.desk.store.create("pets__pets", {"name": "Biscuit", "species": "dog", "owner": person})
        rice = self.item(self.desk)
        self.desk.store.create("stock__movements", {"item": rice, "reason": "bought", "amount": 1, "price_basis": "each",
                                                    "happened_on": "2026-12-01", "price": "987.65", "currency": "AUD"})
        sharing.apply(self.desk.conn, self.desk.registry, {"pets__pets.breed": "local"})
        self.desk.store.update("pets__pets", 1, {"breed": "Secret breed"})
        said = self.sent(self.sync)
        for words in ("Neighbour Kim", "555 0100", "Secret breed"):
            self.assertNotIn(words, said)
        self.assertNotRegex(said, r"(?<![0-9a-f])98765(?![0-9a-f])")  # the price; a random mark may hold these digits
        self.assertEqual(self.laptop.names("pets__pets"), ["Biscuit"])
        self.assertEqual(self.desk.one("pets__pets", "Biscuit")["owner"], person, "the link that stays is kept here")

    def test_sharing_less_holds_at_once_and_more_waits_for_a_yes(self):
        self.connected(pets__pets="local")
        self.desk.store.create("pets__pets", {"name": "Biscuit", "species": "dog"})
        for home in (self.desk, self.laptop):
            sharing.apply(home.conn, home.registry, {"pets__pets": "shared"})
        self.assertNotIn("Biscuit", self.sent(self.sync))
        for home in (self.desk, self.laptop):
            self.assertIn("Say yes again", home.get("/settings/sync"))
            computer = links.read(home.data)["computers"][0]
            self.assertEqual(home.post(f"/settings/sync/{computer['id']}/yes", password=GOOD).status_code, 302)
        self.sync()
        self.assertEqual(self.laptop.names("pets__pets"), ["Biscuit"])

    def test_one_encrypted_computer_and_one_plain_one_send_nothing(self):
        self.connected()
        self.item(self.desk)
        self.encrypt(self.desk)
        with self.assertRaises(exchange.SyncStopped) as caught:
            self.sync()
        self.assertEqual(caught.exception.why, "encryption")
        self.assertEqual(self.laptop.names("stock__items"), [])
        page = self.laptop.get("/settings/sync")
        self.assertIn("status-issue", page)
        self.assertIn("Encrypt both, or neither", page)
        self.encrypt(self.laptop)
        self.sync()
        self.assertEqual(self.laptop.names("stock__items"), ["Rice"])
        for home in (self.desk, self.laptop):
            for path in home.data.rglob("*"):
                self.assertFalse(path.is_file() and "before-sync" not in path.name and b"Rice" in path.read_bytes(), path)

    def encrypt(self, home):
        home.conn.close()
        store = encryption_store.turn_on(home.data, encryption_store.make_keys(GOOD))
        self.addCleanup(store.close)
        home.reopen()

    def test_only_a_joined_computer_is_answered_and_only_through_the_door(self):
        self.connected()
        computer = links.main_computer(self.laptop.data)
        for key in ("", "wrong", links.read(self.desk.data)["computers"][0]["key"]):
            with self.assertRaises(exchange.SyncStopped) as caught:
                exchange._ask(HERE, self.door.port, computer["certificate"], "/sync/start", {}, key)
            self.assertEqual(caught.exception.why, "unknown")
        self.assertEqual(self.desk.client.post("/sync/start", base_url=BASE, data={"_csrf": self.desk.app.config["CSRF_TOKEN"]})
                         .status_code, 404)
        self.desk.post(f"/settings/sync/{computer['id']}/off")
        with self.assertRaises(exchange.SyncStopped) as caught:
            self.sync()
        self.assertEqual(caught.exception.why, "unknown")

    def test_a_computer_whose_person_is_off_gets_nothing(self):
        self.two(people=("Leo Garcia", "Rosa Garcia"), me="Leo Garcia")
        self.assertEqual(self.join(self.code("Leo Garcia")).status_code, 302)
        users.turn_off(self.desk.conn, self.desk.people["Leo Garcia"])
        with self.assertRaises(exchange.SyncStopped) as caught:
            self.sync()
        self.assertEqual(caught.exception.why, "unknown")

    def test_no_key_code_or_value_is_in_history_or_a_backup(self):
        self.two()
        code = self.code()
        self.assertEqual(self.join(code).status_code, 302)
        self.sync()
        key = links.main_computer(self.laptop.data)["key"]
        for home in (self.desk, self.laptop):
            for secret in (key, code, code.replace("-", "")[:8], links.read(home.data)["computers"][0]["key"]):
                self.assertNotIn(secret, home.everything())


class StoppedTests(SyncTestCase):
    def test_a_sync_stopped_anywhere_goes_on_with_nothing_twice(self):
        self.connected()
        real = exchange._ask
        for step in ("start", "exchange", "confirm"):
            for lost in ("question", "answer"):
                with self.subTest(step=step, lost=lost):
                    self.desk.store.create("pets__pets", {"name": f"Desk {step} {lost}", "species": "dog"})
                    self.laptop.store.create("pets__pets", {"name": f"Laptop {step} {lost}", "species": "cat"})
                    earlier = [r for r in self.desk.names("pets__pets") if r == "Desk start question"]
                    if earlier:
                        self.desk.store.update("pets__pets", self.desk.one("pets__pets", "Desk start question")["id"],
                                               {"breed": f"{step} {lost}"})

                    def ask(address, port, certificate, path, sent, key=""):
                        if path.endswith(step) and lost == "question":
                            raise exchange.SyncStopped("unreachable")
                        answer = real(address, port, certificate, path, sent, key)
                        if path.endswith(step):
                            raise exchange.SyncStopped("unreachable")
                        return answer
                    with mock.patch.object(exchange, "_ask", ask), self.assertRaises(exchange.SyncStopped):
                        self.sync()
                    self.assertIn("status-warning", self.laptop.get("/settings/sync"))
                    self.assertEqual(self.sync()["waiting"], 0)
                    self.assertEqual(self.desk.names("pets__pets"), self.laptop.names("pets__pets"))
                    self.assertEqual(len(set(self.desk.names("pets__pets"))), len(self.desk.names("pets__pets")))
                    if earlier:  # changed again right after the stop: still known as the newer one
                        self.assertEqual(self.laptop.one("pets__pets", "Desk start question")["breed"], f"{step} {lost}")

    def test_after_an_old_backup_is_put_back_nothing_is_deleted_or_overwritten_unasked(self):
        self.connected()
        self.desk.store.create("pets__pets", {"name": "Biscuit", "species": "dog", "breed": "Kelpie"})
        self.sync()
        self.laptop.conn.close()
        copy = backups.before_sync(self.laptop.data)[0]
        self.laptop.reopen()
        self.laptop.store.create("pets__pets", {"name": "Pepper", "species": "dog"})
        self.laptop.store.update("pets__pets", self.laptop.one("pets__pets", "Biscuit")["id"], {"breed": "Mixed"})
        self.sync()
        self.assertEqual(self.desk.one("pets__pets", "Biscuit")["breed"], "Mixed")
        self.laptop.conn.close()
        self.laptop.client.get("/", base_url=BASE)
        found = next(c for c in restore.find({"data": self.laptop.data / "backups"}) if c.path.name == copy.name)
        restore.restore(self.laptop.data, found, self.laptop.loaded)
        self.laptop.reopen()
        self.assertEqual(self.sync()["waiting"], 1)
        self.assertEqual(self.desk.names("pets__pets"), ["Biscuit", "Pepper"])
        self.assertEqual(self.laptop.names("pets__pets"), ["Biscuit", "Pepper"])
        self.assertEqual(self.desk.one("pets__pets", "Biscuit")["breed"], "Mixed")
        self.assertEqual(self.laptop.one("pets__pets", "Biscuit")["breed"], "Kelpie")

    def test_a_main_computer_that_is_off_is_told_plainly(self):
        self.connected()
        self.door.stop()
        page = self.laptop.post("/settings/sync/now").get_data(as_text=True)
        self.assertIn("Could not reach", page)
        self.assertIn("status-warning", page)


class JoiningTests(SyncTestCase):
    def test_a_code_works_once_and_only_for_the_right_computer(self):
        self.two()
        code = self.code()
        other = code[:-1] + ("B" if code[-1] == "A" else "A")
        with mock.patch.object(exchange, "_ask", side_effect=AssertionError("nothing is sent to the wrong computer")):
            self.assertIn("is not the one the code came from", self.join(other).get_data(as_text=True))
        wrong = ("B" if code[0] == "A" else "A") + code[1:]
        self.assertIn("That code did not work", self.join(wrong).get_data(as_text=True))
        self.assertEqual(self.join(code).status_code, 302)
        self.assertEqual([c["role"] for h in (self.desk, self.laptop) for c in links.read(h.data)["computers"]], ["main", "joined"])
        self.assertEqual(sync_consent.latest(self.desk.conn, links.main_computer(self.laptop.data)["id"])["name"], "Study laptop")
        links.take_off(self.laptop.conn, self.laptop.data, links.main_computer(self.laptop.data)["id"])
        self.assertIn("That code did not work", self.join(code).get_data(as_text=True))

    def test_every_list_is_answered_first(self):
        self.two()
        self.desk.conn.execute("DELETE FROM core__sharing_choices WHERE table_name = 'pets__pets'")
        answer = self.desk.post("/settings/sync/code", name="Study laptop", person=self.desk.me, agree="yes", password=GOOD)
        self.assertEqual(answer.status_code, 422)
        self.assertIn("have no answer yet", answer.get_data(as_text=True))

    def test_off_until_asked_and_needs_sign_in_and_a_password(self):
        home = Home(self, self.tmp / "alone", ["Rosa Garcia", "Leo Garcia"], "Rosa Garcia")
        self.assertIn("This is off.", home.get("/settings/sync"))
        self.assertEqual(home.post("/settings/sync/on", password="wrong words here").status_code, 422)
        self.assertFalse(links.is_on(home.data))
        self.assertEqual(home.post("/settings/sync/on", password=GOOD).status_code, 302)
        self.assertTrue(links.is_on(home.data))
        sign_in.turn_off(home.conn, home.data, home.me, GOOD)
        self.assertFalse(links.is_on(home.data))

    def test_a_new_home_certificate_ends_every_connection(self):
        self.connected()
        self.desk.post("/settings/devices/new-certificate", by=self.desk.me, password=GOOD)
        self.assertEqual(links.read(self.desk.data)["computers"], [])

    def test_a_copied_folder_has_no_connections(self):
        self.connected()
        with mock.patch.object(devices, "this_computer", lambda: "another computer"):
            self.assertEqual(links.read(self.laptop.data), {"on": False, "computers": []})


class OlderFileTests(PasswordTestCase):
    def test_a_data_file_from_before_sync_gets_its_tables_and_keeps_its_records(self):
        self.conn.execute("INSERT INTO core__sync_peers (link_id, name) VALUES ('x', 'gone after this')")
        store = records.Records(self.conn, self.registry)
        store.create("stock__places", {"name": "Pantry shelf"})
        before_sync(self.conn)
        self.assertEqual(merging.waiting(self.conn, self.registry), [])
        self.conn.execute("DELETE FROM core__migrations WHERE track = 'core' AND number >= 35")
        self.conn.close()
        startup.prepare(self.data, self.tmp / "modules")
        conn = self.connect()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM core__sync_peers").fetchone()[0], 0)
        self.assertEqual(records.Records(conn, self.registry).every("stock__places")[0]["name"], "Pantry shelf")


if __name__ == "__main__":
    unittest.main()
