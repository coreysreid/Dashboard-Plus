"""Turn declared tables and stored values into friendly labels, form fields and text."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from dashboard.core import dates, fraud_guard, naming, optional_links
from dashboard.core.modules import Column
from dashboard.core.records import Records, TableInfo
from dashboard.core.schema import target_table

LIST_COLUMN_LIMIT = 6
OPTION_LIMIT = 500


def _labels(info: TableInfo) -> dict:
    return info.module.labels.get("tables", {}).get(info.table.name, {})


labels_for = _labels  # a table's labels.toml section, for pages that read its `under` or `add_button`


def table_title(info: TableInfo) -> str:
    """The friendly name of a table, from labels.toml if it gives one."""
    return _labels(info).get("title") or info.table.title


def empty_hint(info: TableInfo) -> str | None:
    """What to do first when this table has no records yet, from labels.toml."""
    return _labels(info).get("empty")


# One pattern per situation, for every list (decision 0198). A list's name is written as it is in its heading, as a
# name ("Nothing in Work done yet"), so every list title reads plainly whatever it is.
EMPTY_LIST = "Nothing in {list} yet."
EMPTY_FOR = "Nothing in {list} for {record} yet."
EMPTY_FILTER = "Nothing in {list} matches “{filter}”."
NOTHING_DUE = "Nothing due {when}, from the dates you recorded."


def empty_words(title: str, record: str | None = None) -> str:
    """"Nothing in Vet visits yet." or, on a record's page, "Nothing in Vet visits for Rex yet." (decision 0198)."""
    return EMPTY_FOR.format(list=title, record=record) if record else EMPTY_LIST.format(list=title)


def filtered_words(title: str, chosen: str) -> str:
    """"Nothing in Treatments and medicine matches “Kind is Worming”." when a filter leaves nothing (decision 0198)."""
    return EMPTY_FILTER.format(list=title, filter=chosen)


def nothing_due(when: str) -> str:
    """"Nothing due this week, from the dates you recorded." (decision 0198)."""
    return NOTHING_DUE.format(when=when)


def add_words(info: TableInfo) -> str:
    """How an offer to add to this list reads, on its button and its form's heading: the module's own words
    (labels.toml `add_button`, such as "Add a time the work was done"), or "Add to <list>" (decision 0198)."""
    return _labels(info).get("add_button") or f"Add to {table_title(info)}"


def column_label(info: TableInfo, column: Column) -> str:
    """The friendly name of a column."""
    label = _labels(info).get("columns", {}).get(column.name, {}).get("label")
    return label or column.name.replace("_", " ").capitalize()


def column_help(info: TableInfo, column: Column) -> str | None:
    """The help text shown under a field."""
    return _labels(info).get("columns", {}).get(column.name, {}).get("help") or column.help


def free_text(column: Column) -> bool:
    """A box a person may type anything into: long text, or a short Notes box (decision 0146)."""
    return column.type == "longtext" or column.name in ("notes", "note")


def module_title(name: str) -> str:
    """A module's title by its name, even while it is switched off ("Home layout"), for the words beside an
    optional link (decision 0115). Outside a running app, or for a module not installed, its name in words."""
    from flask import current_app, has_app_context
    if has_app_context():
        found = next((m.title for m in current_app.config.get("LOADED") or [] if m.name == name), None)
        if found:
            return found
    return name.replace("_", " ").capitalize()


def optional_words(info: TableInfo, column: Column, key: str) -> str:
    """The household's words for an optional link (labels.toml `optional`, or the defaults; decision 0115)."""
    return optional_links.words(info, column, key, module_title(optional_links.target_module(column)))


def form_columns(info: TableInfo, hide=()) -> list[Column]:
    """Columns in the order the form should show them, leaving out `hide`.

    labels.toml's `form` sets the order; any required column it leaves out is
    added at the end, so a form can never be impossible to save.
    """
    columns = info.table.columns
    order = _labels(info).get("form")
    if not order:
        return [c for c in columns.values() if c.name not in hide and not c.unseen]
    chosen = [columns[name] for name in order if name in columns]
    chosen += [c for c in columns.values() if c.required and c not in chosen]
    return [c for c in chosen if c.name not in hide and not c.unseen]  # `unseen`: decision 0375


def used_note(info: TableInfo, column: Column) -> str:
    """What a connection is told about a column that only some households use (decision 0406)."""
    shown = _labels(info).get("columns", {}).get(column.name, {}).get("show_when") or {}
    where = " and ".join(f"{name} is {value}" for name, value in shown.items())
    return ("This household chose to sort this way" + (f": send one of the choices whenever {where}" if where else "") +
            ", and leave it out when you are not sure.")


