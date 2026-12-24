"""My views (decision 0155): the household's own pages, made of up to twelve tiles; list, build, change, show, print, delete and Undo, all with plain forms."""
from __future__ import annotations

from flask import Blueprint, abort, current_app, make_response, redirect, render_template, request

from dashboard.core import my_views, records
from dashboard.web import charts, display, my_view_panels as panels, my_view_tiles as tiles

my_views_pages = Blueprint("my_views_pages", __name__)

# What a notice says after a change, by a fixed key in the address: nothing typed is ever echoed from there.
DONE = {"made": "View made. Add its first panel below.", "saved": "Saved.", "added": "Panel added.",
        "changed": "Panel changed.", "moved": "Panel moved.", "removed": "Panel removed.",
        "pinned": "Pinned to this view. Move or remove it under Change this view.",
        "deleted": "View deleted. No records were changed.", "undone": "Undone.",
        "stale": "That can no longer be undone: the view was changed again since."}


def _store() -> records.Records:
    return records.Records(current_app.config["CONNECT"](), current_app.config["REGISTRY_FOR_REQUEST"]())


def _known() -> set[str]:
    """Every list of every part found that this person may see, so one switched off is told apart from one gone."""
    return set(current_app.config["LISTS_FOR_REQUEST"]())


def _today():
    return current_app.config["TODAY"]()


def _private_title(view: dict, registry: dict) -> bool:
    """Treat a view with a private or unavailable source as private even while that source is off."""
    if view["version"] > my_views.VERSION or not isinstance(view["panels"], list):
        return True
    for panel in view["panels"]:
        if not isinstance(panel, dict):
            return True
        if panel.get("kind") == "card":  # a Home card holds nothing private (decision 0341)
            continue
        if panel.get("kind") == "due":  # every list together: private when one of its lists is (decision 0166)
            if (panels.due_source(registry) or {}).get("private"):
                return True
            continue
        source = registry.get(panel.get("table"))
        if source is None or source.table.private:
            return True
    return False


def _public_view(view: dict, registry: dict) -> dict:
    return dict(view, name="Private view", purpose="") if _private_title(view, registry) else view


def menu_views(conn, registry: dict) -> list[dict]:
    """The views for the app menu (decision 0340): each one's number and name, a private one as "Private view"."""
    found = [{"id": v["id"], "name": _public_view(v, registry)["name"]} for v in my_views.views(conn)]
    return sorted(found, key=lambda v: (v["name"].casefold(), v["id"]))


def _view(store, view_id) -> dict:
    view = my_views.get(store.conn, view_id)
    if view is None:
        abort(404)
    if view["version"] > my_views.VERSION:
        public = _public_view(view, store.registry)
        abort(make_response(render_template("my_view.html", title=public["name"], view=public, cards=[],
                                            newer=my_views.NEWER, can_show=False, shown=False, notice=None), 200))
    return view


def _notice(view_id=None) -> dict | None:
    words = DONE.get(request.args.get("done", ""))
    if not words:
        return None
    op = request.args.get("op", type=int)
    undo = {"href": f"/views/{view_id or request.args.get('view', type=int)}/undo", "op": op} if op else None
    return {"words": words, "undo": undo}


def pin_views(store) -> list[dict]:
    """The views a tile may be pinned to, by name (a private view as "Private view" and its number)."""
    found = []
    for v in my_views.views(store.conn):
        public = _public_view(v, store.registry)
        found.append({"id": v["id"], "name": public["name"] if public["name"] != "Private view"
                      else f"Private view (number {v['id']})", "full": len(v["panels"]) >= my_views.MAX_PANELS,
                      "panels": v["panels"]})
    return sorted(found, key=lambda v: (v["name"].casefold(), v["id"]))


PICTURED = ("chart", "bars")  # decision 0265: the panel kinds whose picture a Home card may draw


