"""Bars over time (decision 0124): how often, or how much in one unit, per day, week or month, drawn on the server with the same values in a table and in words."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from urllib.parse import parse_qs, urlencode

from flask import Blueprint, abort, current_app, make_response, render_template, request

from dashboard.core import bars, chart_notes, daily, dates, records, units_custom
from dashboard.core.checklist import week_start
from dashboard.core.schema import target_table
from dashboard.web import charts, display
from dashboard.web.chart_analysis import look_links

bar_pages = Blueprint("bar_pages", __name__)

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
BY_WORDS = {"day": "By day", "week": "By week", "month": "By month"}
PRIVATE_WORDS = "Private history — press Show to see each one on its own."
HIDDEN_WORDS = "Amounts are private — press Show to see them."


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]())


def bar_rules(registry: dict, subject=None) -> list[tuple]:
    """Every (table, bars rule) whose `per` table is switched on, or only those pointing at `subject`. A chart of
    the whole list (no `per`, decisions 0128 and 0129) is never on a record's page."""
    found = []
    for info in registry.values():
        for rule in info.table.bars:
            if not rule.get("per"):
                if subject is None:
                    found.append((info, rule))
                continue
            target = target_table(info.module.name, info.table.columns[rule["per"]])
            if target in registry and (subject is None or target == subject.name):
                found.append((info, rule))
    return found


def whole_list_links(registry: dict, table: str | None = None, module: str | None = None) -> list[dict]:
    """Links to the charts of a whole list (decision 0128), such as Spent per month, for one table's list page or
    for a module's card on Home."""
    return [{"href": f"/bars/{info.name}/{rule['key']}", "words": f"{rule['title']} per {rule['by'][0]}",
             "table": info.name}
            for info, rule in bar_rules(registry) if not rule.get("per")
            and (table is None or info.name == table) and (module is None or info.module.name == module)]


def _find(registry: dict, table: str, key: str):
    return next(((info, rule) for info, rule in bar_rules(registry) if info.name == table and rule["key"] == key),
                (None, None))


def today_for(store: records.Records, info, rule) -> date:
    """Today by the household's time zone for timed entries (decision 0110), else the computer's date, as the
    calendars read it (decision 0119)."""
    if info.table.columns[rule["when"]].type == "datetime":
        clock = current_app.config.get("NOW")
        return daily.today(store.conn, clock() if clock else datetime.now(timezone.utc))
    return current_app.config["TODAY"]()


def _short(day: date, by: str, style: str) -> str:
    """The name drawn beside a bar: "Tue 17 Nov", "From 16 Nov", "Nov 2026" (month first where dates are)."""
    month = dates.MONTHS[day.month - 1][:3]
    if by == "month":
        return f"{month} {day.year}"
    when = f"{month} {day.day}" if style == dates.MONTH_FIRST else f"{day.day} {month}"
    return f"{DAY_NAMES[day.weekday()][:3]} {when}" if by == "day" else f"From {when}"


def _full(period: bars.Period, by: str, style: str) -> str:
    """The period in full words: "Tuesday 17/11/26", "Week from 16/11/26 to 22/11/26", "November 2026"."""
    if by == "day":
        return f"{DAY_NAMES[period.start.weekday()]} {dates.show(period.start, style)}"
    if by == "week":
        return f"Week from {dates.show(period.start, style)} to {dates.show(period.end, style)}"
    return f"{dates.MONTHS[period.start.month - 1]} {period.start.year}"


def _entries(n: int, rule: dict) -> str:
    one, many = rule["entry"]
    return f"{n:,} {one if n == 1 else many}"


def _recorded(n: int, rule: dict) -> str:
    """"3 feedings recorded", or for a count of things done, "3 times recorded as done" and "1 service recorded as
    done" rather than "3 times done recorded" (decision 0196, Lane B's words audit). Words the same for one and many,
    such as "work done", keep "3 work done recorded"."""
    one, many = rule["entry"]
    if one != many and one.endswith(" done") and many.endswith(" done"):
        return f"{n:,} {(one if n == 1 else many).removesuffix(' done')} recorded as done"
    return f"{_entries(n, rule)} recorded"


