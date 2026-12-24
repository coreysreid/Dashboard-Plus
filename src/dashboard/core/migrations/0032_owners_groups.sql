-- Owners and groups (decision 0375). A group is a named set of people from core__users. The one group of the kind
-- 'household' holds everyone who uses Dashboard Plus, so it has no rows in core__group_members and nobody is ever added
-- to or left out of it. core__list_owners holds one row for each list that belongs to somebody else than the whole
-- household: one person (by uid) or another group (by uid). A list with no row belongs to the household, so an existing
-- household, and every list a later update brings, starts as before. Names of lists only, never a value.
CREATE TABLE core__groups (
    id INTEGER PRIMARY KEY,
    uid TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 40),
    kind TEXT NOT NULL CHECK (kind IN ('household', 'group')),
    created_at TEXT NOT NULL
);
INSERT INTO core__groups (uid, name, kind, created_at)
    VALUES ('household', 'Everyone in the household', 'household', strftime('%Y-%m-%dT%H:%M:%S+00:00', 'now'));
CREATE TABLE core__group_members (
    group_uid TEXT NOT NULL REFERENCES core__groups(uid),
    user_uid TEXT NOT NULL CHECK (length(user_uid) = 36),
    role TEXT NOT NULL CHECK (role IN ('leader', 'member')),
    added_at TEXT NOT NULL,
    PRIMARY KEY (group_uid, user_uid)
) WITHOUT ROWID;
CREATE TABLE core__list_owners (
    list_name TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('person', 'group')),
    owner_uid TEXT NOT NULL,
    set_at TEXT NOT NULL
) WITHOUT ROWID;
-- Whose connection it is: the person who was signed in when it was made. Empty is the household's own, which can only be
-- given the household's lists. It can never be given a list its person cannot see.
ALTER TABLE core__connections ADD COLUMN owner_uid TEXT;
