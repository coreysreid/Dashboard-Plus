"""Money (decision 0147): the accounts with their balances, one account's entries newest first with the balance after each, a month's money in and out by category, and the household's own category words; amounts only after a pressed Show."""
from __future__ import annotations

from datetime import date

from flask import Blueprint, abort, current_app, make_response, redirect, render_template, request, url_for

from dashboard.core import dates, records, records_ledger as ledger
from dashboard.web import charts

ledger_pages = Blueprint("ledger_pages", __name__)

HIDDEN = "Private"
INTRO = ("Your own record of your accounts. It does not connect to a bank: each balance is worked out from the "
         "starting balance you typed and the money in, money out and moves you recorded since.")


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]())


def _ledger(store: records.Records, module: str) -> ledger.Ledger:
    led = ledger.of_module(store.registry, module)
    if led is None:
        abort(404)
    return led


def _private(response_text: str, show: bool):
    """A page; once its amounts are shown it is never kept by the browser (decision 0123)."""
    response = make_response(response_text)
    if show:
        response.headers["Cache-Control"] = "no-store"
    return response


def links(registry: dict, module: str | None = None) -> list[dict]:
    """The Money pages for a module's card on Home and its lists: accounts and balances, and this month."""
    found = []
    for led in ledger.ledgers(registry):
        if module is None or led.module == module:
            found += [{"href": f"/ledger/{led.module}", "words": "Accounts and balances",
                       "note": "Balances after Show", "table": led.table("accounts")},
                      {"href": f"/ledger/{led.module}/month", "words": "Money in and out this month",
                       "note": "By category, moves left out", "table": led.table("accounts")},
                      {"href": f"/ledger/{led.module}/year", "words": "A year in Money",
                       "note": "A year or your own dates, after Show", "table": led.table("accounts")}]
            if led.rule.get("budgets"):  # decision 0154
                found.append({"href": f"/ledger/{led.module}/plan", "words": "Money plan this month",
                              "note": "Your plans beside Money out", "table": led.table("accounts")})
    return found


# ----- accounts --------------------------------------------------------------------------------------------------

@ledger_pages.get("/ledger/<module>")
def accounts_page(module):
    return _accounts(module, show=False)


@ledger_pages.post("/ledger/<module>")
def show_accounts_page(module):
    """Show the balances and last 4 digits: a pressed button with the session check, never an address."""
    return _accounts(module, show=True)


def _accounts(module: str, show: bool):
    store = _store()
    led = _ledger(store, module)
    found = ledger.accounts(store.conn, led)
    info = store.registry[led.table("accounts")]
    kinds = {c.key: c.label for c in info.table.columns["kind"].choices}
    for account in found:
        account["kind_words"] = kinds.get(account["kind"], account["kind"])
    return _private(render_template(
        "ledger_accounts.html", title=led.title, led=led, intro=INTRO, show=show,
        open=[a for a in found if a["status"] != "closed"], closed=[a for a in found if a["status"] == "closed"],
        style=dates.household_style(store.conn), hidden=HIDDEN), show)


# ----- one account -------------------------------------------------------------------------------------------

@ledger_pages.get("/ledger/<module>/account/<int:account_id>")
def account_page(module, account_id):
    return _account(module, account_id, show=False)


@ledger_pages.post("/ledger/<module>/account/<int:account_id>")
def show_account_page(module, account_id):
    return _account(module, account_id, show=True)


