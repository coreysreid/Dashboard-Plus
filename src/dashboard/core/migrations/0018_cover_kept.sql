-- Days of cover kept each day (decision 0235): for each supply (by its table, such as "stock__items"), the days of
-- cover Home worked out on one local day, beside the aim and the people and pets it was worked out for. One row per
-- supply per day; a later figure the same day replaces the earlier one, so the row holds the day's last figure. Only
-- the days the dashboard was open have a row: a missing day is unknown, never zero. Nothing here is a record.
CREATE TABLE core__cover_kept (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL CHECK (length(day) = 10),
    supply TEXT NOT NULL CHECK (length(supply) BETWEEN 3 AND 120),
    days REAL NOT NULL CHECK (days >= 0),
    target_days REAL NOT NULL,
    people INTEGER,
    pets INTEGER,
    kept_at TEXT NOT NULL,
    UNIQUE (supply, day)
);
