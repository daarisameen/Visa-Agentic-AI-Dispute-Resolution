"""
Core data models shared across every agent.
Kept as plain dataclasses so the pipeline is easy to trace end-to-end
(in production these would map to DB rows / API schemas).
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum


class DisputeType(str, Enum):
    ITEM_NOT_RECEIVED = "item_not_received"
    FRAUD = "fraud"
    DUPLICATE_CHARGE = "duplicate_charge"
    NOT_AS_DESCRIBED = "not_as_described"
    CREDIT_NOT_PROCESSED = "credit_not_processed"


class CaseStatus(str, Enum):
    NEW = "new"
    IN_REVIEW = "in_review"
    AUTO_RESOLVED = "auto_resolved"
    ESCALATED_TO_HUMAN = "escalated_to_human"
    CLOSED = "closed"


@dataclass
class Evidence:
    """Raw evidence attached to a case (receipts, shipping labels, emails, etc.)"""
    doc_id: str
    doc_type: str          # e.g. "shipping_label", "email_thread", "receipt"
    raw_text: str           # pretend this is OCR output already


@dataclass
class ExtractedFact:
    """A single structured fact pulled out of evidence by the Document Agent."""
    key: str
    value: str
    source_doc_id: str
    confidence: float


@dataclass
class RuleMatch:
    """A rule retrieved from the vector store (RAG) plus the agent's reasoning about it.

    favors_cardholder is the normalized outcome signal every dispute type maps to,
    regardless of how each individual rule's text is phrased (some rules define what
    the MERCHANT must prove, others what the ISSUER must show -- favors_cardholder
    always means "does this rule, applied to the facts, support the cardholder's claim").
    """
    rule_id: str
    rule_text: str
    relevance_score: float
    favors_cardholder: Optional[bool] = None
    reasoning: str = ""


@dataclass
class RiskAssessment:
    risk_score: float          # 0.0 (low) - 1.0 (high)
    risk_band: str              # "low" | "medium" | "high"
    signals: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Decision:
    recommended_winner: str     # "cardholder" | "merchant" | "needs_more_evidence"
    confidence: float            # 0.0 - 1.0
    rationale: str
    cited_rule_ids: List[str] = field(default_factory=list)


@dataclass
class ComplianceCheck:
    citations_verified: bool
    issues_found: List[str] = field(default_factory=list)
    audit_trail: List[str] = field(default_factory=list)


@dataclass
class DisputeCase:
    case_id: str
    cardholder_id: str
    merchant_id: str
    transaction_amount: float
    dispute_reason_raw: str          # free-text complaint from cardholder
    evidence: List[Evidence] = field(default_factory=list)
    status: CaseStatus = CaseStatus.NEW

    # populated as the case moves through the pipeline
    dispute_type: Optional[DisputeType] = None
    extracted_facts: List[ExtractedFact] = field(default_factory=list)
    matched_rules: List[RuleMatch] = field(default_factory=list)
    risk_assessment: Optional[RiskAssessment] = None
    decision: Optional[Decision] = None
    compliance_check: Optional[ComplianceCheck] = None
    communication_draft: Optional[str] = None
    requires_human_review: bool = False
    trace_log: List[str] = field(default_factory=list)

    def log(self, message: str):
        self.trace_log.append(message)
