"""Bring in a bank's CSV file into one Money account (decision 0150): read in memory, screened, mapped, previewed with likely repeats, added at once with one Undo.

Nothing here keeps the file. `read` takes its bytes and returns a screened Sheet: every cell has been through the
fraud guard (a full card or account number keeps only its last 4 digits, a code is hidden), and a column for an
account number, BSB, sort code or card number is dropped whole. Only that screened sheet is ever shown or carried
between steps, and `plan` reads it again from the start each time. Ticked rows are added in one transaction with
one history entry for the bring-in, and one Undo removes exactly those transactions. The layout (which column is
which, by heading) is remembered per account in the ledger's `layouts` table. A bank login is never used, and a
helper has no way in: only the household's own pages call this.
"""
from __future__ import annotations

import csv
import difflib
import hashlib
import io
import json
import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation

from dashboard.core import dates, db, fraud_guard, records_ledger as ledger
from dashboard.core.records import Records, ValidationError
from dashboard.errors import PlainError

MAX_BYTES = 2_000_000
LIMIT_TEXT = "2 MB"
MAX_ROWS = 5000
ACTION = "bank_file"  # the one history entry that lists what one bring-in added (record_id 0: the list as a whole)
UNDO_ACTION = "bank_file_undo"
ACTOR = "import:bank-file"  # each transaction's history says it came from a bank file, never the file's name
ORDERS = ("dmy", "mdy", "ymd")
ORDER_WORDS = {"dmy": "DD/MM/YYYY", "mdy": "MM/DD/YYYY", "ymd": "YYYY-MM-DD"}
SIGNS = ("minus_out", "minus_in")
SIGN_WORDS = {"minus_out": "A minus means money out", "minus_in": "A minus means money in"}
MONTH_NAMES = {name[:3].lower(): number for number, name in enumerate(dates.MONTHS, start=1)}
LEFT_OUT_HEADING = "A column of account or other private details was left out"

# Column headings a bank file uses, after `words` (lower case, no brackets, underscores as spaces).
DATE_WORDS = ("date", "transaction date", "trans date", "posted date", "posting date", "date posted", "value date",
              "effective date", "booking date", "processed date", "completed date")
DESCRIPTION_WORDS = ("description", "transaction description", "details", "transaction details", "narrative",
                     "payee", "merchant", "memo", "name", "particulars", "reference")
AMOUNT_WORDS = ("amount", "transaction amount", "value", "net amount")
IN_WORDS = ("money in", "paid in", "credit", "credits", "credit amount", "deposit", "deposits", "in", "received")
OUT_WORDS = ("money out", "paid out", "debit", "debits", "debit amount", "withdrawal", "withdrawals", "out", "spent")
BALANCE_WORDS = ("balance", "running balance", "closing balance", "available balance")
CURRENCY_WORDS = ("currency", "ccy", "currency code")
# A column this program never keeps at all (decision 0141): a full account, card or branch number. Read on the
# heading with its dots, colons and slashes as spaces, and ended by anything but a letter or digit, so a heading
# that ends in "#" ("Account#", "Account #") is one too (decision 0167).
_NEVER_KEPT = re.compile(r"\b(?:account ?(?:number|num|no|#)|acc ?(?:number|no|#)|acct ?(?:number|no|#)?|bsb|"
                         r"sort ?code|routing|aba|iban|swift|bic|card ?(?:number|num|no|#)|pan)(?![0-9a-z])")
_NUMBER_ONLY = re.compile(r"^[\d\s-]{6,}$")
_NUMERIC_DATE = re.compile(r"^(\d{1,4})\s*[/.\-]\s*(\d{1,2})\s*[/.\-]\s*(\d{1,4})$")
_WORD_DATE = re.compile(r"^(\d{1,2})[\s\-/.]*([A-Za-z]{3,9})\.?[\s\-/.,]*(\d{2,4})$")
_WORD_FIRST_DATE = re.compile(r"^([A-Za-z]{3,9})\.?\s+(\d{1,2}),?\s+(\d{2,4})$")
_TIME_AFTER = re.compile(r"\s+\d{1,2}[:.]\d{2}(?::\d{2})?\s*(?:am|pm)?$", re.IGNORECASE)
_AMOUNT = re.compile(r"^(?:\d+(?:\.\d{1,2})?|\.\d{1,2})$")
_THOUSANDS = re.compile(r"^\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?$")
_DECIMAL_COMMA = re.compile(r"^\d+,\d{1,2}$")
_NOT_FORMATS = (("OFXHEADER", "OFX"), ("<?xml", "OFX"), ("<OFX", "OFX"), ("!Type:", "QIF"), ("!Account", "QIF"),
                ("%PDF", "PDF"))


class FileProblem(PlainError):
    """The whole file cannot be used, with the plain reason. Nothing was added."""


