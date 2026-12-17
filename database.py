import sqlite3
from pathlib import Path


INITIAL_BALANCE = 100_000.0
DATABASE_FILE = Path(__file__).parent / "instance" / "cryptonit.sqlite"
db = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    cash REAL NOT NULL DEFAULT 100000.0,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS portfolio (
    user_id INTEGER NOT NULL,
    symbol TEXT NOT NULL,
    quantity REAL NOT NULL DEFAULT 0,
    average_price REAL NOT NULL,
    PRIMARY KEY (user_id, symbol),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL CHECK (side IN ('buy', 'sell')),
    quantity REAL NOT NULL,
    price REAL NOT NULL,
    total REAL NOT NULL,
    fee REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_trades_user
ON trades (user_id, created_at DESC);
"""


def init_db():
    global db
    if db is None:
        DATABASE_FILE.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(DATABASE_FILE, check_same_thread=False)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA)
        db.commit()
        db.execute("INSERT OR IGNORE INTO users (username) VALUES (?)", ("demo",))
        db.commit()
    return db


def get_db():
    return init_db()
