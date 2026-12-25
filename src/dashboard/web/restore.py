"""Settings, Backups: the list of backups, a preview of one, putting it back, and Undo restore."""
from __future__ import annotations

from datetime import datetime

from flask import Blueprint, current_app, g, has_app_context, redirect, render_template, request, url_for

from dashboard.core import backups, dates, db, encryption, encryption_store, records, restore, sync_link
from dashboard.errors import PlainError
from dashboard.web.daily_pages import clock_text
from dashboard.web.display import table_title

restore_pages = Blueprint("restore", __name__)


def _folders() -> dict:
    return restore.folders(current_app.config["DATA_DIR"], current_app.config["EXTRA_BACKUP_DIR"],
                           current_app.config["CONNECT"]())


def _earlier() -> dict | None:
    """What to say about a Mac's second copies in the earlier hidden folder (decision 0327), or None."""
    found = restore.earlier_copies(current_app.config["EXTRA_BACKUP_DIR"], current_app.config["CONNECT"]())
    if found is None:
        return None
    second = backups.status(current_app.config["DATA_DIR"]).get("second", {})
    return dict(found, problem=second.get("reason") if second.get("state") == "failed" else None)


def _tracks() -> dict:
    return restore.known_tracks(current_app.config["LOADED"])


def _style() -> str:
    """The household's date order (decision 0052), read once per request; day first outside a request."""
    if not has_app_context():
        return dates.DAY_FIRST
    if "backup_date_style" not in g:
        g.backup_date_style = dates.household_style(current_app.config["CONNECT"]())
    return g.backup_date_style


def when(moment: datetime | str | None, style: str | None = None) -> str:
    """A time the way the backup pages show it, in the household's date order with the year in words, so two
    copies are never confused (decision 0186): 18 November 2026 at 2:35 pm, or November 18, 2026 at 2:35 pm."""
    if isinstance(moment, str):
        try:
            moment = datetime.fromisoformat(moment)
        except ValueError:
            return moment
    if not moment:
        return ""
    return f"{dates.long(moment.date(), style or _style())} at {clock_text(moment)}"


def size(count: int) -> str:
    """A file size in words a household knows: 84 KB, 1.2 MB."""
    if count < 1024 * 1024:
        return f"{max(1, round(count / 1024))} KB"
    return f"{count / (1024 * 1024):.1f} MB"


def _undo_offer() -> dict | None:
    found = restore.journal(current_app.config["DATA_DIR"])
    if not found:
        return None
    source = found.get("from", {}) if isinstance(found.get("from"), dict) else {}
    kept, off = found.get("kept_as_today"), found.get("people_kept_off")
    return {"at": when(found.get("restored_at")), "made": when(source.get("made")),
            "where": restore.PLACES.get(source.get("place"), ""),
            "kept": kept if isinstance(kept, int) and not isinstance(kept, bool) else 0,  # decision 0307
            "people_off": off if isinstance(off, int) and not isinstance(off, bool) else 0}  # decision 0309


def _copy_or_404(place: str, name: str):
    copy = restore.get(_folders(), place, name)
    if copy is None:
        return None, (render_template("error.html", message="That backup could not be found. It may have been "
                                                            "removed. Go back to the list of backups."), 404)
    return copy, None


@restore_pages.get("/settings/backups")
def backup_list():
    copies = [restore.check(c, _tracks()) for c in restore.find(_folders())]
    others = restore.other_folders(current_app.config["EXTRA_BACKUP_DIR"], current_app.config["CONNECT"]())
    return render_template("restore_list.html", copies=copies, others=others, when=when, size=size, undo=_undo_offer(),
                           earlier=_earlier(), kept=request.args.get("kept") == "1")


def _preview(copy, problem: str | None = None, status: int = 200):
    restore.check(copy, _tracks(), full=True)
    rows = []
    if copy.usable:
        registry = current_app.config["LISTS_FOR_REQUEST"]()  # only the lists this person may see (decision 0375)
        then = restore.copy_counts(copy, list(registry))
        now = restore.counts(current_app.config["CONNECT"](), list(registry))
        for name, info in registry.items():
            if now.get(name) or then.get(name):
                rows.append({"title": table_title(info), "area": info.module.title, "now": now.get(name) or 0,
                             "then": then.get(name), "differs": (then.get(name) or 0) != (now.get(name) or 0)})
        rows.sort(key=lambda r: (r["area"].lower(), r["title"].lower()))
    return render_template("restore_preview.html", copy=copy, rows=rows, when=when, size=size,
                           problem=problem, undo=_undo_offer(), sign_in_on=g.get("sign_in_on"), encrypted_now=_encrypted_now(),
                           lists_hidden=bool(g.get("lists_hidden")),
                           connected=bool(sync_link.read(current_app.config["DATA_DIR"])["computers"])), status


def _encrypted_now() -> bool:
    return db.store_for(current_app.config["DATA_DIR"] / "dashboard.db") is not None


@restore_pages.get("/settings/backups/<place>/<name>")
def preview(place: str, name: str):
    copy, missing = _copy_or_404(place, name)
    return missing or _preview(copy)


@restore_pages.post("/settings/backups/<place>/<name>/open")
def open_copy(place: str, name: str):
    """A copy encrypted with other keys, opened with its own password and Secret Key (decision 0376)."""
    copy, missing = _copy_or_404(place, name)
    if missing:
        return missing
    try:
        encryption_store.type_keys(copy.path, request.form.get("password", "")[:250],
                                   encryption.read_secret(request.form.get("secret", "")[:250]))
    except PlainError as error:
        return _preview(copy, problem=str(error), status=422)
    return redirect(url_for("restore.preview", place=place, name=name))


@restore_pages.post("/settings/backups/<place>/<name>/restore")
def put_back(place: str, name: str):
    copy, missing = _copy_or_404(place, name)
    if missing:
        return missing
    if copy.encrypted != _encrypted_now() and request.form.get("encryption_seen") != "yes":  # decision 0376
        return _preview(copy, problem="Tick the box about encryption first. Nothing was changed.", status=409)
    current_app.config["RELEASE"]()  # this page's own connection must not hold the data file open
    try:
        restore.restore(current_app.config["DATA_DIR"], copy, current_app.config["LOADED"],
                        seen=request.form.get("seen", ""))
    except restore.RestoreError as error:
        return _preview(copy, problem=str(error), status=409)
    return redirect(url_for("restore.restored"))


@restore_pages.get("/settings/backups/restored")
def restored():
    offer = _undo_offer()
    if offer is None:
        return redirect(url_for("restore.backup_list"))
    return render_template("restore_done.html", undone=False, undo=offer, problem=None)


@restore_pages.post("/settings/backups/undo")
def undo():
    current_app.config["RELEASE"]()
    try:
        entry = restore.undo(current_app.config["DATA_DIR"], current_app.config["LOADED"])
    except restore.RestoreError as error:
        return render_template("restore_done.html", undone=False, undo=_undo_offer(), problem=str(error)), 409
    return render_template("restore_done.html", undone=True, undo=None, problem=None,
                           kept=entry.get("kept_as_today") or 0, people_off=entry.get("people_kept_off") or 0)


@restore_pages.post("/settings/backups/keep")
def keep():
    restore.dismiss(current_app.config["DATA_DIR"])
    return redirect(url_for("restore.backup_list", kept="1"))