def _waiting_words(waiting: int) -> str:
    return f"{waiting} waiting on Review, not counted yet"


def _nothing_accepted(waiting: int) -> str:
    """"Nothing recorded", or, when a suggestion is waiting, "Nothing accepted yet; 1 waiting on Review"."""
    return f"Nothing accepted yet; {waiting} waiting on Review" if waiting else "Nothing recorded"


def _amount(value: Decimal, unit: str) -> str:
    """"1,680 g", "2 pouches": an amount in its own unit, with thousands separators."""
    words = daily.amount_words(value, unit)
    number, _, rest = words.partition(" ")
    whole, dot, part = number.partition(".")
    return f"{int(whole):,}{dot}{part} {rest}".strip() if whole.lstrip("-").isdigit() else words


def _and(parts: list[str]) -> str:
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def group_name(store: records.Records, info, rule: dict, group_id, show: bool) -> str:
    """What one group's bars are called: its linked record's name, or the choice's words for a choice of the
    linked record (a Stock item's category, decision 0128); for a private table only after Show, its own private
    words (a medication detail as the household wrote it), otherwise never anything it holds."""
    if rule.get("through"):
        through = rule["through"]
        hop = store.registry.get(f"{info.module.name}__{through['table']}")
        column = hop.table.columns[through["column"]] if hop is not None else None
        return next((c.label for c in (column.choices if column else []) if c.key == group_id), str(group_id))
    column = info.table.columns[rule["group"]]
    target = store.registry.get(target_table(info.module.name, column))
    if target is None:
        return f"{display.column_label(info, column)} #{group_id}"
    if not info.table.private:
        return display.Formatter(store).text(info, column, group_id)
    kind = " ".join(next((c.label for c in target.table.columns[k].choices if c.key == v), v)
                    for k, v in column.link_rule.get("where", {}).items() if k in target.table.columns)
    plain = f"{kind or display.column_label(info, column)} detail #{group_id}"  # a detail can name several (0142)
    shows = column.link_rule.get("shows")
    if not show or not shows or shows not in target.table.columns:
        return plain
    row = store.conn.execute(f"SELECT {shows} FROM {target.name} WHERE id = ?", (group_id,)).fetchone()
    return f"{row[0]} ({plain})" if row and row[0] else plain


def _group_word(store: records.Records, info, rule: dict) -> str:
    """What one group is called, in lower case: "medication", or "category" for a choice of the linked record."""
    through = rule.get("through")
    if through:
        hop = store.registry.get(f"{info.module.name}__{through['table']}")
        if hop is None:
            return through["column"].replace("_", " ")
        return display.column_label(hop, hop.table.columns[through["column"]]).lower()
    return display.column_label(info, info.table.columns[rule["group"]]).lower()


def _params(rule: dict, subject_id, **args) -> dict:
    found = {"subject": subject_id} if rule.get("per") else {}
    return {**found, **{k: v for k, v in args.items() if v not in (None, "")}}


def _link(info, rule: dict, subject_id, **args) -> str:
    return f"/bars/{info.name}/{rule['key']}?" + urlencode(_params(rule, subject_id, **args))


def _pressed(link: dict | str | None, words: str | None = None) -> dict | None:
    """A period link as a pressed button instead (decision 0128): its address's settings as form fields, so moving
    to other months keeps private amounts shown without ever putting `show` in an address."""
    if link is None:
        return None
    href = link["href"] if isinstance(link, dict) else link
    fields = [{"name": k, "value": v[0]} for k, v in parse_qs(href.partition("?")[2]).items()]
    return {"words": link["words"] if isinstance(link, dict) else words, "fields": fields,
            "current": isinstance(link, dict) and link.get("current")}


