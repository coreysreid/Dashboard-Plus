"""One-page printable sheets declared by modules, such as the emergency sheet."""
from __future__ import annotations

from datetime import date

from flask import Blueprint, abort, current_app, render_template, request

from dashboard.core import dates, db, records, reminder_moves, samples
from dashboard.core.schema import join_table_name, table_name, target_table
from dashboard.web import display
from dashboard.web.country_pack_pages import sheet_numbers

sheet_pages = Blueprint("sheets", __name__)
ROW_LIMIT = 200
NO_PLACE = "No place chosen"


def available_sheets(registry: dict) -> list[dict]:
    """Sheets of the modules that are switched on, for the home page."""
    seen, sheets = set(), []
    for info in registry.values():
        module = info.module
        if module.name in seen:
            continue
        seen.add(module.name)
        sheets += [{"module": module.name, "name": s["name"], "title": s["title"]} for s in module.sheets
                   if any(_can_print(registry, module.name, section) for section in s["sections"])]
    return sheets


def _can_print(registry: dict, adder: str, section: dict) -> bool:
    """False for a section whose list, or a list it is chosen by, this person may not see (decision 0375)."""
    info = registry.get(table_name(adder, section["table"]))
    return info is not None and not any(info.table.columns[link].unseen for link in
                                        (c.partition(".")[0] for c in section["where"]) if link in info.table.columns)


def _private_labels(registry: dict, parts: list) -> list[str]:
    """The labels of the private columns a sheet could print, once each, so the choice page can name them (0360)."""
    found: list[str] = []
    for adder, section in parts:
        info = registry[table_name(adder, section["table"])]
        for spec in section["columns"] + section.get("private_columns", []):
            if "." in spec:
                link, _, field_name = spec.partition(".")
                target = registry.get(target_table(adder, info.table.columns[link]))
                if target is None:
                    continue
                column, owner = target.table.columns[field_name], target
            else:
                column, owner = info.table.columns[spec], info
            label = f"{display.column_label(owner, column)} ({display.table_title(owner)})"
            if column.sensitive and label not in found:
                found.append(label)
    return found


def _notes_of(registry: dict, adder: str, section: dict) -> list[str]:
    """The private Notes a person may add to a section for one printing (decision 0383): the list's own Notes, when
    the sheet does not have them already. Never one that points at a list this person may not see."""
    column = registry[table_name(adder, section["table"])].table.columns.get("notes")
    if column is None or column.unseen or column.type not in ("text", "longtext") \
            or "notes" in section["columns"] + section.get("private_columns", []):
        return []
    return ["notes"]


def _notes_labels(registry: dict, parts: list) -> list[str]:
    """Which lists' Notes would be added, as "Notes (Contacts)", so the page can name them before anything is read."""
    return list(dict.fromkeys(f"{display.column_label(info, info.table.columns['notes'])} ({display.table_title(info)})"
                              for adder, section in parts if _notes_of(registry, adder, section)
                              for info in [registry[table_name(adder, section["table"])]]))


def _where_value(value):
    return int(value) if isinstance(value, bool) else value


