"""Build the Flask web application and its local-only protections."""
from __future__ import annotations

import hmac
import logging
import platform
import secrets
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Callable

from flask import Flask, abort, g, jsonify, redirect, render_template, request, session
from werkzeug.exceptions import HTTPException

from dashboard import __version__
from dashboard.core import backups, db, ownership, proposals, questions, records, users, watch, weight_watch
from dashboard.core.startup import database_path
from dashboard.web import display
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
# The Content-Security-Policy sent on every response (decision 0139). Scripts run only from this program's own
# /static/ files. Styles may also be inline, because pages carry style attributes and small style blocks.
CONTENT_SECURITY_POLICY = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                           "img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'self'; "
                           "frame-ancestors 'none'")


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
    app.jinja_env.globals["module_icon"] = module_icon  # each area's outline beside its name on Home (decision 0169)
    app.config["PORT"] = None  # set by the server once it knows its port
    app.config["SESSION_KEY"] = session_key or secrets.token_urlsafe(32)
    app.config["CSRF_TOKEN"] = secrets.token_urlsafe(32)
    app.config["DATA_DIR"] = Path(data_dir) if data_dir else None
    app.config["EXTRA_BACKUP_DIR"] = Path(extra_backup_dir) if extra_backup_dir else None
    app.config["REPORT"] = report
    app.config["LOADED"] = report.loaded if report else []
    app.config["HELPER_REQUESTS_PER_MINUTE"] = REQUESTS_PER_MINUTE  # tests may lower it (decision 0074)
    app.config[QUEUE_LIMIT_KEY] = proposals.MAX_WAITING  # suggestions per helper waiting on Review (decision 0085)
    app.config["TODAY"] = date.today  # what day it is for questions coming back; tests may set another day
    # Sign-in (decision 0310): Flask's signed cookie holds who is signed in. Its key is made at the first start and kept
    # in the data folder, never in the data file, so no export, sync or backup holds it.
    from dashboard.core import users_sign_in
    app.secret_key = users_sign_in.secret_key(data_dir) if data_dir else secrets.token_bytes(32)
    app.config.update(SESSION_COOKIE_NAME="dashboard_sign_in", SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Strict")

    def allowed_hosts() -> set[str]:
        port = app.config["PORT"]
        return {f"127.0.0.1:{port}", f"localhost:{port}"}

    @app.before_request
    def only_this_computer():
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
        cookie = request.cookies.get(SESSION_COOKIE, "")
        if not hmac.compare_digest(cookie, app.config["SESSION_KEY"]):
            return redirect("/start")
        # Every write from a page needs this page's own token. Only /api/v1/ is exempt, because it has no pages
        # or cookies: it checks a helper's key instead (above).
        if request.method == "POST":
            supplied = request.form.get("_csrf", "")
            if not hmac.compare_digest(supplied, app.config["CSRF_TOKEN"]):
                abort(400)
        # Sign-in (decision 0310): who is signed in, if anyone; while it is on, every page but sign-in and help needs
        # a person. While it is off nothing changes, unless someone chose to sign in.
        if app.config["DATA_DIR"] is not None:
            stopped = sign_in_gate()
            if stopped is not None:
                return stopped
        # Until the first-run questions are answered, the home page leads to them.
        if request.path == "/" and app.config["DATA_DIR"] is not None:
            from dashboard.core import settings
            if not settings.get(connection(), "setup.done", False):
                return redirect("/setup")
        return None

    def sign_in_gate():
        """Read who is signed in (no question while nobody is, two with a cookie), end a session after its time without use, send a
        first PIN to Choose your own PIN, and while sign-in is on send everyone not signed in to Sign in."""
        from dashboard.web.sign_in_page import SIGN_IN_FREE, gate
        g.sign_in_on = users_sign_in.is_on(app.config["DATA_DIR"])  # a file in the data folder, no question asked
        person, ended = None, False
        if "uid" in session:
            conn = connection()
            person = users_sign_in.session_person(conn, session.get("uid"), session.get("v"))
            moment = int(users_sign_in.now().timestamp())
            seen = session.get("seen")
            if person is not None and (not isinstance(seen, int) or moment - seen > users_sign_in.IDLE_MINUTES * 60):
                person, ended = None, True
            if person is None:
                session.clear()
            elif moment - seen > 60:  # written back at most once a minute, so most pages send no new cookie
                session["seen"] = moment
        free = request.path in SIGN_IN_FREE or request.path == "/help" or request.path.startswith("/help/")
        if person is not None:
            g.signed_in = person
            signed_in_history(connection())
        return gate(person, g.sign_in_on, free, ended)

    def signed_in_history(conn) -> None:
        """While a person is signed in, every history line this request writes as "person" is kept as user:<uid>
        (decision 0310). A temporary trigger on this request's connection only; the record's own source stays
        "person", so nothing a helper or another computer reads changes."""
        person = g.get("signed_in")
        if person is None:
            return
        actor = users.ACTOR_PREFIX + person["uid"]
        if not users.ACTOR.match(actor):
            return
        conn.execute(f"CREATE TEMP TRIGGER IF NOT EXISTS signed_in_history AFTER INSERT ON main.core__audit "
                     f"WHEN NEW.actor = 'person' BEGIN UPDATE core__audit SET actor = '{actor}' "
                     f"WHERE id = NEW.id; END")
        # Decision 0311: what they make in a health, private or Money list is theirs, and while sign-in is on they
        # see only their own records there (and a child's they care for). Nothing is hidden while it is off.
        ownership.attach(conn, person["uid"])
        if g.get("sign_in_on"):
            ownership.hide(conn, registry(), person["uid"])

    def waiting_suggestions() -> int:
        """How many helper suggestions wait for a decision (shown beside "Review" on every page)."""
        if app.config["DATA_DIR"] is None:
            return 0
        if not hmac.compare_digest(request.cookies.get(SESSION_COOKIE, ""), app.config["SESSION_KEY"]):
            return 0  # not signed in (for example the "how to get in" page): show nothing about the household
        if g.get("sign_in_on") and g.get("signed_in") is None:
            return 0  # sign-in is on and nobody is signed in (decision 0310): nothing about the household
        try:
            conn = connection()
            return db.kept_read(conn, ("pending_count",), lambda: proposals.pending_count(conn))
        except sqlite3.Error:
            return 0

    def helpers_with_access() -> int:
        """How many helpers can connect now, shown in the mode badge on every page (decision 0082)."""
        if app.config["DATA_DIR"] is None:
            return 0
        if not hmac.compare_digest(request.cookies.get(SESSION_COOKIE, ""), app.config["SESSION_KEY"]):
            return 0
        if g.get("sign_in_on") and g.get("signed_in") is None:
            return 0
        try:
            return connection().execute("SELECT COUNT(*) FROM core__helpers WHERE revoked_at IS NULL").fetchone()[0]
        except sqlite3.Error:
            return 0

    @app.context_processor
    def shared_values():
        return {"csrf_token": app.config["CSRF_TOKEN"], "version": __version__, "review_count": waiting_suggestions(),
                "helper_count": helpers_with_access(), "signed_in": g.get("signed_in"),
                # Decision 0312: offers waiting for this person's yes, read with whom they see (no question of its own)
                "waiting_yes": ownership.waiting(g.get("db"))}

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
            signed_in_history(g.db)  # a connection opened again later in the request keeps the person (0310)
            if request.method in ("GET", "HEAD"):  # a page that only shows reads a setting or record once (0199)
                db.keep_reads(g.db)
        return g.db

    def release_connection():
        """Close this request's connection now, instead of at the end of the request."""
        conn, gate = g.pop("db", None), g.pop("db_gate", None)
        if conn is not None:
            db.forget_reads(conn)
            ownership.forget(conn)
            conn.close()
        if gate is not None:
            gate.leave()

    app.config["CONNECT"] = connection
    app.config["RELEASE"] = release_connection

    def registry():
        """Tables of the modules that are switched on, worked out once per request."""
        if "registry" not in g:
            loaded = app.config["LOADED"]
            if loaded and app.config["DATA_DIR"] is not None:
                from dashboard.core import settings
                on = settings.enabled_modules(connection())
                loaded = [m for m in loaded if m.name in on]
                while True:  # a module whose required module is switched off is off too
                    names = {m.name for m in loaded}
                    kept = [m for m in loaded if all(r in names for r in m.requires)]
                    if len(kept) == len(loaded):
                        break
                    loaded = kept
            g.registry = records.build_registry(loaded)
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
        from dashboard.web import arrange_pages
        context = home_context()
        arranging = request.args.get("mode") == "arrange" and bool(context["cards"])  # Arrange Home (0153)
        return render_template("home.html", layout=arrange_pages.lay_out_home(connection(), context["cards"])
                               if context["cards"] else None, arranging=arranging, **context)

    def home_context() -> dict:
        """What Home shows, and its cards in today's order (decision 0153); Arrange Home's presses read it too."""
        groups, attention, last_backup, asked, my_home, to_do = [], None, None, [], None, None
        week = None  # This week at a glance (decision 0179)
        my_views = []
        daily_cards = []  # food put out today, one line per pet (decision 0110)
        to_tidy = 0  # codes and full numbers saved before decision 0141, waiting on Tidy sensitive details
        if app.config["DATA_DIR"] is not None:
            last_backup = backups.latest(app.config["DATA_DIR"])
        if app.config["DATA_DIR"] is not None and registry():
            from dashboard.web.home import home_groups
            from dashboard.web.sheets import available_sheets
            conn = connection()
            groups = home_groups(registry(), records.Records(conn, registry()).count, available_sheets(registry()))
            attention = {"low": watch.running_low(conn, registry()), "expiring": watch.expiring(conn, registry()),
                         "supplies": watch.supplies(conn, registry()),
                         "gaps": watch.gaps(conn, registry()),
                         "weights": [w for w in weight_watch.lines(conn, registry()) if not w.stopped]}
            from dashboard.core.outcomes import keep_cover, keep_low  # kept for later months (decisions 0235, 0236)
            keep_cover(conn, attention["supplies"], app.config["TODAY"]())
            keep_low(conn, registry(), attention["low"], app.config["TODAY"]())
            asked, covered = questions.look(conn, registry(), today=app.config["TODAY"]())
            from dashboard.core.outcomes import keep_looked_at  # today's counts, kept for later (decision 0237)
            keep_looked_at(conn, covered, app.config["TODAY"]())
            from dashboard.web.home_setup import summary
            my_home = summary(conn, registry())
            from dashboard.web.checklist import home_summary
            to_do = home_summary(conn, registry(), app.config["TODAY"]())
            from dashboard.web.home_week import week_glance
            week = week_glance(conn, registry(), app.config["TODAY"]())
            from dashboard.web.daily_pages import home_cards
            daily_cards = home_cards(conn, registry(), app.config["NOW"]() if app.config.get("NOW") else None)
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
                              my_views=my_views, week=week, noticed=noticed, last_month=last_month)
        return {"month_by_month": month_by_month, "compare": compare, "report": report, "groups": groups, "attention": attention, "last_backup": last_backup,
                "backup": backup_report(app.config["DATA_DIR"]), "suggestions": suggestions, "asked": asked,
                "review_words": REVIEW_WORDS, "cards": cards, "to_tidy": to_tidy,
                "my_home": my_home}  # None when Set up my home is off; the welcome notice reads it (decision 0270)

    app.config["HOME_CONTEXT"] = home_context

    @app.get("/attention")
    def attention_page():
        conn, tables = connection(), registry()
        from dashboard.core.shopping import tables as shopping_tables  # the Shopping list (decision 0177)
        from dashboard.web.country_pack_pages import view as pack_view  # the pack's water amount (decision 0193)
        return render_template("attention.html", low=watch.running_low(conn, tables),
                               shopping=shopping_tables(tables)[1] is not None,
                               expiring=watch.expiring(conn, tables), supplies=watch.supplies(conn, tables),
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
        return jsonify(ok=True, version=__version__)

    @app.post("/api/shutdown")
    def shutdown():
        supplied = request.headers.get("X-Shutdown-Token") or request.form.get("token", "")
        if not hmac.compare_digest(supplied, shutdown_token):
            abort(403)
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
    app.register_blueprint(home_setup)
    app.register_blueprint(helper_settings)
    app.register_blueprint(export_pages)
    app.register_blueprint(sharing_pages)
    app.register_blueprint(usefulness_pages)
    from dashboard.web.who_uses_page import who_uses_pages  # Who uses Dashboard Plus (decision 0309)
    app.register_blueprint(who_uses_pages)
    from dashboard.web.share_people_page import share_people_pages  # Sharing between people (decision 0312)
    app.register_blueprint(share_people_pages)
    from dashboard.web.sign_in_page import sign_in_pages  # sign-in with a name and a PIN (decision 0310)
    app.register_blueprint(sign_in_pages)
    app.register_blueprint(imports)
    app.register_blueprint(review_pages)
    app.register_blueprint(line_pages)
    app.register_blueprint(restore_pages)
    app.register_blueprint(helper_api)
    app.register_blueprint(question_pages)
    from dashboard.web.weight_watch_pages import weight_watch_pages  # Stop telling me about this weight (0183)
    app.register_blueprint(weight_watch_pages)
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
    from dashboard.web.tidy_pages import tidy_pages  # Tidy sensitive details (decision 0141)
    app.register_blueprint(tidy_pages)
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
        return render_template("error.html", message=error.description or "That request was refused."), error.code

    @app.errorhandler(Exception)
    def unexpected(error):
        log.exception("Unexpected error", exc_info=error)
        if for_helpers():
            return api_error(500, "server_error", "Something went wrong. Nothing was changed.")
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
