import sqlite3
import logging
import uuid
from typing import Any, Dict, List, Optional
from datetime import datetime

from app.core.config import Config

logger = logging.getLogger(__name__)


class IncidentStore:
    def __init__(self, db_path: str = Config.INCIDENTS_DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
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

        except Exception as e:
            logger.error(f"DB init failed: {e}")
            raise

    # ----------------------------
    # STORE INCIDENT
    # ----------------------------
    def store_incident(self, incident: Dict[str, Any]) -> str:
        action_id = str(uuid.uuid4())

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                cursor.execute("""
                INSERT INTO incidents (
                    action_id, timestamp, issue, root_cause,
                    action, result, rollback_sql, similarity_key
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    action_id,
                    datetime.utcnow().isoformat(),
                    incident.get("issue"),
                    incident.get("root_cause"),
                    incident.get("action"),
                    incident.get("result"),
                    incident.get("rollback_sql"),
                    incident.get("similarity_key")
                ))

                conn.commit()

        except Exception as e:
            logger.error(f"Store failed: {e}")
            raise

        return action_id

    # ----------------------------
    # RETRIEVE SIMILAR
    # ----------------------------
    def retrieve_similar_incidents(self, issue: str) -> List[Dict[str, Any]]:
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()

                cursor.execute("""
                SELECT * FROM incidents
                WHERE issue LIKE ?
                ORDER BY timestamp DESC
                LIMIT 5
                """, (f"%{issue}%",))

                rows = cursor.fetchall()

                return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"Retrieve failed: {e}")
            return []

    # ----------------------------
    # GET BY ID
    # ----------------------------
    def get_incident_by_id(self, action_id: str) -> Optional[Dict[str, Any]]:
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()

                cursor.execute("""
                SELECT * FROM incidents
                WHERE action_id = ?
                """, (action_id,))

                row = cursor.fetchone()

                return dict(row) if row else None

        except Exception as e:
            logger.error(f"Get incident failed: {e}")
            return None