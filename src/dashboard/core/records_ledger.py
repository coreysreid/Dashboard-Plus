"""A money ledger (decision 0147): balances from each account's starting balance, moves between two accounts that are never spending or income, a month's money in and out by category, and the starter categories in the household's own words."""
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from datetime import date

from dashboard.core import fraud_guard, settings
from dashboard.core.schema import table_name

# The household's words for a category follow its country where the starter lists have them (AU, US or UK); any
# other country, or none chosen yet, reads the UK words. Changing country changes words only, never a saved key.
REGION_OF_COUNTRY = {"Australia": "au", "United States": "us", "United Kingdom": "uk"}
FALLBACK_REGION = "uk"
UNSORTED = "Not sorted yet"
MAX_TAGS = 10  # on one transaction, so a pasted statement line cannot make a pile of tags
MAX_TAG_LENGTH = 40
MAX_NAME_LENGTH = 60  # a household's own name for a category
CURRENCY = re.compile(r"^[A-Z]{3}$")
ROLES = ("transactions", "accounts", "transfers", "categories", "tags", "layouts",  # layouts: optional (0150)
         "budgets",  # budgets: optional, the household's monthly Money plans (0154)
         "money_back")  # money_back: optional, Money in a person linked to the purchase it came back for (0161)


class LedgerProblems(Exception):
    """Values a ledger cannot save, as {field: what is wrong}, like a ValidationError's problems."""

    def __init__(self, problems: dict[str, str]):
        self.problems = problems
        super().__init__(" ".join(f"{k}: {v}" for k, v in problems.items()))


@dataclass
class Ledger:
    """One module's ledger: its declaration (`rule`) and the real names of its five tables."""
    module: str
    title: str
    rule: dict

    def table(self, role: str) -> str:
        return table_name(self.module, self.rule[role])

    @property
    def groups(self) -> dict:
        return self.rule["groups"]

    @property
    def leaves(self) -> dict:
        return self.rule["leaves"]


def ledgers(registry: dict) -> list[Ledger]:
    """Every ledger whose module is switched on."""
    return [Ledger(info.module.name, info.module.title, info.table.ledger)
            for info in registry.values() if info.table.ledger]


def of_module(registry: dict, module: str) -> Ledger | None:
    return next((led for led in ledgers(registry) if led.module == module), None)


def role_of(registry: dict, info) -> tuple[Ledger, str] | None:
    """The ledger a table belongs to and its part in it ("accounts", "transactions", ...), or None."""
    for led in ledgers(registry):
        if led.module != info.module.name:
            continue
        for role in ROLES:
            if led.rule.get(role) == info.table.name:
                return led, role
    return None


# ----- words ---------------------------------------------------------------------------------------------------

def region(conn: sqlite3.Connection) -> str:
    return REGION_OF_COUNTRY.get(settings.get(conn, "household.country"), FALLBACK_REGION)


def changes(conn: sqlite3.Connection, led: Ledger) -> dict[str, dict]:
    """The household's own changes to starter categories, by key: {"id", "name", "archived"}."""
    rows = conn.execute(f"SELECT id, key, name, archived FROM {led.table('categories')} WHERE deleted_at IS NULL "
                        f"ORDER BY id")
    return {r["key"]: {"id": r["id"], "name": r["name"] or None, "archived": bool(r["archived"])} for r in rows}


def category_names(conn: sqlite3.Connection, led: Ledger) -> dict[str, str]:
    """Every category's name as the household reads it: its own name, else the starter words for its country."""
    where, own = region(conn), changes(conn, led)
    return {key: (own.get(key) or {}).get("name") or leaf["names"][where] for key, leaf in led.leaves.items()}


def group_names(conn: sqlite3.Connection, led: Ledger) -> dict[str, str]:
    where = region(conn)
    return {key: group["names"][where] for key, group in led.groups.items()}


