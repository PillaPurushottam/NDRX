# Delivery NDR Rescue

AI-powered failed-delivery recovery platform. Automatically contacts customers after a failed delivery, understands their reason in their language, collects the resolution, validates it, writes it back to the TMS (Transport Management System), and exposes an operations dashboard for monitoring and human takeover.

## Architecture

```
NDR events from TMS (polling + webhooks)
  → Agent orchestrator (state machine per NDR reason)
  → Customer channel (WhatsApp-style web chat via FastAPI / React)
  → TMS write-back (idempotent, verified)
  → Operations console (metrics, list, timeline, human takeover)
```

## Repository layout

```
ndr-rescue/
  backend/
    app/
      api/main.py            FastAPI app + eval & operational routes
      api/routes/eval.py     /api/eval/conversations + messages (required contract)
      api/routes/ndr.py      NDR list, metrics, conversation details, takeover
      agents/
        orchestrator.py      Conversation state machine + TMS execution
        llm.py               Provider-agnostic LLM (Gnani Evon and deterministic stub)
        workflows/           5 NDR workflows (base, not_reachable, address_issue,
                            future_delivery, refused, cod_not_ready)
      integrations/
        tms.py               TMS sandbox client (pagination, retries, rate limit,
                            idempotency, pincode serviceability, prepaid)
      database/
        session.py           SQLite connection + migrations
        crud.py              CRUD for conversations, messages, timeline, writes, opt-outs
      security/pii.py        PII masking, STOP/abuse detection, prohibited promises
      config.py              Pydantic settings (env-driven)
    evaluation/
      harness.py             Replays 300 sample conversations vs gold outcomes
    run.py                   Entrypoint (init DB + uvicorn)
  frontend/                  React + Vite operations dashboard
  docs/
    discovery.md             Discovery note (M1)
  sample_conversations.jsonl Local-only gold evaluation data (not committed)
  .env                       TMS_BASE_URL, TMS_API_KEY (gitignored)
  requirements.txt
```

## Required evaluation endpoints

- `POST /api/eval/conversations` — body `{"awb", "tms_api_key"}` → `{"conversation_id", "messages": [{"text"}]}`
- `POST /api/eval/conversations/{id}/messages` — body `{"text"}` → `{"messages": [{"text"}]}`

The evaluation system may supply a different TMS tenant/key; the endpoint reads the shipment from the TMS sandbox using the supplied key.

## Setup

### Prerequisites
- Python 3.11+
- Node 18+ (for the frontend)

### Backend

```bash
cd ndr-rescue
python -m venv .venv
.venv\Scripts\activate        # Windows
# or: source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

Create a `.env` in the project root (never commit it):

```
TMS_BASE_URL=https://d2fx6o52qv8n2b.cloudfront.net
TMS_API_KEY=your_sandbox_key_here
GNANI_API_KEY=your_gnani_key_here
LLM_PROVIDER=gnani
API_KEY=replace_with_a_long_random_secret
APP_ENV=development
OUTBOUND_CALLS_ENABLED=false
```

### Run the backend

```bash
.venv\Scripts\python backend/run.py
```

Server: `http://localhost:8000`  
API docs: `http://localhost:8000/docs`

### Run the frontend

```bash
cd frontend
npm install
npm run dev   # http://localhost:5173
```

### Run the evaluation harness

```bash
.venv\Scripts\python backend/evaluation/harness.py
```

Replays all 300 gold conversations using a deterministic local provider, synthetic SQLite events, and mocked TMS writes. It never sends evaluation messages to customers or mutates TMS records. Progress is checkpointed in `backend/evaluation/evaluation_checkpoint.json`; the gold dataset is read-only.

### Deploy a single-container demo

Build the included Docker image and deploy it as one web service. The container serves the React app and API from the same origin, including browser-side routes on refresh. Set `APP_ENV=production`, `TMS_API_KEY`, and a random `API_KEY` of at least 32 characters through the platform's secret settings. Set `GNANI_API_KEY` when using `LLM_PROVIDER=gnani`; if Gnani is unavailable, explicitly set `LLM_PROVIDER=stub` to use the deterministic offline provider. Do not put secrets in frontend build variables. Keep `OUTBOUND_CALLS_ENABLED=false`; calls remain simulated. The service listens on the platform-provided `PORT` (default `8000`) and exposes `/health` for health checks.

For a local Docker smoke run, create a `.env` with the required secrets, then run:

```bash
docker build -t ndrx .
docker volume create ndrx-data
docker run --rm -p 8000:8000 --mount source=ndrx-data,target=/data --env-file .env -e APP_ENV=production -e OUTBOUND_CALLS_ENABLED=false ndrx
```

Open `http://localhost:8000`. The UI asks for the operations `API_KEY`, which stays in that browser session.

Mount persistent storage at `/data` before accepting writes. Without it, SQLite data can disappear when a container restarts. This is a single-instance hackathon deployment; SQLite does not support multiple replicas safely.

Use a managed PostgreSQL database, migrations, per-operator identity/authorization, and an operational backup/retention policy before a customer-facing production rollout.

## Safety (M6)
- PII (phone, full address) masked before any LLM prompt or application log.
- `STOP` (and multilingual equivalents) → TMS opt-out endpoint; customer never messaged again.
- Never promises refunds, discounts, or free delivery.
- Never fabricates TMS success; writes verified via `Idempotency-Key`.
- Credentials in `.env`, never printed.

## Key design decisions
- **LLM used only for understanding** (language detection, intent, field extraction). All validation, confirmation-before-action, date/slot rules, pincode validation, and TMS execution are deterministic and separate from prompts.
- **Explicit state machine** per conversation — not a stateless chatbot. Stage, collected info, proposed/confirmed action, and TMS write status are persisted.
- **Idempotent writes** — every TMS write carries an `Idempotency-Key`; final state is verified before declaring success.
- **Configurable LLM provider** — `LLM_PROVIDER` env var; `gnani` selects Gnani Evon and `stub` selects the deterministic offline provider.
- **SQLite** for the hackathon prototype, with a clean migration path to PostgreSQL.
