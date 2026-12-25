"""Tests for sync between two real programs (decision 0390): two copies of Dashboard Plus, each its own process, data folder and port, joined over the real encrypted door with the one-use code and driven through their pages only."""
import http.client
import json
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit

from support import ROOT, TempDirTestCase

WORDS = "correct horse battery staple"  # everybody's password here; every household in this file is invented
# What the child runs: the program as it is, except that a test computer has no home network, so this computer's own
# address stands in for one, and passwords are checked quickly. `clock` moves that computer's clock, in days.
CHILD = """
import sys
from datetime import timedelta
from dashboard.core import tls, users_password
clock, stop_at = float(sys.argv.pop(1)), sys.argv.pop(1)
tls.home_addresses = lambda: ["127.0.0.1"]
users_password.SCRYPT_N, users_password.SCRYPT_P = 16, 1
real = tls.now
tls.now = lambda: real() + timedelta(days=clock)
if stop_at:
    import os
    from dashboard.core import sync_exchange, sync_merge
    if stop_at == "saving":  # the power goes in the middle of saving what came in
        save = sync_merge.write_choices
        sync_merge.write_choices = lambda *a, **k: os._exit(9)
    else:  # or just after the main computer answered this question
        ask = sync_exchange._ask
        def _ask(address, port, certificate, path, *more):
            answer = ask(address, port, certificate, path, *more)
            return os._exit(9) if path.endswith(stop_at) else answer
        sync_exchange._ask = _ask
from dashboard.__main__ import main
sys.exit(main(sys.argv[1:]))
"""


class Forms(HTMLParser):
    """The forms of a page, as [{action, fields: [(name, value)]}], with what the page filled in already."""

    def __init__(self, page):
        super().__init__()
        self.found, self._select = [], None
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self.found.append({"action": a.get("action", ""), "method": a.get("method", "get"), "fields": []})
        elif not self.found:
            return
        elif tag == "input" and a.get("name") and (a.get("type") not in ("checkbox", "radio", "submit") or "checked" in a):
            self.found[-1]["fields"].append((a["name"], a.get("value") or ""))
        elif tag == "textarea" and a.get("name"):
            self.found[-1]["fields"].append((a["name"], ""))
        elif tag == "select":
            self._select = a.get("name")
        elif tag == "option" and self._select and "selected" in a:
            self.found[-1]["fields"].append((self._select, a.get("value") or ""))

    def handle_endtag(self, tag):
        if tag == "select":
            self._select = None


