"""Monthly Money plans (decision 0154): an amount planned for one Money out group or category in one currency, compared with the confirmed Money out recorded that month, with unused amounts carried forward when chosen, money back kept separate and moves between accounts never counted."""
from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from decimal import ROUND_CEILING, Decimal

from dashboard.core import dates, settings
from dashboard.core.records_ledger import CURRENCY, UNSORTED, Ledger, category_names, changes, group_names, money_words

GROUP = "group:"  # a plan's scope is a category key, or "group:<key>" for a whole group
LONGEST_CHAIN = 600  # months of carried amounts read back at most (50 years), so a page can never loop for long


# ----- scopes ----------------------------------------------------------------------------------------------------

def of_table(registry: dict, info) -> Ledger | None:
    """The ledger whose Money plans `info` holds, or None for any other table."""
    from dashboard.core.records_ledger import role_of
    found = role_of(registry, info)
    return found[0] if found and found[1] == "budgets" else None


def spending_groups(led: Ledger) -> list[str]:
    """The keys of the groups that are Money out (flow "expense"); income groups can never have a plan."""
    return [key for key, group in led.groups.items() if group.get("flow") != "income"]


def covered(led: Ledger, scope: str | None) -> set[str]:
    """The category keys a plan's scope covers: every category of a whole group, or the one category."""
    scope = str(scope or "")
    if scope.startswith(GROUP):
        gkey = scope[len(GROUP):]
        return {key for key, leaf in led.leaves.items() if leaf["group"] == gkey}
    return {scope} if scope in led.leaves else set()


def valid_scope(led: Ledger, scope) -> bool:
    scope = str(scope or "")
    if scope.startswith(GROUP):
        return scope[len(GROUP):] in spending_groups(led)
    return scope in led.leaves and led.leaves[scope]["group"] in spending_groups(led)


def short_name(conn: sqlite3.Connection, led: Ledger, scope, names: dict | None = None) -> str:
    """"Getting around" for a whole group, "Vehicle registration" for a category: the words a message names."""
    scope = str(scope or "")
    if scope.startswith(GROUP):
        return group_names(conn, led).get(scope[len(GROUP):], scope)
    names = names if names is not None else category_names(conn, led)
    return names.get(scope, scope)


def scope_text(conn: sqlite3.Connection, led: Ledger, scope, names: dict | None = None) -> str:
    """"Getting around, the whole group" or "Getting around › Vehicle registration", as a list or record reads it."""
    scope = str(scope or "")
    if scope.startswith(GROUP):
        return f"{short_name(conn, led, scope)}, the whole group"
    leaf = led.leaves.get(scope)
    if leaf is None:
        return scope or UNSORTED
    return f"{group_names(conn, led)[leaf['group']]} › {short_name(conn, led, scope, names)}"


def picker(conn: sqlite3.Connection, led: Ledger, current=None) -> list[tuple[str, list[tuple[str, str]]]]:
    """What a plan can cover, by Money out group: the whole group first, then its categories in the household's
    words. A put-away category is left out unless it is the one already saved."""
    names, own, groups = category_names(conn, led), changes(conn, led), group_names(conn, led)
    found = []
    for gkey in spending_groups(led):
        items = [(GROUP + gkey, f"All of {groups[gkey]}")]
        items += [(key, names[key]) for key, leaf in led.leaves.items() if leaf["group"] == gkey
                  and (not (own.get(key) or {}).get("archived") or key == current)]
        found.append((groups[gkey], items))
    return found


# ----- months ----------------------------------------------------------------------------------------------------

def first_of(value) -> date | None:
    if value in (None, ""):
        return None
    day = value if isinstance(value, date) else date.fromisoformat(str(value)[:10])
    return day.replace(day=1)


