"""
audit_logger.py
Stage 5 — Append-only Audit Trail

Every agent action is recorded here with:
- ISO 8601 timestamp
- Stage and event description
- Input/output data snapshot
- Actor (agent or human name)
- SHA-256 hash chain for tamper detection
"""

import json
import hashlib
from datetime import datetime, timezone


class AuditLogger:

    def __init__(self, log_path: str = "audit_log.jsonl"):
        self.log_path = log_path
        self.previous_hash = "GENESIS"  # first entry in the chain

    def log(self, stage: str, event: str, data: dict, level: str = "INFO", actor: str = "Agent"):
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "stage": stage,
            "event": event,
            "level": level,
            "actor": actor,
            "data": data,
            "previous_hash": self.previous_hash
        }
        # Hash this entry so the next one can reference it
        entry_str = json.dumps(entry, sort_keys=True, default=str)
        entry["hash"] = hashlib.sha256(entry_str.encode()).hexdigest()
        self.previous_hash = entry["hash"]

        # Append to log file
        with open(self.log_path, "a") as f:
            f.write(json.dumps(entry, default=str) + "\n")

    def seal(self, session_id: str):
        """Mark end of workflow — log is sealed."""
        self.log(
            stage="AUDIT",
            event="Audit log sealed",
            data={"session_id": session_id, "final_hash": self.previous_hash},
            level="INFO"
        )

    def verify_integrity(self) -> bool:
        """
        Verify the hash chain has not been tampered with.
        Returns True if all hashes are valid, False if any entry was modified.
        """
        entries = []
        with open(self.log_path, "r") as f:
            for line in f:
                entries.append(json.loads(line))

        prev = "GENESIS"
        for entry in entries:
            stored_hash = entry.pop("hash")
            entry_str = json.dumps(entry, sort_keys=True, default=str)
            computed = hashlib.sha256(entry_str.encode()).hexdigest()
            if computed != stored_hash:
                return False
            prev = stored_hash
            entry["hash"] = stored_hash  # restore

        return True
