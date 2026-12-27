"""Two people editing one record (decision 0404): a save from a page opened before somebody else's change is asked about, never silent."""
from __future__ import annotations

import hashlib
import hmac
import json

from flask import current_app, request

from dashboard.core import users
from dashboard.web import display

FIELD = "_opened"  # the form's hidden field: one short mark for each answer, as it was saved when the page opened


def _plain(value):
    """A stored or checked value in one shape, so 2 and 2.0, or links in another order, are the same answer."""
    if value is None or value == "" or value == []:
        return None
    if isinstance(value, (bool, int, float)):
        return float(value)
    if isinstance(value, (list, tuple)):
        return sorted(str(v) for v in value)
    return str(value)


def _answer(store, info, name: str, value):
    """`value` ready to compare. A ledger's tags are typed as names and saved as records, so both become names."""
    column = info.table.columns[name]
    if column.type == "links" and info.table.ledger and name == "tags":
        names = value.get("names") or [] if isinstance(value, dict) else \
            [store.get(display.Formatter(store).target(info, column).name, i, include_deleted=True)["name"] for i in value or []]
        return sorted(n.casefold() for n in names) or None
    return _plain(value)


def _mark(info, record_id, name: str, answer) -> str:
    """A short mark that says whether an answer changed and nothing about what it is: it is keyed with this run's
    own secret, so a private detail that is still closed on the page cannot be guessed from it."""
    words = json.dumps([info.name, record_id, name, answer], ensure_ascii=False)
    return hmac.new(current_app.config["CSRF_TOKEN"].encode(), words.encode(), hashlib.sha256).hexdigest()[:20]


def opened(store, info, record: dict, only=None) -> str:
    """The hidden field's value for a form showing `record` as it is saved now."""
    return " ".join(f"{name}:{_mark(info, record['id'], name, _answer(store, info, name, record.get(name)))}"
                    for name in (only or info.table.columns))


def changed_since(store, info, record: dict, cleaned: dict) -> tuple[list[str], list[str]] | None:
    """What somebody else changed after this form was opened, among the answers it would save: (answers both people
    changed, differently; answers only the other person changed). None when the save would undo nobody's change.

    A form sent without the hidden field is saved as before: every form of ours carries it."""
    marks = dict(part.split(":", 1) for part in request.form.get(FIELD, "").split() if ":" in part)
    both, theirs = [], []
    for name, value in cleaned.items():
        if name not in marks:
            continue
        saved, typed = _answer(store, info, name, record.get(name)), _answer(store, info, name, value)
        if saved == typed or hmac.compare_digest(marks[name].encode(), _mark(info, record["id"], name, saved).encode()):
            continue  # already the same, or nobody else touched it
        untouched = hmac.compare_digest(marks[name].encode(), _mark(info, record["id"], name, typed).encode())
        (theirs if untouched else both).append(name)
    return (both, theirs) if both or theirs else None


def who(store, info, record_id: int) -> str:
    """Who made the latest change, when it can be told: a person who signed in, a connection or a sync."""
    entries = store.history(info.name, record_id)
    actor = entries[-1]["actor"] if entries else "person"
    name = display.actor_text(actor, store.conn)
    return "This record was changed" if name in ("You", users.BEFORE_SIGN_IN, "The program") else f"{name} changed this record"


def merge(store, info, record: dict, cleaned: dict, raw: dict, found: tuple[list[str], list[str]]) -> tuple[dict, dict]:
    """(the form's answers, the question's words): what this person typed, with the other person's answers put in
    wherever this person had changed nothing. A private saved answer is never written on the page."""
    both, theirs = found
    formatter, raw = display.Formatter(store), dict(raw)
    raw["_keep_private"] = list(raw.get("_keep_private") or [])

    def text(name, value):
        if isinstance(value, dict):
            return ", ".join(value.get("names") or [])
        return formatter.text(info, info.table.columns[name], value)

    for name in theirs:
        column, value = info.table.columns[name], record.get(name)
        if column.sensitive and value not in (None, "", []):
            raw[name] = ""
            raw["_keep_private"].append(name)  # closed again: Show reads the saved one
        elif column.type == "boolean":
            raw[name] = "" if value is None else ("yes" if value else "no" if column.required_when else "")
        elif isinstance(cleaned.get(name), dict):
            raw[name] = text(name, value)  # tags are typed as names
        else:
            raw[name] = display.input_value(column, value)
    rows = [{"name": n, "label": display.column_label(info, info.table.columns[n]),
             "private": info.table.columns[n].sensitive,
             "saved": None if info.table.columns[n].sensitive else text(n, record.get(n)),
             "typed": None if info.table.columns[n].sensitive else text(n, cleaned[n])} for n in both]
    return raw, {"who": who(store, info, record["id"]), "both": rows,
                 "theirs": [display.column_label(info, info.table.columns[n]) for n in theirs]}