class StaleOrChanged(PlainError):
    """The rows checked on the preview are no longer the rows that would be added."""


# ----- reading and screening the file -------------------------------------------------------------------------

@dataclass
class Sheet:
    """A bank file after screening: only the columns that may be kept, every cell masked where it had to be.

    `rows` are (row number in the file, cells). `left_out` names the columns dropped whole, `masked` the rows where
    a number or code was masked, and `no_headings` says the file had no heading row (columns are "Column 1", ...)."""
    headers: list[str]
    rows: list[tuple[int, list[str]]]
    left_out: list[str] = field(default_factory=list)
    masked: list[int] = field(default_factory=list)
    no_headings: bool = False

    def carried(self) -> str:
        """The screened sheet as text the page carries to the next step (never the file itself)."""
        return json.dumps({"h": self.headers, "r": self.rows, "l": self.left_out, "m": self.masked,
                           "n": self.no_headings}, separators=(",", ":"))

    @classmethod
    def from_carried(cls, text: str) -> "Sheet":
        """The sheet a page sent back, screened again from the start, so a changed page can bring nothing in that
        the screen would stop."""
        try:
            raw = json.loads(text)
            headers = [str(h) for h in raw["h"]]
            rows = [(int(n), [str(c) for c in cells]) for n, cells in raw["r"]]
            left_out = raw.get("l", [])
            if not isinstance(left_out, list) or len(left_out) > 32 or any(
                    h != LEFT_OUT_HEADING for h in left_out):
                raise ValueError("unsafe excluded heading")
            masked = [int(n) for n in raw.get("m", [])]
        except (ValueError, TypeError, KeyError):
            raise FileProblem("That page had expired. Choose the file again.") from None
        if len(rows) > MAX_ROWS:
            raise FileProblem(too_many_rows())
        sheet = screen(headers, rows, bool(raw.get("n")))
        sheet.left_out = left_out + sheet.left_out
        sheet.masked = sorted(set(masked) | set(sheet.masked))
        return sheet


def too_many_rows() -> str:
    return (f"This file has more than {MAX_ROWS:,} rows. Download a shorter period from your bank, then bring in "
            f"each file. Nothing was added.")


def words(heading: str) -> str:
    """A heading as compared: lower case, brackets and their words left out ("Amount (AUD)" is "amount")."""
    text = re.sub(r"\([^)]*\)", " ", str(heading or "")).replace("_", " ").replace("-", " ").casefold()
    return " ".join(text.split())


def decode(data: bytes) -> str:
    """The file's text, or FileProblem: UTF-8 with or without a byte order mark, else the Windows letters many banks
    still use."""
    if len(data) > MAX_BYTES:
        raise FileProblem(f"This file is {len(data) / 1_000_000:.1f} MB. The limit is {LIMIT_TEXT}: download a "
                          f"shorter period from your bank, then bring in each file. Nothing was added.")
    if not data.strip():
        raise FileProblem("This file is empty. Nothing was added.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = data.decode("cp1252")
        except UnicodeDecodeError:
            raise FileProblem("This file's letters could not be read. Download it from your bank again as a CSV "
                              "file. Nothing was added.") from None
    start = text.lstrip()[:20]
    for mark, kind in _NOT_FORMATS:
        if start.upper().startswith(mark.upper()):
            raise FileProblem(f"This looks like a {kind} file. For now only CSV files can be brought in: choose CSV "
                              f"when you download from your bank. Nothing was added.")
    if "\x00" in text:
        raise FileProblem("This is not a CSV text file. Choose CSV when you download from your bank. Nothing was "
                          "added.")
    return text


def _delimiter(text: str) -> str:
    first = next((line for line in text.splitlines() if line.strip()), "")
    counts = {d: first.count(d) for d in (",", ";", "\t")}
    return max(counts, key=lambda d: (counts[d], d == ","))


def read(data: bytes) -> Sheet:
    """Read a bank file's bytes in memory and screen it. FileProblem for a file that cannot be used at all."""
    text = decode(data)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=_delimiter(text), strict=True)
    found: list[tuple[int, list[str]]] = []
    try:
        for number, record in enumerate(reader, start=1):
            if any(cell.strip() for cell in record):
                found.append((number, record))
            if len(found) > MAX_ROWS + 1:
                raise FileProblem(too_many_rows())
    except csv.Error:
        raise FileProblem(f"Row {len(found) + 1} could not be read: check its quote marks (\"). Nothing was "
                          f"added.") from None
    if not found:
        raise FileProblem("This file is empty. Nothing was added.")
    width = max(len(cells) for _n, cells in found)
    first = [c.strip() for c in found[0][1]]
    no_headings = _looks_like_data(first)
    if no_headings:
        headers, rows = [], found
    else:
        headers, rows = first, found[1:]
    headers = headers + [""] * (width - len(headers))
    headers = [h or f"Column {i + 1}" for i, h in enumerate(headers)]
    if not rows:
        raise FileProblem("This file has headings but no rows under them. Nothing was added.")
    if len(rows) > MAX_ROWS:
        raise FileProblem(too_many_rows())
    return screen(headers, [(n, cells + [""] * (width - len(cells))) for n, cells in rows], no_headings)


