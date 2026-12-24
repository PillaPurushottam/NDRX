"""Background reminder scheduler for NDR conversations.

Checks for conversations where the customer hasn't responded and sends
one reminder, then escalates to the NDR desk if still no response.

Runs as a background thread via APScheduler.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from ..database import crud
from ..database.session import now_iso
from ..agents.orchestrator import orchestrator

logger = logging.getLogger(__name__)

# Reminder policy: one reminder, then escalate
REMINDER_DELAY_MINUTES = 30  # Send reminder 30 min after last agent message
ESCALATION_DELAY_MINUTES = 60  # Escalate 60 min after reminder if no response

scheduler: Optional[BackgroundScheduler] = None


def _is_within_calling_hours() -> bool:
    from ..config import settings
    now = datetime.now().time()
    start = __import__("datetime").time(settings.outbound_call_start_hour, 0)
    end = __import__("datetime").time(settings.outbound_call_end_hour, 0)
    return start <= now <= end


def _send_reminder(conversation_id: str, awb: str, language: str) -> None:
    """Send one reminder to a non-responding customer."""
    # Re-send the last agent message as a reminder
    messages = crud.get_messages(conversation_id)
    agent_messages = [m for m in messages if m.get("sender") == "agent"]
    if not agent_messages:
        return

    last_agent_msg = agent_messages[-1].get("message", "")
    reminder_text = f"Reminder: {last_agent_msg}"

    result = orchestrator.handle_customer_message(conversation_id, reminder_text)
    if result.get("error"):
        logger.error(f"Reminder failed for {conversation_id}: {result['error']}")
    else:
        logger.info(f"Reminder sent for conversation {conversation_id} (AWB: {awb})")
        crud.update_conversation(conversation_id, reminder_sent=1)
        crud.add_timeline_event(
            awb=awb,
            conversation_id=conversation_id,
            event_type="reminder_sent",
            description="One reminder sent to customer",
            write_status="success",
        )


def _escalate_to_desk(conversation_id: str, awb: str) -> None:
    """Escalate a non-responding conversation to the NDR desk."""
    crud.update_conversation(
        conversation_id,
        status="escalated",
        human_takeover=1,
        taken_over_by="ndr_desk",
    )
    crud.add_timeline_event(
        awb=awb,
        conversation_id=conversation_id,
        event_type="escalated",
        description="Escalated to NDR desk after no response",
        write_status="success",
    )
    logger.info(f"Escalated conversation {conversation_id} (AWB: {awb}) to NDR desk")


def check_reminders() -> None:
    """Check all active conversations for reminder/escalation eligibility.

    Called by the background scheduler every minute.
    """
    from ..config import settings

    conversations = crud.list_conversations(status="active", limit=1000)
    now = datetime.now(timezone.utc)

    for conv in conversations:
        conv_id = conv.get("conversation_id")
        awb = conv.get("awb")
        language = conv.get("language", "en")
        reminder_sent = conv.get("reminder_sent", 0)

        # Get the last agent message timestamp
        messages = crud.get_messages(conv_id)
        agent_messages = [m for m in messages if m.get("sender") == "agent"]
        if not agent_messages:
            continue

        last_agent_time_str = agent_messages[-1].get("created_at")
        if not last_agent_time_str:
            continue

        try:
            last_agent_time = datetime.fromisoformat(last_agent_time_str)
            if last_agent_time.tzinfo is None:
                last_agent_time = last_agent_time.replace(tzinfo=timezone.utc)
        except (ValueError, TypeError):
            continue

        minutes_since = (now - last_agent_time).total_seconds() / 60.0

        if not reminder_sent and minutes_since >= REMINDER_DELAY_MINUTES:
            # Send one reminder
            _send_reminder(conv_id, awb, language)
        elif reminder_sent and minutes_since >= ESCALATION_DELAY_MINUTES:
            # Escalate to NDR desk
            _escalate_to_desk(conv_id, awb)


def start_scheduler() -> BackgroundScheduler:
    """Start the background reminder scheduler."""
    global scheduler
    if scheduler is not None:
        return scheduler

    scheduler = BackgroundScheduler()
    scheduler.add_job(
        check_reminders,
        trigger=IntervalTrigger(minutes=1),
        id="reminder_check",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Reminder scheduler started")
    return scheduler


def stop_scheduler() -> None:
    """Stop the background reminder scheduler."""
    global scheduler
    if scheduler is not None:
        scheduler.shutdown()
        scheduler = None
        logger.info("Reminder scheduler stopped")
