#!/usr/bin/env python3
"""Initialize incidents database"""

import sqlite3
import sys
from pathlib import Path

# Add root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.config import Config


def setup_db():
    db_path = Path(Config.INCIDENTS_DB_PATH)

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action_id TEXT UNIQUE,
                timestamp TEXT,
                issue TEXT,
                root_cause TEXT,
                action TEXT,
                result TEXT,
                rollback_sql TEXT,
                similarity_key TEXT
            )
        """)

        conn.commit()
        conn.close()

        print(f"✓ Database initialized at {db_path}")

    except Exception as e:
        print(f"✗ Failed to initialize DB: {e}")
        sys.exit(1)


if __name__ == "__main__":
    setup_db()