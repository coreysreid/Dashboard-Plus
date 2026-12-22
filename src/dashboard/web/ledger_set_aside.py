"""Set aside (decision 0326): the card on a yearly cost's own page and the same costs on the Money plan page, the amounts only after a pressed Show."""
from __future__ import annotations

from datetime import date

from dashboard.core import dates, set_aside, settings
from dashboard.core.records_ledger import money_words
from dashboard.web import display

NOTE = ("Worked out from your own amount and date. It does not move money or check what you have: look at your "
        "accounts for that.")


def _rows(found: dict, currency: str | None) -> list[dict]:
    """One row a period in words: "a month", "17.50 AUD", "12 months left", and what it would come to by now."""
    rows = []
    for row in found["rows"]:
        name, left = row["period"], row["left"]
        rows.append({"period": f"Each {name}", "each": money_words(row["each"], currency) + ("" if left else ", all at once"),
                     "left": f"{left} {name}{'' if left == 1 else 's'}" if left else f"Less than a {name}",
                     "by_now": None if row["by_now"] is None else money_words(row["by_now"], currency)})
    return rows


def from_today(found: dict, currency: str | None) -> dict:
    """The same figures for the yearly cost helper of Money plans, where nothing is saved yet: only the periods that
    still fit, as "100.00 AUD a month"."""
    each = [f"{money_words(row['each'], currency)} a {row['period']}" for row in found["rows"] if row["left"]]
    return {"ahead": found["state"] == set_aside.AHEAD,
            "words": each[0] if len(each) == 1 else f"{', '.join(each[:-1])} or {each[-1]}" if each else ""}


def _view(store, info, record: dict, today: date, show: bool) -> dict:
    """What one yearly cost says: before Show its date and what is missing, never an amount; after Show its rows."""
    rule = info.table.set_aside
    style = dates.household_style(store.conn)
    due, start, total = (set_aside.day_of(record, rule["due"]), set_aside.day_of(record, rule["from"]),
                         record.get(rule["amount"]))
    label = {key: display.column_label(info, info.table.columns[rule[key]]) for key in ("amount", "due", "from")}
    view = {"name": display.display_name(info, record, store), "href": f"/t/{info.name}/{record['id']}",
            "due": dates.show(due, style) if due else "No date yet", "words": "", "ready": False, "rows": [],
            "show": show, "begin": None}
    if due is None:
        view["words"] = f"Fill in {label['due']} to see how much to set aside."
    elif due < today:
        view["words"] = f"Its date, {view['due']}, has passed. Type the next date to see how much to set aside."
    elif due == today:
        view["words"] = "It is due today, so there is no time left to spread it."
    elif total is None:
        view["words"] = f"Fill in {label['amount']} to see how much to set aside."
    else:
        view["ready"] = True
        found = set_aside.work_out(total, due, today, start)
        view["begin"] = (f"Counted from {dates.show(found['begin'], style)}." if found["chosen"]
                         else "Counted from today, as if nothing is set aside yet, so it goes up as the date gets closer. "
                              f"Fill in {label['from']} to keep it steady.")
        if show:
            currency = settings.household_choice(store.conn, "currency") or None
            view.update(rows=_rows(found, currency), total=money_words(total, currency), by_now=found["chosen"])
    return view


def record_panel(store, info, record: dict, today: date, show: bool = False) -> dict | None:
    """The Set aside card of a cost that comes once a year, or None for any other record."""
    if not set_aside.is_yearly(info, record):
        return None
    return dict(_view(store, info, record, today, show), note=NOTE,
                action=f"/t/{info.name}/{record['id']}/set-aside")


def yearly_costs(store, currency: str | None, today: date, show: bool) -> list[dict]:
    """The yearly costs beside this month's plans. Their amounts have no currency of their own, so they belong to
    the household's usual one and are left out while the page shows another."""
    usual = settings.household_choice(store.conn, "currency")
    if usual and currency and usual != currency:
        return []
    return [_view(store, info, record, today, show)
            for info, record in set_aside.yearly_records(store.conn, store.registry)]
