"""Noticed in your records (decision 0221): every measure Analysis offers is checked for one clear shift in the last 3 months, allowing for checking them all, and each is asked about, never explained; a note near a shift is asked "Could they be related?" and the answer kept (decision 0224); Home shows a card while one waits (decision 0225); a Yes shows under the note on its record's charts and can be taken back there (decision 0228); a record's first entry, like a new food, is asked about the same way (decision 0268); a reading such as a weight that tended to go up or down over the last 3 months is noticed too (decision 0256)."""
from __future__ import annotations

from datetime import date, timedelta
from urllib.parse import urlencode

from flask import Blueprint, current_app, redirect, render_template, request

from dashboard.core import analysis, dates, outcomes, settings
from dashboard.web.chart_analysis import _choices, change_headline, near_entries, near_notes, note_ask, trend_words

noticed_pages = Blueprint("noticed_pages", __name__)
LOOK_BACK = 365  # the days each measure is checked over: the same "last year" as When it changed
RECENT = 91  # a shift is noticed only when its day is within the last 3 months
SHOWN = 3  # a small budget, so the page helps and doesn't nag (DESIGN 10.2)
SET_ASIDE = "analysis_noticed_set_aside"  # "Not now": kept as measure, record and day, so a new shift is asked again
KEPT = 200
# Is this related? (decision 0224): the household's answers about one note near one shift, and the measures it said
# its notes from one list never make sense for. Kept on this computer as plain words, never a cause.
RELATED = "analysis_related"  # [{"shift": "<choice>@<day>", "note": "<table>:<id>", "answer": ..., "on": "YYYY-MM-DD"}]
MUTED = "analysis_related_muted"  # ["<measure key>|<notes table>"]: "That doesn't make sense", for good
ANSWERS = {"yes": "Yes, they may be related", "no": "No", "not_sure": "Not sure",
           "nonsense": "That doesn't make sense"}
SNOOZE = 30  # Not sure: asked once more after this many days, then no more


def _ref(note) -> str:
    return f"{note.table}:{note.id}"


def answers(conn, shift: str) -> list[dict]:
    """The household's answers about notes near one shift, oldest first."""
    return [a for a in (settings.get(conn, RELATED, []) or []) if a.get("shift") == shift]


def related_yes(conn, shift: str) -> set[str]:
    """The notes the household said may be related to this shift (DESIGN 10.1 `explain`)."""
    latest = {a["note"]: a["answer"] for a in answers(conn, shift)}
    return {note for note, answer in latest.items() if answer == "yes"}


def said_related(conn) -> dict[str, list[dict]]:
    """Every note the household said may be related to a shift, as note -> [{"shift", "taken_back"}], oldest first
    (decision 0228). `taken_back` is the day a Yes was taken back under a chart, or None while it stands; a Yes taken
    back any other way, or later answered again, is left out. Read once, so a chart asks the database one question."""
    latest = {}
    for a in settings.get(conn, RELATED, []) or []:
        latest.pop((a.get("note"), a.get("shift")), None)  # newest last, so the order follows the newest answer
        latest[(a.get("note"), a.get("shift"))] = a
    found = {}
    for (note, shift), a in latest.items():
        if note and shift and (a.get("answer") == "yes" or a.get("taken_back")):
            found.setdefault(note, []).append({"shift": shift,
                                               "taken_back": a.get("on") if a.get("taken_back") else None})
    return found


def _askable(conn, shift: str, note, measure_key: str, today: date) -> bool:
    """Ask about this note only if it was never answered, or Not sure once and a month has passed; never for a
    measure and notes list the household said don't make sense together."""
    if f"{measure_key}|{note.table}" in set(settings.get(conn, MUTED, []) or []):
        return False
    given = [a for a in answers(conn, shift) if a["note"] == _ref(note)]
    if not given:
        return True
    unsure = [a for a in given if a["answer"] == "not_sure"]
    return (len(given) == len(unsure) == 1
            and (today - date.fromisoformat(unsure[0]["on"])).days >= SNOOZE)


def _key(choice: dict, day: date) -> str:
    return f"{choice['value']}@{day.isoformat()}"


