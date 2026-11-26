"""
Fraud/Risk Agent ("The Fraud Checker")

Job: pull pre-computed risk features for the cardholder and merchant from
the Feature Store, then call a (mock) fraud-scoring model -- exactly as
this agent would call Visa's existing, already-proven fraud model as a
tool in production, rather than re-implementing fraud detection itself.
"""
from models import DisputeCase, RiskAssessment
from feature_store import FeatureStore

_feature_store = FeatureStore()


def _mock_fraud_score(cardholder_features: dict, merchant_features: dict,
                       transaction_amount: float) -> float:
    """Stand-in for calling Visa's existing production fraud-scoring model.
    Simple weighted heuristic just to produce a believable 0-1 score."""
    score = 0.05
    score += min(cardholder_features.get("disputes_last_90d", 0) * 0.15, 0.3)
    if cardholder_features.get("account_age_days", 999) < 30:
        score += 0.2
    score += min(merchant_features.get("dispute_rate_pct", 0) / 100 * 2, 0.3)
    avg_txn = cardholder_features.get("avg_txn_amount", transaction_amount) or 1
    if transaction_amount > avg_txn * 5:
        score += 0.25
    return round(min(score, 1.0), 3)


def run(case: DisputeCase) -> DisputeCase:
    cardholder_features = _feature_store.get_cardholder_features(case.cardholder_id)
    merchant_features = _feature_store.get_merchant_features(case.merchant_id)

    risk_score = _mock_fraud_score(cardholder_features, merchant_features, case.transaction_amount)
    risk_band = "high" if risk_score >= 0.6 else "medium" if risk_score >= 0.3 else "low"

    case.risk_assessment = RiskAssessment(
        risk_score=risk_score,
        risk_band=risk_band,
        signals={
            "cardholder_features": cardholder_features,
            "merchant_features": merchant_features,
        },
    )

    case.log(f"[Risk Agent] Pulled features from Feature Store. "
              f"Risk score: {risk_score} ({risk_band}).")
    return case