def _looks_like_data(cells: list[str]) -> bool:
    """A first row that is already a transaction (some banks give no headings): a date, and an amount."""
    has_date = any(_any_date(c) for c in cells)
    has_amount = any(_amount_or_none(c) is not None for c in cells if c and not _any_date(c))
    return has_date and has_amount


def _any_date(text: str) -> bool:
    return any(_try_date(text, order) for order in ORDERS)


def _try_date(text: str, order: str) -> bool:
    try:
        parse_date(text, order)
        return True
    except ValueError:
        return False


def _amount_or_none(text: str):
    try:
        return parse_amount(text)[0]
    except ValueError:
        return None


def left_out_heading(heading: str) -> bool:
    """True for a heading that names a full account, branch or card number, or holds a number or code itself: its
    column is left out, and the heading is never shown, carried or remembered (decisions 0150 and 0167)."""
    plain = " ".join(re.sub(r"[.:;,/\\]+", " ", words(heading)).split())
    return bool(_NEVER_KEPT.search(plain)) or fraud_guard.mask_for_import(str(heading or ""))[1]


def _never_kept(heading: str, cells: list[str]) -> bool:
    """A column for a full account, branch or card number: by its heading, or by every cell being a long number
    with no letters, no decimal point and no date in it."""
    if left_out_heading(heading):
        return True
    filled = [c.strip() for c in cells if c.strip()]
    return bool(filled) and all(_NUMBER_ONLY.match(c) and len(re.sub(r"\D", "", c)) >= 6 and not _any_date(c)
                                for c in filled)


def screen(headers: list[str], rows: list[tuple[int, list[str]]], no_headings: bool = False) -> Sheet:
    """Every heading and cell through the fraud guard (decision 0141), before anything is shown or carried."""
    keep, left_out = [], []
    for i, heading in enumerate(headers):
        cells = [cells[i] if i < len(cells) else "" for _n, cells in rows]
        if _never_kept(heading, cells):
            left_out.append(LEFT_OUT_HEADING)
        else:
            keep.append(i)
    kept_rows, masked_rows = [], []
    for number, cells in rows:
        out, changed = [], False
        for i in keep:
            text = cells[i] if i < len(cells) else ""
            text, was = fraud_guard.mask_for_import(text)
            changed = changed or was
            out.append(text)
        if changed:
            masked_rows.append(number)
        kept_rows.append((number, out))
    return Sheet([headers[i] for i in keep], kept_rows, left_out, masked_rows, no_headings)


# ----- one cell ---------------------------------------------------------------------------------------------------

def _year(text: str) -> int:
    year = int(text)
    if len(text) == 2:
        return 2000 + year
    if len(text) != 4:
        raise ValueError
    return year


def parse_date(text: str, order: str) -> str:
    """The stored form (2026-11-03) of a bank file's date in this order, or ValueError with the reason in words.

    3/11/2026, 03-11-26, 2026-11-03, 3 Nov 2026, 03-Nov-26 and Nov 3, 2026 are all understood; a time after the
    date is ignored. A date with the month in words, or the year first, reads the same whatever the order."""
    raw = str(text or "").strip()
    if not raw:
        raise ValueError("has no date.")
    cleaned = _TIME_AFTER.sub("", raw)
    wrong = ValueError(f"has the date “{raw}”, which is not a real date read as {ORDER_WORDS[order]}. Check the date "
                       f"order above.")
    try:
        found = _NUMERIC_DATE.match(cleaned)
        if found:
            a, b, c = found.groups()
            if len(a) == 4:
                year, month, day = int(a), int(b), int(c)
            elif order == "ymd" or len(a) == 3:
                raise wrong
            else:
                first, second, year = int(a), int(b), _year(c)
                day, month = (first, second) if order == "dmy" else (second, first)
            return date(year, month, day).isoformat()
        found = _WORD_DATE.match(cleaned)
        if found:
            day, name, year = found.groups()
            return date(_year(year), MONTH_NAMES[name[:3].lower()], int(day)).isoformat()
        found = _WORD_FIRST_DATE.match(cleaned)
        if found:
            name, day, year = found.groups()
            return date(_year(year), MONTH_NAMES[name[:3].lower()], int(day)).isoformat()
    except (ValueError, KeyError):
        raise wrong from None
    raise wrong


