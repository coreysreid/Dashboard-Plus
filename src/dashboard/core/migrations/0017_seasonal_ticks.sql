-- Seasonal checklists (decision 0188): one row each time a person ticked one item of a seasonal checklist done for
-- one season. `item` is "<checklist key>.<item key>" from a module's seasonal.toml, `season` is the first month of
-- that season ("2026-09"), `done_on` the household's own day. Undo sets undone_at; the row stays as history. The
-- row not undone is the tick that holds now. Only a person on this program's own pages ticks: there is no helper
-- address for it, and `said_by` can only be 'person'. Which checklists are switched on is a setting, not a row here.
CREATE TABLE core__seasonal_ticks (
    id INTEGER PRIMARY KEY,
    item TEXT NOT NULL CHECK (length(item) BETWEEN 3 AND 120),
    season TEXT NOT NULL CHECK (length(season) = 7),
    done_on TEXT NOT NULL,
    ticked_at TEXT NOT NULL,
    said_by TEXT NOT NULL DEFAULT 'person' CHECK (said_by = 'person'),
    undone_at TEXT
);
CREATE INDEX core__seasonal_ticks__season ON core__seasonal_ticks (season, item, undone_at);
