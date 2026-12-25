"""Filtering a list in plain words (decision 0394): up to three conditions such as "Category is Pantry", checked against the values a list shows, never against a private column."""
from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from dashboard.core import dates, fraud_guard

MAX_CONDITIONS = 3
MAX_VALUE = 80
NO_VALUE = ("empty", "filled")
WORDS = {"is": "is", "not": "is not", "contains": "contains", "before": "is before", "after": "is after",
         "empty": "is empty", "filled": "is not empty"}
NUMBER_WORDS = {"before": "is less than", "after": "is more than"}
TEXTUAL = ("text", "longtext", "link")
NUMBERS = ("integer", "decimal", "measure", "money")
DATES = ("date", "datetime")
FILTERABLE = TEXTUAL + NUMBERS + DATES + ("choice", "boolean")  # what the list shows as words, numbers, dates and yes or no


@dataclass(frozen=True)
class Condition:
    """One "Show only rows where <column> <way> <value>"; `value` is already in its stored form (a date as 2026-12-25)."""
    column: str
    op: str
    value: str = ""


def ops_for(column) -> list[str]:
    """The ways a column can be tested, in the order the box shows them."""
    if column.type == "boolean":
        return ["is", "not"]
    if column.type == "choice":
        return ["is", "not", "empty", "filled"]
    if column.type in NUMBERS or column.type in DATES:
        return ["is", "not", "before", "after", "empty", "filled"]
    return ["is", "not", "contains", "empty", "filled"]


def words(column, op: str) -> str:
    return NUMBER_WORDS.get(op, WORDS[op]) if column.type in NUMBERS else WORDS[op]


def fold(text) -> str:
    """Capitals and accents ignored, as file names are (decision 0392)."""
    plain = unicodedata.normalize("NFKD", str(text or "").casefold())
    return "".join(ch for ch in plain if not unicodedata.combining(ch)).strip()


def _number(text: str) -> Decimal:
    number = Decimal(text.replace(",", "").strip())
    if not number.is_finite() or abs(number) >= Decimal("1e12"):
        raise InvalidOperation
    return number


def _value(column, op: str, typed: str, style: str) -> str:
    """The typed value in its stored form, or ValueError with a short plain reason."""
    typed = " ".join(str(typed or "").split())
    if op in NO_VALUE:
        return ""
    if not typed:
        raise ValueError("needs something to compare with")
    if len(typed) > MAX_VALUE:
        raise ValueError(f"is longer than {MAX_VALUE} letters")
    refused = fraud_guard.check(typed, None)
    if refused:
        raise ValueError("looks like a private number, which cannot be used here")
    if column.type == "boolean":
        word = typed.lower()
        if word in ("yes", "y", "true", "1", "ticked"):
            return "yes"
        if word in ("no", "n", "false", "0"):
            return "no"
        raise ValueError("needs Yes or No")
    if column.type == "choice":
        found = [c.key for c in column.choices if typed.lower() in (c.key.lower(), c.label.lower())]
        if not found:
            raise ValueError("needs one of the choices")
        return found[0]
    if column.type in NUMBERS:
        try:
            return format(_number(typed), "f")
        except InvalidOperation:
            raise ValueError("needs a number") from None
    if column.type in DATES:
        try:
            return dates.parse(typed, style)
        except ValueError:
            raise ValueError("needs a date such as " + dates.SHORT[style]) from None
    return typed


def parse(values, columns: dict, style: str = dates.DAY_FIRST) -> tuple[list[Condition], list[str]]:
    """The conditions asked for in an address or form (`fc1`, `fo1`, `fv1` to `fc3`, `fo3`, `fv3`) and what was left out,
    in words. `columns` holds the only columns that may be used; any other name, or a way that does not suit the column,
    is dropped. A row with no column chosen is blank, not a problem."""
    found: list[Condition] = []
    problems: list[str] = []
    for n in range(1, MAX_CONDITIONS + 1):
        name, op = values.get(f"fc{n}", ""), values.get(f"fo{n}", "")
        if not name:
            continue
        column = columns.get(name)
        if column is None or op not in WORDS:
            continue
        if op not in ops_for(column):
            problems.append(f"Condition {n} was left out: \"{words(column, op)}\" does not suit that column.")
            continue
        try:
            found.append(Condition(name, op, _value(column, op, values.get(f"fv{n}", ""), style)))
        except ValueError as error:
            problems.append(f"Condition {n} was left out: the value {error}.")
    return found, problems


def params(conditions) -> dict:
    """The conditions as address parameters, for a link or a hidden field."""
    out = {}
    for n, c in enumerate(conditions, 1):
        out |= {f"fc{n}": c.column, f"fo{n}": c.op, f"fv{n}": c.value}
    return out


def encode(conditions) -> str:
    """The conditions as saved with a view: column names, ways and typed values, nothing from a record."""
    return json.dumps([[c.column, c.op, c.value] for c in conditions], separators=(",", ":")) if conditions else ""


def decode(text, columns: dict) -> list[Condition]:
    """A saved view's conditions; one for a column that may no longer be used is left out."""
    try:
        items = json.loads(text) if text else []
    except ValueError:
        return []
    found = []
    for item in items[:MAX_CONDITIONS] if isinstance(items, list) else []:
        if isinstance(item, list) and len(item) == 3 and all(isinstance(x, str) for x in item) and item[0] in columns \
                and item[1] in ops_for(columns[item[0]]):
            found.append(Condition(*item))
    return found


def sentence(column_label: str, column, condition: Condition, shown: str) -> str:
    """"Category is Pantry", for the plain list of conditions in use; `shown` is the value as the list shows it."""
    return f"{column_label} {words(column, condition.op)}" + ("" if condition.op in NO_VALUE else f" {shown}")


def _compare(op: str, left, right) -> bool:
    return {"is": left == right, "not": left != right, "before": left < right, "after": left > right}[op]


def matches(column, condition: Condition, raw, shown: str) -> bool:
    """Whether one row passes one condition. `raw` is the stored value, `shown` what the list shows for it."""
    blank = raw is None or raw == "" or raw == []
    op = condition.op
    if op == "empty":
        return blank
    if op == "filled":
        return not blank
    kind = column.type
    if kind == "boolean":
        same = not blank and bool(int(raw)) == (condition.value == "yes")
        return same if op == "is" else not same
    if kind == "choice":
        return (raw == condition.value) == (op == "is")
    if blank:
        return op == "not"  # a blank is not equal to anything, and is neither before nor after
    if kind in NUMBERS:
        try:
            have = Decimal(str(raw))
        except InvalidOperation:
            return op == "not"
        want = Decimal(condition.value) * (100 if kind == "money" else 1)  # money is kept in whole cents
        return _compare(op, have, want)
    if kind in DATES:
        return _compare(op, str(raw)[:10], condition.value)
    have, want = fold(shown), fold(condition.value)
    if op == "contains":
        return want in have
    return _compare(op, have, want)
