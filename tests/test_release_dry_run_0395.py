"""Tests for the dry run of the desktop 2.0 release (decision 0395): the three builds and the release workflow checked against the facts found by running the Linux package for real and reading the Windows and Mac scripts."""
import os
import re
import signal
import stat
import subprocess
import sys
import tarfile
import threading
import time
import tomllib
import unittest
import zipfile
from pathlib import Path, PurePosixPath
from unittest import mock

from support import ROOT, TempDirTestCase

import build_linux
import build_macos
import build_portable
from dashboard import server
from test_build_linux import pinned as linux_pinned
from test_build_macos import fake_python_archive
from test_build_macos import pinned as mac_pinned
from test_build_portable import fake_embeddable_zip

WORKFLOWS = ROOT / ".github" / "workflows"
RELEASE = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")
CI = (WORKFLOWS / "ci.yml").read_text(encoding="utf-8")
# Built from pieces, so that this file does not itself look like a personal path to the privacy check.
PERSONAL = re.compile("|".join([r"/ho" + r"me/", r"/Us" + r"ers/[A-Za-z]", r"C:\\Us" + r"ers", r"/tm" + r"p/claude", r"\.claude/work" + r"trees",
                                r"ghp_[A-Za-z0-9]{20}", r"github_pat_", r"BEGIN [A-Z ]*PRIVATE KEY", r"AKIA[0-9A-Z]{16}"]))
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
NOT_SHIPPED = ("tests", ".git", ".github", "workbench", "docs", "tools", "examples", "__pycache__", "config.toml",
               "PROJECT_MAP.md", "AGENTS.md", "CLAUDE.md", ".env", "dashboard.db")


def job(text: str, name: str) -> str:
    """The text of one job of a workflow file (two-space indented name, up to the next job)."""
    start = text.index(f"\n  {name}:\n")
    nxt = re.search(r"\n  [a-z]+:\n", text[start + 1:])
    return text[start:start + 1 + nxt.start()] if nxt else text[start:]


class BuiltFolders(TempDirTestCase):
    """The three builds with stand-ins for the Python downloads, the same way test_build_release_0386 makes them."""

    def setUp(self):
        super().setUp()
        python = fake_python_archive(self.tmp)
        embedded = fake_embeddable_zip(self.tmp)
        windows = dict(build_portable.load_config(), sha256=build_portable.sha256_of(embedded))
        self.windows_zip = build_portable.build(self.tmp / "w", embedded, skip_libraries=True, config=windows)
        self.mac_zip = build_macos.build(self.tmp / "m", python, "arm64", skip_libraries=True, config=mac_pinned(python))
        self.linux_tar = build_linux.build(self.tmp / "l", python, skip_libraries=True, config=linux_pinned(python))
        self.folders = {"Windows": self.tmp / "w" / "Dashboard Plus", "Mac": self.tmp / "m" / "Dashboard Plus",
                        "Linux": self.tmp / "l" / "Dashboard Plus"}

    def archive_names(self) -> dict[str, list[str]]:
        with zipfile.ZipFile(self.windows_zip) as w, zipfile.ZipFile(self.mac_zip) as m, tarfile.open(self.linux_tar) as t:
            return {"Windows": w.namelist(), "Mac": m.namelist(), "Linux": t.getnames()}


