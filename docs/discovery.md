# Dellivery NDR Rescue — Discovery Note

## Users and stakeholders
- **Customers** whose cash-on-delivery (COD) shipments failed on the first attempt. They want to be contacted quickly, in their language, and offered a fair resolution.
- **Dellivery NDR operations team** (desk of ~40 agents) who currently call customers manually using spreadsheets.
- **D2C brands** using Dellivery's logistics platform, who bear the cost of Return-to-Origin (RTO) and want higher recovery.

## Current NDR handling process
1. TMS marks a shipment as failed → a Non-Delivery Report (NDR) is created.
2. NDR events land in a spreadsheet; agents call customers manually.
3. Only ~35% of customers are reached; contact often happens after the shipment is already marked for return to origin (RTO).
4. Each RTO costs ₹150–₹200 in two-way freight; brands see high RTO rates (~31%).

## Business problem
~18% of COD shipments fail first attempt, generating NDRs for common reasons: customer not reachable, incorrect/incomplete address, customer asked for later delivery, customer refused, COD cash not ready. The manual desk is slow, reaches few customers, and cannot contact within 30 minutes of failure.

## Success metrics (4-week pilot)
- RTO rate: 31% → below 24%
- Re-attempt success: above 70%
- Median resolution time: below 2 hours
- Customer contact: within 30 minutes of failed attempt
- Reminder policy: maximum one reminder
- Cost per rescued shipment: ideally below ₹10

## Project scope
- Poll/fetch NDR records from the TMS sandbox (pagination, retries, idempotent writes).
- AI conversation agent handling 5 NDR categories: customer not reachable, address issue, future delivery requested, customer refused, COD not ready.
- Multilingual support: English, Hindi, Hinglish, Tamil.
- Structured outcomes confirmed with the customer before any TMS write-back.
- One reminder only; escalation to the NDR desk when no reply.
- STOP opt-out enforced via TMS opt-out endpoint.
- TMS write-back (re-attempt, address update, COD→prepaid, RTO, opt-out) with idempotency keys and verification.
- Per-shipment event timeline.
- Operations dashboard: metrics, filtered NDR list, conversation detail, human takeover, analytics.
- Evaluation harness on 300 sample conversations with gold outcomes.

## Out of scope
- Real WhatsApp/Twilio/Telegram channel integration for the pilot (web chat is the customer channel).
- Outbound voice calls (bonus only, after text workflow is reliable).
- Per-brand configuration (bonus).
- Payment processing (TMS generates the payment link; we never handle money).
- Refunds, discounts, or free delivery (prohibited).

## Risks and mitigations
- **TMS returns random HTTP 500s** → retry with exponential backoff; treat 5xx as transient, not a bug.
- **Dropped webhooks** → poll in addition to webhooks.
- **30 req/min rate limit** → client-side rate limiter + 2.1s spacing between pages.
- **Duplicate writes on retries** → Idempotency-Key on every write + verify final TMS state.
- **Wrong language / missed intent** → structured LLM extraction with deterministic validation; stub provider for reliable eval.
- **PII leakage** → mask phone/address before any LLM prompt or log; never send full address/phone to AI.
- **Double scheduling / invalid Sunday dates** → deterministic validation (today–+3 days, no Sunday, allowed slots).

## Proposed workflow
NDR detected → contact customer within 30 min (language detected) → agent collects reason-specific info → validate (pincode serviceability, date/slot rules) → confirm with customer → execute idempotent TMS write-back → verify → confirm completion to customer → record event timeline → dashboard reflects outcome; no-reply gets one reminder then escalation.
