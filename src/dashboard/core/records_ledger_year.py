"""A year in Money (decision 0172): recorded Money in and Money out over a chosen period in one currency, by group and category, moves left out, pre-start, unsorted and unusual entries named, and the entries a household chose to look through for tax time."""
from __future__ import annotations

import hashlib
import sqlite3
from datetime import date, timedelta

from dashboard.core import dates
from dashboard.core.records_ledger import UNSORTED, Ledger, category_names, changes, group_names, money_words

# The three ways to choose the period. None of them names or infers a country's legal tax year (Lane B's plan).
PERIODS = {"calendar": "Calendar year", "from_month": "A year starting in the month you choose",
           "own": "Choose my own dates"}
NEEDS_REVIEW = "Category needs review"
PUT_AWAY = "Put away for new entries"
OUTSIDE = {"out": "Outside the usual Money out groups; check its category",
           "in": "Outside the usual Money in groups; check its category"}
DIRECTION_WORDS = {"out": "Money out", "in": "Money in"}
# A group's usual direction from its flow in groups.csv: spending groups for Money out, "income" for Money in.
FLOW_OF = {"out": "expense", "in": "income"}
REVIEW_KEY, OUTSIDE_KEY = "?review", "?outside"  # never a starter key: those are letters and underscores only


class PeriodProblem(ValueError):
    """A period that cannot be read, in plain words."""


def period(kind: str | None, year, starts, first_text, last_text, style: str, today: date) -> tuple[date, date]:
    """The first and last day (inclusive) of the chosen period: a calendar year, the 12 months from a chosen month,
    or the household's own first and last day typed in its own date order."""
    if kind == "own":
        try:
            first = date.fromisoformat(dates.parse(first_text or "", style))
            last = date.fromisoformat(dates.parse(last_text or "", style))
        except ValueError as error:
            raise PeriodProblem(f"Type the first and last day. {error}") from None
        if last < first:
            raise PeriodProblem("The last day must be on or after the first day.")
        return first, last
    try:
        year = max(1900, min(int(year), 9998))
    except (TypeError, ValueError):
        year = today.year
    month = 1
    if kind == "from_month":
        try:
            month = max(1, min(int(starts), 12))
        except (TypeError, ValueError):
            month = 1
    first = date(year, month, 1)
    return first, date(year + 1, month, 1) - timedelta(days=1)


