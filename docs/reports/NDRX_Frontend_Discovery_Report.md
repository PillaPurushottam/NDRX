# NDRX Frontend — Component and Architecture Discovery Report

**Senior Frontend Architect — Technical Discovery**  
**Project:** NDRX (Dellivery NDR Rescue)  
**Frontend Path:** `C:\Users\hp\ndr-rescue\frontend\`  
**Backend Path:** `C:\Users\hp\ndr-rescue\backend\`  
**Status:** Discovery only — no code modified, no redesign performed  

---

## A. Technology Stack and Frontend Architecture

### Framework and Libraries

| Layer | Library | Version | Notes |
|-------|---------|---------|-------|
| UI Framework | React | ^19.3.1 | React 19, StrictMode enabled in `main.tsx` |
| TypeScript | TypeScript | ~7.1.2 | Project references: `tsconfig.app.json`, `tsconfig.node.json` |
| Build Tool | Vite | ^8.4.5 | `@vitejs/plugin-react` ^6.3.1 |
| Routing | react-router-dom | ^7.18.8 | BrowserRouter, path-based routes |
| Styling | Tailwind utility classes | **Not installed** | Only `tailwind-merge` ^3.7.3 and `clsx` ^2.1.1 present |
| Charts | recharts | ^3.11.3 | BarChart, PieChart used in Dashboard and Analytics |
| Icons | lucide-react | ^1.95.0 | Installed but **not used**; emoji icons used in Layout |
| Date handling | date-fns | ^4.4.0 | Installed, usage not found in source |
| Linting | oxlint | ^1.98.0 | No ESLint/Prettier |
| HTTP client | Native `fetch` | — | Wrapper in `src/services/api.ts` |

### Entry Points and Initialization

- **`src/main.tsx`** — Entry point. Renders `<App />` inside `<StrictMode>` via `createRoot`. Imports `./index.css` (global CSS with custom properties and `#root` layout constraints).
- **`src/App.tsx`** — Root component. Wraps everything in `<BrowserRouter>`, `<Layout>`, and `<Routes>`. Sets `min-h-screen bg-neutral-50` on the outer div.

### Routing

All routes registered in `src/App.tsx` (lines 19–24):

| Path | Component | File |
|------|-----------|------|
| `/` | Dashboard | `src/pages/Dashboard.tsx` |
| `/ndrs` | NdrList | `src/pages/NdrList.tsx` |
| `/conversation/:id` | ConversationDetail | `src/pages/ConversationDetail.tsx` |
| `/analytics` | Analytics | `src/pages/Analytics.tsx` |
| `/calls` | VoiceCalls | `src/pages/VoiceCalls.tsx` |

No nested routes, no route guards, no lazy loading, no 404 fallback.

### Main Application Layout

**`src/components/Layout.tsx`** — Single shared layout wrapping all pages:

- **Top bar (header)**: Sticky, `h-16`, `border-b`, `bg-white`. Contains sidebar toggle (☰), brand link ("Dellivery NDR Rescue" → `/`), and `Badge variant="success">System Online</Badge>`.
- **Sidebar**: Fixed left, `w-64`, `bg-white`, `border-r`. Collapsible on mobile. Navigation: Overview (/), NDRs & Conversations (/ndrs), Voice Calls (/calls), Analytics (/analytics). Uses emoji icons (📊📦📞📈).
- **Main content**: `<main className="flex-1 md:ml-0 p-4 md:p-6">`, renders `{children}`.

**Conflict:** `index.css` defines `#root { width: 1126px; max-width: 100%; margin: 0 auto; ... }` which constrains the root to a centered column, conflicting with Layout's full-screen flex layout.

### Component Directory Structure

```
src/
├── main.tsx
├── App.tsx
├── App.css            # Legacy Vite template styles (unused)
├── index.css          # Global CSS (custom properties, #root constraints)
├── config.ts          # VITE_API_BASE = "http://localhost:8000"
├── i18n.ts            # Invalid Python syntax in .ts file (see Section H)
├── lib/
│   └── utils.ts       # cn() helper: clsx + tailwind-merge
├── design/
│   ├── tokens.ts      # Design token constants (NOT consumed by components)
│   └── index.ts       # Re-exports tokens
├── pages/
│   ├── Dashboard.tsx
│   ├── NdrList.tsx
│   ├── ConversationDetail.tsx
│   ├── Analytics.tsx
│   └── VoiceCalls.tsx
├── components/
│   ├── Layout.tsx
│   ├── MetricCard.tsx
│   └── ui/
│       ├── button.tsx     # Button + Badge (variant set A — unused)
│       ├── index.tsx      # Button + Badge + Input + ... (variant set B — used)
│       ├── card.tsx       # Card / CardHeader / CardTitle / CardContent
│       └── input.tsx      # Input / Label / Textarea (variant set C — unused)
└── assets/
    ├── vite.svg
    ├── react.svg
    └── hero.png         # Not referenced by any component
```

### Shared vs Page-Specific Components