def batch_columns(records: Records, info: TableInfo) -> set[str]:
    """Columns an item's form shows only when it is first added: its amount, use-by date and place
    start its first batch; afterwards they belong to its batches (DESIGN.md 5.7)."""
    hide = set(records._derived(info))
    for other in records._totals_into(info):
        hide |= set(other.table.total["starts_from"])
    return hide


def list_columns(info: TableInfo) -> list[Column]:
    """Columns shown in the grid: labels.toml's `list`, or the first few short ones."""
    columns = info.table.columns
    order = _labels(info).get("list")
    if order:
        return [columns[name] for name in order if name in columns and not columns[name].unseen]
    short = [c for c in columns.values() if c.type not in ("longtext", "links", "file") and not c.unseen]
    return short[:LIST_COLUMN_LIMIT]


def name_column(info: TableInfo) -> Column | None:
    """The column that best names a record: a required text column, else any text column; never a private one."""
    texts = [c for c in info.table.columns.values() if c.type == "text" and not c.sensitive]
    required = [c for c in texts if c.required]
    return (required or texts or [None])[0]


PATH_SEPARATOR = " › "


def path_name(info: TableInfo, rows_by_id: dict, row: dict) -> str:
    """"Kitchen › Pantry › Shelf 3" for a nested record, from rows already loaded by id."""
    names, seen = [], set()
    while row is not None and row["id"] not in seen and len(names) < 12:
        seen.add(row["id"])
        names.append(display_name(info, row))
        parent = row.get(info.table.parent)
        row = rows_by_id.get(int(parent)) if parent not in (None, "") else None
    return PATH_SEPARATOR.join(reversed(names))


def display_name(info: TableInfo, row: dict, records: Records | None = None) -> str:
    """A short human name for a record, used wherever another record links to it. A record of a private table is
    only its list and number, "Medicine doses #4", so its name never carries what it holds (decision 0121)."""
    if records is not None and row.get("deleted_at") and naming.erased_at(records.conn, info.name, row["id"]):
        return naming.ERASED  # decision 0335
    if info.table.private:
        return f"{table_title(info)} #{row['id']}"
    if info.table.record_name and records is not None:
        return naming.record_name(records.conn, records.registry, info, row)  # "3 tins of Kidney beans"
    column = name_column(info)
    value = row.get(column.name) if column else None
    return str(value) if value not in (None, "") else f"{table_title(info)} #{row['id']}"


def subject_noun(registry: dict, info) -> str:
    """"pet" when a private log or plan is about pets (decision 0347), else "person": the word used before Show."""
    from dashboard.core.schema import target_table
    rule = info.table.daily or info.table.calendar or info.table.plan
    target = target_table(info.module.name, info.table.columns[rule["per"]]) if rule else ""
    return "pet" if target.startswith("pets__") else "person"


def private_subject_names(subjects: list[dict], noun: str = "person") -> list[dict]:
    """Who a private log or calendar is for, before Show: "Person 1", "Person 2" in the order shown, never the
    person's name and never a database number (decisions 0123 and 0142). The record number stays only in the link."""
    ordered = sorted(subjects, key=lambda s: s["id"])
    return [{**s, "name": f"{noun.capitalize()} {n}"} for n, s in enumerate(ordered, 1)]


def money_text(cents) -> str:
    return f"{Decimal(int(cents)) / 100:,.2f}"


def _number_text(value) -> str:
    number = Decimal(str(value))
    text = f"{number:f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


