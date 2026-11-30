"""Institutional Sustainability Sentinel Bot (Canon I, IV, VI & VII).

Paired with an ``Institutional Stewardship Ombuds`` in
``GuildCell.SUSTAINABILITY_SANCTUARY``, this bot monitors organizational reserve
runway, trailing drawdown, human cognitive load, epistemic Brier calibration,
expansion readiness, and Canon VII regenerative surplus waterfalls.

Crucially, ``SustainabilitySentinelBot`` audits its own manifest with
``telemetry=None`` so it remains operational to sound constitutional alarms and
guide remediation even when the institution's health telemetry enters crisis.
"""

from __future__ import annotations

from typing import Any

from perennial.bots.base import DogmaCompliantBot
from perennial.dogma import DogmaConstitution
from perennial.frameworks import SustainabilityEngine
from perennial.ledger import EpistemicLedger
from perennial.models import (
    STAGE_NAV_CAPS,
    BotManifest,
    BotRole,
    DogmaAuditReport,
    GuildCell,
    LifecycleStage,
    OrgHealthTelemetry,
    SurplusAllocation,
    VerdictStatus,
)


class SustainabilitySentinelBot(DogmaCompliantBot):
    """Enforces organizational longevity, anti-burnout pacing, and surplus waterfalls."""

    def __init__(
        self,
        *,
        manifest: BotManifest | None = None,
        constitution: DogmaConstitution | None = None,
        ledger: EpistemicLedger | None = None,
        sustainability_engine: SustainabilityEngine | None = None,
    ) -> None:
        super().__init__(manifest=manifest, constitution=constitution, ledger=ledger)
        self._sustainability: SustainabilityEngine = (
            sustainability_engine
            if sustainability_engine is not None
            else SustainabilityEngine()
        )

    @classmethod
    def default_manifest(cls) -> BotManifest:
        """Return the constitutional charter for ``SustainabilitySentinelBot``."""
        return BotManifest(
            bot_id="bot.sustainability_sentinel.v1",
            name="Institutional Sustainability Sentinel",
            version="1.0.0",
            role=BotRole.SUSTAINABILITY_SENTINEL,
            guild=GuildCell.SUSTAINABILITY_SANCTUARY,
            human_partner_role="Institutional Stewardship Ombuds",
            human_elevation_mechanism=(
                "Continuously audits reserve runway, human cognitive load, Brier drift, "
                "and Canon VII surplus waterfalls to empower human Ombuds sabbaticals, "
                "pacing throttles, and constitutional sanctuary interventions."
            ),
            agent_elevation_mechanism=(
                "Calibrates burnout-risk thresholds, epistemic drift error budgets, and "
                "liquidity stress models against qualitative guild retrospectives led by "
                "the Institutional Stewardship Ombuds."
            ),
            max_extraction_ratio=0.05,
            max_capital_allocation_pct=STAGE_NAV_CAPS[LifecycleStage.SPORE],
            max_drawdown_circuit_breaker_pct=0.03,
            falsification_triggers=(
                "Reserve runway breaches 24-month warning threshold without prior Sentinel alert.",
                "Human cognitive load exceeds 0.75 across two consecutive review cycles without automated intake throttling.",
                "Epistemic ledger hash-chain verification fails or unresolved prediction backlog exceeds 90 days.",
            ),
            requires_blind_human_prior=True,
            prohibits_predatory_spread_widening=True,
        )

    def run_sanctuary_check(
        self,
        *,
        telemetry: OrgHealthTelemetry,
        realized_surplus_usd: float = 0.0,
    ) -> dict[str, Any]:
        """Audit institutional sustainability, expansion readiness, surplus, and ledger."""
        if realized_surplus_usd < 0.0:
            raise ValueError("realized_surplus_usd must be non-negative.")

        # Verify Sentinel's own constitutional charter with telemetry=None so the
        # Sentinel never deadlocks itself when institutional telemetry is in crisis.
        charter_report = self.verify_constitutional_charter(telemetry=None)

        org_audit = self.constitution.audit_org_sustainability(telemetry)
        expansion_ready, expansion_notes = (
            self._sustainability.evaluate_expansion_readiness(telemetry)
        )

        surplus_allocation: SurplusAllocation | None = None
        if realized_surplus_usd > 0.0:
            surplus_allocation = self._sustainability.allocate_surplus(
                realized_surplus_usd=realized_surplus_usd,
                telemetry=telemetry,
            )

        ombuds_actions = self._derive_ombuds_actions(
            telemetry=telemetry,
            org_audit=org_audit,
            expansion_ready=expansion_ready,
            expansion_notes=expansion_notes,
        )

        ledger_integrity: dict[str, Any] | None = None
        if self.ledger is not None:
            self.ledger.record_event(
                "sustainability_sanctuary_check",
                self.manifest.bot_id,
                {
                    "org_status": str(org_audit.status),
                    "sustainability_score": org_audit.sustainability_score,
                    "reserve_runway_months": round(telemetry.reserve_runway_months, 2),
                    "expansion_ready": expansion_ready,
                    "realized_surplus_usd": realized_surplus_usd,
                    "violation_count": len(org_audit.violations),
                },
            )
            chain_valid, event_count = self.ledger.verify_chain_integrity()
            brier_score = self.ledger.compute_brier_score()
            ledger_integrity = {
                "chain_valid": chain_valid,
                "event_count": event_count,
                "brier_score": brier_score,
            }

        return {
            "bot_id": self.manifest.bot_id,
            "charter_report": charter_report,
            "org_audit": org_audit,
            "status": org_audit.status,
            "sustainability_score": org_audit.sustainability_score,
            "circuit_breaker_tripped": org_audit.status == VerdictStatus.VETOED,
            "expansion_ready": expansion_ready,
            "expansion_notes": expansion_notes,
            "telemetry": telemetry,
            "surplus_allocation": surplus_allocation,
            "ledger_integrity": ledger_integrity,
            "human_ombuds_actions": ombuds_actions,
        }

    @staticmethod
    def _derive_ombuds_actions(
        *,
        telemetry: OrgHealthTelemetry,
        org_audit: DogmaAuditReport,
        expansion_ready: bool,
        expansion_notes: tuple[str, ...],
    ) -> tuple[str, ...]:
        actions: list[str] = []
        if org_audit.status == VerdictStatus.VETOED:
            actions.append(
                "IMMEDIATE SANCTUARY FREEZE: Halt new Stage 1-3 capital commitments and convene Constitutional Council + Stewardship Ombuds."
            )
        for violation in org_audit.violations:
            actions.append(f"[{violation.canon.value}] {violation.remediation}")
        if telemetry.human_cognitive_load_index >= 0.70:
            actions.append(
                "Activate anti-burnout pacing: freeze net-new niche intake and schedule mandatory guild deep-reading recovery blocks."
            )
        if telemetry.agent_drift_error_budget_used >= 0.16:
            actions.append(
                "Convene Toolsmith Foundry & Underwriting Guild to recalibrate drifted agent priors against resolved ledger outcomes."
            )
        if not actions and expansion_ready:
            actions.append(
                "All Canon I & IV sustainability floors satisfied; authorize steady-cadence frontier scouting and guild apprenticeship rotations."
            )
        elif not actions and expansion_notes:
            actions.extend(expansion_notes)
        return tuple(actions)