def parse_amount(text: str) -> tuple[Decimal | None, str | None]:
    """(signed amount, "dr" or "cr" when the cell says so) from "-24.00", "$1,234.50", "(24.00)", "24.00 DR" or
    "24,50"; (None, None) for a blank cell. ValueError when it is not an amount of money."""
    t = str(text or "").replace(" ", "").replace(" ", "").replace("−", "-")
    if not t:
        return None, None
    hint = None
    if t[-2:].upper() in ("DR", "CR"):
        hint, t = t[-2:].lower(), t[:-2]
    negative = False
    if t.startswith("(") and t.endswith(")"):
        negative, t = True, t[1:-1]
    if t.endswith("-"):
        negative, t = True, t[:-1]
    for _ in range(2):  # "-$24.00" and "$-24.00", "AUD 24.00" and "A$24.00"
        if t.startswith("-"):
            negative, t = True, t[1:]
        elif t.startswith("+"):
            t = t[1:]
        t = re.sub(r"^(?:[A-Z]{1,3})?[$£€]|^[A-Z]{3}(?=\d)", "", t)
    if _THOUSANDS.match(t):
        t = t.replace(",", "")
    elif _DECIMAL_COMMA.match(t):
        t = t.replace(",", ".")
    if not _AMOUNT.match(t):
        raise ValueError
    try:
        value = Decimal(t)
    except InvalidOperation:  # pragma: no cover - the pattern above allows only numbers
        raise ValueError from None
    return (-value if negative else value), hint


# ----- the layout: which column is which ----------------------------------------------------------------------------

@dataclass
class Layout:
    """Which column (by position in the screened sheet) holds what, the date order and the minus sign's meaning.
    `amounts` is "one" (one column with a minus sign) or "two" (separate Money in and Money out columns)."""
    date: int | None = None
    description: int | None = None
    amounts: str = "one"
    amount: int | None = None
    money_in: int | None = None
    money_out: int | None = None
    order: str = "dmy"
    signs: str = "minus_out"
    remembered: bool = False  # it came from this account's saved layout

    def problems(self, width: int) -> list[str]:
        """What is wrong with the layout as a whole, in plain words."""
        found = []
        chosen = {"date": self.date, "description": self.description}
        if self.amounts == "one":
            chosen["amount"] = self.amount
        else:
            chosen.update(money_in=self.money_in, money_out=self.money_out)
        if any(v is not None and not 0 <= v < width for v in chosen.values()) or self.order not in ORDERS \
                or self.signs not in SIGNS or self.amounts not in ("one", "two"):
            return ["One of the choices is not a column of this file. Choose again."]
        if self.date is None:
            found.append("Choose the column that holds the date.")
        if self.amounts == "one" and self.amount is None:
            found.append("Choose the column that holds the amount.")
        if self.amounts == "two" and self.money_in is None and self.money_out is None:
            found.append("Choose the Money in and Money out columns.")
        taken = [v for v in chosen.values() if v is not None]
        if len(taken) != len(set(taken)):
            found.append("The same column is chosen twice. Each choice needs its own column.")
        return found

    def names(self, headers: list[str]) -> dict:
        """The layout as it is remembered: column headings, never positions or anything from a row."""
        # A heading that should have been left out is never remembered, whatever page sent it (decision 0167).
        name = lambda i: headers[i] if i is not None and not left_out_heading(headers[i]) else ""  # noqa: E731
        two = self.amounts == "two"
        return {"date_column": name(self.date), "description_column": name(self.description),
                "amount_column": "" if two else name(self.amount),
                "in_column": name(self.money_in) if two else "", "out_column": name(self.money_out) if two else "",
                "date_order": self.order, "signs": self.signs}


def _find(headers: list[str], wanted: tuple[str, ...], taken: set[int]) -> int | None:
    by_words = {}
    for i, heading in enumerate(headers):
        by_words.setdefault(words(heading), i)
    for word in wanted:
        i = by_words.get(word)
        if i is not None and i not in taken:
            return i
    return None


def order_fits(sheet: Sheet, column: int | None) -> list[str]:
    """The date orders every date in the column can be read in (all three when each has its month in words or its
    year first)."""
    if column is None:
        return []
    cells = [cells[column] for _n, cells in sheet.rows if column < len(cells) and cells[column].strip()]
    return [o for o in ORDERS if cells and all(_try_date(c, o) for c in cells)]


def either_way(sheet: Sheet, column: int | None) -> bool:
    """True when the file's dates could be read both day first and month first, so the order is only a guess."""
    fits = order_fits(sheet, column)
    return "dmy" in fits and "mdy" in fits and len(fits) < len(ORDERS)


