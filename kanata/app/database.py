import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "kanata.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS seekers (
            id TEXT PRIMARY KEY,
            past_worry TEXT NOT NULL,
            category TEXT NOT NULL,
            status TEXT DEFAULT 'waiting',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS mentors (
            id TEXT PRIMARY KEY,
            past_worry TEXT NOT NULL,
            category TEXT NOT NULL,
            resolution TEXT NOT NULL,
            status TEXT DEFAULT 'available',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS matches (
            id TEXT PRIMARY KEY,
            seeker_id TEXT NOT NULL,
            mentor_id TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(seeker_id) REFERENCES seekers(id),
            FOREIGN KEY(mentor_id) REFERENCES mentors(id)
        );
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            match_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(match_id) REFERENCES matches(id)
        );
    """)
    conn.commit()
    conn.close()
