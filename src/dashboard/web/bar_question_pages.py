"""Do you know why? (decision 0171): on the Food and weight card and page, the change noticed in complete weeks with its records and limits, one question with four answers, the answers remembered with Change, Delete and Undo."""
from __future__ import annotations

from decimal import Decimal
from urllib.parse import parse_qsl, urlencode, urlsplit

from flask import Blueprint, abort, redirect, request

from dashboard.core import bars_compare as compare, bars_question as question, dates, records
from dashboard.core.checklist import week_start
from dashboard.web import charts, display
from dashboard.web.bar_pages import _amount, _store, today_for

question_pages = Blueprint("question_pages", __name__)

ANSWER_WORDS = {question.YES: "Yes", question.NO: "No", question.NOT_SURE: "Not sure",
                question.LOOKS_WRONG: "That doesn't look right"}
SAID_WORDS = {
    "saved": "Saved your answer: {answer}. It is on {name}'s timeline, and this question will not be asked again "
             "for these weeks.",
    "looks_wrong": "Saved your answer: That doesn't look right. Check the weeks below: take back a week that was not "
                   "complete, or open a weigh-in to correct it. Once the records change, the question can be asked "
                   "again.",
    "deleted": "Deleted your answer.",
    "undone": "Undone.",
    "need_note": "Nothing was saved. For Yes, write a few words about what happened, or choose Not sure.",
    "too_long": f"Nothing was saved. Keep the note to {question.NOTE_LIMIT} characters or fewer.",
    "refused": "Nothing was saved. The note could not be kept as written; leave out codes, card and account numbers.",
    "stale": "Nothing was saved: the records changed since the question was shown. Here is what they say now.",
}


def _number(value: Decimal) -> Decimal:
    """An average a week, rounded as a person would say it: whole grams, or two places for a small amount."""
    return value.quantize(Decimal(1)) if abs(value) >= 10 else Decimal(charts.number_text(float(value)))


def _weight(row: dict, unit: str) -> str:
    return f"{charts.number_text(float(row['_value']))}{' ' + unit if unit else ''}"


def notice_words(found: question.Notice, name: str, whose: str, style: str) -> list[str]:
    """What the records say changed, with the real numbers and dates, then what they are based on and cannot say."""
    show = lambda day: dates.show(day, style)  # noqa: E731
    before, after = _amount(_number(found.food_before), found.unit), _amount(_number(found.food_after), found.unit)
    weeks = f"{found.half} complete week{'' if found.half == 1 else 's'}"
    if found.food_way == question.SAME:
        food = (f"food put out stayed about the same: an average of {before} a week in the first {weeks} and "
                f"{after} a week in the last {found.half}")
    else:
        food = (f"food put out went {found.food_way}, from an average of {before} a week in the first {weeks} to "
                f"{after} a week in the last {found.half}")
    first = f"{_weight(found.first, found.weight_unit)} on {show(found.first['_day'])}"
    last = f"{_weight(found.last, found.weight_unit)} on {show(found.last['_day'])}"
    if found.weight_way == question.SAME:
        weight = f"{whose} recorded weight stayed about the same: {first} and {last}"
    else:
        weight = f"{whose} recorded weight went {found.weight_way}, from {first} to {last}"
    return [f"Noticed in the records for {name}: in {found.weeks} complete weeks from {show(found.start)} to "
            f"{show(found.end)}, {food}. {weight}.",
            f"Based on {found.weeks} complete weeks and {found.readings} weigh-ins; weeks not checked as complete are "
            f"left out. This does not say why: food put out is not food eaten, and these records cannot tell what "
            f"changed."]


def question_part(store: records.Records, info, subject_id: int, name: str, whose: str, chart_id: str,
                  back: str, weeks_href: str) -> dict:
    """The card's question (or nothing when the records are not enough or nothing changed), the answers already
    given, and what was just done, with Undo where it applies."""
    ask = info.table.compare["ask"]
    holder = question.table(store.registry, info)
    style = dates.household_style(store.conn)
    bars_rule = next(b for b in info.table.bars if b["key"] == info.table.compare["bars"])
    found = question.notice(store.conn, store.registry, info, subject_id, week_start(store.conn),
                            today_for(store, info, bars_rule))
    action = f"/compare/{info.name}/{info.table.compare['key']}"
    notes = []
    for row in question.answers(store.conn, store.registry, info, subject_id):
        notes.append({"id": row["id"], "answer": ANSWER_WORDS.get(row[ask["answer"]], row[ask["answer"]]),
                      "note": row[ask["note"]] or "", "noticed": row[ask["noticed"]] or "",
                      "on": dates.show(row[ask["on"]], style),
                      "weeks": f"{dates.show(row['_from'], style)} to {dates.show(row['_to'], style)}",
                      "edit": f"/t/{holder.name}/{row['id']}?mode=edit"})
    said, undo = None, None
    if request.args.get("subject", type=int) in (None, subject_id) and request.args.get("asked") in SAID_WORDS:
        key = request.args["asked"]
        said = SAID_WORDS[key].format(answer=ANSWER_WORDS.get(request.args.get("answer"), ""), name=name)
        note_id = request.args.get("note", type=int)
        if key in ("saved", "looks_wrong", "deleted") and note_id:
            undo = {"note": note_id, "what": "restore" if key == "deleted" else "delete"}
    words = notice_words(found, name, whose, style) if found else []
    return {"words": words, "action": action, "back": back, "weeks_href": weeks_href, "id": f"{chart_id}-ask",
            "start": found.start.isoformat() if found else "", "end": found.end.isoformat() if found else "",
            "noticed": " ".join(words[:1]), "limit": question.NOTE_LIMIT, "notes": notes, "said": said,
            "undo": undo, "subject_id": subject_id, "name": name}


