"""Open the portable Windows build as a clean PC would meet it: from a virtual USB stick, as a user with no Python or admin rights; add 20 items, unplug, plug in again (decision 0214)."""
from __future__ import annotations

import argparse
import html
import html.parser
import http.cookiejar
import json
import os
import re
import secrets
import string
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

FOLDER = "Dashboard Plus"
USER = "dpclean"  # the made-up standard (non-admin) Windows account the program is opened as
LABEL = "STICK"
START_WAIT = 120  # seconds; a cold start from a FAT32 stick as a brand-new account can be slow
# The Microsoft C++ runtime files a PC gets from other programs. A clean PC may not have them, so the clean
# account is refused them and must manage with the copies the portable folder brings.
VC_RUNTIME = ["vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll",
              "concrt140.dll", "vccorlib140.dll"]

# Twenty made-up pantry things, typed the way a person would: (name, category, amount, unit).
PANTRY = [
    ("Rice", "pantry", "2", "kg"), ("Pasta", "pantry", "4", "packs"),
    ("Tinned tomatoes", "pantry", "6", "tins"), ("Baked beans", "pantry", "5", "tins"),
    ("Tinned tuna", "pantry", "4", "tins"), ("Peanut butter", "pantry", "1", "jars"),
    ("Rolled oats", "pantry", "1", "kg"), ("Plain flour", "pantry", "2", "kg"),
    ("Sugar", "pantry", "1", "kg"), ("Long-life milk", "pantry", "6", "litres"),
    ("Instant coffee", "pantry", "1", "jars"), ("Tea bags", "pantry", "2", "boxes"),
    ("Honey", "pantry", "1", "jars"), ("Olive oil", "pantry", "1", "bottles"),
    ("Tinned soup", "pantry", "6", "tins"), ("Crackers", "pantry", "3", "packs"),
    ("Red lentils", "pantry", "1", "kg"), ("Chickpeas", "pantry", "4", "tins"),
    ("Muesli bars", "pantry", "2", "boxes"), ("Bottled water", "water", "24", "litres"),
]
HOUSEHOLD = {"name_1": "Sam Example", "country": "United Kingdom", "timezone": "Europe/London",
             "home_type": "house", "storeys": "2"}


# --- Reading and sending the program's own forms, the way a browser does -------------------------------------

class FormReader(html.parser.HTMLParser):
    """Collect each form on a page with the values a browser would send before anything is typed."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.forms: list[dict] = []
        self._form: dict | None = None
        self._select: dict | None = None
        self._textarea: list | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: (v if v is not None else "") for k, v in attrs}
        if tag == "form":
            self._form = {"action": a.get("action", ""), "method": a.get("method", "get").lower(),
                          "id": a.get("id", ""), "fields": [], "buttons": []}
            self.forms.append(self._form)
            return
        if self._form is None or "form" in a:  # controls tied to another form by id are left out
            return
        name = a.get("name")
        if tag == "input" and name and "disabled" not in a:
            kind = a.get("type", "text").lower()
            if kind in ("checkbox", "radio"):
                if "checked" in a:
                    self._form["fields"].append([name, a.get("value", "on")])
            elif kind in ("submit", "image"):
                self._form["buttons"].append((name, a.get("value", "")))
            elif kind not in ("button", "reset", "file"):
                self._form["fields"].append([name, a.get("value", "")])
        elif tag == "button" and name:
            self._form["buttons"].append((name, a.get("value", "")))
        elif tag == "select" and name:
            self._select = {"name": name, "first": None, "chosen": None}
        elif tag == "option" and self._select is not None:
            value = a.get("value", "")
            if self._select["first"] is None:
                self._select["first"] = value
            if "selected" in a:
                self._select["chosen"] = value
        elif tag == "textarea" and name:
            self._textarea = [name, ""]

    def handle_data(self, data: str) -> None:
        if self._textarea is not None:
            self._textarea[1] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "select" and self._select is not None and self._form is not None:
            chosen = self._select["chosen"] if self._select["chosen"] is not None else self._select["first"]
            self._form["fields"].append([self._select["name"], chosen or ""])
            self._select = None
        elif tag == "textarea" and self._textarea is not None and self._form is not None:
            self._form["fields"].append(self._textarea)
            self._textarea = None
        elif tag == "form":
            self._form = None


def read_forms(page: str) -> list[dict]:
    """Every form on the page, with its default values."""
    reader = FormReader()
    reader.feed(page)
    return reader.forms


def form_pairs(form: dict, values: dict[str, str | list[str]], button: tuple[str, str] | None) -> list[tuple]:
    """The pairs a browser sends: the form's defaults with the typed `values` and the pressed `button`."""
    pairs = [(n, v) for n, v in form["fields"] if n not in values]
    for name, value in values.items():
        for one in (value if isinstance(value, list) else [value]):
            pairs.append((name, one))
    if button:
        pairs.append(button)
    return pairs


