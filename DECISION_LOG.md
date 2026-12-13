# Decision Log

| Decision | Considered alternatives | Chosen approach | Reason / trade-off |
|---|---|---|---|
| UI | React + API; Streamlit | Streamlit | Fast end-to-end demo in a seven-day assignment; less control over complex UX. |
| Persistence | JSON file; SQLite; PostgreSQL | SQLite | Simple local deployment and durable state for a single-instance demo; not multi-user production grade. |
| AI runtime | Hosted LLM only; rules only; hybrid | Hybrid | Optional LLM improves flexibility; deterministic fallback keeps demo runnable without credentials. |
| Bug investigation | Live integrations; synthetic sandbox | Synthetic sandbox | Demonstrates evidence workflow safely without unauthorised production access. |
| Classification | Fixed questionnaire; provisional classifier | Provisional classifier + adaptive follow-ups | Avoids forcing every request through identical questions. |
| Production changes | Autonomous write access; approval gate | No production writes; human approval | Assignment explicitly prohibits unauthorised production changes. |
| Conflict handling | Last-write-wins; preserve history | Preserve original and append context event | Avoids silently overwriting agreed information; full versioned approval remains future work. |

## Known rejected shortcuts
- Creating a ticket for every request: rejected because the assignment expects independent investigation and product reasoning.
- Claiming a root cause from incomplete information: rejected; sandbox findings are explicitly labelled synthetic.
- Treating LLM output as authority: rejected; outputs remain provisional and sensitive actions require review.