class WhatIsInsideTests(BuiltFolders):
    def test_no_tests_git_notes_data_or_secrets_are_inside_any_download(self):
        for system, names in self.archive_names().items():
            for name in names:
                parts = PurePosixPath(name).parts[1:]  # after the one top folder
                bad = [p for p in parts if p in NOT_SHIPPED or p.endswith((".db", ".sqlite", ".pem", ".key", ".log"))]
                self.assertEqual(bad, [], f"{system}: {name}")
                self.assertFalse(name.startswith(("/", "..")) or ".." in parts, f"{system}: {name}")
                self.assertTrue(name.startswith("Dashboard Plus"), f"{system}: {name} is outside the one folder")

    def test_no_text_in_the_program_or_read_mes_names_this_computer_or_a_person(self):
        found = []
        for system, folder in self.folders.items():
            for path in sorted(folder.rglob("*")):
                # The bundled Python is not ours (the stand-in here, the real one is scanned in the dry run).
                if not path.is_file() or "python" in path.relative_to(folder).parts:
                    continue
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                for line in text.splitlines():
                    if PERSONAL.search(line):
                        found.append(f"{system}: {path.name}: {line.strip()[:80]}")
                    for address in EMAIL.findall(line):
                        if not address.endswith(("@example.com", "@example.org")):
                            found.append(f"{system}: {path.name}: {address}")
        self.assertEqual(found, [])

    def test_the_archives_hold_no_names_or_ids_from_the_builder_and_every_name_is_safe_on_every_system(self):
        names = self.archive_names()
        for system, listed in names.items():
            lower = [n.lower() for n in listed]
            self.assertEqual(len(lower), len(set(lower)), f"{system}: two names differ only by capitals")
            for name in listed:
                self.assertFalse(re.search(r'[<>:"|?*\\\x00-\x1f]', name), f"{system}: {name}")
                self.assertFalse(re.search(r"(^|/)(con|prn|aux|nul|com\d|lpt\d)(\.|/|$)", name.lower()), name)
                self.assertFalse(re.search(r"[. ]$", name.rstrip("/")), f"{system}: {name} ends in a dot or space")
        with tarfile.open(self.linux_tar) as tar:
            self.assertEqual({(m.uid, m.gid, m.uname, m.gname) for m in tar.getmembers()}, {(0, 0, "", "")})

    def test_every_shipped_path_is_short_enough_for_windows_to_unpack_it_under_a_long_folder_name(self):
        # Windows stops at 260 characters in all. The longest path of the real 2.0 libraries was 91 characters (checked
        # against the real win_amd64 wheels); our own files get the same budget with room to spare.
        longest = max((str(p.relative_to(ROOT)) for part in ("src/dashboard", "modules")
                       for p in (ROOT / part).rglob("*") if p.is_file()), key=len)
        self.assertLessEqual(len("Dashboard Plus/app/" + longest), 110, longest)

    def test_the_shipped_files_name_a_folder_of_a_windows_safe_kind_even_with_capitals_changed(self):
        names = [p.relative_to(ROOT).as_posix().lower() for part in ("src/dashboard", "modules")
                 for p in (ROOT / part).rglob("*") if p.is_file()]
        self.assertEqual(len(names), len(set(names)), "two of our files differ only by capitals")


class WindowsFactsTests(BuiltFolders):
    def test_batch_files_have_windows_line_endings_plain_letters_and_quote_every_path(self):
        folder = self.folders["Windows"]
        for name in ("Open Dashboard.bat", "Save and exit Dashboard.bat", "READ ME FIRST.txt"):
            data = (folder / name).read_bytes()
            self.assertEqual(data.count(b"\r\n"), data.count(b"\n"), f"{name} has a bare line feed")
            self.assertTrue(all(b < 128 for b in data), f"{name} has a letter a batch file may misread")
        text = (folder / "Open Dashboard.bat").read_text(encoding="utf-8")
        self.assertIn('pushd "%~dp0"', text)  # also another drive, and a network folder, which cd cannot enter (decision 0400)
        self.assertIn('"%~dp0app\\python\\python.exe" -m dashboard --data "%~dp0data"', text)  # spaces and non-ASCII
        self.assertNotRegex(text, r"(?m)^\s*(python|start)\s")  # nothing found by searching the computer's PATH
        self.assertIn("if errorlevel 1 pause", text)  # a normal Save and exit closes the window; a failure keeps it

    def test_the_bundled_python_ignores_every_setting_and_folder_of_this_computer(self):
        folder = self.folders["Windows"]
        pth = (folder / "app" / "python" / "python312._pth").read_text(encoding="utf-8").splitlines()
        self.assertEqual(pth[:4], ["python312.zip", ".", "..\\lib", "..\\src"])
        self.assertFalse([line for line in pth if line.strip() == "import site"], "site must stay off")

    def test_the_windows_python_is_the_embeddable_64_bit_one_of_the_same_version_as_the_others(self):
        config = build_portable.load_config()
        self.assertRegex(config["url"], r"^https://www\.python\.org/ftp/python/3\.12\.\d+/python-3\.12\.\d+-embed-amd64\.zip$")
        self.assertIn(f"python-{config['version']}-embed-amd64", config["url"])
        self.assertRegex(config["sha256"], r"^[0-9a-f]{64}$")
        for other in (build_macos.load_config()["version"], build_linux.load_config()["version"]):
            self.assertEqual(other, config["version"])

    def test_the_read_me_inside_the_zip_gives_both_warnings_the_firewall_antivirus_and_how_to_uninstall(self):
        text = (self.folders["Windows"] / "READ ME FIRST.txt").read_text(encoding="utf-8")
        for words in ("Windows protected your", "Open File - Security Warning", "More info", "Run anyway", "Unblock",
                      "antivirus", "firewall", "Private networks", "Save and exit", "uninstall", "data",
                      "%LOCALAPPDATA%"):
            self.assertIn(words.lower(), text.lower(), words)
        self.assertNotIn("beta", text.lower())


