"""What your records did (DESIGN 10.4, decision 0223): one month on one page, the wins the household wrote down, each count against the month before, what was used by its use-by date (decision 0226), and Was this useful."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from flask import Blueprint, current_app, redirect, render_template, request

from dashboard.core import calendars, dates, outcomes, settings
from dashboard.web.outcome_pages import NOT_COUNTED
from dashboard.web.outcome_pages import _what as what_entry

outcome_month = Blueprint("outcome_month", __name__)
WINS = "wins__wins"
USEFUL = "outcomes.month_useful"  # {"2026-11": "yes"}: one answer a month, kept on this computer only


def _conn():
    return current_app.config["CONNECT"]()


def _month_name(day: date) -> str:
    return f"{dates.MONTHS[day.month - 1]} {day.year}"


def chosen_month(param: str | None, today: date) -> date:
    """?month=2026-09 when given and not after this month, else the last whole month."""
    try:
        year, month = (int(p) for p in (param or "").split("-"))
        return min(date(year, month, 1), today.replace(day=1))
    except ValueError:
        return (today.replace(day=1) - timedelta(days=1)).replace(day=1)


def amount_text(value) -> str | None:
    """12.5 reads "12.50" only when typed so; a whole number has no ".0"; nothing for an empty amount."""
    if value in (None, ""):
        return None
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        return str(value)
    return f"{number.normalize():f}" if number == number.to_integral() else f"{number:f}"


def totals(rows: list[dict]) -> list[str]:
    """Amounts added up only within the same unit, as the household typed it (case and spaces aside); an amount with
    no unit is never added to anything."""
    found: dict[str, tuple[str, Decimal, int]] = {}
    for row in rows:
        unit = " ".join((row.get("unit") or "").split())
        if row.get("amount") in (None, "") or not unit:
            continue
        try:
            amount = Decimal(str(row["amount"]))
        except InvalidOperation:
            continue
        shown, total, n = found.get(unit.casefold(), (unit, Decimal(0), 0))
        found[unit.casefold()] = (shown, total + amount, n + 1)
    return [f"{amount_text(total)} {unit} across {n} win{'' if n == 1 else 's'}" for unit, total, n in found.values()
            if n > 1]


def _wins(conn, registry: dict, start: date, end: date) -> dict | None:
    measure = outcomes.find(registry, f"{WINS}.wins")
    if measure is None:
        return None
    labels = {c.key: c.label for c in measure.info.table.columns["kind"].choices}
    rows = outcomes.entries(conn, measure, start, end)
    style = dates.household_style(conn)
    shown = [{"day": dates.long(r["day"], style), "kind": labels.get(r["kind"], r["kind"]), "what": r["what"],
              "records": r.get("records"), "amount": amount_text(r.get("amount")), "unit": r.get("unit"),
              "href": f"/t/{WINS}/{r['id']}"} for r in rows]
    return {"rows": shown, "totals": totals(rows), "add": f"/t/{WINS}/new"}


def _counts(conn, registry: dict, start: date, today: date) -> list[dict]:
    """Each count but wins for this month, with the month before beside it only when both are whole and counted."""
    found = []
    for measure in outcomes.measures(registry):
        if measure.info.name == WINS:
            continue
        month, before = outcomes.months(conn, measure, start, today, shown=2)
        words = measure.words(month.count) if month.counted else NOT_COUNTED
        if month.so_far and month.counted:
            words += " so far"
        against = None
        if month.counted and not month.so_far and before.counted:
            difference = month.count - before.count
            name = _month_name(before.start)
            against = (f"the same as {name}" if difference == 0 else
                       f"{abs(difference)} {'more' if difference > 0 else 'fewer'} than {name} "
                       f"({measure.words(before.count)})")
        found.append({"title": measure.title, "words": words, "against": against,
                      "href": f"/outcomes?to={start:%Y-%m}#m-" + measure.key.replace(".", "-").replace("_", "-")})
    return found


def _in_time(conn, registry: dict, start: date, end: date) -> list[dict]:
    """Each declared "used by its date" for this month (decision 0226): how many entries were on or before the date
    they had, how many after, and how many had none, with every entry listed by date so the number can be checked."""
    style, found = dates.household_style(conn), []
    for measure in outcomes.in_time_rules(registry):
        parts = outcomes.in_time(conn, registry, measure, start, end)
        when, dated = measure.rule["when"], len(parts["in_time"]) + len(parts["after"])
        rows = sorted([(r, "in_time") for r in parts["in_time"]] + [(r, "after") for r in parts["after"]]
                      + [(r, "no_date") for r in parts["no_date"]], key=lambda p: (str(p[0][when])[:10], p[0]["id"]))
        found.append({
            "title": measure.title,
            "in_time": len(parts["in_time"]), "dated": dated and measure.words(dated),
            "after": parts["after"] and measure.words(len(parts["after"])),
            "no_date": parts["no_date"] and measure.words(len(parts["no_date"])),
            "rows": [{"what": what_entry(conn, registry, measure, row, style, []),
                      "day": dates.long(str(row[when])[:10], style),
                      "by": row["_by"] and dates.long(row["_by"], style), "kind": kind,
                      "href": f"/t/{measure.info.name}/{row['id']}"} for row, kind in rows]})
    return found


@outcome_month.get("/outcomes/month")
def page():
    conn, registry = _conn(), current_app.config["REGISTRY_FOR_REQUEST"]()
    today = current_app.config["TODAY"]()
    start = chosen_month(request.args.get("month"), today)
    end = date(*calendars.shift(start.year, start.month, 1), 1) - timedelta(days=1)
    earlier = date(*calendars.shift(start.year, start.month, -1), 1)
    later = date(*calendars.shift(start.year, start.month, 1), 1)
    answers = settings.get(conn, USEFUL, {}) or {}
    return render_template("outcome_month.html", name=_month_name(start), month=f"{start:%Y-%m}",
                           so_far=start <= today <= end, wins=_wins(conn, registry, start, end),
                           counts=_counts(conn, registry, start, today), in_time=_in_time(conn, registry, start, end),
                           earlier={"month": f"{earlier:%Y-%m}", "name": _month_name(earlier)},
                           later=later <= today and {"month": f"{later:%Y-%m}", "name": _month_name(later)},
                           useful=answers.get(f"{start:%Y-%m}"), thanks=request.args.get("done") == "useful")


@outcome_month.post("/outcomes/month/useful")
def useful():
    """Was this useful? One answer a month, which a later press changes; only the answer is kept, on this computer."""
    conn = _conn()
    today = current_app.config["TODAY"]()
    answer = request.form.get("answer")
    start = chosen_month(request.form.get("month"), today)
    if answer not in ("yes", "no") or f"{start:%Y-%m}" != request.form.get("month"):
        return redirect("/outcomes/month", 303)
    answers = dict(settings.get(conn, USEFUL, {}) or {})
    answers[f"{start:%Y-%m}"] = answer
    settings.put(conn, USEFUL, answers)
    return redirect(f"/outcomes/month?month={start:%Y-%m}&done=useful#useful", 303)