def found(conn, registry: dict, today: date) -> dict:
    """Every measure for every record checked once over the last year; a shift counts only when it is clear after
    Holm's correction over every one checked, has at least a week of days on each side, began in the last 3 months,
    and has no note of the household's within a week of it. Newest first, at most SHOWN, and the ones set aside."""
    start, recent_start = today - timedelta(days=LOOK_BACK - 1), today - timedelta(days=RECENT - 1)
    checked, drifting = [], []
    for choice in _choices(conn, registry):
        said = outcomes.current(conn, analysis.complete_key(choice["measure"], choice["subject"]))
        _, skip = analysis.skipped_notes(conn, registry, choice["measure"], choice["subject"], start, today)
        part = analysis.series(conn, choice["measure"], choice["subject"], start, today, said, skip)
        change = analysis.change_point(part)
        if change is not None:
            checked.append((choice, part, change))
        if choice["measure"].kind == "dots":  # a reading, such as a weight: a slow drift too (decision 0256)
            recent = analysis.Series(values={d: v for d, v in part.values.items() if d >= recent_start},
                                     unit=part.unit)
            trend = analysis.trend(recent)
            if trend is not None:
                drifting.append((choice, recent, trend))
    aside = set(settings.get(conn, SET_ASIDE, []) or [])
    style = dates.household_style(conn)
    items, set_aside = [], []
    for (choice, part, change), adjusted in zip(checked, analysis.holm([c.p for _, _, c in checked])):
        if adjusted >= 0.05 or min(len(change.before), len(change.after)) < analysis.CHANGE_SIDE_MINIMUM:
            continue
        if not 0 <= (today - change.day).days < RECENT:
            continue
        key = _key(choice, change.day)
        near = near_notes(conn, registry, choice, change.day) + near_entries(conn, registry, choice, change.day)
        if related_yes(conn, key):
            continue  # the household already said a note may be related: nothing more to ask
        candidates = [n for n in near if _askable(conn, key, n, choice["measure"].key, today)]
        if near and not candidates:
            continue  # every note near it was answered: ask nothing more about this shift
        when = dates.show(change.day.isoformat(), style)
        item = {"key": key, "name": choice["name"], "day": change.day, "drift": False, "also": None,
                "headline": change_headline(f"“{choice['name']}”", change, len(part.values), part.unit, style),
                "when": when, "around": f"around {when}", "line": f"shifted around {when}",
                "ask": None if near else note_ask(registry, choice, change.day, style),
                "related": candidates and _related(registry, choice, candidates, change.day, style),
                "see": "/analysis/when-it-changed?" + urlencode({"first": choice["value"], "range": "1y"})
                       + "#analysis-headline"}
        (set_aside if key in aside else items).append(item)
    shifted = {i["key"].rpartition("@")[0]: i for i in items + set_aside}
    for (choice, recent, trend), adjusted in zip(drifting, analysis.holm([t.p for _, _, t in drifting])):
        if adjusted >= 0.05 or trend.span < analysis.TREND_SPAN_MINIMUM or trend.per_day == 0:
            continue
        if choice["value"] in shifted:  # a clear shift in the same readings is asked about already: say it there
            shifted[choice["value"]]["also"] = (f"Over the last 3 months it also tended to go "
                                                f"{trend_words(trend, recent.unit, over=False)}")
            continue
        way = "up" if trend.up else "down"
        item = {"key": f"{choice['value']}@drift-{way}", "name": choice["name"], "day": max(recent.values),
                "drift": True, "headline": f"“{choice['name']}” tended to go {trend_words(trend, recent.unit)}",
                "when": "the last 3 months", "around": f"tending to go {way} over the last 3 months",
                "line": f"tended to go {way} over the last 3 months",
                "ask": note_ask(registry, choice, min(recent.values), style), "related": None,
                "see": "/analysis/up-or-down?" + urlencode({"first": choice["value"], "range": "3m"})
                       + "#analysis-headline"}
        (set_aside if item["key"] in aside else items).append(item)
    items.sort(key=lambda i: (i["day"], i["name"]), reverse=True)
    return {"checked": len(checked), "noun": "change" if any(i["drift"] for i in items) else "shift",
            "shifts": items[:SHOWN], "more": max(0, len(items) - SHOWN), "count": len(items),
            "aside": sorted(set_aside, key=lambda i: (i["day"], i["name"]), reverse=True)}


