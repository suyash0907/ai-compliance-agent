"""
validation_engine.py
Stage 3 — Compliance Validation Engine

Applies 18 configurable rules against collected data.
Returns PASS / WARN / FAIL for each rule.
FAIL triggers human escalation in agent_core.py.
"""

from datetime import datetime


RULES = [
    # Capital adequacy
    {"id": "CAR001", "name": "Capital Adequacy Ratio", "field": "car_pct", "operator": "gte", "threshold": 15.0, "severity": "FAIL", "regulation": "RBI DNBR"},
    {"id": "CAR002", "name": "Tier-1 Capital Ratio",   "field": "tier1_pct","operator": "gte", "threshold": 10.0, "severity": "FAIL", "regulation": "RBI DNBR"},
    # Asset quality
    {"id": "AQ001",  "name": "Gross NPA Ratio",        "field": "npa_pct",  "operator": "lte", "threshold": 5.0,  "severity": "FAIL", "regulation": "RBI"},
    {"id": "AQ002",  "name": "Single borrower exposure","field": "sbe_pct",  "operator": "lte", "threshold": 15.0, "severity": "WARN", "regulation": "RBI"},
    # Liquidity
    {"id": "LQ001",  "name": "Liquidity Coverage Ratio","field": "lcr_pct", "operator": "gte", "threshold": 100.0,"severity": "FAIL", "regulation": "RBI"},
    # Portfolio / SEBI
    {"id": "PF001",  "name": "Top-5 holdings concentration","field": "top5_pct","operator": "lte", "threshold": 35.0, "severity": "FAIL", "regulation": "SEBI LODR"},
    # KYC
    {"id": "KY001",  "name": "KYC refresh — high risk", "field": "kyc_refresh_pct","operator": "gte", "threshold": 100.0,"severity": "WARN", "regulation": "RBI KYC"},
    # FIU
    {"id": "FI001",  "name": "FIU record completeness", "field": "fiu_complete_pct","operator": "gte", "threshold": 100.0,"severity": "WARN", "regulation": "PMLA"},
    {"id": "FI002",  "name": "STR filing timeliness",   "field": "str_days_avg","operator": "lte", "threshold": 7.0,  "severity": "FAIL", "regulation": "PMLA"},
]


class ValidationEngine:

    def __init__(self, audit_logger):
        self.audit = audit_logger

    def run_all_rules(self, data: dict) -> list:
        results = []
        for rule in RULES:
            result = self._evaluate(rule, data)
            results.append(result)
        return results

    def _evaluate(self, rule: dict, data: dict) -> dict:
        field = rule["field"]
        actual = data.get(field)

        if actual is None:
            return {
                "rule_id": rule["id"],
                "name": rule["name"],
                "regulation": rule["regulation"],
                "expected": f"{rule['operator']} {rule['threshold']}",
                "actual": "MISSING",
                "status": "WARN",
                "message": f"Field '{field}' not found in collected data"
            }

        passed = self._compare(actual, rule["operator"], rule["threshold"])

        if passed:
            status = "PASS"
        elif rule["severity"] == "FAIL":
            status = "FAIL"
        else:
            status = "WARN"

        return {
            "rule_id": rule["id"],
            "name": rule["name"],
            "regulation": rule["regulation"],
            "expected": f"{rule['operator'].upper()} {rule['threshold']}",
            "actual": actual,
            "status": status,
            "message": "" if passed else f"{rule['name']} breach: {actual} vs threshold {rule['threshold']}"
        }

    def _compare(self, actual, operator: str, threshold: float) -> bool:
        if operator == "gte":
            return float(actual) >= threshold
        elif operator == "lte":
            return float(actual) <= threshold
        elif operator == "eq":
            return float(actual) == threshold
        return False

    def get_missing_fields(self, data: dict) -> list:
        missing = []
        for rule in RULES:
            if rule["field"] not in data:
                missing.append(rule["field"])
        return missing
