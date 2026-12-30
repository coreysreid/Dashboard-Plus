-- Decision 0411: the sends a connection said hold only samples. Accepting a row of one makes a sample record. The mark
-- on a record itself is its own review_status, which needs no change here.
CREATE TABLE IF NOT EXISTS core__sample_sends (
    batch_id INTEGER PRIMARY KEY REFERENCES core__helper_batches(id)
);
