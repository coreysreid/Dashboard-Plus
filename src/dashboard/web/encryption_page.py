"""Settings, Encryption (decision 0376): turn it on with the Emergency Kit printed first, a new password, the kit again, lock now or when unused, remember the Secret Key here, the backups, and turn it off."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from dashboard.core import dates, db, encryption, encryption_store as store_, restore, settings, users_password as passwords
from dashboard.errors import PlainError
from dashboard.web import display, users_sign_in_page as signing

encryption_pages = Blueprint("encryption_pages", __name__)
KIT_MINUTES = 30  # how long a kit that was made waits to be confirmed
LONGEST = passwords.MOST + 50
CLOSE_FIRST = ("The Secret Key did not match the paper, so nothing was encrypted yet. Type the last group of five letters and "
               "numbers from the printed kit.")
GONE = "That Emergency Kit was not finished in time, so its Secret Key was thrown away. Nothing was encrypted. Start again, and tear up the old paper."
UNDERSTAND = "Tick that you understand what losing both means. Nothing was changed."
OWNERS_ONLY = "Only an owner, with their own password, can do that. Nothing was changed."
WRONG_PASSWORD = "That is not the password your records are encrypted with. Nothing was changed."
DONE = {"on": "Your records are encrypted. Keep the Emergency Kit somewhere safe, away from this computer.",
        "off": "Encryption is off. Your records are an ordinary file again, which anyone who has the data folder can read. The Emergency Kit no longer opens anything new.",
        "password": "The password was changed, here and for the backups listed on this computer. The Secret Key and the Emergency Kit stay the same.",
        "idle": "Saved.", "remember": "The Secret Key is remembered on this computer.",
        "forget": "The Secret Key is no longer remembered. You will type it from the Emergency Kit next time.",
        "copies": "The backups were encrypted.", "stopped": "Nothing was encrypted. Tear up the paper if you printed it."}
WORDS = {"encryption_on": "turned encryption on", "encryption_off": "turned encryption off",
         "encryption_password": "changed the password for the encrypted records",
         "encryption_kit": "showed the Emergency Kit again"}


def _conn():
    return current_app.config["CONNECT"]()


def _data():
    return current_app.config["DATA_DIR"]


def _keys_dir():
    return current_app.config.get("KEYS_DIR")


def _store():
    """The open encrypted records, or None when encryption is off."""
    return db.store_for(_data() / "dashboard.db")


def _folders() -> list:
    """Every folder with this household's backups, the hidden one an earlier Mac version used included."""
    conn, extra = _conn(), current_app.config["EXTRA_BACKUP_DIR"]
    found = list(restore.folders(_data(), extra, conn).values())
    earlier = restore.earlier_copies(extra, conn)
    second = restore._folder_id(extra, conn)
    return list(dict.fromkeys([*found, *([earlier["folder"]] if earlier else []), *([extra / second] if second else [])]))


def _owner_says_yes(password: str = "owner_password") -> None:
    """While sign-in is on, only an owner changes any of this; turning it on asks for an owner's own password too, once
    one has it (as in decision 0377)."""
    if not signing.owner_or_off():
        raise store_.EncryptionError(OWNERS_ONLY)
    asked = passwords.approvers(_conn()) if password else []
    if asked:
        by = request.form.get("by", "")[:64]
        if by not in [p["uid"] for p in asked]:
            raise store_.EncryptionError(OWNERS_ONLY)
        passwords.check(_conn(), by, request.form.get(password, "")[:LONGEST])


def _checked(field: str = "current") -> bytes:
    """The Secret Key, once an owner may ask and the password in `field` has been checked."""
    _owner_says_yes("")
    store = _store()
    if store is None:
        raise store_.EncryptionError(store_.NOT_ON)
    try:
        return store.check(request.form.get(field, "")[:LONGEST])
    except store_.WrongKeys:
        raise store_.EncryptionError(WRONG_PASSWORD) from None


