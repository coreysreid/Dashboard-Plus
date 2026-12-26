"""Build the portable Linux folder and tar.gz (64-bit Intel or AMD): bundled Python, libraries and launchers."""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_macos import extract_python, write_pth  # noqa: E402
import notices  # noqa: E402
from build_portable import BuildError, copy_program, download, program_version, verify  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FOLDER_NAME = "Dashboard Plus"
PLATFORM = "manylinux2014_x86_64"  # glibc 2.17 or later, the same as the bundled Python

OPEN_SH = """#!/bin/sh
# Starts Dashboard Plus with the Python bundled in this folder. It installs nothing and changes no settings.
# Your records are kept in the "data" folder next to this file.
HERE="$(cd "$(dirname "$0")" && pwd)"
# -I: ignore any Python settings on this computer; only what is in this folder is used.
if [ ! -x "$HERE/app/python/bin/python3" ]; then
  echo "Some of Dashboard Plus's files are missing. Unpack the whole tar.gz again, keeping your data folder." >&2
  exit 1
fi
if [ -t 1 ] || [ -n "$DASHBOARD_PLUS_NO_ALERT" ] || [ -z "$DISPLAY$WAYLAND_DISPLAY" ]; then
  exec "$HERE/app/python/bin/python3" -I -m dashboard --data "$HERE/data" "$@"
fi
# Started from the applications menu, where nobody sees a terminal: if it fails, say why in a window.
OUTPUT="$(mktemp "${TMPDIR:-/tmp}/dashboard-plus.XXXXXX")" || OUTPUT=/dev/null
"$HERE/app/python/bin/python3" -I -m dashboard --data "$HERE/data" "$@" >"$OUTPUT" 2>&1
CODE=$?
if [ "$CODE" -ne 0 ]; then
  MESSAGE="Dashboard Plus could not start.
$(tail -n 6 "$OUTPUT" 2>/dev/null)"
  if command -v zenity >/dev/null 2>&1; then zenity --error --no-markup --text="$MESSAGE" >/dev/null 2>&1
  elif command -v kdialog >/dev/null 2>&1; then kdialog --error "$MESSAGE" >/dev/null 2>&1
  elif command -v notify-send >/dev/null 2>&1; then notify-send "Dashboard Plus" "$MESSAGE" >/dev/null 2>&1
  elif command -v xmessage >/dev/null 2>&1; then xmessage "$MESSAGE" >/dev/null 2>&1
  fi
fi
[ "$OUTPUT" = /dev/null ] || rm -f "$OUTPUT"
exit "$CODE"
"""

CLOSE_SH = """#!/bin/sh
# Closes Dashboard Plus safely, so the folder or drive can be moved or unplugged.
HERE="$(cd "$(dirname "$0")" && pwd)"
exec "$HERE/app/python/bin/python3" -I -m dashboard --data "$HERE/data" --close
"""

ADD_MENU_SH = r"""#!/bin/sh
# Adds Dashboard Plus to your applications menu, for you only. It writes one file in your home folder,
# applications/dashboard-plus.desktop under ~/.local/share, and nothing else. remove-from-menu.sh takes it out.
HERE="$(cd "$(dirname "$0")" && pwd)"
case "$HERE" in
  *'"'*|*'`'*|*'$'*|*'\'*|*'%'*|*'
'*)
    printf '%s\n' "This folder's path has a character a menu entry can't use: a quote, a backslash, \$ or %." \
        "Move the Dashboard Plus folder somewhere with a plainer name, then run this again."
    exit 1;;
esac
DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$DIR" || exit 1
cat > "$DIR/dashboard-plus.desktop" <<EOF || exit 1
[Desktop Entry]
Type=Application
Version=1.0
Name=Dashboard Plus
Comment=Look after what your household has
Exec="$HERE/open-dashboard.sh"
Path=$HERE
Terminal=false
Categories=Office;
Actions=save-and-exit;

[Desktop Action save-and-exit]
Name=Save and exit
Exec="$HERE/save-and-exit.sh"
EOF
echo "Added Dashboard Plus to your applications menu."
echo "If you move this folder, run ./add-to-menu.sh again from its new place."
"""

