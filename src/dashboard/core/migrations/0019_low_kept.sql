-- Running low kept each day (decision 0236): on one local day, how many records were below their minimum (the
-- Running low list on Home), how many of those had none left, and which records they were, as a JSON list of
-- {"table": ..., "id": ...}. One row per day; a later look the same day replaces the earlier one, so the row holds
-- the day's last state. Only the days the dashboard was open have a row: a missing day is unknown, never "nothing
-- low". No names or amounts are copied here; names are looked up when shown. Nothing here is a record.
CREATE TABLE core__low_kept (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL UNIQUE CHECK (length(day) = 10),
    low INTEGER NOT NULL CHECK (low >= 0),
    none_left INTEGER NOT NULL CHECK (none_left >= 0 AND none_left <= low),
    items TEXT NOT NULL,
    kept_at TEXT NOT NULL
);
