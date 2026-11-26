"""
Communication Agent ("The Letter Writer")

Job: turn the technical decision + rationale into a clear, plain-language
letter for the cardholder and merchant.
"""
from models import DisputeCase
from llm_client import call_llm

SYSTEM_PROMPT = """You are a customer communications agent for a payment network.
Write a short, clear, empathetic resolution letter (under 150 words) explaining
a dispute decision to the cardholder, in plain language, no jargon, no rule IDs."""


def _mock_letter(case: DisputeCase) -> str:
    winner = case.decision.recommended_winner
    if winner == "cardholder":
        outcome = "we have decided in your favor and a refund will be issued to your original payment method."
    elif winner == "merchant":
        outcome = "based on the evidence provided by the merchant, we were unable to support your claim."
    else:
        outcome = "we need additional evidence before we can finalize a decision on this case."

    return (
        f"Dear Cardholder,\n\n"
        f"Thank you for reporting the transaction in question (Case {case.case_id}). "
        f"After reviewing the evidence, {outcome}\n\n"
        f"If you have any questions about this decision, please contact your bank.\n\n"
        f"Sincerely,\nDispute Resolution Team"
    )


def run(case: DisputeCase) -> DisputeCase:
    mock_letter = _mock_letter(case)

    letter = call_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=(f"Case ID: {case.case_id}\n"
                     f"Decision: {case.decision.recommended_winner}\n"
                     f"Rationale: {case.decision.rationale}\n\n"
                     f"Write the letter now."),
    )

    # In mock mode call_llm() returns a placeholder string -- swap it for our
    # deterministic mock letter so the demo output is actually meaningful.
    import config
    case.communication_draft = mock_letter if config.MOCK_MODE else letter

    case.log("[Communication Agent] Drafted resolution letter for cardholder.")
    return case
