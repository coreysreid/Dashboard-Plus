"""Write THIRD_PARTY_NOTICES.txt for a build: each bundled library's licence and the bundled Python's notices (decision 0402)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE_NAME = "THIRD_PARTY_NOTICES.txt"
LICENCE_FILE = re.compile(r"^(licen[cs]e|copying|notice)", re.IGNORECASE)
RULE = "=" * 72

HEADER = """Dashboard Plus: third-party notices

Dashboard Plus itself is free software under the GNU Affero General Public License, version 3 or (at your
choice) any later version. Its full text is in LICENSE.txt. The program is shipped as readable source (the
"src" and "modules" folders inside the "app" folder), so anyone who has this download has its source.

This download also carries the libraries and the Python below. Each keeps its own licence, listed here with the
licence texts that came with it. All of them are free to ship inside a downloadable program, and none of their
licences asks for more than keeping these notices with the program.
"""

# What a Python build holds inside itself, by the licence it is under. Windows files are named by what is in the
# folder; the Mac and Linux builds (python-build-standalone) link the same families of libraries in.
PYTHON_PARTS = {
    "OpenSSL (secure connections and hashes)": "Apache-2.0 (the text is in the cryptography library's licence files above)",
    "SQLite (the database)": "public domain, no conditions",
    "zlib (compression)": "the zlib licence, a short permissive one",
    "libffi (calling C code)": "MIT",
    "Expat (reading XML)": "MIT",
    "xz / liblzma (compression)": "public domain (0BSD)",
    "bzip2 (compression)": "a short BSD-style licence",
    "mpdecimal (exact decimals)": "BSD-2-Clause",
}
PYTHON_PARTS_UNIX = {
    "libedit (command-line editing)": "BSD-3-Clause",
    "ncurses (terminal screens)": "MIT-style",
    "Tcl and Tk (the Tk window kit, never opened by Dashboard Plus)": "a BSD-style licence (licence.terms files in the "
                                                                       "Tix and Tk folders inside the Python folder)",
}
WINDOWS_FILES = {
    "vcruntime140.dll": "Microsoft Visual C++ runtime, redistributed by python.org's own build under Microsoft's "
                        "redistribution terms",
}


def _field(metadata: str, name: str) -> str:
    """The value of a one-line header such as `Name` in a METADATA file ("" if absent or spread over several lines)."""
    lines = metadata.split("\n\n", 1)[0].splitlines()
    for number, line in enumerate(lines):
        if line.lower().startswith(name.lower() + ":"):
            if number + 1 < len(lines) and lines[number + 1][:1].isspace():
                return ""  # a whole licence text pasted into the header
            return line.split(":", 1)[1].strip()
    return ""


def licence_name(metadata: str) -> str:
    """The licence a library names: its SPDX expression, a short License field, or its licence classifier."""
    expression = _field(metadata, "License-Expression")
    if expression:
        return expression
    short = _field(metadata, "License")
    if short and short.upper() != "UNKNOWN" and len(short) < 80:
        return short
    classifiers = [line.split("::")[-1].strip() for line in metadata.split("\n\n", 1)[0].splitlines()
                   if line.startswith("Classifier: License ::")]
    return ", ".join(classifiers) if classifiers else "see the licence text"


def library_entries(lib_dir: Path) -> list[dict]:
    """One entry per installed library (read from its .dist-info): name, version, licence name and licence texts."""
    entries = []
    for info in sorted(Path(lib_dir).glob("*.dist-info"), key=lambda p: p.name.lower()):
        meta_path = info / "METADATA"
        if not meta_path.is_file():
            continue
        metadata = meta_path.read_text(encoding="utf-8", errors="replace")
        texts = []
        for path in sorted(info.rglob("*")):
            if path.is_file() and LICENCE_FILE.match(path.name):
                texts.append((path.relative_to(info).as_posix(), path.read_text(encoding="utf-8", errors="replace").strip()))
        entries.append({"name": _field(metadata, "Name") or info.name, "version": _field(metadata, "Version"),
                        "licence": licence_name(metadata), "texts": texts})
    return entries


def python_licence_text(python_dir: Path) -> str:
    """The licence text that came with the bundled Python (LICENSE.txt beside python.exe, or inside lib/python3.x)."""
    python_dir = Path(python_dir)
    for candidate in [python_dir / "LICENSE.txt", *sorted(python_dir.glob("lib/python3.*/LICENSE.txt"))]:
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8", errors="replace").strip()
    return ""


def notices_text(lib_dir: Path, python_dir: Path, python_version: str, windows: bool = False) -> str:
    """The whole notices file, as text with plain newlines."""
    parts = [HEADER.strip(), "", RULE, "LIBRARIES (installed in the lib folder, each with the licence files it came with)", RULE]
    entries = library_entries(lib_dir)
    if not entries:
        parts.append("(No libraries were installed in this test build.)")
    for entry in entries:
        parts += ["", f"--- {entry['name']} {entry['version']}: {entry['licence']}"]
        if not entry["texts"]:
            parts.append("(this library came with no separate licence file)")
        for name, text in entry["texts"]:
            parts += ["", f"[{name}]", text]
    parts += ["", RULE, f"PYTHON {python_version} (the Python bundled in this download)", RULE,
              "Licence: Python Software Foundation License, version 2 (free to ship in any program).", ""]
    text = python_licence_text(python_dir)
    parts.append(text if text else "(The licence text of this Python is not in this test build.)")
    parts += ["", "The Python also holds these libraries inside itself, each under the licence shown:"]
    held = dict(PYTHON_PARTS)
    if windows:
        for name, licence in WINDOWS_FILES.items():
            if (Path(python_dir) / name).exists():
                held[name] = licence
    else:
        held.update(PYTHON_PARTS_UNIX)
    parts += [f"  - {name}: {licence}" for name, licence in held.items()]
    return "\n".join(parts) + "\n"


def write_notices(folder: Path, lib_dir: Path, python_dir: Path, python_version: str, windows: bool = False) -> Path:
    """Write THIRD_PARTY_NOTICES.txt into `folder` (Windows line endings for the Windows folder); return its path."""
    text = notices_text(lib_dir, python_dir, python_version, windows)
    path = Path(folder) / FILE_NAME
    data = text.replace("\n", "\r\n") if windows else text
    path.write_bytes(data.encode("utf-8"))
    return path


if __name__ == "__main__":
    # Print the notices for a built folder's lib and python folders: notices.py LIB PYTHON VERSION
    print(notices_text(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]), end="")
