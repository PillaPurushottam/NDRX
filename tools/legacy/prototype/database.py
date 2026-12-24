import sqlite3

DB_NAME = "ndr_rescue.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def initialize_database():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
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
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            conversation_id TEXT PRIMARY KEY,
            ndr_id TEXT NOT NULL,
            awb TEXT NOT NULL,
            language TEXT,
            status TEXT DEFAULT 'active',
            outcome TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (ndr_id) REFERENCES ndr_events(ndr_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS event_timeline (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            awb TEXT NOT NULL,
            event_type TEXT NOT NULL,
            description TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully!")