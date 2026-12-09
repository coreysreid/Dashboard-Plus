-- A helper may suggest a change to one record already there (decision 0173). A waiting row is now one of three
-- kinds: a suggested new record, a receipt line, or a change. A change keeps the record it is for (record_id, set
-- when it is sent), the revision the helper read (target_revision: how many history lines that record had) and the
-- values its changed fields had then (before_json), so Review can show "Was" beside "Suggested" and apply it only
-- while the record is still as the helper read it. Undo puts those earlier values back.
-- SQLite cannot widen a CHECK in place, so the table is rebuilt: a new one is made and filled, the old one dropped
-- (nothing points at it) and the new one takes its name.
CREATE TABLE core__proposals_new (
    id INTEGER PRIMARY KEY,
    batch_id INTEGER NOT NULL REFERENCES core__helper_batches(id),
    position INTEGER NOT NULL,
    table_name TEXT NOT NULL,
    values_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'rejected')),
    record_id INTEGER,
    reason TEXT,
    created_at TEXT NOT NULL,
    decided_at TEXT,
    source_row INTEGER,
    source_json TEXT,
    entry_kind TEXT NOT NULL DEFAULT 'record' CHECK (entry_kind IN ('record', 'receipt_line', 'change')),
    target_revision INTEGER,
    before_json TEXT
);
INSERT INTO core__proposals_new (id, batch_id, position, table_name, values_json, status, record_id, reason,
                                 created_at, decided_at, source_row, source_json, entry_kind)
    SELECT id, batch_id, position, table_name, values_json, status, record_id, reason, created_at, decided_at,
           source_row, source_json, entry_kind
    FROM core__proposals;
DROP TABLE core__proposals;
ALTER TABLE core__proposals_new RENAME TO core__proposals;
CREATE INDEX core__proposals__status__idx ON core__proposals(status, batch_id);
