"""Is my data healthy? (decision 0382): the checks on the data file, links, counts, backups and History, run in plain words, remembered with the day, and the two safe repairs (rebuild the indexes, make a backup now)."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from dashboard.core import backups, restore, settings

LAST = "integrity.last"  # the result of the last check: its day, its time and what it found
HISTORY_TABLE = "core__integrity"  # the name a repair's History line carries
STALE_DAYS = 3  # a backup older than this is a warning
OK, WARNING, PROBLEM = "ok", "warning", "problem"

# What each check looks at, in plain words, in the order the page lists them.
WHAT = {"opens": "Your data file opens and passes its own check.",
        "indexes": "The quick-find lists inside it match your records.",
        "links": "Every link between lists points at a record that is there.",
        "counts": "Every list can be opened and counted.",
        "backups": f"A backup was made in the last {STALE_DAYS} days.",
        "history": "History can be read, and every line says when and who made the change."}


@dataclass
class Check:
    key: str
    state: str
    words: str  # what was found, in plain words
    detail: str = ""  # the technical lines, shown at Advanced
    fix: str | None = None  # a key of FIXES, when a safe repair exists
    quiet: bool = False  # worth saying on the page but not worth an alert on Home


@dataclass
class Report:
    checks: list[Check] = field(default_factory=list)
    day: str = ""
    at: str = ""

    @property
    def state(self) -> str:
        states = {c.state for c in self.checks}
        return PROBLEM if PROBLEM in states else WARNING if WARNING in states else OK

    @property
    def home_state(self) -> str:
        """What Home is told: as `state`, leaving out what is only worth saying on the page."""
        states = {c.state for c in self.checks if not c.quiet}
        return PROBLEM if PROBLEM in states else WARNING if WARNING in states else OK

    @property
    def problems(self) -> list[Check]:
        return [c for c in self.checks if c.state != OK]


# What a repair does, shown before anything happens (decision 0382). Each is harmless: no record changes.
FIXES = {"indexes": {"button": "Rebuild the quick-find lists",
                     "preview": "This rebuilds the quick-find lists inside your data file from your records. No record, "
                                "date or note is changed. A backup is made first, and a line is added to History.",
                     "undo": "Nothing of yours changes, so there is nothing to undo. The backup made first can be restored "
                             "from Settings if you ever want the file as it was."},
         "backups": {"button": "Make a backup now",
                     "preview": "This makes a copy of your data now, in the same places as the daily backup. A line is "
                                "added to History.",
                     "undo": "A backup only adds a copy. You can delete it from the backups folder if you do not want it."}}


def run(conn: sqlite3.Connection, data_dir: Path | None, registry: dict, today: date, count: bool = True) -> Report:
    """Every check, now. Reads only; nothing is written. Home's daily check passes count=False, which only looks that each list is there."""
    lines = [r[0] for r in conn.execute("PRAGMA integrity_check(50)").fetchall()]
    bad = [line for line in lines if line != "ok"]
    index_lines = [line for line in bad if "index" in line.lower()]
    file_lines = [line for line in bad if line not in index_lines]
    checks = [
        Check("opens", PROBLEM if file_lines else OK,
              "The data file did not pass its own check. Restore a recent backup from Settings, then ask for help."
              if file_lines else "Opens and passes its own check.", "\n".join(file_lines)),
        Check("indexes", PROBLEM if index_lines else OK,
              "A quick-find list does not match your records. Rebuilding it is safe." if index_lines
              else "All match.", "\n".join(index_lines), "indexes" if index_lines else None),
        _links(conn, registry), _counts(conn, registry, count), _backups(data_dir, today), _history(conn)]
    return Report(checks, today.isoformat(), datetime.now().strftime("%d %b %Y %H:%M"))


def _links(conn, registry: dict) -> Check:
    rows = conn.execute("PRAGMA foreign_key_check").fetchall()
    if not rows:
        return Check("links", OK, "All link to a record that is there.")
    tables: dict[str, int] = {}
    for row in rows:  # a list this person may not see is counted and never named (decisions 0375 and 0387)
        name = row[0] if row[0] in registry else "elsewhere in the data file"
        tables[name] = tables.get(name, 0) + 1
    return Check("links", PROBLEM, f"{len(rows)} link{'s' if len(rows) != 1 else ''} point at a record that is not there. "
                 "Nothing is changed for you: restore a recent backup from Settings, or ask for help.",
                 "\n".join(f"{name}: {n}" for name, n in sorted(tables.items())))


