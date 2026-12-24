-- Sync between a household's computers (decision 0381). Every row here belongs to one connected computer
-- (`link_id`, random, the same on both computers). The key and the address of a connected computer are never here:
-- they are in data/secrets/, so that a backup or a copied data file never connects to anything.

-- One row per connected computer, kept after it is taken off so that history can still name it. The two epochs are
-- both computers' restore counts (core__sync_epochs) at the last sync: a different one means a backup was put back
-- since, so nothing remembered below may be trusted. `problem` is a short word for what went wrong last, or empty.
CREATE TABLE core__sync_peers (
    link_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    epoch_here INTEGER,
    epoch_there INTEGER,
    synced_at TEXT,
    tried_at TEXT,
    problem TEXT NOT NULL DEFAULT ''
);

-- What both computers last agreed one record holds, as marks: a one-way check of each detail's value (never the
-- value), except an amount in stock, which is kept as the number so that changes on both sides can be added up.
CREATE TABLE core__sync_base (
    link_id TEXT NOT NULL,
    list_name TEXT NOT NULL,
    global_id TEXT NOT NULL,
    marks TEXT NOT NULL,
    PRIMARY KEY (link_id, list_name, global_id)
) WITHOUT ROWID;

-- Changes from the main computer saved here that it has not heard about yet, so an interrupted sync loses nothing.
CREATE TABLE core__sync_unconfirmed (
    link_id TEXT NOT NULL,
    list_name TEXT NOT NULL,
    global_id TEXT NOT NULL,
    marks TEXT NOT NULL,
    PRIMARY KEY (link_id, list_name, global_id)
) WITHOUT ROWID;

-- What needs a choice on Review: one detail changed on both computers ('detail'), a record deleted on one and
-- changed on the other ('deleted'), or a change that could not be saved ('refused', with a word for why).
-- `theirs` is the other computer's value; `keep` is 1 once a person chose this computer's, to be told at the next sync.
CREATE TABLE core__sync_choices (
    id INTEGER PRIMARY KEY,
    link_id TEXT NOT NULL,
    list_name TEXT NOT NULL,
    global_id TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL CHECK (kind IN ('detail', 'deleted', 'refused')),
    reason TEXT NOT NULL DEFAULT '',
    theirs TEXT NOT NULL DEFAULT 'null',
    marks TEXT NOT NULL DEFAULT '{}',
    keep INTEGER NOT NULL DEFAULT 0,
    found_at TEXT NOT NULL,
    UNIQUE (link_id, list_name, global_id, detail, kind)
);