def category_text(conn: sqlite3.Connection, led: Ledger, key, names: dict | None = None,
                  groups: dict | None = None) -> str:
    """"Groceries › Fruit and vegetables" for a key, "Not sorted yet" for none, the key itself if it is unknown.
    A page naming many rows passes `names` and `groups` read once, so it asks nothing per row (decision 0207)."""
    if key in (None, ""):
        return UNSORTED
    names = names if names is not None else category_names(conn, led)
    leaf = led.leaves.get(key)
    if leaf is None:
        return str(key)
    return f"{(groups if groups is not None else group_names(conn, led))[leaf['group']]} › {names[key]}"


def picker(conn: sqlite3.Connection, led: Ledger, current=None) -> list[tuple[str, list[tuple[str, str]]]]:
    """The categories to choose from, by group in the starter order: (group words, [(key, name)]). A put-away
    category is left out unless it is the one already saved."""
    names, own, groups = category_names(conn, led), changes(conn, led), group_names(conn, led)
    found = []
    for gkey in led.groups:
        items = [(key, names[key]) for key, leaf in led.leaves.items() if leaf["group"] == gkey
                 and (not (own.get(key) or {}).get("archived") or key == current)]
        if items:
            found.append((groups[gkey], items))
    return found


def money_words(cents: int, currency: str | None) -> str:
    """"1,234.50 AUD", "-30.00 AUD": whole cents with the currency's code."""
    sign = "-" if cents < 0 else ""
    whole, part = divmod(abs(int(cents)), 100)
    return f"{sign}{whole:,}.{part:02d} {currency or ''}".strip()


def balance_words(cents: int, currency: str | None, kind: str | None, owed: list[str]) -> str:
    """A balance in words: a card or loan below zero is what is owed ("250.00 AUD owed"), never just a minus."""
    if kind in owed and cents < 0:
        return f"{money_words(-cents, currency)} owed"
    if kind in owed and cents > 0:
        return f"{money_words(cents, currency)} in credit"
    return money_words(cents, currency)


# ----- checks on every save (called from the record service) -------------------------------------------------

def _closed(conn, led: Ledger, account_id) -> bool:
    row = conn.execute(f"SELECT status FROM {led.table('accounts')} WHERE id = ?", (account_id,)).fetchone()
    return row is not None and row["status"] == "closed"


def _currency(conn, led: Ledger, account_id) -> str | None:
    row = conn.execute(f"SELECT currency FROM {led.table('accounts')} WHERE id = ?", (account_id,)).fetchone()
    return row["currency"] if row else None


def _has_entries(conn, led: Ledger, account_id: int) -> bool:
    return bool(conn.execute(f"SELECT 1 FROM {led.table('transactions')} WHERE account = ? AND deleted_at IS NULL "
                             f"LIMIT 1", (account_id,)).fetchone() or
                conn.execute(f"SELECT 1 FROM {led.table('transfers')} WHERE (from_account = ? OR to_account = ?) "
                             f"AND deleted_at IS NULL LIMIT 1", (account_id, account_id)).fetchone())


