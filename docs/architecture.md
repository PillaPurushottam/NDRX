# Architecture — Dellivery NDR Rescue

## Overview
Event-driven operational workflow: NDR events are pulled from the TMS sandbox, fed into a per-conversation state-machine agent, resolved through a multilingual customer chat, written back to the TMS idempotently, and surfaced in an operations console.

## Components

### TMS integration (`backend/app/integrations/tms.py`)
- Paginated fetch (`GET /v1/ndr`, 50/page, follows `next_page`).
- Rate limiter: 30 requests/minute per API key (token-bucket style with timestamp deque).
- Retry: exponential backoff (cap 60s) on 5xx/timeout/connection error; honors `Retry-After` on HTTP 429.
- Writes (re-attempt, address, payment-mode→prepaid, RTO, opt-out) carry an `Idempotency-Key`.
- Write verification via `GET /v1/shipments/{awb}` to confirm final state.
- Pincode serviceability via `GET /v1/pincodes/{pincode}`.
- Webhooks supported but polling is primary (webhooks can drop events).

### Conversation agent (`backend/app/agents/`)
- `orchestrator.py`: loads conversation state from DB, detects language, runs the workflow, executes TMS actions, persists outcome + timeline.
- `llm.py`: provider-agnostic LLM interface (stub default; OpenAI/Azure/Anthropic/Gemini configurable via `LLM_PROVIDER`). LLM is used ONLY for language detection, intent, field extraction. Business rules live in workflows, not prompts.
- `workflows/`: one state machine per NDR reason code:
  - `not_reachable.py`: yes → collect date+slot → confirm → schedule re-attempt.
  - `address_issue.py`: collect address → validate pincode (TMS serviceability) → confirm → update address.
  - `future_delivery.py`: collect date (today–+3 days, no Sunday) + slot → confirm → schedule.
  - `refused.py`: confirm refusal → mark RTO → close politely.
  - `cod_not_ready.py`: offer re-attempt or COD→prepaid; prepaid triggers TMS payment link, link sent to customer, payment never claimed complete until verified.
- Deterministic validation (slots, dates, Sundays) separate from LLM.

### Database (`backend/app/database/`)
- SQLite; tables: `ndr_events`, `conversations`, `messages`, `event_timeline`, `write_attempts`, `opt_outs`.
- `conversations` tracks: language, status, outcome, workflow_stage, collected_info, proposed/confirmed action, tms_write_status, resolution_timestamp, human_takeover, opted_out.
- Migration logic adds columns to existing tables safely.

### API (`backend/app/api/`)
- FastAPI.
- `POST /api/eval/conversations` + `POST /api/eval/conversations/{id}/messages` — exact required contract.
- Operational routes: NDR list w/ filters, conversation detail, metrics, human takeover (take over / manual message / resolve / return to automation).

### Frontend (`frontend/`)
- React + Vite + TypeScript + Tailwind + Recharts.
- Pages: Overview (metrics + charts), NDRs & Conversations (filtered list), Conversation detail (messages + timeline + operator takeover), Analytics.

## Data flow
1. TMS NDR fetch → `ndr_events` (INSERT OR IGNORE, dedup by ndr_id).
2. `POST /api/eval/conversations` → fetch shipment from TMS with supplied key → upsert locally → `start_conversation` → create conversation + greeting → return messages.
3. Customer message → `handle_customer_message` → save customer msg → STOP/abuse checks → run workflow → execute TMS actions (idempotent) → verify → save agent msg + timeline + outcome.
4. Dashboard reads from SQLite for metrics/lists/timeline.

## Safety
- PII masked (phone → last 2 digits, address → redacted) before LLM prompts/logs.
- STOP → TMS opt-out + `opt_outs` registry; customer never messaged again.
- No refunds/discounts/free delivery promises.
- No TMS success fabricated; write failures reported honestly.