class Formatter:
    """Formats values for display, looking up linked records once per page."""

    def __init__(self, records: Records):
        self.records = records
        self._names: dict[tuple[str, int], str] = {}
        self._date_style: str | None = None

    @property
    def date_style(self) -> str:
        if self._date_style is None:
            self._date_style = dates.household_style(self.records.conn)
        return self._date_style

    def target(self, info: TableInfo, column: Column) -> TableInfo:
        return self.records.registry[target_table(info.module.name, column)]

    def prime(self, info: TableInfo, rows, depth: int = 0, only: set | None = None) -> None:
        """Read every record these rows link to in one go per list, with the places around a nested one and the
        records a linked record's own name mentions (a batch's item and place), so a page of 50 rows asks a
        handful of questions rather than several per row (decision 0202). Nothing changes in what is shown.
        `only` names the link columns to read, for a caller that will name just those (a filter, decision 0398)."""
        for column in info.table.columns.values():
            if column.type != "link" or column.optional or (only is not None and column.name not in only):
                continue
            target = self.records.registry.get(target_table(info.module.name, column))
            if target is None:
                continue
            found = self.records.prime(target, {dict(r).get(column.name) for r in rows})
            if found and target.table.record_name and depth < 2:
                self.prime(target, found, depth + 1)

    def link_name(self, target: TableInfo, record_id) -> str:
        key = (target.name, int(record_id))
        if key not in self._names:
            try:
                row = self.records.get(target.name, int(record_id), include_deleted=True)
                if target.table.parent:
                    chain = self.records.ancestors(target, int(record_id))
                    name = path_name(target, {r["id"]: r for r in chain}, chain[-1]) if chain else display_name(target, row)
                else:
                    name = display_name(target, row, self.records)
                self._names[key] = name + (" (deleted)" if row.get("deleted_at") and not name.endswith(naming.ERASED)
                                           else "")
            except Exception:  # noqa: BLE001 - a missing link should never break a page
                self._names[key] = "(missing)"
        return self._names[key]

    def link_with_place(self, info: TableInfo, column: Column, value) -> str:
        """A linked record's name, then its own place's full path ("Water meter — Front yard › Meter box") when the
        column says `with_place` and the record has one. A missing or unreadable place leaves just the name."""
        target = self.target(info, column)
        name = self.link_name(target, value)
        place_column = target.table.columns.get(column.with_place or "")
        if place_column is None or place_column.type != "link" or place_column.unseen:
            return name
        try:
            place_id = self.records.get(target.name, int(value), include_deleted=True).get(place_column.name)
        except Exception:  # noqa: BLE001 - a missing link should never break a page
            return name
        if place_id in (None, ""):
            return name
        return f"{name} — {self.link_name(self.target(target, place_column), place_id)}"

    def category_text(self, info: TableInfo, key) -> str:
        """A ledger category's key as "Groceries › Fruit and vegetables", read once per page (decision 0147)."""
        from dashboard.core import records_ledger as ledger
        if not hasattr(self, "_categories"):
            led = ledger.of_module(self.records.registry, info.module.name)
            self._categories = (led, ledger.category_names(self.records.conn, led) if led else {},
                                ledger.group_names(self.records.conn, led) if led else {})
        led, names, groups = self._categories
        return ledger.category_text(self.records.conn, led, key, names, groups) if led else str(key)

    def text(self, info: TableInfo, column: Column, value) -> str:
        """The value as a person should read it."""
        if value is None or value == "" or value == [] or column.unseen:
            return ""
        kind = column.type
        if column.optional:  # decision 0115: nothing is read from a module that is off, nothing is guessed
            found = optional_links.state(self.records.conn, self.records.registry, info, column,
                                         value if kind == "link" else value[0])
            if found == optional_links.OFF:
                return optional_words(info, column, "kept")
            if found == optional_links.GONE and kind == "link":
                return optional_words(info, column, "gone")
        if kind == "choice":
            return next((c.label for c in column.choices if c.key == value), str(value))
        if info.table.ledger and column.name == "category":  # a stable key in the household's words (0147)
            return self.category_text(info, value)
        led = _plans_of(self.records, info) if column.name == "scope" else None
        if led is not None:  # a Money plan's group or category in the household's words (decision 0154)
            from dashboard.core import records_ledger_plans as plans
            return plans.scope_text(self.records.conn, led, value)
        if kind == "boolean":
            return "Yes" if int(value) else "No"
        if kind == "money":
            return money_text(value)
        if kind in ("measure", "decimal", "integer"):
            text = _number_text(value)
            return f"{text} {column.unit}" if column.unit else text
        if kind == "date":
            return dates.show(value, self.date_style)
        if kind == "datetime":
            text = str(value)  # "20/11/26 09:00", the date the household's way (decision 0111)
            return f"{dates.show(text[:10], self.date_style)} {text[11:16]}".strip()
        if kind == "link":
            if column.with_place:
                return self.link_with_place(info, column, value)
            return self.link_name(self.target(info, column), value)
        if kind == "links":
            target = self.target(info, column)
            return ", ".join(self.link_name(target, v) for v in value)
        return fraud_guard.mask_cards(str(value))  # a card number saved before decision 0141 shows as ••••1234


