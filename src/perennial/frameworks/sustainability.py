"""Organizational Sustainability & Regenerative Surplus Waterfall Engine.

Implements Canon I (Sustainability Floor) expansion readiness gating and
Canon VII (Regenerative Surplus) deterministic waterfall distribution.
"""

from __future__ import annotations

import math

from perennial.dogma.constitution import DogmaConstitution
from perennial.models import OrgHealthTelemetry, SurplusAllocation, VerdictStatus


class SustainabilityEngine:
    """Institutional longevity, runway protection, and surplus allocation engine."""

    TARGET_RESERVE_RUNWAY_MONTHS: float = 42.0
    MIN_RESERVE_REPLENISHMENT_SHARE: float = 0.20
    ELEVATION_SHARE_OF_REMAINDER: float = 0.25
    COMMONS_SHARE_OF_REMAINDER: float = 0.25
    SEED_POOL_SHARE_OF_REMAINDER: float = 0.50

    def __init__(self, constitution: DogmaConstitution | None = None) -> None:
        self.constitution: DogmaConstitution = (
            constitution if constitution is not None else DogmaConstitution()
        )

    def default_healthy_telemetry(self) -> OrgHealthTelemetry:
        """Return baseline healthy institutional telemetry satisfying all Canons."""
        return OrgHealthTelemetry(
            nav_usd=100_000_000.0,
            liquid_reserves_usd=10_800_000.0,
            monthly_operating_burn_usd=225_000.0,
            trailing_drawdown_pct=0.018,
            human_cognitive_load_index=0.48,
            human_mastery_growth_score=0.78,
            agent_drift_error_budget_used=0.07,
            agent_brier_calibration=0.11,
        )

    def allocate_surplus(
        self,
        *,
        realized_surplus_usd: float,
        telemetry: OrgHealthTelemetry,
    ) -> SurplusAllocation:
        """Distribute realized Stage 4 surplus via the Canon VII regenerative waterfall."""
        surplus = float(realized_surplus_usd)
        if not math.isfinite(surplus) or surplus < 0.0:
            raise ValueError(
                f"realized_surplus_usd must be a finite non-negative amount, got {realized_surplus_usd!r}"
            )
        if not isinstance(telemetry, OrgHealthTelemetry):
            raise TypeError(
                f"telemetry must be OrgHealthTelemetry, got {type(telemetry).__name__}"
            )

        if surplus == 0.0:
            return SurplusAllocation(
                gross_realized_surplus_usd=0.0,
                reserve_replenishment_usd=0.0,
                human_agent_elevation_usd=0.0,
                open_commons_reinvestment_usd=0.0,
                frontier_niche_seed_pool_usd=0.0,
                notes=("Zero realized surplus available for Canon VII distribution.",),
            )

        monthly_burn = max(telemetry.monthly_operating_burn_usd, 0.0)
        target_reserves = self.TARGET_RESERVE_RUNWAY_MONTHS * monthly_burn
        shortfall_to_target = max(0.0, target_reserves - telemetry.liquid_reserves_usd)
        baseline_reserve_cut = self.MIN_RESERVE_REPLENISHMENT_SHARE * surplus

        reserve_usd = min(surplus, max(shortfall_to_target, baseline_reserve_cut))
        distributable_usd = max(0.0, surplus - reserve_usd)

        elevation_usd = self.ELEVATION_SHARE_OF_REMAINDER * distributable_usd
        commons_usd = self.COMMONS_SHARE_OF_REMAINDER * distributable_usd
        prior_buckets = (reserve_usd + elevation_usd) + commons_usd
        seed_pool_usd = max(0.0, surplus - prior_buckets)

        notes: list[str] = []
        current_runway = telemetry.reserve_runway_months
        if shortfall_to_target > baseline_reserve_cut:
            post_runway = (
                (telemetry.liquid_reserves_usd + reserve_usd) / monthly_burn
                if monthly_burn > 0.0
                else float("inf")
            )
            notes.append(
                f"Canon VII Priority 1: Replenished liquid reserves from "
                f"{current_runway:.1f}m toward {self.TARGET_RESERVE_RUNWAY_MONTHS:.0f}m "
                f"target (post-top-up runway={post_runway:.1f}m)."
            )
        else:
            notes.append(
                f"Canon VII Priority 1: Runway healthy ({current_runway:.1f}m); "
                f"applied {self.MIN_RESERVE_REPLENISHMENT_SHARE:.0%} structural reserve compounding."
            )

        notes.append(
            "Canon VII Remainder Split: 25% symbiotic human-agent elevation, "
            "25% open ecosystem commons, 50% frontier niche Spore/Germination seed pool."
        )

        return SurplusAllocation(
            gross_realized_surplus_usd=surplus,
            reserve_replenishment_usd=reserve_usd,
            human_agent_elevation_usd=elevation_usd,
            open_commons_reinvestment_usd=commons_usd,
            frontier_niche_seed_pool_usd=seed_pool_usd,
            notes=tuple(notes),
        )

    def evaluate_expansion_readiness(
        self,
        telemetry: OrgHealthTelemetry,
    ) -> tuple[bool, tuple[str, ...]]:
        """Determine whether organizational health permits new niche/stage expansion."""
        audit = self.constitution.audit_org_sustainability(telemetry)
        if audit.status == VerdictStatus.APPROVED:
            return (True, ())

        blockers = tuple(
            f"[{v.canon.value}:{v.severity}] {v.message}" for v in audit.violations
        )
        return (False, blockers)
