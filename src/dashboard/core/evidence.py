"""Completion evidence (decision 0163): a Last done date that no recorded entry backs is shown as not confirmed.

An action such as Mark done declares `latest = { date = "done_on", into = "last_done" }`: it adds a dated entry
(Work done) and copies its day into the record. The record's form can still change that date by hand, to note
older knowledge, so the two can disagree. Nothing is changed or made up here: the words are worked out each time
from what is saved, so Undo, a backdated entry or a corrected date change them at once.
"""
from __future__ import annotations

from dashboard.core import dates
from dashboard.core.records import Records, TableInfo
from dashboard.core.schema import table_name

NOT_CONFIRMED, LATER = "not confirmed", "a later entry is recorded"


def _rules(info: TableInfo):
    """(column, added table name, link, date column, fixed values) for each action that fills in a date here."""
    for action in info.table.actions:
        adds, latest = action.get("adds"), action.get("latest")
        if adds and latest and latest.get("into"):
            yield latest["into"], table_name(info.module.name, adds["table"]), adds["link"], latest["date"], \
                adds.get("values") or {}


def columns(info: TableInfo) -> set[str]:
    """The record's columns whose dates an action records, such as Last done."""
    return {rule[0] for rule in _rules(info)}


def check(store: Records, info: TableInfo, record: dict) -> dict[str, tuple[str, str]]:
    """{column: (short words, full words)} for each such date that the recorded entries do not back.

    No live entry dated that day: "not confirmed" and "Not confirmed: no Work done entry on this day.". A later
    entry is named too, so a date typed over an older one is noticed. An empty dict when all agree."""
    found: dict[str, tuple[str, str]] = {}
    for column, added, link, day_col, fixed in _rules(info):
        value = record.get(column)
        other = store.registry.get(added)
        if not value or other is None or column in found:
            continue
        day = str(value)[:10]
        where = " AND ".join([f"{link} = ?", "deleted_at IS NULL"] + [f"{k} = ?" for k in fixed])
        params = [record["id"], *fixed.values()]
        title = other.table.title
        same = store.conn.execute(f"SELECT 1 FROM {added} WHERE {where} AND {day_col} = ? LIMIT 1",
                                  (*params, day)).fetchone()
        later = store.conn.execute(f"SELECT MAX({day_col}) FROM {added} WHERE {where} AND {day_col} > ?",
                                   (*params, day)).fetchone()[0]
        words = []
        if same is None:
            words.append(f"Not confirmed: no {title} entry on this day.")
        if later:
            words.append(f"{title} has a later entry, on {dates.show(later, dates.household_style(store.conn))}.")
        if words:
            found[column] = (NOT_CONFIRMED if same is None else LATER, " ".join(words))
    return found
