-- What crossed (decision 0353): for each connection, one row per list and day of how many records it was sent
-- ('read') or sent in ('suggested'), and over how many requests. Names of lists and counts only: never a value, a
-- record's name or its number. span is a day (2026-12-22), then for whole months over a year old a month (2026-12),
-- and over five years old the one word 'earlier', so a connection's record cannot keep growing.
CREATE TABLE core__connection_crossings (
    connection_id INTEGER NOT NULL REFERENCES core__connections(id) ON DELETE CASCADE,
    span TEXT NOT NULL,
    list_name TEXT NOT NULL,
    what TEXT NOT NULL CHECK (what IN ('read', 'suggested')),
    records INTEGER NOT NULL CHECK (records >= 0),
    requests INTEGER NOT NULL CHECK (requests >= 0),
    PRIMARY KEY (connection_id, span, list_name, what)
) WITHOUT ROWID;
