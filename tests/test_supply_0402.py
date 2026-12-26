"""Tests for decision 0402: the lock, requirements and pyproject name the same libraries, every import is pinned or standard, every bundled library's licence ships in a notices file in all three packages, and the packages hold nothing private (no network needed)."""
import ast
import re
import shutil
import sys
import tempfile
import tomllib
import unittest
from importlib import metadata
from pathlib import Path

from support import ROOT

sys.path.insert(0, str(ROOT / "tools"))
import build_linux  # noqa: E402
import build_macos  # noqa: E402
import build_portable  # noqa: E402
import check_privacy  # noqa: E402
import notices  # noqa: E402
import smoke_test_portable  # noqa: E402
from test_build_linux import pinned as linux_config  # noqa: E402
from test_build_macos import fake_python_archive, pinned as mac_config  # noqa: E402
from test_build_portable import fake_embeddable_zip  # noqa: E402

# What each pinned library is called when imported; "_cffi_backend" is the module cffi installs beside its package.
IMPORT_NAMES = {"flask": ["flask"], "werkzeug": ["werkzeug"], "jinja2": ["jinja2"], "markupsafe": ["markupsafe"],
                "itsdangerous": ["itsdangerous"], "click": ["click"], "blinker": ["blinker"], "colorama": ["colorama"],
                "waitress": ["waitress"], "tzdata": ["tzdata"], "cryptography": ["cryptography"],
                "cffi": ["cffi", "_cffi_backend"], "pycparser": ["pycparser"]}
# Licences that can be shipped inside a downloadable AGPL program; nothing else may appear in the installed metadata.
SHIPPABLE = ("MIT", "BSD", "Apache", "ZPL", "PSF", "ISC", "0BSD", "Zope")
FIRST_PARTY = {"dashboard"} | {p.stem for p in (ROOT / "tools").glob("*.py")}


