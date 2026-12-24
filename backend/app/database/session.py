"""SQLite database layer for the NDR Rescue platform.

Extends the existing prototype schema with conversation workflow state,
structured outcomes, write-attempt idempotency tracking, and opt-out registry.
"""

import sqlite3
import json
from datetime import datetime, timezone
from typing import Optional, Any, Dict, List

from ..config import settings

DB_NAME = settings.database_path


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database() -> None:
    """Create all tables if they do not exist. Safe to run repeatedly."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS ndr_events (
            ndr_id TEXT PRIMARY KEY,
            awb TEXT NOT NULL,
            brand TEXT,
            reason_code TEXT,
            courier_remark TEXT,
            attempt_no INTEGER,
            attempted_at TEXT,
            payment_mode TEXT,
            cod_amount REAL,
            raw_data TEXT,
            status TEXT DEFAULT 'pending'
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS conversations (
            conversation_id TEXT PRIMARY KEY,
            ndr_id TEXT NOT NULL,
            awb TEXT NOT NULL,
            language TEXT DEFAULT 'en',
            status TEXT DEFAULT 'active',
            outcome TEXT,
            workflow_stage TEXT DEFAULT 'greeting',
            collected_info TEXT DEFAULT '{}',
            proposed_action TEXT DEFAULT '{}',
            confirmed_action TEXT DEFAULT '{}',
            tms_write_status TEXT DEFAULT 'pending',
            resolution_timestamp TEXT,
            human_takeover INTEGER DEFAULT 0,
            taken_over_by TEXT,
            opted_out INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (ndr_id) REFERENCES ndr_events(ndr_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            sender TEXT NOT NULL,
            message TEXT NOT NULL,
            language_detected TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(conversation_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS event_timeline (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            awb TEXT NOT NULL,
            conversation_id TEXT,
            event_type TEXT NOT NULL,
            description TEXT,
            write_status TEXT DEFAULT 'pending',
            metadata TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(conversation_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS write_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT,
            awb TEXT NOT NULL,
            idempotency_key TEXT NOT NULL,
            endpoint TEXT NOT NULL,
            payload TEXT NOT NULL,
            status TEXT NOT NULL,
            response TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(conversation_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS opt_outs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone_hash TEXT NOT NULL,
            awb TEXT NOT NULL,
            conversation_id TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(conversation_id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Schema migration: add new columns to existing tables if missing.
    # SQLite has no ADD COLUMN IF NOT EXISTS, so we check via PRAGMA.
    # ------------------------------------------------------------------
    def _add_column(table: str, column: str, ddl: str) -> None:
        existing = [r[1] for r in cur.execute(f"PRAGMA table_info({table})").fetchall()]
        if column not in existing:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {ddl}")

    _add_column("conversations", "workflow_stage", "workflow_stage TEXT DEFAULT 'greeting'")
    _add_column("conversations", "collected_info", "collected_info TEXT DEFAULT '{}'")
    _add_column("conversations", "proposed_action", "proposed_action TEXT DEFAULT '{}'")
    _add_column("conversations", "confirmed_action", "confirmed_action TEXT DEFAULT '{}'")
    _add_column("conversations", "tms_write_status", "tms_write_status TEXT DEFAULT 'pending'")
    _add_column("conversations", "resolution_timestamp", "resolution_timestamp TEXT")
    _add_column("conversations", "human_takeover", "human_takeover INTEGER DEFAULT 0")
    _add_column("conversations", "taken_over_by", "taken_over_by TEXT")
    _add_column("conversations", "opted_out", "opted_out INTEGER DEFAULT 0")
    _add_column("conversations", "reason_code", "reason_code TEXT")
    _add_column("conversations", "updated_at", "updated_at TEXT")

    _add_column("messages", "language_detected", "language_detected TEXT")
    _add_column("event_timeline", "conversation_id", "conversation_id TEXT")
    _add_column("event_timeline", "write_status", "write_status TEXT DEFAULT 'pending'")
    _add_column("event_timeline", "metadata", "metadata TEXT DEFAULT '{}'")

    # Indexes for dashboard queries
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_conversations_awb ON conversations(awb)"
    )
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_conversations_status ON conversations(status)"
    )
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_conversations_reason ON conversations(awb)"
    )
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_timeline_awb ON event_timeline(awb)"
    )
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id)"
    )
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_write_attempts_key ON write_attempts(idempotency_key)"
    )
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_opt_outs_phone ON opt_outs(phone_hash)"
    )

    # ------------------------------------------------------------------
    # Brand configuration table
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS brand_config (
            brand TEXT PRIMARY KEY,
            tone TEXT DEFAULT 'polite',
            languages TEXT DEFAULT '["en", "hi", "hinglish", "ta"]',
            preferred_script TEXT DEFAULT 'native',
            permitted_actions TEXT DEFAULT '["reattempt", "address_update", "convert_to_prepaid", "rto", "opt_out"]',
            voice_preference TEXT DEFAULT 'Shivani',
            tts_language TEXT DEFAULT 'en-IN',
            outbound_calling_enabled INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    # ------------------------------------------------------------------
    # Outbound call log table (mock-safe; no real numbers stored)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS call_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT,
            awb TEXT NOT NULL,
            phone_masked TEXT NOT NULL,
            call_status TEXT NOT NULL,
            call_type TEXT DEFAULT 'outbound',
            duration_seconds INTEGER,
            transcript TEXT,
            outcome TEXT,
            error TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(conversation_id)
        )
        """
    )

    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_call_logs_awb ON call_logs(awb)"
    )
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_call_logs_status ON call_logs(call_status)"
    )

    conn.commit()
    conn.close()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}


def _json_dump(value: Any) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def _json_load(value: Optional[str], default: Any = None) -> Any:
    if value is None or value == "":
        return default if default is not None else {}
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return default if default is not None else {}
