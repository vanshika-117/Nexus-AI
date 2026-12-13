import os, json, sqlite3, uuid
from datetime import datetime
import streamlit as st
from agent import NexusAgent
from database import init_db, save_request, list_requests, get_request, update_status, add_event, get_events

st.set_page_config(page_title="NexusAI | Product & Engineering Agent", page_icon="🧠", layout="wide")
DB_PATH = os.getenv("NEXUS_DB", "nexusai.db")
init_db(DB_PATH)
agent = NexusAgent(DB_PATH)

st.title("🧠 NexusAI")
st.caption("Autonomous Product & Engineering Agent · Understand → Investigate → Decide → Track")
with st.sidebar:
    st.header("Workspace")
    page = st.radio("Navigate", ["New request", "Request tracker", "Knowledge base", "Evaluation lab", "System overview"])
    st.divider()
    st.caption("AI mode")
    st.write("OpenAI API" if os.getenv("OPENAI_API_KEY") else "Local fallback (no API key)")
    st.caption("Sensitive actions require human approval.")

if page == "New request":
    st.subheader("Describe the business or engineering problem")
    with st.form("new_request"):
        description = st.text_area("What is happening?", placeholder="Example: The collection dashboard is showing incorrect numbers.", height=130)
        requester = st.text_input("Your name / team", value="Operations")
        area = st.selectbox("Affected area (if known)", ["Not sure", "Dashboard", "Dialer", "WhatsApp", "Reporting", "Collections", "Agent productivity", "Other"])
        submitted = st.form_submit_button("Analyze request", type="primary")
    if submitted:
        if not description.strip():
            st.error("Please describe the issue.")
        else:
            with st.spinner("Understanding the request and checking available context..."):
                result = agent.analyze(description, requester, area)
                rid = str(uuid.uuid4())[:8].upper()
                save_request(DB_PATH, rid, requester, description, area, result)
                st.session_state["active_request"] = rid
                st.success(f"Request {rid} created.")
                st.rerun()

    rid = st.session_state.get("active_request")
    if rid:
        record = get_request(DB_PATH, rid)
        if record:
            st.divider()
            st.subheader(f"Request {rid}")
            c1,c2,c3 = st.columns(3)
            c1.metric("Classification", record["classification"])
            c2.metric("Confidence", f'{record["confidence"]}%')
            c3.metric("Status", record["status"])
            st.write("**Why this classification?**", record["rationale"])
            st.write("**What is missing?**", ", ".join(json.loads(record["missing_info"]) or ["Nothing essential identified"]))
            st.write("**Suggested next action**", record["next_action"])
            with st.expander("Contextual follow-up questions", expanded=True):
                for q in json.loads(record["questions"]):
                    st.markdown(f"- {q}")
            if record["classification"] == "Bug":
                st.markdown("### Investigation sandbox")
                st.info("Sandbox data is synthetic. No production systems are accessed or modified.")
                if st.button("Run safe investigation"):
                    outcome = agent.investigate(rid)
                    st.session_state["investigation"] = outcome
                if st.session_state.get("investigation"):
                    outcome = st.session_state["investigation"]
                    st.write("**Findings**")
                    st.write(outcome["findings"])
                    st.write("**Potential root cause**")
                    st.write(outcome["root_cause"])
                    st.write("**Validation**")
                    st.write(outcome["validation"])
                    if outcome["validation"] == "Passed":
                        st.success("A proposed fix is ready for human review. No production change was made.")
                    else:
                        st.warning("Validation failed. The agent has retained the evidence and recommends escalation.")
            elif record["classification"] in ["Feature", "Enhancement"]:
                st.markdown("### Draft product requirement")
                if st.button("Generate / refresh PRD"):
                    prd = agent.generate_prd(rid)
                    st.session_state["prd"] = prd
                if st.session_state.get("prd"):
                    st.markdown(st.session_state["prd"])
                    st.download_button("Download PRD", st.session_state["prd"], file_name=f"PRD-{rid}.md")
            st.divider()
            st.subheader("Add context")
            with st.form("followup"):
                answer = st.text_area("Answer a follow-up or add new evidence")
                if st.form_submit_button("Update understanding"):
                    if answer.strip():
                        updated = agent.refine(rid, answer)
                        st.success("Context saved. Classification and questions were reconsidered.")
                        st.rerun()
            st.subheader("Human decision")
            left,right = st.columns(2)
            with left:
                if st.button("Approve proposed next step"):
                    update_status(DB_PATH, rid, "Approved")
                    add_event(DB_PATH, rid, "Human approval", "Requester approved the proposed next step.")
                    st.success("Approval recorded.")
            with right:
                if st.button("Escalate to engineering"):
                    update_status(DB_PATH, rid, "Escalated")
                    add_event(DB_PATH, rid, "Escalation", "Escalated for human engineering review.")
                    st.success("Escalation recorded.")