def home_picture(store, view: dict, known: set[str], today) -> dict | None:
    """The first panel of a view pinned on Home that is a chart or bars, drawn small on its Home card with its one
    sentence (decision 0265). Never for a view with any private source, whose name is already "Private view", nor
    for a panel that cannot be shown or has nothing recorded; the table and every choice stay on the view's page."""
    if _private_title(view, store.registry):
        return None
    for index, panel in enumerate(view["panels"]):
        if panel.get("kind") not in PICTURED:
            continue
        card = panels.render(store, panel, known, today)
        item = card.get("item") or {}
        if card["kind"] == "problem" or card["private"] or item.get("empty") or not item.get("chart"):
            return None
        return {"title": card["title"], "summary": item.get("summary", ""), "svg": charts.picture_only(item["chart"]),
                "href": f"/views/{view['id']}#panel-{index + 1}"}
    return None


def home_cards(conn, registry: dict, loaded, today=None) -> list[dict]:
    """The views pinned on Home (decision 0155): each one's name, its panels' source titles and Open view. A private
    panel is named only "Private view". With today's date, the first chart or bars panel of a view with no private
    source is drawn on its card too (decision 0265)."""
    store, known = records.Records(conn, registry), _known()
    found = [{"name": _public_view(v, registry)["name"], "href": f"/views/{v['id']}", "id": v["id"],
              "panels": [panels.title(store, p, known) for p in v["panels"]],
              "picture": home_picture(store, v, known, today) if today is not None else None}
             for v in my_views.views(conn, home_only=True)]
    return sorted(found, key=lambda v: (v["name"].casefold(), v["id"]))


def _index_page(store, **more):
    known = _known()
    found = [dict(_public_view(v, store.registry), titles=[panels.title(store, p, known) for p in v["panels"]])
             for v in my_views.views(store.conn)]
    found.sort(key=lambda v: (v["name"].casefold(), v["id"]))
    return render_template("my_views.html", title="My views", views=found, max_panels=my_views.MAX_PANELS,
                           max_views=my_views.MAX_VIEWS, max_purpose=my_views.MAX_PURPOSE,
                           who_choices=my_views.WHO, who_note=my_views.WHO_NOTE,
                           **{"notice": None, "typed": "", "typed_purpose": "", "typed_who": "household",
                              "problem": None, **more})


@my_views_pages.get("/views")
def views_page():
    return _index_page(_store(), notice=_notice())


@my_views_pages.post("/views/new")
def new_view():
    store = _store()
    try:
        view_id = my_views.create(store.conn, request.form.get("name", ""), on_home=bool(request.form.get("on_home")),
                                  purpose=request.form.get("purpose", ""),
                                  who=request.form.get("who", "household"))
    except my_views.ViewProblem as problem:
        name = my_views.check_name(request.form.get("name", ""))[0]  # "" when refused: never echoed (0141)
        purpose = my_views.check_purpose(request.form.get("purpose", ""))[0]
        return _index_page(store, typed=name, typed_purpose=purpose, typed_who=request.form.get("who", "household"),
                           problem=str(problem)), 400
    return redirect(f"/views/{view_id}/add?made=1")


def _render_view(view_id, show: bool, printing: dict | None = None):
    store, known = _store(), _known()
    view = _view(store, view_id)
    cards = [dict(panels.render(store, p, known, _today(), show=show, private=printing and printing["private"]), index=i, id=f"panel-{i + 1}")
             for i, p in enumerate(view["panels"])]
    if any(c["kind"] == "card" for c in cards):  # Home's cards, by key, drawn once for every tile that needs one
        home = {c["key"]: c for c in current_app.config["HOME_CONTEXT"]()["cards"]}
        for c in cards:
            if c["kind"] == "card":
                c.update(tiles.render(view["panels"][c["index"]], home))
    # Asked of the panels already drawn, so the page reads nothing more for the button (decision 0383).
    may_print = not show and any(c.get("closed") or any(cell["sensitive"] for r in c.get("rows") or [] for cell in
                                                       r.get("cells", ())) for c in cards)
    can_show = any(c["kind"] in ("table", "costs", "due") and (c.get("closed") or c.get("shown")) for c in cards)
    public = _public_view(view, store.registry)
    response = make_response(render_template("my_view.html", title=public["name"], view=public, cards=cards,
                                             newer=None, can_show=can_show and not show, shown=show and not printing,
                                             printing=printing, can_print_detailed=may_print,
                                             notice=None if show else _notice(view_id)))
    if show:
        response.headers["Cache-Control"] = "no-store"
    return response


