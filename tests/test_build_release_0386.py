"""Tests for getting 2.0 ready (decision 0386): the built folders hold every file and start fresh and on older records, updates from three earlier steps, going back to an older version, starting twice, a blocked browser or folder, and the release tag and notes."""
import http.server
import io
import os
import re
import shutil
import subprocess
import sys
import threading
import unittest
from contextlib import closing, redirect_stdout
from datetime import date
from pathlib import Path, PurePosixPath
from unittest import mock

from support import ROOT, TempDirTestCase

import build_linux
import build_macos
import build_portable
import smoke_test_portable as smoke
from dashboard import launching, server
from dashboard.core import db, integrity, migrations, modules, records, startup
from dashboard.errors import PlainError
from dashboard.web.app import create_app
from test_build_linux import pinned as linux_pinned
from test_build_macos import fake_python_archive
from test_build_macos import pinned as mac_pinned
from test_build_portable import fake_embeddable_zip

OLDER = {"core-13-taylor.sql": 13, "core-19-taylor.sql": 19, "beta-0.1.0-garcia.sql": 31}
# Files the work since 0.1.0 added; each build must carry them.
NEW_FILES = ("src/dashboard/web/static/list-sort.js", "src/dashboard/web/static/received-ticks.js",
             "src/dashboard/web/templates/_style.css", "src/dashboard/web/templates/shared_with_me.html",
             "src/dashboard/web/templates/setup_sync.html", "src/dashboard/web/templates/unlock.html",
             "src/dashboard/web/templates/help/detail-levels.html", "src/dashboard/web/openapi-v1.json",
             "src/dashboard/core/tls.py", "src/dashboard/core/encryption.py", "src/dashboard/core/sync_link.py",
             "src/dashboard/core/migrations/0032_owners_groups.sql",
             "src/dashboard/core/migrations/0036_conversions_and_offers.sql", "src/dashboard/packs/australia.toml")


class BuildTests(TempDirTestCase):
    def builds(self) -> dict:
        python = fake_python_archive(self.tmp)
        embedded = fake_embeddable_zip(self.tmp)
        windows = dict(build_portable.load_config(), sha256=build_portable.sha256_of(embedded))
        build_portable.build(self.tmp / "w", embedded, skip_libraries=True, config=windows)
        build_macos.build(self.tmp / "m", python, "arm64", skip_libraries=True, config=mac_pinned(python))
        build_linux.build(self.tmp / "l", python, skip_libraries=True, config=linux_pinned(python))
        return {"Windows": self.tmp / "w" / "Dashboard Plus", "Linux": self.tmp / "l" / "Dashboard Plus",
                "Mac": self.tmp / "m" / "Dashboard Plus" / "Dashboard Plus.app"}

    def test_every_program_file_is_in_every_build_and_it_starts_fresh_and_on_older_records(self):
        found = self.builds()
        for system, folder in found.items():
            with self.subTest(system=system):
                self.assertEqual(smoke.missing_files(folder, libraries=False), [])
                for name in NEW_FILES:
                    self.assertTrue((smoke.program_folder(folder) / name).is_file(), name)
        app = smoke.program_folder(found["Linux"])
        paths = [str(app / "src")] + [p for p in sys.path if p and not Path(p).resolve().is_relative_to(ROOT)]
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(paths), HOME=str(self.tmp), LOCALAPPDATA=str(self.tmp))
        python = [sys.executable]
        for older in (False, True):
            with self.subTest(older=older), redirect_stdout(io.StringIO()):
                self.assertEqual(smoke.run_once(python + ["-m", "dashboard"], python, older, env), [])
        (app / NEW_FILES[0]).unlink()
        (app / NEW_FILES[1]).write_text("changed", encoding="utf-8")
        said = smoke.missing_files(found["Linux"], libraries=False)
        self.assertEqual(said, [f"{NEW_FILES[0]} is missing from the build",
                                f"{NEW_FILES[1]} in the build is not the one in this repository"])
        self.assertIn("the library cryptography==51.0.1 is missing from the build", smoke.missing_files(found["Linux"]))

    def test_no_intel_mac_app_and_the_reason_is_said(self):
        with self.assertRaises(build_portable.BuildError) as caught:
            build_macos.build(self.tmp, arch="x86_64", skip_libraries=True)
        self.assertIn("no Dashboard Plus app for Intel Macs", str(caught.exception))
        self.assertIn("Processor says Intel", build_macos.README_TXT)

    def test_opening_it_inside_the_zip_says_to_extract_first(self):
        text = build_portable.OPEN_BAT
        self.assertLess(text.index("if not exist"), text.index("-m dashboard"))
        self.assertIn("choose Extract All", text)

    @unittest.skipIf(os.name == "nt" or not shutil.which("sh"), "the Linux launcher runs on Linux")
    def test_a_failed_start_from_the_linux_menu_shows_a_window(self):
        folder = self.tmp / "Dashboard Plus"
        python = folder / "app" / "python" / "bin" / "python3"
        python.parent.mkdir(parents=True)
        python.write_text("#!/bin/sh\necho 'The disk is full.'\nexit 1\n", encoding="utf-8")
        tools = self.tmp / "tools"
        tools.mkdir()
        shown = self.tmp / "shown.txt"
        (tools / "zenity").write_text(f'#!/bin/sh\nprintf "%s" "$*" > "{shown}"\n', encoding="utf-8")
        launcher = folder / "open-dashboard.sh"
        launcher.write_text(build_linux.OPEN_SH, encoding="utf-8")
        for path in (python, tools / "zenity", launcher):
            path.chmod(0o755)
        env = {"PATH": f"{tools}{os.pathsep}{os.environ['PATH']}", "HOME": str(self.tmp), "TMPDIR": str(self.tmp), "DISPLAY": ":9"}
        done = subprocess.run([str(launcher)], env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 1)
        self.assertIn("Dashboard Plus could not start.\nThe disk is full.", shown.read_text(encoding="utf-8"))
        self.assertEqual(list(self.tmp.glob("dashboard-plus.*")), [], "its own file is cleared away")
        python.unlink()
        done = subprocess.run([str(launcher)], env=env, capture_output=True, text=True, timeout=60)
        self.assertIn("Unpack the whole tar.gz again", done.stderr)


