"""Settings, What your other computers get: each list and its details shared or kept here, a confirmation before sharing anything private, Undo (decision 0140), and "Share them or keep them here?" for every list not answered yet, one by one or a part at a time (decisions 0145, 0306)."""
from __future__ import annotations

from flask import Blueprint, current_app, redirect, render_template, request

from dashboard.core import dates, records
from dashboard.core import sync_sharing as sharing
from dashboard.core.schema import target_table
from dashboard.web.display import column_label, display_name, name_column, table_title

sharing_pages = Blueprint("sharing_pages", __name__)
PREFIX = "c:"
OUT_OF_DATE = "These choices changed while the page was open, so nothing was changed. Check them and choose again."
PART_OUT_OF_DATE = ("The lists in this part changed while the page was open, so nothing was shared. Check them and "
                    "answer again.")


def _conn():
    return current_app.config["CONNECT"]()


def _registry() -> dict:
    return current_app.config["REGISTRY_FOR_REQUEST"]()


def _words(registry, key: str, choice: str) -> str:
    table, _, column = key.partition(".")
    info = registry[table]
    if not column:
        return sharing.list_words(info, choice)
    found = info.table.columns[column]
    return sharing.detail_words(found, choice, sharing.kinds_words(info, found))


def _name(registry, key: str) -> str:
    table, _, column = key.partition(".")
    info = registry.get(table)
    if info is None:
        return "A list that is switched off"
    if not column:
        return table_title(info)
    found = info.table.columns.get(column)
    return f"{table_title(info)}, {column_label(info, found) if found else column.replace('_', ' ')}"


def _label(info, column) -> str:
    """A detail's name, marked "(private)" once: a label that already says so is not marked again (decision 0143)."""
    label = column_label(info, column)
    return label + " (private)" if column.sensitive and not label.endswith("(private)") else label


def _changed(groups: list[dict]) -> list[str]:
    """Each list and detail set differently from its usual, with what it is now: "People, Notes (Only on this
    computer)". Shown at the top of the page so a household sees what it changed without scrolling (0143)."""
    found = []
    for group in groups:
        for item in group["lists"]:
            now = [o["words"] for o in item["options"] if o["checked"]]
            if item["changed"]:
                found.append(f"{item['title']} ({now[0]})" if now else item["title"])
            for detail in item["details"]:
                now = [o["words"] for o in detail["options"] if o["checked"]]
                if detail["changed"] and not detail["fixed"]:
                    found.append(f"{item['title']}, {detail['label']} ({now[0]})" if now else
                                 f"{item['title']}, {detail['label']}")
    return found


def _groups(conn, registry) -> list[dict]:
    """Module by module, each list with its choice and each detail with its own, in the household's words."""
    now = sharing.current(conn, registry)
    groups: dict[str, dict] = {}
    for name, info in registry.items():
        group = groups.setdefault(info.module.name, {"title": info.module.title, "part": info.module.name,
                                                     "lists": []})
        usual = sharing.list_default(info)
        together = share_all_choice(info)
        details = []
        for column in info.table.columns.values():
            key = f"{name}.{column.name}"
            reason = sharing.fixed_reason(column)
            options = sharing.detail_options(column)
            details.append({
                "key": key, "label": _label(info, column), "private": column.sensitive, "fixed": reason,
                "choice": now.get(key, "local"),
                "usual": _words(registry, key, sharing.detail_default(column)),
                "changed": key in now and now[key] != sharing.detail_default(column),
                "options": [{"value": o, "words": _words(registry, key, o), "checked": now.get(key) == o}
                            for o in options]})
        group["lists"].append({
            "key": name, "title": table_title(info), "question": now[name] == sharing.ASK, "health": info.table.health,
            "asks": usual == sharing.ASK, "private": info.table.private or any(c.sensitive for c in
                                                                               info.table.columns.values()),
            "together": together, "together_words": _lower_first(_words(registry, name, together)),
            "answers": [{"value": o, "words": _answer_words(info, o)} for o in ANSWERS if o in sharing.list_options(info)],
            "choice": now[name], "usual": _words(registry, name, usual), "changed": now[name] != usual,
            "options": [{"value": o, "words": _words(registry, name, o), "checked": now[name] == o}
                        for o in sharing.list_options(info)],
            "kept_back": [column_label(info, c) for c in sharing.private_columns(info)],
            "details": details})
    for group in groups.values():
        group["summary"] = _part_words(group["lists"])
    return list(groups.values())


def _part_words(lists: list[dict]) -> str:
    """A closed part in one line (decision 0383): "3 lists: 2 not answered yet, 1 shared"."""
    waiting = sum(1 for i in lists if i["question"])
    shared = sum(1 for i in lists if i["choice"].startswith("shared"))
    kept = len(lists) - waiting - shared
    parts = [f"{n} {words}" for n, words in ((waiting, "not answered yet"), (shared, "shared"),
                                             (kept, "only on this computer")) if n]
    return f"{len(lists)} list{'' if len(lists) == 1 else 's'}: {', '.join(parts)}"