class MacFactsTests(BuiltFolders):
    def test_the_app_is_runnable_after_unzipping_and_its_links_stay_links(self):
        with zipfile.ZipFile(self.mac_zip) as archive:
            info = {i.filename: i for i in archive.infolist()}
        launcher = info["Dashboard Plus/Dashboard Plus.app/Contents/MacOS/Dashboard Plus"]
        self.assertEqual(stat.S_IMODE(launcher.external_attr >> 16), 0o755)
        python = info["Dashboard Plus/Dashboard Plus.app/Contents/Resources/python/bin/python3"]
        self.assertTrue(stat.S_IMODE(python.external_attr >> 16) & 0o111, "Windows disks keep no runnable flag")

    def test_the_launcher_uses_the_shell_that_every_mac_has_and_only_the_apps_own_python(self):
        text = build_macos.LAUNCHER
        self.assertTrue(text.startswith("#!/bin/sh\n"))
        self.assertNotIn("\r", text)
        self.assertIn('"$PYTHON" -I -u -m dashboard', text)
        self.assertIn("/usr/bin/osascript", text)  # an absolute path: nothing on this Mac's PATH is trusted
        self.assertIn("Dashboard Plus is running", text)  # the sign the launcher waits for, said by server.py
        self.assertIn('print("Dashboard Plus is running.")', (ROOT / "src" / "dashboard" / "server.py").read_text(encoding="utf-8"))

    def test_the_app_says_what_macos_needs_to_know(self):
        plist = build_macos.info_plist("2.0.0")
        self.assertEqual(plist["LSMinimumSystemVersion"], "11.0")  # the first macOS for Apple silicon
        self.assertTrue(plist["LSUIElement"])
        self.assertRegex(plist["CFBundleShortVersionString"], r"^\d+(\.\d+)*$")  # digits and dots only
        self.assertIn("Sync now", plist["NSLocalNetworkUsageDescription"])
        self.assertEqual(build_macos.ARCHES, {"arm64": "Apple silicon"})

    def test_the_wheels_are_asked_for_the_same_minimum_macos_as_the_app(self):
        with mock.patch("build_macos.subprocess.run") as run:
            build_macos.install_libraries(self.tmp / "lib", ROOT / "requirements.lock", "3.12.10", "arm64")
        command = run.call_args[0][0]
        self.assertEqual(command[command.index("--platform") + 1], "macosx_11_0_arm64")
        self.assertIn("--only-binary=:all:", command)
        self.assertIn("--require-hashes", command)

    def test_the_read_me_inside_the_app_folder_gives_the_warning_in_both_macos_wordings_and_how_to_uninstall(self):
        text = (self.folders["Mac"] / "READ ME FIRST.txt").read_text(encoding="utf-8")
        for words in ("could not verify", "Done", "Move to Trash", "Move to Bin", "Privacy & Security", "Open Anyway",
                      "Application Support", "Save and exit", "uninstall", "not signed"):
            self.assertIn(words, text if words != "uninstall" else text.lower(), words)

    def test_an_intel_mac_is_refused_with_the_reason(self):
        with self.assertRaises(build_portable.BuildError) as caught:
            build_macos.build(self.tmp / "intel", arch="x86_64")
        self.assertIn("Intel", str(caught.exception))