class UpdateTests(TempDirTestCase):
    def older(self, name: str) -> Path:
        data = self.tmp / name
        with mock.patch.object(smoke, "OLDER_DATA", ROOT / "tests" / "older_data" / name):
            smoke.older_records(data)
        return data

    @staticmethod
    def counts(path: Path) -> dict:
        """Every list and History, by name: how many rows."""
        with closing(db.connect(path)) as conn:
            names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND "
                                                "(name = 'core__audit' OR name NOT LIKE 'core\\_\\_%' ESCAPE '\\') "
                                                "AND name NOT LIKE 'sqlite%'")]
            return {n: conn.execute(f'SELECT COUNT(*) FROM "{n}"').fetchone()[0] for n in names}

    def test_records_from_three_earlier_steps_update_with_nothing_lost(self):
        newest = len(migrations.load_track("core", migrations.CORE_FOLDER))
        for name, step in OLDER.items():
            with self.subTest(name=name):
                data = self.older(name)
                before = self.counts(data / "dashboard.db")
                self.assertGreater(sum(before.values()), 100)
                report = startup.prepare(data)
                self.assertEqual((report.version, report.module_problems), (newest, {}))
                after = self.counts(data / "dashboard.db")
                self.assertEqual({n: c for n, c in before.items() if n != "core__audit" and after.get(n) != c}, {})
                self.assertGreaterEqual(after["core__audit"], before["core__audit"])
                with closing(db.connect(data / "dashboard.db")) as conn:
                    found = integrity.run(conn, data, records.build_registry(report.loaded), date.today())
                self.assertEqual([(c.key, c.words, c.detail) for c in found.problems], [])
                self.assertEqual(self.counts(report.backup), before, "the copy holds the records as they were")
                with closing(db.connect(report.backup)) as conn:
                    self.assertEqual(max(migrations.applied(conn)["core"]), step)
                again = startup.prepare(data)
                self.assertEqual((again.applied, again.backup), ([], None), "nothing is left to update")

    def test_home_says_there_is_a_copy_after_an_update_only(self):
        data = self.older("beta-0.1.0-garcia.sql")
        for updated in (True, False):
            report = startup.prepare(data)
            app = create_app("t", lambda: None, report, data_dir=data, session_key="key")
            app.config["PORT"] = 5000
            client, base = app.test_client(), "http://127.0.0.1:5000"
            client.get("/?key=key", base_url=base)
            page = client.get("/", base_url=base).get_data(as_text=True)
            self.assertIs("Dashboard Plus was updated." in page, updated)
            if updated:
                self.assertIn('kept as "Before an update". <a href="/settings/backups">', page)
                self.assertIn("Before an update", client.get("/settings/backups", base_url=base).get_data(as_text=True))

    def test_an_older_version_refuses_in_plain_words_and_changes_nothing(self):
        data = self.older("beta-0.1.0-garcia.sql")
        startup.prepare(data)
        before = (data / "dashboard.db").read_bytes()
        found, _ = modules.discover(ROOT / "modules")
        older = {"core": migrations.load_track("core", migrations.CORE_FOLDER)[:31], **{m.name: m.migrations for m in found}}
        with closing(db.connect(data / "dashboard.db")) as conn, self.assertRaises(migrations.MigrationError) as caught:
            migrations.plan(conn, older)
        for words in ("last opened with a newer version", "has not touched them", "starts with before-update"):
            self.assertIn(words, str(caught.exception))
        self.assertEqual((data / "dashboard.db").read_bytes(), before)

    def test_an_update_that_fails_names_the_copy(self):
        data = self.older("beta-0.1.0-garcia.sql")
        with mock.patch.object(migrations, "migrate", side_effect=migrations.MigrationError("It did not work.")), \
                self.assertRaises(migrations.MigrationError) as caught:
            startup.prepare(data)
        copy = next((data / "backups").glob("before-update-*.db"))
        self.assertIn(f"It did not work.\nA copy of your records from before the update is in the backups folder: {copy.name}",
                      str(caught.exception))


