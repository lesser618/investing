"""Constitutional base class and enforcement guardrails for Perennial bots.

Every autonomous or semi-autonomous bot in The Perennial Institution must:
1. Register a complete, immutable ``BotManifest`` declaring its human guild
   counterpart, bilateral elevation mechanisms, extraction ceiling, capital cap,
   drawdown circuit breaker, and explicit falsification triggers.
2. Pass ``DogmaConstitution.audit_bot_manifest`` before executing domain logic.
3. Respect real-time ``OrgHealthTelemetry`` sustainability circuit breakers so
   bots automatically stand down when institutional runway, drawdown, human
   cognitive load, or epistemic drift limits are breached.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from perennial.dogma import DogmaConstitution
from perennial.ledger import EpistemicLedger
from perennial.models import (
    BotManifest,
    DogmaAuditReport,
    OrgHealthTelemetry,
    VerdictStatus,
)


class DogmaViolationError(RuntimeError):
    """Raised when a bot fails constitutional audit or trips sustainability breakers."""

    def __init__(
        self,
        message: str,
        *,
        report: DogmaAuditReport | None = None,
    ) -> None:
        super().__init__(message)
        self.report = report


class DogmaCompliantBot(ABC):
    """Abstract base class for all Dogma-governed symbiotic institutional bots."""

    def __init__(
        self,
        *,
        manifest: BotManifest | None = None,
        constitution: DogmaConstitution | None = None,
        ledger: EpistemicLedger | None = None,
    ) -> None:
        self.manifest: BotManifest = (
            manifest if manifest is not None else self.default_manifest()
        )
        self.constitution: DogmaConstitution = (
            constitution if constitution is not None else DogmaConstitution()
        )
        self.ledger: EpistemicLedger | None = ledger

    @classmethod
    @abstractmethod
    def default_manifest(cls) -> BotManifest:
        """Return the canonical constitutional charter for this bot class."""

    def verify_constitutional_charter(
        self,
        telemetry: OrgHealthTelemetry | None = None,
    ) -> DogmaAuditReport:
        """Audit ``self.manifest`` (and optional org telemetry) before execution.

        Logs the constitutional ruling to ``self.ledger`` when attached and
        raises :class:`DogmaViolationError` whenever the audit status is
        :attr:`VerdictStatus.VETOED` or institutional sustainability circuit
        breakers are tripped.
        """
        report = self.constitution.audit_bot_manifest(self.manifest, telemetry)
        effective_report = report

        if telemetry is not None and effective_report.status != VerdictStatus.VETOED:
            org_report = self.constitution.audit_org_sustainability(telemetry)
            if org_report.status == VerdictStatus.VETOED:
                merged_violations = tuple(report.violations) + tuple(
                    v for v in org_report.violations if v not in report.violations
                )
                passed = tuple(
                    c
                    for c in report.passed_canons
                    if all(v.canon != c for v in merged_violations)
                )
                effective_report = DogmaAuditReport(
                    subject_id=self.manifest.bot_id,
                    status=VerdictStatus.VETOED,
                    passed_canons=passed,
                    violations=merged_violations,
                    sustainability_score=min(
                        report.sustainability_score,
                        org_report.sustainability_score,
                    ),
                )

        if self.ledger is not None:
            self.ledger.record_event(
                "bot_charter_audit",
                self.manifest.bot_id,
                {
                    "bot_name": self.manifest.name,
                    "version": self.manifest.version,
                    "role": str(self.manifest.role),
                    "guild": str(self.manifest.guild),
                    "status": str(effective_report.status),
                    "sustainability_score": effective_report.sustainability_score,
                    "passed_canons": [str(c) for c in effective_report.passed_canons],
                    "violations": [v.to_dict() for v in effective_report.violations],
                },
            )

        if effective_report.status == VerdictStatus.VETOED:
            violation_summary = "; ".join(
                f"[{v.canon}] {v.message}" for v in effective_report.violations
            ) or "Constitutional veto triggered."
            raise DogmaViolationError(
                f"Bot '{self.manifest.bot_id}' vetoed by DogmaConstitution: {violation_summary}",
                report=effective_report,
            )

        return effective_report
