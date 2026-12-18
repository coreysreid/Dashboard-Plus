-- Whose records are whose (decision 0311, stage 3 of per-person logins). Kept beside the household's records, never
-- inside them: no module table, record, permanent ID, revision or history line changes, so a backup made before this
-- step restores and an older program still opens the file.
-- core__record_owners: one row per record of a health list, a private list or a Money list. `owner` is
-- `user:<uid>` (a person in Who uses Dashboard Plus) or `child:<permanent ID of a People record>` (a child's records,
-- seen by the one person named as the child's carer). `how` says where the row came from: `upgrade` (a record kept
-- before this step, given to the household's first owner), `created`, or `filled` (a record found later without a
-- row, given to the first owner). No foreign key: a restore can bring back records whose rows came with them.
-- core__carers: the one person who uses Dashboard Plus named as a child's carer, by the child's People permanent ID.
-- Nothing here is exported, kept ready for other computers or given to a helper.
CREATE TABLE IF NOT EXISTS core__record_owners (
    table_name TEXT NOT NULL,
    record_id INTEGER NOT NULL,
    owner TEXT NOT NULL CHECK (owner LIKE 'user:%' OR owner LIKE 'child:%'),
    how TEXT NOT NULL CHECK (how IN ('upgrade', 'created', 'filled')),
    at TEXT NOT NULL,
    PRIMARY KEY (table_name, record_id)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS core__record_owners__owner__idx ON core__record_owners(table_name, owner, record_id);
CREATE TABLE IF NOT EXISTS core__carers (
    people_global_id TEXT PRIMARY KEY,
    carer_uid TEXT NOT NULL CHECK (length(carer_uid) = 36),
    named_at TEXT NOT NULL,
    named_by TEXT NOT NULL
);