def check(conn: sqlite3.Connection, registry: dict, info, cleaned: dict, current: dict | None,
          record_id: int | None) -> dict:
    """Refuse what a ledger cannot keep, with every problem in plain words; return values to save with it (an
    account's currency from Settings). `cleaned` holds the checked values being saved, `current` the saved record."""
    found = role_of(registry, info)
    if found is None:
        return {}
    led, role = found
    whole = dict(current or {}, **cleaned)

    def changed(name: str) -> bool:
        return current is None or (name in cleaned and cleaned[name] != current.get(name))

    problems, extra = {}, {}
    if role == "accounts":
        code = str(whole.get("currency") or "").strip().upper()
        if not code:
            code = settings.household_choice(conn, "currency") or ""
        if not code:
            problems["currency"] = ("say which currency this account is in, like AUD, or choose your household's "
                                    "usual currency in Settings.")
        elif not CURRENCY.match(code):
            problems["currency"] = "must be a three-letter currency code, like AUD, GBP or USD."
        elif current is not None and code != current.get("currency") and _has_entries(conn, led, record_id):
            problems["currency"] = ("can't change once money is recorded in this account. Add a new account for "
                                    "the other currency.")
        if code and (current is None or code != current.get("currency")):
            extra["currency"] = code
    elif role == "transactions":
        if whole.get("account") is not None and changed("account") and _closed(conn, led, whole["account"]):
            problems["account"] = "is closed. Open it again on its page before adding to it."
        key = whole.get("category")
        if key not in (None, ""):
            own = changes(conn, led).get(key) or {}
            if key not in led.leaves:
                problems["category"] = "must be one of the categories on the list. Choose one, or leave it as Not sorted yet."
            elif own.get("archived") and changed("category"):
                problems["category"] = "is put away. Choose another, or bring it back on the Money categories page."
        if len(whole.get("tags") or []) > MAX_TAGS:
            problems["tags"] = f"can have at most {MAX_TAGS} tags on one transaction."
        if current is not None and not problems:  # an entry in a money back link stays honest (decision 0161)
            from dashboard.core import records_ledger_money_back as money_back
            problems.update(money_back.check_transaction(conn, registry, led, whole, current, record_id))
    elif role == "transfers":
        source, target = whole.get("from_account"), whole.get("to_account")
        if source is not None and source == target:
            problems["to_account"] = "must be a different account from the one the money leaves."
        elif source is not None and target is not None:
            a, b = _currency(conn, led, source), _currency(conn, led, target)
            if a != b:
                problems["amount"] = (f"can't be moved between accounts in different currencies ({a} and {b}) yet. "
                                      f"Record it as money out of one account and money in to the other.")
        for name in ("from_account", "to_account"):
            if whole.get(name) is not None and changed(name) and _closed(conn, led, whole[name]):
                problems[name] = "is closed. Open it again on its page before moving money with it."
    elif role == "categories":
        key = whole.get("key")
        if current is not None and changed("key"):
            problems["key"] = "never changes, so past transactions keep their category. Change its name instead."
        elif key not in led.leaves:
            problems["key"] = "must be one of the starter categories on the Money categories page."
        else:
            other = conn.execute(f"SELECT id FROM {led.table('categories')} WHERE key = ? AND deleted_at IS NULL "
                                 f"AND id IS NOT ?", (key, record_id)).fetchone()
            if other is not None:
                problems["key"] = "already has your changes. Change that one instead."
        if len(str(whole.get("name") or "")) > MAX_NAME_LENGTH:
            problems["name"] = f"can be at most {MAX_NAME_LENGTH} letters."
    elif role == "tags":
        name = str(whole.get("name") or "")
        if len(name) > MAX_TAG_LENGTH:
            problems["name"] = f"can be at most {MAX_TAG_LENGTH} letters."
        elif conn.execute(f"SELECT 1 FROM {led.table('tags')} WHERE lower(name) = lower(?) AND deleted_at IS NULL "
                          f"AND id IS NOT ?", (name, record_id)).fetchone():
            problems["name"] = "is already a tag. Use that one, or choose another name."
    elif role == "budgets":
        from dashboard.core import records_ledger_plans as plans
        found_problems, extra = plans.check(conn, led, whole, cleaned, current, record_id)
        problems.update(found_problems)
    elif role == "money_back":
        from dashboard.core import records_ledger_money_back as money_back
        problems.update(money_back.check(conn, registry, led, whole, record_id))
    elif role == "layouts":
        if not (whole.get("amount_column") or whole.get("in_column") or whole.get("out_column")):
            problems["amount_column"] = "needs the heading of the amount column, or of the money in and money out columns."
        elif whole.get("amount_column") and (whole.get("in_column") or whole.get("out_column")):
            problems["amount_column"] = "is for one column with a minus sign. Leave it blank when the bank uses separate money in and money out columns."
        if whole.get("account") is not None and conn.execute(
                f"SELECT 1 FROM {led.table('layouts')} WHERE account = ? AND deleted_at IS NULL AND id IS NOT ?",
                (whole["account"], record_id)).fetchone():
            problems["account"] = "already has a bank file layout. Change that one instead."
    if problems:
        raise LedgerProblems(problems)
    return extra