@my_views_pages.get("/views/<int:view_id>")
def view_page(view_id):
    return _render_view(view_id, show=False)


@my_views_pages.post("/views/<int:view_id>/print")
def print_detailed(view_id):
    """Print detailed (decision 0383): the first press names what would be on the paper and reads nothing; only a
    confirmed press opens the page with it. Asked every time, and private Notes only with their own tick."""
    store, known = _store(), _known()
    view = _view(store, view_id)
    found = panels.printable(store, view["panels"], known)
    if not any(found.values()):
        return redirect(f"/views/{view_id}")
    if request.form.get("confirm") != "yes":
        return render_template("my_view_print.html", view=_public_view(view, store.registry), found=found)
    with_notes = request.form.get("notes") == "yes"
    private = frozenset((t, c) for t, c, _w in found["details"] + (found["notes"] if with_notes else []))
    return _render_view(view_id, show=True, printing={"private": private, "notes": with_notes})


@my_views_pages.post("/views/<int:view_id>/show")
def show_view(view_id):
    """Show details: a pressed button with the session check, never an address, so no bookmark or shared link
    opens a private list's table (decisions 0121 and 0123). Never cached; a reload closes it again."""
    store = _store()
    view = _view(store, view_id)
    if not any(panels.needs_show(store, p) for p in view["panels"]):
        abort(404)
    return _render_view(view_id, show=True)


def _edit(view_id, problem=None, typed=None, status=200, typed_purpose=None):
    store, known = _store(), _known()
    view = _view(store, view_id)
    listed = []
    for i, p in enumerate(view["panels"]):
        source, why = panels.check(store, p, known)
        listed.append({"index": i, "title": panels.title(store, p, known), "problem": why, "kind": p.get("kind"),
                       "period": panels.period_words(source, p) if source else ""})
    private_title = _private_title(view, store.registry)
    public = _public_view(view, store.registry)
    return render_template("my_view_edit.html", title=f"Change {public['name']}", view=public, panels=listed,
                           notice=None if problem else _notice(view_id), problem=problem,
                           typed="" if private_title else view["name"] if typed is None else typed,
                           typed_purpose="" if private_title else view["purpose"] if typed_purpose is None
                           else typed_purpose, max_purpose=my_views.MAX_PURPOSE, who_choices=my_views.WHO,
                           who_note=my_views.WHO_NOTE, private_title=private_title, max_panels=my_views.MAX_PANELS), status


@my_views_pages.get("/views/<int:view_id>/edit")
def edit_page(view_id):
    return _edit(view_id)


@my_views_pages.post("/views/<int:view_id>/edit")
def save_view(view_id):
    store = _store()
    view = _view(store, view_id)
    try:
        name = request.form.get("name", "")
        if _private_title(view, store.registry) and not name.strip():
            name = None  # a blank private edit means keep the hidden name, not rename it
        purpose = request.form.get("purpose", "")
        if _private_title(view, store.registry) and not purpose.strip():
            purpose = None
        op = my_views.change(store.conn, view["id"], name=name, purpose=purpose,
                             who=request.form.get("who") or None, on_home=bool(request.form.get("on_home")))
    except my_views.ViewProblem as problem:
        name = my_views.check_name(request.form.get("name", ""))[0]  # "" when refused: never echoed (0141)
        return _edit(view_id, problem=str(problem), typed=name, status=400,
                     typed_purpose=my_views.check_purpose(request.form.get("purpose", ""))[0])
    return redirect(f"/views/{view_id}/edit?done=saved" + (f"&op={op}" if op else ""))


