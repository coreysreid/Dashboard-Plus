"""Fail the build if anything private or machine-specific is committed."""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from repofiles import repo_files  # noqa: E402

FORBIDDEN_SUFFIXES = (
    ".db", ".sqlite", ".sqlite3", ".db-wal", ".db-shm", ".db-journal", ".partial",
    ".pem", ".key", ".pfx", ".p12",
)
SQLITE_MAGIC = b"SQLite format 3\0"  # a database by its contents, whatever its name
FORBIDDEN_NAMES = {"config.toml"}
FORBIDDEN_FOLDERS = {"data", "secrets", "backups"}  # at any depth, such as src/data/ made by running from src
MAX_SCAN_BYTES = 2_000_000

# Words that are clearly placeholders when they appear as a user folder name.
PLACEHOLDER_USERS = {
    "name", "yourname", "your-name", "your_name", "username", "example", "you",
    "someone", "me", "public", "default", "all",
}
PLACEHOLDER_EMAIL_DOMAINS = {
    "example.com", "example.org", "example.net", "users.noreply.github.com",
}
PLACEHOLDER_HINTS = (
    "example", "your", "xxxx", "changeme", "placeholder", "<", "dummy",
    "sample", "redacted", "token_here",
)

# The project owner's and household's own names, stored only as SHA-256 fingerprints of the lower-case
# word so this public file never contains them. Write "User 1" and "User 2" instead (AGENTS.md).
PROTECTED_WORD_HASHES = frozenset({
    "d04baed6caa39c30437152ad7397ba610259357c44130915f141501479d99dca",
    "48d4a7bd3a31b5c7366c7b75e6e9d718066dad5f5ac4516026ad393b0406be36",
    "1720b5bf165cebe26e75c6c392a61a1aed38f32e44e806c502cc90894fef93fd",
    "6446d58d6dfafd58586d3ea85a53f4a6b3cc057f933a22bb58e188a74ac8f663",
})
WORD = re.compile(r"[A-Za-z]+")


def protected_word(word: str) -> bool:
    """True if this word is one of the household's own names."""
    return hashlib.sha256(word.lower().encode()).hexdigest() in PROTECTED_WORD_HASHES


