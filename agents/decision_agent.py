"""
Decision Agent ("The Judge")

Job: synthesize the extracted facts, rule-applicability findings, and risk
assessment into one final recommendation with a confidence score --
the "who wins and why" step.
"""
from models import DisputeCase, Decision


def run(case: DisputeCase) -> DisputeCase:
    favors_cardholder_votes = [r for r in case.matched_rules if r.favors_cardholder is True]
    favors_merchant_votes = [r for r in case.matched_rules if r.favors_cardholder is False]

    # Simple, explainable synthesis logic (in production the LLM does this
    # weighing in natural language; kept rule-based here so the "judge" logic
    # is fully transparent and traceable for the demo). favors_cardholder is
    # already normalized by the Rules Agent, so this aggregation is the same
    # shape for every dispute type.
    if case.dispute_type.value in ("item_not_received", "duplicate_charge", "fraud"):
        if favors_cardholder_votes:
            winner = "cardholder"
            base_confidence = 0.9
        elif favors_merchant_votes:
            winner = "merchant"
            base_confidence = 0.85
        else:
            winner = "needs_more_evidence"
            base_confidence = 0.4
    else:
        winner = "needs_more_evidence"
        base_confidence = 0.5

    # Risk score nudges confidence -- high fraud risk reinforces a cardholder win
    # on fraud disputes, or should lower confidence on ambiguous ones.
    confidence = base_confidence
    if case.risk_assessment:
        if case.dispute_type.value == "fraud" and case.risk_assessment.risk_band == "high":
            confidence = min(confidence + 0.05, 0.99)
        if case.risk_assessment.risk_band == "high" and winner == "merchant":
            confidence -= 0.15  # be more cautious ruling for merchant on a high-risk case

    reasoning_parts = [r.reasoning for r in case.matched_rules if r.reasoning]
    rationale = " ".join(reasoning_parts) if reasoning_parts else "Insufficient grounds to decide automatically."

    case.decision = Decision(
        recommended_winner=winner,
        confidence=round(max(min(confidence, 0.99), 0.05), 2),
        rationale=rationale,
        cited_rule_ids=[r.rule_id for r in case.matched_rules],
    )

    case.log(f"[Decision Agent] Recommendation: '{winner}' "
              f"(confidence: {case.decision.confidence}).")
    return case
