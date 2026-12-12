"""Read a spreadsheet saved as CSV, match its columns to a table's fields, and check every row before it goes to Review.

Nothing here writes a record. The dry run uses the same checks a helper's suggestion gets (Records.check_create),
inside a transaction that is always rolled back; rows that pass are staged by proposals.stage_import and added only
when a person accepts them on Review (decision 0080). The file itself is never written anywhere.
"""
from __future__ import annotations

import csv
import json
import io
import re
from dataclasses import dataclass, field

from dashboard.core import dates, fraud_guard, naming
from dashboard.core.modules import Column
from dashboard.core.proposals import HIDDEN_CHARACTERS
from dashboard.core.records import Records, TableInfo
from dashboard.core.schema import target_table
from dashboard.errors import PlainError

MAX_BYTES = 1_000_000
MAX_ROWS = 2000
LIMIT_TEXT = "1 MB"
SEVERAL = ";"  # separates names in a column that links to several records
PATH_PARTS = re.compile(r"\s*[›>]\s*")
THOUSANDS = re.compile(r"^[+-]?\d{1,3}(,\d{3})+(\.\d+)?$")
CURRENCY = re.compile(r"^([+-]?)\s*[$£€¥]\s*")
QUESTION_WORDS = ("is ", "must ", "has ", "points ", "can't ", "cannot ", "matches ", "uses ", "contains ")


class NoMatch(ValueError):
    """A link value that names nothing: `text` is the value as typed."""

    def __init__(self, message: str, text: str):
        super().__init__(message)
        self.text = text


class FileProblem(PlainError):
    """The whole file cannot be used, with the plain reason (too large, not UTF-8, a broken quote)."""


@dataclass
class Sheet:
    """A parsed CSV: its headings and each data row with its spreadsheet row number (the heading row is row 1)."""
    headers: list[str]
    rows: list[tuple[int, list[str]]]
    delimiter: str


@dataclass
class DateOrder:
    """How one date column's short dates are read. `style` is DAY_FIRST or MONTH_FIRST, or None while the person
    still has to say; `how` is "found" (another row in the column shows the order), "asked" (the person said) or
    "ask" (nothing in the column shows it); `proof` is the cell that shows it, as typed."""
    label: str
    style: str | None
    how: str
    proof: str = ""
    mixed: bool = False


@dataclass
class DryRun:
    """What would happen: rows ready to send (row number, values) and rows that need fixing (row number, reasons).

    Three things the person should see before sending (decisions 0094 and 0180): `same_name` maps a ready row to what
    already uses its name (a record, a row waiting on Review or an earlier row of the file, decision 0206),
    `date_orders` says for each date column whether it is read day first or month first (and why, or that the person
    must say), and `unmatched` maps a link field to the (row, text) of every value that matched nothing."""
    ready: list[tuple[int, dict]] = field(default_factory=list)
    problems: list[tuple[int, list[str]]] = field(default_factory=list)
    same_name: dict[int, str] = field(default_factory=dict)
    date_orders: dict[str, "DateOrder"] = field(default_factory=dict)
    unmatched: dict[str, list[tuple[int, str]]] = field(default_factory=dict)


# ----- reading the file ---------------------------------------------------------------------------------

def decode(data: bytes) -> str:
    """The file's text, or FileProblem. UTF-8 with or without a byte order mark.

    The one thing replaced is a full card number (decision 0141): it becomes "[card number left out]" at once, so it
    never reaches a page, the browser or Review, and the row holding it is refused with what to write instead."""
    if len(data) > MAX_BYTES:
        raise FileProblem(f"This file is {len(data) / 1_000_000:.1f} MB. The limit is {LIMIT_TEXT}: "
                          f"split it into smaller files and import each one.")
    if not data.strip():
        raise FileProblem("This file is empty.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise FileProblem("This file is not saved as UTF-8 text, so some letters could be read wrongly. "
                          "In your spreadsheet choose Save As, then \"CSV UTF-8\", and try again.") from None
    return fraud_guard.leave_out_cards(text)


def _delimiter(text: str) -> str:
    """Comma or semicolon, whichever the heading row uses more (spreadsheets set to a comma decimal use ;)."""
    first = text.split("\n", 1)[0]
    return ";" if first.count(";") > first.count(",") else ","