REMOVE_MENU_SH = """#!/bin/sh
# Takes Dashboard Plus out of your applications menu. This folder and your records are not touched.
FILE="${XDG_DATA_HOME:-$HOME/.local/share}/applications/dashboard-plus.desktop"
if [ -f "$FILE" ]; then
    rm -f "$FILE" && echo "Took Dashboard Plus out of your applications menu."
else
    echo "Dashboard Plus is not in your applications menu, so there is nothing to take out."
fi
"""

LAUNCHERS = (("open-dashboard.sh", OPEN_SH), ("save-and-exit.sh", CLOSE_SH),
             ("add-to-menu.sh", ADD_MENU_SH), ("remove-from-menu.sh", REMOVE_MENU_SH))

README_TXT = """Dashboard Plus for Linux (preview)
==================================

Look after what your household has.

The Linux folder is a preview: built and started automatically on GitHub, not
yet tried by a person on every kind of Linux. Keep a copy of anything important
somewhere else too. It is for 64-bit Intel or AMD computers
(uname -m says x86_64) with a current Linux, such as Ubuntu 20.04 or later (not
a very small one such as Alpine). It is not for ARM computers such as a Raspberry Pi.

To unpack:  tar -xzf Dashboard-Plus-...-linux-x86_64.tar.gz
To start:   in a terminal, in this folder, run ./open-dashboard.sh (some file
            managers can run it on a double-click; others open it as text).
            Look for a new page in your browser; there is no app window.
To stop:    click "Save and exit" on the page (or run ./save-and-exit.sh)
            before you move the folder or unplug a USB drive.
In a menu:  run ./add-to-menu.sh once to list Dashboard Plus in your
            applications menu, with Save and exit on a right-click. It writes
            one file in your home folder; ./remove-from-menu.sh takes it out.
            Run it again after moving this folder. Leave it out if the folder
            is on a USB drive you carry between computers.

Your records are kept in the "data" folder next to these files. Dashboard Plus does not send them to an online
service by itself. If you connect an online program or AI, what you allow it to
read may be sent by it: check Settings, Connections first.

To update, click Save and exit, then replace everything except the "data"
folder. The next start backs up your records first. Backups are in
data/backups and in .local/share/dashboard-plus in your home folder.
An older version cannot open records a newer one has updated.

Moving to a new computer? Copy the whole Dashboard Plus folder, data included,
or see Restore from a backup in Settings.

To uninstall: click Save and exit, run ./remove-from-menu.sh if you added it to
the menu, copy the "data" folder out if you want your records, then delete the
Dashboard Plus folder. Nothing else was installed.

The program only listens on this computer.
"""


def strip_debug_info(python_dir: Path) -> list[Path]:
    """Cut the debugging notes out of the bundled Python's shared library, which are five sixths of its size (204 MB
    of 239 MB in the 20250409 build) and of no use to a household. Nothing the program runs is touched. Skipped, with
    a note, where there is no `strip` program; returns the files made smaller."""
    tool = shutil.which("strip")
    libraries = [p for p in sorted((python_dir / "lib").glob("libpython*.so*")) if p.is_file() and not p.is_symlink()]
    if not libraries:
        return []
    if tool is None:
        print("Note: no strip program here, so the bundled Python keeps its debugging notes and the download is larger.")
        return []
    done = []
    for library in libraries:
        if subprocess.run([tool, "--strip-debug", str(library)], capture_output=True).returncode == 0:
            done.append(library)
    return done


def load_config(path: Path = ROOT / "tools" / "linux.toml") -> dict:
    """Read the pinned Python version, its download and checksum."""
    with open(path, "rb") as handle:
        return tomllib.load(handle)["python"]