def _parts(table: str, key: str):
    from dashboard.web.bar_compare_pages import _find
    store = _store()
    info = _find(store.registry, table, key)
    if info is None or question.table(store.registry, info) is None:
        abort(404)
    return store, info, question.table(store.registry, info)


def _back(subject_id: int, **args) -> str:
    """Back to the page the question was on (only this program's own pages), with what happened."""
    wanted = request.form.get("back", "")
    parts = urlsplit(wanted)
    if parts.scheme or parts.netloc or not wanted.startswith("/") or wanted.startswith("//"):
        abort(400)
    anchor = args.pop("anchor", "")
    query = {k: v for k, v in parse_qsl(parts.query) if k not in ("asked", "answer", "note", "subject")}
    return f"{parts.path}?" + urlencode({**query, "subject": subject_id, **args}) + (f"#{anchor}" if anchor else "")


def _subject(store: records.Records, info) -> int:
    bars_rule = compare.parts(store.registry, info)[1]
    subject_id = request.form.get("subject", type=int)
    try:
        store.get(compare.subject_table(info, bars_rule), subject_id or 0)
    except records.RecordNotFound:
        abort(404)
    _back(subject_id)  # a page outside this program is refused before anything is saved
    return subject_id


def _anchor(info, subject_id: int, part: str) -> str:
    return f"compare-{info.name}-{info.table.compare['key']}-{subject_id}-{part}"


@question_pages.post("/compare/<table>/<key>/answer")
def answer(table, key):
    """Save the household's answer to "Do you know why?" for the weeks the question was about: a pressed button with
    the session check, saved by a person, never by a helper. A question that changed meanwhile saves nothing."""
    store, info, holder = _parts(table, key)
    ask = info.table.compare["ask"]
    subject_id = _subject(store, info)
    bars_rule = next(b for b in info.table.bars if b["key"] == info.table.compare["bars"])
    today = today_for(store, info, bars_rule)
    found = question.notice(store.conn, store.registry, info, subject_id, week_start(store.conn), today)
    if found is None or (request.form.get("from"), request.form.get("to")) != (found.start.isoformat(),
                                                                              found.end.isoformat()):
        return redirect(_back(subject_id, asked="stale", anchor=_anchor(info, subject_id, "ask")), 303)
    chosen = request.form.get("answer")
    if chosen not in ANSWER_WORDS:
        abort(400)
    note = " ".join(request.form.get("note", "").split())
    if chosen == question.YES and not note:
        return redirect(_back(subject_id, asked="need_note", anchor=_anchor(info, subject_id, "ask")), 303)
    if len(note) > question.NOTE_LIMIT:
        return redirect(_back(subject_id, asked="too_long", anchor=_anchor(info, subject_id, "ask")), 303)
    subject_info = store.registry[_subject_table(store, info)]
    name = display.display_name(subject_info, store.get(subject_info.name, subject_id), store)
    style = dates.household_style(store.conn)
    from dashboard.web.bar_compare_pages import _fill
    noticed = notice_words(found, name, _fill("{name}'s", name), style)[0]
    try:
        note_id = store.create(holder.name, {ask["per"]: subject_id, ask["on"]: today.isoformat(),
                                             ask["answer"]: chosen, ask["note"]: note or None,
                                             ask["from"]: found.start.isoformat(), ask["to"]: found.end.isoformat(),
                                             ask["noticed"]: noticed})
    except records.ValidationError:
        return redirect(_back(subject_id, asked="refused", anchor=_anchor(info, subject_id, "ask")), 303)
    if chosen == question.LOOKS_WRONG:  # to the weeks, to check them
        from dashboard.web.bar_compare_pages import _link
        return redirect(_link(info, subject_id, asked="looks_wrong", note=note_id) + "#" +
                        _anchor(info, subject_id, "weeks"), 303)
    return redirect(_back(subject_id, asked="saved", answer=chosen, note=note_id,
                          anchor=_anchor(info, subject_id, "notes")), 303)


def _subject_table(store: records.Records, info) -> str:
    return compare.subject_table(info, compare.parts(store.registry, info)[1])


def _note(store: records.Records, info, holder, subject_id: int) -> int:
    """The answer a Delete or Undo names, and only one about this subject."""
    note_id = request.form.get("note", type=int)
    try:
        row = store.get(holder.name, note_id or 0, include_deleted=True)
    except records.RecordNotFound:
        abort(404)
    if row[info.table.compare["ask"]["per"]] != subject_id:
        abort(404)
    return note_id


@question_pages.post("/compare/<table>/<key>/forget")
def forget(table, key):
    """Delete one answer (its history is kept), with Undo. The question may then be asked again."""
    store, info, holder = _parts(table, key)
    subject_id = _subject(store, info)
    note_id = _note(store, info, holder, subject_id)
    try:
        store.delete(holder.name, note_id)
    except records.RecordNotFound:
        abort(404)
    return redirect(_back(subject_id, asked="deleted", note=note_id, anchor=_anchor(info, subject_id, "notes")), 303)


@question_pages.post("/compare/<table>/<key>/undo")
def undo(table, key):
    """Undo the answer just saved (delete it) or just deleted (put it back), with one press."""
    store, info, holder = _parts(table, key)
    subject_id = _subject(store, info)
    note_id = _note(store, info, holder, subject_id)
    what = request.form.get("what")
    row = store.get(holder.name, note_id, include_deleted=True)
    if what == "delete" and not row["deleted_at"]:
        store.delete(holder.name, note_id)
    elif what == "restore" and row["deleted_at"]:
        store.restore(holder.name, note_id)
    elif what not in ("delete", "restore"):
        abort(400)
    return redirect(_back(subject_id, asked="undone", anchor=_anchor(info, subject_id, "notes")), 303)
