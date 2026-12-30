"""Build the Flask web application and its local-only protections."""
from __future__ import annotations

import hmac
import logging
import platform
import re
import secrets
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Callable

from flask import Flask, abort, g, jsonify, redirect, render_template, request
from werkzeug.exceptions import HTTPException

from dashboard import __version__, launching
from dashboard.errors import PlainError
from dashboard.core import backups, db, proposals, questions, records, users_owners, watch, weight_watch
from dashboard.core.startup import database_path
from dashboard.web import display, tls_pages, users_sign_in_page
from dashboard.web.api import QUEUE_LIMIT_KEY, REQUESTS_PER_MINUTE, api_error
from dashboard.web.questions import REVIEW_WORDS

log = logging.getLogger("dashboard.web")
SESSION_COOKIE = "dashboard_session"
# Paths that work without the session cookie: the health check, the safe-close
# call (which has its own token), and the page that explains how to get in.
OPEN_PATHS = {"/api/ping", "/api/shutdown", "/start"}
# Helper API refusals for an address or method no route takes (decision 0191): they point at the one list of routes.
ROUTES_LISTED = "GET /api/v1/openapi.json lists every helper address and what each takes."
UNKNOWN_HELPER_ADDRESS = "There is nothing at this helper address. " + ROUTES_LISTED
# What a person reads when the web library refuses a request before any page of ours answers (decision 0396).
REFUSED_WORDS = {
    405: "There is nothing to show at this address by itself. It is where a form was sent. Nothing was changed.",
    413: "That was too big to read, so nothing was saved. Try a smaller file, or fewer words.",
    None: "That could not be done, and nothing was changed. Go back and try again."}
# The Content-Security-Policy sent on every response (decision 0139). Scripts run only from this program's own
# /static/ files. Styles may also be inline, because pages carry style attributes and small style blocks.
CONTENT_SECURITY_POLICY = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                           "img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'self'; "
                           "frame-ancestors 'none'")


WINDOWS_DEVICES = {"CON", "PRN", "AUX", "NUL", *(f"COM{n}" for n in "0123456789\u00b9\u00b2\u00b3"),
                   *(f"LPT{n}" for n in "0123456789\u00b9\u00b2\u00b3"), "CONIN$", "CONOUT$"}


def names_a_windows_device(path: str) -> bool:
    """True if any part of a web path is a Windows device name such as CON or NUL, however it is dressed (CON.txt, "nul ", NUL:)."""
    for part in path.replace("\\", "/").split("/"):
        stem = re.split(r"[.:]", part.strip(" .").upper(), maxsplit=1)[0].strip()
        if stem in WINDOWS_DEVICES:
            return True
    return False