def parse(text: str) -> Sheet:
    """Headings and rows of a CSV text. Quoted commas, quoted line breaks, CRLF and LF are all understood."""
    delimiter = _delimiter(text)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    found: list[list[str]] = []
    try:
        for record in reader:
            found.append(record)
            if len(found) > MAX_ROWS + 1:
                raise FileProblem(f"This file has more than {MAX_ROWS:,} rows. Split it into smaller files "
                                  f"and import each one.")
    except csv.Error:
        raise FileProblem(f"Row {len(found) + 1} could not be read: check its quote marks (\"). "
                          f"Nothing was imported.") from None
    if not found or not any(cell.strip() for cell in found[0]):
        raise FileProblem("The first row should hold the column headings, such as name, unit, notes.")
    headers = [cell.strip() for cell in found[0]]
    rows = [(number, record) for number, record in enumerate(found[1:], start=2)
            if any(cell.strip() for cell in record)]
    if not rows:
        raise FileProblem("This file has headings but no rows under them.")
    return Sheet(headers, rows, delimiter)


# ----- which fields can be filled in ----------------------------------------------------------------------

def label(info: TableInfo, column: Column) -> str:
    """A column's friendly name, as labels.toml gives it."""
    named = info.module.labels.get("tables", {}).get(info.table.name, {}).get("columns", {}).get(column.name, {})
    return named.get("label") or column.name.replace("_", " ").capitalize()


def table_title(info: TableInfo) -> str:
    return info.module.labels.get("tables", {}).get(info.table.name, {}).get("title") or info.table.title


def why_not_table(info: TableInfo) -> str | None:
    """Why a whole table cannot be imported into in this version, or None."""
    if not info.table.suggestions:
        return f"{table_title(info)} is filled in on its own screens only, so it can't be imported."
    if any(c.required and c.sensitive for c in info.table.columns.values()):
        return f"{table_title(info)} needs a private detail, and private details can't be imported in this version."
    if any(c.required and c.type == "file" for c in info.table.columns.values()):
        return f"{table_title(info)} needs a file, and files can't be imported."
    return None


def why_not_column(store: Records, info: TableInfo, column: Column) -> str | None:
    """Why one field cannot be filled from a spreadsheet, or None when it can."""
    if column.sensitive:
        return f"{label(info, column)} is a private detail. Private details can't be imported in this version."
    if column.type == "file":
        return f"{label(info, column)} is a file, and files can't be imported."
    if column.type in ("link", "links") and target_table(info.module.name, column) not in store.registry:
        return f"{label(info, column)} links to a part of your records that is switched off."
    starts = {c for other in store._totals_into(info) for c in other.table.total["starts_from"]}
    if column.name in store._derived(info) - starts:
        return f"{label(info, column)} is worked out from other records."
    return None


def fields(store: Records, info: TableInfo) -> tuple[list[Column], list[Column]]:
    """(fields a column can be matched to, private fields that can't), in the order the add form shows them."""
    form = info.module.labels.get("tables", {}).get(info.table.name, {}).get("form") or []
    ordered = [info.table.columns[n] for n in form if n in info.table.columns]
    ordered += [c for c in info.table.columns.values() if c not in ordered]
    usable = [c for c in ordered if why_not_column(store, info, c) is None]
    private = [c for c in ordered if c.sensitive]
    return usable, private


def _words(text: str) -> str:
    return " ".join(re.sub(r"[_\-?:.]+", " ", text).casefold().split())


def auto_match(store: Records, info: TableInfo, headers: list[str]) -> list[str]:
    """A field for each heading, matched by its label or key ignoring case, spaces and underscores; "" to skip.

    A private field is never matched. Each field is matched to the first heading that names it."""
    usable, _private = fields(store, info)
    by_words = {}
    for column in usable:
        by_words.setdefault(_words(column.name), column.name)
        by_words.setdefault(_words(label(info, column)), column.name)
    chosen, taken = [], set()
    for header in headers:
        name = by_words.get(_words(header), "")
        if name in taken:
            name = ""
        taken.add(name)
        chosen.append(name)
    return chosen