class Browser:
    """A small stand-in for a browser: keeps the session cookie, reads pages and sends forms."""

    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")
        handler = urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        self.opener = urllib.request.build_opener(handler)

    def open(self, path: str, data: list[tuple] | None = None) -> tuple[int, str, str]:
        """GET (or POST `data`) and return (status, body, final address)."""
        url = path if path.startswith("http") else self.base + path
        body = urllib.parse.urlencode(data).encode() if data is not None else None
        try:
            with self.opener.open(urllib.request.Request(url, body), timeout=60) as response:
                return response.status, response.read().decode("utf-8", "replace"), response.geturl()
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode("utf-8", "replace"), url

    def submit(self, path: str, values: dict, button: tuple[str, str] | None = None) -> tuple[int, str, str]:
        """Open `path`, fill the form that holds the first typed field, press `button` and send it."""
        status, page, url = self.open(path)
        if status != 200:
            return status, page, url
        forms = [f for f in read_forms(page) if f["method"] == "post"]
        first = next(iter(values))
        form = next((f for f in forms if any(n == first for n, _ in f["fields"])), forms[0] if forms else None)
        if form is None:
            raise RuntimeError(f"no form to fill on {path}")
        action = urllib.parse.urljoin(url, form["action"] or url)
        return self.open(action, form_pairs(form, values, button))


def set_up_household(browser: Browser) -> list[str]:
    """Answer the first-run questions with one made-up person, as a newcomer would."""
    status, page, url = browser.submit("/setup", HOUSEHOLD)
    if status != 200 or url.rstrip("/").endswith("/setup"):
        return [f"finishing the first-run questions gave {status} at {url}"]
    return []


def add_pantry(browser: Browser) -> tuple[list[str], float]:
    """Add the twenty made-up items with Save and add another; return (failures, seconds)."""
    failures = []
    started = time.monotonic()
    for name, category, amount, unit in PANTRY:
        values = {"name": name, "category": category, "quantity": amount, "unit": unit}
        if category == "water":
            values["drinking"] = "yes"
        status, page, url = browser.submit("/t/stock__items/new", values, ("then", "another"))
        if status != 200 or not urllib.parse.urlsplit(url).path.endswith("/new"):
            failures.append(f"adding {name} gave {status} at {url}")
    return failures, time.monotonic() - started


def check_pantry(browser: Browser) -> list[str]:
    """Every one of the twenty items is listed in Stock items, with its amount and unit."""
    status, page, _ = browser.open("/t/stock__items")
    if status != 200:
        return [f"Stock items gave {status}"]
    missing = [name for name, _, amount, unit in PANTRY if not listed(page, name, amount, unit)]
    return [f"Stock items is missing or changed: {', '.join(missing)}"] if missing else []


def listed(page: str, name: str, amount: str, unit: str) -> bool:
    """Whether the Stock items table has a row with this name, then (after its category) this amount and unit."""
    cell = r"\s*<td>[^<]*</td>"
    pattern = (rf"<td>{re.escape(html.escape(name))}</td>{cell}\s*<td>{re.escape(amount)}</td>"
               rf"\s*<td>{re.escape(html.escape(unit))}</td>")
    return re.search(pattern, page) is not None


