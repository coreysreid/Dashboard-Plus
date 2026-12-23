-- Connections (decision 0352): one place for everything the household shares with something outside its own screens.
-- Every helper becomes a connection of the kind 'program', keeping its id, key_id, slug, grant, yeses, history and
-- suggestions. 'device' and 'person' are named for later stages; the program makes none and gives them nothing.
-- What was in core__helpers.lists is now one row per list. every_list = 1 is a helper from before decision 0308
-- whose lists are not written in yet (it was an empty lists column): every list of its parts, until the next start.
ALTER TABLE core__helpers RENAME TO core__connections;
ALTER TABLE core__connections ADD COLUMN kind TEXT NOT NULL DEFAULT 'program'
    CHECK (kind IN ('program', 'device', 'person'));
ALTER TABLE core__connections ADD COLUMN every_list INTEGER NOT NULL DEFAULT 0 CHECK (every_list IN (0, 1));

CREATE TABLE core__connection_lists (
    connection_id INTEGER NOT NULL REFERENCES core__connections(id) ON DELETE CASCADE,
    list_name TEXT NOT NULL,
    PRIMARY KEY (connection_id, list_name)
) WITHOUT ROWID;
INSERT INTO core__connection_lists (connection_id, list_name)
    SELECT DISTINCT c.id, j.value FROM core__connections c, json_each(c.lists) j WHERE c.lists IS NOT NULL;
UPDATE core__connections SET every_list = 1 WHERE lists IS NULL;
ALTER TABLE core__connections DROP COLUMN lists;

-- The old name still reads the same, and can still change what it could, until the rename (stage 3 of the design)
-- takes it away. Which lists a connection has is changed only through the program.
CREATE VIEW core__helpers AS
    SELECT id, key_id, slug, name, access, modules, created_at, last_used_at, revoked_at, rotated_at, key_pending_at,
           key_generation, health_yes_at, access_hints_yes_at,
           CASE WHEN every_list = 1 THEN NULL ELSE
               (SELECT json_group_array(list_name) FROM
                   (SELECT list_name FROM core__connection_lists WHERE connection_id = c.id ORDER BY list_name))
           END AS lists
    FROM core__connections c WHERE kind = 'program';
CREATE TRIGGER core__helpers__update INSTEAD OF UPDATE ON core__helpers BEGIN
    SELECT RAISE(ABORT, 'Change a connection''s lists through the program.') WHERE NEW.lists IS NOT OLD.lists;
    UPDATE core__connections SET key_id = NEW.key_id, slug = NEW.slug, name = NEW.name, access = NEW.access,
        modules = NEW.modules, last_used_at = NEW.last_used_at, revoked_at = NEW.revoked_at,
        rotated_at = NEW.rotated_at, key_pending_at = NEW.key_pending_at, key_generation = NEW.key_generation,
        health_yes_at = NEW.health_yes_at, access_hints_yes_at = NEW.access_hints_yes_at WHERE id = OLD.id;
END;