def tag_names(text) -> list[str]:
    """The tags typed in one box, separated by commas: trimmed, blanks left out, each once whatever its case."""
    seen, names = set(), []
    for part in str(text or "").split(","):
        name = " ".join(part.split())
        if name and name.lower() not in seen:
            seen.add(name.lower())
            names.append(name)
    return names


def resolve_tags(conn: sqlite3.Connection, registry: dict, info, values: dict, make) -> dict:
    """Tags typed by name (`{"names": [...]}` in the tags column) as tag ids: an existing tag whatever its case,
    or a new one made with `make(tag table info, values)` in the same save. Every name is checked first, so a
    refused one makes no tag at all. Values without typed names are returned as they are."""
    found = role_of(registry, info)
    if found is None or found[1] != "transactions" or not isinstance(values.get("tags"), dict):
        return values
    led = found[0]
    names = tag_names(", ".join(values["tags"].get("names") or []))
    if len(names) > MAX_TAGS:
        raise LedgerProblems({"tags": f"can have at most {MAX_TAGS} tags on one transaction."})
    for name in names:
        if len(name) > MAX_TAG_LENGTH:
            raise LedgerProblems({"tags": f"can each be at most {MAX_TAG_LENGTH} letters."})
        refused = fraud_guard.check(name, None)
        if refused:
            raise LedgerProblems({"tags": refused})
    ids = []
    for name in names:
        row = conn.execute(f"SELECT id FROM {led.table('tags')} WHERE lower(name) = lower(?) AND deleted_at IS NULL "
                           f"ORDER BY id LIMIT 1", (name,)).fetchone()
        ids.append(row["id"] if row else make(registry[led.table("tags")], {"name": name}))
    return dict(values, tags=ids)


# ----- balances, one account's entries and a month --------------------------------------------------------------

def accounts(conn: sqlite3.Connection, led: Ledger) -> list[dict]:
    """Every account with its balance worked out from its starting balance and what was recorded on or after its
    starting date. `earlier` counts entries dated before it, listed but not counted."""
    found = []
    for acc in conn.execute(f"SELECT * FROM {led.table('accounts')} WHERE deleted_at IS NULL ORDER BY "
                            f"status = 'closed', lower(name), id"):
        acc = dict(acc)
        since, balance, counted, earlier = acc["starting_on"], acc["starting_balance"] or 0, 0, 0
        for entry in _raw_entries(conn, led, acc["id"]):
            if since and entry["day"] < since:
                earlier += 1
                continue
            counted += 1
            balance += entry["signed"]
        found.append(dict(acc, balance=balance, counted=counted, earlier=earlier,
                          words=balance_words(balance, acc["currency"], acc["kind"], led.rule["owed"]),
                          start_words=balance_words(acc["starting_balance"] or 0, acc["currency"], acc["kind"],
                                                    led.rule["owed"])))
    return found


def _raw_entries(conn, led: Ledger, account_id: int) -> list[dict]:
    """One account's accepted, undeleted transactions and moves, oldest first, each with its signed amount."""
    entries = []
    for row in conn.execute(f"SELECT * FROM {led.table('transactions')} WHERE account = ? AND deleted_at IS NULL "
                            f"AND review_status = 'confirmed'", (account_id,)):
        row = dict(row)
        sign = 1 if row["direction"] == "in" else -1
        entries.append({"kind": "transaction", "id": row["id"], "day": row["happened_on"], "row": row,
                        "direction": row["direction"], "amount": row["amount"], "signed": sign * row["amount"]})
    for row in conn.execute(f"SELECT * FROM {led.table('transfers')} WHERE (from_account = ? OR to_account = ?) "
                            f"AND deleted_at IS NULL AND review_status = 'confirmed'", (account_id, account_id)):
        row = dict(row)
        leaving = row["from_account"] == account_id
        entries.append({"kind": "transfer", "id": row["id"], "day": row["happened_on"], "row": row,
                        "direction": "out" if leaving else "in", "amount": row["amount"],
                        "signed": -row["amount"] if leaving else row["amount"],
                        "other": row["to_account"] if leaving else row["from_account"]})
    entries.sort(key=lambda e: (e["day"], e["row"]["created_at"], e["kind"], e["id"]))
    return entries


