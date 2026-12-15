-- Who the message came from, as the person saw it: a name such as
-- "MobileMoney" or "OrangeMoney", or a phone number. Only the type is
-- stored, never the actual number. NULL when not answered.
ALTER TABLE submissions ADD COLUMN sender TEXT CHECK (sender IN ('name', 'phone_number', 'unknown'));
