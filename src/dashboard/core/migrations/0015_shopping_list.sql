-- The Shopping list (decision 0177): the household's own list for the next shop, kept on this computer only.
-- One row per line. A line for a Stock item keeps the item's local id, its name when added (shown if the item is
-- later deleted) and the amount in the item's own unit as it was then (`unit`); a line in the household's own words
-- has no item. `picked` is a tick in the shop and changes nothing in Stock. A removed line keeps its row
-- (removed_at) so it can be put back. A line brought in is sent to Review once: `sent_batch` is that Review batch,
-- and Stock rises only when the household accepts it there. No price is ever kept here.
CREATE TABLE core__shopping_lines (
    id INTEGER PRIMARY KEY,
    item_id INTEGER,
    words TEXT NOT NULL CHECK (length(words) BETWEEN 1 AND 80),
    amount TEXT,
    unit TEXT,
    picked INTEGER NOT NULL DEFAULT 0 CHECK (picked IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    removed_at TEXT,
    sent_batch INTEGER REFERENCES core__helper_batches (id)
);
CREATE INDEX core__shopping_lines__open ON core__shopping_lines (sent_batch, removed_at);
