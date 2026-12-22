"""Money plans (decision 0154): the month's plans compared with Money out recorded, amounts only after a pressed Show; a helper that spreads a yearly cost over months; and changing a plan's amount from one month on, keeping earlier months as they were."""
from __future__ import annotations

from datetime import date

from flask import Blueprint, abort, current_app, redirect, render_template, request

from dashboard.core import db, records, records_ledger as ledger, records_ledger_plans as plans, set_aside, settings
from dashboard.web import charts, ledger_set_aside
from dashboard.web.ledger_pages import HIDDEN, _first, _private, _store

ledger_plan_pages = Blueprint("ledger_plans", __name__)

LEAD = "This compares your plan with Money out you recorded here. It does not move or reserve money."
COVERAGE = "This shows only transactions recorded in Money. A month with missing entries can look lower than it was."
MONEY_BACK = "Money back is shown on its own line; it has not reduced Money out or what is left in this plan."
SET_ASIDE = "Setting aside in this plan does not move money. Check your accounts to see what you actually have."
ACCURATE = "A live budget is only as accurate as what is entered."  # decision 0326, once a page
LONGEST_SPREAD = 36  # months a yearly or other irregular cost can be spread over


def _plans_ledger(store: records.Records, module: str) -> ledger.Ledger:
    led = ledger.of_module(store.registry, module)
    if led is None or not led.rule.get("budgets"):
        abort(404)
    return led


def _currency(store, led, wanted) -> tuple[str | None, list[str]]:
    """The currency to show and every currency with an account or a plan; never added together or converted."""
    known = sorted(set(ledger.currencies(store.conn, led)) | set(plans.plan_currencies(store.conn, led)))
    usual = settings.household_choice(store.conn, "currency")
    if wanted in known:
        return wanted, known
    return (usual if usual in known else (known[0] if known else usual)), known


# ----- the month ------------------------------------------------------------------------------------------------

@ledger_plan_pages.get("/ledger/<module>/plan")
def plan_page(module):
    return _month(module, show=False)


@ledger_plan_pages.post("/ledger/<module>/plan")
def show_plan_page(module):
    """Show the planned amounts and what was recorded: a pressed button with the page token, never an address."""
    return _month(module, show=True)


def _month(module: str, show: bool):
    store = _store()
    led = _plans_ledger(store, module)
    today = current_app.config["TODAY"]()
    first = _first(request.values.get("month"), today)
    currency, known = _currency(store, led, request.values.get("currency"))
    view = plans.month(store.conn, led, first, currency) if currency else None
    title = plans.month_name(first)
    rows, picture = [], None
    is_now = first == today.replace(day=1)
    for plan in (view or {}).get("plans", []):
        rows.append(dict(plan, left_words=plans.left_words(plan, currency),
                         available_words=plans.available_words(plan, currency, first),
                         out_words=ledger.money_words(plan["out"], currency),
                         in_words=ledger.money_words(plan["in"], currency),
                         early_words=ledger.money_words(plan["early"], currency),
                         so_far=ledger.money_words(max(0, plan["left"]), currency)
                         if is_now and plan["carry"] and plan["ends_on"] else None,  # decision 0326
                         change=f"/ledger/{led.module}/plan/{plan['id']}/change",
                         record=f"/t/{led.table('budgets')}/{plan['id']}"))
    if show and rows and led.rule.get("money_back"):  # decision 0161: beside the plan, never taken off it
        from dashboard.core import records_ledger_money_back as money_back
        back = money_back.received(store.conn, store.registry, led, first, plans.shift(first, 1), currency)
        for row in rows:
            keys = plans.covered(led, row["scope"])
            mine = [r for r in back if r["out_category"] in keys]
            if not mine:
                continue
            linked = sum(r["in_amount"] for r in mine)
            after = row["out"] - linked
            row["linked"] = {
                "words": f"Linked money back received this month for {row['name']}: "
                         f"{ledger.money_words(linked, currency)}.",
                "after": (f"After linked money back received this month: {ledger.money_words(after, currency)}."
                          if after >= 0 else
                          f"More linked money back came in than Money out was recorded this month: "
                          f"{ledger.money_words(row['out'], currency)} Money out, "
                          f"{ledger.money_words(linked, currency)} linked money back."),
                "earlier": sum(1 for r in mine if r["out_day"] < first.isoformat())}
    if show and rows:
        bars = [charts.Bar(r["name"], r["out"] / 100,
                           f"{ledger.money_words(r['out'], None)} of {ledger.money_words(r['available'], currency)}",
                           f"#plan-{r['id']}") for r in rows]
        picture = charts.bar_chart(
            "money-plan", f"Money out recorded against each plan, {title}",
            f"Money out recorded in {title} for each plan, in {currency}, with the amount available beside it. The "
            f"same amounts are in the table.", bars, f"Money out recorded ({currency})", currency)
    over = _over(store, led, rows, request.values.get("over"), first, currency) if show and rows else None
    months = {"earlier": plans.shift(first, -1).strftime("%Y-%m"), "later": plans.shift(first, 1).strftime("%Y-%m"),
              "now": today.strftime("%Y-%m")}
    return _private(render_template(
        "ledger_plan.html", title=f"Money plan · {title}", heading=title, led=led, view=view, rows=rows, show=show,
        currency=currency, currencies=known, months=months, month=first.strftime("%Y-%m"), picture=picture, over=over,
        days=plans.days_words(first, today), money=ledger.money_words, hidden=HIDDEN, lead=LEAD, coverage=COVERAGE,
        money_back=MONEY_BACK, linking=bool(led.rule.get("money_back")), is_now=is_now, accurate=ACCURATE,
        yearly=ledger_set_aside.yearly_costs(store, currency, today, show) if is_now else None, past=first < today.replace(day=1),
        add=f"/t/{led.table('budgets')}/new", every=f"/t/{led.table('budgets')}"), show)


