"""Where a Grab list carrier or paper opens on screen (decision 0328): an address only when that page exists, never in a print view."""
from __future__ import annotations

from dashboard.core.records import Records, TableInfo
from dashboard.core.schema import target_table

# Table -> the link columns whose value opens its own page. Only the Grab list asks for this so far.
OPENS = {"grab_list__things": ("carrier", "document")}


def href(store: Records, info: TableInfo, column, value) -> str | None:
    """The page a linked value opens, or None: the column is not one of OPENS, nothing is chosen, the other list is
    switched off, belongs to the private lists, or the record is gone."""
    if column.name not in OPENS.get(info.name, ()) or column.type != "link" or value in (None, ""):
        return None
    target = store.registry.get(target_table(info.module.name, column))
    if target is None or target.table.private:
        return None
    try:
        row = store.get(target.name, int(value))
    except Exception:  # noqa: BLE001 - a missing record just means no link
        return None
    return None if row.get("deleted_at") else f"/t/{target.name}/{int(value)}"