**Shared:** Layout, MetricCard, Card/*, Button/*, Badge/*, Input/*, Label/*, Textarea/*, Select/*  
**Page-specific:** All page content is inline JSX within each page file (no extracted page-specific components).

### CSS Architecture

- Tailwind utility classes used throughout, but **`tailwindcss` is not installed**. Only `tailwind-merge` and `clsx` exist (for `cn()` utility). No Tailwind build step exists.
- **`index.css`**: Custom CSS properties (`--text`, `--bg`, `--accent`, etc.), dark mode media query, `#root` width constraint (1126px), typography rules. Conflicts with Layout.
- **`App.css`**: Legacy Vite template styles (`.counter`, `.hero`, `#center`, etc.) — not imported by any component.
- **`design/tokens.ts`**: Token constants (colors, typography, spacing, radius, shadows, transitions) defined as a plain object, **not connected** to Tailwind config or CSS variables. Not consumed by any component.
- **No Tailwind config file** exists in the project.

### State Management

- No state management library (no Redux, Zustand, Context, etc.).
- Each page uses local `useState` / `useEffect` for data fetching and UI state.
- No data caching, request deduplication, or global store.

### API Client and Backend Communication

**`src/services/api.ts`** — Thin fetch wrapper:
- `API_BASE` from `import.meta.env.VITE_API_BASE` or `"http://localhost:8000"`
- `request(path, opts)` — fetch wrapper, throws on non-ok, returns `res.json()`
- **No authentication headers** sent (backend `ApiKeyMiddleware` expects `X-API-Key` but frontend never sends it)
- **No interceptors, retry logic, timeout handling, or request cancellation**

| API Method | Endpoint | HTTP | Frontend Consumer |
|------------|----------|------|-------------------|
| `api.health()` | `/health` | GET | None (unused) |
| `api.listNdrs(params)` | `/api/ndrs` | GET | Dashboard, NdrList, Analytics |
| `api.getConversation(id)` | `/api/conversations/{id}` | GET | ConversationDetail |
| `api.overviewMetrics()` | `/api/metrics/overview` | GET | Dashboard |
| `api.takeOver(id, operator)` | `/api/conversations/{id}/takeover` | POST | ConversationDetail |
| `api.sendManualMessage(id, operator, text)` | `/api/conversations/{id}/manual-message` | POST | ConversationDetail |
| `api.resolve(id, operator, outcome)` | `/api/conversations/{id}/resolve` | POST | ConversationDetail |
| `api.returnToAutomation(id, operator)` | `/api/conversations/{id}/return-to-automation` | POST | ConversationDetail |
| `api.initiateOutboundCall(body)` | `/api/calls/outbound` | POST | VoiceCalls |
| `api.listCallLogs(params)` | `/api/calls` | GET | VoiceCalls |
| `api.getCallServiceStatus()` | `/api/calls/status` | GET | VoiceCalls |

Endpoints defined in `api.ts` but **never called** from any page: `startEvalConversation`, `sendEvalMessage`, `gnaniStatus`, `speechToText`, `textToSpeech`, `getBrandConfig`, `upsertBrandConfig`, `listBrands`.

### Charting, Icons, Tables, UI Libraries

- **Charts:** `recharts` — BarChart (Dashboard outcome distribution, Analytics recovery by reason), PieChart (Analytics outcome distribution)
- **Icons:** `lucide-react` installed but unused. Layout uses emoji. `public/icons.svg` contains social icons (Bluesky, Discord, GitHub, X) — none used.
- **Tables:** Native HTML `<table>` elements. No table library.
- **Forms:** Native `<input>`, `<select>`, `<textarea>`. No form library.
- **Notifications/Toasts:** None.
- **Modals/Dialogs:** None.

### Available Fonts, Assets, Design Tokens

- **Fonts:** `design/tokens.ts` defines `sans: ["Inter", "system-ui", "sans-serif"]`. **Inter is not loaded** (no `@font-face`, no Google Fonts link). `index.css` uses system fonts.
- **Assets:** `vite.svg`, `react.svg`, `hero.png` — `hero.png` not referenced.
- **Design tokens:** `design/tokens.ts` — color palette, typography, spacing, radius, shadows, transitions. **Not consumed by any component.**

---

## B. Complete Route Inventory

```
Route           Component           File
----            ---------           ----
/               Dashboard           src/pages/Dashboard.tsx
/ndrs           NdrList             src/pages/NdrList.tsx
/conversation/:id ConversationDetail src/pages/ConversationDetail.tsx
/analytics      Analytics           src/pages/Analytics.tsx
/calls          VoiceCalls          src/pages/VoiceCalls.tsx
```

Route parameters: only `:id` on conversation detail. No query parameters in routes (filters are component state). No 404 page. No authentication routes.

---

## C. Component Hierarchy and Exact File Paths

```
App (src/App.tsx)
└── BrowserRouter
    └── Layout (src/components/Layout.tsx)
        ├── Header (inline)
        ├── Sidebar (aside)
        ├── SidebarOverlay (div, mobile)
        └── Main (main)
            ├── Dashboard (src/pages/Dashboard.tsx)
            │   ├── MetricCard ×8 (src/components/MetricCard.tsx)
            │   ├── BarChart (recharts)
            │   └── Table — Recent conversations
            ├── NdrList (src/pages/NdrList.tsx)
            │   ├── FilterCard (inline)
            │   │   ├── Select — Status
            │   │   ├── Select — Reason
            │   │   ├── Select — Language
            │   │   └── Input — Search AWB/Brand
            │   └── Table — NDR list (8 cols, View button per row)
            ├── ConversationDetail (src/pages/ConversationDetail.tsx)
            │   ├── ShipmentCard
            │   ├── ConversationStateCard
            │   ├── OperatorControlsCard
            │   ├── MessageHistoryCard
            │   │   └── MessageBubble ×N
            │   └── EventTimelineCard
            │       └── TimelineEvent ×N
            ├── Analytics (src/pages/Analytics.tsx)
            │   ├── MetricCard ×4
            │   ├── BarChart — Recovery by reason
            │   ├── PieChart — Outcome distribution
            │   └── Table — Recovery by brand (top 12)
            └── VoiceCalls (src/pages/VoiceCalls.tsx)
                ├── ServiceStatusCard
                ├── OutboundCallForm
                └── CallHistoryTable
```

### Shared UI Components (src/components/ui/)

| Component | File | Variants | Used By |
|-----------|------|----------|---------|
| Button | `index.tsx` | primary, secondary, outline, danger, ghost | All pages |
| Badge | `index.tsx` | default, secondary, danger, success, warning, info | All pages |
| Input | `index.tsx` | — | ConversationDetail, VoiceCalls |
| Textarea | `index.tsx` | — | None |
| Label | `index.tsx` | — | VoiceCalls, ConversationDetail (local Label) |
| Select | `index.tsx` | — | None (pages use native `<select>`) |
| Card | `card.tsx` | — | All pages |
| CardHeader | `card.tsx` | — | All pages |
| CardTitle | `card.tsx` | — | All pages |
| CardContent | `card.tsx` | — | All pages |

**Duplicate implementations:** `button.tsx` and `input.tsx` define parallel Button/Badge/Input components that are not imported by any page.

---

## D. Page-by-Page Component and Functional Requirements

### 1. Operations Overview (`/`) — `src/pages/Dashboard.tsx`

**Purpose:** High-level operations dashboard showing NDR recovery metrics, outcome distribution, and recent conversations.

| Item | Details |
|------|---------|
| Components | MetricCard ×8, BarChart (recharts), HTML table, Badge, Button |
| Files | `src/components/MetricCard.tsx`, `src/components/ui/card.tsx`, `src/components/ui/index.tsx` |
| Data | `OverviewMetrics`: total_ndrs, contacted, resolved, rescued, pending, escalated, rto_decisions, rescue_percentage, median_resolution_minutes; plus NDR list (limit 8) |
| API | `GET /api/metrics/overview`, `GET /api/ndrs?limit=8` |
| Interactions | Click "View all NDRs" → `/ndrs`; click conversation row → `/conversation/:id` |
| Navigation | Button to `/ndrs`; table rows link to conversation detail |
| States | Loading ("Loading dashboard…"), empty (no rows), error (unhandled) |
| Dependencies | `api`, `Layout`, `MetricCard`, `Card`, `Button`, `Badge`, `recharts` |

**Metric cards:** Total NDRs, Rescued, Rescue Rate, Pending, Escalated, RTO Decisions, Contacted, Median Resolve (min).

**STATUS_CLASSES** (local, duplicated in 3 files): active → primary, resolved → success, opted_out → neutral, closed → danger.

### 2. NDRs and Conversations (`/ndrs`) — `src/pages/NdrList.tsx`

**Purpose:** List and filter all NDR conversations; navigate to conversation details.

| Item | Details |
|------|---------|
| Components | Card, 4 × Select, 1 × Input, HTML table, Badge, Button |
| Files | `src/components/ui/card.tsx`, `src/components/ui/index.tsx` |
| Data | `ConversationSummary`: conversation_id, awb, brand, reason_code, language, status, outcome, workflow_stage, created_at, human_takeover, taken_over_by |
| API | `GET /api/ndrs` with query params: status, reason, language, brand, date_from, date_to, limit, offset |
| Interactions | Filter dropdowns, search input, click View/row → conversation detail, Back to overview |
| Navigation | Row/View → `/conversation/{id}`; Back → `/` |
| States | Loading ("Loading conversations…"), empty ("No conversations found."), error (unhandled) |
| Dependencies | `api`, `Layout`, `Card`, `Button`, `Badge`, `Input` |

**Filters (local state, client-side filtering on search):**
- Status: All, active, resolved, opted_out, closed
- Reason: All, CUSTOMER_NOT_REACHABLE, ADDRESS_ISSUE, FUTURE_DELIVERY_REQUESTED, CUSTOMER_REFUSED, COD_NOT_READY
- Language: All, en, hi, hinglish, ta
- Brand: free text (sent to API)
- Search: client-side filter on awb and brand

**Note:** limit=100 hardcoded, no pagination controls in UI.

### 3. Conversation Details (`/conversation/:id`) — `src/pages/ConversationDetail.tsx`

**Purpose:** View full conversation context, manage operator takeover, send manual messages, resolve cases, review message history and shipment timeline.

| Item | Details |
|------|---------|
| Components | Card ×4, Button ×6, Input ×3, Badge, message bubbles, timeline events, local Label |
| Files | `src/components/ui/card.tsx`, `src/components/ui/index.tsx` |
| Data | `ConversationDetail`: conversation, messages[], shipment, timeline[] |
| API | `GET /api/conversations/{id}`, `POST /takeover`, `POST /manual-message`, `POST /resolve`, `POST /return-to-automation` |
| Interactions | Take over, Return to automation, Mark RTO, Resolve, Send manual message, type operator name, type message |
| Navigation | Back button → `/ndrs` |
| States | Loading, taken_over (boolean), human_takeover flag disables Take over button |
| Dependencies | `api`, `Layout`, `Card`, `Button`, `Badge`, `Input` |

**OUTCOME_COLORS** (local): reattempt → success, address_update → success, prepaid → success, rto → danger, opt_out → neutral  
**SENDER_CLASSES** (local): agent → primary-50, customer → white, operator → neutral-100

**Missing:** No message auto-scroll to bottom, no auto-refresh, no message edit/delete, no audio playback, no transcript display, no timestamps on messages.

### 4. Analytics (`/analytics`) — `src/pages/Analytics.tsx`

**Purpose:** Analytics dashboard with rescue rate charts and brand recovery table.

| Item | Details |
|------|---------|
| Components | MetricCard ×4, BarChart (recharts), PieChart (recharts), HTML table |
| Files | `src/components/MetricCard.tsx`, `src/components/ui/card.tsx` |
| Data | All conversations (limit 5000), aggregated client-side by reason_code and brand |
| API | `GET /api/ndrs?limit=5000` (single call, client-side aggregation) |
| Interactions | None (read-only) |
| Navigation | None |
| States | Loading ("Loading analytics…"), empty (0 values) |
| Dependencies | `api`, `Layout`, `MetricCard`, `Card`, `recharts` |

**Client-side computed metrics:** Total conversations, Rescue rate %, Rescued count, Not rescued count.  
"Rescued" = outcome in [reattempt, address_update, prepaid].  
**Charts:** Recovery rate by reason (BarChart), Outcome distribution (PieChart).  
**Table:** Recovery rate by brand (top 12 by volume).

### 5. Voice Calls (`/calls`) — `src/pages/VoiceCalls.tsx`

**Purpose:** Outbound calling queue for non-responding customers; view call history and service status.

| Item | Details |
|------|---------|
| Components | Card ×3, Button, Input ×2, Select (native), Badge, HTML table |
| Files | `src/components/ui/card.tsx`, `src/components/ui/index.tsx` |
| Data | Call service status, call logs (id, awb, phone_masked, call_status, duration_seconds, outcome, created_at) |
| API | `GET /api/calls?limit=50`, `GET /api/calls/status`, `POST /api/calls/outbound` |
| Interactions | Enter AWB/phone/language, click Initiate call, view call history |
| Navigation | None |
| States | Loading, empty ("No calls yet."), error (alert dialog) |
| Dependencies | `api`, `Layout`, `Card`, `Button`, `Badge`, `Input` |

**STATUS_CLASSES** (local, separate from other pages): queued → warning, initiated → primary, ringing → indigo, answered → success, completed → success, failed → danger, busy → orange, no_answer → neutral, blocked → neutral.

**Note:** Development mode — mock telephony, no real calls placed. OUTBOUND_CALLS_ENABLED=false by default.  
**Missing:** No call audio playback, no transcript display, no call recording, no inbound call handling, no call detail view.

---

## E. Backend API Contracts and Data Models

### Base URL
`http://localhost:8000` (configured in `src/config.ts` as `VITE_API_BASE`)

### Authentication
Backend `ApiKeyMiddleware` (`backend/app/api/middleware/auth.py`) validates `X-API-Key` header against `TMS_API_KEY` for all `/api/` endpoints. **Frontend never sends this header** — works only when `tms_api_key` is not configured (dev mode). No frontend auth implementation exists.

### Endpoints Consumed by Frontend

#### 1. GET `/health`
Response: `{"status": "ok"}` | Auth: None | Consumer: None

#### 2. GET `/api/ndrs`
Query: status, reason, language, brand, date_from, date_to, limit (max 500, default 100), offset (default 0)  
Response: `{"conversations": [...], "limit": 100, "offset": 0}` | Auth: X-API-Key  
Consumers: Dashboard (limit=8), NdrList (limit=100), Analytics (limit=5000)

**ConversationSummary fields:**
| Field | Type | Notes |
|-------|------|-------|
| conversation_id | string | UUID |
| awb | string | |
| brand | string | |
| reason_code | string | |
| language | string | en/hi/ta/hinglish |
| status | string | active/resolved/opted_out/closed |
| outcome | string \| null | reattempt/address_update/prepaid/rto/opt_out |
| workflow_stage | string | |
| created_at | string | ISO timestamp |
| human_takeover | number | 0 or 1 |
| taken_over_by | string \| null | |

#### 3. GET `/api/conversations/{conversation_id}`
Response:
```json
{
  "conversation": { ... },
  "messages": [ { "id": int, "sender": "agent\|customer\|operator", "message": string, ... } ],
  "shipment": { ... },
  "timeline": [ { "id": int, "event_type": string, "description": string, "write_status": "pending\|success\|failed", ... } ]
}
```
Auth: X-API-Key | Consumer: ConversationDetail

#### 4. GET `/api/metrics/overview`
Response:
```json
{ "total_ndrs": int, "contacted": int, "resolved": int, "rescued": int, "pending": int, "escalated": int, "rto_decisions": int, "rescue_percentage": float, "median_resolution_minutes": float }
```
Auth: X-API-Key | Consumer: Dashboard

#### 5. POST `/api/conversations/{id}/takeover`
Body: `{"operator": string}` | Response: `{"status": "taken_over", "operator": string}` | Consumer: ConversationDetail

#### 6. POST `/api/conversations/{id}/manual-message`
Body: `{"operator": string, "text": string}` | Response: `{"status": "message_sent"}` | Consumer: ConversationDetail

#### 7. POST `/api/conversations/{id}/resolve`
Body: `{"operator": string, "outcome": string}` | Response: `{"status": "resolved", "outcome": string}` | Consumer: ConversationDetail

#### 8. POST `/api/conversations/{id}/return-to-automation`
Body: `{"operator": string}` | Response: `{"status": "returned_to_automation"}` | Consumer: ConversationDetail

#### 9. GET `/api/calls`
Query: awb, status, limit, offset | Response: `{"calls": [...], "limit": 100, "offset": 0}` | Consumer: VoiceCalls

#### 10. GET `/api/calls/status`
Response: `{"outbound_calls_enabled": bool, "calling_hours": {"start": int, "end": int}, "adapter": string, "adapter_available": bool, "max_retries": int, "warning": string}` | Consumer: VoiceCalls

#### 11. POST `/api/calls/outbound`
Body: `{"awb": string, "phone": string, "conversation_id": string \| null, "language": string}`  
Response: `CallResponse { call_id, status, phone_masked, duration_seconds, transcript, error, allowed, reason }` | Consumer: VoiceCalls

### Endpoints NOT Consumed by Frontend
- `/api/eval/conversations` (POST) — Evaluation harness
- `/api/eval/conversations/{id}/messages` (POST) — Evaluation
- `/api/gnani/status` (GET) — Gnani AI status
- `/api/gnani/stt` (POST) — Speech-to-text
- `/api/gnani/tts` (POST) — Text-to-speech
- `/api/brands/{brand}/config` (GET) — Brand config
- `/api/brands/config` (POST) — Upsert brand config
- `/api/brands` (GET) — List brands
- `/api/webhooks/register` (POST) — Register TMS webhook
- `/api/webhooks/ndr` (POST) — Receive NDR webhook

### Backend Data Models (from `backend/app/database/session.py`)

**Table: `ndr_events`**
| Column | Type | Notes |
|--------|------|-------|
| ndr_id | TEXT PK | |
| awb | TEXT NOT NULL | |
| brand | TEXT | |
| reason_code | TEXT | |
| courier_remark | TEXT | |
| attempt_no | INTEGER | |
| attempted_at | TEXT | |
| payment_mode | TEXT | |
| cod_amount | REAL | |
| raw_data | TEXT | JSON |
| status | TEXT | Default 'pending' |

**Table: `conversations`**
| Column | Type | Notes |
|--------|------|-------|
| conversation_id | TEXT PK | UUID |
| ndr_id | TEXT NOT NULL | FK → ndr_events |
| awb | TEXT NOT NULL | |
| language | TEXT | Default 'en' |
| status | TEXT | Default 'active' |
| outcome | TEXT | Nullable |
| workflow_stage | TEXT | Default 'greeting' |
| collected_info | TEXT | JSON, default '{}' |
| proposed_action | TEXT | JSON, default '{}' |
| confirmed_action | TEXT | JSON, default '{}' |
| tms_write_status | TEXT | Default 'pending' |
| resolution_timestamp | TEXT | Nullable |
| human_takeover | INTEGER | Default 0 |
| taken_over_by | TEXT | Nullable |
| opted_out | INTEGER | Default 0 |
| created_at | TEXT | Default CURRENT_TIMESTAMP |
| updated_at | TEXT | Default CURRENT_TIMESTAMP |

**Table: `messages`**
| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | AUTOINCREMENT |
| conversation_id | TEXT NOT NULL | FK → conversations |
| sender | TEXT NOT NULL | "agent"/"customer"/"operator" |
| message | TEXT NOT NULL | |
| language_detected | TEXT | Nullable |
| created_at | TEXT | Default CURRENT_TIMESTAMP |

**Table: `event_timeline`**
| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | AUTOINCREMENT |
| awb | TEXT NOT NULL | |
| conversation_id | TEXT | FK → conversations |
| event_type | TEXT NOT NULL | |
| description | TEXT | |
| write_status | TEXT | Default 'pending' |
| metadata | TEXT | JSON, default '{}' |
| created_at | TEXT | Default CURRENT_TIMESTAMP |

**Table: `call_logs`**
| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | AUTOINCREMENT |
| conversation_id | TEXT | FK → conversations |
| awb | TEXT NOT NULL | |
| phone_masked | TEXT NOT NULL | |
| call_status | TEXT NOT NULL | queued/initiated/ringing/answered/completed/failed/busy/no_answer/blocked |
| call_type | TEXT | Default 'outbound' |
| duration_seconds | INTEGER | Nullable |
| transcript | TEXT | Nullable |
| outcome | TEXT | Nullable |
| error | TEXT | Nullable |
| created_at | TEXT | Default CURRENT_TIMESTAMP |

**Table: `brand_config`**
| Column | Type | Notes |
|--------|------|-------|
| brand | TEXT PK | |
| tone | TEXT | Default 'polite' |
| languages | TEXT | JSON array, default ["en","hi","hinglish","ta"] |
| preferred_script | TEXT | Default 'native' |
| permitted_actions | TEXT | JSON array |
| voice_preference | TEXT | Default 'Shivani' |
| tts_language | TEXT | Default 'en-IN' |
| outbound_calling_enabled | INTEGER | Default 0 |

### API Inconsistencies and Gaps
1. **No authentication on frontend** — backend requires `X-API-Key` but frontend never sends it.
2. **`/api/conversations` alias route** returns a note; frontend uses `/api/ndrs` for listing.
3. **Evaluation, Gnani, and Brand endpoints** defined in `api.ts` but never called from any page.
4. **No pagination controls** in UI despite API supporting limit/offset.
5. **`date_from`/`date_to` filters** supported by API but not exposed in UI.
6. **`conversation_id` parameter** in `/api/calls/outbound` is optional in backend but VoiceCalls doesn't pass it.

---

## F. User Workflows and Interaction Mapping

### Workflow 1: Operator Views Incoming NDR
1. Operator opens Dashboard → `GET /api/metrics/overview`, `GET /api/ndrs?limit=8`
2. Views KPI cards and recent conversations
3. Clicks "View all NDRs" → navigate to `/ndrs`
4. Views filtered NDR list → `GET /api/ndrs` with filters

### Workflow 2: Operator Opens Conversation
1. Clicks conversation row or "View" button → navigate to `/conversation/:id`
2. Loads conversation detail → `GET /api/conversations/{id}`
3. Views shipment info, state, messages, timeline

### Workflow 3: Operator Takes Over Automation
1. Enters operator name (default "ops-1")
2. Clicks "Take over conversation" → `POST /api/conversations/{id}/takeover` {operator}
3. Refetches conversation → `GET /api/conversations/{id}`

### Workflow 4: Operator Sends Manual Message
1. Types message text
2. Clicks "Send message" → `POST /api/conversations/{id}/manual-message` {operator, text}
3. Refetches conversation → `GET /api/conversations/{id}`

### Workflow 5: Operator Resolves Case
1. Clicks "Mark RTO" (outcome=rto) or "Resolve" (outcome=resolved) → `POST /api/conversations/{id}/resolve`
2. Refetches conversation → `GET /api/conversations/{id}`

### Workflow 6: Operator Returns to Automation
1. Clicks "Return to automation" → `POST /api/conversations/{id}/return-to-automation` {operator}
2. Refetches conversation → `GET /api/conversations/{id}`

### Workflow 7: Operator Initiates Outbound Call
1. Enters AWB, phone, language
2. Clicks "Initiate call" → `POST /api/calls/outbound` {awb, phone, language}
3. Views updated call history → `GET /api/calls?limit=50`, `GET /api/calls/status`

### Mermaid: Component Hierarchy

```mermaid
graph TD
    App[App.tsx] --> Router[BrowserRouter]
    Router --> Layout[Layout.tsx]
    Layout --> Header[Header]
    Layout --> Sidebar[Sidebar]
    Layout --> Main[Main Content]
    
    Main --> Dashboard[Dashboard.tsx]
    Main --> NdrList[NdrList.tsx]
    Main --> ConversationDetail[ConversationDetail.tsx]
    Main --> Analytics[Analytics.tsx]
    Main --> VoiceCalls[VoiceCalls.tsx]
    
    Dashboard --> MetricCard[MetricCard.tsx ×8]
    Dashboard --> BarChart1[recharts BarChart]
    Dashboard --> Table1[Recent Conversations Table]
    
    NdrList --> FilterCard[Filter Card]
    FilterCard --> SelectStatus[Select: Status]
    FilterCard --> SelectReason[Select: Reason]
    FilterCard --> SelectLang[Select: Language]
    FilterCard --> InputSearch[Input: Search]
    NdrList --> Table2[NDR List Table]
    
    ConversationDetail --> ShipmentCard[Shipment Card]
    ConversationDetail --> StateCard[Conversation State Card]
    ConversationDetail --> ControlsCard[Operator Controls Card]
    ConversationDetail --> MessageCard[Message History Card]
    ConversationDetail --> TimelineCard[Event Timeline Card]
    
    Analytics --> MetricCardA[MetricCard ×4]
    Analytics --> BarChart2[recharts BarChart]
    Analytics --> PieChart[recharts PieChart]
    Analytics --> Table3[Brand Recovery Table]
    
    VoiceCalls --> StatusCard[Service Status Card]
    VoiceCalls --> CallForm[Outbound Call Form]
    VoiceCalls --> CallTable[Call History Table]
```

### Mermaid: Frontend-to-Backend Data Flow

```mermaid
graph LR
    Frontend[React Frontend<br>localhost:5173] --> API[FastAPI Backend<br>localhost:8000]
    
    API --> DB[(SQLite<br>ndr_rescue.db)]
    
    DB --> NDR[ndr_events]
    DB --> Conv[conversations]
    DB --> Msg[messages]
    DB --> Timeline[event_timeline]
    DB --> Calls[call_logs]
    DB --> Brand[brand_config]
    
    API --> TMS[TMS Sandbox<br>cloudfront.net]
    API --> Gnani[Gnani AI<br>STT/TTS]
    
    style Frontend fill:#e1f5fe
    style API fill:#fff3e0
    style DB fill:#e8f5e9
```

### Mermaid: Main Operator Workflow

```mermaid
graph TD
    Start[Operator Opens Dashboard] --> ViewNDRs[View NDR List]
    ViewNDRs --> ClickConv[Click Conversation]
    ClickConv --> LoadDetail[Load Conversation Detail]
    LoadDetail --> Decision{Take Over?}
    
    Decision -->|Yes| TakeOver[Take Over Conversation<br>POST /takeover]
    Decision -->|No| Review[Review Messages & Timeline]
    
    TakeOver --> SendMsg[Send Manual Message<br>POST /manual-message]
    Review --> SendMsg
    
    SendMsg --> ResolveCase[Resolve or RTO<br>POST /resolve]
    ResolveCase --> ReturnAuto[Return to Automation<br>POST /return-to-automation]
    
    ReturnAuto --> End[Conversation Closed]
    
    style Start fill:#e1f5fe
    style End fill:#c8e6c9
```

---

## G. Data Availability and Empty/Error-State Requirements

### Pages Receiving Live Backend Data

| Page | Data Source | Live Data? |
|------|-------------|------------|
| Dashboard | `GET /api/metrics/overview`, `GET /api/ndrs?limit=8` | Yes |
| NdrList | `GET /api/ndrs` | Yes |
| ConversationDetail | `GET /api/conversations/{id}` | Yes |
| Analytics | `GET /api/ndrs?limit=5000` (client-side aggregation) | Yes |
| VoiceCalls | `GET /api/calls`, `GET /api/calls/status` | Yes |

### Empty States Implemented

| Component | Empty State |
|-----------|-------------|
| Dashboard table | No special empty state (renders no rows) |
| NdrList table | "No conversations found." row |
| ConversationDetail messages | "No messages yet." text |
| ConversationDetail timeline | "No timeline events." text |
| VoiceCalls call log | "No calls yet." row |
| Analytics | No empty state (shows 0 values) |

### Pagination and Filtering

- **Pagination:** Server-side (limit/offset query params supported), but **no pagination controls in UI**. NdrList uses limit=100, Analytics uses limit=5000.
- **Filters:** Applied by backend (status, reason, language, brand, date_from, date_to). Search (AWB/brand) is additionally filtered client-side in NdrList.
- **No virtualization:** Long conversations and large timelines rendered as full DOM lists without windowing.

### Nullable / Unavailable Fields

| Field | Nullable? | UI Handling |
|-------|-----------|-------------|
| `conversation.outcome` | Yes | Shown as "—" when null |
| `conversation.taken_over_by` | Yes | Shown only when human_takeover is truthy |
| `shipment.cod_amount` | Yes | Conditionally rendered |
| `message.language_detected` | Yes | Not displayed |
| `timeline.write_status` | No | Defaults to "pending" |
| `call.duration_seconds` | Yes | Shown as "—" when null |
| `call.outcome` | Yes | Shown as "—" when null |

### Components That Must Handle Zero Records/Missing Values/API Failures

- **NdrList table:** Zero records (handled), API failure (unhandled — fetch throws, loading stuck)
- **ConversationDetail messages/timeline:** Zero records (handled), missing shipment fields (conditional rendering), API failure (unhandled)
- **Analytics:** Zero records (shows 0), API failure (unhandled)
- **VoiceCalls call log:** Zero records (handled), API failure (catch block swallows status fetch error)

### Error Handling Gaps
- No error boundaries, no toast notifications, no retry mechanism, no offline handling.
- Fetch errors propagate as unhandled promise rejections.
- VoiceCalls `initiateCall` shows `alert()` for errors — the only error UI in the app.

---

## H. Current UI Technical Problems and Exact Causes

### 1. Duplicate Button Implementations
**Files:** `src/components/ui/button.tsx` and `src/components/ui/index.tsx`  
`button.tsx` defines Button with variants: default, destructive, outline, secondary, ghost (blue-600 based).  
`index.tsx` defines Button with variants: primary, secondary, outline, danger, ghost (primary-600 based).  
All pages import from `@/components/ui` which resolves to `index.tsx`, so `button.tsx` is dead code. Both files also export `Badge` with different variant sets, and `input.tsx` duplicates `Input` with different focus ring colors.

### 2. Tailwind CSS Not Installed
**File:** `package.json` — no `tailwindcss` dependency; no `tailwind.config.js`/`ts` exists.  
All components use Tailwind utility classes, but only `tailwind-merge` and `clsx` are installed. No Tailwind build step exists.

### 3. Conflicting Global CSS (`index.css`)
**File:** `src/index.css`  
Defines `#root { width: 1126px; max-width: 100%; margin: 0 auto; ... }` — constrains root to centered 1126px column.  
`Layout.tsx` uses `min-h-screen` and `flex-1` full-bleed layout. These conflict, potentially causing collapsed/narrow content areas.

### 4. Legacy Vite Template CSS (`App.css`)
**File:** `src/App.css`  
Contains `.counter`, `.hero`, `#center`, `#next-steps`, `#docs`, `#spacer`, `.ticks` styles — not imported by any component. Dead leftover from Vite template.

### 5. `i18n.ts` Written in Python Syntax
**File:** `src/i18n.ts`  
Uses Python triple-quoted strings (`"""`), Python type annotations (`dict[str, dict[str, str]]`), and Python function definition (`def get_translation(...)`). Invalid TypeScript. Not imported by any component, but would fail compilation if used.

### 6. Browser-Default Links and Buttons
- Layout navigation uses emoji icons (📊📦📞📈) instead of proper icon components.
- `lucide-react` installed but never used.
- `public/icons.svg` contains social media icons (Bluesky, Discord, GitHub, X) — irrelevant to NDRX domain, unused.

### 7. Collapsed KPI Layout / Narrow Content Area
**Cause:** `#root` constraint in `index.css` (1126px max-width) combined with `Layout`'s `p-4 md:p-6` padding creates narrow content column. Eight MetricCards on Dashboard forced into `grid-cols-1 sm:grid-cols-2 lg:grid-cols-4` layout.

### 8. Vertically Stacked Filters
**File:** `src/pages/NdrList.tsx` lines 79–145  
Filters use `grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4` — 6 columns on large screens. Each filter is a full vertical stack (label + select/input). On smaller screens, filters stack vertically consuming excessive vertical space.

### 9. Poor Table Presentation
- Native HTML tables with `border-b` only — no row stripes, minimal hover effects, no sticky headers.
- No column width management, no text truncation for long AWB/brand values.
- No row selection, no bulk actions.
- "View" button duplicates row click (both navigate to same destination).

### 10. Missing Design Token Integration
**File:** `src/design/tokens.ts`  
Defines comprehensive tokens but no component imports from `@/design` except `MetricCard` (uses `cn` only). Components hardcode Tailwind classes. Token values don't match Tailwind classes used (e.g., `primary.600: #2563eb` vs `bg-blue-600`).

### 11. No Font Loading
`design/tokens.ts` specifies `"Inter"` as sans font. No `@font-face` declaration, no Google Fonts import. Falls back to system fonts.

### 12. Inconsistent Status Styling
`STATUS_CLASSES` is duplicated identically in `Dashboard.tsx`, `NdrList.tsx`, and `ConversationDetail.tsx` (3 copies). `VoiceCalls.tsx` has its own separate `STATUS_CLASSES`. No shared status badge component.

---

## I. Redesign Constraints and Functionality That Must Be Preserved

### Must Preserve (Backend Integration)

| Area | Constraint |
|------|-----------|
| Routes | All 5 routes must continue to work with same URL behavior |
| API contracts | All endpoints, request bodies, and response structures from `api.ts` must remain compatible |
| Authentication | Frontend currently sends no auth headers; backend allows all when `tms_api_key` unset |
| Database schema | All tables and columns in `session.py` must remain compatible |
| State management | No state management library — local `useState` only |

### Must Preserve (Frontend Functionality)

| Component | Required Behavior |
|-----------|-------------------|
| Dashboard | 8 KPI cards, outcome distribution bar chart, recent conversations table, navigate to NDR list |
| NdrList | Filter by status/reason/language/brand, search AWB/brand, table with View action, navigate to conversation detail |
| ConversationDetail | Shipment info, conversation state, operator takeover, manual messaging, resolve (rto/resolved), return to automation, message history, event timeline |
| Analytics | Rescue rate metrics, recovery by reason chart, outcome distribution pie, brand recovery table |
| VoiceCalls | Service status display, outbound call initiation form, call history table |

### Preserve (Design Constraints)

- **Responsive:** Sidebar collapses on mobile (`md:` breakpoints), tables use `overflow-x-auto`
- **Languages:** English, Hindi, Tamil, Hinglish supported (i18n keys exist)
- **Unicode/Native script:** Hindi (हिंदी) and Tamil (தமிழ்) translations exist — designer must support Devanagari and Tamil scripts
- **Audio:** VoiceCalls references mock telephony; Gnani STT/TTS endpoints exist but unused — audio playback controls must integrate with `/api/gnani/stt` and `/api/gnani/tts`
- **Brand config:** Brand-specific tone, languages, permitted_actions, voice_preference stored in backend

### Can Be Redesigned Independently
Visual styles, colors, typography; component layout and spacing; navigation structure (visual, routes stay same); table presentation and styling; chart styling and colors; empty/error states; adding pagination controls; adding form validation; adding toasts/notifications.

### Requires Backend Modification
Adding authentication to frontend; new API endpoints; real-time updates (WebSocket); additional filter fields; audio file upload for STT.

---

## J. Missing Information, Ambiguities, and Technical Blockers

### Critical Issues

| # | Issue | Impact |
|---|-------|--------|
| 1 | **`tailwindcss` not installed** | All Tailwind classes unprocessed; no build step. Blocker for styling work. |
| 2 | **`i18n.ts` contains Python syntax** | Invalid TypeScript. Would fail compilation if imported. |
| 3 | **No authentication on frontend** | Backend `ApiKeyMiddleware` rejects requests when `TMS_API_KEY` configured. |
| 4 | **Duplicate Button/Badge/Input components** | Inconsistency and confusion; dead code in bundle. |

### Missing Information

| Item | Status |
|------|--------|
| Backend base URL in production | Only `http://localhost:8000` configured |
| Whether frontend is served by backend or separately | Unknown |
| Build output directory | Not configured in `vite.config.ts` |
| Environment variable file | `.env` referenced by backend config but not present |
| Whether `hero.png` is used | Not referenced by any component |
| Whether `public/icons.svg` social icons are needed | Not used; irrelevant to NDRX domain |
| Test coverage | No test files in frontend |
| CI/CD pipeline | Not present |

### Ambiguities

1. **Design system source of truth:** `design/tokens.ts` vs. hardcoded Tailwind classes vs. `index.css` custom properties — three conflicting systems.
2. **Font strategy:** "Inter" specified in tokens but not loaded; `index.css` uses system fonts; no resolution.
3. **Button variant semantics:** Colors differ between `button.tsx` (blue-600) and `index.tsx` (primary-600).
4. **Filter behavior:** NdrList sends filters to API but also filters client-side on search — double filtering.

### Technical Blockers for Designer

1. **Cannot build the project as-is:** Missing `tailwindcss` means styles won't compile.
2. **No design token consumption:** Components don't use `design/tokens.ts`, so no single source of truth for colors/spacing.
3. **No component library:** All components are page-specific inline JSX with no shared design system beyond Layout and MetricCard.
4. **No type safety on API responses:** All API responses typed as `any` in frontend.

---

**End of Report**  
*This document is a discovery report only. No code was modified, no redesign was performed, and no visual design recommendations are included.*