@dataclass
class Field:
    """Everything a form needs to draw one input."""
    column: Column
    label: str
    help: str | None
    value: object
    error: str | None
    options: list[tuple[str, str]]  # (value, label) for choices and links
    show_when: tuple[str, str] | None = None  # shown only while another choice field has this value
    suggest: bool = False  # offer matches while typing (labels.toml `suggest_from`)
    add_new: str | None = None  # for a link: where to add a new record, with the typed name appended
    search: str | None = None  # for a long link list: where to look past the first OPTION_LIMIT records
    help_answers: list | None = None  # the words for yes and no, for a yes/no that must be answered
    date_style: str | None = None  # for a date: dmy, mdy or ymd, the household's way of writing dates
    follows: str | None = None  # for a link to batches: the field (Item) whose batches these are
    owners: dict | None = None  # with `follows`: each option's owner id, so the list can follow the Item
    things: str | None = None  # with `follows`: what the options are called ("batches"), for a one-line note
    blank: str | None = None  # what leaving a link blank does, in words, instead of "(none)"
    blank_follows: str | None = None  # the choice field (Reason) that the blank words depend on
    blank_words: dict | None = None  # with `blank_follows`: the blank words for each of its choices
    only_when_blank: str | None = None  # shown only while this link field (Which batch) is left blank
    more: bool = False  # kept under "More details" on the form, closed until opened (labels.toml `more`, decision 0176)
    # labels.toml `last_time` (decision 0213): the field this date is remembered by (Item), and the date saved on the
    # newest record for each of its choices, shown as "Last time: 20/05/27" beside the box, never filled in.
    last_for: str | None = None
    last_times: dict | None = None
    last_now: str | None = None  # the date for the record already chosen when the form opens (?item=3)

    kept_private: bool = False  # a saved private value, not sent until the person chooses Show
    # A link with `shows` in its link_rule (decision 0120): where to fetch the chosen record's private detail when
    # the person presses Show ("{id}" is replaced by the chosen record), never sent with the page.
    reveal_link: str | None = None
    reveal_column: str | None = None
    add_first: tuple[str, str] | None = None  # for an empty link list: (where to add one, what they are called)
    # An optional link (decision 0115): `hidden_link` when its module is off, so there is no picker and the saved
    # value is kept as it is; `note` is the household's sentence beside it, such as the repair words.
    hidden_link: bool = False
    note: str | None = None
    # A money ledger's form (decision 0147): its category picker as (group words, [(key, name)]) in the household's
    # own words, and every tag name already used, offered while a person types tags separated by commas.
    groups: list | None = None
    tag_names: list | None = None

    @property
    def name(self) -> str:
        return self.column.name

    @property
    def kind(self) -> str:
        return self.column.type

    @property
    def free_text(self) -> bool:
        """A notes box, where the one "do not keep passwords or ID numbers here" line goes (decision 0146)."""
        return free_text(self.column) and not self.hidden_link


def input_value(column: Column, value):
    """The stored value as it should appear inside a form input."""
    if value is None:
        return [] if column.type == "links" else ""
    if column.type == "money" and isinstance(value, int):
        return f"{Decimal(value) / 100:.2f}"
    if column.type in ("measure", "decimal") and isinstance(value, float):
        return _number_text(value)
    if column.type == "datetime":
        return str(value)[:16]
    if column.type == "links":
        return [str(v) for v in value]
    return fraud_guard.mask_cards(value)  # never put a card number saved before decision 0141 back on a page


BLANK_STARTS_NEW = "Start a new batch"
BLANK_KEEPS = "Keep the batch it has"
BLANK_COUNTED = "Choose the batch you counted"


def owner_field(records: Records, info: TableInfo, column: Column, on_form: list[Column]) -> tuple[str, str] | None:
    """For a link to records that add up into another record (batches of an item): the field on this
    form that chooses that other record, and the batch column that says which one each belongs to.

    Known from the declarations alone: the link's table has a `total` rule whose link points at the
    same table as another link on this form (movements.item and lots.item both point at items)."""
    if column.type != "link":
        return None
    target = records.registry[target_table(info.module.name, column)]
    total = target.table.total
    if not total:
        return None
    owner_table = target_table(target.module.name, target.table.columns[total["link"]])
    rule = info.table.adjusts or {}
    others = [c for c in on_form if c.type == "link" and c.name != column.name
              and target_table(info.module.name, c) == owner_table]
    others.sort(key=lambda c: not (rule.get("link") == column.name and rule.get("belongs_to") == c.name))
    return (others[0].name, total["link"]) if others else None