OVER_MONTHS = 12  # decision 0263: one plan's group or category over the year up to the month shown


def _over(store, led, rows: list[dict], wanted, first: date, currency: str) -> dict | None:
    """One plan of this month drawn over the 12 months up to it, as bars of Money out recorded with what was available
    beside each, and the same facts in a table. Only a plan shown on this page can be chosen; a month that had no plan
    says so, never "0.00 planned"."""
    chosen = next((r for r in rows if r["scope"] == wanted), None)
    if chosen is None:
        return {"value": None}
    found = plans.over_months(store.conn, led, chosen["scope"], currency, first, OVER_MONTHS)
    shown, bars = [], []
    for m in found:
        key, name = m["first"].strftime("%Y-%m"), plans.month_name(m["first"])
        out = ledger.money_words(m["out"], currency)
        planned = m["available"] is not None
        shown.append(dict(m, key=key, month=name, out_words=out,
                          available_words=plans.available_words(m, currency, m["first"]) if planned else "No plan",
                          left_words=plans.left_words(m, currency) if planned else "No plan this month"))
        text = (f"{out} recorded, {ledger.money_words(m['available'], currency)} available" if planned
                else f"{out} recorded, no plan this month")
        bars.append(charts.Bar(name, m["out"] / 100, text, f"#over-{key}"))
    first_name, last_name = plans.month_name(found[0]["first"]), plans.month_name(found[-1]["first"])
    svg = charts.bar_chart(
        "plan-over", f"{chosen['name']}, Money out recorded each month, {first_name} to {last_name}",
        f"Money out recorded each month in {chosen['name']}, in {currency}, with what its plan made available that "
        f"month, or that it had no plan. Moves between your accounts and money back are not in it. The same amounts "
        f"are in the table.", bars, f"Money out recorded ({currency})", currency)
    return {"value": chosen["scope"], "name": chosen["name"], "svg": svg, "rows": shown}


# ----- a cost that comes once a year -----------------------------------------------------------------------------

def _month_choices(today: date) -> list[tuple[str, str]]:
    first = today.replace(day=1)
    return [(plans.shift(first, n).strftime("%Y-%m"), plans.month_name(plans.shift(first, n))) for n in range(-12, 37)]


@ledger_plan_pages.get("/ledger/<module>/plan/irregular")
def irregular_page(module):
    store = _store()
    led = _plans_ledger(store, module)
    today = current_app.config["TODAY"]()
    return _irregular(store, led, today, {"months": "12", "due": plans.shift(today.replace(day=1), 6).strftime("%Y-%m")})


