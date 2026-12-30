"""What the Stock page shows (decision 0412): each item with its places, soonest use-by date and whether it is low, the food categories the household chose (0406), and the narrowing by category and search that every view shares."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from dashboard.core import list_filters, samples, watch

ITEMS, LOTS, PLACES = "stock__items", "stock__lots", "stock__places"
FOOD = "pantry"  # the key Food has had since before decision 0406
SORTING = "food_sorting"  # the household choice: one, group or type
UNSORTED = "none"
NOT_SORTED_YET = "Food, not sorted yet"


@dataclass
class Item:
    id: int
    name: str
    category: str  # a key of `categories`
    category_words: str
    have: float
    keep: float | None
    unit: str
    places: list[tuple[int | None, float]] = field(default_factory=list)  # (place, how much of it is there)
    due: str | None = None  # "expires 05/01/27 (in 6 days)", of its soonest batch within the warning days
    days: int | None = None
    due_amount: float | None = None  # what that batch holds
    due_more: int = 0  # other batches within the warning days
    sample: bool = False

    @property
    def low(self) -> str | None:
        """"low" below its Keep at least, "getting" exactly at it (decision 0412)."""
        if not self.keep or self.have > self.keep:
            return None
        return "getting" if self.have == self.keep else "low"


def finer(info):
    """The column holding the finer food category this household sorts by, or None while it has one Food category."""
    return next((c for c in info.table.columns.values() if c.used_when.get("choice") == SORTING and not c.unseen), None)


def categories(info) -> list[tuple[str, str]]:
    """Every category the household uses as (key, words), in order: food first, its finer ones in place of Food."""
    column, kind = info.table.columns["category"], finer(info)
    found = []
    for choice in column.choices:
        if choice.key == FOOD and kind is not None:
            found += [(f"{FOOD}.{c.key}", c.label) for c in kind.choices] + [(f"{FOOD}.{UNSORTED}", NOT_SORTED_YET)]
        else:
            found.append((choice.key, choice.label))
    return found


def category_of(info, row) -> str:
    kind = finer(info)
    if row["category"] != FOOD or kind is None:
        return row["category"]
    return f"{FOOD}.{row[kind.name] or UNSORTED}"


def read(conn, registry: dict, today: date) -> list[Item]:
    """Every item, A to Z."""
    info, words = registry[ITEMS], dict(categories(registry[ITEMS]))
    found = {}
    for row in conn.execute(f"SELECT * FROM {ITEMS} WHERE deleted_at IS NULL"):
        key = category_of(info, row)
        found[row["id"]] = Item(row["id"], row["name"] or f"Item #{row['id']}", key, words.get(key, "No category"),
                                float(row["quantity"] or 0), None if row["minimum"] is None else float(row["minimum"]),
                                (row["unit"] or "").strip(), sample=samples.is_sample(row))
    if LOTS in registry:
        batches = {}
        for lot in conn.execute(f"SELECT id, item, place, quantity FROM {LOTS} WHERE deleted_at IS NULL AND quantity > 0"):
            batches[lot["id"]] = lot
            item = found.get(lot["item"])
            if item is not None:
                there = dict(item.places)
                there[lot["place"]] = round(there.get(lot["place"], 0) + float(lot["quantity"]), 6)
                item.places = list(there.items())
        for due in watch.expiring(conn, registry, today, only={LOTS}):  # soonest first, in Needs attention's own words
            lot = batches.get(due.record_id)
            item = found.get(lot["item"]) if lot is not None else None
            if item is None:
                continue
            if item.due is None:
                item.due, item.days, item.due_amount = due.detail, int(due.sort_key), float(lot["quantity"])
            else:
                item.due_more += 1
    return sorted(found.values(), key=lambda i: (list_filters.fold(i.name), i.id))


def place_paths(conn, registry: dict) -> dict[int, str]:
    """Each place's full path, "Kitchen › Pantry › Shelf 3"; none when this person may not see the places."""
    if PLACES not in registry:
        return {}
    rows = {r["id"]: r for r in conn.execute(f"SELECT id, name, inside FROM {PLACES} WHERE deleted_at IS NULL")}
    paths = {}
    for start in rows:
        names, seen, at = [], set(), start
        while at in rows and at not in seen:
            seen.add(at)
            names.append(rows[at]["name"] or "")
            at = rows[at]["inside"]
        paths[start] = " › ".join(reversed(names))
    return paths


def needs_action(items: list[Item]) -> tuple[list[Item], list[Item]]:
    """(Use soon, soonest date first; Buy more, below the limit first, then at it). An item in both is in the first only."""
    soon = sorted((i for i in items if i.due is not None), key=lambda i: (i.days, list_filters.fold(i.name)))
    buy = sorted((i for i in items if i.due is None and i.low), key=lambda i: (i.low != "low", list_filters.fold(i.name)))
    return soon, buy


def searched(items: list[Item], words: str) -> list[Item]:
    wanted = list_filters.fold(words)
    return [i for i in items if wanted in list_filters.fold(i.name)] if wanted else items


# ----- the same narrowing on the Table view, which filters with its own conditions (decision 0394) --------------------

def conditions(info, category: str, words: str) -> list[list_filters.Condition]:
    """A category and a search as the Table view's conditions: at most three, which is all it takes."""
    found = []
    if category:
        main, _, kind = category.partition(".")
        found.append(list_filters.Condition("category", "is", main))
        if kind and finer(info) is not None:
            found.append(list_filters.Condition(finer(info).name, "empty") if kind == UNSORTED
                         else list_filters.Condition(finer(info).name, "is", kind))
    if words:
        found.append(list_filters.Condition("name", "contains", words))
    return found


def narrowing(info, asked: list) -> tuple[str, str]:
    """The category and search that the Table view's conditions mean, or blanks when they say something else."""
    category = next((c.value for c in asked if c.column == "category" and c.op == "is"), "")
    kind = finer(info)
    if category == FOOD and kind is not None:
        category = next((f"{FOOD}.{UNSORTED if c.op == 'empty' else c.value}" for c in asked
                         if c.column == kind.name and c.op in ("is", "empty")), "")
    words = next((c.value for c in asked if c.column == "name" and c.op == "contains"), "")
    return (category, words) if conditions(info, category, words) == list(asked) else ("", "")


def unsorted(conn, info) -> list:
    """Food with no finer category yet, A to Z; none while the household has one Food category."""
    kind = finer(info)
    if kind is None:
        return []
    return conn.execute(f"SELECT * FROM {ITEMS} WHERE deleted_at IS NULL AND category = ? AND {kind.name} IS NULL "
                        f"ORDER BY name COLLATE NOCASE, id", (FOOD,)).fetchall()