def blank_choice(records: Records, info: TableInfo, column: Column, on_form: list[Column],
                 editing: bool) -> tuple[str, dict] | None:
    """What leaving "Which batch" blank does, for each reason: (the reason field, {reason: words}).

    Worked out from the `adjusts` rule: reasons that add start a new batch; the others take from the
    batch with the earliest date. labels.toml's `blank = { adds = "…", takes = "…" }` changes the words."""
    rule = info.table.adjusts
    if not rule or rule.get("link") != column.name or not rule.get("belongs_to") or column.required:
        return None
    direction = info.table.columns[rule["direction"]]
    if direction.name not in {c.name for c in on_form}:
        return None
    if editing:  # a saved record keeps its batch when the box is left blank
        return direction.name, {c.key: BLANK_KEEPS for c in direction.choices}
    own = _labels(info).get("columns", {}).get(column.name, {}).get("blank", {})
    takes = "Use the first batch that still has some"
    if rule.get("oldest_first"):
        target = records.registry[target_table(info.module.name, column)]
        date_label = column_label(target, target.table.columns[rule["oldest_first"]]).lower()
        takes = f"Use the batch with the earliest {date_label} date"
    adds, takes = own.get("adds", BLANK_STARTS_NEW), own.get("takes", takes)
    words = {c.key: adds if c.key in rule["adds"] else takes for c in direction.choices}
    for key in (rule.get("counts") or {}).values():  # a stocktake correction always names its batch
        if key in words:
            words[key] = BLANK_COUNTED
    return direction.name, words


def _optional_field(records: Records, info: TableInfo, column: Column, saved: dict | None) -> Field | None:
    """The field for an optional link whose module is off (decision 0115): no picker, nothing sent, and words
    that say whether a link is kept. None for any other column."""
    if not optional_links.is_off(records.registry, info, column):
        return None
    value = (saved or {}).get(column.name)
    if value not in (None, "", []):
        note = optional_words(info, column, "kept_help")
    elif saved is not None:
        note = f"{optional_words(info, column, 'none')} {optional_words(info, column, 'off_help')}"
    else:
        note = optional_words(info, column, "off_help")
    return Field(column, column_label(info, column), None, "", None, [], hidden_link=True, note=note)


def _plans_of(records: Records, info: TableInfo):
    """The money ledger whose monthly Money plans `info` holds (decision 0154), or None."""
    from dashboard.core import records_ledger_plans as plans
    return plans.of_table(records.registry, info)


def _ledger_field(records: Records, info: TableInfo, field: Field, raw, from_form: bool) -> None:
    """A money ledger's category picker, by group in the household's words, and its tags as one box of names
    separated by commas, with the tags already used offered while typing (decision 0147)."""
    from dashboard.core import records_ledger as ledger
    led = ledger.of_module(records.registry, info.module.name)
    if led is None:
        return
    if field.name == "category":
        field.groups = ledger.picker(records.conn, led, raw)
        field.blank = ledger.UNSORTED
        field.value = "" if raw in (None, "") else str(raw)
        return
    field.tag_names = [r[0] for r in records.conn.execute(
        f"SELECT name FROM {led.table('tags')} WHERE deleted_at IS NULL ORDER BY lower(name)")]
    if from_form:
        field.value = ", ".join(raw) if isinstance(raw, (list, tuple)) else str(raw or "")
    else:
        names = {r["id"]: r["name"] for r in records.conn.execute(f"SELECT id, name FROM {led.table('tags')}")}
        field.value = ", ".join(names.get(int(v), "") for v in (raw or []) if int(v) in names)


