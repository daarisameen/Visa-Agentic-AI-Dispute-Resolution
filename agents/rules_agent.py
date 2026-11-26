"""
Rules Reasoning Agent ("The Rulebook Expert")

Job: retrieve the most relevant Visa Core Rules for this dispute type (RAG),
then reason -- grounded ONLY in the retrieved text -- about whether the
extracted facts satisfy the rule's requirements.
"""
from models import DisputeCase
from vector_store import VectorStore
from llm_client import call_llm_json

SYSTEM_PROMPT = """You are a payment network rules-compliance agent.
You will be given: (1) a dispute type, (2) facts extracted from evidence, and
(3) the exact text of the applicable rule retrieved from the rulebook.
Determine whether, applying this rule to these facts, the outcome favors the
CARDHOLDER (e.g. merchant failed to meet a required burden of proof) or the
MERCHANT (e.g. merchant met the required burden of proof).
You MUST ground your answer only in the provided rule text -- never invent a rule.
Return JSON: {"favors_cardholder": true/false, "reasoning": "<explanation citing the rule>"}"""

_vector_store = VectorStore()


def _mock_rule_reasoning(dispute_type: str, facts: dict, rule_text: str) -> dict:
    """Deterministic mock reasoning mirroring what we'd ask the LLM to judge.
    Always normalized to favors_cardholder, regardless of how the underlying
    rule text is phrased (some rules state the merchant's burden, others the
    issuer's) -- this keeps the Decision Agent's aggregation logic simple and
    correct across every dispute type."""
    if dispute_type == "item_not_received":
        delivered = facts.get("delivery_status") == "delivered"
        delivery_addr = facts.get("delivery_address", "")
        cardholder_addr = facts.get("cardholder_address_on_file", "")
        if delivered and delivery_addr and cardholder_addr and delivery_addr != cardholder_addr:
            return {"favors_cardholder": True,
                    "reasoning": ("Item was delivered, but to a different address "
                                  f"('{delivery_addr}') than the cardholder's address on file "
                                  f"('{cardholder_addr}'). The merchant has NOT met the required "
                                  "proof-of-delivery-to-correct-address burden, so the claim "
                                  "favors the cardholder.")}
        if delivered:
            return {"favors_cardholder": False,
                    "reasoning": "Delivery confirmed to the cardholder's correct address; "
                                 "merchant met the proof-of-delivery burden."}
        return {"favors_cardholder": True,
                "reasoning": "No valid proof of delivery found; merchant did not meet the burden."}

    if dispute_type == "fraud":
        threeds = facts.get("3ds_authentication", "").upper()
        cvv = facts.get("cvv_match", "").upper()
        if "NOT COMPLETED" in threeds or "FAIL" in cvv:
            return {"favors_cardholder": True,
                    "reasoning": ("Authentication failed at time of sale (3DS: "
                                  f"{threeds or 'n/a'}, CVV: {cvv or 'n/a'}). Merchant cannot "
                                  "shift liability away; fraud claim is supported.")}
        return {"favors_cardholder": False,
                "reasoning": "Strong authentication signals present; fraud claim not supported."}

    if dispute_type == "duplicate_charge":
        if facts.get("duplicate_order_ids_detected") == "true":
            return {"favors_cardholder": True,
                    "reasoning": "Two transactions share identical order IDs -- duplicate charge "
                                 "confirmed, merchant did not show these were separate purchases."}
        return {"favors_cardholder": False, "reasoning": "No matching duplicate order IDs found."}

    return {"favors_cardholder": None, "reasoning": "Insufficient facts to evaluate this rule."}


def run(case: DisputeCase) -> DisputeCase:
    facts_dict = {f.key: f.value for f in case.extracted_facts}

    query = f"{case.dispute_type.value} evidence requirements proof"
    retrieved_rules = _vector_store.search(query, dispute_type_filter=case.dispute_type.value)

    for rule_match in retrieved_rules:
        mock_result = _mock_rule_reasoning(case.dispute_type.value, facts_dict, rule_match.rule_text)

        result = call_llm_json(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=(f"Dispute type: {case.dispute_type.value}\n"
                         f"Extracted facts: {facts_dict}\n"
                         f"Rule ({rule_match.rule_id}): \"{rule_match.rule_text}\""),
            mock_fallback=mock_result,
        )

        rule_match.favors_cardholder = result.get("favors_cardholder")
        rule_match.reasoning = result.get("reasoning", "")
        case.matched_rules.append(rule_match)

    case.log(f"[Rules Agent] Retrieved and evaluated {len(retrieved_rules)} rule(s) via RAG "
              f"for dispute type '{case.dispute_type.value}'.")
    return case