def months_in(first: date, last: date) -> list[date]:
    """The first day of every month the period touches, in order."""
    found, at = [], first.replace(day=1)
    while at <= last:
        found.append(at)
        at = date(at.year + at.month // 12, at.month % 12 + 1, 1)
    return found


def _rows(conn: sqlite3.Connection, led: Ledger, first: date, last: date, currency: str) -> list[dict]:
    """The accepted, undeleted transactions dated in the period, in accounts of one currency, oldest first."""
    return [dict(r) for r in conn.execute(
        f"SELECT t.id, t.happened_on, t.direction, t.amount, t.category, t.payee, t.updated_at, t.row_revision, "
        f"t.account, a.starting_on FROM {led.table('transactions')} t JOIN {led.table('accounts')} a ON "
        f"a.id = t.account WHERE t.deleted_at IS NULL AND t.review_status = 'confirmed' AND a.currency = ? AND "
        f"t.happened_on >= ? AND t.happened_on <= ? ORDER BY t.happened_on, t.id",
        (currency, first.isoformat(), last.isoformat()))]


def count(conn: sqlite3.Connection, led: Ledger, first: date, last: date, currency: str) -> int:
    """How many entries the period has, the only thing said before Show."""
    return len(_rows(conn, led, first, last, currency))


def place(led: Ledger, direction: str, key) -> tuple[str, str]:
    """Where one entry belongs within its direction: (group key, category key). Blank is Not sorted yet; a key the
    starter list does not know goes to Category needs review; a category from the other direction's groups stays in
    its own direction, under Outside the usual groups. Every entry has exactly one place."""
    if key in (None, ""):
        return "", ""
    leaf = led.leaves.get(key)
    if leaf is None:
        return REVIEW_KEY, str(key)
    if led.groups[leaf["group"]].get("flow") != FLOW_OF[direction]:
        return OUTSIDE_KEY, key
    return leaf["group"], key


def year(conn: sqlite3.Connection, led: Ledger, first: date, last: date, currency: str) -> dict:
    """Money in and Money out recorded from `first` to `last` (inclusive) in one currency, each direction apart and
    never netted, by group and category in the starter order, worked out from live records every time. Moves
    between the household's accounts are counted apart and never added; nothing in another currency is added."""
    rows = _rows(conn, led, first, last, currency)
    names, groups, own = category_names(conn, led), group_names(conn, led), changes(conn, led)
    group_order = list(led.groups) + [OUTSIDE_KEY, "", REVIEW_KEY]
    leaf_order = list(led.leaves)
    sides = {}
    for direction in ("out", "in"):
        by_group: dict[str, dict] = {}
        for row in (r for r in rows if r["direction"] == direction):
            gkey, key = place(led, direction, row["category"])
            gname = {"": UNSORTED, REVIEW_KEY: NEEDS_REVIEW, OUTSIDE_KEY: OUTSIDE[direction]}.get(gkey) or groups[gkey]
            group = by_group.setdefault(gkey, {"key": gkey, "name": gname, "total": 0, "count": 0, "categories": {}})
            name = names.get(key) or (UNSORTED if key == "" else NEEDS_REVIEW)
            leaf = group["categories"].setdefault(key, {
                "key": key, "name": name, "total": 0, "count": 0,
                "put_away": bool((own.get(key) or {}).get("archived")), "pickable": gkey != REVIEW_KEY})
            for part in (group, leaf):
                part["total"] += row["amount"]
                part["count"] += 1
        listed = []
        for gkey in sorted(by_group, key=group_order.index):
            group = by_group[gkey]
            group["categories"] = [group["categories"][k] for k in sorted(
                group["categories"], key=lambda k: (leaf_order.index(k) if k in led.leaves else len(leaf_order), k))]
            listed.append(group)
        sides[direction] = {"groups": listed, "total": sum(g["total"] for g in listed),
                            "count": sum(g["count"] for g in listed)}
    early = [r for r in rows if r["starting_on"] and r["happened_on"] < r["starting_on"]]
    moves = conn.execute(
        f"SELECT COUNT(*) FROM {led.table('transfers')} m JOIN {led.table('accounts')} a ON a.id = m.from_account "
        f"WHERE m.deleted_at IS NULL AND m.review_status = 'confirmed' AND a.currency = ? AND m.happened_on >= ? "
        f"AND m.happened_on <= ?", (currency, first.isoformat(), last.isoformat())).fetchone()[0]
    by_month = []
    for start in months_in(first, last):
        month_key = start.strftime("%Y-%m")
        found = [r for r in rows if r["happened_on"][:7] == month_key]
        by_month.append({"first": start, "key": month_key,
                         **{d: sum(r["amount"] for r in found if r["direction"] == d) for d in ("in", "out")},
                         **{f"{d}_count": sum(1 for r in found if r["direction"] == d) for d in ("in", "out")}})
    return {"first": first, "last": last, "currency": currency, "out": sides["out"], "in": sides["in"],
            "moves": moves, "count": len(rows), "early_count": len(early), "early": sum(r["amount"] for r in early),
            "months": by_month,
            "unsorted": sum(g["count"] for s in sides.values() for g in s["groups"] if g["key"] == ""),
            "needs_review": sum(g["count"] for s in sides.values() for g in s["groups"] if g["key"] == REVIEW_KEY),
            "outside": sum(g["count"] for s in sides.values() for g in s["groups"] if g["key"] == OUTSIDE_KEY)}


def summary(view: dict) -> str:
    """The year in one plain line, the same facts as the tables: each Money out group, then each direction's total,
    then the moves left out. "200.00 AUD Groceries; 50.00 AUD Getting around; 260.00 AUD Money out recorded. ..." """
    currency = view["currency"]
    parts = [f"{money_words(g['total'], currency)} {g['name']}" for g in view["out"]["groups"]]
    parts.append(f"{money_words(view['out']['total'], currency)} Money out recorded")
    words = "; ".join(parts) + f". {money_words(view['in']['total'], currency)} Money in recorded."
    if view["moves"]:
        words += f" {view['moves']} move{'' if view['moves'] == 1 else 's'} left out."
    return words


def choices(view: dict) -> dict[str, list[dict]]:
    """What the household may tick for tax time, per direction: each category that has entries in this period, the
    Not sorted yet bucket apart, and never a category that needs review. Nothing is ticked because of its name."""
    found = {}
    for direction in ("out", "in"):
        items = []
        for group in view[direction]["groups"]:
            for leaf in group["categories"]:
                if leaf["pickable"]:
                    items.append({"value": f"{direction}:{leaf['key']}", "name": leaf["name"], "group": group["name"],
                                  "count": leaf["count"], "unsorted": leaf["key"] == "",
                                  "put_away": leaf["put_away"]})
        found[direction] = sorted(items, key=lambda i: i["unsorted"])  # Not sorted yet last, plainly apart
    return found


def chosen_entries(conn: sqlite3.Connection, led: Ledger, first: date, last: date, currency: str,
                   picks: set[str], removed: set[int]) -> dict:
    """The entries in the ticked categories, in date order, each once, with those taken off this temporary list
    set apart. Nothing here edits a Money record or says what can be claimed; totals are review aids."""
    names = category_names(conn, led)
    listed, gone = [], []
    for row in _rows(conn, led, first, last, currency):
        gkey, key = place(led, row["direction"], row["category"])
        if gkey == REVIEW_KEY or f"{row['direction']}:{key}" not in picks:
            continue
        row["category_words"] = names.get(key) or UNSORTED
        (gone if row["id"] in removed else listed).append(row)
    totals = {d: sum(r["amount"] for r in listed if r["direction"] == d) for d in ("out", "in")}
    counts = {d: sum(1 for r in listed if r["direction"] == d) for d in ("out", "in")}
    return {"entries": listed, "removed": gone, "totals": totals, "counts": counts}


def fingerprint(conn: sqlite3.Connection, led: Ledger, first: date, last: date, currency: str) -> str:
    """A short mark of the period's entries and category words as they stand: a correction, delete, restore, new
    entry or category change gives a different mark, so a list made earlier is checked again, never trusted."""
    digest = hashlib.sha256()
    for row in _rows(conn, led, first, last, currency):
        digest.update(repr((row["id"], row["row_revision"], row["updated_at"], row["happened_on"], row["amount"],
                            row["direction"], row["category"], row["account"])).encode())
    for key, change in sorted(changes(conn, led).items()):
        digest.update(repr((key, change["name"], change["archived"])).encode())
    return digest.hexdigest()[:16]
