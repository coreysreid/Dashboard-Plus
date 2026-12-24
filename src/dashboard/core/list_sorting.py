"""Sorting a list by up to three columns, A to Z or Z to A, as a person would sort a sheet (decision 0380)."""
from __future__ import annotations

MAX_LEVELS = 3
SEPARATOR, BACKWARDS = ",", ":desc"


def parse(text, allowed, desc_first: bool = False) -> list[tuple[str, bool]]:
    """The levels in `text`, "name,price:desc" as [("name", False), ("price", True)]: only columns in `allowed`, each
    once, at most three; anything else is left out. `desc_first` is the older `desc=1` that turned the first level
    around when it did not say which way itself."""
    levels: list[tuple[str, bool]] = []
    for part in str(text or "").split(SEPARATOR):
        part = part.strip()
        backwards = part.endswith(BACKWARDS)
        name = part[:-len(BACKWARDS)] if backwards else part
        if name in allowed and name not in [n for n, _ in levels] and len(levels) < MAX_LEVELS:
            levels.append((name, backwards or (desc_first and not levels and not part.endswith(":asc"))))
    return levels


def encode(levels) -> str:
    """The levels as they go in an address and in a saved view."""
    return SEPARATOR.join(name + (BACKWARDS if backwards else "") for name, backwards in levels)


def _literal(text: str) -> str:
    return "'" + str(text).replace("'", "''") + "'"


def _name_column(table) -> str | None:
    """What names a record of `table`: a required public text column, else any public text one."""
    texts = [c for c in table.columns.values() if c.type == "text" and not c.sensitive]
    required = [c for c in texts if c.required]
    return (required or texts or [None])[0].name if (required or texts) else None


def order_by(registry: dict, info, levels) -> str:
    """The ORDER BY words for `levels` (checked column names only). Text sorts without regard to capitals, a choice by
    the words shown for it, a link by the name of what it links to; a blank is always last, in either direction; the
    record's number breaks any tie, the way the last level goes."""
    from dashboard.core.schema import target_table
    parts, backwards = [], False
    for name, backwards in levels:
        direction = "DESC" if backwards else "ASC"
        if name == "id":
            parts.append(f"{info.name}.id {direction}")
            continue
        column, here = info.table.columns.get(name), f"{info.name}.{name}"
        if column is None:  # created_at, updated_at
            parts.append(f"{here} {direction}")
            continue
        if column.type == "choice":
            cases = " ".join(f"WHEN {_literal(c.key)} THEN {_literal(c.label)}" for c in column.choices)
            expr = f"CASE {here} {cases} ELSE {here} END COLLATE NOCASE"
        elif column.type == "link":
            target = registry.get(target_table(info.module.name, column))
            label = _name_column(target.table) if target is not None else None
            expr = (f"(SELECT t.{label} FROM {target.name} t WHERE t.id = {here}) COLLATE NOCASE" if label else here)
        elif column.type in ("text", "longtext"):
            expr = f"{here} COLLATE NOCASE"
        else:
            expr = here
        parts.append(f"({here} IS NULL OR {here} = '') ASC" if column.type in ("text", "longtext", "choice", "link")
                     else f"{here} IS NULL ASC")
        parts.append(f"{expr} {direction}")
    direction = "DESC" if backwards else "ASC"
    return ", ".join(parts + [f"{info.name}.id {direction}"]) if parts else f"{info.name}.id ASC"
