"""Opening encrypted records (decision 0376): the one page there is while they are locked, and the switch in front of the program that shows it at the start, after Lock now and after some minutes without use."""
from __future__ import annotations

import hmac
import logging
import secrets
import threading
import time
from pathlib import Path

from flask import Flask, abort, jsonify, redirect, render_template, request

from dashboard import __version__, launching
from dashboard.core import db, encryption, encryption_store
from dashboard.errors import PlainError

log = logging.getLogger("dashboard.encryption")
LOOK_EVERY = 15  # seconds between looks at how long the records have gone unused
LONGEST = 250
DAMAGED = ("The data file is damaged, so the password cannot open it. Nothing was changed. Close Dashboard Plus. In your data "
           "folder, rename dashboard.db to old-dashboard.db. Then copy the newest file from the backups folder into the "
           "data folder, name the copy dashboard.db, and open Dashboard Plus again. The same password and Secret Key open it.")


class Front:
    """What the web server talks to: the program itself while the records are open, and the page that asks for the
    password while they are not. For a household without encryption it only passes requests on."""

    def __init__(self, data_dir: Path, build, prepare, shutdown_token: str, on_shutdown, session_key: str,
                 keys_dir: Path | None = None) -> None:
        self.data_dir, self.keys_dir, self.port = Path(data_dir), keys_dir, None
        self._build, self._prepare = build, prepare
        self._turning = threading.Lock()  # one unlock or lock at a time, which also slows down guesses
        self._door = self._after_open = None
        self.used = time.monotonic()
        self.asking = locked_app(self, shutdown_token, on_shutdown, session_key)
        self.app = self.asking

    def __call__(self, environ, start_response):
        return self.app(environ, start_response)

    def show(self, app) -> None:
        """From now on, `app` answers. Its own uses are noted, those of paired devices too, but not a connection's or
        a script's file, or records would never look unused."""
        inner = app.wsgi_app

        def noted(environ, start_response):
            if not environ.get("PATH_INFO", "").startswith(("/api/", "/static/")):
                self.used = time.monotonic()
            return inner(environ, start_response)
        app.wsgi_app = noted
        app.config["FRONT"] = self
        self._door, self.used, self.app = app.config["DOOR"], time.monotonic(), app

    def start(self, stopping: threading.Event, after_open) -> None:
        """Open the door for other devices, if there is one, and watch for records left unused."""
        self._after_open = after_open
        if self._door is not None:
            self._door.start()
        threading.Thread(target=self._watch, args=(stopping,), daemon=True).start()

    def stop(self) -> None:
        if self._door is not None:
            self._door.stop()

    # ----- open and lock --------------------------------------------------------------------------------------

    def unlock(self, password: str, secret_typed: str, remember: bool) -> None:
        """Open the records with what was typed, or with the Secret Key remembered on this computer."""
        with self._turning:
            if self.app is not self.asking:
                return
            head = encryption_store.head_of(self.data_dir)
            kept = encryption.remembered(self.keys_dir, head.lock.id) if head and not secret_typed.strip() else None
            secret = kept or encryption.read_secret(secret_typed)
            store = encryption_store.unlock(self.data_dir, password, secret)
            try:
                with store.one_step():  # an update is written whole or not at all
                    report = self._prepare()
                app = self._build(report)
            except BaseException:
                db.set_store(store.path, None)
                store.close()
                raise
            if remember and self.keys_dir is not None and kept is None:
                try:
                    encryption.remember(self.keys_dir, store.lock.id, secret)
                except OSError:
                    log.warning("The Secret Key could not be remembered on this computer")
            self.show(app)
            log.info("The encrypted records were opened")
        if self._after_open is not None:
            self._door.start()
            threading.Thread(target=self._then, daemon=True).start()

    def _then(self) -> None:
        try:
            self._after_open()
        except Exception:  # noqa: BLE001 - a failed backup is reported in Settings
            log.exception("The backup after opening could not be made")

    def lock(self) -> None:
        """Save, forget the keys and ask for the password again. If anything cannot be saved, the records stay open."""
        with self._turning:
            if self.app is self.asking or not encryption_store.is_on(self.data_dir):
                return
            app, self.app = self.app, self.asking
            try:
                encryption_store.lock(self.data_dir, 5)
            except BaseException:
                self.app = app
                raise
            door, self._door = self._door, None
            log.info("The encrypted records were locked")
        if door is not None:
            door.stop()

    def _watch(self, stopping: threading.Event) -> None:
        while not stopping.wait(LOOK_EVERY):
            try:
                self.lock_if_unused()
            except Exception as error:  # noqa: BLE001 - looked at again in a moment
                log.warning("The records could not be locked yet (%s)", type(error).__name__)

    def lock_if_unused(self) -> bool:
        """Lock when the household chose a time and nobody has opened a page for that long."""
        store = db.store_for(self.data_dir / "dashboard.db")
        if store is None or self.app is self.asking:
            return False
        conn = store.connect()
        try:
            minutes = encryption_store.idle_minutes(conn)
        finally:
            conn.close()
        if not minutes or time.monotonic() - self.used < minutes * 60:
            return False
        self.lock()
        return True


