-- Saved list views (decision 0380): a name for one way of sorting one list, kept for a person (owner_uid) or, when
-- nobody signs in, for the household (owner_uid empty). `sort` is column names with a direction only, such as
-- 'type,price:desc,name'; never a value from a record. Deleting one deletes its row; no record is touched.
CREATE TABLE core__list_views (
    id INTEGER PRIMARY KEY,
    list_name TEXT NOT NULL,
    name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 40),
    sort TEXT NOT NULL CHECK (length(sort) BETWEEN 1 AND 200),
    owner_uid TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX core__list_views__list_idx ON core__list_views(list_name, owner_uid);