def _account(module: str, account_id: int, show: bool):
    store = _store()
    led = _ledger(store, module)
    account = next((a for a in ledger.accounts(store.conn, led) if a["id"] == account_id), None)
    if account is None:
        abort(404)
    style = dates.household_style(store.conn)
    names, groups = ledger.category_names(store.conn, led), ledger.group_names(store.conn, led)
    account_names = {r["id"]: r["name"] for r in store.conn.execute(f"SELECT id, name FROM {led.table('accounts')}")}
    rows = []
    found = ledger.entries(store.conn, led, account)  # every entry, so each running balance is right (decision 0323)
    paging = _paging(f"/ledger/{module}/account/{account_id}", len(found))
    for entry in found[paging["first"] - 1:paging["last"]]:
        if entry["kind"] == "transfer":
            other = account_names.get(entry["other"], "another account")
            what = f"Move to {other}" if entry["direction"] == "out" else f"Move from {other}"
            href = f"/t/{led.table('transfers')}/{entry['id']}"
        else:
            what = ledger.category_text(store.conn, led, entry["row"]["category"], names, groups)
            href = f"/t/{led.table('transactions')}/{entry['id']}"
        amount = ledger.money_words(entry["amount"], account["currency"])
        rows.append({"day": dates.show(entry["day"], style), "what": what, "href": href, "tags": entry["tags"],
                     "row_id": f"entry-{entry['kind']}-{entry['id']}",
                     "move": entry["kind"] == "transfer", "counted": entry["counted"],
                     "payee": entry["row"].get("payee") if entry["kind"] == "transaction" else None,
                     "money_in": amount if entry["direction"] == "in" else "",
                     "money_out": amount if entry["direction"] == "out" else "",
                     "direction": "Money in" if entry["direction"] == "in" else "Money out",
                     "after": ledger.balance_words(entry["after"], account["currency"], account["kind"],
                                                   led.rule["owed"]) if entry["after"] is not None else None})
    info = store.registry[led.table("accounts")]
    account["kind_words"] = next((c.label for c in info.table.columns["kind"].choices if c.key == account["kind"]),
                                 account["kind"])
    return _private(render_template(
        "ledger_account.html", title=account["name"], led=led, account=account, rows=rows, show=show,
        picture=_balance_picture(led, account, found, style, paging) if show else None, paging=paging,
        starting=dates.show(account["starting_on"], style) if account["starting_on"] else None, hidden=HIDDEN,
        add=f"/t/{led.table('transactions')}/new?account={account_id}",
        move=f"/t/{led.table('transfers')}/new?from_account={account_id}",
        change=f"/t/{led.table('accounts')}/{account_id}"), show)


PER_PRESETS = (50, 100, 500, 2000)
PER_DEFAULT, PER_LEAST, PER_MOST = 100, 10, 100000