class LinuxFactsTests(BuiltFolders):
    def test_the_launchers_are_plain_shell_with_unix_line_endings_and_pass_the_shell_syntax_check(self):
        for name, text in build_linux.LAUNCHERS:
            self.assertTrue(text.startswith("#!/bin/sh\n"), name)
            self.assertNotIn("\r", text, name)
            path = self.folders["Linux"] / name
            self.assertTrue(os.access(path, os.X_OK) or os.name == "nt", name)
            if os.name != "nt":
                done = subprocess.run(["sh", "-n", str(path)], capture_output=True, text=True)
                self.assertEqual(done.returncode, 0, done.stderr)

    def test_a_folder_name_with_spaces_and_non_english_letters_is_kept_whole_by_every_launcher(self):
        self.assertIn('HERE="$(cd "$(dirname "$0")" && pwd)"', build_linux.OPEN_SH)
        self.assertIn('exec "$HERE/app/python/bin/python3" -I -m dashboard --data "$HERE/data" "$@"', build_linux.OPEN_SH)
        self.assertIn('--data "$HERE/data" --close', build_linux.CLOSE_SH)

    def test_the_menu_entry_is_written_for_a_folder_with_spaces_and_non_english_letters(self):
        if os.name == "nt":
            self.skipTest("the menu scripts are for Linux")
        folder = self.tmp / "Fam ílía Ünï 家" / "Dashboard Plus"
        folder.mkdir(parents=True)
        script = folder / "add-to-menu.sh"
        script.write_text(build_linux.ADD_MENU_SH, encoding="utf-8")
        data_home = self.tmp / "share"
        done = subprocess.run(["sh", str(script)], capture_output=True, text=True, env=dict(os.environ, XDG_DATA_HOME=str(data_home)))
        self.assertEqual(done.returncode, 0, done.stderr)
        entry = (data_home / "applications" / "dashboard-plus.desktop").read_text(encoding="utf-8")
        self.assertIn(f'Exec="{folder}/open-dashboard.sh"', entry)
        self.assertIn(f"Path={folder}", entry)
        self.assertIn(f'Exec="{folder}/save-and-exit.sh"', entry)

    def test_the_bundled_pythons_debugging_notes_are_cut_out_of_its_shared_library_only(self):
        python = self.tmp / "python"
        (python / "lib").mkdir(parents=True)
        real = python / "lib" / "libpython3.12.so.1.0"
        real.write_bytes(b"stand-in")
        (python / "lib" / "libpython3.12.so").symlink_to(real.name) if os.name != "nt" else None
        with mock.patch("build_linux.shutil.which", return_value="/usr/bin/strip"), \
                mock.patch("build_linux.subprocess.run", return_value=mock.Mock(returncode=0)) as run:
            done = build_linux.strip_debug_info(python)
        self.assertEqual(done, [real])
        self.assertEqual(run.call_args_list[0][0][0], ["/usr/bin/strip", "--strip-debug", str(real)])
        self.assertEqual(run.call_count, 1, "a link is not stripped twice")

    def test_without_a_strip_program_the_build_goes_on_and_says_so(self):
        python = self.tmp / "python"
        (python / "lib").mkdir(parents=True)
        (python / "lib" / "libpython3.12.so.1.0").write_bytes(b"stand-in")
        with mock.patch("build_linux.shutil.which", return_value=None), mock.patch("builtins.print") as said:
            self.assertEqual(build_linux.strip_debug_info(python), [])
        self.assertIn("no strip program", said.call_args[0][0])
        self.assertEqual(build_linux.strip_debug_info(self.tmp / "nothing"), [])

    def test_the_wheels_are_asked_for_the_oldest_linux_the_bundled_python_runs_on(self):
        self.assertEqual(build_linux.PLATFORM, "manylinux2014_x86_64")
        text = (ROOT / "tools" / "linux.toml").read_text(encoding="utf-8")
        self.assertIn("x86_64-unknown-linux-gnu-install_only", text)

    def test_the_read_me_inside_the_tar_says_how_to_uninstall_and_what_it_is_not_for(self):
        text = (self.folders["Linux"] / "READ ME FIRST.txt").read_text(encoding="utf-8")
        for words in ("uninstall", "remove-from-menu.sh", "Save and exit", "x86_64", "ARM"):
            self.assertIn(words, text if words != "uninstall" else text.lower(), words)