def share_all_choice(info) -> str:
    """What "Share all of these" answers for one list (decision 0306): Shared, or, for a list with private details,
    Shared but not the private details, so a yes for a whole part never starts sending a private detail."""
    return "shared_not_private" if sharing.private_columns(info) else "shared"


def offered(conn, registry, part: str) -> list[str]:
    """The lists "Share all of these" names for one part (a module): not answered yet and not health lists, which
    are always answered one at a time (decision 0306)."""
    return [name for name in sharing.unanswered(conn, registry)
            if registry[name].module.name == part and not registry[name].table.health]


def _question_groups(groups: list[dict]) -> list[dict]:
    """The lists not answered yet, part by part: those "Share all of these" offers, and the health lists."""
    found = []
    for group in groups:
        waiting = [item for item in group["lists"] if item["question"]]
        if waiting:
            found.append({"title": group["title"], "part": group["part"],
                          "together": [i for i in waiting if not i["health"]],
                          "health": [i for i in waiting if i["health"]]})
    return found


def _history(conn, registry) -> list[dict]:
    style = dates.household_style(conn)
    found = []
    for entry in sharing.history(conn):
        lines = []
        for key, after in sorted(entry["after"].items()):
            before = entry["before"].get(key)
            if key.partition(".")[0] not in registry:
                lines.append("A list that is switched off now")
                continue
            lines.append(f"{_name(registry, key)}: {_words(registry, key, before)} → {_words(registry, key, after)}"
                         if before else f"{_name(registry, key)}: {_words(registry, key, after)}")
        found.append({"id": entry["id"], "on": dates.show(dates.saved_day(entry["at"]), style), "lines": lines,
                      "undo": entry["action"] == "sharing_undo", "loosened": entry["loosened"],
                      "restore": entry.get("actor") == "system:restore",  # decision 0307
                      "can_undo": sharing.undoable(conn, registry, entry)})
    return found


def _page(problem: str | None = None, status: int = 200, saved: list[int] = ()):
    conn, registry = _conn(), _registry()
    history = _history(conn, registry)
    just_saved = [h for h in history if h["id"] in saved]
    groups = _groups(conn, registry)
    questions = [item for group in groups for item in group["lists"] if item["question"]]
    from dashboard.web import held_detail_page  # decision 0303
    return render_template("sharing.html", groups=groups, everything=request.args.get("all") == "1", changed=_changed(groups), history=history, problem=problem,
                           questions=questions, question_groups=_question_groups(groups), held=held_detail_page.summary(records.Records(conn, registry)),
                           just_saved=just_saved, undone=request.args.get("undone") == "1"), status


@sharing_pages.get("/settings/sharing")
def sharing_page():
    saved = [int(v) for v in request.args.get("saved", "").split(",") if v.isdigit()]
    return _page(saved=saved)


def _wanted(form, registry, now: dict) -> dict:
    """The choices on the form that differ from now. A key for a fixed detail is kept, so it is refused."""
    wanted = {}
    for field, value in form.items():
        if not field.startswith(PREFIX):
            continue
        key = field[len(PREFIX):]
        table, _, column = key.partition(".")
        info = registry.get(table)
        if info is None or (column and column not in info.table.columns):
            continue
        if now.get(key) != value:
            wanted[key] = value
    return wanted


NAMES_SHOWN = 4  # "Rex's vet visits, Bella's vet visits, … and 3 more"
ROWS_READ = 500  # enough to name the first few groups; more only adds to "and N more"


def _and(parts: list[str]) -> str:
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def _lower_first(words: str) -> str:
    """"Amount" → "amount" inside a sentence; a word in capitals, like "CPR", stays as written."""
    first = words.split(" ", 1)[0]
    return words if first.isupper() and len(first) > 1 else words[:1].lower() + words[1:]


def _owner(info):
    """The record each record of this list belongs to (a vet visit's pet), when the list has one: its first required
    link to another list."""
    return next((c for c in info.table.columns.values() if c.type == "link" and c.required
                 and target_table(info.module.name, c) != info.name), None)


def _name_of(store: records.Records, info, row: dict, depth: int = 0) -> str | None:
    """A record's name as the household knows it, or None. A record with no name of its own (a Stock in line) is
    named by the record it belongs to (its item, "Kidney beans"); a private list's record is never named (0121)."""
    if info.table.private:
        return None
    column = name_column(info)
    if info.table.record_name or (column is not None and column.required):
        return display_name(info, row, store)
    owner = _owner(info)
    target = store.registry.get(target_table(info.module.name, owner)) if owner is not None else None
    if target is None or depth > 1 or row.get(owner.name) in (None, ""):
        return None
    try:
        return _name_of(store, target, store.get(target.name, int(row[owner.name]), include_deleted=True), depth + 1)
    except records.RecordNotFound:
        return None


