"""A page for each clinic or doctor (decision 0330): the visits where they were seen, newest first, as an equal table, with who was seen only after a pressed Show."""
from __future__ import annotations

from flask import Blueprint, abort, current_app, render_template

from dashboard.core import dates, records
from dashboard.web import display

clinic_pages = Blueprint("clinic_pages", __name__)

VISITS = "person_visits__visits"
ROLES = "people__roles"
CLINIC_ROLES = ("doctor", "dentist")  # a person with one of these in Who to call has the page's link without a visit
LIMIT = 100  # the newest visits listed; the visits list has the rest
EMPTY = "Nothing in visits yet."
PRIVATE_WORDS = "Private history — press Show to see who was seen, on that page only."


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]())


def _is_clinic(store: records.Records, person_id: int) -> bool:
    """A professional, or someone listed as a doctor or dentist in Who to call."""
    person = store.conn.execute("SELECT relationship FROM people__people WHERE id = ?", (person_id,)).fetchone()
    if person is not None and person[0] == "professional":
        return True
    if ROLES in store.registry:
        marks = ",".join("?" for _ in CLINIC_ROLES)
        return store.conn.execute(f"SELECT 1 FROM {ROLES} WHERE deleted_at IS NULL AND person = ? AND role IN ({marks})",
                                  (person_id, *CLINIC_ROLES)).fetchone() is not None
    return False


def record_panel(store: records.Records, info, record: dict) -> dict | None:
    """On a clinic's or doctor's own page in People: a card that links to their visits page, with no private word
    in it; None for anyone else or when Doctor and other visits is switched off."""
    if info.name != "people__people" or VISITS not in store.registry or record.get("deleted_at"):
        return None
    if not _is_clinic(store, record["id"]):
        return None
    return {"title": "Visits here", "href": f"/clinic/{record['id']}",
            "words": "The visits where they were seen, newest first."}


def visit_link(store: records.Records, info, record: dict | None) -> dict | None:
    """On a visit's own page, which is shown only after Show: a link to the page of the clinic or doctor chosen."""
    if info.name != VISITS or not record or record.get("seen_by") in (None, "") or record.get("deleted_at"):
        return None
    return {"href": f"/clinic/{record['seen_by']}", "words": "See every visit where they were seen"}


def view(store: records.Records, person_id: int, show: bool) -> dict:
    style = dates.household_style(store.conn)
    people = store.registry["people__people"]
    name = display.display_name(people, store.get("people__people", person_id), store)
    where = "FROM " + VISITS + " WHERE deleted_at IS NULL AND seen_by = ?"
    total = store.conn.execute(f"SELECT COUNT(*) {where}", (person_id,)).fetchone()[0]
    rows = []
    if show and total:
        for row in store.conn.execute(f"SELECT id, day, person {where} ORDER BY day DESC, id DESC LIMIT ?",
                                      (person_id, LIMIT)).fetchall():
            try:
                who = display.display_name(people, store.get("people__people", row["person"], include_deleted=True), store)
            except records.RecordNotFound:
                who = "Someone no longer in People"
            rows.append({"day": dates.show(row["day"], style), "who": who, "href": f"/t/{VISITS}/{row['id']}"})
    return {"name": name, "id": person_id, "total": total, "rows": rows, "show": show,
            "can_show": bool(total) and not show, "more": max(total - len(rows), 0) if show else 0,
            "empty": EMPTY if not total else None, "private_words": PRIVATE_WORDS,
            "count_words": f"{total:,} visit{'s' if total != 1 else ''} recorded."}


def _page(person_id: int, show: bool):
    store = _store()
    if VISITS not in store.registry:
        abort(404)
    try:
        store.get("people__people", person_id)
    except records.RecordNotFound:
        abort(404)
    page = view(store, person_id, show)
    return render_template("clinic_timeline.html", title=f"Visits where {page['name']} was seen", view=page,
                           person_href=f"/t/people__people/{person_id}")


@clinic_pages.get("/clinic/<int:person_id>")
def clinic_page(person_id):
    return _page(person_id, show=False)


@clinic_pages.post("/clinic/<int:person_id>")
def show_clinic_page(person_id):
    """Show (decisions 0121 and 0123): a pressed button with the session check, never an address, so no bookmark
    opens who was seen."""
    return _page(person_id, show=True)
