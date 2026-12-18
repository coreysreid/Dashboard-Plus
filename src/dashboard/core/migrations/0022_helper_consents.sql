-- A helper's yes, one helper at a time (decision 0305): the household has said this helper may read the health lists
-- in the parts it was given (health_yes_at), or Home layout's access hints (access_hints_yes_at). Each holds when the
-- yes was given; empty means no. Every helper, new or made before this, starts with both empty: nothing is given
-- until someone ticks it on Settings, Helpers. Taking a yes back empties it again. Each change is in core__audit.
ALTER TABLE core__helpers ADD COLUMN health_yes_at TEXT;
ALTER TABLE core__helpers ADD COLUMN access_hints_yes_at TEXT;