def locked_app(front: Front, shutdown_token: str, on_shutdown, session_key: str) -> Flask:
    """The only pages there are while the records are locked. They say nothing about the household, and keep the same
    rules as the program: this computer, this browser, a page token, and no other website."""
    from dashboard.web.app import CONTENT_SECURITY_POLICY, SESSION_COOKIE
    app = Flask(__name__)
    csrf = secrets.token_urlsafe(32)
    app.jinja_env.globals["how_to_open"] = launching.how_to_open  # in this system's words (decision 0386)
    app.config.update(CSRF_TOKEN=csrf, MAX_CONTENT_LENGTH=64 * 1024)

    def page(step: str = "unlock", problem: str | None = None, status: int = 200):
        try:
            head = encryption_store.head_of(front.data_dir)
        except encryption.EncryptionError as error:
            head, problem = None, problem or (DAMAGED if isinstance(error, encryption.Damaged) else str(error))
        kept = head is not None and encryption.remembered(front.keys_dir, head.lock.id) is not None
        return render_template("unlock.html", step=step, problem=problem, csrf_token=csrf, version=__version__, kept=kept,
                               kit=head.lock.id[:8].upper() if head else None, can_remember=front.keys_dir is not None,
                               token=shutdown_token, keys_dir=front.keys_dir), status

    @app.before_request
    def only_this_browser():
        here = {f"127.0.0.1:{front.port}", f"localhost:{front.port}"}
        if request.host not in here:
            abort(403)
        if request.path in ("/api/ping", "/api/shutdown") or request.path.startswith("/static/"):
            return None
        if request.path.startswith("/api/"):
            return jsonify(error={"code": "locked", "message": "The household's records are locked. Somebody has to type "
                                  "the password in Dashboard Plus first."}), 503
        origin = request.headers.get("Origin")
        if request.method == "POST" and origin and origin.split("://", 1)[-1] not in here:
            abort(403)
        key = request.args.get("key")
        if key is not None and hmac.compare_digest(key.encode(), session_key.encode()):
            response = redirect("/unlock")
            response.set_cookie(SESSION_COOKIE, session_key, httponly=True, samesite="Strict")
            return response
        if key is not None or not hmac.compare_digest(request.cookies.get(SESSION_COOKIE, "").encode(), session_key.encode()):
            return page("start", status=403)
        if request.method == "POST" and not hmac.compare_digest(request.form.get("_csrf", "").encode(), csrf.encode()):
            if request.path == "/unlock":
                return page(problem="This page had been open too long. Type the password again.", status=400)
            return page(problem="Your records were locked before that was saved. Open them and enter it again.", status=409)
        return None

    @app.get("/api/ping")
    def ping():
        return jsonify(ok=True, version=__version__, run=launching.run_mark(session_key))

    @app.post("/api/shutdown")
    def shutdown():
        supplied = request.headers.get("X-Shutdown-Token") or request.form.get("token", "")
        if not hmac.compare_digest(supplied.encode(), shutdown_token.encode()):
            abort(403)
        on_shutdown()
        return page("closed") if request.form else jsonify(ok=True)

    @app.get("/close")
    def close():
        return page("close")

    @app.get("/unlock")
    def ask():
        return page()

    @app.post("/unlock")
    def answer():
        try:
            front.unlock(request.form.get("password", "")[:LONGEST], request.form.get("secret", "")[:LONGEST],
                         request.form.get("remember") == "yes")
        except encryption.Damaged:
            return page(problem=DAMAGED, status=422)
        except PlainError as error:
            return page(problem=str(error), status=422)
        except Exception:  # noqa: BLE001 - never a stack trace, and the records are as they were
            log.exception("The records could not be opened")
            return page(problem="Something went wrong while opening the records. Nothing was changed. Close Dashboard Plus "
                                "and open it again.", status=500)
        return redirect("/")

    @app.route("/", defaults={"_path": ""}, methods=["GET", "POST"])
    @app.route("/<path:_path>", methods=["GET", "POST"])
    def anything_else(_path):
        return redirect("/unlock")

    @app.after_request
    def private_pages(response):
        response.headers.update({"Cache-Control": "no-store", "X-Frame-Options": "DENY", "Referrer-Policy": "same-origin",
                                 "Content-Security-Policy": CONTENT_SECURITY_POLICY, "X-Content-Type-Options": "nosniff"})
        return response

    return app