elif page == "Request tracker":
    st.subheader("Request ownership and follow-ups")
    records = list_requests(DB_PATH)
    if not records:
        st.info("No requests yet. Create one from New request.")
    else:
        for r in records:
            with st.expander(f'{r["id"]} · {r["classification"]} · {r["status"]} · {r["created_at"]}'):
                st.write(r["description"])
                st.write("**Next action:**", r["next_action"])
                new_status = st.selectbox("Update status", ["Open","Investigating","Awaiting information","Awaiting approval","Approved","In progress","Resolved","Reopened","Escalated"], index=["Open","Investigating","Awaiting information","Awaiting approval","Approved","In progress","Resolved","Reopened","Escalated"].index(r["status"]) if r["status"] in ["Open","Investigating","Awaiting information","Awaiting approval","Approved","In progress","Resolved","Reopened","Escalated"] else 0, key=f'status_{r["id"]}')
                if st.button("Save status", key=f'save_{r["id"]}'):
                    update_status(DB_PATH, r["id"], new_status)
                    add_event(DB_PATH, r["id"], "Status update", f"Status changed to {new_status}.")
                    st.rerun()
                st.markdown("**Audit history**")
                for ev in get_events(DB_PATH, r["id"]):
                    st.caption(f'{ev["created_at"]} · {ev["event_type"]}: {ev["details"]}')

elif page == "Knowledge base":
    st.subheader("Organisation knowledge")
    st.write("A small editable knowledge base used by the local decision engine. In a production deployment, connect approved documentation, resolved tickets and historical PRDs.")
    defaults = agent.knowledge()
    for item in defaults:
        with st.expander(item["title"]):
            st.write(item["content"])
    st.info("The demo includes synthetic examples for duplicate detection and known operational rules. Replace these with verified organisation knowledge before production use.")

elif page == "Evaluation lab":
    st.subheader("Mandatory scenario evaluation")
    st.write("Run the five scenarios from the assignment against the local decision engine.")
    if st.button("Run all evaluation cases", type="primary"):
        results = agent.run_evaluations()
        st.session_state["eval_results"] = results
    results = st.session_state.get("eval_results")
    if results:
        passed = sum(1 for x in results if x["passed"])
        st.metric("Passed", f'{passed}/{len(results)}')
        for x in results:
            st.markdown(("✅" if x["passed"] else "❌") + f" **{x['name']}**")
            st.caption(x["detail"])
        st.download_button("Download evaluation results", json.dumps(results, indent=2), "evaluation-results.json")

elif page == "System overview":
    st.subheader("Architecture")
    st.code("User → Streamlit UI → NexusAgent → Classification / Context / PRD / Sandbox\n                              ↓\n                     SQLite state + audit log\n                              ↓\n                 Human approval before action", language="text")
    st.markdown("""
    **Safety boundaries**
    - The built-in investigation sandbox uses synthetic records only.
    - No production database, logs, APIs, source repositories or customer data are accessed.
    - A proposed fix is a draft; deployment and production changes are outside this demo.
    - Human approval is required before progressing a sensitive action.

    **Production integration points**
    - Read-only observability, ticketing, Git provider and documentation connectors.
    - Role-based access control and secret management.
    - Background workers, retries, idempotency and alerting.
    - Retrieval-augmented knowledge with source freshness and conflict tracking.
    """)
    st.subheader("Current database")
    st.write(DB_PATH)