def build_fields(records: Records, info: TableInfo, values: dict, errors: dict, from_form: bool,
                 editing: bool = False, only: list[str] | None = None, saved: dict | None = None) -> list[Field]:
    """Fields for a form. `values` are stored values, or raw form text when `from_form`.
    `only` lists the columns to ask, in order, for an action's small form (decision 0091).
    `saved` is the record as stored, for an edit form shown again after a problem (optional links, 0115)."""
    formatter = Formatter(records)
    fields = []
    on_form = [info.table.columns[n] for n in only] if only is not None else \
        form_columns(info, batch_columns(records, info) if editing else ())
    rule = info.table.adjusts or {}
    batch_field = rule["link"] if rule.get("belongs_to") and rule["link"] in {c.name for c in on_form} else None
    if saved is None and editing and not from_form:
        saved = values
    for column in on_form:
        hidden = _optional_field(records, info, column, saved)
        if hidden is not None:
            fields.append(hidden)
            continue
        gone = column.optional and saved is not None and optional_links.state(
            records.conn, records.registry, info, column, saved.get(column.name)) == optional_links.GONE
        if gone and not from_form:  # the saved ID is not offered: the person chooses another or leaves it blank
            values = dict(values, **{column.name: None})
        options: list[tuple[str, str]] = []
        follows = owners = None
        if column.type == "choice":
            options = [(c.key, c.label) for c in column.choices]
        elif column.type in ("link", "links"):
            target = formatter.target(info, column)
            name_col = name_column(target)
            rows = records.page(target.name, limit=OPTION_LIMIT, order_by=name_col.name if name_col else "id")
            if target.table.total:  # a used-up batch is history, not something to choose
                rows = [r for r in rows if r[target.table.total["amount"]] or str(r["id"]) == str(values.get(column.name))]
            link_rule = column.link_rule
            if link_rule:  # only the records its link_rule allows (decision 0120); the record service checks on save
                rows = [r for r in rows if all(r[k] == v for k, v in link_rule["where"].items())
                        or str(r["id"]) == str(values.get(column.name))]
            current = values.get(column.name)
            if current not in (None, "") and str(current).isdecimal() and str(current).isascii() and \
                    int(current) not in {r["id"] for r in rows}:  # always offer the record already chosen
                try:
                    rows = list(rows) + [records.get(target.name, int(current), include_deleted=True)]
                except Exception:  # noqa: BLE001 - a missing link should never break a form
                    pass
            if target.table.parent:
                by_id = {r["id"]: dict(r) for r in rows}
                for row in list(by_id.values()):  # parents beyond the first records still name the path
                    parent = row.get(target.table.parent)
                    if parent not in (None, "") and int(parent) not in by_id:
                        for above in records.ancestors(target, int(parent)):
                            by_id.setdefault(above["id"], above)
                options = sorted(((str(r["id"]), path_name(target, by_id, dict(r))) for r in rows),
                                 key=lambda option: option[1].lower())
            elif column.with_place:
                shown = Formatter(records)
                options = [(str(r["id"]), shown.link_with_place(info, column, r["id"])) for r in rows]
            elif link_rule and name_column(target) is None and link_rule["where"]:
                # A record named only by private words (a medication detail): its choice and number, never its text.
                words = " ".join(next((c.label for c in target.table.columns[k].choices if c.key == v), v)
                                 for k, v in link_rule["where"].items())
                options = [(str(r["id"]), f"{words} #{r['id']}") for r in rows]
            else:
                options = [(str(r["id"]), display_name(target, r, records)) for r in rows]
            related = owner_field(records, info, column, on_form)
            if related:  # batches: the form shows only those of the item chosen
                follows = related[0]
                owners = {str(r["id"]): str(r[related[1]]) for r in rows if r[related[1]] is not None}
            elif link_rule and link_rule["same"] and column.type == "link":
                # Only the chosen person's own medication details are listed, and the list follows that person.
                theirs, mine = next(iter(link_rule["same"].items()))
                if mine in {c.name for c in on_form}:
                    follows = mine
                    owners = {str(r["id"]): str(r[theirs]) for r in rows if r[theirs] is not None}
        raw = values.get(column.name)
        value = raw if from_form else input_value(column, raw)
        help_text = column_help(info, column)
        if column.type == "date":
            if value and dates.is_stored(str(value)):  # a stored or default date, not what was typed
                value = dates.show(value, formatter.date_style)
            hint = dates.HINTS[formatter.date_style] + "."
            help_text = f"{hint} {help_text}" if help_text else hint
        if column.type == "link" and value not in (None, ""):
            value = str(value)
        shown = _labels(info).get("columns", {}).get(column.name, {}).get("show_when")
        add_new = search = None
        if column.type == "link":
            target = formatter.target(info, column)
            name_col = name_column(target)
            if name_col is not None and not follows:  # a batch is not started by typing a name for it
                add_new = f"/t/{target.name}/new?{name_col.name}="
                if len(options) >= OPTION_LIMIT:
                    search = f"/t/{target.name}/suggest?column={name_col.name}"
        field = Field(column, column_label(info, column), help_text,
                      value, errors.get(column.name), options,
                      next(iter(shown.items())) if shown else None,
                      (info.table.name, column.name) in info.module.catalogues, add_new, search,
                      _labels(info).get("columns", {}).get(column.name, {}).get("answers"),
                      formatter.date_style if column.type == "date" else None, follows, owners)
        field.more = bool(_labels(info).get("columns", {}).get(column.name, {}).get("more"))
        last_for = _labels(info).get("columns", {}).get(column.name, {}).get("last_time")
        if last_for and not editing and last_for in {c.name for c in on_form}:
            field.last_for, field.last_times = last_for, last_times(records, info, column.name, last_for,
                                                                     formatter.date_style)
            field.last_now = field.last_times.get(str(values.get(last_for) or ""))
        if gone:
            field.note = optional_words(info, column, "missing")
        if column.type in ("link", "links") and not options and not follows:
            # Nothing to choose yet: offer to add one in a new tab, so what is typed here is kept (Lane B, batch 18).
            target = formatter.target(info, column)
            field.add_first = (f"/t/{target.name}/new", table_title(target))
        if follows:
            field.things = table_title(formatter.target(info, column)).lower() if not column.link_rule \
                else column_label(info, column).lower()
        if column.type == "link" and column.link_rule.get("shows"):
            field.reveal_link = f"/t/{formatter.target(info, column).name}/{{id}}/reveal"
            field.reveal_column = column.link_rule["shows"]
        if info.table.ledger and column.name in ("category", "tags"):
            _ledger_field(records, info, field, raw, from_form)
        if column.name == "scope" and _plans_of(records, info):  # a Money plan's group or category (0154)
            from dashboard.core import records_ledger_plans as plans
            field.groups = plans.picker(records.conn, _plans_of(records, info), raw)
            field.blank = "Choose a group or a category"
            field.value = "" if raw in (None, "") else str(raw)
        own_blank = _labels(info).get("columns", {}).get(column.name, {}).get("blank")
        if isinstance(own_blank, str):  # "I do not know" for an optional link (decision 0120)
            field.blank = own_blank
        words = blank_choice(records, info, column, on_form, editing)
        if words:
            field.blank_follows, field.blank_words = words
            field.blank = words[1].get(values.get(words[0])) or "(none)"
        if batch_field and column.name in rule["new_batch"].values() and column.name != batch_field:
            field.only_when_blank = batch_field  # a use-by date and place typed here are for a new batch only
        # A saved private value is sent only when the person chooses Show; one still unopened when a save
        # was refused stays closed and kept, so the next save cannot erase it (decision 0064).
        if column.sensitive and (field.value not in (None, "") if not from_form else
                                 editing and column.name in (values.get("_keep_private") or ())):
            field.kept_private, field.value = True, ""
        fields.append(field)
    return fields


