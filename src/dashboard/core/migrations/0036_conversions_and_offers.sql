-- Decision 0383. The household's own conversions: 1 of `from_unit` is `amount` of `to_unit`, for one record of a list
-- (dog food: 1 scoop = 25 g) or, with no list, for everything. Standard units (g and kg) need no row.
CREATE TABLE core__unit_conversions (
    id INTEGER PRIMARY KEY,
    list_name TEXT,                   -- the list of the item it is for, NULL for everything
    record_id INTEGER,                -- the item
    from_unit TEXT NOT NULL CHECK (length(from_unit) BETWEEN 1 AND 40),
    amount TEXT NOT NULL,             -- an exact decimal, more than 0
    to_unit TEXT NOT NULL CHECK (length(to_unit) BETWEEN 1 AND 40),
    created_at TEXT NOT NULL,
    CHECK ((list_name IS NULL) = (record_id IS NULL))
);

-- A list one person offers to hand to another (decision 0383, reworked from 0312): it stays where it is until the
-- other person says yes. Names of lists and people's permanent IDs only.
CREATE TABLE core__list_offers (
    list_name TEXT PRIMARY KEY,       -- the first list of the set
    from_kind TEXT NOT NULL CHECK (from_kind IN ('person', 'group')),
    from_uid TEXT NOT NULL,           -- whose it was when it was offered; anything else and the offer is void
    offered_by TEXT NOT NULL,
    to_uid TEXT NOT NULL,
    offered_at TEXT NOT NULL
);

-- "Stop seeing": what somebody shares with a person who does not want to see it (decision 0383, reworked from 0312).
CREATE TABLE core__shares_put_away (
    list_name TEXT NOT NULL,
    shared_by TEXT NOT NULL,
    user_uid TEXT NOT NULL,
    put_away_at TEXT NOT NULL,
    PRIMARY KEY (list_name, shared_by, user_uid)
);
