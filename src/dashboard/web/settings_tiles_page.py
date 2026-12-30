"""Settings as a tidy overview of tiles (decision 0389): plain headings, one sentence each, a light only when something needs attention, and a search that works with or without scripts."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Callable

from flask import Blueprint, current_app, render_template, request

from dashboard import __version__
from dashboard.core import integrity, settings, sync_link as links
from dashboard.web import setup, sync_page, users_sign_in_page as signing

tile_pages = Blueprint("tile_pages", __name__)

HOUSEHOLD, PRIVACY, DEVICES, DATA, LOOK, LISTS, ABOUT = (
    "The household", "Privacy and sharing", "Devices and sync", "Data", "Look and feel", "Modules and lists",
    "Updates and about")
GROUPS = (HOUSEHOLD, PRIVACY, DEVICES, DATA, LOOK, LISTS, ABOUT)
HOME = "/settings/home"  # the questions about the household that used to be the whole of /settings


@dataclass(frozen=True)
class Tile:
    key: str
    group: str
    title: str
    words: str  # the one plain sentence
    href: str | None
    also: str = ""  # more words the search finds, never shown
    owner: bool = False  # only an owner sees it while sign-in is on
    person: bool = False  # only somebody signed in sees it (the page is about their own things)
    light: Callable[[dict], tuple[str, str] | None] | None = None  # (issue | warning, word) only when it needs somebody
    when: Callable[[dict], bool] | None = None  # the tile's own condition, such as "that module is on"


def _backups(c: dict):
    return ("warning", "Second copy failed") if c["backup"]["second_state"] == "failed" else None


def _health(c: dict):
    saved = integrity.last(c["conn"])
    if saved is None or saved["state"] == integrity.OK:
        return None
    return ("issue", "Problem") if saved["state"] == integrity.PROBLEM else ("warning", "Check")


def _sync(c: dict):
    state = links.read(c["data"])
    if not state["on"]:
        return None
    lights = [sync_page._computer(c["conn"], x, sync_page._whole(), c["me"])["light"] for x in state["computers"]]
    if "issue" in lights:
        return ("issue", "Needs you")
    return ("warning", "Needs a look") if "warning" in lights else None


def _shared(c: dict):
    n = len(c["unanswered"])
    return ("warning", f"{n} to decide") if n else None


def _connections_on(c: dict) -> bool:
    from dashboard.web.settings_detail_page import shows
    return bool(c["helpers"]) or shows("connections")


def _usefulness_on(c: dict) -> bool:
    from dashboard.web.settings_detail_page import shows
    return shows("usefulness")


TILES = (
    Tile("home", HOUSEHOLD, "About my home", "Who lives here, where you live and what your home is like.", HOME,
         "people pets country state region storeys hazards mobility care"),
    Tile("who", HOUSEHOLD, "Who uses Dashboard Plus", "The people who use the program on this computer.",
         "/settings/who-uses", "users names rename this is me"),
    Tile("password", HOUSEHOLD, "Your password", "Optional. Asked for before something sensitive is given to a connection.",
         "/settings/password", "passwords recovery code"),
    Tile("sign_in", HOUSEHOLD, "Sign-in", "Optional, for a computer that two or more people use.", "/settings/sign-in",
         "sign in sign out pin shared", owner=True),
    Tile("groups", HOUSEHOLD, "Groups", "Some of the people here, with lists of their own.", "/settings/groups",
         "family kids"),
    Tile("set_up_home", HOUSEHOLD, "Set up my home", "Rooms and areas, the storage spots inside them, and which rooms connect.",
         "/set-up-home", "rooms storage", when=lambda c: c["home_setup"]),
    Tile("food", HOUSEHOLD, "How food is sorted", "One Food category, Fresh, Frozen and Dry, or types of food.",
         "/settings/food", "stock pantry categories kinds frozen fresh dry", when=lambda c: c["stock"]),
    Tile("country", HOUSEHOLD, "Your country pack", "National emergency numbers and bodies, each with its source.",
         "/country-pack", "emergency numbers", when=lambda c: c["country"]),

    Tile("sensitive", PRIVACY, "What is sensitive", "The details kept from connections, and why.", "/settings/sensitive",
         "private hidden mark"),
    Tile("shares", PRIVACY, "What I share", "Named details of a list that is only yours, with people or a group you choose.",
         "/settings/shares", "sharing consent", person=True),
    Tile("sharing", PRIVACY, "What my other computers get", "Choose, list by list, what is shared and what stays on this computer.",
         "/settings/sharing", "share keep here sync lists", light=_shared),
    Tile("encryption", PRIVACY, "Encryption", "Optional. Your records cannot be read without a password and a Secret Key.",
         "/settings/encryption", "secret key emergency kit lock password", owner=True),
    Tile("connections", PRIVACY, "Connections", "Let a program or an AI assistant look at or suggest records.",
         "/settings/connections", "helpers assistant key api", owner=True, when=_connections_on),

    Tile("devices", DEVICES, "Other devices at home", "Let a phone, tablet or another computer open Dashboard Plus over a secure connection.",
         "/settings/devices", "phone tablet pair secure", owner=True),
    Tile("sync", DEVICES, "Sync", "Keep the same records on two or more of your computers at home.", "/settings/sync",
         "computers copy code", owner=True, light=_sync),

    Tile("backups", DATA, "Backups and restore", "Look at a backup first; nothing changes until you choose.", "/settings/backups",
         "restore copy daily", owner=True, light=_backups),
    Tile("backup_copy", DATA, "A second backup copy", "Also keep a copy on this computer, so a lost USB stick does not lose everything.",
         HOME + "#backups", "second copy usb"),
    Tile("export", DATA, "Export my records", "A copy for spreadsheets (not a backup).", "/settings/export", "csv download zip"),
    Tile("import", DATA, "Import from a spreadsheet", "Bring rows from a CSV file into a list.", "/settings/import",
         "csv bring in"),
    Tile("samples", DATA, "Sample records", "Mark invented records as samples, and remove them all in one step.",
         "/settings/samples", "demo test example dummy made up"),
    Tile("erase", DATA, "Erase for good", "Whether a deleted record can be wiped for good. Off keeps everything.",
         HOME + "#erase-for-good", "delete wipe", owner=True),
    Tile("health", DATA, "Is my data healthy?", "A plain check of your data file, links and backups.", "/settings/health",
         "check repair integrity", light=_health),
    Tile("usefulness", DATA, "Usefulness report", "How often the program's questions got an answer. Counts only.",
         "/settings/usefulness", when=_usefulness_on),

    Tile("detail", LOOK, "How much you see", "Choose Simple, Standard or Advanced, and switch single things on or off.",
         "/settings/detail", "detail level simple standard advanced"),
    Tile("text_size", LOOK, "Text size", "Make everything bigger to read: Normal, Larger or Largest.", "/settings/text-size",
         "larger largest bigger font zoom reading glasses"),
    Tile("read_edit", LOOK, "Read or Edit", "The switch at the top of every page. Read only means nothing can be changed.", None,
         "read only editing lock", when=lambda c: c["read_edit"]),
    Tile("dates", LOOK, "Dates and units", "The first day of the week, odometer, weight and fuel units, and your currency.",
         HOME + "#week-starts", "week monday sunday kilometres miles kilograms pounds litres gallons money prices"),
    Tile("conversions", LOOK, "My own conversions", "Say what a scoop, a tin or your own cup holds.", "/settings/conversions",
         "units scoop cup tin"),
    Tile("opens_on", LOOK, "What opens first", "The page Dashboard Plus opens on, and Review's one-letter keys.",
         HOME + "#landing-choice", "landing home page keys"),

    Tile("modules", LISTS, "What to track", "Switch lists on or off. Switching off hides; nothing you recorded is deleted.",
         HOME + "#modules", "modules lists on off"),
    Tile("owners", LISTS, "Who sees each list", "Everyone, only one person, or a group.", "/settings/lists",
         "owners permissions private"),

    Tile("help", ABOUT, "Help", "Short pages about using Dashboard Plus, one task each.", "/help", "how to guide"),
    Tile("version", ABOUT, "About this program", f"Dashboard Plus {__version__}. Your records stay on this computer.", None,
         "version updates about"),
)
TILE_ADDRESSES = tuple(t.href for t in TILES if t.href)


def _context() -> dict:
    conn, data = current_app.config["CONNECT"](), current_app.config["DATA_DIR"]
    try:
        helpers = conn.execute("SELECT 1 FROM core__connections WHERE revoked_at IS NULL LIMIT 1").fetchone()
    except sqlite3.Error:
        helpers = None
    from dashboard.web.read_edit_page import _may_read
    return {"conn": conn, "data": data, "me": signing.me(), "owner": signing.owner_or_off(), "home_setup": setup._home_setup_on(),
            "country": bool(settings.get(conn, "household.country")), "backup": setup.backup_report(data),
            "unanswered": setup._sharing_questions(conn), "helpers": helpers,
            "read_edit": _may_read(), "stock": "stock__items" in current_app.config["REGISTRY_FOR_REQUEST"]()}


def visible(c: dict) -> list[Tile]:
    """The tiles this person sees: a page they may not open has no tile (decision 0389)."""
    keep = []
    for tile in TILES:
        if tile.owner and not c["owner"] or tile.person and c["me"] is None:
            continue
        if tile.when is not None and not tile.when(c):
            continue
        keep.append(tile)
    return keep


def matching(tiles: list[Tile], text: str) -> list[Tile]:
    """The tiles that have every word typed, in the title, the sentence, the group or the hidden search words."""
    words = text.lower().split()
    return [t for t in tiles if all(w in f"{t.title} {t.words} {t.group} {t.also}".lower() for w in words)]


@tile_pages.get("/settings")
def overview():
    c = _context()
    asked = request.args.get("q", "").strip()[:80]
    shown = matching(visible(c), asked)
    sections = []
    for group in GROUPS:
        cards = []
        for t in (t for t in shown if t.group == group):
            light = t.light(c) if t.light else None
            cards.append({"tile": t, "light": light, "words": f"{t.title} {t.words} {group} {t.also}".lower()})
        if cards:
            sections.append({"name": group, "cards": cards})
    return render_template("setup_tiles.html", sections=sections, asked=asked)
