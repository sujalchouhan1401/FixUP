import os
import sqlite3
import logging

logger = logging.getLogger(__name__)

# Base directory for the database file
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "fixup.db")


def get_db_path() -> str:
    """Retrieve database path from environment or default."""
    return os.environ.get("DATABASE_PATH", DEFAULT_DB_PATH)


def get_db_connection(db_path: str = None) -> sqlite3.Connection:
    """
    Establish and return an SQLite connection with Row factory and FK support enabled.
    """
    path = db_path or get_db_path()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str = None) -> None:
    """
    Initialize SQLite database schema with Complaints and StatusHistory tables.
    """
    path = db_path or get_db_path()
    logger.info(f"Initializing database at: {path}")

    conn = get_db_connection(path)
    cursor = conn.cursor()

    # 1. Complaints Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT UNIQUE NOT NULL,
            complaint_text TEXT NOT NULL,
            predicted_category TEXT NOT NULL,
            predicted_priority TEXT NOT NULL,
            suggested_department TEXT NOT NULL,
            current_status TEXT NOT NULL DEFAULT 'Submitted',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
    """)

    # 2. StatusHistory Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS StatusHistory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT NOT NULL,
            old_status TEXT,
            new_status TEXT NOT NULL,
            remarks TEXT,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (complaint_id) REFERENCES Complaints(complaint_id) ON DELETE CASCADE
        );
    """)

    # 3. Votes Table (Phase 5 Community Upvoting)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT NOT NULL,
            voter_token_hash TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (complaint_id) REFERENCES Complaints(complaint_id) ON DELETE CASCADE,
            UNIQUE(complaint_id, voter_token_hash)
        );
    """)

    # Indexes for fast lookup
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_complaints_id ON Complaints(complaint_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_history_complaint_id ON StatusHistory(complaint_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_votes_complaint_id ON Votes(complaint_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_votes_voter_token_hash ON Votes(voter_token_hash);")

    conn.commit()
    conn.close()
    logger.info("Database initialized successfully.")
