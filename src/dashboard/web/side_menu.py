"""The menu on the left of every page (decision 0374): every switched-on area with its main list, and which one this page belongs to."""
from __future__ import annotations

import re

from dashboard.web.home import home_places, position

# An address that names a list (/t/pets__pets/1, /calendar/garden__jobs) or a module (/ledger/money, /questions/medical).
_LIST = re.compile(r"/(?:[a-z-]+/)+([a-z][a-z0-9_]*?)__")
# A list whose area opens on a page of its own instead of the plain list (decision 0412).
OWN_PAGE = {"stock__items": "/stock"}
_MODULE = re.compile(r"/(?:ledger|questions|drills|sheet)/([a-z][a-z0-9_]*)")


def areas(registry: dict) -> list[dict]:
    """One link per switched-on area, in Home's order, to its first main list. Private lists are left out, as on Home (0120)."""
    found: dict[str, dict] = {}
    for name, info in registry.items():
        if info.table.private:
            continue
        module = info.module
        main = home_places(module)[info.table.name] == "main"
        area = found.get(module.name)
        if area is None or (main and not area["main"]):
            found[module.name] = {"name": module.name, "title": module.title, "href": opens_on(name), "main": main}
    return sorted(found.values(), key=position)


def opens_on(name: str) -> str:
    """Where a list's name leads from the menu, Home and All modules."""
    return OWN_PAGE.get(name, f"/t/{name}")


def area_of(path: str) -> str:
    """The module an address belongs to, or "" for a page that belongs to none."""
    own = next((name for name, page in OWN_PAGE.items() if path == page or path.startswith(page + "/")), None)
    if own is not None:
        return own.partition("__")[0]
    match = _LIST.match(path) or _MODULE.match(path)
    return match.group(1) if match else ""


def urgency(item) -> str:
    """The status of a watched date: "issue" once it has passed, "warning" while it is coming up."""
    return "issue" if item.sort_key < 0 else "warning"
