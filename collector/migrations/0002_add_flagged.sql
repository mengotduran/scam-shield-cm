-- 1 when the person was warned that the message or screenshot didn't look
-- like a mobile money message and pressed "Send anyway". Helps spot junk.
ALTER TABLE submissions ADD COLUMN flagged INTEGER NOT NULL DEFAULT 0 CHECK (flagged IN (0, 1));