@ledger_plan_pages.post("/ledger/<module>/plan/irregular")
def work_out_irregular(module):
    """Work out a monthly share of an expected cost, or save the plan the household chose from it."""
    store = _store()
    led = _plans_ledger(store, module)
    today = current_app.config["TODAY"]()
    typed = {k: request.form.get(k, "").strip() for k in ("scope", "amount", "due", "months", "currency")}
    errors, worked = {}, None
    if not plans.valid_scope(led, typed["scope"]):
        errors["scope"] = "Choose one Money out group or category."
    try:
        total = _cents(typed["amount"])
    except ValueError:
        errors["amount"] = "Type the amount you expect, such as 1200.00."
        total = None
    try:
        count = int(typed["months"])
        if not 1 <= count <= LONGEST_SPREAD:
            raise ValueError
    except ValueError:
        errors["months"] = f"Choose from 1 to {LONGEST_SPREAD} months."
        count = None
    due = plans.first_of(typed["due"] + "-01") if len(typed["due"]) == 7 and _is_month(typed["due"]) else None
    if due is None:
        errors["due"] = "Choose the month you expect to pay it."
    currency, _ = _currency(store, led, typed["currency"] or None)
    if not errors:
        each = plans.spread(total, count)
        start = plans.shift(due, -(count - 1))
        worked = {"each": each, "start": start, "due": due, "count": count, "total": total,
                  "extra": each * count - total, "currency": currency,
                  "from_today": ledger_set_aside.from_today(set_aside.work_out(total, due, today), currency)}
        choice = request.form.get("plan")
        if choice in ("spread", "once"):
            values = {"scope": typed["scope"], "currency": currency, "carry": "yes" if choice == "spread" else "no",
                      "amount": _text(each if choice == "spread" else total),
                      "starts_on": (start if choice == "spread" else due).isoformat(), "ends_on": due.isoformat()}
            try:
                store.create(led.table("budgets"), values)
            except records.ValidationError as error:
                errors.update(_problems(error.problems))
            else:
                return redirect(f"/ledger/{led.module}/plan?month={due.strftime('%Y-%m')}&currency={currency}")
    return _irregular(store, led, today, typed, errors, worked)


def _irregular(store, led, today: date, typed: dict, errors: dict | None = None, worked: dict | None = None):
    status = 422 if errors else 200
    return _private(render_template(
        "ledger_plan_irregular.html", title="A cost that comes once a year", led=led, typed=typed,
        errors=errors or {}, worked=worked, choices=plans.picker(store.conn, led, typed.get("scope")),
        months=_month_choices(today), longest=LONGEST_SPREAD, set_aside=SET_ASIDE, money=ledger.money_words,
        month_name=plans.month_name, scope_name=plans.short_name(store.conn, led, typed.get("scope"))
        if plans.valid_scope(led, typed.get("scope")) else ""), True), status


# ----- change a plan from one month on -------------------------------------------------------------------------

@ledger_plan_pages.get("/ledger/<module>/plan/<int:plan_id>/change")
def change_page(module, plan_id):
    store = _store()
    led = _plans_ledger(store, module)
    plan = _plan(store, led, plan_id)
    today = current_app.config["TODAY"]()
    start = max(date.fromisoformat(plan["starts_on"]), today.replace(day=1))
    if plan["ends_on"] and start > date.fromisoformat(plan["ends_on"]):
        start = date.fromisoformat(plan["starts_on"])
    return _change(store, led, plan, {"from": start.strftime("%Y-%m"), "amount": "", "only": ""})