class WorkflowFactsTests(unittest.TestCase):
    def test_a_release_builds_each_download_on_its_own_system_and_the_mac_is_apple_silicon(self):
        for name, runner in (("windows", "windows-latest"), ("macos", "macos-latest"), ("linux", "ubuntu-latest")):
            self.assertIn(f"runs-on: {runner}", job(RELEASE, name), name)
        # macos-latest is Apple silicon; the app is arm64 only (decision 0386), so a runner pinned to Intel would fail.
        self.assertNotRegex(RELEASE, r"macos-\d+-?(large|intel)|macos-13")
        self.assertIn("build_macos.py --out dist", job(RELEASE, "macos"))

    def test_the_windows_release_build_refuses_to_run_without_a_pinned_checksum(self):
        self.assertIn("build_portable.py --out dist --release", job(RELEASE, "windows"))

    def test_every_build_is_started_and_closed_as_a_person_would_before_it_is_kept(self):
        for name in ("windows", "macos", "linux"):
            text = job(RELEASE, name)
            self.assertIn("smoke_test_portable.py", text, name)
            self.assertLess(text.index("smoke_test_portable.py"), text.index("upload-artifact"), name)
        self.assertIn("tar -xzf dist/*.tar.gz -C unpacked", job(RELEASE, "linux"))  # the tar is unpacked first

    def test_publishing_needs_all_three_builds_and_only_that_step_may_write(self):
        draft = job(RELEASE, "draft")
        self.assertIn("needs: [version, windows, macos, linux]", draft)
        self.assertIn("contents: write", draft)
        self.assertEqual(RELEASE.count("contents: write"), 1)
        self.assertIn("permissions:\n  contents: read", RELEASE)
        self.assertIn("--verify-tag", draft)
        self.assertIn("sha256sum -- * > SHA256SUMS.txt", draft)

    def test_nothing_in_any_workflow_uses_a_secret_signs_or_publishes_by_itself(self):
        for path in WORKFLOWS.glob("*.yml"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("secrets.", text, path.name)  # unsigned, no keys (decision 0386)
            self.assertNotIn("pull_request_target", text, path.name)
        self.assertNotIn("--latest", RELEASE)
        self.assertIn("gh release create", RELEASE)
        self.assertIn("--draft", RELEASE)  # a push only ever makes a draft

    def test_the_release_starts_only_from_a_version_tag_or_a_release_user_1_publishes(self):
        head = RELEASE[:RELEASE.index("permissions:")]
        self.assertIn('tags: ["v*"]', head)
        self.assertIn("types: [published]", head)

    def test_every_workflow_asks_for_the_same_python_as_the_bundled_one(self):
        minor = ".".join(build_portable.load_config()["version"].split(".")[:2])
        for path in WORKFLOWS.glob("*.yml"):
            for version in re.findall(r'python-version: "([^"]+)"', path.read_text(encoding="utf-8")):
                self.assertEqual(version, minor, path.name)

    def test_the_other_workflows_still_build_every_download_on_every_change(self):
        for name, runner in (("portable", "windows-latest"), ("macos", "macos-latest"), ("linux", "ubuntu-latest")):
            self.assertIn(f"runs-on: {runner}", job(CI, name), name)
            self.assertIn("smoke_test_portable.py", job(CI, name), name)


class PinsTests(unittest.TestCase):
    def test_the_python_pin_matches_the_wheels_asked_for_and_the_programs_minimum(self):
        for toml in ("portable.toml", "linux.toml", "macos.toml"):
            python = tomllib.loads((ROOT / "tools" / toml).read_text(encoding="utf-8"))["python"]
            self.assertRegex(python["version"], r"^3\.12\.\d+$", toml)
        minimum = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["requires-python"]
        self.assertEqual(minimum, ">=3.11")  # the bundled 3.12 satisfies it; CI tests 3.12
        for script in ("build_portable.py", "build_linux.py", "build_macos.py"):
            text = (ROOT / "tools" / script).read_text(encoding="utf-8")
            self.assertIn('"--only-binary=:all:"', text, script)  # never builds a library from source on a household's behalf
            self.assertIn('"--require-hashes"', text, script)
        self.assertIn('"win_amd64"', (ROOT / "tools" / "build_portable.py").read_text(encoding="utf-8"))

    def test_every_pinned_library_has_checksums_and_the_lock_matches_the_list(self):
        lock = (ROOT / "requirements.lock").read_text(encoding="utf-8")
        pins = [line.strip() for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
                if re.match(r"^[A-Za-z]", line)]
        self.assertIn("cryptography==51.0.1", pins)  # has files for Windows, Apple silicon and Linux (checked for real)
        for pin in pins:
            block = lock[lock.index(pin):]
            block = block[:block.index("\n\n")] if "\n\n" in block else block
            self.assertIn("--hash=sha256:", block, pin)

    def test_the_download_names_in_the_notes_the_readme_and_the_builders_agree(self):
        version = build_portable.program_version()
        names = (f"Dashboard-Plus-{version}-windows.zip", f"Dashboard-Plus-{version}-macos-arm64-unsigned.zip",
                 f"Dashboard-Plus-{version}-linux-x86_64.tar.gz")
        for doc in (ROOT / "README.md", ROOT / "docs" / "releases" / f"v{version}.md"):
            text = doc.read_text(encoding="utf-8")
            for name in names:
                self.assertIn(name, text, f"{doc.name}: {name}")


class StoppingTests(TempDirTestCase):
    @unittest.skipIf(os.name == "nt", "a terminal's close and a system's stop are signals only on Linux and Mac")
    def test_a_stop_from_the_system_or_a_closed_terminal_is_a_save_and_exit(self):
        for number in (signal.SIGTERM, signal.SIGHUP):
            data = self.tmp / f"data-{number.name}"
            env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), HOME=str(self.tmp / "home"), PYTHONIOENCODING="utf-8")
            process = subprocess.Popen([sys.executable, "-m", "dashboard", "--data", str(data), "--no-browser"], env=env,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
            try:
                deadline = time.monotonic() + 90
                while not (data / "run" / "dashboard.json").exists():
                    if process.poll() is not None:
                        self.fail(f"it stopped by itself: {process.communicate()[0]}")
                    self.assertLess(time.monotonic(), deadline, "it did not start")
                    time.sleep(0.1)
                process.send_signal(number)
                output = process.communicate(timeout=60)[0]
            finally:
                if process.poll() is None:
                    process.kill()
                    process.communicate()
            self.assertEqual(process.returncode, 0, output)
            self.assertIn("Saved and closed", output)
            self.assertFalse((data / "run" / "dashboard.json").exists(), "the run file was left behind")
            self.assertTrue(list((data / "backups").glob("close-*.db")), "no closing backup was made")

    def test_signal_handlers_are_only_taken_over_by_the_main_thread_and_given_back(self):
        results = []
        thread = threading.Thread(target=lambda: results.append(server._close_on_signals(lambda: None)))
        thread.start()
        thread.join(10)
        self.assertEqual(len(results), 1)
        results[0]()  # a no-op, and must not fail
        before = signal.getsignal(signal.SIGTERM)
        restore = server._close_on_signals(lambda: None)
        try:
            self.assertNotEqual(signal.getsignal(signal.SIGTERM), before)
        finally:
            restore()
        self.assertEqual(signal.getsignal(signal.SIGTERM), before)


class GuidesTests(unittest.TestCase):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    def guide(self, start: str, end: str) -> str:
        return self.readme[self.readme.index(start):self.readme.index(end)]

    def test_each_guide_says_how_to_check_the_download_update_get_records_back_and_uninstall(self):
        windows = self.guide("## Using it on Windows", "## On a Mac")
        mac = self.guide("## On a Mac", "## On Linux")
        linux = self.guide("## On Linux", "## About the project")
        for system, text, words in (
                ("Windows", windows, ("Get-FileHash", "Run anyway", "Open File - Security Warning", "antivirus", "Private networks",
                                      "Unblock", "Uninstalling", "Restore from a backup", "data` folder")),
                ("Mac", mac, ("shasum -a 256", "Open Anyway", "Move to Trash", "To update", "To uninstall", "Application Support")),
                ("Linux", linux, ("sha256sum", "tar -xzf", "To update", "To uninstall", "Restore from a backup", "data"))):
            for word in words:
                self.assertIn(word, " ".join(text.split()), f"{system}: {word}")

    def test_the_top_of_the_readme_has_one_line_per_system_and_says_to_expect_a_warning(self):
        top = self.guide("## How to install it", "## Our promise")
        for word in ("Windows 10 or 11", "Apple silicon", "Linux, 64-bit", "will warn you", "no installer", "Save and exit"):
            self.assertIn(word, top, word)
        slugs = {re.sub(r"[^a-z0-9 -]", "", line.lstrip("# ").lower()).replace(" ", "-")
                 for line in self.readme.splitlines() if line.startswith("#")}
        for anchor in re.findall(r"\]\(#([a-z0-9-]+)\)", top):
            self.assertIn(anchor, slugs, f"the link #{anchor} goes nowhere")

    def test_the_checklist_says_what_was_checked_how_and_what_only_a_real_computer_can_confirm(self):
        text = (ROOT / "docs" / "RELEASE_2_0_CHECKLIST.md").read_text(encoding="utf-8")
        for words in ("Checked by a machine", "0395", "test_release_dry_run_0395", "Only a real", "- [ ]"):
            self.assertIn(words, text, words)
        for target in re.findall(r"`(tests/[A-Za-z0-9_./-]+|tools/[A-Za-z0-9_./-]+)`", text):
            self.assertTrue((ROOT / target).exists(), f"the checklist names {target}, which is not here")


if __name__ == "__main__":
    unittest.main()
