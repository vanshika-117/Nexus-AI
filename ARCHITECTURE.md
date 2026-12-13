# Architecture and Design

## Design principles
1. **Evidence before action:** incomplete reports trigger focused questions rather than fabricated conclusions.
2. **Provisional decisions:** classifications can change as context arrives.
3. **Human control:** no production mutation is available in this demo.
4. **Traceability:** request updates and workflow decisions are written to an event history.
5. **Graceful degradation:** optional LLM mode falls back to local rules.

## Components
- `app.py`: Streamlit presentation layer and human interaction.
- `agent.py`: orchestration, classification, follow-up generation, PRD draft and sandbox investigation.
- `database.py`: SQLite persistence for requests and event records.

## State model
`Open → Investigating / Awaiting information / Awaiting approval → Approved / In progress → Resolved`
An unresolved or failed path may move to `Escalated`; a failed delivered solution should be marked `Reopened`.

## Trust boundaries
The local sandbox contains synthetic records only. External integrations are intentionally absent. A future connector should use least-privilege credentials, read-only access by default, allow-listed operations, explicit user approval for writes, timeouts, retries and audit events.

## Production evolution
- API layer: FastAPI service behind authentication.
- Persistence: PostgreSQL with transaction-safe event writes.
- Async execution: worker queue for investigations and follow-ups.
- Knowledge: retrieval over approved documentation, resolved incidents and PRDs with source attribution and expiry.
- Integrations: ticketing, observability, source control and messaging adapters.
- Evaluation: labelled benchmark, regression tests, human review and quality/cost/latency metrics.
