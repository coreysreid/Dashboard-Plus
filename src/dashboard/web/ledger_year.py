"""A year in Money (decision 0172): choose a calendar year, a year from a chosen month or your own dates and one currency; a count until a pressed Show, then Money in and out by category, moves left out, and a temporary list of entries the household chose to look through for tax time."""
from __future__ import annotations

from flask import Blueprint, current_app, render_template, request

from dashboard.core import dates, records_ledger as ledger, records_ledger_year as year, settings
from dashboard.web import charts
from dashboard.web.ledger_pages import HIDDEN, _ledger, _private, _store

ledger_year_pages = Blueprint("ledger_year", __name__)

INTRO = ("This uses the entries recorded in Money on this computer. Missing entries can make a total look lower "
         "than it was.")
EMPTY = "Nothing in Transactions for this period yet."
TAX_HEADING = "Choose categories to look through for tax time"
TAX_WORDS = ("Choose the categories you want to review. This does not decide what you can claim or report. Check "
             "each entry and ask your accountant if you need advice.")
OUTSIDE_CHOICES = "Entries outside these choices are not in this list."
REVIEW_AID = "Group and category subtotals are review aids, not tax figures."
EARLY = "Before an account's starting date: listed here, not counted in that balance."
CHANGED = "These Money entries changed since you made this list. Check it again."
MAX_PICKS = 400  # ticked boxes in one press: more than every category in both directions


@ledger_year_pages.get("/ledger/<module>/year")
def year_page(module):
    """The closed page: the period and currency can be chosen; only a count is said. `?show=1` does nothing."""
    return _year(module, show=False)


@ledger_year_pages.post("/ledger/<module>/year")
def show_year_page(module):
    """Show the amounts, or make, change or clear the tax time list: always a pressed button with the page token."""
    return _year(module, show=True)


def _ints(values: list[str]) -> set[int]:
    found = set()
    for value in values[:MAX_PICKS]:
        try:
            found.add(int(value))
        except ValueError:
            continue
    return found


def _year(module: str, show: bool):
    store = _store()
    led = _ledger(store, module)
    today = current_app.config["TODAY"]()
    style = dates.household_style(store.conn)
    values = request.values
    kind = values.get("period") if values.get("period") in year.PERIODS else "calendar"
    known = ledger.currencies(store.conn, led)
    usual = settings.household_choice(store.conn, "currency")
    currency = values.get("currency")
    if currency not in known:
        currency = usual if usual in known else (known[0] if known else None)
    problem = None
    try:
        first, last = year.period(kind, values.get("year"), values.get("starts"), values.get("first"),
                                  values.get("last"), style, today)
    except year.PeriodProblem as error:
        problem, show = str(error), False
        first, last = year.period("calendar", today.year, None, None, None, style, today)
    count = year.count(store.conn, led, first, last, currency) if currency else 0
    view = year.year(store.conn, led, first, last, currency) if currency and show else None
    words = {"first": dates.long(first, style), "last": dates.long(last, style)}
    heading = f"{words['first']} to {words['last']}"
    hidden_fields = {"period": kind, "currency": currency or "", "year": str(first.year),
                     "starts": str(first.month), "first": first.isoformat(), "last": last.isoformat()}
    if kind == "own":
        hidden_fields.update(year=str(today.year), starts="1")
    review, picks, choose, drawn = None, set(), None, None
    if view is not None:
        choose = year.choices(view)
        allowed = {i["value"] for side in choose.values() for i in side}
        picks = {p for p in values.getlist("pick")[:MAX_PICKS] if p in allowed}
        removed = _ints(values.getlist("removed"))
        if values.get("remove"):
            removed |= _ints([values.get("remove")])
        if values.get("step") == "clear":
            picks, removed = set(), set()
        mark = year.fingerprint(store.conn, led, first, last, currency)
        if values.get("draw") in allowed:
            drawn = _one_category(store, led, view, first, last, currency, values.get("draw"), choose, heading)
        if picks and values.get("step") in ("review", "remove"):
            found = year.chosen_entries(store.conn, led, first, last, currency, picks, removed)
            changed = bool(values.get("seen")) and values.get("seen") != mark
            review = dict(found, mark=mark, changed=changed,
                          removed_ids=[r["id"] for r in found["removed"]],
                          totals_words={d: ledger.money_words(found["totals"][d], currency) for d in ("out", "in")},
                          rows=[{"id": r["id"], "day": dates.show(r["happened_on"], style),
                                 "direction": year.DIRECTION_WORDS[r["direction"]], "category": r["category_words"],
                                 "payee": r.get("payee") or "", "amount": ledger.money_words(r["amount"], currency),
                                 "href": f"/t/{led.table('transactions')}/{r['id']}"} for r in found["entries"]])
    linked = _linked_back(store, led, view, first, last, currency) if view is not None else None
    pictures = _pictures(view, currency, heading) if view is not None else []
    years = list(range(min(today.year - 5, first.year), max(today.year + 1, first.year) + 1))
    return _private(render_template(
        "ledger_year.html", title="A year in Money", led=led, show=show, view=view, count=count,
        currency=currency, currencies=known, heading=heading, words=words, kind=kind, periods=year.PERIODS,
        year_value=first.year, starts=first.month, months=dates.MONTHS, years=years,
        first_typed=values.get("first", "") if kind == "own" and problem else
        (dates.show(first, style) if kind == "own" else ""),
        last_typed=values.get("last", "") if kind == "own" and problem else
        (dates.show(last, style) if kind == "own" else ""),
        date_hint=dates.HINTS[style], problem=problem, hidden_fields=hidden_fields, hidden=HIDDEN,
        not_over=last >= today, today_words=dates.long(today, style),
        money=ledger.money_words, summary=year.summary(view) if view else "", choose=choose, picks=picks,
        review=review, linked=linked, linking=bool(led.rule.get("money_back")),
        month_name=_month_name, pictures=pictures, drawn=drawn,
        intro=INTRO, empty=EMPTY, tax_heading=TAX_HEADING, tax_words=TAX_WORDS, outside_choices=OUTSIDE_CHOICES,
        review_aid=REVIEW_AID, early=EARLY, changed_words=CHANGED, put_away=year.PUT_AWAY,
        needs_review=year.NEEDS_REVIEW, review_key=year.REVIEW_KEY, outside_key=year.OUTSIDE_KEY), show)