def save_and_exit(browser: Browser) -> list[str]:
    """Press Save and exit on its page, as a person would before unplugging."""
    status, page, url = browser.open("/close")
    form = next((f for f in read_forms(page) if f["action"].endswith("/api/shutdown")), None)
    if status != 200 or form is None:
        return [f"the Save and exit page gave {status} without its button"]
    status, _, _ = browser.open(urllib.parse.urljoin(url, form["action"]), form_pairs(form, {}, None))
    return [] if status in (200, 204, 302) else [f"pressing Save and exit gave {status}"]


# --- Windows: a clean account, a virtual USB stick and running as that account ---------------------------------

def run(command: list[str], check: bool = True, quiet: bool = False) -> subprocess.CompletedProcess:
    """Run a command, print what it said and fail loudly if asked."""
    done = subprocess.run(command, capture_output=True, text=True, errors="replace")
    if not quiet:
        print(f"> {' '.join(command[:3])}{' ...' if len(command) > 3 else ''}")
        output = (done.stdout + done.stderr).strip()
        if output:
            print("  " + output.replace("\n", "\n  ")[:4000])
    if check and done.returncode != 0:
        raise RuntimeError(f"{command[0]} failed with code {done.returncode}")
    return done


def powershell(script: str, check: bool = True, quiet: bool = False) -> str:
    """Run a PowerShell script and return what it printed."""
    return run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
               check=check, quiet=quiet).stdout.strip()


def diskpart(lines: list[str]) -> str:
    """Run diskpart with a short script."""
    script = Path(os.environ.get("RUNNER_TEMP", "C:\\")) / f"diskpart-{secrets.token_hex(4)}.txt"
    script.write_text("\n".join(lines) + "\n", encoding="ascii")
    try:
        return run(["diskpart", "/s", str(script)]).stdout
    finally:
        script.unlink()


def free_letter(avoid: str = "") -> str:
    """A drive letter nothing uses, from the end of the alphabet."""
    for letter in reversed(string.ascii_uppercase[3:]):
        if letter not in avoid and not Path(f"{letter}:\\").exists():
            return letter
    raise RuntimeError("no free drive letter")


def wrapper_script(command: str, log: Path, done: Path) -> str:
    """The .cmd file the scheduled task runs: the command, its output kept, then its exit code written down."""
    return (f"@echo off\r\n{command} > \"{log}\" 2>&1\r\n"
            f"echo %errorlevel% > \"{done}\"\r\n")


