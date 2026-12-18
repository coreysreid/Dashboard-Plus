-- Who uses Dashboard Plus (decision 0309, stage 1 of per-person logins): one row per person who uses the program,
-- kept apart from the People module (a People record is not a login). `uid` is random and permanent, used in
-- history as `user:<uid>`. `role` is owner or member; at least one owner is always on. `people_global_id` is the
-- optional "This is me" link to a People record's permanent ID. `disabled_at` marks a person turned off; nobody
-- is ever deleted. Nothing here is enforced yet, there is no PIN, password or hash, and nothing here is exported,
-- shared with another computer or given to a helper. Each change is a line in core__audit.
CREATE TABLE core__users (
    id INTEGER PRIMARY KEY,
    uid TEXT NOT NULL UNIQUE CHECK (length(uid) = 36),
    name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 40),
    role TEXT NOT NULL CHECK (role IN ('owner', 'member')),
    people_global_id TEXT,
    created_at TEXT NOT NULL,
    disabled_at TEXT
);
CREATE UNIQUE INDEX core__users__person__idx ON core__users(people_global_id) WHERE people_global_id IS NOT NULL;