def guess_order(sheet: Sheet, column: int | None, country: str | None) -> str:
    """The only order every date in the column can be read in, else the household's own order from its country."""
    usual = {dates.DAY_FIRST: "dmy", dates.MONTH_FIRST: "mdy", dates.YEAR_FIRST: "ymd"}[dates.style_for(country)]
    fits = order_fits(sheet, column)
    if not fits or usual in fits:
        return usual
    return "dmy" if "dmy" in fits else fits[0]


def guess(sheet: Sheet, country: str | None) -> Layout:
    """A first layout from the headings and the cells, for the household to check and change."""
    headers, taken = sheet.headers, set()
    layout = Layout()
    layout.date = _find(headers, DATE_WORDS, taken)
    if layout.date is None:
        layout.date = next((i for i in range(len(headers))
                            if sheet.rows and all(_any_date(cells[i]) for _n, cells in sheet.rows[:20]
                                                  if cells[i].strip())
                            and any(cells[i].strip() for _n, cells in sheet.rows[:20])), None)
    taken.add(layout.date)
    money_in, money_out = _find(headers, IN_WORDS, taken), _find(headers, OUT_WORDS, taken)
    amount = _find(headers, AMOUNT_WORDS, taken)
    balance = _find(headers, BALANCE_WORDS, taken)
    if (money_in is not None or money_out is not None) and amount is None:
        layout.amounts, layout.money_in, layout.money_out = "two", money_in, money_out
        taken |= {money_in, money_out}
    else:
        if amount is None:  # no heading says so: the first column of amounts that is not the balance
            amount = next((i for i in range(len(headers)) if i not in taken and i != balance and sheet.rows
                           and all(_amount_or_none(cells[i]) is not None for _n, cells in sheet.rows[:20]
                                   if cells[i].strip())
                           and any(cells[i].strip() for _n, cells in sheet.rows[:20])), None)
        layout.amount = amount
        taken.add(amount)
    layout.description = _find(headers, DESCRIPTION_WORDS, taken)
    if layout.description is None:  # the column with the most letters in it
        scores = {i: sum(len(re.findall(r"[A-Za-z]", cells[i])) for _n, cells in sheet.rows[:50])
                  for i in range(len(headers)) if i not in taken and i != balance
                  and words(headers[i]) not in CURRENCY_WORDS}
        best = max(scores, key=scores.get, default=None)
        layout.description = best if best is not None and scores[best] else None
    layout.order = guess_order(sheet, layout.date, country)
    return layout


def from_names(saved: dict, headers: list[str]) -> Layout | None:
    """A remembered layout, if every heading it names is in this file; None when the file looks different."""
    by_words = {}
    for i, heading in enumerate(headers):
        by_words.setdefault(words(heading), i)

    def at(name: str):
        if not name:
            return None
        return by_words.get(words(name), -1)

    picked = {k: at(saved.get(k) or "") for k in ("date_column", "description_column", "amount_column",
                                                  "in_column", "out_column")}
    if -1 in picked.values() or picked["date_column"] is None:
        return None
    two = not saved.get("amount_column")
    return Layout(date=picked["date_column"], description=picked["description_column"],
                  amounts="two" if two else "one", amount=picked["amount_column"], money_in=picked["in_column"],
                  money_out=picked["out_column"], order=saved.get("date_order") or "dmy",
                  signs=saved.get("signs") or "minus_out", remembered=True)


def saved_layout(conn, led: ledger.Ledger, account_id: int) -> dict | None:
    """This account's remembered layout, or None."""
    if not led.rule.get("layouts"):
        return None
    row = conn.execute(f"SELECT * FROM {led.table('layouts')} WHERE account = ? AND deleted_at IS NULL "
                       f"ORDER BY id DESC LIMIT 1", (account_id,)).fetchone()
    return dict(row) if row else None


# ----- the plan -------------------------------------------------------------------------------------------------

@dataclass
class Row:
    """One row of the file as it would be saved, or why it can't be."""
    number: int
    day: str | None = None
    direction: str | None = None
    cents: int | None = None
    payee: str = ""
    problem: str | None = None  # it can't be brought in, in plain words
    repeat: str | None = None  # likely already recorded: starts unticked
    early: bool = False  # before the account's starting date: starts unticked
    same_in_file: str | None = None  # the same day, amount and description as an earlier row of this file
    masked: bool = False
    category: str | None = None
    category_typed: str = ""
    category_problem: str | None = None
    ticked: bool = False

    @property
    def can_tick(self) -> bool:
        return self.problem is None

    @property
    def chosen(self) -> bool:
        return self.ticked and self.problem is None and self.category_problem is None

    def values(self, account_id: int) -> dict:
        return {"account": account_id, "happened_on": self.day, "direction": self.direction,
                "amount": str(Decimal(self.cents) / 100), "payee": self.payee or None,
                "category": self.category or None}


