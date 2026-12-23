-- One password per person (decision 0367): Dashboard Plus's own credential, kept apart from household records.
-- core__passwords holds, for each person in core__users who set one (by uid, no foreign key: a restore keeps today's
-- rows while the list of people comes from the backup), a slow salted hash of their password and of their recovery
-- code ("scrypt$n$r$p$salt$hash"), never the password or code itself; whether it is a first password an owner gave
-- them, to be changed; the count of wrong tries in a row and until when the next must wait; and a number that goes up
-- with each change, so a sign-in from before it ends.
-- core__password_log is the history of these changes: when, who, what and for whom, never a password or code.
-- Export, sync, connections and the API never read these tables. A backup is a full copy, so it holds the hashes; a
-- restore always keeps today's rows, never the backup's.
CREATE TABLE IF NOT EXISTS core__passwords (
    user_uid TEXT PRIMARY KEY CHECK (length(user_uid) = 36),
    password_hash TEXT NOT NULL CHECK (password_hash LIKE 'scrypt$%'),
    first INTEGER NOT NULL DEFAULT 0 CHECK (first IN (0, 1)),
    recovery_hash TEXT CHECK (recovery_hash IS NULL OR recovery_hash LIKE 'scrypt$%'),
    set_at TEXT NOT NULL,
    wrong_tries INTEGER NOT NULL DEFAULT 0 CHECK (wrong_tries >= 0),
    wait_until TEXT,
    version INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS core__password_log (
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    user_uid TEXT
);
