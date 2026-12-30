"""All modules (decision 0337): one plain page, reached from the grid button in every page's header, that links to everything the household has switched on."""
from __future__ import annotations

from flask import Blueprint, current_app, g, render_template

from dashboard.web.home import home_groups
from dashboard.web.side_menu import opens_on
from dashboard.web.settings_detail_page import shows

all_modules_pages = Blueprint("all_modules", __name__)

# The pages that are always there, in the order a household reaches for them. Connections sits third: it is where an
# app, such as an assistant, is connected, and it keeps its own address and its own label (decision 0337).
EVERYDAY = (("Home", "/", "What needs you today, by area."),
            ("Things to do", "/to-do", "Reminders and jobs by day."),
            ("Connections", "/settings/connections", "Connect an app or assistant and choose what it may see."),
            ("Needs attention", "/attention", "Running low, running out, gaps and weights."),
            ("My views", "/views", "Your own pages, with up to 12 tiles each."),
            ("Review", "/review", "Suggestions from connections and imported rows, waiting for you."),
            ("Shopping list", "/shopping", "What to buy, ticked off in the shop."))
ALWAYS_AT_THE_END = (("Settings", "/settings"), ("Help", "/help"), ("Save and exit", "/close"))


def modules() -> list[dict]:
    """One entry per switched-on module: its name, where its main list is and its other lists."""
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    found = []
    for group in home_groups(registry, lambda _table: 0, []):
        lists = group["main"] + group["more"]
        if lists:
            found.append({"title": group["title"], "href": opens_on(lists[0]["name"]),
                          "others": [{"title": entry["title"], "href": f"/t/{entry['name']}"} for entry in lists[1:]]})
    return found


@all_modules_pages.get("/all-modules")
def page():
    stock_on = "stock__items" in current_app.config["REGISTRY_FOR_REQUEST"]()
    everyday = [row for row in EVERYDAY if stock_on or row[1] != "/shopping"]  # the list belongs to Stock
    if current_app.config["VIEWER"]().uid is not None:  # needs to know who is looking (decision 0378)
        everyday.append(("Shared with me", "/shared-with-me", "What others here share with you, on one screen."))
    everyday = [row for row in everyday if row[1] != "/views" or shows("my_views")]  # the detail level (decision 0379)
    at_the_end = ALWAYS_AT_THE_END
    if g.get("device"):  # a paired device is not offered pages that open only on the main computer (decisions 0377, 0387)
        from dashboard.web.tls_pages import MAIN_ONLY
        everyday, at_the_end = ([row for row in rows if row[1].strip("/").split("/")[0] not in MAIN_ONLY] for rows in (everyday, at_the_end))
    return render_template("all_modules.html", everyday=everyday, modules=modules(), at_the_end=at_the_end)