class Clean:
    """The clean account, the stick and the files that record what happened, kept in a work folder."""

    def __init__(self, work: Path) -> None:
        self.work = work
        self.state_path = work / "state.json"
        self.state = json.loads(self.state_path.read_text(encoding="utf-8")) if self.state_path.exists() else {}
        self.shared = Path("C:\\dpcheck")  # logs the clean account may write, outside the stick

    def save(self) -> None:
        self.state_path.write_text(json.dumps(self.state, indent=1), encoding="utf-8")

    @property
    def folder(self) -> Path:
        return Path(f"{self.state['letter']}:\\") / FOLDER

    # Preparing the computer --------------------------------------------------------------------------------

    def make_account(self) -> None:
        """A new standard account (Users only, never Administrators) with a random password."""
        password = "Dp-" + secrets.token_urlsafe(18)
        # /y answers "yes" to net's question about passwords longer than 14 characters.
        run(["net", "user", USER, password, "/add", "/expires:never", "/passwordchg:no", "/y"])
        self.state["password"] = password
        sid = powershell(f"(New-Object System.Security.Principal.NTAccount('{USER}'))"
                         ".Translate([System.Security.Principal.SecurityIdentifier]).Value")
        self.state["sid"] = sid
        # A scheduled task with a stored password logs on "as a batch job"; Windows Server lets only admins do
        # that by default, so this one right is added. It does not make the account an administrator.
        inf, db = self.work / "rights.inf", self.work / "rights.sdb"
        run(["secedit", "/export", "/cfg", str(inf), "/areas", "USER_RIGHTS"])
        lines = inf.read_text(encoding="utf-16").splitlines()
        found = False
        for i, line in enumerate(lines):
            if line.startswith("SeBatchLogonRight"):
                lines[i] = f"{line},*{sid}"
                found = True
        if not found:
            index = lines.index("[Privilege Rights]") + 1
            lines.insert(index, f"SeBatchLogonRight = *{sid}")
        inf.write_text("\r\n".join(lines) + "\r\n", encoding="utf-16")
        run(["secedit", "/configure", "/db", str(db), "/cfg", str(inf), "/areas", "USER_RIGHTS"])
        admins = run(["net", "localgroup", "Administrators"]).stdout
        if USER in admins:
            raise RuntimeError("the clean account must not be an administrator")
        self.shared.mkdir(exist_ok=True)
        run(["icacls", str(self.shared), "/grant", f"{USER}:(OI)(CI)M"], quiet=True)

    def hide_python(self) -> None:
        """Take every Python this runner has away from the clean account, as far as one runner allows."""
        hidden: list[str] = []
        machine_path = powershell("[Environment]::GetEnvironmentVariable('Path','Machine')", quiet=True)
        kept = []
        for entry in machine_path.split(";"):
            if entry and "python" in entry.lower():  # a Python install or its Scripts folder
                hidden.append(entry)
            elif entry:
                kept.append(entry)
        powershell(f"[Environment]::SetEnvironmentVariable('Path', '{';'.join(kept)}', 'Machine')", quiet=True)
        # PEP 514: installed Pythons register themselves here; a clean PC has none.
        for key in ("HKLM:\\SOFTWARE\\Python", "HKLM:\\SOFTWARE\\WOW6432Node\\Python"):
            powershell(f"if (Test-Path '{key}') {{ Remove-Item '{key}' -Recurse -Force; '{key}' }}", check=False)
        # Whole folders are refused only when they are a Python install; in a shared folder such as C:\Windows
        # only the Python programs themselves are refused.
        folders = set(hidden) | {"C:\\hostedtoolcache\\windows\\Python"}
        found = powershell("Get-ChildItem 'C:\\Program Files','C:\\Program Files (x86)','C:\\' -Directory "
                           "-Filter 'Python*' -ErrorAction SilentlyContinue | ForEach-Object FullName",
                           check=False, quiet=True)
        folders |= {line.strip() for line in found.splitlines() if line.strip()}
        files = set()
        for entry in kept:
            for name in ("python.exe", "python3.exe", "py.exe", "pyw.exe", "pythonw.exe"):
                if (Path(entry) / name).is_file():
                    files.add(str(Path(entry) / name))
        for place in sorted(folders):
            if Path(place).is_dir() and "python" in place.lower():
                run(["icacls", place, "/deny", f"{USER}:(OI)(CI)(RX)"], check=False, quiet=True)
                print(f"  refused to the clean account: {place}")
        for place in sorted(files):
            run(["icacls", place, "/deny", f"{USER}:(RX)"], check=False, quiet=True)
            print(f"  refused to the clean account: {place}")
        for folder in ("C:\\Windows\\System32", "C:\\Windows\\SysWOW64"):
            for name in VC_RUNTIME:
                dll = Path(folder) / name
                if dll.exists():
                    run(["takeown", "/f", str(dll), "/a"], check=False, quiet=True)
                    run(["icacls", str(dll), "/deny", f"{USER}:(RX)"], check=False, quiet=True)
                    print(f"  refused to the clean account: {dll}")
        self.state["hidden_path_entries"] = hidden

    def make_stick(self, filesystem: str) -> None:
        """A 1 GB virtual disk formatted like a USB stick, given a drive letter."""
        vhd = self.work / "stick.vhdx"
        letter = free_letter()
        diskpart([f'create vdisk file="{vhd}" maximum=1024 type=expandable', f'select vdisk file="{vhd}"',
                  "attach vdisk", "convert mbr", "create partition primary",
                  f"format fs={filesystem} quick label={LABEL}", f"assign letter={letter}"])
        self.state.update(vhd=str(vhd), letter=letter, filesystem=filesystem)

    def unzip(self, zip_path: Path) -> None:
        """Unzip the download onto the stick, as a person does with Extract All."""
        with zipfile.ZipFile(zip_path) as archive:
            archive.extractall(f"{self.state['letter']}:\\")
        if not (self.folder / "Open Dashboard.bat").exists():
            raise RuntimeError("the zip did not unpack to a 'Dashboard Plus' folder with Open Dashboard")

    # Running as the clean account ---------------------------------------------------------------------------

    def start_as_user(self, name: str, command: str) -> tuple[Path, Path]:
        """Start `command` as the clean account through a scheduled task; return (log, done marker)."""
        log, done = self.shared / f"{name}.log", self.shared / f"{name}.done"
        for path in (log, done):
            if path.exists():
                path.unlink()
        wrapper = self.shared / f"{name}.cmd"
        wrapper.write_text(wrapper_script(command, log, done), encoding="ascii")
        task = f"DashboardPlus-{name}"
        run(["schtasks", "/Create", "/F", "/TN", task, "/SC", "ONCE", "/ST", "23:59", "/RU", USER,
             "/RP", self.state["password"], "/RL", "LIMITED", "/TR", f'"{wrapper}"'], quiet=True)
        run(["schtasks", "/Run", "/TN", task])
        return log, done

    def task_result(self, name: str) -> str:
        """What Task Scheduler says about a task, for a failure message."""
        return run(["schtasks", "/Query", "/TN", f"DashboardPlus-{name}", "/V", "/FO", "LIST"],
                   check=False, quiet=True).stdout

    def wait_done(self, name: str, seconds: float) -> int | None:
        """Wait for a task's wrapper to write its exit code; None if it did not finish in time."""
        done = self.shared / f"{name}.done"
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if done.exists():
                text = done.read_text(encoding="ascii", errors="replace").strip()
                if text:
                    return int(text) if text.lstrip("-").isdigit() else -999
            time.sleep(0.5)
        return None

    def log(self, name: str) -> str:
        path = self.shared / f"{name}.log"
        return path.read_text(encoding="utf-8", errors="replace") if path.exists() else "(no output)"

    def probe(self) -> list[str]:
        """As the clean account: no Python to be found, not an administrator, and the bundled Python works."""
        bundled = self.folder / "app" / "python" / "python.exe"
        command = (f"(echo account=%USERNAME% & where python & where py & "
                   f"python -c \"print(1)\" & call echo python_runs=%%errorlevel%% & "
                   f"py -c \"print(1)\" & call echo py_runs=%%errorlevel%% & "
                   f"copy /b C:\\Windows\\System32\\vcruntime140.dll nul & call echo vc_readable=%%errorlevel%% & "
                   f"whoami /groups | findstr /c:\"S-1-5-32-544\" & call echo admin_group=%%errorlevel%% & "
                   f"\"{bundled}\" -c \"import sys, dashboard; print('bundled=' + sys.executable)\" & "
                   f"call echo bundled_runs=%%errorlevel%%)")
        self.start_as_user("probe", command)
        if self.wait_done("probe", 120) is None:
            return ["the clean account could not run anything:\n" + self.task_result("probe")]
        out = self.log("probe")
        print(out)
        failures = []
        for marker, why in (("python_runs=0", "can run python"), ("py_runs=0", "can run the py launcher"),
                            ("vc_readable=0", "can read the computer's own C++ runtime"),
                            ("admin_group=0", "is an administrator")):
            if marker in out:
                failures.append(f"the clean account {why}")
        if "bundled_runs=0" not in out or f"bundled={bundled}".lower() not in out.lower():
            failures.append("the bundled Python did not run from the stick as the clean account")
        return failures

    def open_dashboard(self, name: str) -> tuple[dict | None, list[str]]:
        """Double-click Open Dashboard, as the clean account; wait for it to listen. Returns (run state, failures)."""
        self.start_as_user(name, f'call "{self.folder / "Open Dashboard.bat"}"')
        state_path = self.folder / "data" / "run" / "dashboard.json"
        started = time.monotonic()
        while time.monotonic() - started < START_WAIT:
            if state_path.exists():
                try:
                    state = json.loads(state_path.read_text(encoding="utf-8"))
                    print(f"  it was listening after {time.monotonic() - started:.1f} seconds")
                    owner = powershell(f"(Get-Process -Id {int(state['pid'])} -IncludeUserName).UserName",
                                       check=False, quiet=True)
                    print(f"  the program runs as: {owner}")
                    if not owner.lower().endswith("\\" + USER):
                        return state, [f"the program ran as {owner!r}, not as the clean account"]
                    return state, []
                except (OSError, ValueError):
                    pass  # still being written
            if (self.shared / f"{name}.done").exists():
                break
            time.sleep(0.5)
        return None, [f"Open Dashboard did not start as the clean account:\n{self.log(name)}\n"
                      + self.task_result(name)]

    def signed_in(self, state: dict) -> Browser:
        browser = Browser(f"http://127.0.0.1:{state['port']}")
        browser.open(f"/?key={state['session']}")
        return browser

    def wait_closed(self, name: str) -> list[str]:
        """After Save and exit: the window's program ended cleanly, said it is safe to unplug, left nothing open."""
        failures = []
        code = self.wait_done(name, 60)
        output = self.log(name)
        print(output)
        if code is None:
            failures.append("Open Dashboard was still running a minute after Save and exit")
        elif code != 0:
            failures.append(f"Open Dashboard ended with code {code}")
        if "Saved and closed. You can unplug the drive now." not in output:
            failures.append("the window never said it was safe to unplug")
        data = self.folder / "data"
        if (data / "run" / "dashboard.json").exists():
            failures.append("the run file was left on the stick")
        left = [p.name for p in data.glob("*") if p.name.endswith(("-journal", "-wal", "-shm"))]
        if left:
            failures.append(f"unfinished database files were left: {left}")
        failures += self.nothing_holds_the_stick()
        return failures

    def nothing_holds_the_stick(self) -> list[str]:
        """Renaming the folder fails while any program still has a file or folder on it open."""
        moved = self.folder.with_name(FOLDER + " check")
        for _ in range(20):
            try:
                self.folder.rename(moved)
                moved.rename(self.folder)
                return []
            except OSError:
                time.sleep(0.5)
        still = powershell(f"Get-Process -IncludeUserName | Where-Object UserName -like '*\\{USER}' | "
                           "ForEach-Object {{ $_.ProcessName + ' ' + $_.Path }}", check=False)
        return [f"something still holds the stick open after Save and exit; the clean account runs: {still}"]

    def unplug(self) -> None:
        """Detach the virtual disk, as pulling the stick out does."""
        diskpart([f'select vdisk file="{self.state["vhd"]}"', "detach vdisk"])
        if Path(f"{self.state['letter']}:\\").exists():
            raise RuntimeError("the stick's drive letter was still there after unplugging")

    def plug_in(self) -> None:
        """Attach the virtual disk again and give it a different drive letter, as another USB port might."""
        old = self.state["letter"]
        diskpart([f'select vdisk file="{self.state["vhd"]}"', "attach vdisk"])
        new = free_letter(avoid=old)
        powershell(
            "$deadline = (Get-Date).AddSeconds(60); "
            f"while (-not (Get-Volume -FileSystemLabel '{LABEL}' -ErrorAction SilentlyContinue)) "
            "{ if ((Get-Date) -gt $deadline) { throw 'the stick did not come back' }; Start-Sleep 1 }; "
            f"$p = Get-Volume -FileSystemLabel '{LABEL}' | Get-Partition; "
            "if ($p.DriveLetter) { $p | Remove-PartitionAccessPath -AccessPath ($p.DriveLetter + ':\\') }; "
            f"$p | Add-PartitionAccessPath -AccessPath '{new}:\\'")
        deadline = time.monotonic() + 30
        while not Path(f"{new}:\\{FOLDER}").exists():
            if time.monotonic() > deadline:
                raise RuntimeError(f"the stick did not appear as {new}:")
            time.sleep(0.5)
        self.state["letter"] = new
        self.save()
        print(f"  plugged in again as {new}: (it was {old}:)")