# Decision 0206: changing a private panel never names the record it is about or the record its filter picks. The
# saved choice is offered as KEPT, without its name, the way a private view's name box is left empty (0159).
KEPT = "kept"
KEPT_FILTER = "Keep this panel's filter (not named here, because this list is private)"
KEPT_SUBJECT = "Keep the one this panel is about (not named here, because this view is private)"


def _kept(source: dict | None, saved: dict | None) -> dict | None:
    """The saved panel when it is being changed on the same private source, so its choices are kept unnamed."""
    if not source or not saved or not source["private"]:
        return None
    return saved if source["id"] == f"{saved['kind']}:{saved['table']}:{saved.get('key') or ''}" else None


def _choice(store, view, index):
    """What the Add a panel page offers: every source, or, once one is chosen, its subject and period (or its
    columns, filter and sort), with a saved panel's choices filled in when it is being changed."""
    source_id = request.values.get("source", "")
    saved = view["panels"][index] if index is not None else None
    if saved and not source_id:
        source_id = f"{saved['kind']}:{saved['table']}:{saved.get('key') or ''}"
    pool = panels.display_sources(store.registry) + panels.table_sources(store.registry)
    source = next((s for s in pool if s["id"] == source_id), None)
    step = {"source": source, "pool": pool}
    if source is None:
        return step
    posted = request.method == "POST"  # a refused save keeps what was chosen (only offered choices are shown)
    kept = _kept(source, saved)
    if source["kind"] == "due":
        step.update(chosen={"period": request.form.get("period") if posted else
                            saved["period"] if saved and saved["kind"] == "due" else source["periods"][0][0]})
    elif source["kind"] == "table":
        info = store.registry[source["table"]]
        step.update(columns=[{"name": c.name, "label": display.column_label(info, c), "private": c.sensitive}
                             for c in my_views.table_columns(info)],
                    filters=panels.filter_choices(store, info), sorts=panels.sort_choices(info, store.off_links(info)),
                    chosen={"columns": request.form.getlist("column"), "filter": request.form.get("filter", ""),
                            "sort": request.form.get("sort", "id|1")} if posted
                    else panels.table_tokens(saved) if saved and saved["kind"] == "table"
                    and saved["table"] == source["table"] else {"columns": [], "filter": "", "sort": "id|1"})
        if kept and kept.get("filter"):
            step["filters"] = step["filters"][:1] + [(KEPT, KEPT_FILTER)] + step["filters"][1:]
            if not posted:
                step["chosen"]["filter"] = KEPT
    else:
        step.update(subjects=panels.subjects(store, source["subject_table"]),
                    subject_word=display.table_title(store.registry[source["subject_table"]]),
                    chosen={"subject": request.form.get("subject", type=int), "period": request.form.get("period")}
                    if posted else
                    {"subject": saved["subject"]["id"] if saved and saved.get("subject") else None,
                     "period": saved["period"] if saved and saved.get("period") else source["periods"][0][0]})
        if kept and step["subjects"]:
            step["subjects"] = [{"id": KEPT, "name": KEPT_SUBJECT}] + step["subjects"]
            if not posted or request.form.get("subject") == KEPT:
                step["chosen"]["subject"] = KEPT
    return step


def _index(view) -> int | None:
    index = request.values.get("panel", type=int)
    if index is None:
        return None
    if not 0 <= index < len(view["panels"]):
        abort(404)
    return index