def _related(registry: dict, choice: dict, candidates: list, day: date, style: str) -> dict:
    """One question at a time: the note nearest the shift, by its first day."""
    note = min(candidates, key=lambda n: (abs((n.start - day).days), n.start, n.table, n.id))
    when = (dates.show(note.start.isoformat(), style) if note.one_day else
            f"{dates.show(note.start.isoformat(), style)} to {dates.show(note.end.isoformat(), style)}")
    notes_list = registry[note.table].table.title if note.table in registry else "notes"
    return {"note": _ref(note), "text": note.text, "when": when, "record": choice["name"].split(": ")[0],
            "list": notes_list, "measure": choice["name"].split(": ")[-1], "entry": note.entry}


@noticed_pages.get("/analysis/noticed")
def page():
    """The page: what was noticed, how many were checked, and what the household set aside."""
    conn = current_app.config["CONNECT"]()
    shown = found(conn, current_app.config["REGISTRY_FOR_REQUEST"](), current_app.config["TODAY"]())
    shown["notice"] = _notice(shown)
    return render_template("analysis_noticed.html", page=shown)


def _notice(shown: dict) -> dict | None:
    done, key = request.args.get("done"), request.args.get("shift", "")  # never "key": that is the launch key
    if done == "stale":
        return {"words": "That changed while you were looking at it. Nothing was saved."}
    if done == "aside":
        item = next((i for i in shown["aside"] if i["key"] == key), None)
        return {"words": f"Set aside: {item['name']} {item['around']} won't be asked about again.",
                "key": key} if item else None
    if done == "again":
        return {"words": "Asking again about that " + ("change." if "@drift-" in key else "shift.")}
    if done == "related":
        answer = request.args.get("answer", "")
        info = current_app.config["REGISTRY_FOR_REQUEST"]().get(request.args.get("note", "").partition(":")[0])
        one, many = ("entry", "first entries") if info and info.table.near_shift else ("note", "notes")  # 0268
        words = {"yes": "Saved: you said they may be related. When it changed shows it beside the shift.",
                 "no": f"Saved: not related. That {one} won't be asked about with this shift again.",
                 "not_sure": "Saved: not sure. It may be asked once more in a month.",
                 "nonsense": f"Saved: {many} from that list won't be asked about with that measure again."}.get(answer)
        return words and {"words": words, "shift": key, "note": request.args.get("note", ""), "undo": True}
    if done == "undone":
        return {"words": "Your answer was taken back."}
    return None


def _pressed(set_aside: bool):
    """Not now, or Ask again: only for a shift on this page now, so nothing else can be stored."""
    conn = current_app.config["CONNECT"]()
    shown = found(conn, current_app.config["REGISTRY_FOR_REQUEST"](), current_app.config["TODAY"]())
    key = request.form.get("key", "")
    known = {i["key"] for i in shown["shifts"]} if set_aside else {i["key"] for i in shown["aside"]}
    if key not in known:
        return redirect("/analysis/noticed?done=stale", 303)
    kept = [k for k in (settings.get(conn, SET_ASIDE, []) or []) if k != key]
    settings.put(conn, SET_ASIDE, (kept + [key])[-KEPT:] if set_aside else kept)
    return redirect("/analysis/noticed?" + urlencode({"done": "aside" if set_aside else "again", "shift": key}), 303)


@noticed_pages.post("/analysis/noticed/not-now")
def not_now():
    """The household's own press: don't ask about this shift again. Ask again (and Undo) puts it back."""
    return _pressed(True)