def private_headers(store: Records, info: TableInfo, headers: list[str]) -> dict[int, str]:
    """Headings that name a private field: their position and the plain reason they will be skipped."""
    _usable, private = fields(store, info)
    named = {}
    for column in private:
        named[_words(column.name)] = column
        named[_words(label(info, column))] = column
    return {i: why_not_column(store, info, named[_words(h)]) for i, h in enumerate(headers) if _words(h) in named}


def mapping_problems(store: Records, info: TableInfo, mapping: list[str]) -> list[str]:
    """What is wrong with the chosen matches as a whole: a field chosen twice, a private one, a required one missing."""
    problems, seen = [], set()
    for name in mapping:
        if not name:
            continue
        column = info.table.columns.get(name)
        if column is None:
            problems.append("One of the matches is not a field of this table. Choose again.")
            continue
        reason = why_not_column(store, info, column)
        if reason:
            problems.append(reason)
        elif name in seen:
            problems.append(f"{label(info, column)} is matched to more than one column. Choose one, and skip the other.")
        seen.add(name)
    for column in info.table.columns.values():
        if column.required and column.default is None and column.name not in seen \
                and why_not_column(store, info, column) is None:
            problems.append(f"Every row needs {label(info, column)}. Match one of the columns to it.")
    return problems


# ----- turning cells into values ----------------------------------------------------------------------------

def _key(text: str) -> str:
    return naming.PATH_SEPARATOR.join(" ".join(part.split()).casefold() for part in PATH_PARTS.split(text.strip()))


class LinkNames:
    """The names of the records a link column can point at, loaded once per table: full paths for nested places."""

    def __init__(self, store: Records):
        self.store, self._tables = store, {}

    def _load(self, target: TableInfo) -> tuple[dict, dict]:
        if target.name not in self._tables:
            conn, registry = self.store.conn, self.store.registry
            rows = {r["id"]: dict(r) for r in conn.execute(f"SELECT * FROM {target.name} WHERE deleted_at IS NULL")}
            style = dates.household_style(conn)
            own = {i: naming.record_name(conn, registry, target, r, style) for i, r in rows.items()}
            full, leaf = {}, {}
            for record_id, row in rows.items():
                path, seen, current = [], set(), row
                while current is not None and current["id"] not in seen and target.table.parent and len(path) < 12:
                    seen.add(current["id"])
                    path.append(own[current["id"]])
                    current = rows.get(current.get(target.table.parent))
                shown = naming.PATH_SEPARATOR.join(reversed(path)) if target.table.parent else own[record_id]
                full.setdefault(_key(shown), []).append((record_id, shown))
                leaf.setdefault(_key(own[record_id]), []).append((record_id, shown))
            self._tables[target.name] = (full, leaf)
        return self._tables[target.name]

    def find(self, target: TableInfo, text: str) -> int:
        """The id of the one record called `text`, or ValueError saying there is none or more than one."""
        full, leaf = self._load(target)
        found = full.get(_key(text)) or leaf.get(_key(text)) or []
        what = table_title(target).lower()
        if not found:
            one = what[:-1] if what.endswith("s") else what
            advice = (f"Use the full path of a {one} saved in this household, or add the {one} first."
                      if target.table.parent else "Add it first, or fix the name.")
            raise NoMatch(f"has no match: there is nothing in {what} called “{text}”. {advice}", text)
        if len(found) > 1:
            shown = "; ".join(sorted({s for _i, s in found})[:5])
            raise ValueError(f"“{text}” matches more than one: {shown}. Use the full path, or give them different "
                             f"names." if target.table.parent else
                             f"“{text}” matches more than one record in {what}. Give them different names first.")
        return found[0][0]


def _number(column: Column, text: str) -> str:
    if column.type == "money":
        text = CURRENCY.sub(r"\1", text)
    if "," in text and not THOUSANDS.match(text):
        raise ValueError("uses a comma. Write decimals with a full stop, like 1.5.")
    return text


