"""Pin to a view (decision 0341): which of Home's cards and which displays may be pinned, how a pinned card is found again by its key alone, and how a pin link turns into a saved panel."""
from __future__ import annotations

import re
from urllib.parse import quote

from dashboard.core import my_views
from dashboard.web import my_view_panels as panels

# Home's own cards a household may pin: key -> (title, what a tile says when the card has nothing to show now, page).
FIXED = {
    "things-to-do": ("Things to do", "Nothing is due.", "/to-do"),
    "needs-attention": ("Needs attention", "Nothing needs attention right now.", "/attention"),
    "week-glance": ("This week at a glance", "Nothing is due in the next 7 days.", "/to-do/week"),
    "noticed": ("Noticed in your records", "Nothing has been noticed.", "/analysis/noticed"),
    "last-month": ("Last month in your records", "There is nothing to say about last month yet.", "/outcomes/month"),
    "my-home": ("Your home", "Set up my home is switched off.", "/set-up-home"),
}
NAME = re.compile(r"[a-z][a-z0-9_]{0,60}")
GONE = "This card is switched off or has nothing to show now. Its place in this view is kept."


def info(key: str) -> tuple[str, str, str] | None:
    """(title, words when empty, page) for a pinnable card key, or None if no such card can be pinned."""
    if key in FIXED:
        return FIXED[key]
    kind, _, name = key.partition(":")
    if kind == "supplies" and NAME.fullmatch(name.replace("__", "_")):
        return "Days of supplies", "No supplies are counted yet.", f"/supplies/{name}"
    if kind == "area" and NAME.fullmatch(name):
        return "An area of Home", "This area is switched off. Its records are kept.", "/"
    return None


def check(panel: dict) -> tuple[dict | None, str | None]:
    found = info(panel.get("key") or "")
    if found is None:
        return None, my_views.GONE_SOURCE
    return {"id": f"card::{panel['key']}", "kind": "card", "private": False, "periods": [], "words": found[0],
            "group": "Home"}, None


def render(panel: dict, home: dict) -> dict:
    """The tile's parts for the view page: Home's own card for that key (drawn by the same template part as Home),
    or its words when Home has nothing to say about it now. `home` is Home's cards by key."""
    title, empty, href = info(panel["key"])
    card = home.get(panel["key"])
    return {"home": card, "empty": empty, "href": href, "title": card["title"] if card else title}


def pin_href(tile: str, back: str) -> str:
    return f"/pin?tile={quote(tile, safe=':')}&back={quote(back, safe='/')}"


def parse(store, tile: str) -> tuple[dict | None, str | None]:
    """The panel a pin link names, checked against the declarations, or (None, why). Two forms:
    `card:<key>` and `display:<source id>:<subject number>:<period>` (a chart, calendar, bars, timeline...)."""
    kind, _, rest = tile.partition(":")
    if kind == "card":
        panel = {"kind": "card", "table": "", "key": rest}
        kind, _, name = rest.partition(":")  # a stock or area card must be one this household has switched on
        offered = (kind == "supplies" and name in store.registry) or \
            (kind == "area" and any(i.module.name == name for i in store.registry.values())) or kind not in \
            ("supplies", "area")
        return (panel, None) if info(rest) and offered else (None, "That cannot be pinned.")
    if kind != "display":
        return None, "That cannot be pinned."
    head, _, tail = rest.rpartition(":")
    source_id, _, subject = head.rpartition(":")
    source = next((s for s in panels.display_sources(store.registry) if s["id"] == source_id and s.get("subject_table")),
                  None)
    if source is None or not subject.isdigit() or not tail:
        return None, "That cannot be pinned."
    panel = {"kind": source["kind"], "table": source["table"], "key": source["key"],
             "subject": my_views.subject_ref(store.conn, source["subject_table"], int(subject)), "period": tail}
    try:
        problem = panels.check(store, panel, set(store.registry))[1]
    except KeyError:
        problem = "That cannot be pinned."
    return (None, problem) if problem else (panel, None)
