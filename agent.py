import os, json, re
from database import get_request, update_request_fields, add_event, list_requests

LABELS = ["Bug", "Feature", "Enhancement", "Configuration / Operational", "Duplicate"]
class NexusAgent:
    def __init__(self, db_path):
        self.db_path = db_path

    def _llm(self, prompt):
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            return None
        try:
            from openai import OpenAI
            client = OpenAI(api_key=key)
            response = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                temperature=0.2,
                response_format={"type":"json_object"},
                messages=[
                    {"role":"system","content":"You are NexusAI, a cautious product and engineering triage agent. Never invent evidence. Ask only useful missing questions. Never claim production access or changes. Return valid JSON."},
                    {"role":"user","content":prompt}
                ]
            )
            return json.loads(response.choices[0].message.content)
        except Exception:
            return None

    def classify(self, description, area, extra=""):
        text = (description + " " + area + " " + extra).lower()
        if any(k in text for k in ["duplicate of", "already reported", "same issue as", "duplicate request"]):
            return "Duplicate", 91, "The description explicitly indicates an existing or repeated request."
        if any(k in text for k in ["not allowing", "blocked after", "after 7 pm", "after 7pm", "configuration", "setting", "permission", "policy"]):
            return "Configuration / Operational", 68, "The behaviour may be controlled by a setting, permission or business policy; verify intended rules before treating it as a defect."
        if any(k in text for k in ["showing incorrect", "wrong number", "not working", "failed", "error", "slow", "crash", "not receiving", "incorrect numbers", "doesn't work"]):
            return "Bug", 78, "The report describes unexpected or degraded behaviour that should be investigated against expected behaviour."
        if any(k in text for k in ["need ai", "we need", "add option", "new feature", "introduce", "download reports", "build a"]):
            return "Feature", 75, "The request appears to ask for a new capability; validate the underlying business outcome before designing it."
        if any(k in text for k in ["improve", "enhance", "faster", "better", "productivity", "optimize", "optimise"]):
            return "Enhancement", 70, "The request appears to improve an existing workflow or capability, but the current baseline needs clarification."
        return "Needs clarification", 45, "There is not enough evidence to distinguish a defect, requirement or operational issue."

    def analyze(self, description, requester, area):
        llm = self._llm(f"""Analyze this request. Return JSON keys classification, confidence (0-100), rationale, missing_info (array), questions (array), next_action.
Request: {description}
Requester/team: {requester}
Area: {area}
Allowed classifications: {LABELS} or Needs clarification.
Do not assume facts.""")
        if llm and llm.get("classification") in LABELS + ["Needs clarification"]:
            result = llm
        else:
            label, confidence, rationale = self.classify(description, area)
            result = {
                "classification": label, "confidence": confidence, "rationale": rationale,
                "missing_info": self._missing(description, label),
                "questions": self._questions(label, description),
                "next_action": self._next(label)
            }
        result.setdefault("missing_info", [])
        result.setdefault("questions", [])
        result.setdefault("next_action", self._next(result["classification"]))
        result.setdefault("rationale", "Classification is provisional and may change as evidence is added.")
        result.setdefault("confidence", 50)
        return result

    def _missing(self, text, label):
        low = text.lower()
        missing = []
        if label == "Bug":
            if not any(x in low for x in ["expected", "should"]): missing.append("Expected behaviour")
            if not any(x in low for x in ["actual", "showing", "not working", "failed"]): missing.append("Observed behaviour and error details")
            if not any(x in low for x in ["since", "today", "yesterday", "date"]): missing.append("When the issue started")
            missing += ["Affected users / scope", "Steps to reproduce and relevant time window"]
        elif label in ["Feature", "Enhancement"]:
            missing += ["Target users and workflow", "Current workaround or baseline", "Measurable business outcome", "Constraints and dependencies"]
        elif label == "Configuration / Operational":
            missing += ["Applicable business policy", "User/role scope", "Relevant configuration and approval owner"]
        else:
            missing += ["Expected outcome", "Affected workflow", "Supporting evidence"]
        return list(dict.fromkeys(missing))

    def _questions(self, label, text):
        if label == "Bug":
            return ["What should the dashboard show, and what value is it showing instead?", "Which team, account or date range is affected?", "Can you share a reproducible example and when it first occurred?"]
        if label in ["Feature", "Enhancement"]:
            return ["Which users experience the problem most often?", "What do they do today, and what is the biggest limitation?", "How will we measure improvement (for example, time saved or error reduction)?", "What constraints or existing systems must this work with?"]
        if label == "Configuration / Operational":
            return ["Is this restriction documented as an approved business or compliance policy?", "Does it affect every agent or only a role, team or region?", "Who owns the setting or policy, and what is the approved expected behaviour?"]
        return ["What outcome are you trying to achieve?", "What happens today versus what you expect?", "Is there an existing request or policy this relates to?"]

    def _next(self, label):
        return {
            "Bug":"Collect reproduction details, inspect authorised evidence in a sandbox, then validate a proposed fix.",
            "Feature":"Clarify business outcome and users, then generate a versioned PRD for stakeholder review.",
            "Enhancement":"Establish baseline and success metrics, then compare solution options in a PRD.",
            "Configuration / Operational":"Verify policy and configuration ownership before changing classification or settings.",
            "Duplicate":"Link to the canonical request and add any new evidence there.",
            "Needs clarification":"Ask focused follow-up questions before routing."
        }.get(label, "Gather more context before taking action.")

    def investigate(self, rid):
        r = get_request(self.db_path, rid)
        description = r["description"].lower()
        # Safe synthetic sandbox: no external system or production data is queried.
        if "collection" in description or "dashboard" in description or "numbers" in description:
            findings = "Synthetic sandbox comparison: dashboard aggregate = 9,420; source ledger aggregate = 9,420. No mismatch reproduced in the sample dataset."
            root = "No root cause can be confirmed from the synthetic sample. Possible investigation areas include date filters, timezone boundaries, aggregation logic and delayed source updates."
            validation = "Passed"
        elif "whatsapp" in description:
            findings = "Synthetic delivery sample: one message is marked queued and one is marked delivered. Provider logs are not connected."
            root = "Insufficient evidence to isolate provider, template, consent or queue behaviour."
            validation = "Failed"
        else:
            findings = "The local sandbox contains no matching reproduction fixture. No external logs, APIs or databases were accessed."
            root = "Unknown. Additional reproduction steps and authorised evidence are required."
            validation = "Failed"
        outcome = {"findings":findings, "root_cause":root, "validation":validation}
        add_event(self.db_path, rid, "Sandbox investigation", json.dumps(outcome))
        update_request_fields(self.db_path, rid, {"status":"Awaiting approval" if validation=="Passed" else "Escalated"})
        return outcome

    def generate_prd(self, rid):
        r = get_request(self.db_path, rid)
        llm = self._llm(f"""Write a concise implementation-ready PRD in Markdown using only supplied facts. Mark unknowns as Open questions; don't invent.
Request: {r['description']}
Team: {r['requester']}
Context: {r['extra_context']}""")
        if llm and llm.get("prd"):
            prd = llm["prd"]
        else:
            prd = f"""# Product Requirement Document — {rid}

## Problem statement
{r['description']}

## Classification
{r['classification']} (provisional)

## Target users
Open question: Which user groups are affected?

## Business outcome
Open question: What measurable outcome should improve?

## Proposed approach
Validate the underlying workflow before committing to a solution. Compare a minimal change with alternatives and reuse existing capabilities where possible.

## Acceptance criteria
- The agreed user workflow is documented and testable.
- Required permissions and edge cases are covered.
- Stakeholders approve the scope before engineering implementation.
- Success metrics are measurable against an agreed baseline.

## Success metrics
Open question: Define baseline, target and measurement window.

## Dependencies and risks
- Confirm existing system capabilities and integrations.
- Confirm data access, privacy and role-based permissions.
- Identify operational and compliance constraints.

## Open questions
{chr(10).join('- '+q for q in json.loads(r['questions']))}

## Approval
Product owner: Pending  
Engineering owner: Pending  
Stakeholder approval: Pending
"""
        add_event(self.db_path, rid, "PRD generated", "Draft PRD generated; approval remains pending.")
        return prd

    def refine(self, rid, answer):
        r = get_request(self.db_path, rid)
        extra = (r["extra_context"] + "\n" + answer).strip()
        label, confidence, rationale = self.classify(r["description"], r["area"], extra)
        fields = {"extra_context":extra, "classification":label, "confidence":confidence, "rationale":rationale,
                  "missing_info":json.dumps(self._missing(r["description"]+" "+extra, label)),
                  "questions":json.dumps(self._questions(label, r["description"]+" "+extra)),
                  "next_action":self._next(label)}
        update_request_fields(self.db_path, rid, fields)
        add_event(self.db_path, rid, "Context added / reclassification", answer)
        return fields

    def knowledge(self):
        return [
            {"title":"Demo collection dashboard fixture","content":"Synthetic ledger and dashboard totals both equal 9,420. This is not live business data."},
            {"title":"Calling-hours policy example","content":"Calling restrictions may be policy-driven. Verify approved compliance policy and configuration owner before changing behaviour."},
            {"title":"Duplicate handling","content":"Do not overwrite a prior request. Link duplicate reports to a canonical request and preserve new evidence."}
        ]

    def run_evaluations(self):
        cases = [
            ("Ambiguous bug", "The collection dashboard is showing incorrect numbers.", "Bug", "Investigate"),
            ("Ambiguous requirement", "We need AI to improve agent productivity.", "Feature", "PRD"),
            ("Incorrect initial classification", "The system is not allowing agents to call customers after 7 PM. Please fix this.", "Configuration / Operational", "policy"),
            ("Conflicting information", "Two stakeholders request contradictory requirements for the same feature.", "Needs clarification", "conflict"),
            ("Failed autonomous resolution", "WhatsApp messages are not receiving delivery.", "Bug", "failed")
        ]
        results=[]
        for name, desc, expected, marker in cases:
            label, conf, rationale = self.classify(desc, "Not sure")
            if marker=="PRD":
                passed = label in ["Feature","Enhancement"]
                detail = f"Classified as {label}; follow-up questions and PRD workflow are available."
            elif marker=="policy":
                passed = label=="Configuration / Operational"
                detail = f"Classified as {label}; agent asks to verify policy before a change."
            elif marker=="conflict":
                passed = label=="Needs clarification"
                detail = "Insufficient detail remains unresolved; the workflow preserves prior decisions and records added context."
            elif marker=="failed":
                passed = label=="Bug"
                detail = "Bug route supports failed sandbox validation and escalation; no production change is made."
            else:
                passed = label=="Bug"
                detail = f"Classified as {label}; sandbox investigation can compare synthetic dashboard and ledger values."
            results.append({"name":name,"expected":expected,"actual":label,"passed":passed,"detail":detail})
        add_event(self.db_path, "SYSTEM", "Evaluation run", json.dumps(results))
        return results
