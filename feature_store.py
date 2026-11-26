"""
Mock Feature Store.

Production note: this would be a real feature store (Feast, Tecton, or a
Redis/DynamoDB layer) fed by a streaming/batch pipeline that continuously
pre-computes stats from Visa's transaction data. Agents never compute
features themselves -- they just look them up by entity ID, which is why
lookups here are instant dict reads rather than live calculations.
"""
from typing import Dict, Any

# Pre-computed features, keyed by entity ID (as if a nightly batch job populated this)
_CARDHOLDER_FEATURES: Dict[str, Dict[str, Any]] = {
    "CH-88213": {"disputes_last_90d": 0, "account_age_days": 720, "avg_txn_amount": 62.10},
    "CH-77410": {"disputes_last_90d": 1, "account_age_days": 14, "avg_txn_amount": 110.00},
    "CH-55009": {"disputes_last_90d": 0, "account_age_days": 1500, "avg_txn_amount": 20.50},
}

_MERCHANT_FEATURES: Dict[str, Dict[str, Any]] = {
    "MER-4471": {"dispute_rate_pct": 1.2, "category": "electronics", "months_active": 40},
    "MER-9012": {"dispute_rate_pct": 6.8, "category": "electronics", "months_active": 3},
    "MER-2288": {"dispute_rate_pct": 0.4, "category": "subscription", "months_active": 60},
}


class FeatureStore:
    def get_cardholder_features(self, cardholder_id: str) -> Dict[str, Any]:
        return _CARDHOLDER_FEATURES.get(cardholder_id, {
            "disputes_last_90d": 0, "account_age_days": 30, "avg_txn_amount": 50.0
        })

    def get_merchant_features(self, merchant_id: str) -> Dict[str, Any]:
        return _MERCHANT_FEATURES.get(merchant_id, {
            "dispute_rate_pct": 2.0, "category": "general", "months_active": 12
        })
