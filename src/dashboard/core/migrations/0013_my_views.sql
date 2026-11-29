-- My views (decision 0155): pages the household builds itself from displays and lists the modules already declare.
-- One row per view. `panels` holds only the definition, as JSON: for each of up to three panels its kind, the list
-- and declared key it reads, the subject's local number and permanent ID, the period, and for a table its columns,
-- one filter and a sort. Never a value, a total, rendered HTML, a formula or a query. `version` is the shape of that
-- definition, so a later program can read an older one. A deleted view keeps its row (deleted_at) for Undo. Each
-- change is also a line in core__audit (table_name core__views, record_id the view's id) with before and after.
CREATE TABLE core__views (
    id INTEGER PRIMARY KEY,
    view_key TEXT NOT NULL UNIQUE,
    version INTEGER NOT NULL DEFAULT 1,
    name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 60),
    on_home INTEGER NOT NULL DEFAULT 0 CHECK (on_home IN (0, 1)),
    panels TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(panels) AND json_type(panels) = 'array'),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    deleted_at TEXT
);