def _proper(name: str) -> bool:
    """A name like Rex or Sofia Garcia, that reads well as "Rex's"; not "Clean the gutters" or "3 tins of beans"."""
    words = name.split()
    return bool(words) and not any(ch.isdigit() for ch in name) and all(w[:1].isupper() for w in words)


def _belonging(owners: list[str], title: str, more: int) -> str:
    """"Rex's vet visits and Bella's vet visits", or "Work done for Clean the gutters and Mow the lawn": one form for
    the whole list, so the line reads the same way all through."""
    tail = [f"{more:,} more"] if more > 0 else []
    if all(_proper(o) for o in owners):
        return _and([f"{o}'{'' if o.endswith('s') else 's'} {_lower_first(title)}" for o in owners] + tail)
    return f"{title} for {_and(owners + tail)}"


def _things(store: records.Records, info) -> tuple[str, bool]:
    """The records of a list in the household's own words (decision 0198): "Rex's vet visits and Bella's vet visits",
    "Family car and Ute", or for a private list only how many, "12 entries" (decision 0121). (words, empty)."""
    title = table_title(info)
    total = store.count(info.name)
    if not total:
        return "nothing in it yet, only what is added from now on", True
    counted = f"{total:,} entr{'y' if total == 1 else 'ies'}"
    owner = _owner(info)
    owner_info = store.registry.get(target_table(info.module.name, owner)) if owner is not None else None
    if info.table.private or (owner_info is not None and owner_info.table.private):
        return counted, False
    rows = [dict(r) for r in store.conn.execute(
        f"SELECT * FROM {info.name} WHERE deleted_at IS NULL ORDER BY id LIMIT ?", (ROWS_READ,))]
    names: list[str] = []
    for row in rows:
        if owner_info is not None:
            try:
                owned = store.get(owner_info.name, int(row[owner.name]), include_deleted=True)
            except (records.RecordNotFound, TypeError, ValueError):
                continue
            name = _name_of(store, owner_info, owned)
        else:
            name = _name_of(store, info, row)
        if name and name not in names:
            names.append(name)
    if not names:
        return counted, False
    more = len(names) - NAMES_SHOWN + (0 if owner_info is not None else total - len(rows))
    if owner_info is not None:
        return _belonging(names[:NAMES_SHOWN], title, more), False
    return _and(names[:NAMES_SHOWN] + ([f"{more:,} more"] if more > 0 else [])), False


def _starts_words(store: records.Records, found: list[dict]) -> list[dict]:
    """What will start going to the other computers, list by list, naming the household's own things rather than
    the details' field names (decision 0198): "Rex's vet visits and Bella's vet visits. This stays on this computer:
    Cost." What is shared is decided by the choices alone; these are only the words for it."""
    lines = []
    for item in found:
        info = item["info"]
        things, empty = _things(store, info)
        # a list that starts names only its private details; its ordinary ones go with the things themselves
        named = [_label(info, c) for c in item["columns"] if c.sensitive or not item["list_starts"]]
        if item["list_starts"]:
            words = things + (f", including {_and(named)}" if named else "") + "."
            kept = [column_label(info, c) for c in item["kept"]]
            if kept:
                words += f" {'This stays' if len(kept) == 1 else 'These stay'} on this computer: {_and(kept)}."
        else:
            joined = "in" if things.startswith(f"{table_title(info)} for ") else "for"  # not "for … for …"
            words = f"{_and(named)}, {joined} {'anything added from now on' if empty else things}."
        lines.append({"title": table_title(info), "words": words, "private": item["private"]})
    return lines


@sharing_pages.post("/settings/sharing")
def sharing_save():
    conn, registry = _conn(), _registry()
    now = sharing.current(conn, registry)
    wanted = _wanted(request.form, registry, now)
    try:
        sharing.check(registry, wanted)
    except sharing.SharingError as error:
        return _page(str(error), 400)
    tighter = {k: v for k, v in wanted.items() if not sharing.loosens(k, now[k], v)}
    looser = {k: v for k, v in wanted.items() if sharing.loosens(k, now[k], v)}
    saved = []
    if tighter:  # keeping something on this computer happens at once
        done = sharing.apply(conn, registry, tighter)
        if done:
            saved.append(done)
    if looser:
        found = sharing.starts(conn, registry, looser)
        if sharing.needs_confirmation(found):
            now = sharing.current(conn, registry)
            return render_template("sharing_confirm.html", starts=_starts_words(records.Records(conn, registry), found),
                                   items=[{"key": k, "want": v, "was": now[k], "name": _name(registry, k),
                                           "words": _words(registry, k, v)} for k, v in sorted(looser.items())],
                                   kept_now=bool(saved))
        done = sharing.apply(conn, registry, looser)
        if done:
            saved.append(done)
    return redirect("/settings/sharing" + (f"?saved={','.join(map(str, saved))}" if saved else ""), 303)