def _money(value: Decimal, currency: str) -> str:
    """"12.40 AUD": money with two decimals and thousands separators, and its currency."""
    return f"{value:,.2f} {currency}".strip()


def table_panels(store: records.Records, info) -> list[dict]:
    """The charts of a whole list (no `per`) on that table's own calendar page, such as Garden's Jobs done per
    month under the Garden calendar (decision 0129). A private amount stays counted only, as before Show."""
    return [bars_view(store, info, rule, None, panel=True) for rule in info.table.bars if not rule.get("per")]


def bars_view(store: records.Records, info, rule: dict, subject_id: int | None, by: str | None = None,
              end: date | None = None, unit: str | None = None, show: bool = False, group_id=None,
              panel: bool = False) -> dict:
    """Everything one bars chart shows: the plain sentence, the bars and the equal table, for one subject's periods
    (or the whole list's, for a rule without `per`, decision 0128) ending with the one that holds `end` (today when
    missing or later). A sum is in one unit at a time, the latest entry's unless another is chosen; other units and
    entries with no amount are said, never added in. A private table (decision 0121) gives counts only, and each
    group's own bars only after a pressed Show; a private amount (a price) is counted, and added up only after a
    pressed Show."""
    by = by if by in rule["by"] else rule["by"][0]
    today = today_for(store, info, rule)
    last_day = min(end or today, today)
    style = dates.household_style(store.conn)
    found = bars.build(store.conn, info, rule, subject_id, by, last_day, week_start(store.conn), today, group_id,
                       registry=store.registry)
    if rule.get("per") and info.table.private and not show:
        name = "this person"  # a private table names nobody until a pressed Show, as its calendar (0123, 0134)
    elif rule.get("per"):
        subject_info = store.registry[target_table(info.module.name, info.table.columns[rule["per"]])]
        name = display.display_name(subject_info, store.get(subject_info.name, subject_id), store)
    else:
        name = info.module.title
    lead = name[:1].upper() + name[1:]  # the name at the start of a sentence
    hidden = bool(rule.get("hidden")) and not show  # a private amount, until a pressed Show
    is_sum = rule["measure"] == "sum" and not hidden
    units = bars.units(rule, found) if is_sum else []
    chosen = unit if unit in units else (units[0] if units else "")
    worded = (lambda v, u: _money(v, u)) if rule.get("money") else _amount
    chart_id = (f"bars-{info.name}-{rule['key']}" + (f"-{subject_id}" if rule.get("per") else "")
                + (f"-g{group_id}" if group_id is not None else ""))
    smaller = {"week": "day", "month": "week" if "week" in rule["by"] else "day"}.get(by)
    total_n = sum(p.count for p in found)
    total, added, unmeasured, others, turned = Decimal(0), 0, 0, {}, {}
    turner = units_custom.turner(store.conn, info) if is_sum and not rule.get("money") else None  # decision 0383
    # Money back (decision 0133), said beside each bar once amounts are shown, never taken off it silently.
    back = bars.money_back(store.conn, store.registry, info, rule, found, group_id) if is_sum else {}
    back_total, back_others = Decimal(0), {}
    rows, drawn = [], []
    daily_page = bool(info.table.daily) and bool(rule.get("per")) and info.table.daily["per"] == rule["per"] \
        and group_id is None
    for period in found:
        n = period.count
        full = _full(period, by, style) + (" (so far)" if period.so_far else "")
        details, value = [], None
        if is_sum:
            part = bars.amounts(rule, period, chosen, turner)
            for other, amount in part.turned.items():
                turned[other] = turned.get(other, Decimal(0)) + amount
            total, added, unmeasured = total + part.total, added + part.added, unmeasured + part.unmeasured
            for other, amount in part.others.items():
                others[other] = others.get(other, Decimal(0)) + amount
            returned = back.get(period.start, {})
            mine = returned.get(chosen, Decimal(0))
            back_total += mine
            for other, amount in returned.items():
                if other != chosen:
                    back_others[other] = back_others.get(other, Decimal(0)) + amount
            if part.added:
                value, text = float(part.total), worded(part.total, chosen)
                said = f"{text} {rule['verb']}"
            elif n:
                text = said = f"no {rule['missing']} recorded" if not part.others else f"none in {chosen}"
            elif mine:
                text, said = "nothing spent", "Nothing spent"
            else:
                text, said = "nothing recorded", _nothing_accepted(period.waiting)
            if mine:
                said += f", less {mine:,.2f} refunded" if n else f", {mine:,.2f} refunded"
                text += f", less {mine:,.2f} refunded" if n else ""
            for other, amount in returned.items():
                if other != chosen:
                    details.append(f"also {_money(amount, other)} refunded, not in this chart")
            if period.waiting and "waiting on Review" not in said:
                details.append(_waiting_words(period.waiting))
            if n:
                details.append(_recorded(n, rule))
            if part.unmeasured:
                details.append(f"{part.unmeasured} with no {rule['missing']}")
            if part.others:
                details.append("also " + _and([worded(v, u) for u, v in part.others.items()]) + ", not in this chart")
        else:
            value = float(n) if n else None
            text = f"{n:,}" if n else "nothing recorded"
            said = _recorded(n, rule) if n else _nothing_accepted(period.waiting)
        href = None
        if group_id is not None:
            pass  # one group's rows sit under the whole chart, whose rows carry the links
        elif n and by == "day" and daily_page:
            href = f"/daily/{info.name}?" + urlencode({"subject": subject_id, "day": period.start.isoformat()})
            link_words = "See this day"
        elif n and smaller in rule["by"] and not (show and rule.get("hidden")):  # a link would hide the amounts
            href = _link(info, rule, subject_id, by=smaller, end=period.end.isoformat(), unit=chosen or None)
            link_words = f"See {'these days' if smaller == 'day' else 'these weeks'}"
        row_id = f"{chart_id}-row-{period.start.isoformat()}"
        rows.append({"id": row_id, "period": full, "value": said, "details": " · ".join(details),
                     "href": href, "link_words": link_words if href else "", "empty": not n})
        drawn.append(charts.PeriodBar(_short(period.start, by, style), full, value, text, f"#{row_id}",
                                      period.so_far))
    first, last = found[0], found[-1]
    span_end = "today" if last.so_far else dates.show(last.end, style)
    span = f"{len(found)} {by}s, {dates.show(first.start, style)} to {span_end}"
    one, many = rule["entry"]
    if rule.get("history"):  # any done day up to today, earlier ones from history included (decision 0129)
        recorded = bool(total_n) or bool(bars.done_days(store.conn, store.registry, info, rule, subject_id,
                                                        date(1900, 1, 1), today))
    else:
        clause, params = bars.subject_clause(rule, subject_id, group_id, info)
        recorded = store.conn.execute(
            f"SELECT 1 FROM {info.name} WHERE deleted_at IS NULL AND review_status = 'confirmed'{clause} LIMIT 1",
            params).fetchone()
    empty, notes = None, []
    if not recorded:
        empty = f"No {many} recorded for {name} yet."
    elif not total_n:
        empty = f"Nothing recorded for {name} in these {span}."
    if is_sum and total_n:
        if added:
            summary = (f"{lead} · {span} · {worded(total, chosen)} {rule['verb']}, from "
                       f"{_entries(added, rule)}")
        else:
            summary = f"{lead} · {span} · {_recorded(total_n, rule)}; no {rule['missing']} recorded"
        if unmeasured:
            notes.append(f"{_entries(unmeasured, rule)} {'has' if unmeasured == 1 else 'have'} no "
                         f"{rule['missing']}, so {'it is' if unmeasured == 1 else 'they are'} counted but not "
                         f"added.")
        if turned:
            notes.append(f"{_and([worded(v, u) for u, v in turned.items()])} converted to {chosen} and added, by a standard "
                         f"conversion or one of yours (Settings, My own conversions).")
        if others:
            notes.append(f"Also recorded in another {'currency' if rule.get('money') else 'unit'}, not added and "
                         f"never converted: {_and([worded(v, u) for u, v in others.items()])}.")
        if back_total:
            summary += f", less {back_total:,.2f} refunded" + (
                f" ({worded(total - back_total, chosen)} after money back)" if total >= back_total else
                " (more came back than was spent in these months)")
        if back_others:
            notes.append(f"Also refunded in another currency, not taken off and never converted: "
                         f"{_and([worded(v, u) for u, v in back_others.items()])}.")
    else:
        summary = f"{lead} · {span} · {_recorded(total_n, rule)}"
    unit_links = [{"words": f"In {u}", "current": u == chosen,
                   "href": _link(info, rule, subject_id, by=by, end=None if last.so_far else last.end.isoformat(),
                                 unit=u)} for u in units] if len(units) > 1 else []
    keep_end = None if last.so_far else last.end.isoformat()
    by_links = [{"words": BY_WORDS[b], "current": b == by,
                 "href": _link(info, rule, subject_id, by=b, end=keep_end, unit=chosen or None)}
                for b in rule["by"]] if len(rule["by"]) > 1 else []
    earlier = _link(info, rule, subject_id, by=by, end=(first.start - timedelta(days=1)).isoformat(),
                    unit=chosen or None)
    later = None
    if not last.so_far:
        ahead = last.end + timedelta(days=(last.end - first.start).days + 1)
        later = _link(info, rule, subject_id, by=by, end=None if ahead >= today else ahead.isoformat(),
                      unit=chosen or None)
    if group_id is not None:  # one group's bars sit under the whole chart and move with its links
        by_links, unit_links, earlier, later = [], [], None, None
    title = f"{rule['title']} per {by}" + (f" in {chosen}" if is_sum and chosen else "")
    if hidden:  # until Show, the bars count the entries; their amounts stay private
        title = f"{many[:1].upper()}{many[1:]} per {by}"
    unit_words = chosen if is_sum else ""
    axis = (f"{rule['title']} ({chosen})" if is_sum and chosen else f"{many[:1].upper()}{many[1:]} recorded")
    caption = (f"One bar for each {by}, oldest at the top, on a scale starting at 0. A striped bar is the {by} "
               f"still going on, so far. A {by} with no bar has nothing to add up; it does not mean anything was "
               f"missed. Choose a bar to go to its row.")
    chart = None
    if any(b.value for b in drawn):
        description = (f"{title} for {name}, {span}: one bar for each {by}"
                       + (f", in {chosen} only" if is_sum else "") + ", on a scale starting at 0. "
                       "The table lists the same values.")
        chart = charts.period_chart(chart_id, f"{lead}: {title.lower()}" if not panel else title, description,
                                    drawn, axis, unit_words, whole=not is_sum)
    caveat = " ".join(c for c in (rule.get("caveat"), (
        "Each bar adds up the amounts written down, in one unit only; other units are never converted or added in."
        if is_sum and turner is None else "Each bar adds up the amounts written down, in one unit; another unit is added only "
        "where a conversion for it is known." if is_sum else "Each bar counts the days something was marked done. Undone presses and days you took off "
                       "the calendar are not counted." if rule.get("history")
        else "Each bar counts the entries written down.")
        + " A period with nothing recorded only means nothing was written down.") if c)
    groups = []
    private = info.table.private
    if rule.get("group") and group_id is None and total_n and (show or not (private or rule.get("hidden"))):
        ids = sorted({e["_group"] for p in found for e in p.entries if e.get("_group") is not None})
        for gid in ids:
            part = bars_view(store, info, rule, subject_id, by, last_day, chosen or None, show, gid, panel=True)
            part["name"] = group_name(store, info, rule, gid, show)
            groups.append(part)
        groups.sort(key=lambda g: g["name"].lower())
    pressed = []  # after Show on a private amount, the period links are pressed buttons that keep it shown
    if show and rule.get("hidden") and group_id is None:
        pressed = [_pressed(link) for link in by_links + unit_links] + [
            _pressed(earlier, "Earlier"), _pressed(later, "Later"), _pressed(
                _link(info, rule, subject_id, by=by, unit=chosen or None) if later else None, "Up to today")]
        pressed = [p for p in pressed if p]
        by_links, unit_links, earlier, later = [], [], None, None
    return {"id": chart_id, "table": info.name, "key": rule["key"], "title": title, "name": name,
            "days": (first.start.isoformat(), last.end.isoformat()),
            "subject_id": subject_id, "by": by, "end": keep_end or "", "unit": chosen, "summary": summary,
            "notes": notes, "empty": empty, "caveat": caveat, "chart": chart, "caption": caption, "rows": rows,
            "heading": f"{rule['title']} for {name} · {span}", "value_label": (
                f"{rule['title']} ({chosen})" if is_sum and chosen else f"{many[:1].upper()}{many[1:]}"),
            "by_links": by_links, "unit_links": unit_links, "earlier": earlier, "later": later,
            "today_href": _link(info, rule, subject_id, by=by, unit=chosen or None) if later else None,
            "full": _link(info, rule, subject_id) if panel and group_id is None else None,
            "private": private, "show": show, "private_words": PRIVATE_WORDS,
            "can_show": ((private and bool(rule.get("group"))) or hidden) and not show and bool(total_n)
            and group_id is None,
            "hidden": bool(rule.get("hidden")), "hidden_words": HIDDEN_WORDS, "pressed": pressed,
            "analysis": [] if group_id is not None or empty else look_links(store.registry,
                                                                              f"bars.{info.name}.{rule['key']}",
                                                                              subject_id),
            "show_action": f"/bars/{info.name}/{rule['key']}", "groups": groups,
            "group_title": (f"Each {_group_word(store, info, rule)}{' detail' if info.table.private else ''} on its own"
                            if rule.get("group") else None),
            "hide": (_link(info, rule, subject_id, by=by, end=keep_end, unit=chosen or None)
                     if show and group_id is None else None)}