def create_app(shutdown_token: str, on_shutdown: Callable[[], None], report=None,
               data_dir: Path | None = None, session_key: str | None = None,
               extra_backup_dir: Path | None = None) -> Flask:
    """Return the web app.

    - `on_shutdown` is called when a safe close is requested.
    - `report` is the start-up report (database version, modules and their problems).
    - `data_dir` is the data folder; pages that read records need it.
    - `session_key` is the secret in the launch link. The browser exchanges it for a
      cookie, so only the browser opened by *Open Dashboard* can use the pages.
    - `extra_backup_dir` is the second backup folder on this computer, or None; the restore page lists it.
    """
    app = Flask(__name__)
    from dashboard.web.csv_import import UploadRequest
    app.request_class = UploadRequest  # import uploads stay in memory; other requests are unchanged
    from dashboard.web.module_icons import module_icon
    app.jinja_env.globals["empty_words"] = display.empty_words  # one pattern for every empty list (decision 0198)
    app.jinja_env.globals["filtered_words"] = display.filtered_words
    app.jinja_env.globals["nothing_due"] = display.nothing_due
    app.jinja_env.globals["how_to_open"] = launching.how_to_open  # in this system's words (decision 0386)
    app.jinja_env.globals["module_icon"] = module_icon  # each area's picture beside its name (decisions 0169, 0374)
    from dashboard.web import side_menu
    app.jinja_env.filters["urgency"] = side_menu.urgency  # a watched date's status light (decision 0374)
    app.config["PORT"] = None  # set by the server once it knows its port
    app.config["SESSION_KEY"] = session_key or secrets.token_urlsafe(32)
    app.config["CSRF_TOKEN"] = secrets.token_urlsafe(32)
    app.config["DATA_DIR"] = Path(data_dir) if data_dir else None
    app.config["EXTRA_BACKUP_DIR"] = Path(extra_backup_dir) if extra_backup_dir else None
    app.config["REPORT"] = report
    app.config["LOADED"] = report.loaded if report else []
    app.config["HELPER_REQUESTS_PER_MINUTE"] = REQUESTS_PER_MINUTE  # tests may lower it (decision 0074)
    app.config[QUEUE_LIMIT_KEY] = proposals.MAX_WAITING  # suggestions per helper waiting on Review (decision 0085)
    from dashboard.core import users_sign_in
    app.config["SIGNED_IN"] = users_sign_in.Sessions()  # who is signed in, in memory only (decision 0369)
    from dashboard.core import tls_devices
    app.config["PAIRING"] = tls_devices.Pairing()  # the one-use code for another device, in memory only (0377)
    from dashboard.core import sync_link
    app.config["JOINING"] = sync_link.Joining()  # the one-use code that joins another computer, in memory only (0381)
    app.config["DOOR"] = None  # where other devices connect, once server.py starts it (decision 0377)
    app.config["TODAY"] = date.today  # what day it is for questions coming back; tests may set another day

    def allowed_hosts() -> set[str]:
        port = app.config["PORT"]
        return {f"127.0.0.1:{port}", f"localhost:{port}"}

    def let_in() -> bool:
        """Whether this browser is the one Open Dashboard opened here, or a paired device (decision 0377)."""
        return tls_pages.let_in() or (not tls_pages.other_device() and hmac.compare_digest(
            request.cookies.get(SESSION_COOKIE, ""), app.config["SESSION_KEY"]))

    @app.before_request
    def only_this_computer():
        if tls_pages.other_device():  # through the encrypted door: its own address, a paired device, its own pages (0377)
            stop, answer = tls_pages.at_the_door()
            return answer if stop else what_every_page_asks()
        # Refuse requests that name another host. This blocks "DNS rebinding",
        # where a web page tries to reach this program through a fake address.
        if request.host not in allowed_hosts():
            abort(403)
        # The helper API has its own rules (a key, no web pages, JSON only; see web/api.py and decision 0067).
        # Everything else below applies, exactly as before, to every other path.
        if request.path.startswith("/api/v1/"):
            from dashboard.web.api import authenticate
            return authenticate()
        if request.path.startswith("/api/") and request.path not in OPEN_PATHS:
            # Any other API address (such as /api/v2/me) is a plain refusal, never a page (Lane B, batch 14 item 56).
            return api_error(404, "not_found", "There is no such helper address. Helpers use /api/v1/.")
        # Writes must come from our own pages, not from another website.
        if request.method == "POST":
            origin = request.headers.get("Origin")
            if origin and origin.split("://", 1)[-1] not in allowed_hosts():
                abort(403)
        if request.path.startswith("/static/") and names_a_windows_device(request.path):
            abort(404)  # on Windows such a name opens a device and the read never ends (Werkzeug 3.1.3, decision 0402)
        if request.path in OPEN_PATHS or request.path.startswith("/static/"):
            return None
        # The launch link carries the key once; swap it for a cookie and tidy the address.
        key = request.args.get("key")
        if key is not None:
            if not hmac.compare_digest(key, app.config["SESSION_KEY"]):
                return redirect("/start")
            response = redirect(request.path)
            response.set_cookie(SESSION_COOKIE, app.config["SESSION_KEY"], httponly=True, samesite="Strict")
            return response
        if not let_in():
            return redirect("/start")
        return what_every_page_asks()

    def what_every_page_asks():
        # Every write from a page needs this page's own token. Only /api/v1/ is exempt, because it has no pages
        # or cookies: it checks a helper's key instead (above).
        if request.method == "POST":
            supplied = request.form.get("_csrf", "")
            if not hmac.compare_digest(supplied, app.config["CSRF_TOKEN"]):
                abort(400)
        if app.config["DATA_DIR"] is not None:  # sign-in, off unless an owner turned it on (decision 0369)
            stopped = users_sign_in_page.gate()
            if stopped is not None:
                return stopped
            leave_out()
            if request.method == "POST":  # in Read nothing can be changed (decision 0382)
                from dashboard.web import read_edit_page
                refused = read_edit_page.refuse()
                if refused is not None:
                    return refused
        # Until the first-run questions are answered, the home page leads to them.
        if request.path == "/" and app.config["DATA_DIR"] is not None:
            from dashboard.core import settings
            if not settings.get(connection(), "setup.done", False):
                return redirect("/setup")
        return None

    def waiting_suggestions() -> int:
        """How many helper suggestions wait for a decision (shown beside "Review" on every page)."""
        if app.config["DATA_DIR"] is None:
            return 0
        if not let_in():
            return 0  # not signed in (for example the "how to get in" page): show nothing about the household
        if not users_sign_in_page.shown():
            return 0
        try:
            if "lists_hidden" not in g:  # a page refused, or opened, before that was worked out (decision 0375)
                leave_out()
            conn = connection()
            return db.kept_read(conn, ("pending_count",), lambda: proposals.pending_count(conn))
        except sqlite3.Error:
            return 0

    def waiting_choices() -> int:
        """How much needs a choice after a sync with another computer (decision 0381), beside "Review" in the menu."""
        if app.config["DATA_DIR"] is None or not let_in() or not users_sign_in_page.shown():
            return 0
        if not sync_link.read(app.config["DATA_DIR"])["computers"]:
            return 0  # no computer is connected, so nothing is looked up
        try:
            if "lists_hidden" not in g:  # as in waiting_suggestions
                leave_out()
            from dashboard.core import sync_merge
            conn = connection()
            return db.kept_read(conn, ("sync_choices",), lambda: sync_merge.waiting_count(conn, g.lists_hidden))
        except sqlite3.Error:
            return 0

    def helpers_with_access() -> int:
        """How many helpers can connect now, shown in the mode badge on every page (decision 0082)."""
        if app.config["DATA_DIR"] is None:
            return 0
        if not let_in() or not users_sign_in_page.shown():
            return 0
        try:
            return connection().execute("SELECT COUNT(*) FROM core__connections WHERE kind = 'program' AND revoked_at IS NULL").fetchone()[0]
        except sqlite3.Error:
            return 0

    def menu_views() -> list[dict]:
        """The household's views for the app menu (decision 0340); none when signed out or before the data is ready."""
        if app.config["DATA_DIR"] is None or not let_in():
            return []
        try:
            if "lists_hidden" not in g:  # as in waiting_suggestions
                leave_out()
            from dashboard.web.my_views_pages import menu_views as listed
            return listed(connection(), registry())
        except sqlite3.Error:
            return []

    def menu() -> dict:
        """The menu on the left (decision 0374); no areas are named to a browser that was not
        opened by the shortcut, to nobody signed in, or before the data is ready."""
        here = request.path
        found = {"areas": [], "area": side_menu.area_of(here), "here": here}
        if app.config["DATA_DIR"] is None or not users_sign_in_page.shown() or not let_in():  # a paired device has them too (0387)
            return found
        try:
            if "lists_hidden" not in g:  # a page refused or built early still leaves out what this person may not see (decision 0375)
                leave_out()
            shown = users_owners.without(registry(), g.get("lists_hidden", set()))
            if g.get("lists_hidden"):  # an area called the same as a list this person may not see is not named; any other keeps its place (0387)
                every = records.build_registry(app.config["LOADED"])
                hidden_areas = {every[t].module.name for t in g.lists_hidden
                                if t in every and display.table_title(every[t]) == every[t].module.title}
                shown = {t: i for t, i in shown.items() if i.module.name not in hidden_areas}
            found["areas"] = side_menu.areas(shown)
        except sqlite3.Error:
            pass
        return found

    def pin_href(tile: str) -> str:
        """The "Pin to a view" link for a tile, coming back to this page afterwards (decision 0341)."""
        from dashboard.web.my_view_tiles import pin_href as link
        return link(tile, request.full_path.rstrip("?"))

    @app.context_processor
    def shared_values():
        # A device that is not paired is never given the page token, even on an error page (decision 0377).
        token = app.config["CSRF_TOKEN"] if let_in() or not tls_pages.other_device() else ""
        return {"csrf_token": token, "device": g.get("device"), "devices_open": tls_pages.is_open(), "syncs": sync_link.main_computer(app.config["DATA_DIR"]) is not None, "version": __version__, "review_count": waiting_suggestions() + waiting_choices(),
                "helper_count": helpers_with_access(), "menu_views": menu_views(), "side_menu": menu(), "pin_href": pin_href,
                "signed_in": g.get("signed_in")}

    def connection():
        if "db" not in g:
            # Each request's connection passes the data file's gate, so a restore can wait until none is open
            # before it swaps the file (decision 0079).
            path = database_path(app.config["DATA_DIR"])
            gate = db.gate(path)
            gate.enter()
            try:
                g.db = db.connect(path)
            except BaseException:
                gate.leave()
                raise
            g.db_gate = gate
            users_sign_in_page.name_in_history(g.db)  # a connection opened again in the same request too (0369)
            if g.get("lists_hidden"):  # and what this person may not see is left out of it too (0375)
                users_owners.shade(g.db, g.lists_hidden, request.method in ("GET", "HEAD"))
            if request.method in ("GET", "HEAD"):  # a page that only shows reads a setting or record once (0199)
                db.keep_reads(g.db)
        return g.db

    def release_connection():
        """Close this request's connection now, instead of at the end of the request."""
        conn, gate = g.pop("db", None), g.pop("db_gate", None)
        if conn is not None:
            db.forget_reads(conn)
            conn.close()
        if gate is not None:
            gate.leave()

    app.config["CONNECT"] = connection
    app.config["LET_IN"] = let_in
    app.config["RELEASE"] = release_connection

    def viewer() -> users_owners.Viewer:
        """Who this request is for (decision 0375): the person signed in, or for a connection the person it belongs to.
        While sign-in is off nobody in particular, who sees all that is the household's: in most homes, everything."""
        if request.path.startswith("/api/v1/"):
            return users_owners.Viewer(g.helper.owner) if g.get("helper") else users_owners.EVERYONE
        person = g.get("signed_in")
        return users_owners.Viewer(person["uid"]) if person else users_owners.EVERYONE

    def leave_out() -> None:
        """Before anything is read: work out which lists this request may not see, and leave them out of everything its
        connection reads (decision 0375). Every page and route then asks `registry`, which leaves them out too."""
        conn = connection()
        g.lists_hidden = users_owners.hidden(conn, records.build_registry(app.config["LOADED"]), viewer())
        users_owners.shade(conn, g.lists_hidden, request.method in ("GET", "HEAD"))

    def every_list() -> dict:
        """Every list of every part loaded, switched on or not, that this request may see (decision 0375)."""
        return users_owners.without(records.build_registry(app.config["LOADED"]), g.get("lists_hidden", set()))

    app.config["VIEWER"], app.config["LEAVE_OUT"], app.config["LISTS_FOR_REQUEST"] = viewer, leave_out, every_list

    def registry():
        """Tables of the modules that are switched on, worked out once per request, without the lists this request may
        not see (decision 0375)."""
        if "registry" not in g:
            loaded = app.config["LOADED"]
            if loaded and app.config["DATA_DIR"] is not None:
                from dashboard.core import settings
                on, sorting = settings.enabled_and_food_sorting(connection())
                loaded = records.switched_on(loaded, on)
            g.registry = records.build_registry(loaded)
            if loaded and app.config["DATA_DIR"] is not None:  # columns only some households use (decision 0406)
                g.registry = records.as_household_uses(g.registry, {"food_sorting": sorting})
            g.registry = users_owners.without(g.registry, g.get("lists_hidden", set()))
        return g.registry

    app.config["REGISTRY_FOR_REQUEST"] = registry

    @app.teardown_appcontext
    def close_connection(_error):
        release_connection()

    @app.get("/start")
    def start():
        return render_template("start.html"), 403

    @app.get("/")
    def home():
        from dashboard.web import arrange_pages, landing
        from dashboard.web.home import cards_at_level
        if app.config["DATA_DIR"] is not None and landing.should_leave_home(request):  # decision 0336
            from dashboard.core import settings
            where = landing.address(settings.landing_choice(connection()), registry())
            if where is not None:
                return redirect(where)
        context = home_context()
        context["cards"] = cards_at_level(context["cards"])  # only what this person's detail level shows (decision 0379)
        arranging = request.args.get("mode") == "arrange" and bool(context["cards"])  # Arrange Home (0153)
        return render_template("home.html", layout=arrange_pages.lay_out_home(connection(), context["cards"])
                               if context["cards"] else None, arranging=arranging, **context)

    @app.get("/open")
    def open_launch_page():
        """Where the Dashboard+ button leads (decision 0374): the page the household chose to open on (0336), or Home.
        Looked up only when pressed, so no page asks the data file for it."""
        if app.config["DATA_DIR"] is None:
            return redirect("/")
        from dashboard.core import settings
        from dashboard.web import landing
        return redirect(landing.address(settings.landing_choice(connection()), registry()) or "/")

    def home_context() -> dict:
        """What Home shows, and its cards in today's order (decision 0153); Arrange Home's presses read it too."""
        groups, attention, last_backup, asked, my_home, to_do = [], None, None, [], None, None
        week = None  # This week at a glance (decision 0179)
        plan_count = None  # planned doses today, set when Home is drawn with records and the choice is on (decision 0348)
        my_views = []
        daily_cards = []  # food put out today, one line per pet (decision 0110)
        data_alert = None  # Is my data healthy?: only when something is wrong (decision 0382)
        to_tidy = 0  # codes and full numbers saved before decision 0141, waiting on Tidy sensitive details
        if app.config["DATA_DIR"] is not None:
            last_backup = backups.latest(app.config["DATA_DIR"])
        if app.config["DATA_DIR"] is not None and registry():
            from dashboard.web.home import home_groups
            from dashboard.web.sheets import available_sheets
            conn = connection()
            groups = home_groups(registry(), records.Records(conn, registry()).count, available_sheets(registry()))
            low, getting_low = watch.low_and_getting_low(conn, registry())
            attention = {"low": low, "getting_low": getting_low, "expiring": watch.expiring(conn, registry()),
                         "supplies": watch.supplies(conn, registry()),
                         "gaps": watch.gaps(conn, registry()),
                         "late": watch.late_orders(conn, registry(), app.config["TODAY"]()),
                         "weights": [w for w in weight_watch.lines(conn, registry()) if not w.stopped]}
            attention["first"] = watch.look_first(attention["expiring"], attention["late"], attention["supplies"], low)
            from dashboard.core.outcomes import keep_cover, keep_low  # kept for later months (decisions 0235, 0236)
            everything = not g.get("lists_hidden")  # kept counts are of everything, never of what one person sees (0375)
            if everything:
                keep_cover(conn, attention["supplies"], app.config["TODAY"]())
                keep_low(conn, registry(), attention["low"], app.config["TODAY"]())
            asked, covered = questions.look(conn, registry(), today=app.config["TODAY"]())
            from dashboard.core.outcomes import keep_looked_at  # today's counts, kept for later (decision 0237)
            if everything:
                keep_looked_at(conn, covered, app.config["TODAY"]())
            from dashboard.web.home_setup import summary
            my_home = summary(conn, registry())
            from dashboard.web.checklist import home_summary
            to_do = home_summary(conn, registry(), app.config["TODAY"]())
            from dashboard.web.home_week import week_glance
            week = week_glance(conn, registry(), app.config["TODAY"]())
            from dashboard.web.daily_pages import home_cards
            daily_cards = home_cards(conn, registry(), app.config["NOW"]() if app.config.get("NOW") else None)
            plan_count = None  # the optional count of planned doses today, off until chosen (decision 0348)
            from dashboard.core import settings as household_settings
            if household_settings.household_choice(conn, "plan_count") == "on":
                from dashboard.web.home_plan_count import line as plan_count_line
                plan_count = plan_count_line(conn, registry(), app.config["NOW"]() if app.config.get("NOW") else None)
            if not g.get("lists_hidden"):  # the check is of the whole data file, so it is for someone who sees every list
                from dashboard.core import integrity
                data_alert = integrity.alert(conn, app.config["DATA_DIR"], registry(), app.config["TODAY"]())
            from dashboard.core import tidy
            to_tidy = tidy.waiting(records.Records(conn, registry()))
            from dashboard.web.my_views_pages import home_cards  # views pinned on Home (decision 0155)
            my_views = home_cards(conn, registry(), app.config["LOADED"], app.config["TODAY"]())
        from dashboard.web.setup import backup_report
        from dashboard.web.home import home_cards as cards_of_home
        tables = [t for group in groups for t in group["main"] + group["more"]]
        suggestions = waiting_suggestions()
        from dashboard.core.outcomes import measures  # Month by month (decision 0185): one quiet link on Home
        month_by_month = bool(groups) and bool(measures(registry()))
        from dashboard.core.analysis import measures as comparable  # Compare two measures (decision 0215)
        compare = bool(groups) and len(comparable(registry())) > 0
        noticed = None
        if compare and app.config["DATA_DIR"] is not None:  # Noticed in your records on Home (decision 0225)
            from dashboard.web.chart_noticed import found as noticed_found
            noticed = noticed_found(connection(), registry(), app.config["TODAY"]())
        last_month = None
        if groups and app.config["DATA_DIR"] is not None:  # Last month in your records on Home (decision 0242)
            from dashboard.web.outcome_month import last_month as worked_out
            last_month = worked_out(connection(), registry(), app.config["TODAY"]())
        cards = cards_of_home(tables=tables, suggestions=suggestions, asked=asked, to_do=to_do,
                              daily_cards=daily_cards, my_home=my_home, attention=attention, groups=groups,
                              my_views=my_views, week=week, noticed=noticed, last_month=last_month,
                              plan_count=plan_count)
        offered, viewer = 0, app.config["VIEWER"]()
        if viewer.uid is not None:  # a list somebody asks this person to take over (decision 0383)
            from dashboard.core import users_offers
            lists = app.config["LISTS_FOR_REQUEST"]()
            offered = len(users_offers.waiting(connection(), getattr(lists, "every", lists), viewer))
        return {"offered": offered, "month_by_month": month_by_month, "compare": compare, "report": report, "groups": groups, "attention": attention, "last_backup": last_backup,
                "backup": backup_report(app.config["DATA_DIR"]), "suggestions": suggestions, "asked": asked,
                "review_words": REVIEW_WORDS, "cards": cards, "to_tidy": to_tidy, "data_alert": data_alert,
                "my_home": my_home}  # None when Set up my home is off; the welcome notice reads it (decision 0270)

    app.config["HOME_CONTEXT"] = home_context

    @app.get("/attention")
    def attention_page():
        conn, tables = connection(), registry()
        from dashboard.core.shopping import tables as shopping_tables  # the Shopping list (decision 0177)
        from dashboard.web.country_pack_pages import view as pack_view  # the pack's water amount (decision 0193)
        from dashboard.core import settings as household_settings
        days = household_settings.household_choice(conn, "go_back_days")  # the optional nudge, off until chosen (0350)
        visits = watch.go_back_open(conn, tables, app.config["TODAY"](), int(days)) if days != "off" else []
        low, getting_low = watch.low_and_getting_low(conn, tables)
        expiring, supplies = watch.expiring(conn, tables), watch.supplies(conn, tables)
        late = watch.late_orders(conn, tables, app.config["TODAY"]())
        return render_template("attention.html", dated=watch.by_urgency(expiring),  # grouped by when (decision 0413)
                               first=watch.look_first(expiring, late, supplies, low), go_back_words=watch.go_back_words(watch.go_back_counts(visits)),
                               go_back_lines=watch.go_back_lines(visits),  # each with its own Dismiss (0385)
                               go_back_href=f"/t/{watch.GO_BACK_TABLE}", go_back_said=request.args.get("go_back"),
                               go_back_ids=",".join(i for i in request.args.get("ids", "").split(",") if i.isdigit()),
                               low=low, getting_low=getting_low,
                               late=late,
                               shopping=shopping_tables(tables)[1] is not None,
                               expiring=expiring, supplies=supplies,
                               gaps=watch.gaps(conn, tables), household=watch.household(conn, tables),
                               weights=[w for w in weight_watch.lines(conn, tables) if not w.stopped],
                               weight_said=request.args.get("weight"),
                               weight_pet=request.args.get("pet", type=int),
                               weight_key=request.args.get("episode", ""),
                               asked=questions.next_up(conn, tables, limit=3, today=app.config["TODAY"]()),
                               review_words=REVIEW_WORDS,
                               country_pack=pack_view(conn, app.config["TODAY"]()))

    @app.get("/close")
    def close_page():
        return render_template("close.html", token=shutdown_token)

    @app.get("/api/ping")
    def ping():
        return jsonify(ok=True, version=__version__, run=launching.run_mark(app.config["SESSION_KEY"]))

    def unsaved_change() -> str | None:
        """Why the program is not closed yet: encrypted records are written whole to the drive, and if the last change
        could not be (the drive is full, unplugged or read-only) closing would drop it. Tried once more here; None when
        everything is on the drive."""
        store = db.store_for(database_path(app.config["DATA_DIR"]))
        if store is None or not store.unsaved:
            return None
        try:
            store.save()
        except db.DatabaseError as error:
            return str(error)
        return None

    @app.post("/api/shutdown")
    def shutdown():
        supplied = request.headers.get("X-Shutdown-Token") or request.form.get("token", "")
        if not hmac.compare_digest(supplied, shutdown_token):
            abort(403)
        if request.form and request.form.get("anyway") != "1" and app.config["DATA_DIR"] is not None:
            problem = unsaved_change()  # encrypted records whose last change is not on the drive yet (decision 0398)
            if problem:
                return render_template("close.html", token=shutdown_token, problem=problem)
        on_shutdown()
        if request.form:
            return render_template("closed.html")
        return jsonify(ok=True)

    @app.post("/report")
    def save_report():
        path = write_report(app.config["DATA_DIR"])
        return render_template("report.html", path=path)

    from dashboard.web.api import helper_api
    from dashboard.web.checklist import checklist_pages
    from dashboard.web.export_page import export_pages
    from dashboard.web.sharing_page import sharing_pages
    from dashboard.web.settings_usefulness_page import usefulness_pages
    from dashboard.web.csv_import import imports
    from dashboard.web.helper_settings import helper_settings
    from dashboard.web.home_setup import home_setup
    from dashboard.web.pages import pages
    from dashboard.web.questions import question_pages
    from dashboard.web.restore import restore_pages
    from dashboard.web.receipt_line import line_pages
    from dashboard.web.review import review_pages
    from dashboard.web.setup import setup_pages
    from dashboard.web.sheets import sheet_pages
    app.register_blueprint(pages)
    app.register_blueprint(sheet_pages)
    app.register_blueprint(setup_pages)
    from dashboard.web.settings_tiles_page import tile_pages  # Settings as tiles (decision 0389)
    app.register_blueprint(tile_pages)
    app.register_blueprint(home_setup)
    app.register_blueprint(helper_settings)
    app.register_blueprint(export_pages)
    from dashboard.web.units_custom_page import conversion_pages  # My own conversions (decision 0383)
    app.register_blueprint(conversion_pages)
    app.register_blueprint(sharing_pages)
    app.register_blueprint(usefulness_pages)
    from dashboard.web.who_uses_page import who_uses_pages  # Who uses Dashboard Plus (decision 0309)
    app.register_blueprint(who_uses_pages)
    from dashboard.web.settings_detail_page import detail_pages  # How much you see: the detail level (decision 0379)
    app.register_blueprint(detail_pages)
    from dashboard.web.settings_text_size_page import text_size_pages  # Text size (decision 0391)
    app.register_blueprint(text_size_pages)
    from dashboard.web.read_edit_page import read_edit_pages  # Read or Edit for the whole app (decision 0382)
    app.register_blueprint(read_edit_pages)
    from dashboard.web.integrity_page import integrity_pages  # Is my data healthy? (decision 0382)
    app.register_blueprint(integrity_pages)
    from dashboard.web.users_owners_page import owner_pages  # Who sees each list, and Groups (decision 0375)
    app.register_blueprint(owner_pages)
    from dashboard.web.users_shares_page import share_pages  # Shared with me, and What I share (decision 0378)
    app.register_blueprint(share_pages)
    from dashboard.web.users_password_page import password_pages  # one password per person (decision 0367)
    app.register_blueprint(password_pages)
    app.register_blueprint(users_sign_in_page.sign_in_pages)  # sign-in on a shared device (decision 0369)
    app.register_blueprint(tls_pages.tls_pages)  # Other devices at home (decision 0377)
    from dashboard.web.sync_page import sync_pages  # Sync between the household's computers (decision 0381)
    app.register_blueprint(sync_pages)
    from dashboard.web.encryption_page import encryption_pages  # encrypted records and the Emergency Kit (decision 0376)
    app.register_blueprint(encryption_pages)
    from dashboard.web.users_approval_page import approval_pages  # the second approval (decision 0368)
    app.register_blueprint(approval_pages)
    from dashboard.web.sensitive_page import sensitive_pages  # What is sensitive (decision 0351)
    app.register_blueprint(sensitive_pages)
    app.register_blueprint(imports)
    app.register_blueprint(review_pages)
    app.register_blueprint(line_pages)
    app.register_blueprint(restore_pages)
    app.register_blueprint(helper_api)
    app.register_blueprint(question_pages)
    from dashboard.web.weight_watch_pages import weight_watch_pages  # Stop telling me about this weight (0183)
    app.register_blueprint(weight_watch_pages)
    from dashboard.web.go_back_pages import go_back_pages  # Dismiss the Go back by line, with Undo (0350)
    app.register_blueprint(go_back_pages)
    app.register_blueprint(checklist_pages)
    from dashboard.web.seasonal_pages import seasonal_pages  # seasonal checklists under This month (decision 0188)
    app.register_blueprint(seasonal_pages)
    from dashboard.web.country_pack_pages import country_pack_pages  # country packs (decision 0193)
    app.register_blueprint(country_pack_pages)
    from dashboard.web.moves_pages import moves_pages  # one reminder per policy (decision 0117)
    app.register_blueprint(moves_pages)
    from dashboard.web.chart_pages import chart_pages
    app.register_blueprint(chart_pages)
    from dashboard.web.daily_pages import daily_pages
    app.register_blueprint(daily_pages)
    from dashboard.web.calendar_pages import calendar_pages  # month calendars (decision 0119)
    app.register_blueprint(calendar_pages)
    from dashboard.web.bar_pages import bar_pages  # bars over time (decision 0124)
    app.register_blueprint(bar_pages)
    from dashboard.web.chart_analysis import analysis_pages  # Compare two measures (decision 0215)
    import dashboard.web.chart_smooth  # noqa: F401  (before registering) Smoothed over N days, a page on the same blueprint (decision 0355)
    app.register_blueprint(analysis_pages)
    from dashboard.web.chart_noticed import noticed_pages  # Noticed in your records (decision 0221)
    app.register_blueprint(noticed_pages)
    from dashboard.web.bar_compare_pages import compare_pages  # compare two things: food and weight (decision 0151)
    app.register_blueprint(compare_pages)
    from dashboard.web.compare_month_pages import compare_month_pages  # fuel and distance by month (decision 0197)
    app.register_blueprint(compare_month_pages)
    from dashboard.web.bar_question_pages import question_pages  # "Do you know why?" on food and weight (0171)
    app.register_blueprint(question_pages)
    from dashboard.web.timeline_pages import timeline_pages  # one record's timeline (decision 0126)
    app.register_blueprint(timeline_pages)
    from dashboard.web.recent_pages import recent_pages  # Recent activity (decision 0338)
    app.register_blueprint(recent_pages)
    from dashboard.web.timeline_clinic import clinic_pages  # a page for each clinic or doctor (decision 0330)
    app.register_blueprint(clinic_pages)
    from dashboard.web.plan_change import plan_change  # change a plan from a day on (decision 0349)
    app.register_blueprint(plan_change)
    from dashboard.web.whats_new_page import whats_new_pages  # What's new in 2.0 (decision 0388)
    app.register_blueprint(whats_new_pages)
    from dashboard.web.help_page import help_pages  # Help, short pages one task each (decision 0189)
    app.register_blueprint(help_pages)
    from dashboard.web.bring_in import bring_in_pages  # earlier entries from a spreadsheet (decision 0137)
    app.register_blueprint(bring_in_pages)
    from dashboard.web.receipt_pages import receipt_pages  # Bring in a receipt, typed or pasted (decision 0170)
    app.register_blueprint(receipt_pages)
    from dashboard.web.shopping_pages import shopping_pages  # the Shopping list (decision 0177)
    app.register_blueprint(shopping_pages)
    from dashboard.web.ledger_pages import ledger_pages  # Money: accounts, balances and a month (decision 0147)
    app.register_blueprint(ledger_pages)
    from dashboard.web.ledger_import import ledger_import_pages  # Money: bring in a bank file (decision 0150)
    app.register_blueprint(ledger_import_pages)
    from dashboard.web.ledger_plans import ledger_plan_pages  # Money: monthly plans (decision 0154)
    app.register_blueprint(ledger_plan_pages)
    from dashboard.web.ledger_money_back import ledger_money_back_pages  # Money: linked money back (decision 0161)
    app.register_blueprint(ledger_money_back_pages)
    from dashboard.web.ledger_year import ledger_year_pages  # Money: a year in Money (decision 0172)
    app.register_blueprint(ledger_year_pages)
    from dashboard.web.drills import drill_pages
    app.register_blueprint(drill_pages)
    from dashboard.web.exit_sketch import exit_pages
    app.register_blueprint(exit_pages)
    from dashboard.web.all_modules_pages import all_modules_pages  # All modules, the header's grid button (decision 0337)
    app.register_blueprint(all_modules_pages)
    from dashboard.web.stock_pages import stock_pages  # Stock: Needs action, By place, By category, Table (decision 0412)
    app.register_blueprint(stock_pages)
    from dashboard.web.samples_page import sample_pages  # Sample records (decision 0411)
    app.register_blueprint(sample_pages)
    from dashboard.web.tidy_pages import tidy_pages  # Tidy sensitive details (decision 0141)
    app.register_blueprint(tidy_pages)
    from dashboard.web.erase_page import erase_pages  # Erase for good, one deleted record at a time (decision 0335)
    app.register_blueprint(erase_pages)
    from dashboard.web.arrange_pages import arrange_pages  # Arrange this page (decision 0149)
    app.register_blueprint(arrange_pages)
    from dashboard.web.my_views_pages import my_views_pages  # My views (decision 0155)
    app.register_blueprint(my_views_pages)
    from dashboard.web.outcome_pages import outcome_pages  # Month by month (decision 0185)
    app.register_blueprint(outcome_pages)
    from dashboard.web.outcome_month import outcome_month  # What your records did (decision 0223)
    app.register_blueprint(outcome_month)

    def for_helpers() -> bool:
        return request.path.startswith("/api/v1/")

    @app.errorhandler(400)
    def bad_request(_error):
        if for_helpers():
            return api_error(400, "bad_request", "This request could not be read. Check the fields and try again.")
        return render_template("error.html", message="That form had expired. Go back, reload the page and try again."), 400

    @app.errorhandler(403)
    def forbidden(_error):
        if for_helpers():
            return api_error(403, "forbidden", "This request was refused because it did not come from this computer.")
        return render_template("error.html", message="This request was refused because it did not come from this computer."), 403

    @app.errorhandler(404)
    def not_found(_error):
        if for_helpers():
            # An address no route answers (decision 0191): say so, and where the real ones are listed. A table or
            # record a helper may not use is answered in api.py, the same for "not given" and "not there" (0074).
            return api_error(404, "not_found", UNKNOWN_HELPER_ADDRESS)
        return render_template("error.html", message="That page does not exist."), 404

    @app.after_request
    def private_pages(response):
        # Household pages are private: never kept in the browser's cache, never shown inside another site.
        response.headers.setdefault("Cache-Control", "no-store")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        # "same-origin" tells other sites nothing about where a link came from, yet lets our own forms say
        # they came from here. With "no-referrer" current browsers send "Origin: null" and every save is refused.
        response.headers.setdefault("Referrer-Policy", "same-origin")
        return response

    def wrong_method(error) -> str:
        """Which methods this address takes, from our own routes, never the method that was sent (decision 0191)."""
        taken = sorted(set(getattr(error, "valid_methods", None) or []) - {"HEAD", "OPTIONS"})
        if not taken:
            return "That is not a way to use this address. " + ROUTES_LISTED
        return f"This address takes only {' or '.join(taken)}. " + ROUTES_LISTED

    @app.errorhandler(HTTPException)
    def refused(error):
        if for_helpers():
            code = {405: "method_not_allowed", 413: "too_large", 415: "needs_json"}.get(error.code, "refused")
            message = {413: "This request is too large. Send fewer suggestions at a time.",
                       405: wrong_method(error)}.get(error.code, "That request was refused.")
            return api_error(error.code or 400, code, message)
        # Ordinary refusals (wrong method, bad request) are not crashes: no error report, the right code.
        # The web library's own sentences ("The method is not allowed for the requested URL") never reach a person (0396).
        own = error.description if error.description != type(error).description else None
        return render_template("error.html", message=own or REFUSED_WORDS.get(error.code, REFUSED_WORDS[None])), error.code

    @app.errorhandler(Exception)
    def unexpected(error):
        log.exception("Unexpected error", exc_info=error)
        if for_helpers():
            return api_error(500, "server_error", "Something went wrong. Nothing was changed.")
        # A damaged file, a full or locked drive and the like are said as they are, with what to do (decision 0398); a
        # message written for the household (PlainError) is shown as it is. Nothing here names the database program.
        if isinstance(error, (sqlite3.Error, OSError)):
            error = db.explain(error, database_path(app.config["DATA_DIR"] or "."))
        if isinstance(error, PlainError):
            return render_template("error.html", can_report=True, message=str(error)), 500
        return render_template("error.html", can_report=True,
                               message="Something went wrong. Your data is safe. "
                                       "You can save a report to share with whoever helps you."), 500

    return app


def write_report(data_dir: Path | None) -> Path | None:
    """Save a short report (version, system and the end of the log) to share for help.

    The log records what the program did, never the values people typed.
    """
    if data_dir is None:
        return None
    log_path = Path(data_dir) / "logs" / "dashboard.log"
    tail = ""
    if log_path.exists():
        lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
        tail = "\n".join(lines[-200:])
    reports = Path(data_dir) / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    path = reports / f"report-{datetime.now():%Y%m%d-%H%M%S}.txt"
    path.write_text(
        f"Dashboard Plus {__version__}\nSystem: {platform.system()} {platform.release()}\n"
        f"Python: {platform.python_version()}\n\nRecent log:\n{tail}\n", encoding="utf-8")
    return path