# --- The three stages, each a step in CI ----------------------------------------------------------------------

def prepare(clean: Clean, zip_dir: Path, filesystem: str) -> list[str]:
    zips = sorted(zip_dir.glob("Dashboard-Plus-*-windows.zip"))
    if len(zips) != 1:
        return [f"expected one built zip in {zip_dir}, found {len(zips)}"]
    clean.work.mkdir(parents=True, exist_ok=True)
    clean.make_account()
    clean.hide_python()
    clean.make_stick(filesystem)
    clean.unzip(zips[0])
    clean.save()
    print(f"Prepared: clean account {USER} (standard user), Python hidden, {filesystem} stick at "
          f"{clean.state['letter']}: holding {zips[0].name}")
    return []


def first_start(clean: Clean) -> list[str]:
    failures = clean.probe()
    if failures:
        return failures
    state, failures = clean.open_dashboard("open-1")
    if state is None:
        return failures
    browser = clean.signed_in(state)
    status, page, url = browser.open("/")
    if "Welcome to Dashboard Plus" not in page:
        failures.append(f"the first-run questions did not appear (got {status} at {url})")
    failures += set_up_household(browser)
    added, seconds = add_pantry(browser)
    failures += added
    print(f"  added {len(PANTRY)} items in {seconds:.1f} seconds of program time")
    failures += check_pantry(browser)
    failures += save_and_exit(browser)
    failures += clean.wait_closed("open-1")
    profile = Path("C:\\Users") / USER / "AppData" / "Local" / FOLDER
    written = sorted(str(p.relative_to(profile)) for p in profile.rglob("*")) if profile.exists() else []
    print(f"  written on the computer itself (the second backup copy): {written or 'nothing'}")
    return failures


