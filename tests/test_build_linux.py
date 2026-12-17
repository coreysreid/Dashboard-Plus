"""Tests for the portable Linux build (decision 0233), using a stand-in for the Python download (runs on any system)."""
import stat
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build_linux  # noqa: E402
import build_macos  # noqa: E402
import build_portable  # noqa: E402
import smoke_test_portable  # noqa: E402
from test_build_macos import fake_python_archive  # noqa: E402


def pinned(path: Path) -> dict:
    return dict(build_linux.load_config(), sha256=build_portable.sha256_of(path))


class BuildLinuxTests(unittest.TestCase):
    def test_folder_and_tar_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            fake = fake_python_archive(tmp)
            tar_path = build_linux.build(tmp / "out", fake, skip_libraries=True, config=pinned(fake))
            self.assertEqual(tar_path.name, f"Dashboard-Plus-{build_portable.program_version()}-linux-x86_64.tar.gz")
            folder = tmp / "out" / build_linux.FOLDER_NAME
            for path in (folder / "READ ME FIRST.txt", folder / "LICENSE.txt", folder / "open-dashboard.sh",
                         folder / "save-and-exit.sh", folder / "app" / "src" / "dashboard" / "__main__.py",
                         folder / "app" / "modules" / "people" / "module.toml"):
                self.assertTrue(path.exists(), path)
            self.assertFalse(list((folder / "app" / "src").rglob("__pycache__")))
            # pip is left out: the folder never installs anything.
            self.assertFalse((folder / "app" / "python" / "bin" / "pip3").exists())
            site = folder / "app" / "python" / "lib" / "python3.12" / "site-packages"
            self.assertFalse((site / "pip").exists())
            self.assertEqual((site / "dashboard-plus.pth").read_text(encoding="utf-8").splitlines()[1:],
                             ["../../../../lib", "../../../../src"])

            with tarfile.open(tar_path) as tar:
                members = {m.name: m for m in tar.getmembers()}
            self.assertTrue(all(n == "Dashboard Plus" or n.startswith("Dashboard Plus/") for n in members),
                            "it must unpack as one folder")
            self.assertFalse(any("/data/" in n or n.endswith("/data") for n in members), "no data folder may be shipped")
            for name in ("Dashboard Plus/open-dashboard.sh", "Dashboard Plus/save-and-exit.sh",
                         "Dashboard Plus/app/python/bin/python3"):
                self.assertTrue(members[name].mode & stat.S_IXUSR, f"{name} must stay runnable after unpacking")
            for name in ("Dashboard Plus/READ ME FIRST.txt", "Dashboard Plus/app/src/dashboard/__main__.py"):
                self.assertFalse(members[name].mode & stat.S_IXUSR, name)
            self.assertEqual({(m.uname, m.gname, m.uid) for m in members.values()}, {("", "", 0)},
                             "no names or ids from the computer that built it")

    def test_launchers_use_only_the_folder(self):
        for text in (build_linux.OPEN_SH, build_linux.CLOSE_SH):
            self.assertTrue(text.startswith("#!/bin/sh\n"))
            self.assertIn('"$HERE/app/python/bin/python3" -I -m dashboard --data "$HERE/data"', text)
        self.assertIn("--close", build_linux.CLOSE_SH)
        self.assertIn("open-dashboard.sh", build_linux.README_TXT)
        self.assertIn("Save and exit", build_linux.README_TXT)

    def test_checksum_mismatch_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            with self.assertRaises(build_portable.BuildError):
                build_linux.build(tmp / "out", fake_python_archive(tmp), skip_libraries=True)

    def test_archive_reaching_outside_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            fake = fake_python_archive(tmp, extra="../outside.txt")
            with self.assertRaises(tarfile.TarError):
                build_linux.build(tmp / "out", fake, skip_libraries=True, config=pinned(fake))
            self.assertFalse((tmp / "out" / "outside.txt").exists())

    def test_config_pins_the_same_python_as_the_mac_app(self):
        config, mac = build_linux.load_config(), build_macos.load_config()
        self.assertEqual((config["version"], config["release"]), (mac["version"], mac["release"]))
        self.assertIn("x86_64-unknown-linux-gnu-install_only", config["url"])
        self.assertTrue(config["url"].startswith("https://github.com/astral-sh/python-build-standalone/"))
        self.assertRegex(config["sha256"], r"^[0-9a-f]{64}$")

    def test_smoke_test_starts_the_bundled_python_ignoring_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "Dashboard Plus"
            python = folder / "app" / "python" / "bin" / "python3"
            python.parent.mkdir(parents=True)
            python.write_text("stand-in", encoding="utf-8")
            start, run = smoke_test_portable.commands(folder)
            self.assertEqual(run, [str(python), "-I"])
            self.assertEqual(start, [str(python), "-I", "-m", "dashboard"])


if __name__ == "__main__":
    unittest.main()