def normal(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def requirement_pins() -> dict[str, str]:
    pins = {}
    for raw in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line:
            name, version = line.split("==")
            pins[normal(name)] = version
    return pins


def lock_pins() -> dict[str, tuple[str, list[str]]]:
    text = (ROOT / "requirements.lock").read_text(encoding="utf-8").replace("\\\n", " ")
    pins = {}
    for line in text.splitlines():
        match = re.match(r"^([A-Za-z0-9_.-]+)==(\S+)((?:\s+--hash=sha256:[0-9a-f]{64})*)\s*$", line)
        if match:
            pins[normal(match.group(1))] = (match.group(2), re.findall(r"sha256:([0-9a-f]{64})", match.group(3)))
        else:
            assert line.startswith("#") or not line.strip(), f"an unexpected line in requirements.lock: {line[:60]}"
    return pins


class TheSameLibrariesEverywhere(unittest.TestCase):
    def test_requirements_lock_and_pyproject_agree_on_every_name_and_version(self):
        wanted = requirement_pins()
        lock = lock_pins()
        self.assertEqual({n: v for n, (v, _) in lock.items()}, wanted)
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
        self.assertEqual({normal(d.split("==")[0]): d.split("==")[1] for d in project}, wanted)
        self.assertTrue(all("==" in d for d in project), "every library in pyproject is pinned exactly")

    def test_every_locked_library_has_checksums_and_nothing_comes_from_elsewhere(self):
        for name, (_, hashes) in lock_pins().items():
            self.assertGreaterEqual(len(hashes), 1, f"{name} has no checksum")
        text = (ROOT / "requirements.lock").read_text(encoding="utf-8")
        for forbidden in ("--index-url", "--extra-index-url", "--find-links", "http://", "https://", "git+"):
            self.assertNotIn(forbidden, text)

    def test_the_three_builds_install_only_the_lock_with_checksums_and_ready_made_files(self):
        for script, platform in (("build_portable.py", "win_amd64"), ("build_macos.py", "macosx_"),
                                 ("build_linux.py", "manylinux2014_x86_64")):
            source = (ROOT / "tools" / script).read_text(encoding="utf-8")
            for needed in ('"--require-hashes"', '"--only-binary=:all:"', '"--no-deps"', 'requirements.lock', platform,
                           '"--python-version", major_minor'):
                self.assertIn(needed, source, f"{script} should use {needed}")
            self.assertNotRegex(source, r"(?i)\b(flask|werkzeug|cryptography|waitress)==", f"{script} names a pin of its own")
        self.assertIn("arm64", build_macos.ARCHES)
        self.assertEqual(build_macos.ARCHES.keys(), {"arm64"}, "no Intel Mac app (decision 0386)")

    def test_all_three_builds_and_the_smoke_test_use_one_python_version(self):
        versions = {tomllib.loads((ROOT / "tools" / name).read_text(encoding="utf-8"))["python"]["version"]
                    for name in ("portable.toml", "macos.toml", "linux.toml")}
        self.assertEqual(len(versions), 1, versions)
        minimum = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["requires-python"]
        self.assertTrue(minimum.startswith(">=3.11"))
        self.assertTrue(next(iter(versions)).startswith("3.12."), "the lock's wheels were checked for Python 3.12")

    def test_the_smoke_test_loads_every_pinned_library(self):
        loaded = set(re.search(r"for name in \((.*?)\):", smoke_test_portable.PARTS_CHECK, re.S).group(1)
                     .replace('"', "").replace(" ", "").split(","))
        missing = [n for n in requirement_pins() if not set(IMPORT_NAMES[n]) & loaded
                   and n not in ("markupsafe", "itsdangerous", "click", "blinker", "colorama", "werkzeug")]  # flask loads these
        self.assertEqual(missing, [])


class NothingUnpinnedIsImported(unittest.TestCase):
    def test_every_import_in_src_and_tools_is_standard_first_party_or_pinned(self):
        allowed = set(sys.stdlib_module_names) | FIRST_PARTY | {m for names in IMPORT_NAMES.values() for m in names}
        stray = {}
        for base in ("src", "tools"):
            for path in sorted((ROOT / base).rglob("*.py")):
                tree = ast.parse(path.read_text(encoding="utf-8"))
                for node in ast.walk(tree):
                    found = []
                    if isinstance(node, ast.Import):
                        found = [a.name.split(".")[0] for a in node.names]
                    elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                        found = [node.module.split(".")[0]]
                    elif (isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", ""))
                          in ("import_module", "__import__", "find_spec") and node.args
                          and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                        found = [node.args[0].value.split(".")[0]]  # imports by name, such as optional ones
                    for name in found:
                        if name not in allowed:
                            stray.setdefault(name, []).append(f"{path.relative_to(ROOT).as_posix()}:{node.lineno}")
        self.assertEqual(stray, {}, "an import that is not pinned in requirements.txt and not in the standard library")


class Licences(unittest.TestCase):
    def test_the_project_licence_is_recorded_as_it_stands(self):
        self.assertTrue((ROOT / "LICENSE").read_text(encoding="utf-8").startswith("GNU AFFERO GENERAL PUBLIC LICENSE"))
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        self.assertEqual(project["license"]["text"], "AGPL-3.0-or-later")

    def test_each_installed_library_is_under_a_licence_that_can_ship_in_a_download(self):
        installed = {}
        for name in requirement_pins():
            try:
                installed[name] = metadata.distribution(name)
            except metadata.PackageNotFoundError:
                continue
        if not installed:
            self.skipTest("the pinned libraries are not installed here")
        for name, dist in installed.items():
            licence = notices.licence_name(dist.read_text("METADATA") or "")
            self.assertTrue(any(word in licence for word in SHIPPABLE), f"{name}: {licence}")
            self.assertFalse(re.search(r"\bL?GPL\b|AGPL|SSPL|Commons Clause", licence), f"{name}: {licence}")

    def test_notices_hold_each_library_with_its_licence_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib = Path(tmp) / "lib"
            for name, extra in (("demo-1.0.dist-info", "License-Expression: MIT\n"),
                                ("other-2.0.dist-info", "License: Copyright 2010 Someone\n    Redistribution and use...\n")):
                info = lib / name
                (info / "licenses").mkdir(parents=True)
                (info / "METADATA").write_text(f"Name: {name.split('-')[0]}\nVersion: {name.split('-')[1][:3]}\n{extra}"
                                               "Classifier: License :: OSI Approved :: BSD License\n\nbody", encoding="utf-8")
                (info / "licenses" / "LICENSE.txt").write_text(f"THE TEXT OF {name}", encoding="utf-8")
            python = Path(tmp) / "python"
            python.mkdir()
            (python / "LICENSE.txt").write_text("PSF TEXT", encoding="utf-8")
            text = notices.notices_text(lib, python, "3.12.10")
        self.assertIn("--- demo 1.0: MIT", text)
        self.assertIn("--- other 2.0: BSD License", text, "a licence pasted into the header is not used as the name")
        self.assertIn("THE TEXT OF demo-1.0.dist-info", text)
        self.assertIn("PSF TEXT", text)
        self.assertIn("GNU Affero General Public License", text)
        self.assertIn("OpenSSL", text)


class EveryPackageCarriesNoticesAndNothingPrivate(unittest.TestCase):
    def assert_clean_and_noticed(self, folder: Path, expect_lines: str):
        found = notices.FILE_NAME
        self.assertTrue((folder / found).is_file(), f"{found} is missing from {folder.name}")
        text = (folder / found).read_bytes().decode("utf-8")
        self.assertIn("Dashboard Plus: third-party notices", text)
        self.assertIn(expect_lines, text)
        self.assertEqual(check_privacy.scan_package(folder, [str(ROOT)]), [])

    def test_the_windows_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            fake = fake_embeddable_zip(tmp)
            config = dict(build_portable.load_config(), sha256=build_portable.sha256_of(fake))
            build_portable.build(tmp / "out", fake, skip_libraries=True, require_pinned=True, config=config)
            folder = tmp / "out" / build_portable.FOLDER_NAME
            self.assert_clean_and_noticed(folder, "PYTHON 3.12.10")
            self.assertIn(b"\r\n", (folder / notices.FILE_NAME).read_bytes(), "Windows line endings")

    def test_the_mac_app(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            fake = fake_python_archive(tmp)
            build_macos.build(tmp / "out", fake, "arm64", skip_libraries=True, config=mac_config(fake))
            folder = tmp / "out" / build_macos.FOLDER_NAME
            self.assert_clean_and_noticed(folder, "PYTHON 3.12.10")
            self.assertTrue((folder / build_macos.APP_NAME / "Contents" / "Resources" / notices.FILE_NAME).is_file(),
                            "the notices also travel inside the app, if it is copied out of the folder")

    def test_the_linux_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            fake = fake_python_archive(tmp)
            build_linux.build(tmp / "out", fake, skip_libraries=True, config=linux_config(fake))
            self.assert_clean_and_noticed(tmp / "out" / build_linux.FOLDER_NAME, "PYTHON 3.12.10")


class ThePackageScan(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def put(self, name: str, data: bytes = b"hello"):
        path = self.tmp / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def test_a_database_a_key_a_personal_path_and_a_builder_folder_are_found(self):
        home = "/ho" + "me/avery/work"
        self.put("app/src/dashboard/x.py", f'PATH = "{home}"\n'.encode())
        self.put("app/modules/m/dashboard.db", b"SQLite format 3\0" + b"x" * 40)
        self.put("app/lib/pkg/data.pem", b"-")
        self.put("app/lib/pkg/mod.so", b"built in /srv/builder/checkout\0")
        reasons = " | ".join(str(f) for f in check_privacy.scan_package(self.tmp, ["/srv/builder"]))
        for expected in ("x.py:1: personal path", "dashboard.db", "data.pem", "mod.so: a folder of the computer"):
            self.assertIn(expected, reasons)

    def test_what_libraries_and_python_may_hold_is_not_a_false_alarm(self):
        self.put("app/lib/pkg/docs.py", b'# C:\\Users\\name\\x and /Us' + b'ers/name/y\n')
        self.put("app/python/lib/python3.12/ntpath.py", b'"C:/Users/someone"\n')
        self.put("Contents/Resources/lib/pkg/data/sample.txt", b"fine")
        self.put("READ ME FIRST.txt", b"Write to the Issues page.\n")
        self.assertEqual(check_privacy.scan_package(self.tmp, []), [])

    def test_third_party_means_the_lib_and_python_folders_only(self):
        self.assertTrue(check_privacy.is_third_party("app/lib/flask/app.py"))
        self.assertTrue(check_privacy.is_third_party("Dashboard Plus.app/Contents/Resources/python/bin/python3"))
        self.assertFalse(check_privacy.is_third_party("app/src/dashboard/lib/x.py"))
        self.assertFalse(check_privacy.is_third_party("app/modules/python/module.toml"))
        self.assertFalse(check_privacy.is_third_party("LICENSE.txt"))


class WindowsDeviceNamesAreTurnedAwayFromStaticFiles(unittest.TestCase):
    """Werkzeug 3.1.3 (pinned) lets /static/NUL or /static/CON.txt open a Windows device that never finishes reading."""

    def setUp(self):
        from dashboard.core import db, settings, startup
        from dashboard.web.app import create_app
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        shutil.copytree(ROOT / "modules" / "people", self.tmp / "modules" / "people")
        report = startup.prepare(self.tmp / "data", self.tmp / "modules")
        conn = db.connect(self.tmp / "data" / "dashboard.db")
        settings.put(conn, "setup.done", True)
        conn.close()
        app = create_app("t", lambda: None, report, data_dir=self.tmp / "data", session_key="k")
        app.config["PORT"] = 5402
        self.base = "http://127.0.0.1:5402"
        self.client = app.test_client()

    def test_device_names_in_any_dress_are_refused_and_real_files_are_served(self):
        from dashboard.web.app import names_a_windows_device
        for bad in ("/static/NUL", "/static/nul", "/static/CON.txt", "/static/CON.txt.html", "/static/sub/AUX", "/static/COM1",
                    "/static/lpt9.js", "/static/NUL:", "/static/NUL%20", "/static/x/NUL./", "/static/CONOUT$", "/static/COM\u00b9"):
            self.assertTrue(names_a_windows_device(bad.replace("%20", " ")), bad)
            self.assertEqual(self.client.get(bad, base_url=self.base).status_code, 404, bad)
        for good in ("/static/common.js", "/static/auxiliary.js", "/static/console.js", "/static/commons/x.js", "/static/com.js2"):
            self.assertFalse(names_a_windows_device(good), good)
        self.assertEqual(self.client.get("/static/common.js", base_url=self.base).status_code, 200)


if __name__ == "__main__":
    unittest.main()
