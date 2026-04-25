"""
regulatory_monitor.py
Stage 1 — Regulatory Monitoring

Monitors RBI/SEBI sources for new circulars.
Extracts obligations using LLM and updates the Regulatory Calendar.
"""

import json
from datetime import datetime, date


# Mock regulatory obligations (in production: parsed from RSS/PDF using LLM)
MOCK_OBLIGATIONS = [
    {
        "id": "OBL-001",
        "circular_ref": "RBI DNBR.CC.PD.No.109/03.10.001/2019",
        "regulator": "RBI",
        "obligation": "Monthly Return on Capital Adequacy Ratio (CAR)",
        "due_date": "2025-04-15",
        "frequency": "Monthly",
        "threshold": "Minimum CAR >= 15%",
        "status": "OVERDUE",
        "priority": "HIGH"
    },
    {
        "id": "OBL-002",
        "circular_ref": "SEBI/HO/IMD/IMD-I DOF3/P/CIR/2021/652",
        "regulator": "SEBI",
        "obligation": "Quarterly Portfolio Disclosure — Mutual Fund Holdings",
        "due_date": "2025-04-23",
        "frequency": "Quarterly",
        "threshold": "All holdings > 1% of AUM must be disclosed",
        "status": "IN_PROGRESS",
        "priority": "HIGH"
    },
    {
        "id": "OBL-003",
        "circular_ref": "RBI Master Direction — KYC 2016 (updated 2024)",
        "regulator": "RBI",
        "obligation": "Annual KYC Refresh — High-risk customer segment",
        "due_date": "2025-03-31",
        "frequency": "Annual",
        "threshold": "100% of high-risk customers refreshed",
        "status": "SUBMITTED",
        "priority": "HIGH"
    }
]


class RegulatoryMonitor:

    def __init__(self, audit_logger):
        self.audit = audit_logger
        self.calendar = []

    def refresh_calendar(self) -> list:
        """
        In production: fetches RBI/SEBI RSS feeds, parses PDFs,
        uses LLM to extract obligations.
        In prototype: returns mock data.
        """
        self.calendar = MOCK_OBLIGATIONS.copy()
        self.audit.log("MONITORING", "Calendar refreshed", {
            "source": "mock_data",
            "obligations_loaded": len(self.calendar)
        })
        return self.calendar

    def get_due_obligations(self, period: str) -> list:
        """Return obligations relevant to the current reporting period."""
        due = [o for o in self.calendar if o["status"] in ("OVERDUE", "IN_PROGRESS")]
        self.audit.log("MONITORING", f"{len(due)} obligations due", {"period": period})
        return due

    def check_new_circulars(self) -> list:
        """
        In production: polls RSS feeds and SEBI EDGAR for new circulars.
        Returns list of newly detected obligations.
        """
        # Simulated: no new circulars in this run
        return []
