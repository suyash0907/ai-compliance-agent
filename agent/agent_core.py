"""
agent_core.py
AI Compliance Monitoring Agent — Core Orchestrator
Neon AI Limited — Candidate Assignment

This is the main entry point for the compliance agent.
It orchestrates all 5 stages in sequence, handles failures,
and manages human-in-the-loop approval points.
"""

import json
import logging
from datetime import datetime
from regulatory_monitor import RegulatoryMonitor
from data_collector import DataCollector
from validation_engine import ValidationEngine
from report_generator import ReportGenerator
from audit_logger import AuditLogger

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)


class ComplianceAgent:
    """
    Single AI agent that orchestrates the full compliance lifecycle:
    Monitor → Collect → Validate → Report → Submit → Audit
    """

    def __init__(self, config: dict):
        self.config = config
        self.audit = AuditLogger(config.get("audit_log_path", "audit_log.jsonl"))
        self.monitor = RegulatoryMonitor(self.audit)
        self.collector = DataCollector(self.audit)
        self.validator = ValidationEngine(self.audit)
        self.reporter = ReportGenerator(self.audit)
        self.session_id = f"SESSION-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

    def run(self, reporting_period: str) -> dict:
        """
        Run the full compliance workflow for the given reporting period.

        Args:
            reporting_period: e.g. "Q1-FY2025-26"

        Returns:
            dict with workflow result, report reference, and audit summary
        """
        logger.info(f"=== Compliance Agent starting — session {self.session_id} ===")
        self.audit.log("AGENT", "Workflow started", {"session": self.session_id, "period": reporting_period})

        # ── STAGE 1: Regulatory Monitoring ──────────────────────────────────
        logger.info("Stage 1: Regulatory monitoring")
        try:
            calendar = self.monitor.refresh_calendar()
            due_obligations = self.monitor.get_due_obligations(reporting_period)
            self.audit.log("MONITORING", f"{len(due_obligations)} obligations due", {"obligations": due_obligations})
        except Exception as e:
            logger.error(f"Stage 1 failed: {e}")
            self.audit.log("MONITORING", "Stage failed", {"error": str(e)}, level="ERROR")
            return self._fail("Stage 1 — Regulatory monitoring failed", str(e))

        # ── STAGE 2: Data Collection ─────────────────────────────────────────
        logger.info("Stage 2: Data collection")
        try:
            collected_data = self.collector.collect_all()
            missing = self.collector.get_missing_fields(collected_data)
            if missing:
                self.audit.log("COLLECTION", "Missing fields detected", {"missing": missing}, level="WARN")
                self._notify_team("data_ops", f"Missing data fields: {missing}")
            self.audit.log("COLLECTION", "Data collected", {"sources": list(collected_data.keys())})
        except Exception as e:
            logger.error(f"Stage 2 failed: {e}")
            self.audit.log("COLLECTION", "Stage failed", {"error": str(e)}, level="ERROR")
            collected_data = self.collector.get_cached_data()
            self.audit.log("COLLECTION", "Using cached data as fallback", {}, level="WARN")

        # ── STAGE 3: Validation ──────────────────────────────────────────────
        logger.info("Stage 3: Validation")
        validation_results = self.validator.run_all_rules(collected_data)
        failures = [r for r in validation_results if r["status"] == "FAIL"]
        warnings = [r for r in validation_results if r["status"] == "WARN"]

        self.audit.log("VALIDATION", f"{len(validation_results)} rules evaluated", {
            "pass": len([r for r in validation_results if r["status"] == "PASS"]),
            "warn": len(warnings),
            "fail": len(failures)
        })

        if failures:
            logger.warning(f"{len(failures)} validation failures — escalating to human")
            self.audit.log("VALIDATION", "Failures detected — human review required", {"failures": failures}, level="FAIL")
            approved = self._request_human_approval(failures)
            if not approved:
                return self._fail("Validation failed — human did not approve", failures)
            self.audit.log("VALIDATION", "Human approved proceeding despite failures", {}, level="HUMAN")

        # ── STAGE 4: Report Generation ───────────────────────────────────────
        logger.info("Stage 4: Report generation")
        try:
            report = self.reporter.generate(
                period=reporting_period,
                data=collected_data,
                validation_results=validation_results,
                warnings=warnings,
                failures=failures
            )
            self.audit.log("REPORT", "Report generated", {"reference": report["reference"]})
        except Exception as e:
            logger.error(f"Stage 4 failed: {e}")
            self.audit.log("REPORT", "Report generation failed", {"error": str(e)}, level="ERROR")
            return self._fail("Stage 4 — Report generation failed", str(e))

        # ── STAGE 5: Submission & Audit ──────────────────────────────────────
        logger.info("Stage 5: Submission")
        try:
            submission_result = self._submit_report(report)
            self.audit.log("SUBMISSION", "Report submitted", submission_result)
        except Exception as e:
            logger.error(f"Submission failed: {e}")
            self.audit.log("SUBMISSION", "Submission failed — manual submission required", {"error": str(e)}, level="ERROR")
            self._notify_team("compliance_head", f"Manual submission required for {report['reference']}")

        # Seal audit log
        self.audit.seal(self.session_id)
        logger.info(f"=== Workflow complete — {report['reference']} ===")

        return {
            "status": "SUCCESS",
            "session_id": self.session_id,
            "report_reference": report["reference"],
            "validation_summary": {
                "total_rules": len(validation_results),
                "pass": len([r for r in validation_results if r["status"] == "PASS"]),
                "warn": len(warnings),
                "fail": len(failures)
            }
        }

    def _request_human_approval(self, failures: list) -> bool:
        """
        In production: send notification and wait for approval via web UI or email.
        In this prototype: simulates approval.
        """
        logger.info("Requesting human approval for validation failures")
        self._notify_team("risk_officer", f"Validation failures require review: {failures}")
        # Simulate: in production this would poll an approval endpoint
        return True  # Simulated approval

    def _submit_report(self, report: dict) -> dict:
        """Simulate report submission to SEBI/RBI portal."""
        logger.info(f"Submitting report {report['reference']} to regulatory portal")
        return {
            "submitted_at": datetime.utcnow().isoformat(),
            "reference": report["reference"],
            "acknowledgment": f"ACK-{report['reference']}-{datetime.utcnow().strftime('%H%M%S')}",
            "portal": "SEBI SCORES / RBI portal (simulated)"
        }

    def _notify_team(self, team: str, message: str):
        """Send alert via email/Slack (simulated in prototype)."""
        logger.info(f"[NOTIFY → {team}] {message}")
        self.audit.log("NOTIFICATION", f"Alert sent to {team}", {"message": message})

    def _fail(self, reason: str, detail) -> dict:
        """Return a structured failure result."""
        self.audit.log("AGENT", "Workflow failed", {"reason": reason, "detail": str(detail)}, level="ERROR")
        return {"status": "FAILED", "session_id": self.session_id, "reason": reason, "detail": str(detail)}


# ── Entry point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    config = {
        "audit_log_path": "audit_log.jsonl",
        "anthropic_api_key_env": "ANTHROPIC_API_KEY",
        "notification_email": "compliance@fincorp.in",
        "slack_webhook_env": "SLACK_WEBHOOK_URL"
    }

    agent = ComplianceAgent(config)
    result = agent.run(reporting_period="Q1-FY2025-26")

    print("\n=== AGENT RESULT ===")
    print(json.dumps(result, indent=2))