@noticed_pages.post("/analysis/noticed/related")
def related():
    """The household's answer to "Could they be related?", only for the question on this page now."""
    conn = current_app.config["CONNECT"]()
    registry, today = current_app.config["REGISTRY_FOR_REQUEST"](), current_app.config["TODAY"]()
    shown = found(conn, registry, today)
    shift, note, answer = request.form.get("shift", ""), request.form.get("note", ""), request.form.get("answer", "")
    item = next((i for i in shown["shifts"] if i["key"] == shift and i["related"]
                 and i["related"]["note"] == note), None)
    if item is None or answer not in ANSWERS:
        return redirect("/analysis/noticed?done=stale", 303)
    kept = list(settings.get(conn, RELATED, []) or [])
    settings.put(conn, RELATED, (kept + [{"shift": shift, "note": note, "answer": answer,
                                          "on": today.isoformat()}])[-KEPT * 5:])
    if answer == "nonsense":
        choice = next(c for c in _choices(conn, registry) if shift.startswith(c["value"] + "@"))
        muted = [m for m in (settings.get(conn, MUTED, []) or [])]
        pair = f"{choice['measure'].key}|{note.split(':')[0]}"
        settings.put(conn, MUTED, muted + ([pair] if pair not in muted else []))
    return redirect("/analysis/noticed?" + urlencode({"done": "related", "answer": answer, "shift": shift,
                                                      "note": note}), 303)


@noticed_pages.post("/analysis/noticed/related/undo")
def related_undo():
    """Undo straight after an answer: the newest answer about that note and shift is taken back, and a mute it set."""
    conn = current_app.config["CONNECT"]()
    shift, note = request.form.get("shift", ""), request.form.get("note", "")
    kept = list(settings.get(conn, RELATED, []) or [])
    index = next((i for i in range(len(kept) - 1, -1, -1)
                  if kept[i].get("shift") == shift and kept[i].get("note") == note), None)
    if index is None:
        return redirect("/analysis/noticed?done=stale", 303)
    gone = kept.pop(index)
    settings.put(conn, RELATED, kept)
    if gone["answer"] == "nonsense":
        measure = shift.split("@")[0].rsplit(":", 1)[0]
        pair = f"{measure}|{note.split(':')[0]}"
        settings.put(conn, MUTED, [m for m in (settings.get(conn, MUTED, []) or []) if m != pair])
    return redirect("/analysis/noticed?done=undone", 303)


def _chart_back(back: str, anchor: str) -> str:
    """Back to the chart the press came from: only a page of this program, never another site (decision 0228)."""
    if not back.startswith("/") or back.startswith("//") or "\\" in back or "#" in back:
        back = "/"
    return back.rstrip("?") + (f"#{anchor}" if anchor.replace("-", "").isalnum() else "")


@noticed_pages.post("/analysis/related/take-back")
def take_back_related():
    """Under a chart: the household no longer says this note may be related to that shift (decision 0228). Kept as
    their No, so the note is not asked about with that shift again; Undo straight after puts the Yes back."""
    conn = current_app.config["CONNECT"]()
    shift, note = request.form.get("shift", ""), request.form.get("note", "")
    back = _chart_back(request.form.get("back", ""), request.form.get("anchor", ""))
    if not any(s["shift"] == shift and not s["taken_back"] for s in said_related(conn).get(note, [])):
        return redirect(back, 303)
    kept = list(settings.get(conn, RELATED, []) or [])
    settings.put(conn, RELATED, (kept + [{"shift": shift, "note": note, "answer": "no", "taken_back": True,
                                          "on": current_app.config["TODAY"]().isoformat()}])[-KEPT * 5:])
    return redirect(back, 303)


@noticed_pages.post("/analysis/related/put-back")
def put_back_related():
    """Undo for Take back: only when the newest answer about that note and shift is the one taken back under a chart."""
    conn = current_app.config["CONNECT"]()
    shift, note = request.form.get("shift", ""), request.form.get("note", "")
    back = _chart_back(request.form.get("back", ""), request.form.get("anchor", ""))
    kept = list(settings.get(conn, RELATED, []) or [])
    index = next((i for i in range(len(kept) - 1, -1, -1)
                  if kept[i].get("shift") == shift and kept[i].get("note") == note), None)
    if index is not None and kept[index].get("taken_back"):
        kept.pop(index)
        settings.put(conn, RELATED, kept)
    return redirect(back, 303)


@noticed_pages.post("/analysis/noticed/ask-again")
def ask_again():
    """Undo Not now: the shift is asked about again."""
    return _pressed(False)