def convert(store: Records, names: LinkNames, info: TableInfo, column: Column, cell: str, style: str):
    """The value the create path expects for one cell, or ValueError with a plain message. Text stays exactly
    as typed, even when it starts with = or +: it is kept as words, never worked out as a formula."""
    text = cell.replace("\r\n", "\n").replace("\r", "\n")
    if HIDDEN_CHARACTERS.search(text):
        raise ValueError("contains a hidden character, such as a tab. Remove it in your spreadsheet.")
    if column.type in ("text", "longtext"):
        return text
    text = text.strip()
    if column.type == "date":
        try:
            return dates.parse(text, style)
        except ValueError:
            found = dates.written(text)  # "15 Aug 2026": a month's name is never in doubt (decision 0196)
            if found and not found[1]:
                return found[0]
            if dates.has_no_year(text):
                raise ValueError(f"has no year: “{text}”. Write it like {dates.show('2027-05-20', style)}.") from None
            raise ValueError(f"must be a date like {dates.show('2027-05-20', style)} or 2027-05-20.") from None
    if column.type in ("integer", "decimal", "measure", "money"):
        return _number(column, text)
    if column.type in ("link", "links"):
        target = store.registry[target_table(info.module.name, column)]
        if column.type == "link":
            return names.find(target, text)
        return sorted({names.find(target, part) for part in text.split(SEVERAL) if part.strip()})
    return text


def _name_key(text) -> str:
    return " ".join(str(text or "").split()).casefold()


class SameName:
    """Finds an existing record with the same name as a new row: ignoring case and spaces at the ends and between words.

    Only tables that name their own records are checked (a required text column, no record_name template). In a
    table whose records nest (places), the same name under a different parent is a different record."""

    def __init__(self, store: Records, info: TableInfo):
        column = naming.name_column(info)
        self.info = info
        self.column = column if column is not None and column.required and not info.table.record_name else None
        self.parent = info.table.parent
        self.known: dict[tuple, str] = {}
        self.conn = store.conn
        self.waiting: dict[tuple, str] | None = None  # read on the first repeat() only: Review never needs it
        self.in_file: dict[tuple, tuple[int, str]] = {}
        if self.column is not None:
            wanted = [self.column.name] + ([self.parent] if self.parent else [])
            for row in store.conn.execute(f"SELECT {', '.join(wanted)} FROM {info.name} WHERE deleted_at IS NULL"):
                key = (_name_key(row[self.column.name]), row[self.parent] if self.parent else None)
                self.known.setdefault(key, str(row[self.column.name]).strip())

    def find(self, values: dict) -> str | None:
        """The existing record's name when `values` repeats it, else None."""
        if self.column is None or not _name_key(values.get(self.column.name)):
            return None
        return self.known.get((_name_key(values[self.column.name]), values.get(self.parent) if self.parent else None))

    def message(self, name: str) -> str:
        """"Already in your list: Rice — adding this makes a second one." for Import."""
        return f"Already in your list: {name} — adding this makes a second one."

    def _waiting(self) -> dict[tuple, str]:
        """Names of this list waiting on Review, from an earlier import or a helper (decision 0206): once both are
        accepted they would make a second record, as a name repeated within one file would."""
        found: dict[tuple, str] = {}
        for row in self.conn.execute("SELECT values_json FROM core__proposals WHERE status = 'pending' AND "
                                     "table_name = ? AND entry_kind = 'record'", (self.info.name,)):
            try:
                values = json.loads(row[0])
            except ValueError:
                continue
            if isinstance(values, dict) and _name_key(values.get(self.column.name)):
                key = (_name_key(values[self.column.name]), values.get(self.parent) if self.parent else None)
                found.setdefault(key, str(values[self.column.name]).strip())
        return found

    def repeat(self, number: int, values: dict) -> str | None:
        """What to say about a ready row whose name is already used: in the list, waiting on Review, or on an
        earlier row of this file (decisions 0094 and 0206). None when the name is new."""
        existing = self.find(values)
        if existing:
            return self.message(existing)
        if self.column is None or not _name_key(values.get(self.column.name)):
            return None
        key = (_name_key(values[self.column.name]), values.get(self.parent) if self.parent else None)
        if self.waiting is None:
            self.waiting = self._waiting()
        if key in self.waiting:
            return f"Already waiting on Review: {self.waiting[key]} — adding this makes a second one."
        if key in self.in_file:
            row, name = self.in_file[key]
            return f"Already in this file on row {row}: {name} — adding this makes a second one."
        self.in_file[key] = (number, str(values[self.column.name]).strip())
        return None