@dataclass
class Plan:
    rows: list[Row]
    currency_column: int | None = None
    either_way: bool = False  # every date could be read day first or month first: the order is a guess

    @property
    def chosen(self) -> list[Row]:
        return [r for r in self.rows if r.chosen]

    def count(self, what: str) -> int:
        return sum(1 for r in self.rows if getattr(r, what))


def _normal(text: str) -> str:
    text = re.sub(r"[^a-z ]", " ", str(text or "").casefold().replace(fraud_guard.MASK, " "))
    return " ".join(text.split())


def similar(a: str, b: str) -> bool:
    """Whether two descriptions could be the same transaction: the same words, one inside the other, most words
    shared, or nearly the same letters. A blank description is similar to anything on the same day and amount."""
    na, nb = _normal(a), _normal(b)
    if not na or not nb or na == nb or na in nb or nb in na:
        return True
    ta, tb = set(na.split()), set(nb.split())
    if len(ta & tb) / len(ta | tb) >= 0.5:
        return True
    return difflib.SequenceMatcher(None, na, nb).ratio() >= 0.8


def category_choices(conn, led: ledger.Ledger) -> tuple[list[str], dict[str, str]]:
    """The category words offered on each row ("Groceries › Fruit and vegetables"), and how typed words find a
    key: the whole words, or a category's own name when only one category has it. Put-away ones are left out."""
    names, own, groups = ledger.category_names(conn, led), ledger.changes(conn, led), ledger.group_names(conn, led)
    offered, lookup, leaf_names = [], {}, {}
    for key, leaf in led.leaves.items():
        if (own.get(key) or {}).get("archived"):
            continue
        text = f"{groups[leaf['group']]} › {names[key]}"
        offered.append(text)
        lookup[" ".join(text.casefold().split())] = key
        leaf_names.setdefault(" ".join(names[key].casefold().split()), []).append(key)
    for name, keys in leaf_names.items():
        if len(keys) == 1:
            lookup.setdefault(name, keys[0])
    return offered, lookup


def _row_amount(row: Row, cells: list[str], layout: Layout) -> None:
    """Fill in a row's direction and whole cents from its amount cell or cells, or say why it can't be read."""
    cell = lambda i: cells[i].strip() if i is not None and i < len(cells) else ""  # noqa: E731
    try:
        if layout.amounts == "one":
            text = cell(layout.amount)
            value, hint = parse_amount(text)
            if value is None:
                row.problem = "has no amount."
                return
            if hint:
                direction = "out" if hint == "dr" else "in"
            elif layout.signs == "minus_out":
                direction = "out" if value < 0 else "in"
            else:
                direction = "in" if value < 0 else "out"
            value = abs(value)
        else:
            texts = (cell(layout.money_in), cell(layout.money_out))
            money_in, money_out = (parse_amount(t)[0] for t in texts)
            money_in = abs(money_in) if money_in else None  # 0.00 in the other column means nothing
            money_out = abs(money_out) if money_out else None
            if money_in and money_out:
                row.problem = "has an amount in both Money in and Money out. Keep one, or leave this row out."
                return
            if not money_in and not money_out:
                row.problem = "has no amount in Money in or Money out."
                return
            direction, value = ("in", money_in) if money_in else ("out", money_out)
    except ValueError:
        row.problem = "has an amount that could not be read as money, such as 24.50 or -24.50."
        return
    if value == 0:
        row.problem = "has an amount of 0.00, so there is nothing to bring in."
        return
    if value != value.quantize(Decimal("0.01")) or value >= Decimal("1e10"):
        row.problem = "has an amount that could not be read as money, such as 24.50 or -24.50."
        return
    row.direction, row.cents = direction, int(value * 100)


