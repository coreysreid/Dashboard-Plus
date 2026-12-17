"""What your records did (DESIGN 10.4, decision 0223): one month on one page, the wins the household wrote down, each count against the month before, what was used by its use-by date (decision 0226), "Did your records help?" after an entry such as a vet visit (decision 0229), today's days of cover against the aim (decision 0230), a count still collecting a baseline said so (decision 0232), and Was this useful; and last month's worked-out figures for a card on Home (decision 0242)."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from flask import Blueprint, current_app, redirect, render_template, request

from dashboard.core import calendars, dates, outcomes, questions, settings, watch
from dashboard.core.schema import target_table
from dashboard.web import charts, display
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
    """Each count but wins for this month, with the month before beside it only when both are whole and counted, and
    "collecting a baseline" when this month is counted but the month before is not (DESIGN 10.4, decision 0232)."""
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
        elif month.counted and not month.so_far:
            against = f"collecting a baseline: {_month_name(before.start)} is not counted, so there is nothing to set it beside"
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
            "title": measure.title, "words": measure.rule["words"],
            "in_time": len(parts["in_time"]), "dated": dated and measure.words(dated),
            "after": parts["after"] and measure.words(len(parts["after"])),
            "no_date": parts["no_date"] and measure.words(len(parts["no_date"])),
            "rows": [{"what": what_entry(conn, registry, measure, row, style, []),
                      "day": dates.long(str(row[when])[:10], style),
                      "by": row["_by"] and dates.long(row["_by"], style), "kind": kind,
                      "href": f"/t/{measure.info.name}/{row['id']}"} for row, kind in rows]})
    return found


HOME_DAYS = 14  # the Home card shows last month's worked-out figures for the first two weeks of a month (0242)
HOME_LINES = 3


def last_month(conn, registry: dict, today: date) -> dict | None:
    """Last month's wins worked out from records, for a card on Home (decision 0242): each declared `in_time` with any
    dated entries, as "3 of 4 jobs done" under its title, up to 3, linking to What your records did. Only in the first
    two weeks of a month, and only when there is a figure; never called good or bad."""
    if today.day > HOME_DAYS:
        return None
    rules = outcomes.in_time_rules(registry)
    if not rules:
        return None
    end = today.replace(day=1) - timedelta(days=1)
    start = end.replace(day=1)
    lines = []
    for measure in rules:
        parts = outcomes.in_time(conn, registry, measure, start, end)
        dated = len(parts["in_time"]) + len(parts["after"])
        if dated:
            lines.append({"title": measure.title, "words": f"{len(parts['in_time'])} of {measure.words(dated)}"})
    if not lines:
        return None
    return {"name": _month_name(start), "href": f"/outcomes/month?month={start:%Y-%m}#in-time-h",
            "lines": lines[:HOME_LINES], "more": max(0, len(lines) - HOME_LINES)}


def _entry_words(conn, registry: dict, row: dict, style: str) -> str:
    """"A vet visit for Rex on 12 November 2026": the declared words, the record it is for, and its day; never what
    else the entry holds (decision 0229)."""
    info = registry[row["_table"]]
    rule, whose = info.table.ask_win, ""
    per = info.table.columns.get(rule.get("per") or "")
    if per is not None and row.get(per.name) not in (None, ""):
        target = registry.get(target_table(info.module.name, per))
        found = target and conn.execute(f"SELECT * FROM {target.name} WHERE id = ?", (row[per.name],)).fetchone()
        if found is not None:
            whose = f" for {display.display_name(target, dict(found))}"
    words = rule["entry"]
    return f"{words[:1].upper()}{words[1:]}{whose} on {dates.long(row['_day'], style)}"


def _ask(conn, registry: dict, start: date, end: date) -> dict:
    """"Did your records help?" (decision 0229): this month's entries of lists that ask, not answered yet, and the
    ones answered, each with Ask again."""
    style, said = dates.household_style(conn), outcomes.asked(conn)
    waiting = [{"ref": r["_ref"], "words": _entry_words(conn, registry, r, style), "href": f"/t/{r['_table']}/{r['id']}"}
               for r in outcomes.to_ask(conn, registry, start, end)]
    answered = []
    for info in outcomes.ask_win_tables(registry):
        when = info.table.ask_win["when"]
        refs = [ref for ref in said if ref.split(":")[0] == info.name]
        ids = [int(ref.split(":")[1]) for ref in refs if ref.split(":")[1].isdigit()]
        if not ids:
            continue
        marks = ",".join("?" * len(ids))
        for row in conn.execute(f"SELECT * FROM {info.name} WHERE deleted_at IS NULL AND review_status = 'confirmed' "
                                f"AND id IN ({marks}) AND substr({when}, 1, 10) BETWEEN ? AND ? "
                                f"ORDER BY substr({when}, 1, 10), id", (*ids, start.isoformat(), end.isoformat())):
            row = dict(row, _table=info.name, _day=str(row[when])[:10])
            ref = f"{info.name}:{row['id']}"
            answered.append({"ref": ref, "words": _entry_words(conn, registry, row, style),
                             "helped": said[ref].get("answer") == "yes"})
    return {"waiting": waiting, "answered": answered}


def _kept_words(kept: list, start: date, style: str) -> str:
    """One month's kept days of cover in words (decision 0235): the lowest, and on how many kept days it was under
    that day's aim. Never called enough or short."""
    if not kept:
        return f"No figures were kept in {_month_name(start)}"
    low = min(kept, key=lambda k: (k.days, k.day))
    under = sum(1 for k in kept if k.days < k.target_days)
    days = round(low.days, 1)
    return (f"In {_month_name(start)}, the lowest was about {charts.number_text(days)} day{'' if days == 1 else 's'}"
            f" on {dates.show(low.day.isoformat(), style)}; under the aim on {under} of the {len(kept)} "
            f"day{'' if len(kept) == 1 else 's'} kept")


