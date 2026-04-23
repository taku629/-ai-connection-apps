import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "tane.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS circles (
            id TEXT PRIMARY KEY,
            question TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            ends_at DATETIME NOT NULL,
            status TEXT DEFAULT 'recruiting'
        );
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            circle_id TEXT NOT NULL,
            nickname TEXT NOT NULL,
            joined_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(circle_id) REFERENCES circles(id)
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            circle_id TEXT NOT NULL,
            sender TEXT NOT NULL,
            content TEXT NOT NULL,
            is_ai INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(circle_id) REFERENCES circles(id)
        );
    """)
    conn.commit()
    conn.close()
