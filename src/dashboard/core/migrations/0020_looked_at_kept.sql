-- Questions looked at, kept each day (decision 0237): for each module with "Have you thought about…?" questions,
-- how many of the questions that fit the household had a current answer on one local day, and how many fit. One row
-- per module per day; a later count the same day replaces the earlier one, so the row holds the day's last count.
-- Only the days Home or the questions list was opened have a row: a missing day is unknown, never zero. No answers
-- or question words are copied here. Nothing here is a record.
CREATE TABLE core__looked_at_kept (
    id INTEGER PRIMARY KEY,
    day TEXT NOT NULL CHECK (length(day) = 10),
    module TEXT NOT NULL CHECK (length(module) BETWEEN 1 AND 60),
    looked_at INTEGER NOT NULL CHECK (looked_at >= 0),
    fit INTEGER NOT NULL CHECK (fit >= looked_at),
    kept_at TEXT NOT NULL,
    UNIQUE (module, day)
);
