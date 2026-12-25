"""Read or Edit for the whole app (decision 0382): one choice per person, or per household while nobody signs in, that starts in Edit."""
from __future__ import annotations

import re
import sqlite3

from dashboard.core import settings

READ, EDIT = "read", "edit"
HOUSEHOLD = "household"
# The only things that may be sent from a page in Read. None of them changes a record: they show a private detail
# the person pressed Show for, open a print sheet, save the display choice itself, sign in, lock, or make an export.
SAFE_POSTS = (r"/settings/read-edit", r"/whats-new/dismiss", r"/settings/detail/.*", r"/settings/text-size", r".*/show", r"/t/[^/]+/\d+/reveal", r"/t/[^/]+/total",
              r"/recent", r"/sheet/.+", r"/sign-in.*", r"/unlock", r"/report", r"/settings/export", r"/settings/usefulness",
              r"/settings/encryption/lock", r"/settings/backups/[^/]+/[^/]+/open",
              # Show on a page of its own address (decision 0387): the same page, with what waited behind Show.
              r"/bars/[^/]+/[^/]+", r"/calendar/[^/]+", r"/daily/[^/]+", r"/timeline/[^/]+/\d+", r"/clinic/\d+",
              r"/ledger/[^/]+", r"/ledger/[^/]+/(account/\d+|month|plan|year|money-back/\d+)",
              r"/shared-with-me/show/.+", r"/views/\d+/print", r"/settings/export/health")


def _key(person: str | None) -> str:
    return f"read_edit.person.{person}" if person else f"read_edit.{HOUSEHOLD}"


def mode(conn: sqlite3.Connection, person: str | None = None) -> str:
    """This person's choice. Nothing saved means Edit, as the program always worked."""
    return READ if settings.get(conn, _key(person)) == READ else EDIT


def choose(conn: sqlite3.Connection, person: str | None, wanted: str) -> str:
    """Save Read or Edit for this person."""
    if wanted not in (READ, EDIT):
        raise ValueError("Choose Read or Edit.")
    settings.put(conn, _key(person), wanted)
    return wanted


def may_send(path: str) -> bool:
    """Whether a form sent to this address is allowed while in Read."""
    return any(re.fullmatch(p, path) for p in SAFE_POSTS)