def _applies(store: records.Records, info, subject_id: int) -> bool:
    """Whether a subject has this chart: always, except a private log that does not apply to them (0120), as for
    its calendar: a neighbour with no medication detail and no doses gets no dose bars."""
    if info.table.private and info.table.daily and info.table.daily.get("group"):
        from dashboard.web import private_daily
        return private_daily.applies(store, info, subject_id)
    return True


def record_panels(store: records.Records, subject_info, record: dict) -> list[dict]:
    """On a record's own page (a pet, a person, a routine): each bars chart of its records, by its first period."""
    return [bars_view(store, info, rule, record["id"], panel=True)
            for info, rule in bar_rules(store.registry, subject_info)
            if rule.get("per") and _applies(store, info, record["id"])]


EARLIEST = date(1900, 1, 1)  # as the calendars (decision 0119): an older date in an address reads as this one


def _end(text: str | None) -> date | None:
    try:
        return max(date.fromisoformat(text), EARLIEST) if text else None
    except ValueError:
        return None


def _own_notes(store: records.Records, info, subject_table: str, subject_id: int, view: dict) -> dict | None:
    """The household's own notes on the days these bars show, listed under them (decision 0399): "New food brand" beside
    the week the food dropped, as journey J7 asks. Listed, not drawn: a one-day note is not a whole week's bar."""
    if info.table.private or not chart_notes.tables_for(store.registry, subject_table):
        return None
    style = dates.household_style(store.conn)
    rows = [{"when": dates.show(n.start.isoformat(), style) + ("" if n.one_day else
                                                               f" to {dates.show(n.end.isoformat(), style)}"),
             "text": n.text, "href": f"/t/{n.table}/{n.id}"}
            for n in chart_notes.notes(store.conn, store.registry, subject_table, subject_id, *view["days"])]
    return {"rows": rows, "add": chart_notes.add_link(store.registry, subject_table, subject_id)}