def unplug_and_back(clean: Clean) -> list[str]:
    clean.unplug()
    print("  unplugged")
    time.sleep(3)
    clean.plug_in()
    state, failures = clean.open_dashboard("open-2")
    if state is None:
        return failures
    browser = clean.signed_in(state)
    status, page, url = browser.open("/")
    if status != 200 or "Welcome to Dashboard Plus" in page or url.rstrip("/").endswith("/setup"):
        failures.append(f"the household's answers were lost: home gave {status} at {url}")
    failures += check_pantry(browser)
    backups = list((clean.folder / "data" / "backups").glob("*"))
    if not backups:
        failures.append("no backup was found on the stick")
    # This time close with the other launcher, Save and exit Dashboard (its pause is answered with nothing).
    clean.start_as_user("close-2", f'call "{clean.folder / "Save and exit Dashboard.bat"}" < nul')
    if clean.wait_done("close-2", 60) is None:
        failures.append("Save and exit Dashboard did not finish")
    print(clean.log("close-2"))
    failures += clean.wait_closed("open-2")
    clean.unplug()
    return failures


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point; returns 1 if any check fails."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["prepare", "first-start", "unplug"])
    parser.add_argument("--work", required=True, help="a folder for the virtual disk and notes between stages")
    parser.add_argument("--zip-dir", default="dist", help="where build_portable.py put the zip (prepare only)")
    parser.add_argument("--filesystem", choices=["fat32", "exfat", "ntfs"], default="fat32")
    args = parser.parse_args(argv)
    if sys.platform != "win32":
        print("This check runs on Windows only (GitHub's Windows machines, as an administrator).")
        return 2
    clean = Clean(Path(args.work))
    try:
        if args.stage == "prepare":
            failures = prepare(clean, Path(args.zip_dir), args.filesystem)
        elif args.stage == "first-start":
            failures = first_start(clean)
        else:
            failures = unplug_and_back(clean)
    except (OSError, RuntimeError, ValueError) as error:
        failures = [f"{type(error).__name__}: {error}"]
    if failures:
        print(f"USB check ({args.stage}) FAILED:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print(f"USB check ({args.stage}) passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
