-- My views (decision 0340): an optional one-line purpose for a view, such as "What the family needs this week".
-- Existing views get an empty purpose and nothing else changes. Text only, kept through the same guard as the name.
ALTER TABLE core__views ADD COLUMN purpose TEXT NOT NULL DEFAULT '' CHECK (length(purpose) <= 100);