def entries(conn: sqlite3.Connection, led: Ledger, account: dict) -> list[dict]:
    """One account's entries, newest first, each with the balance after it (None for one dated before the starting
    date, which is not counted)."""
    balance, found = account["starting_balance"] or 0, []
    tag_rows = conn.execute(f"SELECT j.from_id, t.name FROM {led.table('transactions')}__tags j JOIN "
                            f"{led.table('tags')} t ON t.id = j.to_id ORDER BY lower(t.name)").fetchall()
    tags: dict[int, list[str]] = {}
    for row in tag_rows:
        tags.setdefault(row["from_id"], []).append(row["name"])
    for entry in _raw_entries(conn, led, account["id"]):
        counted = not account["starting_on"] or entry["day"] >= account["starting_on"]
        if counted:
            balance += entry["signed"]
        entry.update(counted=counted, after=balance if counted else None,
                     tags=tags.get(entry["id"], []) if entry["kind"] == "transaction" else [])
        found.append(entry)
    return list(reversed(found))


def months_with_entries(conn: sqlite3.Connection, led: Ledger) -> list[str]:
    """The months ("2026-11") that have a transaction, newest first."""
    return [r[0] for r in conn.execute(
        f"SELECT DISTINCT substr(happened_on, 1, 7) FROM {led.table('transactions')} WHERE deleted_at IS NULL "
        f"AND review_status = 'confirmed' ORDER BY 1 DESC")]


def currencies(conn: sqlite3.Connection, led: Ledger) -> list[str]:
    return [r[0] for r in conn.execute(f"SELECT DISTINCT currency FROM {led.table('accounts')} WHERE deleted_at IS "
                                       f"NULL AND currency IS NOT NULL ORDER BY currency")]


