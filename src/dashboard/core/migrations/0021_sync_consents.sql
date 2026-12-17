-- Pairing consent (decision 0302): for each future pairing with another computer of the household, the sharing
-- rules the household agreed to at that moment. Nothing here is sent anywhere, and nothing reads it until pairing
-- is built. A fresh yes for the same pairing adds a new row with the same pairing_id; the newest row holds.
-- `rules` is JSON of list and detail names with choice words only ({"stock__items": "shared", ...}), never a value;
-- `modules` is JSON of module names and versions. `name` is the household's own name for the other computer
-- ("User 2's laptop") and `agreed_by` a household label for who said yes: no account data.
CREATE TABLE core__sync_consents (
    id INTEGER PRIMARY KEY,
    pairing_id TEXT NOT NULL CHECK (length(pairing_id) = 36),
    name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 60),
    agreed_by TEXT NOT NULL CHECK (length(agreed_by) BETWEEN 1 AND 60),
    agreed_at TEXT NOT NULL,
    household_id TEXT NOT NULL,
    epoch INTEGER NOT NULL,
    exchange_schema INTEGER NOT NULL,
    audit_mark INTEGER NOT NULL DEFAULT 0,
    rules TEXT NOT NULL,
    modules TEXT NOT NULL
);
CREATE INDEX core__sync_consents__pairing__idx ON core__sync_consents(pairing_id, id);
