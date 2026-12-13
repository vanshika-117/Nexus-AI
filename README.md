# NexusAI — Autonomous Product & Engineering Agent

A deployable demo platform for turning incomplete business requests into investigated, classified, trackable product or engineering work.

## Features
- Natural-language request intake with contextual questions and missing-information detection.
- Provisional classification: Bug, Feature, Enhancement, Configuration / Operational, Duplicate, or Needs clarification.
- Reclassification when new context is added.
- Synthetic bug-investigation sandbox with evidence, potential causes and validation outcome.
- Draft PRD generation with acceptance criteria, metrics, dependencies and open questions.
- SQLite persistence and append-only-style event history.
- Request status tracking, approval and escalation controls.
- Evaluation lab covering all five assignment scenarios.
- Optional OpenAI API integration; deterministic local fallback works without a key.

## Run locally
Python 3.10+ recommended.

```bash
git clone <your-repository-url>
cd nexusai
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (normally http://localhost:8501).

### Optional LLM mode
Set an API key in your shell before launching:
```bash
# macOS/Linux
export OPENAI_API_KEY="your-key"
export OPENAI_MODEL="gpt-4o-mini"

# Windows PowerShell
$env:OPENAI_API_KEY="your-key"
$env:OPENAI_MODEL="gpt-4o-mini"
```
Never commit API keys. Without a key, the app uses its local decision engine.

## Deploy on Streamlit Community Cloud
1. Push this repository to GitHub.
2. In Streamlit Community Cloud, create an app from the repository and select `app.py`.
3. Add `OPENAI_API_KEY` under app Secrets if using LLM mode.
4. Deploy. For durable multi-user production storage, replace local SQLite with managed PostgreSQL; ephemeral deployment storage is not a production persistence guarantee.

## Architecture
```text
Requester
   |
Streamlit UI
   |
NexusAgent (agent.py)
   |-- classification + missing context
   |-- follow-up and reclassification
   |-- PRD generation
   |-- synthetic investigation sandbox
   |-- evaluation runner
   |
SQLite (database.py)
   |-- requests / workflow state
   |-- events / audit history
```

## Five required scenarios
1. **Ambiguous bug:** Submit "The collection dashboard is showing incorrect numbers." The agent classifies it as a bug, asks for expected/actual values, scope and reproduction details, then runs a synthetic investigation.
2. **Ambiguous requirement:** Submit "We need AI to improve agent productivity." The agent asks about users, current workflow and measurable outcome, then creates a PRD draft with unknowns explicitly marked.
3. **Incorrect initial classification:** Submit "The system is not allowing agents to call customers after 7 PM. Please fix this." The agent routes it to configuration/operational review and asks for approved policy and configuration ownership.
4. **Conflicting information:** Submit contradictory stakeholder statements as added context. The system records the new context as an event and retains the original request; unresolved ambiguity remains open for stakeholder decision. A production version should add explicit requirement versions and stakeholder identity/authority.
5. **Failed autonomous resolution:** Submit a WhatsApp delivery issue and run investigation. The synthetic sandbox can return failed validation; the issue is escalated rather than claiming a successful fix.

## Safety and limitations
- The sandbox is synthetic. It does not connect to production logs, APIs, databases, source code, GitHub or ticketing systems.
- The app does not deploy code or change production configuration.
- Human approval and escalation are recorded, but full enterprise RBAC/SSO is not implemented.
- Local classification is heuristic and should be evaluated against organisation-specific labelled data.
- Optional LLM responses can be unavailable due to missing credentials, API errors or network issues; the app falls back locally.
- Knowledge examples are placeholders and must be replaced with approved, current organisational sources.
- Conflict handling preserves the original request and context history but does not yet implement a complete multi-version PRD approval protocol.
- SQLite is suitable for a single-instance demo, not concurrent production workloads.

## Evaluation
Open **Evaluation lab** in the app and run all five cases. The evaluation runner checks expected routing behaviour, not end-to-end production correctness. See `evaluation/` for the documented test plan and baseline results.

## Repository structure
```text
nexusai/
├── app.py
├── agent.py
├── database.py
├── requirements.txt
├── README.md
├── ARCHITECTURE.md
├── DECISION_LOG.md
├── DEMO_SCRIPT.md
└── evaluation/
    ├── test_cases.json
    └── evaluation_report.md
```

## Suggested next steps
- Add OAuth/SSO and role-based access control.
- Add connector interfaces with read-only scopes and explicit approval gates.
- Use retrieval with source citations, freshness metadata and conflict detection.
- Add background job queue, retries, observability and alerting.
- Add Git provider integration to create review-only pull requests.
- Add versioned PRDs and stakeholder approval records.