def month(conn: sqlite3.Connection, led: Ledger, first: date, currency: str) -> dict:
    """One month's money in and money out in one currency, by group and category, from transactions only: a move
    between two of the household's accounts is never spending or income, so it is counted apart and never added.
    Every amount is whole cents; nothing in another currency is added or converted."""
    last = date(first.year + first.month // 12, first.month % 12 + 1, 1)
    names, groups = category_names(conn, led), group_names(conn, led)
    rows = conn.execute(
        f"SELECT t.direction, t.category, t.amount FROM {led.table('transactions')} t JOIN {led.table('accounts')} a "
        f"ON a.id = t.account WHERE t.deleted_at IS NULL AND t.review_status = 'confirmed' AND a.currency = ? "
        f"AND t.happened_on >= ? AND t.happened_on < ?", (currency, first.isoformat(), last.isoformat())).fetchall()
    sides = {}
    for direction in ("in", "out"):
        by_group: dict[str, dict] = {}
        for row in (r for r in rows if r["direction"] == direction):
            key = row["category"] if row["category"] in led.leaves else ""
            gkey = led.leaves[key]["group"] if key else ""
            group = by_group.setdefault(gkey, {"key": gkey, "name": groups.get(gkey, UNSORTED), "total": 0,
                                               "count": 0, "categories": {}})
            leaf = group["categories"].setdefault(key, {"key": key, "name": names.get(key, UNSORTED), "total": 0,
                                                        "count": 0})
            for part in (group, leaf):
                part["total"] += row["amount"]
                part["count"] += 1
        order = list(led.groups) + [""]
        listed = []
        for gkey in sorted(by_group, key=order.index):
            group = by_group[gkey]
            keys = list(led.leaves) + [""]
            group["categories"] = [group["categories"][k] for k in sorted(group["categories"], key=keys.index)]
            listed.append(group)
        sides[direction] = {"groups": listed, "total": sum(g["total"] for g in listed),
                            "count": sum(g["count"] for g in listed)}
    moves = conn.execute(
        f"SELECT COUNT(*) FROM {led.table('transfers')} m JOIN {led.table('accounts')} a ON a.id = m.from_account "
        f"WHERE m.deleted_at IS NULL AND m.review_status = 'confirmed' AND a.currency = ? AND m.happened_on >= ? "
        f"AND m.happened_on < ?", (currency, first.isoformat(), last.isoformat())).fetchone()[0]
    return {"first": first, "currency": currency, "in": sides["in"], "out": sides["out"], "moves": moves,
            "unsorted": sum(g["count"] for side in sides.values() for g in side["groups"] if not g["key"])}


def _cost_rows(conn: sqlite3.Connection, led: Ledger, per: str, record_id: int, first: date, last: date) -> list:
    """The confirmed, undeleted Money out linked to one record through a declared `costs` link, between two days."""
    if per not in {c["per"] for c in led.rule.get("costs") or []}:
        return []
    return conn.execute(
        f"SELECT t.category, t.amount, t.happened_on, a.currency FROM {led.table('transactions')} t "
        f"JOIN {led.table('accounts')} a ON a.id = t.account WHERE t.deleted_at IS NULL "
        f"AND t.review_status = 'confirmed' AND t.direction = 'out' AND t.{per} = ? AND t.happened_on >= ? "
        f"AND t.happened_on <= ?", (int(record_id), first.isoformat(), last.isoformat())).fetchall()


def costs(conn: sqlite3.Connection, led: Ledger, per: str, record_id: int, first: date, last: date) -> list[dict]:
    """Running costs (decision 0166): the confirmed Money out linked to one record through the declared link `per`,
    from `first` to `last`, by category, one block per currency (nothing is converted or added across currencies).
    Money in, money back and moves between accounts are never taken off or added; every amount is whole cents."""
    names, groups = category_names(conn, led), group_names(conn, led)
    rows = _cost_rows(conn, led, per, record_id, first, last)
    order = list(led.leaves) + [""]
    blocks: dict[str, dict] = {}
    for row in rows:
        block = blocks.setdefault(row["currency"] or "", {"currency": row["currency"] or "", "total": 0, "count": 0,
                                                          "categories": {}})
        key = row["category"] if row["category"] in led.leaves else ""
        leaf = block["categories"].setdefault(key, {"key": key, "name": category_text(conn, led, key, names, groups),
                                                    "total": 0, "count": 0})
        for part in (block, leaf):
            part["total"] += row["amount"]
            part["count"] += 1
    for block in blocks.values():
        block["categories"] = [block["categories"][k] for k in sorted(block["categories"], key=order.index)]
    return [blocks[c] for c in sorted(blocks)]


def costs_by_month(conn: sqlite3.Connection, led: Ledger, per: str, record_id: int, first: date,
                   last: date) -> list[dict]:
    """Running costs month by month (decision 0187): the same Money out as `costs`, one block per currency, each with
    every calendar month from `first` to `last` in order, a month with nothing recorded kept with a count of 0 (it
    is never called missed or zero spending). Nothing is converted or added across currencies."""
    months, day = [], date(first.year, first.month, 1)
    while day <= last:
        months.append(day)
        day = date(day.year + day.month // 12, day.month % 12 + 1, 1)
    blocks: dict[str, dict] = {}
    for row in _cost_rows(conn, led, per, record_id, first, last):
        currency = row["currency"] or ""
        block = blocks.setdefault(currency, {"currency": currency, "total": 0, "count": 0,
                                             "months": {m: {"first": m, "total": 0, "count": 0} for m in months}})
        happened = date.fromisoformat(str(row["happened_on"])[:10])
        for part in (block, block["months"][date(happened.year, happened.month, 1)]):
            part["total"] += row["amount"]
            part["count"] += 1
    for block in blocks.values():
        block["months"] = list(block["months"].values())
    return [blocks[c] for c in sorted(blocks)]