@sharing_pages.post("/settings/sharing/confirm")
def sharing_confirm():
    conn, registry = _conn(), _registry()
    now = sharing.current(conn, registry)
    wanted, was = {}, {}
    for field, value in request.form.items():
        if field.startswith("want:"):
            wanted[field[5:]] = value
        elif field.startswith("was:"):
            was[field[4:]] = value
    if request.form.get("confirm") != "yes" or not wanted:
        return redirect("/settings/sharing", 303)
    if set(wanted) != set(was) or any(now.get(k) != v for k, v in was.items()):
        return _page(OUT_OF_DATE, 409)
    try:
        done = sharing.apply(conn, registry, wanted)
    except sharing.SharingError as error:
        return _page(str(error), 400)
    return redirect("/settings/sharing" + (f"?saved={done}" if done else ""), 303)


ANSWERS = ("shared", "shared_not_private", "local")  # "Share them", "Share, but not …" and "Keep them here"
ANSWER_WORDS = {"shared": "Share them", "local": "Keep them here"}


def _answer_words(info, answer: str) -> str:
    """A question's button: Share them, Keep them here, or for a list with private details "Share, but not the
    private details" ("Share, but not the amount" where a private detail is an amount, as `list_words` says it)."""
    if answer != "shared_not_private":
        return ANSWER_WORDS[answer]
    if any(c.type in sharing.MONEY_TYPES for c in sharing.private_columns(info)):
        return "Share, but not the amount"
    return "Share, but not the private details"


@sharing_pages.post("/settings/sharing/answer")
def sharing_answer():
    """One list's question answered (decisions 0145, 0306): saved through the usual choice, so it is one line in
    history; Share them on a list with private details still asks first."""
    conn, registry = _conn(), _registry()
    key, _, choice = request.form.get("answer", "").rpartition(":")
    if key not in registry or "." in key or choice not in ANSWERS or choice not in sharing.list_options(registry[key]):
        return _page("That answer was not understood, so nothing was changed.", 400)
    now = sharing.current(conn, registry)
    if now[key] != sharing.ASK:
        return _page(OUT_OF_DATE, 409)
    wanted = {key: choice}
    if choice == "shared":
        found = sharing.starts(conn, registry, wanted)
        if sharing.needs_confirmation(found):
            return render_template("sharing_confirm.html", starts=_starts_words(records.Records(conn, registry), found),
                                   items=[{"key": key, "want": choice, "was": now[key], "name": _name(registry, key),
                                           "words": _words(registry, key, choice)}], kept_now=False)
    try:
        done = sharing.apply(conn, registry, wanted)
    except sharing.SharingError as error:
        return _page(str(error), 400)
    return redirect("/settings/sharing" + (f"?saved={done}" if done else ""), 303)


@sharing_pages.post("/settings/sharing/share-all")
def sharing_share_all():
    """"Share all of these" for one part (decision 0306): a yes only to the lists the page named, each still not
    answered. Anything else (a list added, left out or answered meanwhile, a health list) changes nothing. Saved as
    one line in history with Undo; a list with private details asks first, as any choice does."""
    conn, registry = _conn(), _registry()
    part, named = request.form.get("part", ""), request.form.getlist("list")
    found = offered(conn, registry, part)
    if not found or len(named) != len(set(named)) or set(named) != set(found):
        return _page(PART_OUT_OF_DATE, 409)
    wanted = {name: share_all_choice(registry[name]) for name in found}
    try:
        sharing.check(registry, wanted)
    except sharing.SharingError as error:
        return _page(str(error), 400)
    starting = sharing.starts(conn, registry, wanted)
    if sharing.needs_confirmation(starting):
        now = sharing.current(conn, registry)
        return render_template("sharing_confirm.html", starts=_starts_words(records.Records(conn, registry), starting),
                               items=[{"key": k, "want": v, "was": now[k], "name": _name(registry, k),
                                       "words": _words(registry, k, v)} for k, v in sorted(wanted.items())],
                               kept_now=False)
    done = sharing.apply(conn, registry, wanted)
    return redirect("/settings/sharing" + (f"?saved={done}" if done else ""), 303)


@sharing_pages.post("/settings/sharing/undo")
def sharing_undo():
    conn, registry = _conn(), _registry()
    entry = request.form.get("entry", "")
    if not entry.isdigit():
        return _page("Nothing was undone: that choice was not found.", 400)
    try:
        sharing.undo(conn, registry, int(entry))
    except sharing.SharingError as error:
        return _page(str(error), 409)
    return redirect("/settings/sharing?undone=1", 303)
