-- Sign-in with a name and a PIN (decision 0310): Dashboard Plus's own credential, kept apart from household data.
-- core__sign_in holds, for each person in core__users (by uid, no foreign key: a restore keeps today's rows while
-- the list comes from the backup), a hash of their PIN and of their recovery code, never the PIN or code itself
-- ("scrypt$n$r$p$salt$hash"), whether the PIN is a first PIN an owner gave (changed at the first sign-in), the count
-- of wrong tries in a row and until when the next try must wait, and a number that ends their signed-in sessions
-- when it goes up. Whether sign-in is on is not kept here but in the file sign-in-on.txt in the data folder, so a
-- page reads it without asking the data file, and a restore cannot change it.
-- core__sign_in_log is the history of sign-in changes (who, what, for whom; never a PIN or code).
-- Export, sync, helpers and the helper API never read these tables. Backups are full copies, so they hold the hashes;
-- a restore always keeps today's rows, never the backup's.
CREATE TABLE IF NOT EXISTS core__sign_in (
    user_uid TEXT PRIMARY KEY CHECK (length(user_uid) = 36),
    pin_hash TEXT,
    first_pin INTEGER NOT NULL DEFAULT 0 CHECK (first_pin IN (0, 1)),
    recovery_hash TEXT,
    pin_set_at TEXT,
    wrong_tries INTEGER NOT NULL DEFAULT 0 CHECK (wrong_tries >= 0),
    wait_until TEXT,
    session_version INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS core__sign_in_log (
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    user_uid TEXT
);