def _counts(conn, registry: dict, count: bool) -> Check:
    if not count:  # one question instead of one for each list
        have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        found = {name: (0 if name in have else None) for name in registry}
    else:
        found = restore.counts(conn, list(registry))
    missing = sorted(name for name, n in found.items() if n is None)
    if missing:
        return Check("counts", PROBLEM, f"{len(missing)} list{'s' if len(missing) != 1 else ''} could not be opened.",
                     "\n".join(missing))
    return Check("counts", OK, f"{len(found)} list{'s' if len(found) != 1 else ''} counted.",
                 "\n".join(f"{name}: {n}" for name, n in sorted(found.items())))


def _backups(data_dir: Path | None, today: date) -> Check:
    newest = backups.latest(data_dir) if data_dir is not None else None
    if newest is None:
        return Check("backups", WARNING, "No backup has been made yet.", "", "backups", quiet=True)  # a new household has none until the first day ends
    name, when = newest
    age = (today - when.date()).days
    if age > STALE_DAYS:
        return Check("backups", WARNING, f"The last backup was {age} days ago.", f"{name}, made {when:%d %b %Y %H:%M}", "backups")
    return Check("backups", OK, "The last backup is recent." if age else "A backup was made today.", f"{name}, made {when:%d %b %Y %H:%M}")


def _history(conn) -> Check:
    try:
        total = conn.execute("SELECT COUNT(*) FROM core__audit").fetchone()[0]
        broken = conn.execute("SELECT COUNT(*) FROM core__audit WHERE at IS NULL OR at = '' OR actor IS NULL OR actor = '' "
                              "OR (before IS NOT NULL AND NOT json_valid(before)) "
                              "OR (after IS NOT NULL AND NOT json_valid(after))").fetchone()[0]
    except sqlite3.Error:
        return Check("history", PROBLEM, "History could not be read. Restore a recent backup from Settings, then ask for help.")
    if broken:
        return Check("history", PROBLEM, f"{broken} line{'s' if broken != 1 else ''} of History cannot be read. Nothing is "
                     "changed for you: restore a recent backup from Settings, or ask for help.", f"{broken} of {total} lines")
    return Check("history", OK, "History reads cleanly.", f"{total} lines")


# ----- remembering, and the alert on Home ---------------------------------------------------------------------------

def remember(conn: sqlite3.Connection, report: Report) -> None:
    """Keep the result and the day it was found, for the page's first line and for Home."""
    settings.put(conn, LAST, {"day": report.day, "at": report.at, "state": report.home_state,
                              "found": [{"key": c.key, "state": c.state} for c in report.problems if not c.quiet]})


def last(conn: sqlite3.Connection) -> dict | None:
    saved = settings.get(conn, LAST)
    return saved if isinstance(saved, dict) and saved.get("state") in (OK, WARNING, PROBLEM) else None


def alert(conn: sqlite3.Connection, data_dir: Path | None, registry: dict, today: date) -> dict | None:
    """What Home shows: None when all is well, else {"state": "problem" | "warning", "word": ..}. The check runs again
    at most once a day; the page runs it every time it is opened."""
    saved = last(conn)
    if saved is None or saved.get("day") != today.isoformat():
        try:
            report = run(conn, data_dir, registry, today, count=False)
            remember(conn, report)
            saved = last(conn)
        except sqlite3.Error:
            return {"state": PROBLEM, "word": "Problem"}
    if saved is None or saved["state"] == OK:
        return None
    return {"state": saved["state"], "word": "Problem" if saved["state"] == PROBLEM else "Check"}


# ----- the two safe repairs ------------------------------------------------------------------------------------------

def repair(conn: sqlite3.Connection, key: str, data_dir: Path, extra_dir: Path | None, actor: str, today: date) -> str:
    """Do one repair, with a backup first and a History line after. Returns what was done, in words."""
    if key not in FIXES:
        raise ValueError("There is no such repair.")
    if key == "indexes":
        try:
            backups.before_repair(data_dir, extra_dir)
            safe = " A backup was made first."
        except Exception:  # a file with a damaged index can fail the copy's own check; rebuilding changes no record
            safe = " A backup could not be made first, and no record was touched."
        conn.execute("REINDEX")
        done = "The quick-find lists were rebuilt." + safe
    else:
        made = backups.daily(data_dir, extra_dir, today=today) or backups.on_close(data_dir, extra_dir)
        done = "A backup was made." if made else "A backup could not be made."
    conn.execute("INSERT INTO core__audit (at, actor, action, table_name, record_id, before, after) VALUES (?, ?, ?, ?, 0, NULL, ?)",
                 (settings.now(), actor, "repair", HISTORY_TABLE, json.dumps({"repair": key, "done": done})))
    conn.commit()
    return done