class Computer:
    """One computer: a folder with its own records, the program running on it, and one browser."""

    def __init__(self, folder: Path, modules: Path):
        self.data, self.modules, self.program, self.cookies = folder / "data", modules, None, {}
        folder.mkdir(parents=True)
        self.output = folder / "output.txt"

    def command(self, clock, stop_at):
        return [sys.executable, "-c", CHILD, str(clock), stop_at]

    def start(self, clock=0, stop_at=""):
        with open(self.output, "ab") as output:
            self.program = subprocess.Popen(
                [*self.command(clock, stop_at), "--data", str(self.data), "--modules", str(self.modules), "--no-browser",
                 "--no-extra-backup"], stdout=output, stderr=output,
                env={**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"})
        state, end = self.data / "run" / "dashboard.json", time.monotonic() + 60
        while time.monotonic() < end and self.program.poll() is None:
            try:
                found = json.loads(state.read_text(encoding="utf-8"))
                if found["pid"] == self.program.pid:
                    self.port, self.session = found["port"], found["session"]
                    self.cookies = {}
                    self.get(f"/?key={self.session}")
                    return self
            except (OSError, ValueError):
                pass
            time.sleep(.05)
        raise AssertionError("The program did not start: " + self.output.read_text(encoding="utf-8"))

    def kill(self):
        """The plug is pulled: nothing is closed or saved on the way."""
        if self.program is not None and self.program.poll() is None:
            self.program.kill()
        if self.program is not None:
            self.program.wait(20)

    def close(self):
        """Save and exit, as the button does it."""
        self.press("/close", "/api/shutdown")
        self.program.wait(30)

    # ----- the browser -----

    def connection(self):
        return http.client.HTTPConnection("127.0.0.1", self.port, timeout=130)

    def ask(self, method, path, fields=()):
        """One request and what it leads to: (status of the last page, its text)."""
        for _ in range(6):
            connection = self.connection()
            body = urlencode(list(fields)) if method == "POST" else None
            headers = {"Cookie": "; ".join(f"{k}={v}" for k, v in self.cookies.items())}
            if body is not None:
                headers |= {"Content-Type": "application/x-www-form-urlencoded", "Origin": f"http://127.0.0.1:{self.port}"}
            try:
                connection.request(method, path, body, headers)
                reply = connection.getresponse()
                page = reply.read().decode("utf-8", "replace")
            finally:
                connection.close()
            for line in reply.headers.get_all("Set-Cookie") or []:
                name, _, value = line.split(";", 1)[0].partition("=")
                self.cookies[name] = value
            if reply.status not in (302, 303):
                return reply.status, page
            method, path, fields = "GET", reply.headers["Location"], ()
        raise AssertionError(f"{path} leads round and round")

    def get(self, path):
        status, page = self.ask("GET", path)
        if status != 200:
            raise AssertionError(f"{path}: {status} {words(page)[:500]}")
        return page

    def press(self, page_path, action, page=None, expect=200, **typed):
        """Fill in the form that goes to `action` on a page, as it is shown there, and send it."""
        page = page if page is not None else self.get(page_path)
        form = next((f for f in Forms(page).found if f["action"] == action), None)
        if form is None:
            raise AssertionError(f"{page_path} has no form to {action}: {words(page)[:1500]}")
        fields = [f for f in form["fields"] if f[0] not in typed]
        fields += [(name, one) for name, given in typed.items() for one in (given if isinstance(given, list) else [given])]
        status, answer = self.ask("POST", action or page_path, fields)
        if status != expect:
            raise AssertionError(f"{action}: {status} {words(answer)[:1500]}")
        return answer

    # ----- what a household does -----

    def set_up(self, *names, me, modules=("people", "stock", "pets")):
        """The first-run questions, the people who use it, their passwords, and Sign-in on: each on its own page."""
        self.press("/setup", "", self.get("/setup").replace('action="/settings/read-edit"', ""), modules=list(modules),
                   country="Australia", **{f"name_{n}": name for n, name in enumerate(names, 1)})
        for number, name in enumerate(names):
            if number:
                self.press("/settings/who-uses", "/settings/who-uses/add", name=name)
            else:
                page = self.get("/settings/who-uses")
                self.press("", re.search(r'action="(/settings/who-uses/[^"/]+/rename)"', page).group(1), page, name=name)
        self.uid = {}
        for name in names:
            uid = self.read("SELECT uid FROM core__users WHERE name = ?", name)[0]["uid"]
            self.uid[name] = uid
            self.press("/settings/password", f"/settings/password/{uid}/set", password=WORDS, again=WORDS, expect=201)
        self.press("/settings/sign-in", "/settings/sign-in/on", by=self.uid[names[0]], password=WORDS)
        self.sign_in(me)

    def sign_in(self, name):
        self.me = name
        self.ask("GET", "/sign-out")
        self.press("/sign-in", "/sign-in", person=self.uid[name], password=WORDS)

    def share_everything(self, keep=()):
        """Answer the share-or-keep question of every list, one after another, on its page."""
        for _ in range(200):
            page = self.get("/settings/sharing")
            asked = sorted(set(re.findall(r'name="answer" value="([a-z_]+):local"', page)))
            if not asked:
                return
            token = re.search(r'name="_csrf" value="([^"]+)"', page).group(1)
            choice = "local" if asked[0] in keep else "shared"
            status, answer = self.ask("POST", "/settings/sharing/answer", [("_csrf", token), ("answer", f"{asked[0]}:{choice}")])
            if 'action="/settings/sharing/confirm"' in answer:
                form = next(f for f in Forms(answer).found if f["action"] == "/settings/sharing/confirm")
                status, answer = self.ask("POST", form["action"], [f for f in form["fields"] if f[0] != "confirm"] + [("confirm", "yes")])
            if status != 200:
                raise AssertionError(words(answer)[:800])
        raise AssertionError("Some lists are still not answered")

    def add(self, table, **typed):
        self.press(f"/t/{table}/new", f"/t/{table}/new", **typed)
        return self.read(f"SELECT MAX(id) AS id FROM {table}")[0]["id"]

    def change(self, table, record_id, **typed):
        self.press(f"/t/{table}/{record_id}?mode=edit", f"/t/{table}/{record_id}", **typed)

    def delete(self, table, record_id):
        token = re.search(r'name="_csrf" value="([^"]+)"', self.get(f"/t/{table}/{record_id}")).group(1)
        status, page = self.ask("POST", f"/t/{table}/{record_id}/delete", [("_csrf", token), ("confirm", "yes")])
        if status != 200:
            raise AssertionError(words(page)[:800])

    def pair_with(self, main, person, name="Study laptop"):
        """Join the main computer with its one-use code, the way the two Sync pages say it."""
        code = main.code(person, name)
        address = re.search(r"address ([0-9.]+:[0-9]+)", code["words"]).group(1)
        return words(self.press("/settings/sync", "/settings/sync/join", address=address, code=code["code"], agree="yes", password=WORDS))

    def code(self, person, name="Study laptop"):
        page = self.press("/settings/sync", "/settings/sync/code", name=name, person=self.uid[person], agree="yes",
                          password=WORDS, expect=201)
        return {"code": re.search(r"<code>([A-Z2-9]{4}(?:-[A-Z2-9]{4}){5})</code>", page).group(1), "words": words(page)}

    def sync(self, expect=200):
        return words(self.press("/settings/sync", "/settings/sync/now", expect=expect))

    # ----- looking at the records from outside -----

    def read(self, sql, *values):
        conn = sqlite3.connect(f"file:{quote(str(self.data / 'dashboard.db').replace(os.sep, '/'))}?mode=ro", uri=True, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            return conn.execute(sql, values).fetchall()
        finally:
            conn.close()

    def rows(self, table, column="name"):
        return sorted(r[0] for r in self.read(f"SELECT {column} FROM {table} WHERE deleted_at IS NULL"))

    def one(self, table, name):
        return dict(self.read(f"SELECT * FROM {table} WHERE name = ? ORDER BY id", name)[0])


def words(page) -> str:
    """What a person reads in a page's own part."""
    main = page.split("<main", 1)[-1].split("</main>", 1)[0]
    return re.sub(r"\s+", " ", re.sub(r"<(style|script)\b.*?</\1>|<[^>]+>", " ", main, flags=re.S)).strip()
