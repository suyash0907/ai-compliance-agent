"""
data_collector.py
Stage 2 — Data Collection

Connects to internal systems and retrieves operational data.
Uses mock JSON/CSV data in the prototype.
In production: calls real REST APIs and parses CSV exports.
"""

import json
import os


# Mock data representing what would come from real internal systems
MOCK_DATA = {
    # From Core Banking System API
    "car_pct": 18.8,
    "tier1_pct": 16.2,
    "tier2_pct": 2.6,
    "total_assets_cr": 48320,
    "risk_weighted_assets_cr": 31480,
    "npa_pct": 3.8,
    "net_npa_pct": 2.1,
    "sbe_pct": 14.1,        # Single borrower exposure
    "lcr_pct": 112.0,       # Liquidity Coverage Ratio

    # From Portfolio Management System CSV
    "aum_cr": 12840,
    "top5_pct": 38.4,       # Top-5 holdings concentration — BREACH
    "holdings_above_1pct": 23,

    # From KYC Database JSON
    "total_customers": 284312,
    "high_risk_customers": 4218,
    "kyc_refresh_pct": 99.3,  # 28 pending

    # From FIU Reporting System API
    "str_filed": 14,
    "ctr_filed": 302,
    "str_days_avg": 5.2,
    "fiu_complete_pct": 99.0,  # 3 records missing CIF ID
}

# Simulated missing fields scenario
MISSING_FIELDS_SCENARIO = {
    "fiu_cif_missing": 3,
    "kyc_pending": 28
}


class DataCollector:

    def __init__(self, audit_logger):
        self.audit = audit_logger
        self._cached_data = None

    def collect_all(self) -> dict:
        """
        Collect data from all source systems.
        Returns merged dict of all operational metrics.
        """
        data = {}

        # Source 1: Core Banking System
        try:
            cbs_data = self._fetch_cbs()
            data.update(cbs_data)
            self.audit.log("COLLECTION", "CBS data collected", {"fields": len(cbs_data)})
        except Exception as e:
            self.audit.log("COLLECTION", "CBS API failed", {"error": str(e)}, level="ERROR")
            raise

        # Source 2: Portfolio Management System
        try:
            pms_data = self._fetch_pms()
            data.update(pms_data)
            self.audit.log("COLLECTION", "PMS data collected", {"fields": len(pms_data)})
        except Exception as e:
            self.audit.log("COLLECTION", "PMS fetch failed", {"error": str(e)}, level="WARN")

        # Source 3: KYC Database
        try:
            kyc_data = self._fetch_kyc()
            data.update(kyc_data)
            self.audit.log("COLLECTION", "KYC data collected", {"fields": len(kyc_data)})
        except Exception as e:
            self.audit.log("COLLECTION", "KYC DB failed", {"error": str(e)}, level="WARN")

        # Source 4: FIU Reporting System
        try:
            fiu_data = self._fetch_fiu()
            data.update(fiu_data)
            self.audit.log("COLLECTION", "FIU data collected", {"fields": len(fiu_data)})
        except Exception as e:
            self.audit.log("COLLECTION", "FIU API failed", {"error": str(e)}, level="WARN")

        self._cached_data = data
        return data

    def get_missing_fields(self, data: dict) -> list:
        required = ["car_pct", "tier1_pct", "npa_pct", "lcr_pct", "top5_pct",
                    "kyc_refresh_pct", "fiu_complete_pct", "str_days_avg"]
        return [f for f in required if f not in data]

    def get_cached_data(self) -> dict:
        """Fallback: return last known good data if API is unavailable."""
        if self._cached_data:
            return self._cached_data
        # Load from file as last resort
        mock_path = os.path.join(os.path.dirname(__file__), "../data/mock_cbs_data.json")
        if os.path.exists(mock_path):
            with open(mock_path) as f:
                return json.load(f)
        return MOCK_DATA.copy()

    def _fetch_cbs(self) -> dict:
        """Simulates Core Banking System REST API call."""
        return {k: v for k, v in MOCK_DATA.items()
                if k in ["car_pct", "tier1_pct", "tier2_pct", "total_assets_cr",
                         "risk_weighted_assets_cr", "npa_pct", "net_npa_pct", "sbe_pct", "lcr_pct"]}

    def _fetch_pms(self) -> dict:
        """Simulates Portfolio Management System CSV parse."""
        return {k: v for k, v in MOCK_DATA.items()
                if k in ["aum_cr", "top5_pct", "holdings_above_1pct"]}

    def _fetch_kyc(self) -> dict:
        """Simulates KYC Database JSON endpoint query."""
        return {k: v for k, v in MOCK_DATA.items()
                if k in ["total_customers", "high_risk_customers", "kyc_refresh_pct"]}

    def _fetch_fiu(self) -> dict:
        """Simulates FIU Reporting System API call."""
        return {k: v for k, v in MOCK_DATA.items()
                if k in ["str_filed", "ctr_filed", "str_days_avg", "fiu_complete_pct"]}