def _cover(conn, registry, start: date | None = None, end: date | None = None) -> list[dict]:
    """Today's days of cover for each supply (decision 0230): the figure beside the aim, never called enough or short,
    with the working one link away; and, for the month shown, the lowest of the figures kept each day (0235)."""
    style = dates.household_style(conn)
    shown = []
    for supply in watch.supplies(conn, registry):
        label = supply.label[:1].upper() + supply.label[1:]
        if supply.days is not None:
            days = round(supply.days, 1)
            who = f"{supply.household.people} {'person' if supply.household.people == 1 else 'people'}"
            if supply.household.pets and "per pet" in supply.basis:
                who += f" and {supply.household.pets} pet{'' if supply.household.pets == 1 else 's'}"
            words = (f"about {charts.number_text(days)} day{'' if days == 1 else 's'} for {who}; "
                     f"the aim is {charts.number_text(supply.target_days)} days")
        else:
            words = supply.working.rstrip(".")
        month = None
        if start is not None and end is not None:
            month = _kept_words(outcomes.cover_kept(conn, supply.table, start, end), start, style)
        shown.append({"label": label, "words": words, "href": f"/supplies/{supply.table}", "month": month})
    return shown


def _low(conn, registry, start: date, end: date) -> dict | None:
    """One month's kept Running low days in words (decision 0236): on how many kept days something was below its
    minimum, on how many something had none left, and the records listed most often, by today's name. None when no
    list watches for running low. Never called good or bad."""
    if not any(info.table.watch.get("running_low") for info in registry.values()):
        return None
    kept = outcomes.low_kept(conn, start, end)
    name = _month_name(start)
    if not kept:
        return {"words": f"No days were kept in {name}", "often": []}
    total = len(kept)
    kept_words = f"{total} day{'' if total == 1 else 's'} kept"
    low_days = sum(1 for k in kept if k.low)
    if not low_days:
        return {"words": f"In {name}, nothing was below its minimum on any of the {kept_words}", "often": []}
    out_days = sum(1 for k in kept if k.none_left)
    words = f"In {name}, something was below its minimum on {low_days} of the {kept_words}"
    words += (f", and something had none left on {out_days} of them" if out_days
              else ", and nothing had none left")
    days_each: dict[tuple, int] = {}
    for k in kept:
        for item in k.items:
            key = (str(item.get("table")), item.get("id"))
            days_each[key] = days_each.get(key, 0) + 1
    often = []  # most days first, then by name; a record deleted since is left out of the names
    for (table, record_id), days in days_each.items():
        info = registry.get(table)
        if info is None or not isinstance(record_id, int):
            continue
        row = conn.execute(f"SELECT * FROM {info.name} WHERE id = ? AND deleted_at IS NULL", (record_id,)).fetchone()
        if row is not None:
            often.append((-days, watch._name(info, row), f"/t/{info.name}/{record_id}"))
    return {"words": words, "often": [{"name": name, "href": href, "days": f"{-d} day{'' if d == -1 else 's'}"}
                                      for d, name, href in sorted(often)[:3]]}