@ledger_plan_pages.post("/ledger/<module>/plan/<int:plan_id>/change")
def save_change(module, plan_id):
    """A new amount from one month on, or for that month only. Earlier months keep the amount they had: the plan is
    ended the month before and a new plan with the same group or category, currency and carry choice takes over,
    all in one save, each part with its own history."""
    store = _store()
    led = _plans_ledger(store, module)
    plan = _plan(store, led, plan_id)
    typed = {k: request.form.get(k, "").strip() for k in ("from", "amount", "only")}
    errors = {}
    months = dict(_plan_months(plan, current_app.config["TODAY"]()))
    if typed["from"] not in months:
        errors["from"] = "Choose a month this plan covers."
    try:
        amount = _cents(typed["amount"])
    except ValueError:
        errors["amount"] = "Type the new amount for each month, such as 450.00. 0.00 is fine."
        amount = None
    if errors:
        return _change(store, led, plan, typed, errors)
    start = date.fromisoformat(typed["from"] + "-01")
    end = date.fromisoformat(plan["ends_on"]) if plan["ends_on"] else None
    only = bool(typed["only"])
    table = led.table("budgets")
    info = store.registry[table]
    keep = {"scope": plan["scope"], "currency": plan["currency"], "carry": plan["carry"], "notes": plan["notes"]}
    try:
        with db.transaction(store.conn):
            if start.isoformat() == plan["starts_on"]:
                if only and end != start:
                    store._update(info, plan_id, {"ends_on": start.isoformat()}, "person")
                    store.create_in(table, dict(keep, amount=_text(plan["amount"]),
                                                starts_on=plans.shift(start, 1).isoformat(),
                                                ends_on=end.isoformat() if end else None))
                store._update(info, plan_id, {"amount": _text(amount)}, "person")
            else:
                store._update(info, plan_id, {"ends_on": plans.shift(start, -1).isoformat()}, "person")
                stop = start if only else end
                store.create_in(table, dict(keep, amount=_text(amount), starts_on=start.isoformat(),
                                            ends_on=stop.isoformat() if stop else None))
                if only and end != start:
                    store.create_in(table, dict(keep, amount=_text(plan["amount"]),
                                                starts_on=plans.shift(start, 1).isoformat(),
                                                ends_on=end.isoformat() if end else None))
    except records.ValidationError as error:
        return _change(store, led, plan, typed, _problems(error.problems))
    return redirect(f"/ledger/{led.module}/plan?month={typed['from']}&currency={plan['currency']}")


def _plan(store, led, plan_id: int) -> dict:
    row = store.conn.execute(f"SELECT * FROM {led.table('budgets')} WHERE id = ? AND deleted_at IS NULL",
                             (plan_id,)).fetchone()
    if row is None:
        abort(404)
    return dict(row)


def _plan_months(plan: dict, today: date) -> list[tuple[str, str]]:
    start = date.fromisoformat(plan["starts_on"])
    end = date.fromisoformat(plan["ends_on"]) if plan["ends_on"] else max(plans.shift(today.replace(day=1), 24), start)
    found, month = [], start
    while month <= end and len(found) < 240:
        found.append((month.strftime("%Y-%m"), plans.month_name(month)))
        month = plans.shift(month, 1)
    return found


def _change(store, led, plan: dict, typed: dict, errors: dict | None = None):
    today = current_app.config["TODAY"]()
    return _private(render_template(
        "ledger_plan_change.html", title="Change a plan from a month", led=led, plan=plan, typed=typed,
        errors=errors or {}, months=_plan_months(plan, today), name=plans.scope_text(store.conn, led, plan["scope"]),
        record=f"/t/{led.table('budgets')}/{plan['id']}"), True), 422 if errors else 200


# ----- small helpers ---------------------------------------------------------------------------------------------

def _cents(text: str) -> int:
    from decimal import Decimal, InvalidOperation
    try:
        number = Decimal(str(text).replace(",", "").strip())
    except InvalidOperation:
        raise ValueError(text) from None
    if not number.is_finite() or number < 0 or number >= Decimal("1e10"):
        raise ValueError(text)
    return int((number * 100).quantize(Decimal("1")))


def _text(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def _is_month(text: str) -> bool:
    try:
        date.fromisoformat(text + "-01")
    except ValueError:
        return False
    return True


def _problems(found: dict) -> dict:
    """A save's problems as sentences: "Amount must be ...", or a problem that already names its plan as it is."""
    labels = {"scope": "The group or category", "currency": "Currency", "amount": "Amount",
              "starts_on": "First month", "ends_on": "Last month"}
    return {k: v if v[:1].isupper() else f"{labels.get(k, 'This plan')} {v}" for k, v in found.items()}