# Patterns are written so that this file does not match them itself.
SECRET_PATTERNS = [
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("GitHub token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("API key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("AWS key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("private key", re.compile("-----BEGIN" + r" (?:[A-Z]+ )*PRIVATE KEY")),
    ("helper key", re.compile(r"\bdph_[A-Za-z0-9_-]{40,}")),
    ("bearer token", re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]{30,}")),
]
SECRET_ASSIGNMENT = re.compile(
    r"""(?ix)\b(?:api[_-]?key|secret|token|passw(?:or)?d)\b["']?\s*[:=]\s*["']?([A-Za-z0-9+/_-]{24,})"""
)
WINDOWS_PATH = re.compile(r"""(?i)\b[a-z]:[\\/]+users[\\/]+([^\\/\s"'<>*:]+)""")
MAC_PATH = re.compile(r"""(?<![\w.])/Us""" + r"""ers/([^/\s"'<>*]+)""")
LINUX_PATH = re.compile(r"""(?<![\w.])/ho""" + r"""me/([^/\s"'<>*]+)""")
WSL_PATH = re.compile(r"""(?i)(?<![\w.])/mnt/[a-z]/us""" + r"""ers/([^/\s"'<>*]+)""")
MEDIA_PATH = re.compile(r"""(?<![\w.])/(?:media|run/media)/([^/\s"'<>*]+)/""")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")


@dataclass
class Finding:
    path: str
    line: int
    reason: str
    excerpt: str = ""

    def __str__(self) -> str:
        where = self.path if not self.line else f"{self.path}:{self.line}"
        extra = f" ({self.excerpt})" if self.excerpt else ""
        return f"{where}: {self.reason}{extra}"


def mask(value: str) -> str:
    """Show only the start of a suspicious value so the report does not leak it."""
    return f"{value[:3]}... {len(value)} characters"


def check_name(path: str) -> list[Finding]:
    """Flag files that must never be committed, judged by name and location."""
    parts = path.split("/")
    name = parts[-1].lower()
    problems = []
    if name.endswith(FORBIDDEN_SUFFIXES):
        problems.append("database, key or certificate file")
    if name in FORBIDDEN_NAMES:
        problems.append("real config file (only config.example.toml may be committed)")
    if name.startswith(".env") and name != ".env.example":
        problems.append("environment file")
    if any(part.lower() in FORBIDDEN_FOLDERS for part in parts[:-1]):
        problems.append("belongs in the data folder, which is never committed")
    return [Finding(path, 0, p) for p in problems]


CONFLICT_MARKER = re.compile(r"^(<{7}|>{7}) ")  # left behind by an unfinished merge


def check_text(path: str, text: str) -> list[Finding]:
    """Flag secrets, personal paths, real email addresses and unfinished merges inside a text file."""
    problems: list[Finding] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if CONFLICT_MARKER.match(line):
            problems.append(Finding(path, number, "an unfinished merge (conflict marker)", line[:20]))
        for label, pattern in SECRET_PATTERNS:
            match = pattern.search(line)
            if match:
                problems.append(Finding(path, number, f"looks like a {label}", mask(match.group(0))))
        assign = SECRET_ASSIGNMENT.search(line)
        if assign:
            value = assign.group(1)
            lowered = value.lower()
            looks_real = (
                any(c.isdigit() for c in value)
                and any(c.isalpha() for c in value)
                and not any(h in lowered for h in PLACEHOLDER_HINTS)
                and not any(h in line.lower() for h in PLACEHOLDER_HINTS)
            )
            if looks_real:
                problems.append(Finding(path, number, "looks like a secret value", mask(value)))
        for label, pattern in (
            ("Windows user folder", WINDOWS_PATH),
            ("Mac user folder", MAC_PATH),
            ("Linux home folder", LINUX_PATH),
            ("Windows user folder seen from Linux", WSL_PATH),
            ("removable drive of a named user", MEDIA_PATH),
        ):
            for match in pattern.finditer(line):
                if match.group(1).lower() not in PLACEHOLDER_USERS:
                    problems.append(Finding(path, number, f"personal path ({label})", mask(match.group(0))))
        for word in WORD.findall(line):
            if protected_word(word):
                problems.append(Finding(path, number, "a household name (write User 1 or User 2)", mask(word)))
        for match in EMAIL.finditer(line):
            if match.group(1).lower() not in PLACEHOLDER_EMAIL_DOMAINS:
                problems.append(Finding(path, number, "real-looking email address", mask(match.group(0))))
    return problems


def scan(root: Path) -> list[Finding]:
    """Scan every file in the repository and return everything suspicious."""
    root = Path(root)
    problems: list[Finding] = []
    for path in repo_files(root):
        problems.extend(check_name(path))
        full = root / path
        try:
            with full.open("rb") as handle:
                data = handle.read(MAX_SCAN_BYTES)  # a big file is checked as far as this, not skipped
        except OSError:
            continue
        if data.startswith(SQLITE_MAGIC):
            problems.append(Finding(path, 0, "a database file (its contents say so, whatever its name)"))
            continue
        if b"\0" in data[:8000]:
            continue
        problems.extend(check_text(path, data.decode("utf-8", errors="replace")))
    return problems


THIRD_PARTY_FOLDERS = ("lib", "python")  # inside app/ (Windows, Linux) or Contents/Resources/ (Mac): code we did not write


def is_third_party(path: str) -> bool:
    """True for a file inside a built package's lib or python folder (libraries and the bundled Python)."""
    parts = path.split("/")
    for index, part in enumerate(parts[:-1]):
        if part in ("app", "Resources"):
            return index + 1 < len(parts) - 1 and parts[index + 1] in THIRD_PARTY_FOLDERS
    return False


def scan_package(folder: Path, host_paths: list[str] | None = None) -> list[Finding]:
    """Scan a built package folder (decision 0402): the same checks as the repository for our own files, and for the
    libraries and Python only the ones that cannot be false alarms (database or key files, a SQLite file by its
    contents, and any of `host_paths`, the building computer's own folders, anywhere in a file)."""
    folder = Path(folder)
    wanted = [h.encode() for h in (host_paths or []) if h]
    problems: list[Finding] = []
    for full in sorted(p for p in folder.rglob("*") if p.is_file() and not p.is_symlink()):
        path = full.relative_to(folder).as_posix()
        ours = not is_third_party(path)
        if ours or full.suffix.lower() in FORBIDDEN_SUFFIXES:
            problems.extend(f for f in check_name(path) if ours or "database, key" in f.reason)
        with full.open("rb") as handle:
            data = handle.read(MAX_SCAN_BYTES)
        if data.startswith(SQLITE_MAGIC):
            problems.append(Finding(path, 0, "a database file (its contents say so, whatever its name)"))
            continue
        problems.extend(Finding(path, 0, "a folder of the computer that built it", mask(h.decode()))
                        for h in wanted if h in data)
        if ours and b"\0" not in data[:8000]:
            problems.extend(check_text(path, data.decode("utf-8", errors="replace")))
    return problems


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point; returns 1 when anything suspicious is found."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--package", help="check a built package folder instead of the repository (decision 0402)")
    args = parser.parse_args(argv)
    if args.package:
        problems = scan_package(Path(args.package), [str(Path(args.root))])
    else:
        problems = scan(Path(args.root))
    if problems:
        print("Privacy check FAILED. This repository is public, so none of this may be committed:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("Privacy check passed: no databases, secrets, personal paths or real emails found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
