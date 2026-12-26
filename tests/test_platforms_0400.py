"""Tests for decision 0400: faults only Windows or a Mac would show, found by reading the code and checked here by pretending to be that system (no real Windows or Mac is needed)."""
import errno
import contextlib
import http.server
import io
import json
import os
import sqlite3
import sys
import tempfile
import threading
import types
import unittest
import zipfile
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from dashboard import __main__ as cli  # noqa: E402
from dashboard import launching, server, textfiles  # noqa: E402
from dashboard.connector import config as connector_config  # noqa: E402
from dashboard.core import daily, db, export, modules  # noqa: E402
import build_portable  # noqa: E402
import repofiles  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TOML = 'url = "http://127.0.0.1:5000/api/v1"\nkey = "dph_' + "a" * 32 + '"\n'


class _Ping(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        body = json.dumps({"ok": True}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class ProxyTests(unittest.TestCase):
    def test_a_system_proxy_is_never_asked_about_this_computer(self):
        """Windows and Mac hand on the proxy of an office or school computer; asked for 127.0.0.1 it would say "no"."""
        httpd = http.server.HTTPServer(("127.0.0.1", 0), _Ping)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        state = server.RunState(port=httpd.server_address[1], token="t", pid=1, session="")
        dead = "http://127.0.0.1:9"  # nothing listens there: a request sent through it fails
        with mock.patch.dict(os.environ, {"http_proxy": dead, "HTTP_PROXY": dead, "https_proxy": dead,
                                          "no_proxy": "", "NO_PROXY": ""}):
            self.assertTrue(server.is_responding(state, timeout=5))


class ConsoleTests(unittest.TestCase):
    def test_a_letter_the_console_cannot_show_is_replaced_not_fatal(self):
        raw = io.BytesIO()
        stream = io.TextIOWrapper(raw, encoding="cp1252", errors="strict", write_through=True)
        with self.assertRaises(UnicodeEncodeError):
            stream.write("Folder: Дом\n")
        stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict", write_through=True)
        with mock.patch.object(sys, "stdout", stream), mock.patch.object(sys, "stderr", stream):
            cli.keep_printing()
            print("Folder: Дом")
        self.assertIn(b"Folder: ", stream.buffer.getvalue())

    def test_a_stream_that_cannot_change_is_left_alone(self):
        with mock.patch.object(sys, "stdout", io.StringIO()), mock.patch.object(sys, "stderr", None):
            cli.keep_printing()


class TextFileTests(unittest.TestCase):
    def test_notepad_and_powershell_saves_read_as_the_text_they_hold(self):
        text = "key = \"é\"\n"
        for label, raw in (("plain", text.encode("utf-8")), ("notepad bom", b"\xef\xbb\xbf" + text.encode("utf-8")),
                           ("powershell le", text.encode("utf-16")), ("utf-16 be", b"\xfe\xff" + text.encode("utf-16-be"))):
            with self.subTest(label):
                self.assertEqual(textfiles.decode(raw), text)

    def test_the_connector_settings_file_may_start_with_a_mark_or_be_utf_16(self):
        with tempfile.TemporaryDirectory() as tmp:
            for label, raw in (("bom", b"\xef\xbb\xbf" + TOML.encode()), ("utf-16", TOML.encode("utf-16"))):
                with self.subTest(label):
                    path = Path(tmp) / f"{label}.toml"
                    path.write_bytes(raw)
                    found = connector_config.load(str(path), environ={})
                    self.assertIsNone(found.problem)
                    self.assertEqual(found.base, "http://127.0.0.1:5000/api/v1")

    def test_a_connector_file_that_is_not_text_gets_a_plain_message_not_a_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.toml"
            path.write_bytes(b"\x80\x81\x82 = \xff")
            found = connector_config.load(str(path), environ={})
            self.assertIn("could not be read", found.problem)

    def test_a_module_toml_saved_with_a_mark_still_loads(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "module.toml"
            path.write_bytes(b"\xef\xbb\xbf" + b'name = "garden"\n')
            problems = []
            self.assertEqual(modules._read_toml(path, problems, True), {"name": "garden"})
            self.assertEqual(problems, [])
            path.write_bytes(b"\xff\xfe\x00")
            modules._read_toml(path, problems, True)
            self.assertIn("could not be read", problems[0])

    def test_a_starter_list_saved_by_excel_with_a_mark_keeps_its_first_heading(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "places.csv"
            path.write_bytes("\ufeffname,kind\r\nKitchen,room\r\n".encode("utf-8"))
            problems = []
            self.assertEqual(modules._ledger_rows(path, ["name"], problems), [{"name": "Kitchen", "kind": "room"}])
            self.assertEqual(problems, [])


class WindowsNamesTests(unittest.TestCase):
    def test_a_module_cannot_be_named_after_a_windows_device(self):
        for name in ("con", "nul", "aux", "prn", "com1", "lpt9"):
            with self.subTest(name):
                problems = []
                modules._check_module_toml(Path("modules") / name, {"name": name}, problems)
                self.assertTrue(any("Windows keeps for itself" in p for p in problems), problems)
        problems = []
        modules._check_module_toml(Path("modules") / "garden", {"name": "garden"}, problems)
        self.assertFalse(any("Windows" in p for p in problems))

    def test_nothing_in_the_repository_has_a_name_windows_or_a_zip_tool_would_refuse(self):
        reserved = modules.WINDOWS_DEVICE_NAMES
        seen = {}
        for rel in repofiles.repo_files(ROOT):
            for part in rel.split("/"):
                self.assertFalse(set(part) & set('<>:"|?*\\'), rel)
                self.assertFalse(part.endswith((".", " ")), rel)
                self.assertNotIn(part.split(".")[0].lower(), reserved, rel)
            self.assertNotIn(rel.lower(), seen, f"{rel} and {seen.get(rel.lower())} differ only by capitals")
            seen[rel.lower()] = rel

    def test_the_longest_path_we_ship_leaves_room_under_windows_260_characters(self):
        """The zip is unpacked into a folder the person chooses, often a deep one in Downloads; leave 130 for it."""
        longest = max((r for r in repofiles.repo_files(ROOT) if r.startswith(("src/dashboard/", "modules/"))), key=len)
        deepest = len("Dashboard Plus/app/") + len(longest)
        self.assertLess(deepest, 130, longest)


class LaunchFilesTests(unittest.TestCase):
    def test_the_windows_launchers_work_from_a_network_folder(self):
        for text in (build_portable.OPEN_BAT, build_portable.CLOSE_BAT):
            self.assertIn('pushd "%~dp0"', text)  # cmd cannot make a \\server\share folder its own; pushd maps a drive
            self.assertNotIn("cd /d", text)
            self.assertTrue(all(ord(c) < 128 for c in text))

    def test_the_export_read_me_has_windows_line_endings_and_the_files_do_not_change(self):
        data = export._zip("one\ntwo\n", {"a": 1}, {"x.csv": b"a,b\r\n"}, datetime(2026, 1, 1))
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            self.assertEqual(archive.read("README.txt"), b"one\r\ntwo\r\n")
            self.assertEqual(archive.read("x.csv"), b"a,b\r\n")


class LockTests(unittest.TestCase):
    """The start-up lock on Windows (msvcrt) and on a drive that cannot lock, with the system's own calls pretended."""

    def _run(self, name, fake_modules, handle):
        with mock.patch.object(launching, "os", types.SimpleNamespace(name=name)), \
                mock.patch.dict(sys.modules, fake_modules):
            return launching._lock(handle)

    def _handle(self):
        return mock.Mock(fileno=mock.Mock(return_value=7))

    def test_windows_locks_one_byte_far_past_the_end_and_a_second_copy_is_refused(self):
        calls = []
        fake = types.SimpleNamespace(LK_NBLCK=2, locking=lambda fd, mode, size: calls.append((fd, mode, size)))
        handle = self._handle()
        self.assertTrue(self._run("nt", {"msvcrt": fake}, handle))
        handle.seek.assert_called_once_with(launching.LOCK_AT)
        self.assertEqual(calls, [(7, 2, 1)])

        def refused(fd, mode, size):
            raise PermissionError(13, "Permission denied")
        self.assertFalse(self._run("nt", {"msvcrt": types.SimpleNamespace(LK_NBLCK=2, locking=refused)}, self._handle()))

    def test_a_drive_that_cannot_lock_never_stops_the_start(self):
        def cannot(fd, mode, size):
            raise OSError(errno.ENOLCK, "No locks available")  # not 36: that is EINPROGRESS on a Mac and becomes BlockingIOError
        self.assertTrue(self._run("nt", {"msvcrt": types.SimpleNamespace(LK_NBLCK=2, locking=cannot)}, self._handle()))

        def no_locks(handle, flags):
            raise OSError(errno.ENOLCK, "No locks available")
        fcntl = types.SimpleNamespace(LOCK_EX=2, LOCK_NB=4, flock=no_locks)
        self.assertTrue(self._run("posix", {"fcntl": fcntl}, self._handle()))

        def busy(handle, flags):
            raise BlockingIOError(11, "busy")
        self.assertFalse(self._run("posix", {"fcntl": types.SimpleNamespace(LOCK_EX=2, LOCK_NB=4, flock=busy)}, self._handle()))


class SignalTests(unittest.TestCase):
    def _fake(self, **numbers):
        recorded = {}

        def register(number, handler):
            recorded[number] = handler
            return "before"
        return types.SimpleNamespace(signal=register, **numbers), recorded

    def test_windows_closes_safely_on_ctrl_break_and_closing_the_window(self):
        fake, recorded = self._fake(SIGTERM=15, SIGBREAK=21)  # no SIGHUP on Windows
        asked = []
        with mock.patch.object(server, "signal", fake):
            restore = server._close_on_signals(lambda: asked.append(1))
        self.assertEqual(set(recorded), {15, 21})
        recorded[21](21, None)
        self.assertEqual(asked, [1])
        with mock.patch.object(server, "signal", fake):
            restore()
        self.assertEqual(recorded[21], "before")

    def test_a_mac_closes_safely_when_the_terminal_window_is_closed(self):
        fake, recorded = self._fake(SIGTERM=15, SIGHUP=1)  # no SIGBREAK on a Mac
        with mock.patch.object(server, "signal", fake):
            server._close_on_signals(lambda: None)
        self.assertEqual(set(recorded), {15, 1})


class DriveTests(unittest.TestCase):
    def test_a_mac_asks_the_drive_to_write_it_out_and_other_systems_use_the_plain_flush(self):
        asked = []
        fake = types.SimpleNamespace(F_FULLFSYNC=51, fcntl=lambda fd, op: asked.append((fd, op)))
        with mock.patch.object(db.sys, "platform", "darwin"), mock.patch.dict(sys.modules, {"fcntl": fake}), \
                mock.patch.object(db.os, "fsync") as plain:
            db.fsync(5)
        self.assertEqual(asked, [(5, 51)])
        plain.assert_not_called()
        with mock.patch.object(db.sys, "platform", "win32"), mock.patch.object(db.os, "fsync") as plain:
            db.fsync(5)
        plain.assert_called_once_with(5)

    def test_a_drive_that_refuses_the_full_flush_gets_the_plain_one(self):
        def refuse(fd, op):
            raise OSError(25, "Inappropriate ioctl")
        fake = types.SimpleNamespace(F_FULLFSYNC=51, fcntl=refuse)
        with mock.patch.object(db.sys, "platform", "darwin"), mock.patch.dict(sys.modules, {"fcntl": fake}), \
                mock.patch.object(db.os, "fsync") as plain:
            db.fsync(5)
        plain.assert_called_once_with(5)

    def test_the_database_asks_for_the_full_flush_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = db.connect(Path(tmp) / "x.db")
            try:
                self.assertEqual(conn.execute("PRAGMA fullfsync").fetchone()[0], 1)
                self.assertEqual(conn.execute("PRAGMA journal_mode").fetchone()[0], "delete")
            finally:
                conn.close()

    def test_a_drive_that_keeps_no_permissions_is_not_a_problem_and_windows_is_not_asked(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "f"
            target.write_text("x", encoding="utf-8")
            with mock.patch.object(Path, "chmod", side_effect=PermissionError("FAT")):
                db.keep_private(target, Path(tmp))  # posix, drive refuses: left as it is
            with mock.patch.object(db, "os", types.SimpleNamespace(name="nt")), \
                    mock.patch.object(Path, "chmod", side_effect=AssertionError("Windows has no chmod to do")):
                db.keep_private(target, Path(tmp))

    def test_the_same_file_in_another_spelling_is_one_file_on_windows_and_mac_but_not_on_linux(self):
        one, other = Path("/tmp/Family/Café.db"), Path("/tmp/family/Cafe\u0301.DB")
        with mock.patch.object(db.sys, "platform", "darwin"):
            self.assertEqual(db._file_key(one), db._file_key(other))
        # normcase is set back to "leave it as it is" too: on a real Windows runner it lowercases whatever platform is pretended
        with mock.patch.object(db.sys, "platform", "linux"), mock.patch.object(db.os.path, "normcase", lambda text: text):
            self.assertNotEqual(db._file_key(one), db._file_key(other))


class ZoneTests(unittest.TestCase):
    def test_the_time_zone_data_is_pinned_locked_and_checked_in_the_built_folder(self):
        pinned = [line for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
                  if line.startswith("tzdata==")]
        self.assertEqual(len(pinned), 1)
        lock = (ROOT / "requirements.lock").read_text(encoding="utf-8")
        entry = [line for line in lock.splitlines() if line.startswith("tzdata==")]
        self.assertEqual(entry[0].split(" ")[0], pinned[0])  # no marker such as sys_platform: every system installs it
        self.assertNotIn("; ", entry[0])
        self.assertIn('"tzdata"', (ROOT / "tools" / "smoke_test_portable.py").read_text(encoding="utf-8"))

    def test_a_computer_with_no_time_zone_data_falls_back_to_its_own_clock(self):
        import zoneinfo
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        with mock.patch.object(daily.settings, "get", return_value="Pacific/Auckland"), \
                mock.patch.object(daily, "ZoneInfo", side_effect=zoneinfo.ZoneInfoNotFoundError("no data")):
            self.assertIsNone(daily.household_zone(conn))

    def test_a_date_before_1970_does_not_need_the_computers_clock_rules(self):
        """Windows cannot ask its clock about 1960 (OSError); a household date is only ever moved when it has an offset."""
        self.assertEqual(daily.local("1960-05-05T10:00", None), datetime(1960, 5, 5, 10, 0))
        self.assertEqual(daily.local_day("1960-05-05T23:30", None), "1960-05-05")


if __name__ == "__main__":
    unittest.main()