def last_times(records: Records, info: TableInfo, column: str, owner: str, style: str) -> dict[str, str]:
    """For each record chosen in `owner` (an item), the date in `column` on its newest record that has one (0213).

    A Stock in starts a batch, so where this table adds to batches by `owner` (`adjusts` with `belongs_to`) and the date
    is copied to a new batch, the batches are read instead: a batch started on the item's own form counts too."""
    table, owner_column, date_column = info.name, owner, column
    rule = info.table.adjusts or {}
    copied = [there for there, here in (rule.get("new_batch") or {}).items() if here == column]
    if rule.get("belongs_to") == owner and copied:
        batches = records.registry.get(target_table(info.module.name, info.table.columns[rule["link"]]))
        if batches is not None:
            table, date_column = batches.name, copied[0]
    rows = records.conn.execute(
        f"SELECT {owner_column} AS owner, {date_column} AS value FROM {table} WHERE id IN (SELECT MAX(id) FROM {table} "
        f"WHERE deleted_at IS NULL AND {date_column} IS NOT NULL AND {date_column} != '' GROUP BY {owner_column})")
    return {str(r["owner"]): dates.show(r["value"], style) for r in rows if r["owner"] is not None}


def values_from_form(info: TableInfo, form, date_style: str = dates.DAY_FIRST, hide=(),
                     only: list[str] | None = None) -> tuple[dict, dict]:
    """Read the submitted form into values for the record service, and any dates that could not be read.

    Dates are typed the household's way (20/05/27) and handed on as 2027-05-20. `only` reads just those
    columns, for an action's small form."""
    values, problems = {}, {}
    kept = set(form.getlist("_keep_private")) if hasattr(form, "getlist") else set()
    for column in ([info.table.columns[n] for n in only] if only is not None else form_columns(info, hide)):
        if column.name in kept and column.sensitive:
            continue  # a private detail the person didn't open stays exactly as saved
        if column.type == "date" and form.get(column.name, "").strip():
            try:
                values[column.name] = dates.parse(form.get(column.name), date_style)
            except ValueError as error:
                problems[column.name] = str(error)
        elif column.type == "links" and info.table.ledger and column.name == "tags":
            from dashboard.core import records_ledger as ledger  # typed names, made into tags when saved (decision 0147)
            values[column.name] = {"names": ledger.tag_names(form.get(column.name, ""))}
        elif column.type == "links":
            values[column.name] = form.getlist(column.name)
        elif column.type == "boolean" and column.required_when:
            values[column.name] = form.get(column.name, "")  # an explicit yes or no, or no answer yet
        elif column.type == "boolean":
            values[column.name] = "yes" if form.get(column.name) else "no"
        else:
            values[column.name] = form.get(column.name, "")
    return values, problems


