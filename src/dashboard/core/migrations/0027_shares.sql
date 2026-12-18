-- Sharing between people (decision 0312, stage 4 of per-person logins). Kept beside the household's records, never
-- inside them: no module table, record, permanent ID or revision changes, so a backup made before this step restores.
-- core__shares: one offer each, by one person who uses Dashboard Plus (`giver`) to another (`receiver`), both by
-- permanent ID. `kind` is `see` (let them see, never change), `hand` (hand records over: they become the receiver's)
-- or `carer` (become a child's carer; `subject_gid` is the child's People permanent ID). `scope` says what was chosen:
-- one `record`, everything about one `subject`, a whole `list`, or a `child` for a carer change; `table_name` and
-- `record_id` name it as chosen. `state` is `owners` (waiting for every other owner's yes), `receiver` (waiting for the
-- receiver's yes), `active` (shared now), `done` (handed over), `declined` (someone said no) or `stopped`.
-- `global_id` matches a share in a backup with today's, so a restore keeps the stricter of the two.
-- core__share_items: the records an offer holds, fixed when it was made (records added later are not in it), each with
-- the record's permanent ID so a restore can find it again; `stopped_at` is set when that one record stops being shared
-- (it was handed over, or its child's carer changed).
-- core__share_owners: every owner whose yes an offer needs, the giver first (their offer is their yes); `answer` is
-- NULL while waiting, then `yes` or `no`.
-- Nothing here is exported, kept ready for other computers or given to a helper.
CREATE TABLE IF NOT EXISTS core__shares (
    id INTEGER PRIMARY KEY,
    global_id TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL CHECK (kind IN ('see', 'hand', 'carer')),
    scope TEXT NOT NULL CHECK (scope IN ('record', 'subject', 'list', 'child')),
    table_name TEXT,
    record_id INTEGER,
    subject_gid TEXT,
    giver TEXT NOT NULL CHECK (length(giver) = 36),
    receiver TEXT NOT NULL CHECK (length(receiver) = 36),
    state TEXT NOT NULL CHECK (state IN ('owners', 'receiver', 'active', 'done', 'declined', 'stopped')),
    offered_at TEXT NOT NULL,
    answered_at TEXT,
    stopped_at TEXT,
    stopped_by TEXT
);
CREATE INDEX IF NOT EXISTS core__shares__receiver__idx ON core__shares(receiver, state);
CREATE TABLE IF NOT EXISTS core__share_items (
    share_id INTEGER NOT NULL,
    table_name TEXT NOT NULL,
    record_id INTEGER NOT NULL,
    record_gid TEXT,
    stopped_at TEXT,
    PRIMARY KEY (share_id, table_name, record_id)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS core__share_items__record__idx ON core__share_items(table_name, record_id);
CREATE TABLE IF NOT EXISTS core__share_owners (
    share_id INTEGER NOT NULL,
    uid TEXT NOT NULL CHECK (length(uid) = 36),
    answer TEXT CHECK (answer IN ('yes', 'no')),
    at TEXT,
    PRIMARY KEY (share_id, uid)
) WITHOUT ROWID;
-- A record handed over is kept with `how` = 'handed' (decision 0312): core__record_owners is made again with that word
-- allowed, every row copied as it was.
CREATE TABLE core__record_owners_0027 (
    table_name TEXT NOT NULL,
    record_id INTEGER NOT NULL,
    owner TEXT NOT NULL CHECK (owner LIKE 'user:%' OR owner LIKE 'child:%'),
    how TEXT NOT NULL CHECK (how IN ('upgrade', 'created', 'filled', 'handed')),
    at TEXT NOT NULL,
    PRIMARY KEY (table_name, record_id)
) WITHOUT ROWID;
INSERT INTO core__record_owners_0027 (table_name, record_id, owner, how, at)
    SELECT table_name, record_id, owner, how, at FROM core__record_owners;
DROP TABLE core__record_owners;
ALTER TABLE core__record_owners_0027 RENAME TO core__record_owners;
CREATE INDEX IF NOT EXISTS core__record_owners__owner__idx ON core__record_owners(table_name, owner, record_id);
