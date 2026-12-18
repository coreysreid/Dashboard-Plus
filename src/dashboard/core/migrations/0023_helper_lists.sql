-- Which lists a helper was given, one helper at a time (decision 0308): a JSON list of table names inside the parts
-- (modules) it was given. A helper uses a list only if its part is ticked and the list is in here. Empty (NULL) means
-- a helper made before this change: every list of its parts, exactly as before, until Dashboard Plus next starts
-- and writes those lists in by name, so a list a later update adds is not given without a tick. Each change is in
-- core__audit.
ALTER TABLE core__helpers ADD COLUMN lists TEXT;