def actor_text(actor: str, conn=None, several: bool | None = None) -> str:
    """Who made a change, in plain words. A "person" line was made before anyone could sign in: it reads "You" while
    Who uses Dashboard Plus lists one person, and never names one person once it lists more (decision 0309); a
    `user:<uid>` line names that person from that list (`conn`). A page that names many lines passes `several`
    (users.more_than_one, asked once) so the list is not asked again for every line."""
    from dashboard.core import users
    if actor == "person":
        if several is None:
            several = users.more_than_one(conn)
        return users.BEFORE_SIGN_IN if several else "You"
    if actor.startswith(users.ACTOR_PREFIX):
        return users.actor_name(conn, actor) or users.UNKNOWN_USER
    kind, _, name = actor.partition(":")
    if kind == "computer":  # brought in by a sync (decision 0381)
        found = conn.execute("SELECT name FROM core__sync_peers WHERE link_id = ?", (name,)).fetchone() if conn else None
        return f"{found[0]}, in a sync" if found else "Another computer, in a sync"
    return {"agent": f"Connection '{name}'", "module": f"The {name} module", "import": f"Import '{name}'"}.get(
        kind, "The program")


ACTION_TEXT = {"create": "added this", "update": "changed", "delete": "deleted this", "restore": "restored this",
               "accept": "accepted a suggestion", "reject": "rejected a suggestion",
               "action": "used a button", "undo": "undid a button",
               # one reminder per policy (decision 0117)
               "reminder_moved": "moved this reminder between lists", "reminder_returned": "moved this reminder back",
               "sample": "marked this as a sample", "not_sample": "said this is not a sample",  # decision 0411
               naming.ERASED_ACTION: "erased this for good",  # decision 0335
               "reminder_kept": "chose to keep this reminder here", "reminder_later": "chose to decide later"}


def action_words(info: TableInfo, action: dict) -> tuple[str, str]:
    """A one-step action's button words and its notice once pressed; labels.toml may reword both (decision 0075)."""
    words = _labels(info).get("actions", {}).get(action["key"], {})
    return words.get("label") or action["label"], words.get("done") or action["done"]


def operation_text(records: Records, info: TableInfo, entry: dict) -> str | None:
    """A history line for an action that added a record: "used Mark done: added Clean the gutters, done
    19/11/26", or for its Undo "undid Mark done: removed ...". A one-step button (decision 0112) reads "used
    Mark returned" and "undid Mark returned". None for any other history entry."""
    if entry["action"] in ("unit_change", "unit_change_undo", "on_order_received", "on_order_received_undo",
                          "stock_split", "stock_split_undo") \
            and isinstance(entry.get("after"), dict):
        return entry["after"].get("words")  # Change unit (decision 0163) and Received (decision 0324), and Undo
    if entry["action"] == "update" and isinstance(entry.get("after"), dict) and entry["after"].get("_words"):
        return entry["after"]["_words"]  # taken from Stock, or put back (decision 0182)
    if entry["action"] not in ("action", "undo") or not isinstance(entry.get("after"), dict):
        return None
    after = entry["after"]
    action = next((a for a in info.table.actions if a["key"] == after.get("key")), None)
    label = action_words(info, action)[0] if action else after.get("key", "a button")
    if not after.get("added_table"):
        return f"used {label}" if entry["action"] == "action" else f"undid {label}"
    other = records.registry.get(after.get("added_table", ""))
    name = "a record"
    if other is not None:
        try:
            name = display_name(other, records.get(other.name, after["added"], include_deleted=True), records)
        except Exception:  # noqa: BLE001 - a history line must never break the page
            name = f"a {table_title(other).lower()} entry"
    return f"used {label}: added {name}" if entry["action"] == "action" else f"undid {label}: removed {name}"


def action_word(info: TableInfo, action: dict, name: str) -> str | None:
    """One more of an action's words (its form's title or intro, or its Undo button), from labels.toml first."""
    return _labels(info).get("actions", {}).get(action["key"], {}).get(name) or action.get(name)


def undo_word(info: TableInfo, action: dict | None) -> str | None:
    """The Undo button's words for a saved action: its own words, or plain "Undo" for a one-step button
    (decision 0112). A form that names no Undo words offers none, as before."""
    if action is None:
        return None
    return action_word(info, action, "undo") or (None if action.get("adds") else "Undo")


def actions_for(info: TableInfo, record: dict | None) -> list[dict]:
    """The buttons a record's page offers now: those whose `show_when` matches the record. An action that
    adds a record opens its small form (a link); the others are pressed at once (a small POST form)."""
    if not record or record.get("deleted_at"):
        return []
    return [{"key": a["key"], "label": action_words(info, a)[0], "form": bool(a.get("adds"))}
            for a in info.table.actions if all(record.get(k) == v for k, v in a["show_when"].items())]


def done_words(info: TableInfo, key: str | None) -> str | None:
    """The notice after a one-step action was pressed, such as "Marked as returned today.", or None.
    (An action that adds a record has its own notice, worked out from what it saved.)"""
    action = next((a for a in info.table.actions if a["key"] == key and not a.get("adds")), None)
    return action_words(info, action)[1] if action else None
