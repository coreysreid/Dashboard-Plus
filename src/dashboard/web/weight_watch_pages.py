"""Stop telling me about this one (decision 0183): a pressed button that stops one weight line for the crossing it is about, and Undo."""
from __future__ import annotations

from urllib.parse import urlencode

from flask import Blueprint, abort, redirect, request

from dashboard.core import records, weight_watch
from dashboard.web.bar_pages import _store

weight_watch_pages = Blueprint("weight_watch_pages", __name__)


def _pet(store: records.Records, pet_id: int):
    """The table that declares the watch and the pet's row, or a plain 404."""
    for info in store.registry.values():
        if info.table.weight_watch:
            try:
                return info, store.get(info.name, pet_id)
            except records.RecordNotFound:
                abort(404)
    abort(404)


def _back(pet_id: int, said: str, key: str = "") -> str:
    return "/attention?" + urlencode({"weight": said, "pet": pet_id, **({"episode": key} if key else {})}) + "#weights"


@weight_watch_pages.post("/weight-watch/<int:pet_id>/stop")
def stop(pet_id):
    """Stop the line for this crossing only: the household's own press, with the session check. A later crossing, or
    a changed bound, is a new episode and is told again."""
    store = _store()
    info, _ = _pet(store, pet_id)
    key = request.form.get("key", "")
    current = next((line for line in weight_watch.lines(store.conn, store.registry) if line.pet_id == pet_id), None)
    if current is None or not current.key or current.key != key or current.stopped:
        return redirect(_back(pet_id, "stale"), 303)
    store.update(info.name, pet_id, {info.table.weight_watch["stopped"]: key})
    return redirect(_back(pet_id, "stopped", key), 303)


@weight_watch_pages.post("/weight-watch/<int:pet_id>/undo")
def undo(pet_id):
    """Put the line back, only if it is still the same crossing that was stopped."""
    store = _store()
    info, pet = _pet(store, pet_id)
    column = info.table.weight_watch["stopped"]
    key = request.form.get("key", "")
    if not key or pet[column] != key:
        return redirect(_back(pet_id, "stale"), 303)
    store.update(info.name, pet_id, {column: None})
    return redirect(_back(pet_id, "undone"), 303)
