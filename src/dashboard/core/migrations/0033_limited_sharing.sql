-- Limited sharing (decision 0378). One row for each detail of a list that its owner lets a person or a group read: the
-- names of the list and the detail, to whom, and who shared it. Never a value. No row means nothing is shared, so every
-- household starts as before. approved is 1 only when the owner gave their password for a detail that was sensitive;
-- a detail marked sensitive later is not shown until they do. The list itself still belongs to one person (0032).
CREATE TABLE core__list_shares (
    list_name TEXT NOT NULL,
    detail TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('person', 'group')),
    to_uid TEXT NOT NULL,
    shared_by TEXT NOT NULL CHECK (length(shared_by) = 36),
    approved INTEGER NOT NULL DEFAULT 0 CHECK (approved IN (0, 1)),
    shared_at TEXT NOT NULL,
    PRIMARY KEY (list_name, detail, kind, to_uid)
) WITHOUT ROWID;
