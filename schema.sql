-- PR.social Manager D1 schema
-- Safe to apply repeatedly.
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    detail TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS instagram_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ig_user_id TEXT UNIQUE NOT NULL,
    username TEXT NOT NULL,
    access_token_enc TEXT NOT NULL,
    token_expires_at TEXT,
    connected_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_events_created_at ON events(id DESC);
CREATE INDEX IF NOT EXISTS idx_accounts_username ON accounts(username);
CREATE INDEX IF NOT EXISTS idx_instagram_user_id ON instagram_accounts(ig_user_id);

-- Enforce the account cap at the database layer as well as in the API.
CREATE TRIGGER IF NOT EXISTS enforce_max_ten_accounts
BEFORE INSERT ON accounts
WHEN (SELECT COUNT(*) FROM accounts) >= 10
BEGIN
    SELECT RAISE(ABORT, 'maximum of 10 accounts reached');
END;
