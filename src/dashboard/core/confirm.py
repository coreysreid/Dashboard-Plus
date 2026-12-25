"""Gentle checks before a form saves, like an odometer reading lower than the last one: shown, never a block (0111).

A table declares them as `[[tables.<t>.confirm]]` in tables.toml. Each compares the record being saved with the
nearest other record of the same subject (`per`) before it in `order`, oldest first with the record number as the
tie-breaker, and only among records with the same `among` value. "lower" also looks at the nearest record after
it, so a reading typed in late is checked both ways. "linked" (decision 0165) compares the record's own choice with
what the record it links to says, or the nearest record that one is inside. "past" (decision 0385) is asked when a
saved plan is changed with a first day before today. Nothing is worked out, changed or
refused here: the form says the sentence and offers Go back or Save as entered.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from datetime import date

from dashboard.core.records import TableInfo
from dashboard.core.schema import target_table


@dataclass
class Warning:
    key: str
    column: str  # the field the sentence is about, so the form can take the person back to it
    message: str
    token: str  # what was checked; Save as entered carries it, so a changed value is checked again
    keep: str | None = None  # the household's words for Save as entered, such as "Keep this as another dose" (0120)
    clear: tuple[str, str] | None = None  # (rule key, button words) when the person may clear old details (0174)


def _neighbour(conn: sqlite3.Connection, info: TableInfo, rule: dict, record: dict, record_id: int | None,
               after: bool) -> dict | None:
    order, per = rule["order"], rule["per"]
    mine = record_id if record_id is not None else 2 ** 62  # a new record comes after every saved one that day
    sign, direction = (">", "ASC") if after else ("<", "DESC")
    clause, params = "", [record[per], record[order], record[order], mine]
    if rule.get("among"):
        clause, params = f" AND {rule['among']} IS ?", params + [record.get(rule["among"])]
    row = conn.execute(
        f"SELECT * FROM {info.name} WHERE deleted_at IS NULL AND {per} = ? AND {rule['column']} IS NOT NULL "
        f"AND ({order} {sign} ? OR ({order} = ? AND id {sign} ?)){clause} "
        f"ORDER BY {order} {direction}, id {direction} LIMIT 1", params).fetchone()
    return dict(row) if row else None


def _linked_value(conn: sqlite3.Connection, info: TableInfo, rule: dict, linked_id) -> object:
    """What the linked record says in `reads`, or else the nearest record it is inside (at most 50 steps up)."""
    table = target_table(info.module.name, info.table.columns[rule["link"]])
    seen, current = set(), linked_id
    while current is not None and current not in seen and len(seen) < 50:
        seen.add(current)
        inside = f", {rule['inside']} AS _inside" if rule.get("inside") else ""
        row = conn.execute(f"SELECT {rule['reads']} AS _reads{inside} FROM {table} WHERE id = ? AND deleted_at IS NULL",
                           (current,)).fetchone()
        if row is None:
            return None
        if row["_reads"] not in (None, ""):
            return row["_reads"]
        current = row["_inside"] if rule.get("inside") else None
    return None


def _linked(conn: sqlite3.Connection, info: TableInfo, rule: dict, record: dict) -> Warning | None:
    """A "linked" check (decision 0165): this record's choice is one of `values` while what it links to says one of
    `match`. A blank on either side says nothing."""
    if record.get(rule["column"]) not in rule["values"] or record.get(rule["link"]) in (None, ""):
        return None
    value = _linked_value(conn, info, rule, record[rule["link"]])
    if value not in rule["match"]:
        return None
    checked = f"{record[rule['column']]}@{record[rule['link']]}@{value}"
    return Warning(rule["key"], rule["column"], rule["message"],
                   f"{rule['key']}-{hashlib.sha256(checked.encode()).hexdigest()[:16]}")


def _saved_choice(conn: sqlite3.Connection, info: TableInfo, rule: dict, record_id: int | None):
    row = conn.execute(f"SELECT {rule['column']}, updated_at FROM {info.name} WHERE id = ?",
                       (record_id,)).fetchone() if record_id is not None else None
    return (row[0], row[1]) if row else (None, None)


def _reverted(conn: sqlite3.Connection, info: TableInfo, rule: dict, record: dict, record_id: int | None):
    """A "reverted" check (decision 0174): the saved choice was in `was`, the new one is in `now`, and a column in
    `clear` still holds something. Nothing is said when the form already blanked them, and the sentence never
    names a value. Only an edit of a saved record is asked: a new or suggested record has no earlier state."""
    saved, stamp = _saved_choice(conn, info, rule, record_id)
    if saved not in rule["was"] or record.get(rule["column"]) not in rule["now"]:
        return None
    if all(record.get(c) in (None, "") for c in rule["clear"]):
        return None
    checked = f"{rule['key']}@{record_id}@{stamp}"
    return Warning(rule["key"], rule["clear"][0], rule["message"],
                   f"{rule['key']}-{hashlib.sha256(checked.encode()).hexdigest()[:16]}", rule["keep"],
                   (rule["key"], rule["clear_words"]))


def _past(conn: sqlite3.Connection, info: TableInfo, rule: dict, record: dict, record_id: int | None) -> Warning | None:
    """A "past" check (decision 0385): a saved plan's first day, or something else in the plan, is changed and the
    first day is before today. A new plan has nothing earlier to keep, so it is not asked."""
    first = record.get(rule["column"])
    if record_id is None or first in (None, "") or str(first)[:10] >= date.today().isoformat():
        return None
    names = [rule["column"], *rule["with"]]
    saved = conn.execute(f"SELECT {', '.join(names)}, updated_at FROM {info.name} WHERE id = ?", (record_id,)).fetchone()
    if saved is None or all(saved[n] == record.get(n) for n in names):
        return None
    checked = "@".join(str(v) for v in [record_id, saved["updated_at"], *(record.get(n) for n in names)])
    return Warning(rule["key"], rule["column"], rule["message"],
                   f"{rule['key']}-{hashlib.sha256(checked.encode()).hexdigest()[:16]}", rule["keep"])


def apply_clears(conn: sqlite3.Connection, info: TableInfo, record: dict, values: dict, chosen) -> None:
    """When the person pressed the Clear button of a "reverted" check, blank its columns in `values`, even a
    private one they did not open. The saved values stay in the record's history (decision 0174)."""
    for rule in info.table.confirm:
        if rule["when"] != "reverted" or rule["key"] not in set(chosen or ()):
            continue
        saved, _ = _saved_choice(conn, info, rule, record["id"])
        if saved in rule["was"] and values.get(rule["column"]) in rule["now"]:
            for column in rule["clear"]:
                values[column] = ""


