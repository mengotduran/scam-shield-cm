-- One row per anonymous submission. No IP, user agent or timestamp is stored:
-- created_date is a plain YYYY-MM-DD date (Africa/Douala).
CREATE TABLE submissions (
  id TEXT PRIMARY KEY,
  created_date TEXT NOT NULL,
  text TEXT,
  image_key TEXT,
  submitter_says_scam TEXT NOT NULL CHECK (submitter_says_scam IN ('yes', 'no', 'unsure')),
  channel TEXT NOT NULL CHECK (channel IN ('sms', 'whatsapp', 'other')),
  lost_money TEXT CHECK (lost_money IN ('yes', 'no', 'prefer_not')),
  exported INTEGER NOT NULL DEFAULT 0 CHECK (exported IN (0, 1)),
  CHECK (text IS NOT NULL OR image_key IS NOT NULL)
);

CREATE INDEX idx_submissions_exported ON submissions (exported);
