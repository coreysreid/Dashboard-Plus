-- My views (decision 0342): who a view is meant for, "household" (everyone who uses the program, the starting value for
-- every view made before) or "only_me". Accounts are not built yet, so both marks behave the same today; the mark is kept
-- so a view made now is already marked when accounts arrive. Never exported and never read by a helper.
ALTER TABLE core__views ADD COLUMN who TEXT NOT NULL DEFAULT 'household' CHECK (who IN ('household', 'only_me'));