@my_views_pages.get("/views/<int:view_id>/add")
def add_page(view_id, problem=None, status=200):
    store = _store()
    view = _view(store, view_id)
    index = _index(view)
    if index is None and len(view["panels"]) >= my_views.MAX_PANELS:
        return redirect(f"/views/{view_id}/edit")
    step = _choice(store, view, index)
    public = _public_view(view, store.registry)
    return render_template("my_view_add.html", title=f"Add a panel to {public['name']}", view=public, index=index,
                           made=bool(request.args.get("made")), problem=problem, **step), status


@my_views_pages.post("/views/<int:view_id>/panels")
def save_panel(view_id):
    """Add a panel, or change one (`panel`): every choice is checked against the declarations before it is kept."""
    store = _store()
    view = _view(store, view_id)
    index = _index(view)
    if index is None and len(view["panels"]) >= my_views.MAX_PANELS:
        abort(400)
    pool = panels.display_sources(store.registry) + panels.table_sources(store.registry)
    source = next((s for s in pool if s["id"] == request.form.get("source", "")), None)
    if source is None:
        abort(400)
    kept = _kept(source, view["panels"][index] if index is not None else None)
    if source["kind"] == "table":
        form = request.form
        if form.get("filter") == KEPT and kept and kept.get("filter"):
            form = form.copy()
            form["filter"] = ""
        panel, problem = panels.parse_table(store, store.registry[source["table"]], form)
        if panel is not None and form is not request.form:
            panel["filter"] = dict(kept["filter"])
    elif source["kind"] == "due":
        panel, problem = {"kind": "due", "table": "", "period": request.form.get("period", "")}, None
    else:
        if request.form.get("subject") == KEPT and kept and kept.get("subject"):
            ref = dict(kept["subject"])
        else:
            subject = request.form.get("subject", type=int)
            if subject is None or subject not in {s["id"] for s in panels.subjects(store, source["subject_table"])}:
                return add_page(view_id, problem="Choose who or what this panel is about.", status=400)
            ref = my_views.subject_ref(store.conn, source["subject_table"], subject)
        panel = {"kind": source["kind"], "table": source["table"], "key": source["key"], "subject": ref,
                 "period": request.form.get("period", "")}
        problem = None
    if panel is not None:
        problem = panels.check(store, panel, _known())[1]
    if problem is None:
        same = [p for i, p in enumerate(view["panels"]) if i != index and _same(p, panel)]
        if same:
            problem = "This view already has that panel. Choose another, or change the one it has."
    if problem:
        return add_page(view_id, problem=problem, status=400)
    kept = list(view["panels"])
    if index is None:
        kept.append(panel)
    else:
        kept[index] = panel
    try:
        op = my_views.change(store.conn, view["id"], panels=kept)
    except my_views.ViewProblem as refused:
        return add_page(view_id, problem=str(refused), status=400)
    done = "added" if index is None else "changed"
    return redirect(f"/views/{view_id}/edit?done={done}" + (f"&op={op}" if op else "") + "#panels")


def _same(a: dict, b: dict) -> bool:
    """Two displays of one source about one record would repeat each other (and their page ids). Two tables of
    one list may differ in their filter, so they are allowed."""
    if a["kind"] == "due" or b["kind"] == "due":  # this month and next month differ (decision 0166)
        return a["kind"] == b["kind"] and a.get("period") == b.get("period")
    return a["kind"] != "table" and (a["kind"], a["table"], a.get("key"), (a.get("subject") or {}).get("id")) == \
        (b["kind"], b["table"], b.get("key"), (b.get("subject") or {}).get("id"))


@my_views_pages.post("/views/<int:view_id>/panels/<int:index>/<do>")
def panel_tools(view_id, index, do):
    """Move a panel earlier or later, or remove it from the view (no household record changes)."""
    store = _store()
    view = _view(store, view_id)
    kept = list(view["panels"])
    if not 0 <= index < len(kept) or do not in ("earlier", "later", "remove"):
        abort(404)
    if do == "remove":
        kept.pop(index)
    else:
        other = index - 1 if do == "earlier" else index + 1
        if not 0 <= other < len(kept):
            abort(400)
        kept[index], kept[other] = kept[other], kept[index]
    op = my_views.change(store.conn, view["id"], panels=kept)
    return redirect(f"/views/{view_id}/edit?done={'removed' if do == 'remove' else 'moved'}" +
                    (f"&op={op}" if op else "") + "#panels")


