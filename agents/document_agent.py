"""
Document Intelligence Agent ("The Paperwork Reader")

Job: read every piece of evidence attached to the case (already OCR'd into
raw_text here -- in production an OCR step like Textract would run first)
and extract structured, comparable facts an LLM or rule engine can reason
over cleanly.
"""
from models import DisputeCase, ExtractedFact
from llm_client import call_llm_json

SYSTEM_PROMPT = """You are a document intelligence agent for payment dispute evidence.
Given the OCR'd text of an evidence document, extract key structured facts relevant
to resolving a payment dispute (e.g. delivery_address, delivery_status, delivery_date,
tracking_number, authentication_result, refund_status, transaction_ids).
Return JSON: {"facts": [{"key": "...", "value": "...", "confidence": 0.0-1.0}, ...]}"""


def _mock_extract(doc_type: str, raw_text: str) -> dict:
    """Deterministic keyword-based extraction used in mock mode -- mirrors
    what we'd ask the LLM to do, just via simple parsing instead."""
    facts = []
    text = raw_text

    if "Delivered" in text or "delivery" in text.lower():
        facts.append({"key": "delivery_status", "value": "delivered", "confidence": 0.9})
    if "Delivery Address:" in text:
        addr = text.split("Delivery Address:")[1].split(".")[0].strip()
        facts.append({"key": "delivery_address", "value": addr, "confidence": 0.9})
    if "shipping/billing address on file:" in text.lower() or "address on file" in text.lower():
        addr = text.split(":")[-1].strip()
        facts.append({"key": "cardholder_address_on_file", "value": addr, "confidence": 0.9})
    if "3-D Secure authentication:" in text:
        val = text.split("3-D Secure authentication:")[1].split(".")[0].strip()
        facts.append({"key": "3ds_authentication", "value": val, "confidence": 0.95})
    if "CVV match:" in text:
        val = text.split("CVV match:")[1].split(".")[0].strip()
        facts.append({"key": "cvv_match", "value": val, "confidence": 0.95})
    if "Order #" in text and text.count("Order #") >= 2:
        facts.append({"key": "duplicate_order_ids_detected", "value": "true", "confidence": 0.9})

    return {"facts": facts}


def run(case: DisputeCase) -> DisputeCase:
    for evidence in case.evidence:
        mock_result = _mock_extract(evidence.doc_type, evidence.raw_text)

        result = call_llm_json(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=f"Document type: {evidence.doc_type}\nOCR text: \"{evidence.raw_text}\"",
            mock_fallback=mock_result,
        )

        for f in result.get("facts", []):
            case.extracted_facts.append(ExtractedFact(
                key=f["key"],
                value=f["value"],
                source_doc_id=evidence.doc_id,
                confidence=f.get("confidence", 0.8),
            ))

    case.log(f"[Document Agent] Extracted {len(case.extracted_facts)} facts from "
              f"{len(case.evidence)} evidence document(s).")
    return case