def install_libraries(lib_dir: Path, lock: Path, python_version: str) -> None:
    """Install the pinned Linux libraries, checking every checksum."""
    major_minor = ".".join(python_version.split(".")[:2])
    tag = "cp" + major_minor.replace(".", "")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--quiet", "--no-compile", "--no-deps",
         "--require-hashes", "--only-binary=:all:", "--platform", PLATFORM,
         "--python-version", major_minor, "--implementation", "cp", "--abi", tag,
         "--target", str(lib_dir), "-r", str(lock)],
        check=True,
    )
    shutil.rmtree(lib_dir / "bin", ignore_errors=True)


def _runnable(name: str) -> bool:
    """The launchers and the bundled Python's programs must stay runnable after unpacking."""
    parts = Path(name).parts
    return name.endswith(".sh") and len(parts) == 2 or parts[1:4] == ("app", "python", "bin")


def make_tar(folder: Path, tar_path: Path) -> None:
    """Pack the folder so it unpacks as one 'Dashboard Plus' folder, with the launchers and Python runnable
    and no owner names or other files from the computer that built it."""
    def clean(info: tarfile.TarInfo) -> tarfile.TarInfo:
        info.uid = info.gid = 0
        info.uname = info.gname = ""
        if info.isfile():
            info.mode = 0o755 if _runnable(info.name) else 0o644
        elif info.isdir():
            info.mode = 0o755
        return info
    with tarfile.open(tar_path, "w:gz") as tar:
        tar.add(folder, arcname=folder.name, filter=clean)


def build(out: Path, python_archive: Path | None = None, skip_libraries: bool = False,
          config: dict | None = None) -> Path:
    """Build the folder (launchers, read-me, licence, app) and the tar.gz in `out`; return the archive's path.

    `config` replaces tools/linux.toml; tests use it to pin a stand-in download."""
    config = config if config is not None else load_config()
    out = Path(out)
    folder = out / FOLDER_NAME
    if folder.exists():
        shutil.rmtree(folder)
    app_dir = folder / "app"
    app_dir.mkdir(parents=True)

    with tempfile.TemporaryDirectory() as tmp:
        source = Path(python_archive) if python_archive else Path(tmp) / "python.tar.gz"
        if not python_archive:
            download(config["url"], source)
        verify(source, config.get("sha256", ""), require_pinned=True)
        python_dir = extract_python(source, app_dir)
    strip_debug_info(python_dir)
    write_pth(python_dir, ".".join(config["version"].split(".")[:2]))

    lib_dir = app_dir / "lib"
    lib_dir.mkdir()
    if not skip_libraries:
        install_libraries(lib_dir, ROOT / "requirements.lock", config["version"])
    copy_program(app_dir)
    shutil.copy2(ROOT / "LICENSE", folder / "LICENSE.txt")
    notices.write_notices(folder, lib_dir, python_dir, config["version"])
    (folder / "READ ME FIRST.txt").write_text(README_TXT, encoding="utf-8")
    for name, text in LAUNCHERS:
        (folder / name).write_text(text, encoding="utf-8")
        (folder / name).chmod(0o755)

    tar_path = out / f"Dashboard-Plus-{program_version()}-linux-x86_64.tar.gz"
    if tar_path.exists():
        tar_path.unlink()
    make_tar(folder, tar_path)
    print(f"Built {folder} and {tar_path.name}")
    return tar_path


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(ROOT / "dist"))
    parser.add_argument("--python-archive", help="use this python-build-standalone archive instead of downloading")
    parser.add_argument("--skip-libraries", action="store_true", help="for tests: do not install libraries")
    args = parser.parse_args(argv)
    try:
        build(Path(args.out), Path(args.python_archive) if args.python_archive else None, args.skip_libraries)
    except (BuildError, subprocess.CalledProcessError, OSError, tarfile.TarError) as error:
        print(f"Build failed: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