class StartingTests(TempDirTestCase):
    def test_opened_twice_at_once_starts_one_program(self):
        data, readies, threads = self.tmp / "data", [], []
        with redirect_stdout(io.StringIO()) as said:
            for _ in range(2):
                readies.append(threading.Event())
                threads.append(threading.Thread(target=server.serve, args=(data, False, readies[-1]), daemon=True))
                threads[-1].start()
            try:
                self.assertTrue(all(ready.wait(90) for ready in readies))
            finally:
                server.close_running(data)
                for thread in threads:
                    thread.join(30)
        self.assertEqual(said.getvalue().count("Dashboard Plus is running."), 1)
        self.assertIn("Dashboard Plus is already open.", said.getvalue())
        with launching.only_one(data) as free:
            self.assertTrue(free, "closing lets go of the data folder")

    def test_opened_again_while_the_last_copy_is_still_closing_waits_and_starts(self):
        data, ready, closed = self.tmp / "data", threading.Event(), threading.Event()

        def closing():
            with launching.only_one(data):
                ready.set()
                closed.wait(2)

        held = threading.Thread(target=closing, daemon=True)
        held.start()
        self.assertTrue(ready.wait(30))
        started = threading.Event()
        with redirect_stdout(io.StringIO()) as said:
            thread = threading.Thread(target=server.serve, args=(data, False, started), daemon=True)
            thread.start()
            try:
                self.assertTrue(started.wait(90))
            finally:
                server.close_running(data)
                thread.join(30)
        self.assertIn("still starting or closing", said.getvalue())
        with mock.patch.object(server, "STARTING_SECONDS", -1), launching.only_one(data), redirect_stdout(io.StringIO()), \
                self.assertRaises(PlainError) as caught:
            server.serve(data, False)
        self.assertIn("your records are safe", str(caught.exception))

    def test_the_folder_can_be_copied_while_it_is_held(self):
        with launching.only_one(self.tmp) as first, launching.only_one(self.tmp) as second:
            self.assertEqual((first, second), (True, False))
            shutil.copytree(self.tmp / "run", self.tmp / "copy")

    def test_another_program_on_the_old_port_is_never_taken_for_this_one(self):
        answers = {"stranger": b"hello", "other data": b'{"ok": true, "run": "0123456789abcdef"}',
                   "0.1.0": b'{"ok": true, "version": "0.1.0"}',
                   "this": f'{{"ok": true, "run": "{launching.run_mark("key")}"}}'.encode()}

        class Stand(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(answers[self.server.who])

            def log_message(self, *args):
                pass

        with http.server.HTTPServer(("127.0.0.1", 0), Stand) as stand:
            threading.Thread(target=stand.serve_forever, daemon=True).start()
            state = server.RunState(port=stand.server_port, token="t", pid=1, session="key")
            said = {}
            for who in answers:
                stand.who = who
                said[who] = server.is_responding(state)
            stand.shutdown()
        self.assertEqual(said, {"stranger": False, "other data": False, "0.1.0": True, "this": True})
        self.assertNotIn("key", launching.run_mark("key"))

    def test_the_address_is_shown_when_no_browser_opens(self):
        url = "http://127.0.0.1:5000/?key=made-up"
        for opened, shown in ((True, False), (False, True), (OSError("none"), True)):
            how = {"side_effect": opened} if isinstance(opened, Exception) else {"return_value": opened}
            with self.subTest(opened=opened), mock.patch("webbrowser.open", **how), redirect_stdout(io.StringIO()) as said:
                launching.show_page(url, True)
            self.assertIs(url in said.getvalue(), shown)
            self.assertIn("did not open by itself" if shown else "If no page appears", said.getvalue())

    def test_a_folder_that_cannot_be_written_to_or_a_full_disk_is_said_plainly(self):
        for error, words in ((PermissionError(13, "no"), "write-protected"), (OSError(28, "full"), "is full")):
            with mock.patch.object(Path, "write_bytes", side_effect=error), self.assertRaises(PlainError) as caught:
                launching.prepare_folder(self.tmp)
            self.assertIn(words, str(caught.exception))
        launching.prepare_folder(self.tmp / "new")
        self.assertEqual(list((self.tmp / "new").iterdir()), [], "the trial file is taken away")

    def test_a_blocked_address_is_said_plainly(self):
        with mock.patch.object(server, "create_server", side_effect=OSError("blocked")), self.assertRaises(PlainError) as caught:
            server._listen(None)
        self.assertIn("A security program may be blocking it", str(caught.exception))

    def test_each_system_is_told_how_to_open_it_again(self):
        app = PurePosixPath("/Applications/Dashboard Plus.app/Contents/Resources/src/dashboard/launching.py")
        folder = PurePosixPath("/srv/Dashboard Plus/app/src/dashboard/launching.py")
        self.assertEqual(launching.how_to_open(platform="darwin", package_file=app),
                         "open Dashboard Plus from your Applications folder")
        self.assertIn("run open-dashboard.sh again", launching.how_to_open(True, "linux", folder))
        self.assertEqual(launching.how_to_open(platform="win32", package_file=folder),
                         "double-click Open Dashboard in the Dashboard Plus folder")


class ReleaseTests(TempDirTestCase):
    def test_the_notes_exist_and_name_the_files_the_builds_make(self):
        version = build_portable.program_version()
        self.assertIn(f'version = "{version}"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        notes = (ROOT / "docs" / "releases" / f"v{version}.md").read_text(encoding="utf-8")
        for name in (f"Dashboard-Plus-{version}-windows.zip", f"Dashboard-Plus-{version}-macos-arm64-unsigned.zip",
                     f"Dashboard-Plus-{version}-linux-x86_64.tar.gz"):
            self.assertIn(name, notes)

    @unittest.skipIf(os.name == "nt" or not shutil.which("bash"), "the release step runs on Linux")
    def test_the_tag_decides_the_title_the_notes_and_the_beta_mark(self):
        text = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        step = text[text.index("- id: check"):text.index("\n  windows:")]
        lines = step[step.index("run: |") + len("run: |\n"):].splitlines()
        script = "\n".join(line[10:] for line in lines).replace("python -c", f'"{sys.executable}" -c')
        version = build_portable.program_version()

        def run(tag: str) -> tuple[int, str]:
            output = self.tmp / "output"
            output.write_text("", encoding="utf-8")
            done = subprocess.run(["bash", "-e", "-c", script], cwd=ROOT, capture_output=True, text=True, timeout=60,
                                  env=dict(os.environ, RAW_TAG=tag, GITHUB_OUTPUT=str(output)))
            return done.returncode, output.read_text(encoding="utf-8")

        code, said = run(f"v{version}")
        self.assertEqual(code, 0)
        self.assertIn(f"title=Dashboard Plus {version}\nprerelease=false\n", said)
        self.assertIn(f"notes=docs/releases/v{version}.md", said)
        code, said = run(f"V{version}-beta")
        self.assertEqual(code, 0)
        self.assertIn(f"title=Dashboard Plus {version} (beta)\nprerelease=true\n", said)
        self.assertEqual(run("v0.0.1")[0], 1)
        self.assertNotRegex(text, re.compile(r"--draft(?!.*--prerelease=\"\$PRERELEASE\")"))


if __name__ == "__main__":
    unittest.main()