def _page(problem: str | None = None, status: int = 200):
    conn, store = _conn(), _store()
    style = dates.household_style(conn)
    history = [{"at": dates.show(dates.saved_day(h["at"]), style), "who": display.actor_text(h["actor"], conn),
                "what": WORDS.get(h["action"], "made a change")} for h in store_.history(conn)]
    failed = request.args.get("failed", type=int) or 0
    return render_template(
        "setup_encryption.html", on=store is not None, approvers=passwords.approvers(conn), me=signing.me(),
        may=signing.owner_or_off(), least=passwords.LEAST, history=history, problem=problem, failed=failed,
        plain=len(store_.plain_copies(_folders())) if store else 0, idle=store_.idle_minutes(conn),
        idle_choices=store_.IDLE_CHOICES, front=current_app.config.get("FRONT") is not None,
        can_remember=_keys_dir() is not None, keys_dir=_keys_dir(),
        remembered=store is not None and encryption.remembered(_keys_dir(), store.lock.id) is not None,
        done=DONE.get(request.args.get("done", ""))), status


def _kit(secret: bytes, key_id: str, mode: str, problem: str | None = None, status: int = 200):
    """The Emergency Kit, in this one reply only: never in an address, a file or the log."""
    return render_template(
        "setup_encryption_kit.html", secret=encryption.show_secret(secret), kit=key_id[:8].upper(), mode=mode, minutes=KIT_MINUTES,
        printed=dates.long(current_app.config["TODAY"](), dates.household_style(_conn())), problem=problem,
        can_remember=_keys_dir() is not None, keys_dir=_keys_dir()), status


def _done(word: str, failed: int = 0):
    return redirect(url_for("encryption_pages.page", done=word, **({"failed": failed} if failed else {})))


def _refused(error):
    return _page(str(error), 422)


def _waiting():
    """The keys made a moment ago whose kit is being printed, or None."""
    made = current_app.config.get("ENCRYPTION_MADE")
    if made is not None and datetime.now(timezone.utc) - made.at > timedelta(minutes=KIT_MINUTES):
        made = current_app.config["ENCRYPTION_MADE"] = None
    return made


# ----- pages of a program whose records were locked, or could not be saved, a moment ago ------------------------------

@encryption_pages.app_errorhandler(db.LockedError)
def locked(error):
    if request.path.startswith("/api/"):
        from dashboard.web.api import api_error
        return api_error(503, "locked", str(error))
    return redirect("/unlock")


@encryption_pages.app_errorhandler(store_.NotSaved)
def not_saved(error):
    if request.path.startswith("/api/"):
        from dashboard.web.api import api_error
        return api_error(503, "not_saved", "The household's records could not be saved just now. Try again later.")
    return render_template("error.html", message=str(error)), 507


@encryption_pages.get("/unlock")
def already_open():
    return redirect("/")


# ----- the page -------------------------------------------------------------------------------------------------------

@encryption_pages.get("/settings/encryption")
def page():
    return _page()


@encryption_pages.post("/settings/encryption/start")
def start():
    """Make the keys and show the kit. Nothing is encrypted until the paper has been checked."""
    try:
        _owner_says_yes()
        if _store() is not None:
            raise store_.EncryptionError(store_.ALREADY_ON)
        if request.form.get("understand") != "yes":
            raise store_.EncryptionError(UNDERSTAND)
        password = passwords.check_new(request.form.get("password", "")[:LONGEST], request.form.get("again", "")[:LONGEST])
        made = store_.make_keys(password)
    except PlainError as error:
        return _refused(error)
    current_app.config["ENCRYPTION_MADE"] = made
    return _kit(made.secret, made.lock.id, "new", status=201)