@bar_pages.get("/bars/<table>/<key>")
def bars_page(table, key):
    return _bars_page(table, key, show=False)


@bar_pages.post("/bars/<table>/<key>")
def show_bars_page(table, key):
    """Show on a private table's bars (decision 0121), or on bars of a private amount such as Spent (decision
    0128): a pressed button with the session check, never an address, so no bookmark or shared link opens them.
    Other bars have nothing to show."""
    info, rule = _find(_store().registry, table, key)
    if info is None or not (info.table.private or rule.get("hidden")):
        abort(404)
    return _bars_page(table, key, show=True)


def _bars_page(table, key, show: bool):
    store = _store()
    info, rule = _find(store.registry, table, key)
    if info is None:
        abort(404)
    if not rule.get("per"):  # one chart of the whole list (decision 0128): no subject to choose
        view = bars_view(store, info, rule, None, request.values.get("by"), _end(request.values.get("end")),
                         request.values.get("unit"), show=show)
        response = make_response(render_template(
            "bars.html", title=f"{rule['title']} per {view['by']}", view=view, subjects=[], chosen=None,
            rule=rule, no_subject=None, subject_href=None, list_href=f"/t/{info.name}", whole=True))
        if show:
            response.headers["Cache-Control"] = "no-store"
        return response
    subject_info = store.registry[target_table(info.module.name, info.table.columns[rule["per"]])]
    rows = [dict(r) for r in store.conn.execute(f"SELECT * FROM {subject_info.name} WHERE deleted_at IS NULL "
                                                 f"ORDER BY id")]
    # A private table lists the people by number until Show, in number order so the order spells out nobody,
    # as its calendar does (decisions 0123 and 0134).
    hidden = info.table.private and not show
    subjects = sorted(({"id": r["id"], "name": "" if hidden else display.display_name(subject_info, r, store)}
                       for r in rows if _applies(store, info, r["id"])),
                      key=lambda s: (s["id"],) if hidden else (s["name"].lower(), s["id"]))
    if hidden:
        subjects = display.private_subject_names(subjects)  # "Person 1", never a record number (decision 0142)
    if not subjects:
        return render_template("bars.html", title=rule["title"], view=None, subjects=[], chosen=None, rule=rule,
                               add_subject=f"/t/{subject_info.name}/new",
                               no_subject=f"Add a {rule['subject']} before showing its {rule['title'].lower()}.")
    wanted = request.values.get("subject", type=int)
    chosen = next((s for s in subjects if s["id"] == wanted), None)
    latest_first = False
    if chosen is None:  # no one chosen: open on whoever has the most recent entry, else the first (decision 0142)
        recent = None if info.table.private else bars.most_recent_subject(
            store.conn, store.registry, info, rule, [s["id"] for s in subjects])
        chosen = next((s for s in subjects if s["id"] == recent), subjects[0])
        latest_first = recent is not None and len(subjects) > 1
    view = bars_view(store, info, rule, chosen["id"], request.values.get("by"), _end(request.values.get("end")),
                     request.values.get("unit"), show=show)
    return render_template("bars.html", title=rule["title"], view=view, subjects=subjects, chosen=chosen, rule=rule,
                           no_subject=None, subject_href=f"/t/{subject_info.name}/{chosen['id']}",
                           latest_first=latest_first, list_href=f"/t/{info.name}",
                           own_notes=_own_notes(store, info, subject_info.name, chosen["id"], view))
