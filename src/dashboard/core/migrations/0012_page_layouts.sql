-- Arrange this page (decision 0149): the household's own order, hidden cards and widths for one kind of page,
-- such as every pet's page (page_kind 'record:pets__pets'). One row per card key once the household changes
-- anything; no rows means the page as the program lays it out. width NULL means the card's own width. Only page
-- kinds and card keys are kept here, never a record's value. Each change is also a line in core__audit
-- (table_name core__page_layouts, record_id 0).
CREATE TABLE core__page_layouts (
    page_kind TEXT NOT NULL,
    card_key TEXT NOT NULL,
    position INTEGER NOT NULL,
    hidden INTEGER NOT NULL DEFAULT 0 CHECK (hidden IN (0, 1)),
    width INTEGER CHECK (width IS NULL OR width IN (1, 2, 3)),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (page_kind, card_key)
);
