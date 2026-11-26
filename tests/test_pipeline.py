"""
Basic smoke tests -- run with: python -m pytest tests/ -v
(or just `python tests/test_pipeline.py` for a plain run without pytest)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import DisputeCase, Evidence
from orchestrator import run_pipeline


def make_case(case_id, cardholder_id, merchant_id, amount, complaint, evidence_list):
    return DisputeCase(
        case_id=case_id,
        cardholder_id=cardholder_id,
        merchant_id=merchant_id,
        transaction_amount=amount,
        dispute_reason_raw=complaint,
        evidence=[Evidence(**e) for e in evidence_list],
    )


def test_item_not_received_wrong_address_favors_cardholder():
    case = make_case(
        "TEST-1", "CH-88213", "MER-4471", 45.99,
        "I never received my order.",
        [
            {"doc_id": "E1", "doc_type": "shipping_label",
             "raw_text": "Status: Delivered. Delivery Address: 1 Elm St."},
            {"doc_id": "E2", "doc_type": "customer_profile",
             "raw_text": "Cardholder billing/shipping address on file: 99 Pine St."},
        ],
    )
    result = run_pipeline(case)
    assert result.dispute_type.value == "item_not_received"
    assert result.decision.recommended_winner == "cardholder"
    print("PASS: test_item_not_received_wrong_address_favors_cardholder")


def test_high_value_case_always_escalates():
    case = make_case(
        "TEST-2", "CH-77410", "MER-9012", 8250.00,
        "I never authorized this transaction.",
        [{"doc_id": "E3", "doc_type": "authentication_log",
          "raw_text": "3-D Secure authentication: NOT COMPLETED. CVV match: FAIL."}],
    )
    result = run_pipeline(case)
    assert result.requires_human_review is True
    print("PASS: test_high_value_case_always_escalates")


def test_compliance_agent_flags_hallucinated_citation():
    case = make_case(
        "TEST-3", "CH-55009", "MER-2288", 19.99,
        "Charged twice for the same order.",
        [{"doc_id": "E4", "doc_type": "transaction_log",
          "raw_text": "Order #A1. Order #A1."}],
    )
    result = run_pipeline(case)
    # tamper with the decision to simulate a hallucinated citation, then
    # re-run just the compliance step to confirm it catches it
    from agents import compliance_agent
    result.decision.cited_rule_ids.append("VCR-99.9-FAKE")
    result = compliance_agent.run(result)
    assert result.compliance_check.citations_verified is False
    assert any("FAKE" in issue for issue in result.compliance_check.issues_found)
    print("PASS: test_compliance_agent_flags_hallucinated_citation")


if __name__ == "__main__":
    test_item_not_received_wrong_address_favors_cardholder()
    test_high_value_case_always_escalates()
    test_compliance_agent_flags_hallucinated_citation()
    print("\nAll smoke tests passed.")