def shift(first: date, months: int) -> date:
    index = first.year * 12 + first.month - 1 + months
    return date(index // 12, index % 12 + 1, 1)


def month_name(first: date) -> str:
    return f"{dates.MONTHS[first.month - 1]} {first.year}"


def days_words(first: date, today: date) -> str:
    """How much of the month is left, in words: "2 days left in November, counting today"."""
    last = shift(first, 1) - timedelta(days=1)
    name = dates.MONTHS[first.month - 1]
    if today < first:
        return f"{name} has not started yet"
    if today > last:
        return f"{name} has ended"
    left = (last - today).days + 1
    return "Today is the last day of " + name if left == 1 else f"{left} days left in {name}, counting today"


# ----- checks on every save (from records_ledger.check) ------------------------------------------------------

def _overlaps(a_start: str, a_end, b_start: str, b_end) -> bool:
    return (b_end in (None, "") or a_start <= b_end) and (a_end in (None, "") or b_start <= a_end)


def check(conn: sqlite3.Connection, led: Ledger, whole: dict, cleaned: dict, current: dict | None,
          record_id: int | None) -> tuple[dict, dict]:
    """Refuse a plan Money cannot compare honestly: an unknown or income scope, a currency that is not a three-letter
    code, or a second plan that would count the same Money out twice in a month. Return (problems, values to save
    with it: the currency from Settings, both months as their first day)."""
    problems, extra = {}, {}
    scope = whole.get("scope")
    own = changes(conn, led)
    if not valid_scope(led, scope):
        problems["scope"] = "must be one Money out group or category from the list."
    elif scope in own and own[scope].get("archived") and (current is None or scope != current.get("scope")):
        problems["scope"] = "is put away. Choose another, or bring it back on the Money categories page."
    code = str(whole.get("currency") or "").strip().upper() or settings.household_choice(conn, "currency") or ""
    if not code:
        problems["currency"] = ("say which currency this plan is in, like AUD, or choose your household's usual "
                                "currency in Settings.")
    elif not CURRENCY.match(code):
        problems["currency"] = "must be a three-letter currency code, like AUD, GBP or USD."
    elif current is None or code != current.get("currency"):
        extra["currency"] = code
    for name in ("starts_on", "ends_on"):
        first = first_of(whole.get(name))
        if first is not None and first.isoformat() != whole.get(name):
            extra[name] = first.isoformat()
    starts = extra.get("starts_on", whole.get("starts_on"))
    ends = extra.get("ends_on", whole.get("ends_on"))
    if problems or not starts or (ends and ends < starts):
        return problems, extra
    names = category_names(conn, led)
    mine = covered(led, scope)
    for other in conn.execute(f"SELECT id, scope, starts_on, ends_on FROM {led.table('budgets')} WHERE deleted_at IS "
                              f"NULL AND currency = ? AND id IS NOT ?", (code, record_id)):
        if not (covered(led, other["scope"]) & mine) or not _overlaps(starts, ends, other["starts_on"],
                                                                         other["ends_on"]):
            continue
        theirs, ours = short_name(conn, led, other["scope"], names), short_name(conn, led, scope, names)
        if other["scope"] == scope:
            problems["scope"] = (f"{ours} already has a plan for these months. Change that plan, or end it the "
                                 f"month before this one starts.")
        elif str(other["scope"]).startswith(GROUP):
            problems["scope"] = (f"{theirs} already has a plan for this month. Change that plan or end it before "
                                 f"planning {ours} separately.")
        else:
            problems["scope"] = (f"{theirs} already has its own plan for this month. Change that plan or end it "
                                 f"before planning all of {ours}.")
        break
    return problems, extra


# ----- what was recorded -----------------------------------------------------------------------------------------

def _transactions(conn: sqlite3.Connection, led: Ledger, first: date, currency: str) -> list[dict]:
    """The month's accepted, undeleted transactions in accounts of one currency, with each account's kind and
    starting date. Moves between accounts are a different table and never appear here."""
    last = shift(first, 1)
    return [dict(r) for r in conn.execute(
        f"SELECT t.id, t.direction, t.category, t.amount, t.happened_on, a.kind, a.starting_on FROM "
        f"{led.table('transactions')} t JOIN {led.table('accounts')} a ON a.id = t.account WHERE t.deleted_at IS "
        f"NULL AND t.review_status = 'confirmed' AND a.currency = ? AND t.happened_on >= ? AND t.happened_on < ?",
        (currency, first.isoformat(), last.isoformat()))]


def _out(rows: list[dict], keys: set[str]) -> int:
    return sum(r["amount"] for r in rows if r["direction"] == "out" and r["category"] in keys)


def plan_for(conn: sqlite3.Connection, led: Ledger, scope: str, currency: str, first: date) -> dict | None:
    """The one plan for a scope and currency that covers a month, if any (the save checks allow only one)."""
    row = conn.execute(
        f"SELECT * FROM {led.table('budgets')} WHERE deleted_at IS NULL AND review_status = 'confirmed' AND scope = ? "
        f"AND currency = ? AND starts_on <= ? AND (ends_on IS NULL OR ends_on = '' OR ends_on >= ?) ORDER BY id "
        f"LIMIT 1", (scope, currency, first.isoformat(), first.isoformat())).fetchone()
    return dict(row) if row else None


def carried_into(conn: sqlite3.Connection, led: Ledger, scope: str, currency: str, first: date) -> tuple[int, int]:
    """The unused amount brought into a month and how many months it was gathered over. Only a month planned for the
    same scope in the same currency, whose plan says carry, passes its unused amount on: max(0, planned + brought in
    - Money out recorded). An amount over the plan carries 0.00, never a debt, and an unplanned month stops it.
    Everything is worked out again from the records as they stand now, so a corrected transaction changes it."""
    chain, month = [], first
    while len(chain) < LONGEST_CHAIN:
        month = shift(month, -1)
        plan = plan_for(conn, led, scope, currency, month)
        if plan is None or plan["carry"] != "yes":
            break
        chain.append((month, plan))
    keys, carried = covered(led, scope), 0
    for month, plan in reversed(chain):
        carried = max(0, (plan["amount"] or 0) + carried - _out(_transactions(conn, led, month, currency), keys))
    return carried, len(chain)


def over_months(conn: sqlite3.Connection, led: Ledger, scope: str, currency: str, last: date,
                count: int = 12) -> list[dict]:
    """One group or category month by month, oldest first and ending with `last` (decision 0263): the confirmed
    Money out recorded in it each month and, where a plan covered that month, what was available and left, worked out
    as each month's own plan page does. A month without a plan has no planned amount, never 0.00, and carries
    nothing on, as carried_into says."""
    keys, first = covered(led, scope), shift(last, -(count - 1))
    carried, found = carried_into(conn, led, scope, currency, first)[0], []
    for n in range(count):
        month = shift(first, n)
        outs = [r for r in _transactions(conn, led, month, currency)
                if r["direction"] == "out" and r["category"] in keys]
        spent, plan = sum(r["amount"] for r in outs), plan_for(conn, led, scope, currency, month)
        row = {"first": month, "out": spent, "out_count": len(outs), "planned": None, "carried": 0,
               "available": None, "left": None}
        if plan is not None:
            planned = plan["amount"] or 0
            row.update(planned=planned, carried=carried, available=planned + carried, left=planned + carried - spent)
        found.append(row)
        carried = max(0, row["left"]) if plan is not None and plan["carry"] == "yes" else 0
    return found


def plans_in(conn: sqlite3.Connection, led: Ledger, first: date, currency: str) -> list[dict]:
    return [dict(r) for r in conn.execute(
        f"SELECT * FROM {led.table('budgets')} WHERE deleted_at IS NULL AND review_status = 'confirmed' AND "
        f"currency = ? AND starts_on <= ? AND (ends_on IS NULL OR ends_on = '' OR ends_on >= ?) ORDER BY id",
        (currency, first.isoformat(), first.isoformat()))]


def plan_currencies(conn: sqlite3.Connection, led: Ledger) -> list[str]:
    return [r[0] for r in conn.execute(f"SELECT DISTINCT currency FROM {led.table('budgets')} WHERE deleted_at IS "
                                       f"NULL AND currency IS NOT NULL ORDER BY currency")]


def month(conn: sqlite3.Connection, led: Ledger, first: date, currency: str) -> dict:
    """One month's plans in one currency, each compared with the confirmed Money out recorded in its scope that
    month, in whole cents. Money in within a scope is shown beside it, never taken off Money out; moves between
    accounts are never counted; nothing in another currency is added or converted. Also says what was left
    outside every plan, so a missing or unsorted entry is never silently dropped."""
    rows = _transactions(conn, led, first, currency)
    names, groups, own = category_names(conn, led), group_names(conn, led), changes(conn, led)
    spending = set(spending_groups(led))
    order = {scope: i for i, (_, items) in enumerate(picker(conn, led)) for scope, _ in items}
    found, planned_keys = [], set()
    for plan in plans_in(conn, led, first, currency):
        keys = covered(led, plan["scope"])
        planned_keys |= keys
        outs = [r for r in rows if r["direction"] == "out" and r["category"] in keys]
        ins = [r for r in rows if r["direction"] == "in" and r["category"] in keys]
        early = [r for r in outs if r["starting_on"] and r["happened_on"] < r["starting_on"]]
        carried, over = carried_into(conn, led, plan["scope"], currency, first)
        planned = plan["amount"] or 0
        available = planned + carried
        spent = sum(r["amount"] for r in outs)
        archived = not str(plan["scope"]).startswith(GROUP) and bool((own.get(plan["scope"]) or {}).get("archived"))
        found.append({
            "id": plan["id"], "scope": plan["scope"], "whole_group": str(plan["scope"]).startswith(GROUP),
            "name": short_name(conn, led, plan["scope"], names), "text": scope_text(conn, led, plan["scope"], names),
            "group": groups.get(led.leaves[plan["scope"]]["group"]) if plan["scope"] in led.leaves else None,
            "planned": planned, "carried": carried, "carried_months": over, "available": available,
            "out": spent, "out_count": len(outs), "in": sum(r["amount"] for r in ins), "in_count": len(ins),
            "early": sum(r["amount"] for r in early), "early_count": len(early), "left": available - spent,
            "carry": plan["carry"] == "yes", "starts_on": plan["starts_on"], "ends_on": plan["ends_on"],
            "archived": archived, "order": order.get(plan["scope"], len(order))})
    found.sort(key=lambda p: (p["order"], p["id"]))
    outs = [r for r in rows if r["direction"] == "out"]
    sorted_out = [r for r in outs if r["category"] in led.leaves]
    income_out = [r for r in sorted_out if led.leaves[r["category"]]["group"] not in spending]
    unplanned = [r for r in sorted_out if r["category"] not in planned_keys and r not in income_out]
    moves = conn.execute(
        f"SELECT COUNT(*) FROM {led.table('transfers')} m JOIN {led.table('accounts')} a ON a.id = m.from_account "
        f"WHERE m.deleted_at IS NULL AND m.review_status = 'confirmed' AND a.currency = ? AND m.happened_on >= ? "
        f"AND m.happened_on < ?", (currency, first.isoformat(), shift(first, 1).isoformat())).fetchone()[0]
    return {"first": first, "currency": currency, "plans": found,
            "unsorted": len([r for r in outs if r["category"] not in led.leaves]),
            "income_out": len(income_out), "unplanned": len(unplanned),
            "unplanned_total": sum(r["amount"] for r in unplanned),
            "card_payments": len([r for r in rows if r["direction"] == "in" and r["kind"] in led.rule["owed"]]),
            "moves": moves}


# ----- words -----------------------------------------------------------------------------------------------------

def left_words(plan: dict, currency: str) -> str:
    """"Under budget: 190.00 AUD left in this plan" once something is recorded (decision 0326; before that, only what
    is left), "30.00 AUD more recorded than planned", or, for a 0.00 plan with nothing recorded, "Nothing recorded
    against this plan yet". Never a grade, never a claim about what can be afforded."""
    if plan["available"] == 0 and plan["out"] == 0:
        return "Nothing recorded against this plan yet"
    if plan["left"] < 0:
        return f"{money_words(-plan['left'], currency)} more recorded than planned"
    left = f"{money_words(plan['left'], currency)} left in this plan"
    return f"Under budget: {left}" if plan["left"] > 0 and plan["out"] > 0 else left


def available_words(plan: dict, currency: str, first: date) -> str:
    """"Planned 400.00 + 190.00 unused from May = 590.00 available", or just the planned amount."""
    if not plan["carried"]:
        return f"Planned {money_words(plan['planned'], currency)}"
    since = dates.MONTHS[shift(first, -1).month - 1]
    return (f"Planned {money_words(plan['planned'], currency)} + {money_words(plan['carried'], currency)} unused "
            f"from {since} = {money_words(plan['available'], currency)} available")


def spread(total: int, months: int) -> int:
    """A yearly or other irregular amount spread over months, rounded up to the next cent, so the months together
    are never less than the amount (decision 0154). The page shows the small difference."""
    if months < 1:
        raise ValueError("months")
    return int((Decimal(total) / months).to_integral_value(rounding=ROUND_CEILING))
