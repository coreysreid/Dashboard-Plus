"""Notes on charts (decision 0214): a household's own dated notes about one record, drawn on every chart of that record and listed beside it; a note can ask for its days to be left out of Analysis (decision 0218); a record's first entries, like a new food, asked about beside a shift (decision 0268); entries such as a vet visit marked on the record's charts in the module's own words (decision 0288)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from dashboard.core import daily, db
from dashboard.core.schema import target_table


@dataclass
class Note:
    """One note: the table and record it is kept in, the first and last day it is about, and its words."""
    table: str
    id: int
    start: date
    end: date
    text: str
    leave_out: bool = False  # the household asked for these days to be left out of Analysis (decision 0218)
    entry: bool = False  # not a note: the first entry of its kind for the record, in the program's words (0268)
    event: bool = False  # not a note: an entry such as a vet visit, in the module's own words (decision 0288)

    @property
    def one_day(self) -> bool:
        return self.start == self.end


def tables_for(registry: dict, subject_table: str) -> list:
    """The tables holding notes about records of `subject_table`, such as a pet's notes for pets."""
    found = []
    for info in registry.values():
        rule = info.table.chart_note
        if rule and target_table(info.module.name, info.table.columns[rule["per"]]) == subject_table:
            found.append(info)
    return sorted(found, key=lambda info: info.name)


def _day(text) -> date | None:
    try:
        return date.fromisoformat(str(text)[:10])
    except ValueError:
        return None


def notes(conn, registry: dict, subject_table: str, subject_id: int, start: str | None = None,
          end: str | None = None) -> list[Note]:
    """Every accepted, undeleted note about one record that touches the days from `start` to `end` (each optional,
    YYYY-MM-DD), oldest first. A note whose last day is before its first is read as one day: the form refuses it,
    but nothing here assumes the form was used."""
    found: list[Note] = []
    for info in tables_for(registry, subject_table):
        rule = info.table.chart_note
        to = rule.get("to")
        last = f"COALESCE({to}, {rule['from']})" if to else rule["from"]
        clause, params = "", [subject_id]
        if start:
            clause, params = clause + f" AND {last} >= ?", params + [start]
        if end:
            clause, params = clause + f" AND {rule['from']} <= ?", params + [end]
        leave = f"{rule['leave_out']}" if rule.get("leave_out") else "0"
        select = (f"SELECT id, {rule['from']} AS first, {last} AS last, {rule['note']} AS words, "
                  f"COALESCE({leave}, 0) AS leave_out, {rule['per']} AS _per FROM {info.name} "
                  f"WHERE deleted_at IS NULL AND review_status = 'confirmed'")
        if db.keeps_reads(conn):  # every record's notes in one question, this record's kept (decision 0225)
            rows = [r for r in db.kept_rows(conn, select + clause + " ORDER BY id", params[1:])
                    if r["_per"] is not None and str(r["_per"]) == str(subject_id)]
        else:
            rows = conn.execute(select + f" AND {rule['per']} = ?{clause}", params)
        for row in rows:
            first, final = _day(row["first"]), _day(row["last"])
            if first is None:
                continue
            if final is None or final < first:
                final = first
            found.append(Note(info.name, row["id"], first, final, " ".join(str(row["words"] or "").split()),
                              bool(row["leave_out"])))
    return sorted(found, key=lambda n: (n.start, n.end, n.table, n.id))


def add_link(registry: dict, subject_table: str, subject_id: int) -> str | None:
    """Where "Add a note to this chart" goes: the first notes table's own form, with the record filled in."""
    holders = tables_for(registry, subject_table)
    if not holders:
        return None
    info = holders[0]
    return f"/t/{info.name}/new?{info.table.chart_note['per']}={int(subject_id)}"


def entries(conn, registry: dict, subject_table: str, subject_id: int, start: str, end: str) -> list[Note]:
    """The first entry of each value for one record (decision 0268), such as a pet's first feeding of each food, on
    the household's days from `start` to `end` (YYYY-MM-DD), oldest first. Values are compared ignoring case and
    spaces, and every accepted entry before `start` counts, so a food fed last year is never new again. Each is a
    one-day Note whose words are the program's, never the household's own note."""
    found: list[Note] = []
    zone = daily.household_zone(conn)
    for info in sorted(registry.values(), key=lambda i: i.name):
        rule = info.table.near_shift
        if not rule or target_table(info.module.name, info.table.columns[rule["per"]]) != subject_table:
            continue
        seen: set[str] = set()
        rows = conn.execute(f"SELECT id, {rule['when']} AS happened, {rule['first']} AS what FROM {info.name} "
                            f"WHERE deleted_at IS NULL AND review_status = 'confirmed' AND {rule['per']} = ? "
                            f"AND {rule['when']} IS NOT NULL ORDER BY {rule['when']}, id", (subject_id,))
        for row in rows:
            words = " ".join(str(row["what"] or "").split())
            if not words or words.casefold() in seen:
                continue
            seen.add(words.casefold())
            try:
                day = date.fromisoformat(daily.local_day(row["happened"], zone))
            except ValueError:
                continue
            if start <= day.isoformat() <= end:
                found.append(Note(info.name, row["id"], day, day, f"{rule['entry']} “{words}”", entry=True))
    return sorted(found, key=lambda n: (n.start, n.table, n.id))


def events(conn, registry: dict, subject_table: str, subject_id: int, start: str | None = None,
           end: str | None = None) -> list[Note]:
    """Every accepted, undeleted entry declared with `chart_event` (decision 0288) about one record on the days from
    `start` to `end` (each optional, YYYY-MM-DD), oldest first, such as a pet's vet visits. Each is a one-day Note in
    the module's own words ("Vet visit"), never what the entry says, so it is not a note and Analysis never reads it."""
    found: list[Note] = []
    for info in sorted(registry.values(), key=lambda i: i.name):
        rule = info.table.chart_event
        if not rule:
            continue
        first, _, through = rule["per"].partition(".")
        link = info.table.columns[first]
        if through:  # one step through a list of the same module, like a service to its vehicle (decision 0289)
            via = target_table(info.module.name, link)
            column = registry[via].table.columns[through]
            join = (f" JOIN {via} AS v ON v.id = e.{first} AND v.deleted_at IS NULL "
                    f"AND v.review_status = 'confirmed'")
            if target_table(info.module.name, column) != subject_table:
                continue
            whose = f"v.{through}"
        else:
            if target_table(info.module.name, link) != subject_table:
                continue
            join, whose = "", f"e.{first}"
        clause, params = "", [subject_id]
        if start:
            clause, params = clause + f" AND e.{rule['when']} >= ?", params + [start]
        if end:
            clause, params = clause + f" AND e.{rule['when']} <= ?", params + [end]
        rows = conn.execute(f"SELECT e.id, e.{rule['when']} AS day FROM {info.name} AS e{join} WHERE e.deleted_at IS "
                            f"NULL AND e.review_status = 'confirmed' AND {whose} = ?{clause} "
                            f"ORDER BY e.{rule['when']}, e.id", params)
        for row in rows:
            day = _day(row["day"])
            if day is not None:
                found.append(Note(info.name, row["id"], day, day, rule["words"], event=True))
    return sorted(found, key=lambda n: (n.start, n.table, n.id))
