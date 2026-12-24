"""Brand configuration API routes."""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from ...database import crud

router = APIRouter()


class BrandConfigRequest(BaseModel):
    brand: str
    tone: Optional[str] = "polite"
    languages: Optional[List[str]] = None
    preferred_script: Optional[str] = "native"
    permitted_actions: Optional[List[str]] = None
    voice_preference: Optional[str] = "Shivani"
    tts_language: Optional[str] = "en-IN"
    outbound_calling_enabled: Optional[bool] = False


@router.get("/brands/{brand}/config")
def get_brand_config(brand: str) -> Dict[str, Any]:
    """Get configuration for a specific brand."""
    config = crud.get_brand_config(brand)
    if config is None:
        # Return defaults
        return {
            "brand": brand,
            "tone": "polite",
            "languages": ["en", "hi", "hinglish", "ta"],
            "preferred_script": "native",
            "permitted_actions": [
                "reattempt", "address_update", "convert_to_prepaid", "rto", "opt_out",
            ],
            "voice_preference": "Shivani",
            "tts_language": "en-IN",
            "outbound_calling_enabled": False,
        }
    return config


@router.post("/brands/config")
def upsert_brand_config(req: BrandConfigRequest) -> Dict[str, Any]:
    """Create or update brand configuration."""
    crud.upsert_brand_config(
        brand=req.brand,
        tone=req.tone,
        languages=req.languages,
        preferred_script=req.preferred_script,
        permitted_actions=req.permitted_actions,
        voice_preference=req.voice_preference,
        tts_language=req.tts_language,
        outbound_calling_enabled=req.outbound_calling_enabled,
    )
    return {"status": "ok", "brand": req.brand}


@router.get("/brands")
def list_brands(
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
) -> Dict[str, Any]:
    """List all configured brands."""
    from ...database.session import get_connection
    import sqlite3

    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM brand_config ORDER BY brand LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    conn.close()
    brands = []
    for row in rows:
        data = dict(row)
        for field in ("languages", "permitted_actions"):
            import json
            try:
                data[field] = json.loads(data[field]) if data[field] else []
            except (json.JSONDecodeError, TypeError):
                data[field] = []
        brands.append(data)
    return {"brands": brands, "limit": limit, "offset": offset}
