"""
Intake & Classification Agent ("The Receptionist")

Job: read the cardholder's free-text complaint and classify it into one of
Visa's standard dispute categories. This determines which rules and
evidence requirements apply in every downstream step.
"""
from models import DisputeCase, DisputeType
from llm_client import call_llm_json

SYSTEM_PROMPT = """You are a dispute intake classifier for a card payment network.
Read the cardholder's complaint and classify it into exactly one of these categories:
item_not_received, fraud, duplicate_charge, not_as_described, credit_not_processed.
Return JSON: {"dispute_type": "<category>", "reasoning": "<one sentence>"}"""


def _keyword_fallback_classify(text: str) -> str:
    """Deterministic mock-mode classifier (also doubles as a sanity fallback
    if the real model ever returns something unparseable)."""
    t = text.lower()
    if "never authorized" in t or "don't recognize" in t or "fraud" in t:
        return DisputeType.FRAUD
    if "twice" in t or "duplicate" in t or "charged again" in t:
        return DisputeType.DUPLICATE_CHARGE
    if "refund" in t and ("promised" in t or "return" in t):
        return DisputeType.CREDIT_NOT_PROCESSED
    if "never arrived" in t or "did not receive" in t or "never received" in t:
        return DisputeType.ITEM_NOT_RECEIVED
    if "not as described" in t or "different from" in t or "wrong item" in t:
        return DisputeType.NOT_AS_DESCRIBED
    return DisputeType.ITEM_NOT_RECEIVED  # safe default for demo


def run(case: DisputeCase) -> DisputeCase:
    mock_result = {"dispute_type": _keyword_fallback_classify(case.dispute_reason_raw),
                   "reasoning": "(mock) matched on keywords in complaint text"}

    result = call_llm_json(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=f"Cardholder complaint: \"{case.dispute_reason_raw}\"",
        mock_fallback=mock_result,
    )

    dispute_type_str = result.get("dispute_type", mock_result["dispute_type"])
    try:
        case.dispute_type = DisputeType(dispute_type_str)
    except ValueError:
        case.dispute_type = DisputeType.ITEM_NOT_RECEIVED

    case.log(f"[Intake Agent] Classified as '{case.dispute_type.value}'. "
              f"Reasoning: {result.get('reasoning', 'n/a')}")
    return case