@my_views_pages.post("/views/<int:view_id>/delete")
def delete_view(view_id):
    store = _store()
    view = _view(store, view_id)
    op = my_views.delete(store.conn, view["id"])
    return redirect(f"/views?done=deleted&op={op}&view={view_id}")


@my_views_pages.post("/views/<int:view_id>/undo")
def undo_change(view_id):
    store = _store()
    if my_views.get(store.conn, view_id, include_deleted=True) is None:
        abort(404)
    done = my_views.undo(store.conn, view_id, request.form.get("op"))
    if my_views.get(store.conn, view_id) is None:
        return redirect("/views?done=stale")
    return redirect(f"/views/{view_id}/edit?done={'undone' if done else 'stale'}")


# ----- Pin to a view (decision 0341) ------------------------------------------------------------------------------

def _back() -> str:
    """Where Cancel goes: a path on this program only, never another site."""
    back = request.values.get("back", "/")
    return back if back.startswith("/") and not back.startswith("//") and len(back) < 300 \
        and not any(c in back for c in "\\\r\n") else "/"


def _pin_page(store, tile, panel, problem=None, typed="", chosen=None, status=200):
    found = pin_views(store)
    for v in found:
        v["already"] = any(_same(p, panel) for p in v["panels"])
    return render_template("my_view_pin.html", title="Pin to a view", tile=tile, tile_title=panels.title(
        store, panel, _known()), views=found, back=_back(), problem=problem, typed=typed, chosen=chosen,
        max_panels=my_views.MAX_PANELS, can_make=len(found) < my_views.MAX_VIEWS), status


@my_views_pages.get("/pin")
def pin_page():
    """Which view to pin a tile to, or a new one. A plain form: it works without JavaScript."""
    store = _store()
    panel, why = tiles.parse(store, request.args.get("tile", ""))
    if panel is None:
        abort(404)
    return _pin_page(store, request.args["tile"], panel)


@my_views_pages.post("/pin")
def pin_save():
    """Add the tile, as a reference only (a Home card's key, or a display's choices), to a view, with Undo. Nothing
    shown in the tile is copied into the view's stored settings."""
    store = _store()
    tile = request.form.get("tile", "")
    panel, why = tiles.parse(store, tile)
    if panel is None:
        abort(404)
    choice = request.form.get("view", "")
    if choice == "new":
        try:
            view_id = my_views.create(store.conn, request.form.get("name", ""))
        except my_views.ViewProblem as problem:
            return _pin_page(store, tile, panel, problem=str(problem), chosen="new",
                             typed=my_views.check_name(request.form.get("name", ""))[0], status=400)
    else:
        view_id = int(choice) if choice.isdigit() else 0
    view = my_views.get(store.conn, view_id)
    if view is None or view["version"] > my_views.VERSION:
        return _pin_page(store, tile, panel, problem="Choose a view, or New view.", status=400)
    if any(_same(p, panel) for p in view["panels"]):
        return _pin_page(store, tile, panel, problem="That view already has this tile.", chosen=str(view_id),
                         status=400)
    if len(view["panels"]) >= my_views.MAX_PANELS:
        return _pin_page(store, tile, panel, chosen=str(view_id), status=400,
                         problem=f"That view already has {my_views.MAX_PANELS} tiles. Choose another, or remove one.")
    op = my_views.change(store.conn, view_id, panels=[*view["panels"], panel])
    return redirect(f"/views/{view_id}?done=pinned" + (f"&op={op}" if op else ""))