def warnings(conn: sqlite3.Connection, info: TableInfo, record: dict, record_id: int | None = None,
             words=lambda column, value: str(value)) -> list[Warning]:
    """The sentences to show before saving `record` (every field, as it would be saved). `words(column, value)`
    turns a stored value into the words a person reads, for a sentence's {before}."""
    found = []
    for rule in info.table.confirm:
        if rule["when"] == "reverted":
            warning = _reverted(conn, info, rule, record, record_id)
            if warning is not None:
                found.append(warning)
            continue
        if rule["when"] == "past":
            warning = _past(conn, info, rule, record, record_id)
            if warning is not None:
                found.append(warning)
            continue
        if rule["when"] == "linked":
            if record_id is not None:  # asked when the choice or the link is saved or changed, not on every edit
                saved = conn.execute(f"SELECT {rule['column']}, {rule['link']} FROM {info.name} WHERE id = ?",
                                     (record_id,)).fetchone()
                if saved is not None and all(saved[k] == record.get(k) for k in (rule["column"], rule["link"])):
                    continue
            warning = _linked(conn, info, rule, record)
            if warning is not None:
                found.append(warning)
            continue
        name = rule["column"]
        if any(record.get(k) in (None, "") for k in (name, rule["per"], rule["order"])):
            continue
        value = record[name]
        checked = f"{value}@{record[rule['order']]}@{record[rule['per']]}@{record.get(rule.get('among') or '')}"
        token = f"{rule['key']}-{hashlib.sha256(checked.encode()).hexdigest()[:16]}"
        before = _neighbour(conn, info, rule, record, record_id, after=False)
        if rule["when"] == "different":
            if before is not None and before[name] != value:
                column = info.table.columns[name]
                found.append(Warning(rule["key"], name, rule["message"].replace("{before}", words(column, before[name])),
                                     token))
            continue
        if before is not None and value < before[name]:
            found.append(Warning(rule["key"], name, rule["message"], token))
            continue
        later = _neighbour(conn, info, rule, record, record_id, after=True)
        if later is not None and value > later[name]:
            found.append(Warning(rule["key"], name, rule["later"], token))
    return found


