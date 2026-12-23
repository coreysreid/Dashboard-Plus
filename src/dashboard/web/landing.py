"""The page the program opens on (decision 0336): where the root address leads when a person opens the app, from the household's Settings choice."""
from __future__ import annotations

from urllib.parse import urlsplit

from flask import Request

# Each choice in Settings (core.settings.LANDING_PAGES) and the address it opens. Stock is a list, so it needs its module.
ADDRESSES = {"to_do": "/to-do", "attention": "/attention", "stock": "/t/stock__items", "views": "/views",
             "month": "/outcomes/month"}
NEEDS_TABLE = {"stock": "stock__items"}


def opened_from_a_page(request: Request) -> bool:
    """True when the root address was reached by a link inside the program (the browser sends where it came from)."""
    came_from = request.headers.get("Referer", "")
    return bool(came_from) and urlsplit(came_from).netloc == request.host


def address(choice: str, registry: dict) -> str | None:
    """Where this choice leads, or None to stay on Home: Home itself, an unknown choice, or a page whose module is off."""
    where = ADDRESSES.get(choice)
    if where is None or NEEDS_TABLE.get(choice, "") and NEEDS_TABLE[choice] not in registry:
        return None
    return where


def should_leave_home(request: Request) -> bool:
    """Only a plain visit to "/" that did not come from a link in the program: a bookmark, the launcher or a typed address.

    Every Home link inside a page, Arrange Home and a reload with a query keep showing Home, so Home stays reachable."""
    return request.path == "/" and not request.args and not opened_from_a_page(request)
