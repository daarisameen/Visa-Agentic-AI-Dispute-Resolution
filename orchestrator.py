"""
Orchestrator ("The Manager")

A lightweight state machine that sequences the 7 specialist agents and
applies the human-in-the-loop routing rule after the Decision Agent runs.

Production note: this would be implemented as a LangGraph StateGraph with
each agent as a node and conditional edges -- the logic below is exactly
that shape, just without the extra dependency, so the control flow is easy
to read end-to-end.
"""
import config
from models import DisputeCase, CaseStatus
from agents import (
    intake_agent,
    document_agent,
    rules_agent,
    risk_agent,
    decision_agent,
    compliance_agent,
    communication_agent,
)


def _should_auto_resolve(case: DisputeCase) -> bool:
    """The core human-in-the-loop gate: only auto-resolve when confidence is
    high AND the transaction value is below the auto-resolve ceiling."""
    if not case.decision:
        return False
    if case.decision.recommended_winner == "needs_more_evidence":
        return False
    confident_enough = case.decision.confidence >= config.AUTO_RESOLVE_CONFIDENCE_THRESHOLD
    low_enough_value = case.transaction_amount <= config.AUTO_RESOLVE_MAX_CASE_VALUE
    return confident_enough and low_enough_value


def run_pipeline(case: DisputeCase) -> DisputeCase:
    """Runs a single case through the full multi-agent pipeline, step by step."""
    case.status = CaseStatus.IN_REVIEW
    case.log(f"[Orchestrator] Starting pipeline for case {case.case_id} "
              f"(amount: ${case.transaction_amount:.2f}).")

    # Step 1: Intake & classification
    case = intake_agent.run(case)

    # Step 2: Document intelligence (extract facts from evidence)
    case = document_agent.run(case)

    # Step 3: Rules reasoning (RAG-grounded)
    case = rules_agent.run(case)

    # Step 4: Risk / fraud signal
    case = risk_agent.run(case)

    # Step 5: Decision synthesis
    case = decision_agent.run(case)

    # Step 6: Human-in-the-loop gate
    if _should_auto_resolve(case):
        case.requires_human_review = False
        case.status = CaseStatus.AUTO_RESOLVED
        case.log("[Orchestrator] Confidence and case value within auto-resolve "
                  "thresholds -> proceeding without human review.")
    else:
        case.requires_human_review = True
        case.status = CaseStatus.ESCALATED_TO_HUMAN
        case.log("[Orchestrator] Confidence too low or case value too high "
                  "-> escalating to human analyst for review.")

    # Step 7: Compliance/audit check always runs, regardless of routing
    case = compliance_agent.run(case)

    # Step 8: Draft communication (sent either after auto-resolve, or after
    # a human approves -- for this demo we draft it either way so a human
    # reviewer can see/edit it alongside the recommendation)
    case = communication_agent.run(case)

    if case.status != CaseStatus.ESCALATED_TO_HUMAN:
        case.status = CaseStatus.CLOSED

    case.log(f"[Orchestrator] Pipeline complete. Final status: {case.status.value}.")
    return case