def plan(store: Records, led: ledger.Ledger, account: dict, sheet: Sheet, layout: Layout, today: date,
         ticks: set[int] | None = None, categories: dict[int, str] | None = None) -> Plan:
    """Check every row as if it were being brought in, keep nothing, and say what would happen.

    `ticks` are the rows the household ticked (None on the first preview: every row is ticked except likely repeats,
    rows before the starting date and rows that can't be brought in). `categories` are the words typed per row."""
    conn = store.conn
    style = dates.household_style(conn)
    currency_column = _find(sheet.headers, CURRENCY_WORDS, set())
    _offered, lookup = category_choices(conn, led)
    categories = categories or {}
    rows: list[Row] = []
    for number, cells in sheet.rows:
        row = Row(number, masked=number in set(sheet.masked))
        cell = lambda i: cells[i].strip() if i is not None and i < len(cells) else ""  # noqa: E731
        try:
            row.day = parse_date(cell(layout.date), layout.order)
        except ValueError as error:
            row.problem = str(error)
        row.payee = " ".join(cell(layout.description).split())
        if row.problem is None:
            _row_amount(row, cells, layout)
        code = cell(currency_column).upper()
        if row.problem is None and code and account.get("currency") and code != account["currency"]:
            row.problem = (f"is in {code}, and this account is in {account['currency']}. Nothing is converted: "
                           f"bring it into an account in {code}.")
        if row.problem is None and row.day > today.isoformat():
            row.problem = (f"is dated {dates.show(row.day, style)}, after today, so it can't be brought in. If the "
                           f"date order is wrong, change it above.")
        if row.problem is None and account.get("starting_on") and row.day < account["starting_on"]:
            row.early = True
        typed = " ".join(str(categories.get(number, "")).split())
        row.category_typed = typed
        if typed:
            row.category = lookup.get(typed.casefold())
            if row.category is None:
                row.category_problem = "is not one of the categories. Choose one from the list, or leave it blank."
        rows.append(row)
    _mark_repeats(conn, led, account["id"], rows)
    for row in rows:
        if ticks is None:
            row.ticked = row.can_tick and row.repeat is None and not row.early
        else:
            row.ticked = row.can_tick and row.number in ticks
    chosen = [r for r in rows if r.chosen]
    if chosen:
        wrong = store.check_create([(led.table("transactions"), r.values(account["id"])) for r in chosen], ACTOR)
        for position, problems in wrong.items():
            chosen[position].problem = "can't be saved: " + " ".join(
                f"{_field_word(f)} {m}" if f else m for f, m in problems.items())
            chosen[position].ticked = False
    return Plan(rows, currency_column, either_way(sheet, layout.date) and layout.order in ("dmy", "mdy"))


def _field_word(name: str) -> str:
    return {"happened_on": "The day", "account": "The account", "direction": "Money in or out",
            "amount": "The amount", "payee": "The description", "category": "The category"}.get(name, name)


def _mark_repeats(conn, led: ledger.Ledger, account_id: int, rows: list[Row]) -> None:
    """Mark the rows likely already recorded in this account: the same day, direction and amount as a transaction
    with a similar description, or as a move between accounts. Each recorded entry matches one row at most, so a
    second real purchase of the same price on the same day is not taken for a repeat. Rows of this file with the
    same day, amount and description are only noted: both are brought in unless the household unticks one."""
    pool: dict[tuple, list[str]] = {}
    for r in conn.execute(f"SELECT happened_on, direction, amount, payee FROM {led.table('transactions')} WHERE "
                          f"account = ? AND deleted_at IS NULL ORDER BY id", (account_id,)):
        pool.setdefault((r["happened_on"], r["direction"], r["amount"]), []).append(r["payee"] or "")
    moves: dict[tuple, int] = {}
    for r in conn.execute(f"SELECT happened_on, from_account, amount FROM {led.table('transfers')} WHERE "
                          f"(from_account = ? OR to_account = ?) AND deleted_at IS NULL", (account_id, account_id)):
        key = (r["happened_on"], "out" if r["from_account"] == account_id else "in", r["amount"])
        moves[key] = moves.get(key, 0) + 1
    seen: dict[tuple, int] = {}
    for row in rows:
        if row.problem is not None:
            continue
        key = (row.day, row.direction, row.cents)
        waiting = pool.get(key) or []
        match = next((i for i, payee in enumerate(waiting) if similar(payee, row.payee)), None)
        if match is not None:
            payee = waiting.pop(match)
            row.repeat = (f"Likely already recorded: {'money in' if row.direction == 'in' else 'money out'} of the "
                          f"same amount on this day" + (f", “{payee}”." if payee else "."))
        elif moves.get(key):
            moves[key] -= 1
            row.repeat = "Likely already recorded as a move between your accounts on this day, for the same amount."
        mine = key + (_normal(row.payee),)
        if mine in seen:
            row.same_in_file = (f"Row {seen[mine]} has the same day, amount and description. Both are brought in "
                                f"unless you untick one.")
        seen.setdefault(mine, row.number)


def fingerprint(account_id: int, carried: str, layout: Layout, repeats: list[int]) -> str:
    """What the household saw on the preview: the screened file read with this layout, and which rows were likely
    repeats. Their ticks and categories are read from the page as they are when Bring in is pressed."""
    shape = {k: v for k, v in layout.__dict__.items() if k != "remembered"}
    parts = [str(account_id), carried, json.dumps(shape, sort_keys=True), ",".join(map(str, sorted(repeats)))]
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()


# ----- adding, and Undo -----------------------------------------------------------------------------------------

def _info(store: Records, led: ledger.Ledger):
    return store.registry[led.table("transactions")]


def by_operation(store: Records, led: ledger.Ledger, operation: str) -> dict | None:
    """The bring-in a page's one-use operation number already saved, or None: a second press adds nothing."""
    row = store.conn.execute("SELECT id, at, after FROM core__audit WHERE action = ? AND table_name = ? AND "
                             "json_extract(after, '$.operation') = ?",
                             (ACTION, led.table("transactions"), operation)).fetchone()
    return {"id": row["id"], "at": row["at"], **json.loads(row["after"])} if row else None