def date_question_open(run: DryRun) -> bool:
    """True while a date column still needs the person to say day first or month first."""
    return any(order.style is None for order in run.date_orders.values())


def say(info: TableInfo, column_name: str, message: str) -> str:
    """"Use by must be a date like 20/05/27." from a field and its problem."""
    column = info.table.columns.get(column_name)
    if column is None:
        return message
    name = label(info, column)
    joiner = " " if message.startswith(QUESTION_WORDS) or name.endswith("?") else ": "
    return f"{name}{joiner}{message}"


def dry_run(store: Records, info: TableInfo, sheet: Sheet, mapping: list[str],
            orders: dict[str, str] | None = None) -> DryRun:
    """Check every row as if it were being added, keep nothing, and say which rows are ready and which need fixing.

    Rows that pass are checked together, in order (so a Stock out after a Stock in in the same file is fine)."""
    style = dates.household_style(store.conn)
    names = LinkNames(store)
    result, converted = DryRun(), []
    result.date_orders = date_orders(info, sheet, mapping, orders)
    for number, cells in sheet.rows:
        values, problems = {}, []
        if any(cell.strip() for cell in cells[len(mapping):]):
            problems.append("This row has more cells than there are column headings.")
        for position, name in enumerate(mapping):
            cell = cells[position] if position < len(cells) else ""
            if not name or not cell.strip():
                continue
            column = info.table.columns[name]
            try:
                order = result.date_orders.get(name)
                how = (order.style or (dates.DAY_FIRST if style == dates.YEAR_FIRST else style)) if order else style
                values[name] = convert(store, names, info, column, cell, how)
            except NoMatch as error:
                result.unmatched.setdefault(name, []).append((number, error.text))
                problems.append(say(info, name, str(error)))
            except ValueError as error:
                problems.append(say(info, name, str(error)))
        if problems:
            result.problems.append((number, problems))
        else:
            converted.append((number, values))
    wrong = store.check_create([(info.name, values) for _n, values in converted], "person", starting_amounts=True)
    same = SameName(store, info)
    for position, (number, values) in enumerate(converted):
        if position in wrong:
            result.problems.append((number, [say(info, f, m) for f, m in wrong[position].items()]))
            continue
        result.ready.append((number, values))
        repeated = same.repeat(number, values)
        if repeated:
            result.same_name[number] = repeated
    result.problems.sort()
    return result


def unclear_date_text(field_label: str, cell: str, reading: str, style: str) -> str:
    """"Use by: “1/2/27” could be read either way. Read as 1 February 2027 (day first). Change it ..." (Bring in earlier
    entries, which has no per-column question: decision 0137)."""
    order = "month first" if style == dates.MONTH_FIRST else "day first"
    return (f"{field_label}: “{cell.strip()}” could be read either way. Read as {dates.long(reading, style)} "
            f"({order}). Change it in the spreadsheet if that's wrong.")


def unmatched_summary(store: Records, info: TableInfo, run: DryRun, shown: int = 3) -> list[str]:
    """One line per link field whose values matched nothing: how many, and the first few as typed."""
    lines = []
    for name, found in run.unmatched.items():
        column = info.table.columns[name]
        target = store.registry[target_table(info.module.name, column)]
        distinct = list(dict.fromkeys(text for _row, text in found))
        rows = len({row for row, _text in found})
        first = ", ".join(f"“{text}”" for text in distinct[:shown])
        more = f" and {len(distinct) - shown} more" if len(distinct) > shown else ""
        lines.append(f"{label(info, column)}: {len(distinct)} value{'' if len(distinct) == 1 else 's'} on {rows} "
                     f"row{'' if rows == 1 else 's'} matched nothing in {table_title(target)} (first: {first}{more}). "
                     f"Add them first, fix the names, or skip this column.")
    return lines


