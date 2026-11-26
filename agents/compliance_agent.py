"""
Compliance/Audit Agent ("The Auditor")

Job: the safety net. Verifies every rule ID cited in the decision actually
exists and was actually retrieved for this case (catches hallucinated
citations before anything goes out), and assembles the full audit trail
required for regulatory review.
"""
import json
import config
from models import DisputeCase, ComplianceCheck

with open(config.RULES_FILE, "r") as f:
    _ALL_KNOWN_RULE_IDS = {r["rule_id"] for r in json.load(f)}


def run(case: DisputeCase) -> DisputeCase:
    issues = []

    if not case.decision:
        issues.append("No decision object found on case.")
    else:
        retrieved_rule_ids = {r.rule_id for r in case.matched_rules}
        for cited_id in case.decision.cited_rule_ids:
            if cited_id not in _ALL_KNOWN_RULE_IDS:
                issues.append(f"Cited rule '{cited_id}' does not exist in the rulebook (possible hallucination).")
            elif cited_id not in retrieved_rule_ids:
                issues.append(f"Cited rule '{cited_id}' was never actually retrieved for this case.")

        if case.decision.confidence < 0.0 or case.decision.confidence > 1.0:
            issues.append("Decision confidence out of valid range.")

    audit_trail = list(case.trace_log)  # snapshot of every agent step so far
    audit_trail.append(
        f"[Compliance Agent] Verified {len(case.decision.cited_rule_ids) if case.decision else 0} "
        f"citation(s). Issues found: {len(issues)}."
    )

    case.compliance_check = ComplianceCheck(
        citations_verified=(len(issues) == 0),
        issues_found=issues,
        audit_trail=audit_trail,
    )

    case.log(f"[Compliance Agent] Citation check {'PASSED' if not issues else 'FAILED'}. "
              f"{len(issues)} issue(s) found.")
    return case