def add(store: Records, led: ledger.Ledger, account: dict, rows: list[Row], layout: dict, operation: str) -> int:
    """Add every chosen row in one transaction, each through the ordinary create path with its own history entry,
    remember the layout for this account, and write one history entry for the whole bring-in. Returns that entry's
    id. Pressing twice adds them once."""
    info = _info(store, led)
    with db.transaction(store.conn):
        earlier = by_operation(store, led, operation)
        if earlier is not None:
            return earlier["id"]
        try:
            ids = [store.create_in(info.name, row.values(account["id"]), ACTOR) for row in rows]
        except ValidationError:
            raise StaleOrChanged("Your records changed since the rows were checked. Nothing was added. Here is the "
                                 "new check.") from None
        if led.rule.get("layouts"):
            saved = saved_layout(store.conn, led, account["id"])
            values = dict(layout, account=account["id"])
            if saved is None:
                store.create_in(led.table("layouts"), values, "person")
            elif any((saved.get(k) or "") != (v or "") for k, v in values.items()):
                store._update(store.registry[led.table("layouts")], saved["id"], values, "person")
        store._audit("person", ACTION, info, 0, None,
                     {"operation": operation, "ids": ids, "count": len(ids), "account": account["id"]})
        return store.conn.execute("SELECT MAX(id) FROM core__audit WHERE action = ?", (ACTION,)).fetchone()[0]


def summary(store: Records, led: ledger.Ledger, audit_id: int) -> dict | None:
    """One bring-in as saved: when, how many, into which account, its ids, and whether it was undone."""
    info = _info(store, led)
    row = store.conn.execute("SELECT id, at, after FROM core__audit WHERE id = ? AND action = ? AND table_name = ?",
                             (audit_id, ACTION, info.name)).fetchone()
    if row is None:
        return None
    found = {"id": row["id"], "at": row["at"], **json.loads(row["after"])}
    found["undone"] = store.conn.execute("SELECT 1 FROM core__audit WHERE action = ? AND table_name = ? AND "
                                         "json_extract(after, '$.bank_file') = ?",
                                         (UNDO_ACTION, info.name, audit_id)).fetchone() is not None
    return found


def recent(store: Records, led: ledger.Ledger, account_id: int, limit: int = 5) -> list[dict]:
    """The latest bring-ins into this account, newest first."""
    ids = [r[0] for r in store.conn.execute(
        "SELECT id FROM core__audit WHERE action = ? AND table_name = ? AND json_extract(after, '$.account') = ? "
        "ORDER BY id DESC LIMIT ?", (ACTION, led.table("transactions"), account_id, limit))]
    return [summary(store, led, i) for i in ids]


def undo_problem(store: Records, led: ledger.Ledger, found: dict) -> str | None:
    """Why Undo would not remove exactly what was brought in, or None when it can."""
    if found["undone"]:
        return "This was already undone."
    changed = sum(1 for record_id in found["ids"] if store.conn.execute(
        "SELECT 1 FROM core__audit WHERE table_name = ? AND record_id = ? AND id > ? LIMIT 1",
        (led.table("transactions"), record_id, found["id"])).fetchone())
    if changed:
        return (f"{changed} of these transactions {'was' if changed == 1 else 'were'} changed or deleted since, so "
                f"Undo would not put things back exactly. Change or delete them one by one instead.")
    from dashboard.core import records_ledger_money_back as money_back  # decision 0161
    name = money_back.table(led)
    if name and any(store.conn.execute(f"SELECT 1 FROM {name} WHERE deleted_at IS NULL AND (money_in = ? OR "
                                       f"money_out = ?)", (record_id, record_id)).fetchone()
                    for record_id in found["ids"]):
        return ("This bank file includes Money in linked to a purchase. Undo that link first, then undo this bank "
                "file.")
    return None


def undo(store: Records, led: ledger.Ledger, audit_id: int) -> int:
    """Remove every transaction one bring-in added, in one transaction (each kept in history and restorable, as
    every delete is). Refused, changing nothing, if any of them changed since or it was already undone."""
    info = _info(store, led)
    with db.transaction(store.conn):
        found = summary(store, led, audit_id)
        if found is None:
            raise PlainError("That bring-in could not be found.")
        problem = undo_problem(store, led, found)
        if problem:
            raise PlainError(problem)
        for record_id in found["ids"]:
            store._delete(info, record_id, "person", set(), f"{info.name}:{record_id}")
        store._audit("person", UNDO_ACTION, info, 0, None, {"bank_file": audit_id, "count": len(found["ids"])})
    return len(found["ids"])