@encryption_pages.post("/settings/encryption/on")
def turn_on():
    made = _waiting()
    if made is None:
        return _refused(GONE)
    if not signing.owner_or_off():
        return _refused(OWNERS_ONLY)
    typed = "".join(ch for ch in request.form.get("last", "").upper() if ch.isalnum()).translate(encryption.LOOKALIKES)
    if request.form.get("kept") != "yes" or typed != encryption.show_secret(made.secret)[-5:]:
        return _kit(made.secret, made.lock.id, "new", CLOSE_FIRST, 422)
    folders = _folders()
    current_app.config["RELEASE"]()  # this page's own connection must not hold the data file open
    try:
        store = store_.turn_on(_data(), made)
    except PlainError as error:
        return _refused(error)
    current_app.config["ENCRYPTION_MADE"] = None
    failed = store_.encrypt_copies(store, folders)[1]
    if request.form.get("remember") == "yes":
        try:
            _remember(store, made.secret)
        except PlainError as error:
            return _refused(error)
    return _done("on", failed)


@encryption_pages.post("/settings/encryption/stop")
def stop():
    current_app.config["ENCRYPTION_MADE"] = None
    return _done("stopped")


@encryption_pages.post("/settings/encryption/password")
def new_password():
    try:
        _checked()
        password = passwords.check_new(request.form.get("password", "")[:LONGEST], request.form.get("again", "")[:LONGEST])
        _store().new_password(password)
        with db.transaction(_conn()):
            store_.note(_conn(), "encryption_password")
    except PlainError as error:
        return _refused(error)
    return _done("password", store_.encrypt_copies(_store(), _folders())[1])


@encryption_pages.post("/settings/encryption/kit")
def kit_again():
    try:
        secret = _checked()
        with db.transaction(_conn()):
            store_.note(_conn(), "encryption_kit")
    except PlainError as error:
        return _refused(error)
    return _kit(secret, _store().lock.id, "again")


@encryption_pages.post("/settings/encryption/off")
def turn_off():
    try:
        _checked()
        folders = _folders()
        current_app.config["RELEASE"]()
        store = store_.turn_off(_data(), request.form.get("current", "")[:LONGEST])
    except PlainError as error:
        return _refused(error)
    encryption.forget(_keys_dir(), store.lock.id)
    return _done("off", store_.decrypt_copies(store, folders)[1])


@encryption_pages.post("/settings/encryption/copies")
def copies():
    if _store() is None or not signing.owner_or_off():
        return _refused(OWNERS_ONLY if _store() else store_.NOT_ON)
    return _done("copies", store_.encrypt_copies(_store(), _folders())[1])


@encryption_pages.post("/settings/encryption/idle")
def idle():
    minutes = request.form.get("minutes", type=int)
    if _store() is None or not signing.owner_or_off() or minutes not in store_.IDLE_CHOICES:
        return _refused(OWNERS_ONLY if _store() else store_.NOT_ON)
    settings.put(_conn(), store_.IDLE_SETTING, minutes)
    return _done("idle")


@encryption_pages.post("/settings/encryption/remember")
def remember():
    try:
        if request.form.get("answer") == "forget":
            _owner_says_yes("")
            if _store() is not None:
                encryption.forget(_keys_dir(), _store().lock.id)
            return _done("forget")
        _remember(_store(), _checked())
    except PlainError as error:
        return _refused(error)
    return _done("remember")


def _remember(store, secret: bytes) -> None:
    if _keys_dir() is not None:
        try:
            encryption.remember(_keys_dir(), store.lock.id, secret)
        except OSError as error:
            raise store_.EncryptionError("The Secret Key could not be remembered on this computer. Everything else is "
                                         "as you left it.") from error


@encryption_pages.post("/settings/encryption/lock")
def lock_now():
    """Anyone may lock; opening again takes the password."""
    front = current_app.config.get("FRONT")
    if front is None or _store() is None:
        return _refused(store_.NOT_ON)
    current_app.config["RELEASE"]()
    try:
        front.lock()
    except PlainError as error:
        return _refused(error)
    return redirect("/unlock")