def _month_name(day) -> str:
    """A month as words, like "March 2026"."""
    return f"{dates.MONTHS[day.month - 1]} {day.year}"


def _pictures(view: dict, currency: str, heading: str) -> list[dict]:
    """Money out and Money in per month as bars, after Show (decision 0259): one bar a month in the period, each
    linked to its row of the By month table below, which holds the same amounts. A side with nothing recorded in
    any month draws no picture."""
    pictures = []
    for side, words in (("out", "Money out"), ("in", "Money in")):
        if not any(m[side] for m in view["months"]):
            continue
        bars = [charts.Bar(_month_name(m["first"]), m[side] / 100, ledger.money_words(m[side], currency),
                           f"#month-{m['key']}") for m in view["months"]]
        pictures.append({"side": side, "svg": charts.bar_chart(
            f"year-{side}", f"{words} per month, {heading}",
            f"{words} recorded in each month from {heading}, in {currency}. The same amounts are in the By month "
            "table below.", bars, f"{words} ({currency})", currency)})
    return pictures


def _one_category(store, led, view: dict, first, last, currency: str, value: str, choose: dict,
                  heading: str) -> dict:
    """One chosen category's amount in each month of the period, after Show (decision 0261): bars and an equal table,
    from the same entries the tax time list would list for that category, moves never included."""
    side = value.split(":", 1)[0]
    item = next(i for i in choose[side] if i["value"] == value)
    name = (f"Not sorted yet ({'Money out' if side == 'out' else 'Money in'})" if item["unsorted"]
            else f"{item['group']} › {item['name']}")
    found = year.chosen_entries(store.conn, led, first, last, currency, {value}, set())["entries"]
    sums: dict[str, int] = {}
    counts: dict[str, int] = {}
    for row in found:
        key = str(row["happened_on"])[:7]
        sums[key] = sums.get(key, 0) + row["amount"]
        counts[key] = counts.get(key, 0) + 1
    rows = [{"key": m["key"], "month": _month_name(m["first"]), "cents": sums.get(m["key"], 0),
             "count": counts.get(m["key"], 0), "words": ledger.money_words(sums.get(m["key"], 0), currency)}
            for m in view["months"]]
    bars = [charts.Bar(r["month"], r["cents"] / 100, r["words"], f"#drawn-{r['key']}") for r in rows]
    svg = charts.bar_chart("year-drawn", f"{name} per month, {heading}",
                           f"{name} recorded in each month from {heading}, in {currency}. The same amounts are in "
                           "the table below.", bars, f"{name} ({currency})", currency)
    return {"value": value, "name": name, "svg": svg, "rows": rows,
            "total": ledger.money_words(sum(sums.values()), currency), "count": len(found)}


def _linked_back(store, led, view: dict, first, last, currency: str) -> dict | None:
    """The period's linked money back (decision 0161), after Show: the part of Money in a person linked to a
    purchase. It stays Money in; Money out recorded is never reduced by it."""
    if not led.rule.get("money_back"):
        return None
    from datetime import timedelta
    from dashboard.core import records_ledger_money_back as money_back
    found = money_back.received(store.conn, store.registry, led, first, last + timedelta(days=1), currency)
    total = sum(r["in_amount"] for r in found)
    return {"count": len(found), "total": ledger.money_words(total, currency),
            "out": ledger.money_words(view["out"]["total"], currency),
            "in": ledger.money_words(view["in"]["total"], currency)}
