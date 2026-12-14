"""Deterministic fail-safe state machine."""
from dataclasses import dataclass
from enum import Enum


class SystemMode(str, Enum):
    NORMAL = "normal"
    DEGRADED = "degraded"
    READ_ONLY = "read_only"
    QUARANTINE = "quarantine"
    STOPPED = "stopped"


@dataclass
class FailSafeController:
    mode: SystemMode = SystemMode.NORMAL
    reason: str = "Startup"

    def trip(self, mode: SystemMode, reason: str):
        if mode == SystemMode.NORMAL:
            raise ValueError("A fail-safe trip must select a restrictive mode.")
        self.mode, self.reason = mode, reason[:240]
        return self.mode

    def permits(self, action: str) -> bool:
        if self.mode == SystemMode.STOPPED:
            return False
        if self.mode in (SystemMode.READ_ONLY, SystemMode.QUARANTINE):
            return action in {"read", "health", "export_audit"}
        if self.mode == SystemMode.DEGRADED:
            return action not in {"admin", "delete", "publish", "execute_external"}
        return True

    def recover(self, *, operator_approved: bool, health_checks_passed: bool) -> bool:
        if not operator_approved or not health_checks_passed:
            return False
        self.mode, self.reason = SystemMode.NORMAL, "Recovery approved after health checks."
        return True
