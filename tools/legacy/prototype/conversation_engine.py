
import sqlite3
import uuid
import json
from datetime import datetime

DB_NAME = "ndr_rescue.db"


def connect():
    return sqlite3.connect(DB_NAME)


def setup_tables():
    conn = connect()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            sender TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def get_shipment(awb):
    conn = connect()
    row = conn.execute("""
        SELECT ndr_id, awb, brand, reason_code,
               courier_remark, payment_mode, cod_amount
        FROM ndr_events
        WHERE awb = ?
        LIMIT 1
    """, (awb,)).fetchone()
    conn.close()

    if not row:
        return None

    keys = [
        "ndr_id", "awb", "brand", "reason_code",
        "courier_remark", "payment_mode", "cod_amount"
    ]
    return dict(zip(keys, row))


def save_message(conversation_id, sender, message):
    conn = connect()
    conn.execute("""
        INSERT INTO messages (conversation_id, sender, message)
        VALUES (?, ?, ?)
    """, (conversation_id, sender, message))
    conn.commit()
    conn.close()


def start_conversation(awb):
    shipment = get_shipment(awb)

    if not shipment:
        return {"error": "Shipment not found"}

    conversation_id = str(uuid.uuid4())
    reason = shipment["reason_code"]

    messages = {
        "CUSTOMER_NOT_REACHABLE":
            "Hi! We tried delivering your order but couldn't reach you. Would you like to schedule another delivery?",

        "ADDRESS_ISSUE":
            "Hi! We couldn't deliver your order because of an address issue. Could you please confirm your complete delivery address and a nearby landmark?",

        "FUTURE_DELIVERY_REQUESTED":
            "Hi! We understand you requested delivery later. Which date would work for you? We can arrange a suitable delivery slot.",

        "CUSTOMER_REFUSED":
            "Hi! Our delivery partner reported that the order was refused. Could you let us know if you'd still like to receive it?",

        "COD_NOT_READY":
            "Hi! Your order couldn't be delivered because the COD payment wasn't ready. Would you like to try delivery again or switch to prepaid?"
    }

    initial_message = messages.get(
        reason,
        "Hi! We couldn't complete your delivery. Would you like us to arrange another attempt?"
    )

    conn = connect()
    conn.execute("""
        INSERT INTO conversations (
            conversation_id, ndr_id, awb, language,
            status, outcome
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        conversation_id,
        shipment["ndr_id"],
        awb,
        "en",
        "active",
        None
    ))
    conn.commit()
    conn.close()

    save_message(conversation_id, "agent", initial_message)

    return {
        "conversation_id": conversation_id,
        "shipment": shipment,
        "messages": [{"text": initial_message}]
    }


def get_conversation(conversation_id):
    conn = connect()

    conversation = conn.execute("""
        SELECT conversation_id, ndr_id, awb, language,
               status, outcome
        FROM conversations
        WHERE conversation_id = ?
    """, (conversation_id,)).fetchone()

    conn.close()

    if not conversation:
        return None

    keys = [
        "conversation_id", "ndr_id", "awb",
        "language", "status", "outcome"
    ]
    return dict(zip(keys, conversation))


def handle_customer_message(conversation_id, customer_text):
    conversation = get_conversation(conversation_id)

    if not conversation:
        return {"error": "Conversation not found"}

    if conversation["status"] != "active":
        return {"error": "Conversation is not active"}

    save_message(conversation_id, "customer", customer_text)

    text = customer_text.lower().strip()

    # Customer opt-out
    if text == "stop":
        conn = connect()
        conn.execute("""
            UPDATE conversations
            SET status = 'opted_out'
            WHERE conversation_id = ?
        """, (conversation_id,))
        conn.commit()
        conn.close()

        reply = "Understood. We won't send you further delivery messages."
        save_message(conversation_id, "agent", reply)
        return {"messages": [{"text": reply}], "outcome": "opt_out"}

    # Initial intent detection
    positive = ["yes", "haan", "ha", "ok", "okay", "sure", "please"]
    negative = ["no", "nahi", "nahin", "don't want", "cancel"]

    if any(word in text for word in positive):
        reply = (
            "Thank you! Please share your preferred delivery date "
            "and slot: morning, afternoon or evening."
        )
        outcome = None

    elif any(word in text for word in negative):
        reply = (
            "Understood. We won't arrange another delivery attempt. "
            "Thank you for letting us know."
        )
        outcome = {"action": "rto"}

        conn = connect()
        conn.execute("""
            UPDATE conversations
            SET status = 'resolved', outcome = ?
            WHERE conversation_id = ?
        """, (json.dumps(outcome), conversation_id))
        conn.commit()
        conn.close()

    else:
        reply = (
            "Thanks for the information. Could you please clarify "
            "whether you would like us to arrange another delivery?"
        )
        outcome = None

    save_message(conversation_id, "agent", reply)

    return {
        "messages": [{"text": reply}],
        "outcome": outcome
    }


setup_tables()
