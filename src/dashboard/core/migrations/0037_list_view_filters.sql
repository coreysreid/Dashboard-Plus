-- Decision 0394: a saved list view may also keep filters. `filters` is column names, ways and the values the person
-- typed, such as '[["category","is","pantry"]]'; never a value read from a record, and empty for a view that only sorts.
-- A view that only filters keeps '-' in `sort`, which names no column and so means the list's own order.
ALTER TABLE core__list_views ADD COLUMN filters TEXT;
