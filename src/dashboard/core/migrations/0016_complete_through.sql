-- Outcomes, first stage (decision 0185): what the household said about one monthly count ("measure"), such as
-- "stock__movements.thrown_away": every entry is in from `since` through `through`, both local dates. One row per
-- time it was said, kept as history. The latest row not taken back is what holds now; taking it back sets
-- taken_back_at, and Undo clears it again. Only a person on this program's own pages says it: there is no helper
-- address for it, and `said_by` can only be 'person'. Nothing here is a count: counts are read fresh every time.
CREATE TABLE core__complete_through (
    id INTEGER PRIMARY KEY,
    measure TEXT NOT NULL CHECK (length(measure) BETWEEN 3 AND 120),
    since TEXT NOT NULL,
    through TEXT NOT NULL,
    said_at TEXT NOT NULL,
    said_by TEXT NOT NULL DEFAULT 'person' CHECK (said_by = 'person'),
    taken_back_at TEXT,
    CHECK (since <= through)
);
CREATE INDEX core__complete_through__measure ON core__complete_through (measure, taken_back_at);
