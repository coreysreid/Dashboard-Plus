-- The yes that lets one connection read sensitive details (decision 0368): one row for each detail given, by list and
-- detail name, never a value; when, and which owner said yes with their password (their uid). A detail with no row is
-- kept back, so one that becomes sensitive later, or that an update adds, is not covered by a yes from before. Taking
-- back a list, or its tick for sensitive details, deletes its rows; a restore deletes them all.
CREATE TABLE IF NOT EXISTS core__connection_sensitive (
    connection_id INTEGER NOT NULL REFERENCES core__connections(id) ON DELETE CASCADE,
    list_name TEXT NOT NULL,
    detail TEXT NOT NULL,
    given_at TEXT NOT NULL,
    given_by TEXT NOT NULL CHECK (length(given_by) = 36),
    PRIMARY KEY (connection_id, list_name, detail)
) WITHOUT ROWID;
-- What crossed (decision 0353) also says how many of the records read had a sensitive detail in them. The same days,
-- months and total as core__connection_crossings; names of lists and counts only.
CREATE TABLE IF NOT EXISTS core__connection_crossings_sensitive (
    connection_id INTEGER NOT NULL REFERENCES core__connections(id) ON DELETE CASCADE,
    span TEXT NOT NULL,
    list_name TEXT NOT NULL,
    records INTEGER NOT NULL CHECK (records >= 0),
    PRIMARY KEY (connection_id, span, list_name)
) WITHOUT ROWID;