def _paging(base: str, total: int) -> dict:
    """Which entries of an account one page shows (decision 0323): `page` (1-based) and `per` come from the address
    on a GET and on a pressed Show alike; a `per` that is not a whole number from 10 to 100000 becomes 100 with a note,
    a page past the end is the last page, and nothing is stored."""
    raw = request.values.get("per")
    note = None
    per = PER_DEFAULT
    if raw is not None and raw.strip() != "":
        text = raw.strip()
        if text.isascii() and text.isdigit() and PER_LEAST <= int(text) <= PER_MOST:
            per = int(text)
        else:
            note = (f"Entries per page must be a whole number from {PER_LEAST:,} to {PER_MOST:,}, "
                    f"so {PER_DEFAULT} are shown.")
    pages = max(1, -(-total // per))
    text = (request.values.get("page") or "1").strip()
    page = int(text) if text.isascii() and text.isdigit() and len(text) < 12 else 1
    page = min(max(page, 1), pages)
    first = (page - 1) * per + 1

    def query(number: int) -> str:
        parts = ([f"page={number}"] if number > 1 else []) + ([f"per={per}"] if per != PER_DEFAULT else [])
        return base + ("?" + "&".join(parts) if parts else "")

    return {"page": page, "per": per, "pages": pages, "total": total, "first": first, "last": min(total, page * per),
            "note": note, "base": base, "here": query(page), "newer": query(page - 1) if page > 1 else None,
            "older": query(page + 1) if page < pages else None, "query": query,
            "words": f"{first:,} to {min(total, page * per):,} of {total:,}",
            "presets": [{"per": n, "href": f"{base}?per={n}", "current": n == per} for n in PER_PRESETS],
            "custom": per not in PER_PRESETS,
            "chooser": total > PER_PRESETS[0] or note is not None}


BALANCE_DAYS = 366  # the balance picture covers the year up to the newest entry


def _balance_picture(led, account: dict, found: list[dict], style: str, paging: dict):
    """The balance at the end of each day with a counted entry, as dots, after Show (decision 0260): the year up to
    the newest entry, each dot linked to that day's last row in the table. A card or loan shows what is owed, so a
    rising dot means more owed. Fewer than two days draws nothing."""
    owed = account["kind"] in led.rule["owed"]
    ends: dict[str, dict] = {}
    for entry in found:  # newest first, so the first entry met on a day is the last one that day
        if entry["counted"] and entry["day"] not in ends:
            ends[entry["day"]] = entry
    if not ends:
        return None
    newest = date.fromisoformat(max(ends))
    days = sorted(d for d in ends if (newest - date.fromisoformat(d)).days < BALANCE_DAYS)
    if len(days) < 2:
        return None
    currency = account["currency"]
    dots = []
    positions = {(e["kind"], e["id"]): i for i, e in enumerate(found)}  # a dot's row may be on another page
    for day in days:
        entry = ends[day]
        page = positions[(entry["kind"], entry["id"])] // paging["per"] + 1
        words = ledger.balance_words(entry["after"], currency, account["kind"], led.rule["owed"])
        dots.append(charts.Dot(date.fromisoformat(day), (-entry["after"] if owed else entry["after"]) / 100,
                               f"{dates.show(day, style)}: {words}",
                               ("" if page == paging["page"] else paging["query"](page))
                               + f"#entry-{entry['kind']}-{entry['id']}"))
    what = "Owed" if owed else "Balance"
    below = any(d.value < 0 for d in dots)
    description = (f"{what} at the end of each day with an entry, from {dates.show(days[0], style)} to "
                   f"{dates.show(days[-1], style)}, in {currency}. Days without a dot had no entry, so the "
                   f"{what.lower()} stayed as the dot before. "
                   + ("A dot below 0 is money in credit. " if owed and below else
                      "A dot below 0 means the account was below zero. " if below else "")
                   + "The same amounts are in the Balance after column below.")
    return charts.dot_chart(f"balance-{account['id']}", f"{what} after each day, {account['name']}", description,
                            dots, "Day", currency, lambda d: dates.show(d, style), fitted=below)


# ----- a month -------------------------------------------------------------------------------------------------

def _first(text: str | None, fallback: date) -> date:
    try:
        year, month = (int(p) for p in str(text).split("-")[:2])
        return date(max(1900, min(year, 9999)), month, 1)
    except (TypeError, ValueError):
        return fallback.replace(day=1)


def _shift(first: date, months: int) -> date:
    index = first.year * 12 + first.month - 1 + months
    return date(index // 12, index % 12 + 1, 1)


@ledger_pages.get("/ledger/<module>/month")
def month_page(module):
    return _month(module, show=False)


@ledger_pages.post("/ledger/<module>/month")
def show_month_page(module):
    """Show the amounts: a pressed button; Earlier, Later and the currencies are pressed buttons after it too."""
    return _month(module, show=True)


def _month(module: str, show: bool):
    store = _store()
    led = _ledger(store, module)
    today = current_app.config["TODAY"]()
    first = _first(request.values.get("month"), today)
    known = ledger.currencies(store.conn, led)
    from dashboard.core import settings
    usual = settings.household_choice(store.conn, "currency")
    currency = request.values.get("currency")
    if currency not in known:
        currency = usual if usual in known else (known[0] if known else usual)
    view = ledger.month(store.conn, led, first, currency) if currency else None
    title = f"{dates.MONTHS[first.month - 1]} {first.year}"
    pictures = []
    if view and show:
        for side, words in (("out", "Money out"), ("in", "Money in")):
            groups = view[side]["groups"]
            if groups:
                bars = [charts.Bar(g["name"], g["total"] / 100, ledger.money_words(g["total"], currency),
                                   f"#group-{side}-{g['key'] or 'unsorted'}") for g in groups]
                pictures.append({"side": side, "svg": charts.bar_chart(
                    f"money-{side}", f"{words}, {title}",
                    f"{words} by group in {title}, in {currency}. The same amounts are in the table below.",
                    bars, f"{words} ({currency})", currency)})
    months = {"earlier": _shift(first, -1).strftime("%Y-%m"), "later": _shift(first, 1).strftime("%Y-%m"),
              "now": today.strftime("%Y-%m")}
    linked = _linked_back(store, led, view, first, currency) if view and show else None
    return _private(render_template(
        "ledger_month.html", linked=linked, linking=bool(led.rule.get("money_back")), title=f"Money in and out · {title}", heading=title, led=led, view=view, show=show,
        currency=currency, currencies=known, months=months, month=first.strftime("%Y-%m"), pictures=pictures,
        money=ledger.money_words, hidden=HIDDEN, is_now=first == today.replace(day=1),
        plan_link=f"/ledger/{led.module}/plan?month={first.strftime('%Y-%m')}&currency={currency}"
        if led.rule.get("budgets") and currency else None), show)


def _linked_back(store, led, view: dict, first: date, currency: str) -> dict:
    """The month's linked money back, after Show (decision 0161): the part of Money in a person linked to a purchase,
    in the month it came back, each with what it is linked to; the rest of Money in; and Money out after it, as a
    separate comparison that never changes Money out recorded."""
    from dashboard.core import records_ledger_money_back as money_back
    style, names = dates.household_style(store.conn), ledger.category_names(store.conn, led)
    groups = ledger.group_names(store.conn, led)
    found = money_back.received(store.conn, store.registry, led, first, _shift(first, 1), currency)
    total = sum(r["in_amount"] for r in found)
    after = view["out"]["total"] - total
    items = [{"amount": ledger.money_words(r["in_amount"], currency), "day": dates.show(r["in_day"], style),
              "out_day": dates.show(r["out_day"], style), "earlier": r["out_day"] < first.isoformat(),
              "category": ledger.category_text(store.conn, led, r["out_category"], names, groups), "stock": bool(r["stock"]),
              "href": f"/ledger/{led.module}/money-back/{r['money_in']}"} for r in found]
    return {"count": len(found), "total": ledger.money_words(total, currency),
            "other": ledger.money_words(view["in"]["total"] - total, currency),
            "earlier": bool(items) and all(i["earlier"] for i in items), "entries": items,
            "after": ledger.money_words(after, currency) if after >= 0 else None,
            "out": ledger.money_words(view["out"]["total"], currency)}


# ----- the household's category words -----------------------------------------------------------------------

@ledger_pages.get("/ledger/<module>/categories")
def categories_page(module):
    store = _store()
    led = _ledger(store, module)
    names, own, groups = (ledger.category_names(store.conn, led), ledger.changes(store.conn, led),
                          ledger.group_names(store.conn, led))
    where = ledger.region(store.conn)
    listed = []
    for gkey, group in led.groups.items():
        items = [{"key": key, "name": names[key], "starter": leaf["names"][where],
                  "renamed": bool((own.get(key) or {}).get("name")),
                  "archived": bool((own.get(key) or {}).get("archived"))}
                 for key, leaf in led.leaves.items() if leaf["group"] == gkey]
        listed.append({"name": groups[gkey], "flow": group["flow"], "leaves": items})
    return render_template("ledger_categories.html", title="Money categories", led=led, groups=listed,
                           saved=request.args.get("saved"))


@ledger_pages.get("/ledger/<module>/categories/<key>")
def category_page(module, key):
    return _category_form(module, key, {}, None)


@ledger_pages.post("/ledger/<module>/categories/<key>")
def save_category(module, key):
    store = _store()
    led = _ledger(store, module)
    if key not in led.leaves:
        abort(404)
    values = {"name": request.form.get("name", ""), "archived": "yes" if request.form.get("archived") else "no"}
    own = ledger.changes(store.conn, led).get(key)
    try:
        if own is None:
            store.create(led.table("categories"), dict(values, key=key))
        else:
            store.update(led.table("categories"), own["id"], values)
    except records.ValidationError as error:
        from dashboard.core import fraud_guard
        typed = fraud_guard.unechoed({"name": values["name"]}, error.problems)
        return _category_form(module, key, error.problems, typed["name"], archived=values["archived"] == "yes")
    return redirect(url_for("ledger_pages.categories_page", module=module, saved=key))


def _category_form(module: str, key: str, errors: dict, typed: str | None, archived: bool | None = None):
    store = _store()
    led = _ledger(store, module)
    leaf = led.leaves.get(key)
    if leaf is None:
        abort(404)
    own = ledger.changes(store.conn, led).get(key) or {}
    where = ledger.region(store.conn)
    used = store.conn.execute(f"SELECT COUNT(*) FROM {led.table('transactions')} WHERE category = ? AND "
                              f"deleted_at IS NULL", (key,)).fetchone()[0]
    return render_template(
        "ledger_category.html", title="Change a category", led=led, key=key,
        group=ledger.group_names(store.conn, led)[leaf["group"]], starter=leaf["names"][where],
        also=leaf["also"], name=typed if typed is not None else (own.get("name") or ""),
        archived=own.get("archived", False) if archived is None else archived, used=used, errors=errors,
        history=f"/t/{led.table('categories')}/{own['id']}" if own.get("id") else None), 422 if errors else 200
