-- More details the household marked as sensitive (decision 0351): one row per detail, by list and detail name, never
-- a value. A module's own private details are not here: they are sensitive by the module's own tag and cannot be
-- taken off. A marked detail is left out of what every helper is sent, from its next request. Each mark made or taken
-- off is a line in core__audit under this table's name.
CREATE TABLE core__sensitive_marks (
    id INTEGER PRIMARY KEY,
    list_name TEXT NOT NULL,
    detail TEXT NOT NULL,
    marked_at TEXT NOT NULL,
    UNIQUE (list_name, detail)
);
