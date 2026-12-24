"""Conversation-specific API routes (thin wrapper; most logic lives in ndr routes)."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/conversations")
def list_conversations_alias():
    # Alias handled by /api/ndrs; kept for frontend route symmetry.
    return {"note": "Use /api/ndrs for the filtered conversation list."}
