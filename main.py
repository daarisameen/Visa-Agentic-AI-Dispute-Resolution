"""
Entry point: loads sample dispute cases and runs each through the full
agentic pipeline, printing a human-readable trace of what every agent did.
"""
import json
import config
from models import DisputeCase, Evidence
from orchestrator import run_pipeline


def load_sample_cases():
    with open(config.SAMPLE_CASES_FILE, "r") as f:
        raw_cases = json.load(f)

    cases = []
    for rc in raw_cases:
        evidence = [Evidence(**e) for e in rc["evidence"]]
        case = DisputeCase(
            case_id=rc["case_id"],
            cardholder_id=rc["cardholder_id"],
            merchant_id=rc["merchant_id"],
            transaction_amount=rc["transaction_amount"],
            dispute_reason_raw=rc["dispute_reason_raw"],
            evidence=evidence,
        )
        cases.append(case)
    return cases


def print_case_report(case: DisputeCase):
    print("=" * 78)
    print(f"CASE {case.case_id}  |  Amount: ${case.transaction_amount:.2f}  |  "
          f"Final Status: {case.status.value.upper()}")
    print("=" * 78)
    print(f'Complaint: "{case.dispute_reason_raw}"')
    print(f"Classified dispute type : {case.dispute_type.value}")
    print(f"Facts extracted         : {len(case.extracted_facts)}")
    for f in case.extracted_facts:
        print(f"   - {f.key}: {f.value}  (source: {f.source_doc_id}, conf: {f.confidence})")
    print(f"Rules evaluated (RAG)   : {len(case.matched_rules)}")
    for r in case.matched_rules:
        print(f"   - {r.rule_id} (relevance {r.relevance_score}) -> favors_cardholder={r.favors_cardholder}")
        print(f"     reasoning: {r.reasoning}")
    print(f"Risk assessment         : score={case.risk_assessment.risk_score} "
          f"band={case.risk_assessment.risk_band}")
    print(f"Decision                : winner={case.decision.recommended_winner}  "
          f"confidence={case.decision.confidence}")
    print(f"Requires human review?  : {case.requires_human_review}")
    print(f"Compliance check        : citations_verified={case.compliance_check.citations_verified}  "
          f"issues={case.compliance_check.issues_found or 'none'}")
    print("-" * 78)
    print("Drafted communication to cardholder:")
    print(case.communication_draft)
    print("-" * 78)
    print("Full agent trace log:")
    for entry in case.trace_log:
        print(f"   {entry}")
    print()


def main():
    print(f"Running pipeline in {'MOCK MODE (no ANTHROPIC_API_KEY set)' if config.MOCK_MODE else 'LIVE MODE (using Claude API)'}\n")

    cases = load_sample_cases()
    for case in cases:
        resolved_case = run_pipeline(case)
        print_case_report(resolved_case)

    auto_resolved = sum(1 for c in cases if not c.requires_human_review)
    escalated = sum(1 for c in cases if c.requires_human_review)
    print("=" * 78)
    print(f"SUMMARY: {len(cases)} case(s) processed | "
          f"{auto_resolved} auto-resolved | {escalated} escalated to human review")
    print("=" * 78)


if __name__ == "__main__":
    main()