@sheet_pages.route("/sheet/<module>/<name>", methods=["GET", "POST"])
def show_sheet(module, name):
    registry = current_app.config["REGISTRY_FOR_REQUEST"]()
    modules = {info.module.name: info.module for info in registry.values()}
    if module not in modules:
        abort(404)
    sheet = next((s for s in modules[module].sheets if s["name"] == name), None)
    if sheet is None:
        abort(404)
    conn = current_app.config["CONNECT"]()
    formatter = display.Formatter(records.Records(conn, registry))
    sections, private, sample_rows = [], False, 0
    # Its own sections, then those other switched-on modules add to it, like each service's fault line (0252).
    parts = [(module, section) for section in sheet["sections"]] + [
        (other.name, section) for other in sorted(modules.values(), key=lambda m: m.name)
        for part in other.sheet_additions if f"{module}.{name}" in part["sheets"] for section in part["sections"]]
    parts = [(adder, section) for adder, section in parts if _can_print(registry, adder, section)]
    if not parts:
        abort(404)
    # Private details a sheet could print are the person's choice each time (decision 0360): the choice page names
    # them by label, before anything is read, and only a pressed button (a POST) opens either version.
    # Private Notes are never part of either version: they are added for one printing, by an unticked tick or a button of
    # their own, and always asked about once more (decision 0383).
    held, notes = _private_labels(registry, parts), _notes_labels(registry, parts)
    with_notes = bool(notes) and request.method == "POST" and request.form.get("notes") == "yes"
    version = "detailed"
    if held:
        if request.method != "POST":
            return render_template("private_sheet.html", sheet=sheet, module=module, name=name, held=held, notes=notes)
        version = "detailed" if request.form.get("version") == "detailed" else "redacted"
        with_notes = with_notes and version == "detailed"
    if (held and version == "detailed" or with_notes) and request.form.get("confirm") != "yes":
        return render_template("private_sheet.html", sheet=sheet, module=module, name=name, held=held, confirm=True,
                               notes=notes if with_notes else [])
    detailed = version == "detailed"
    for adder, section in parts:
        info = registry[table_name(adder, section["table"])]
        columns = []  # (label, how to read the value, column used for formatting, table info for formatting)
        for spec in section["columns"] + (section.get("private_columns", []) if detailed else []) \
                + (_notes_of(registry, adder, section) if with_notes else []):
            if "." in spec:
                link, _, field_name = spec.partition(".")
                # The linked record may be in this module or one it requires, like People (decision 0072).
                target = registry.get(target_table(adder, info.table.columns[link]))
                if target is None:
                    continue
                column = target.table.columns[field_name]
                columns.append((display.column_label(target, column), link, field_name, column, target))
            elif not info.table.columns[spec].unseen:
                column = info.table.columns[spec]
                label = display.column_label(info, column)
                columns.append((f"{label} (private)" if spec == "notes" and with_notes and not label.endswith("(private)")
                                else label, spec, None, column, info))
        if not detailed:  # a redacted sheet never reads a private column, so no value can reach its markup
            columns = [c for c in columns if not c[3].sensitive]
            if not columns:
                continue
        private = private or any(c[3].sensitive for c in columns)
        clause = ""
        for c in section["where"]:
            link, _, field_name = c.partition(".")
            if field_name:  # a column of the linked record, such as an item's category for its batches
                target = registry[table_name(adder, info.table.columns[link].to)]
                clause += f" AND {link} IN (SELECT id FROM {target.name} WHERE {field_name} = ?)"
            else:
                clause += f" AND {c} = ?"
        if info.table.total:  # a used-up batch is history, not something to find in an emergency
            clause += f" AND {info.table.total['amount']} > 0"
        clause += reminder_moves.silent_clause(info.name)  # one date per reminder: never its earlier record (0117)
        params = [_where_value(v) for v in section["where"].values()]
        # A sheet is what somebody acts on, so a sample is never printed on one, only counted (decision 0411).
        total, left_out = conn.execute(f"SELECT COUNT(*), COALESCE(SUM(review_status = 'sample'), 0) FROM {info.name} "
                                       f"WHERE deleted_at IS NULL{clause}", params).fetchone()
        total, sample_rows = total - left_out, sample_rows + left_out
        clause += samples.REAL
        if adder != module and not total:
            continue  # an added section with nothing in it is left off, so the sheet stays as it was (0252)
        # A complete section prints every row (decision 0175); any other stops at ROW_LIMIT and says so.
        limit = "" if section.get("complete") else f" LIMIT {ROW_LIMIT}"
        rows = conn.execute(
            f"SELECT * FROM {info.name} WHERE deleted_at IS NULL{clause} "
            f"ORDER BY {section['order_by']} IS NULL, {section['order_by']}, id{limit}",  # blanks last
            [_where_value(v) for v in section["where"].values()]).fetchall()
        linked: dict[tuple[str, int], dict] = {}

        def value(row, spec):
            label, name, field_name, column, owner = spec
            if field_name is None and column.type == "links":  # several records, kept in a join table
                join = join_table_name(adder, info.table.name, name)
                ids = [r[0] for r in conn.execute(f"SELECT to_id FROM {join} WHERE from_id = ? ORDER BY to_id", (row["id"],))]
                into = target_table(adder, column)
                ids = [i for i in ids if not samples.is_sample(db.row_by_id(conn, into, i))] if into in registry else ids
                return formatter.text(owner, column, ids)
            if field_name is None and column.type == "link" and row.get(name) is not None:
                into = target_table(adder, column)
                if into in registry and samples.is_sample(db.row_by_id(conn, into, row[name])):
                    return ""
            if field_name is None:
                return formatter.text(owner, column, row.get(name))
            record_id = row.get(name)
            if record_id is None:
                return ""
            key = (owner.name, record_id)
            if key not in linked:
                linked[key] = db.row_by_id(conn, owner.name, record_id)  # read ahead by formatter.prime
            target_row = linked[key]
            if target_row is None or target_row["deleted_at"] or samples.is_sample(target_row):
                return ""
            return formatter.text(owner, column, dict(target_row).get(field_name))

        printed_rows = [dict(r) for r in rows]
        formatter.prime(info, printed_rows)  # each item and place once per section, not once per row (0202)
        entry = {"title": section["title"], "headings": [c[0] for c in columns], "note": section.get("note"),
                 # never silently cut short: say how many are not printed (decision 0117)
                 "more": max(0, total - len(rows)), "total": total, "groups": None, "count": None}
        if section.get("count"):
            entry["count"] = f"{total} {section['count'][0] if total == 1 else section['count'][1]}"
        group = next((c for c in columns if c[1] == section.get("group_by") and c[2] is None), None)
        if group is not None:
            # Grouped by what the group column shows, such as "Kitchen › Pantry › Shelf 3": a parent place comes
            # before the places inside it, a blank last. A repeated heading carries over each printed page.
            keyed = [(value(r, group), r) for r in printed_rows]
            keyed.sort(key=lambda kr: (kr[0] == "", [part.casefold() for part in kr[0].split(display.PATH_SEPARATOR)]))
            others = [c for c in columns if c is not group]
            entry["headings"] = [c[0] for c in others]
            entry["group_heading"] = group[0]
            groups: list[dict] = []
            for text, r in keyed:
                if not groups or groups[-1]["title"] != (text or NO_PLACE):
                    groups.append({"title": text or NO_PLACE, "rows": []})
                groups[-1]["rows"].append([value(r, c) for c in others])
            for g in groups:
                g["count"] = len(g["rows"])
            entry["groups"] = groups
            entry["rows"] = printed_rows
        else:
            entry["rows"] = [[value(r, c) for c in columns] for r in printed_rows]
        sections.append(entry)
    # The emergency numbers from the household's country pack (decision 0193), with their check dates.
    pack = sheet_numbers(conn, registry, current_app.config["TODAY"]()) if sheet.get("country_pack") else None
    return render_template("sheet.html", sheet=sheet, sections=sections, private=private or with_notes, redacted=bool(held) and not detailed,
                           pack=pack, module=module, notes=[] if held else notes, with_notes=with_notes,
                           sample_rows=sample_rows, printed=dates.long(date.today(), dates.household_style(conn)))