def skipped_columns(store: Records, info: TableInfo, sheet: Sheet, mapping: list[str], run: DryRun) -> list[tuple[str, int]]:
    """Columns whose heading names a field but that the person skipped: the heading and how many ready rows had a
    value in it, which will now be left blank."""
    guess = auto_match(store, info, sheet.headers)
    ready = {number for number, _values in run.ready}
    found = []
    for position, (wanted, chosen) in enumerate(zip(guess, mapping)):
        if not wanted or chosen or wanted in mapping:
            continue
        count = sum(1 for number, cells in sheet.rows
                    if number in ready and position < len(cells) and cells[position].strip())
        if count:
            heading = sheet.headers[position]
            found.append((heading[:1].upper() + heading[1:], count))
    return found


def not_brought(store: Records, info: TableInfo, sheet: Sheet, mapping: list[str], shown: int = 12) -> str | None:
    """"Not brought in: Colour, Barcode" for every column that was not matched to a field, or None when all were.

    A heading that asks for a private detail (a password, card number and so on, or a private field of this list)
    is never copied: it is counted as "a column that looks like a private detail" (decisions 0141 and 0180)."""
    private = private_headers(store, info, sheet.headers)
    named, hidden = [], 0
    for position, heading in enumerate(sheet.headers):
        if position < len(mapping) and mapping[position]:
            continue
        if position in private or fraud_guard.forbidden_field(heading):
            hidden += 1
        else:
            named.append((" ".join(heading.split()) or f"Column {position + 1}")[:40])
    parts = list(dict.fromkeys(named))
    extra = f" and {len(parts) - shown} more" if len(parts) > shown else ""
    text = ", ".join(parts[:shown]) + extra
    if hidden:
        one = "a column that looks like a private detail" if hidden == 1 else \
            f"{hidden} columns that look like private details"
        text = f"{text}, and {one}" if text else one
    return f"Not brought in: {text}." if text else None


def date_orders(info: TableInfo, sheet: Sheet, mapping: list[str], chosen: dict[str, str] | None = None) -> dict:
    """For each matched date column that holds short dates: day first or month first.

    The order is not guessed from the household. A day over 12 in any cell shows it (20/05/27 can only be day
    first); if the whole column then agrees, that order is used and the person is told why. When every short date
    could be read either way, or the column shows both orders, the person is asked once for the column
    (`chosen` maps a field to DAY_FIRST or MONTH_FIRST). ISO dates and dates such as 5/5/27 raise no question."""
    found, chosen = {}, chosen or {}
    for position, name in enumerate(mapping):
        column = info.table.columns.get(name) if name else None
        if column is None or column.type != "date" or name in found:
            continue
        hints = {}
        for _number, cells in sheet.rows:
            cell = cells[position].strip() if position < len(cells) else ""
            hint = dates.order_hint(cell)
            if hint:
                hints.setdefault(hint, cell)
        day, month = hints.get(dates.DAY_FIRST), hints.get(dates.MONTH_FIRST)
        if not hints:
            continue
        name_label = label(info, column)
        if day and not month:
            found[name] = DateOrder(name_label, dates.DAY_FIRST, "found", day)
        elif month and not day:
            found[name] = DateOrder(name_label, dates.MONTH_FIRST, "found", month)
        elif "either" in hints or (day and month):
            pick = chosen.get(name)
            both = bool(day and month)
            if pick in (dates.DAY_FIRST, dates.MONTH_FIRST):
                found[name] = DateOrder(name_label, pick, "asked", mixed=both)
            else:
                found[name] = DateOrder(name_label, None, "ask", hints.get("either", ""), mixed=both)
    return found


def skip_text(heading: str, count: int) -> str:
    return f"Skipping {heading} leaves it blank on {count} row{'' if count == 1 else 's'}."


def chosen_rows(run: DryRun, add_anyway: set[int]) -> list[tuple[int, dict]]:
    """The ready rows to send: a row with the same name as an existing record only when the person chose to add it."""
    return [(n, v) for n, v in run.ready if n not in run.same_name or n in add_anyway]


def staged(info: TableInfo, rows: list[tuple[int, dict]]) -> list[tuple[int, str, dict]]:
    """The chosen rows in the shape proposals.stage_import keeps them."""
    return [(number, info.name, values) for number, values in rows]