def _looked_at(conn, registry, start: date, end: date) -> list[dict]:
    """One month's kept question counts for each module with questions (decision 0237): the first and last day kept,
    each as "looked at of fit". A count, never "ready" or "safe"."""
    style, name, shown = dates.household_style(conn), _month_name(start), []
    titles = {info.module.name: info.module.title for info in registry.values()}
    for module in sorted(questions.prompt_sets(registry)):
        kept = outcomes.looked_at_kept(conn, module, start, end)
        if not kept:
            words = f"no counts were kept in {name}"
        else:
            first, last = kept[0], kept[-1]
            words = (f"{last.looked_at} of the {last.fit} questions that fit were looked at on "
                     f"{dates.show(last.day.isoformat(), style)}")
            if len(kept) == 1:
                words += f", the only day kept in {name}"
            else:
                words += (f", the last day kept in {name}, and {first.looked_at} of {first.fit} on "
                          f"{dates.show(first.day.isoformat(), style)}, the first")
        shown.append({"label": titles.get(module, module), "href": f"/questions/{module}", "words": words})
    return shown


@outcome_month.get("/outcomes/month")
def page():
    conn, registry = _conn(), current_app.config["REGISTRY_FOR_REQUEST"]()
    today = current_app.config["TODAY"]()
    start = chosen_month(request.args.get("month"), today)
    end = date(*calendars.shift(start.year, start.month, 1), 1) - timedelta(days=1)
    earlier = date(*calendars.shift(start.year, start.month, -1), 1)
    later = date(*calendars.shift(start.year, start.month, 1), 1)
    answers = settings.get(conn, USEFUL, {}) or {}
    wins = _wins(conn, registry, start, end)
    return render_template("outcome_month.html", name=_month_name(start), month=f"{start:%Y-%m}",
                           so_far=start <= today <= end, wins=wins,
                           ask=_ask(conn, registry, start, end) if wins is not None else None,
                           asked=request.args.get("done") == "asked",
                           counts=_counts(conn, registry, start, today), in_time=_in_time(conn, registry, start, end),
                           cover=_cover(conn, registry, start, min(end, today)),
                           low=_low(conn, registry, start, min(end, today)),
                           looked_at=_looked_at(conn, registry, start, min(end, today)),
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


@outcome_month.post("/outcomes/month/helped")
def helped():
    """"Did your records help?" (decision 0229): only for an entry asked about on this month's page now. Yes is kept and
    opens Add a win on that day, for the household to write in its own words; No is kept and the page says so."""
    conn, registry = _conn(), current_app.config["REGISTRY_FOR_REQUEST"]()
    today = current_app.config["TODAY"]()
    start = chosen_month(request.form.get("month"), today)
    end = date(*calendars.shift(start.year, start.month, 1), 1) - timedelta(days=1)
    ref, answer = request.form.get("ref", ""), request.form.get("answer")
    row = next((r for r in outcomes.to_ask(conn, registry, start, end) if r["_ref"] == ref), None)
    if row is None or answer not in ("yes", "no") or WINS not in registry \
            or f"{start:%Y-%m}" != request.form.get("month"):
        return redirect(f"/outcomes/month?month={start:%Y-%m}#helped", 303)
    said = outcomes.asked(conn)
    said[ref] = {"answer": answer, "on": today.isoformat()}
    settings.put(conn, outcomes.ASKED, said)
    if answer == "yes":
        return redirect(f"/t/{WINS}/new?day={row['_day']}", 303)
    return redirect(f"/outcomes/month?month={start:%Y-%m}&done=asked#helped", 303)


@outcome_month.post("/outcomes/month/helped/again")
def ask_again():
    """Ask again: the answer about one entry is taken back, so the question comes back on its month's page."""
    conn = _conn()
    today = current_app.config["TODAY"]()
    start = chosen_month(request.form.get("month"), today)
    said = outcomes.asked(conn)
    if said.pop(request.form.get("ref", ""), None) is not None:
        settings.put(conn, outcomes.ASKED, said)
    return redirect(f"/outcomes/month?month={start:%Y-%m}#helped", 303)