def for_suggestion(store, info: TableInfo, values: dict, words=lambda column, value: str(value)) -> list[Warning]:
    """The same gentle checks for a suggested or imported new record on Review (decision 0162), so a helper's lower
    odometer reading is questioned as the person's own form would question it. A suggestion that points at a record
    not added yet, or that cannot be read as it is, has nothing to compare with and is checked when it is added."""
    if not info.table.confirm:
        return []
    from dashboard.core.records import ValidationError
    try:
        cleaned = store.clean(info, values, creating=True)
    except (ValidationError, TypeError, ValueError):
        return []
    return _on_review(store, info, cleaned, None, warnings(store.conn, info, cleaned, None, words))


def for_change(store, info: TableInfo, record_id: int, values: dict,
               words=lambda column, value: str(value)) -> list[Warning]:
    """The same gentle checks for a helper's suggested change to a record already there (decision 0173): the record
    as it would be saved, compared with its neighbours but never with itself, exactly as the person's own edit form
    compares it. Nothing that cannot be read as it is is asked here; it is checked again when accepted."""
    if not info.table.confirm:
        return []
    from dashboard.errors import PlainError  # a ValidationError, or a record that is gone
    try:
        current = store.get(info.name, record_id)
        record = dict(current, **store.clean(info, values, creating=False))
    except (PlainError, TypeError, ValueError):
        return []
    return _on_review(store, info, record, record_id, warnings(store.conn, info, record, record_id, words))


def _on_review(store, info: TableInfo, cleaned: dict, record_id: int | None, found: list[Warning]) -> list[Warning]:
    """Warnings with tokens for Save as entered on Review."""
    if not found:
        return []
    # Save as entered on Review answers these readings as they are now (from Lane B's helper_review proposal): the
    # token also names the earlier and later records compared and their last change, so if one of them is edited
    # after Review was opened, the old choice no longer counts and the person is asked again.
    context = []
    for rule in info.table.confirm:
        if rule["when"] in ("linked", "past"):  # its token already names everything it looked at
            continue
        if any(cleaned.get(k) in (None, "") for k in (rule["column"], rule["per"], rule["order"])):
            continue
        rows = [_neighbour(store.conn, info, rule, cleaned, record_id, after=later) for later in (False, True)]
        context.append([rule["key"], [[r.get(k) for k in ("id", "updated_at", rule["order"], rule["column"])]
                                      if r else None for r in rows]])
    seen = json.dumps(context, sort_keys=True, default=str)
    for warning in found:
        warning.token = f"review-{hashlib.sha256(f'{warning.token}|{seen}'.encode()).hexdigest()[:24]}"
    return found


def unconfirmed(found: list[Warning], confirmed) -> list[Warning]:
    """The warnings Save as entered has not yet answered for these exact values."""
    said = {token for value in (confirmed or ()) for token in str(value).split()}
    return [w for w in found if w.token not in said]
