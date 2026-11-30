"""Constitutional Gatekeeper enforcing the Seven Immutable Canons of The Perennial Dogma.

Every autonomous or semi-autonomous bot manifest, organizational sustainability check,
and capital sizing calculation passes through ``DogmaConstitution`` before any
capital or attention commitment is authorized.
"""

from __future__ import annotations

import math

from perennial.models import (
    STAGE_NAV_CAPS,
    BotManifest,
    CanonId,
    CanonViolation,
    DogmaAuditReport,
    LifecycleStage,
    OrgHealthTelemetry,
    VerdictStatus,
)


def _clamp(value: float, lower: float, upper: float) -> float:
    """Deterministically bound ``value`` within ``[lower, upper]``."""
    return min(max(value, lower), upper)


def _ensure_finite(name: str, value: float) -> float:
    """Validate that a numeric parameter is a finite real number."""
    val = float(value)
    if not math.isfinite(val):
        raise ValueError(f"{name} must be finite, got {value!r}")
    return val


class DogmaConstitution:
    """Deterministic constitutional gatekeeper for The Perennial Institution."""

    MIN_RUNWAY_MONTHS: float = 36.0
    MAX_EXTRACTION_RATIO: float = 0.30
    MAX_HUMAN_COGNITIVE_LOAD: float = 0.75
    MAX_AGENT_DRIFT_BUDGET: float = 0.20
    MAX_DRAWDOWN_CIRCUIT_BREAKER: float = 0.05
    KELLY_SAFETY_MULTIPLIER: float = 0.25

    MAX_ORG_TRAILING_DRAWDOWN: float = 0.08
    WARN_ORG_TRAILING_DRAWDOWN: float = 0.05
    WARN_AGENT_BRIER: float = 0.18
    TARGET_AGENT_BRIER: float = 0.22
    MAX_AGENT_BRIER: float = 0.25
    MIN_HUMAN_MASTERY_GROWTH: float = 0.40
    MAX_BOT_CAPITAL_ALLOCATION: float = 0.10
    MIN_ELEVATION_MECHANISM_CHARS: int = 20
    MIN_FALSIFICATION_TRIGGERS: int = 2

    def audit_org_sustainability(
        self,
        telemetry: OrgHealthTelemetry,
    ) -> DogmaAuditReport:
        """Audit institutional health telemetry against Canons I, IV, and VI."""
        if not isinstance(telemetry, OrgHealthTelemetry):
            raise TypeError(
                f"telemetry must be OrgHealthTelemetry, got {type(telemetry).__name__}"
            )

        evaluated_canons: tuple[CanonId, ...] = (
            CanonId.CANON_I_SUSTAINABILITY_FLOOR,
            CanonId.CANON_IV_SYMBIOTIC_DYAD,
            CanonId.CANON_VI_EPISTEMIC_HONESTY,
        )
        violations: list[CanonViolation] = []

        if telemetry.nav_usd <= 0.0 or telemetry.liquid_reserves_usd < 0.0:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_I_SUSTAINABILITY_FLOOR,
                    severity="hard_veto",
                    message=(
                        f"Invalid or depleted institutional balance sheet "
                        f"(NAV=${telemetry.nav_usd:,.2f}, "
                        f"reserves=${telemetry.liquid_reserves_usd:,.2f})."
                    ),
                    remediation=(
                        "Halt all capital deployment immediately and recapitalize "
                        "unencumbered liquid reserves."
                    ),
                )
            )

        runway = telemetry.reserve_runway_months
        if runway < self.MIN_RUNWAY_MONTHS:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_I_SUSTAINABILITY_FLOOR,
                    severity="hard_veto",
                    message=(
                        f"Liquid reserve runway is {runway:.1f} months, breaching "
                        f"the {self.MIN_RUNWAY_MONTHS:.1f}-month Canon I floor."
                    ),
                    remediation=(
                        "Freeze new niche expansion and divert realized surplus to "
                        "liquid operating reserves until runway exceeds 36 months."
                    ),
                )
            )

        if telemetry.trailing_drawdown_pct < 0.0:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_I_SUSTAINABILITY_FLOOR,
                    severity="hard_veto",
                    message=(
                        f"Trailing drawdown percentage cannot be negative "
                        f"({telemetry.trailing_drawdown_pct:.4f})."
                    ),
                    remediation="Repair telemetry accounting feed before authorizing execution.",
                )
            )
        elif telemetry.trailing_drawdown_pct > self.MAX_ORG_TRAILING_DRAWDOWN:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_I_SUSTAINABILITY_FLOOR,
                    severity="hard_veto",
                    message=(
                        f"Trailing organizational drawdown ({telemetry.trailing_drawdown_pct:.1%}) "
                        f"exceeds hard ceiling ({self.MAX_ORG_TRAILING_DRAWDOWN:.1%})."
                    ),
                    remediation=(
                        "Engage institutional circuit breaker, trim correlated exposures, "
                        "and conduct post-mortem across active guilds."
                    ),
                )
            )
        elif telemetry.trailing_drawdown_pct > self.WARN_ORG_TRAILING_DRAWDOWN:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_I_SUSTAINABILITY_FLOOR,
                    severity="warning",
                    message=(
                        f"Trailing organizational drawdown ({telemetry.trailing_drawdown_pct:.1%}) "
                        f"exceeds caution threshold ({self.WARN_ORG_TRAILING_DRAWDOWN:.1%})."
                    ),
                    remediation=(
                        "Tighten stage sizing caps and defer new Stage 2+ commitments "
                        "until drawdown recovers below 5.0%."
                    ),
                )
            )

        if telemetry.human_cognitive_load_index > self.MAX_HUMAN_COGNITIVE_LOAD:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_IV_SYMBIOTIC_DYAD,
                    severity="hard_veto",
                    message=(
                        f"Human cognitive load index ({telemetry.human_cognitive_load_index:.2f}) "
                        f"exceeds Canon IV maximum ({self.MAX_HUMAN_COGNITIVE_LOAD:.2f})."
                    ),
                    remediation=(
                        "Automate routine telemetry synthesis, consolidate alerts, and "
                        "pause new underwriting queues until human cognitive load drops."
                    ),
                )
            )

        if telemetry.agent_drift_error_budget_used > self.MAX_AGENT_DRIFT_BUDGET:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_IV_SYMBIOTIC_DYAD,
                    severity="hard_veto",
                    message=(
                        f"Agent drift error budget used ({telemetry.agent_drift_error_budget_used:.2f}) "
                        f"exceeds Canon IV maximum ({self.MAX_AGENT_DRIFT_BUDGET:.2f})."
                    ),
                    remediation=(
                        "Step down autonomous execution privileges to human-supervised "
                        "mode and recalibrate drifted agent pipelines."
                    ),
                )
            )

        if telemetry.human_mastery_growth_score < self.MIN_HUMAN_MASTERY_GROWTH:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_IV_SYMBIOTIC_DYAD,
                    severity="warning",
                    message=(
                        f"Human mastery growth score ({telemetry.human_mastery_growth_score:.2f}) "
                        f"is below symbiotic target ({self.MIN_HUMAN_MASTERY_GROWTH:.2f})."
                    ),
                    remediation=(
                        "Rebalance guild workflows so agents surface causal Counterfactuals "
                        "and field-research agendas rather than opaque conclusions."
                    ),
                )
            )

        if telemetry.agent_brier_calibration > self.MAX_AGENT_BRIER:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_VI_EPISTEMIC_HONESTY,
                    severity="hard_veto",
                    message=(
                        f"Agent Brier score ({telemetry.agent_brier_calibration:.3f}) "
                        f"exceeds hard epistemic limit ({self.MAX_AGENT_BRIER:.3f}; "
                        f"target <= {self.TARGET_AGENT_BRIER:.2f})."
                    ),
                    remediation=(
                        "Halt uncalibrated probability forecasts and execute historical "
                        "Brier recalibration against resolved Epistemic Ledger outcomes."
                    ),
                )
            )
        elif telemetry.agent_brier_calibration > self.WARN_AGENT_BRIER:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_VI_EPISTEMIC_HONESTY,
                    severity="warning",
                    message=(
                        f"Agent Brier score ({telemetry.agent_brier_calibration:.3f}) "
                        f"is degrading above {self.WARN_AGENT_BRIER:.2f} caution band "
                        f"(operating ceiling {self.TARGET_AGENT_BRIER:.2f})."
                    ),
                    remediation=(
                        "Audit recent overconfident forecasts and widen confidence "
                        "intervals on sparse micro-market datasets."
                    ),
                )
            )

        status = self._resolve_status(violations)
        violated_canons = {v.canon for v in violations}
        passed_canons = tuple(c for c in evaluated_canons if c not in violated_canons)
        score = self._score_org_telemetry(telemetry, violations)

        return DogmaAuditReport(
            subject_id="perennial_institution",
            status=status,
            passed_canons=passed_canons,
            violations=tuple(violations),
            sustainability_score=score,
        )

    def audit_bot_manifest(
        self,
        manifest: BotManifest,
        telemetry: OrgHealthTelemetry | None = None,
    ) -> DogmaAuditReport:
        """Audit a bot registration charter against Canons I, III, IV, and VI."""
        if not isinstance(manifest, BotManifest):
            raise TypeError(
                f"manifest must be BotManifest, got {type(manifest).__name__}"
            )

        evaluated_canons: list[CanonId] = [
            CanonId.CANON_I_SUSTAINABILITY_FLOOR,
            CanonId.CANON_III_CULTIVATION_OVER_EXTRACTION,
            CanonId.CANON_IV_SYMBIOTIC_DYAD,
            CanonId.CANON_VI_EPISTEMIC_HONESTY,
        ]
        violations: list[CanonViolation] = []

        # Canon I: Circuit breaker & NAV allocation limits
        if not (
            0.0
            < manifest.max_drawdown_circuit_breaker_pct
            <= self.MAX_DRAWDOWN_CIRCUIT_BREAKER
        ):
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_I_SUSTAINABILITY_FLOOR,
                    severity="hard_veto",
                    message=(
                        f"Bot max_drawdown_circuit_breaker_pct "
                        f"({manifest.max_drawdown_circuit_breaker_pct:.2%}) must lie in "
                        f"(0.0%, {self.MAX_DRAWDOWN_CIRCUIT_BREAKER:.2%}]."
                    ),
                    remediation=(
                        "Configure an automatic drawdown circuit breaker strictly greater "
                        "than 0% and at most 5.0%."
                    ),
                )
            )

        if not (0.0 <= manifest.max_capital_allocation_pct <= self.MAX_BOT_CAPITAL_ALLOCATION):
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_I_SUSTAINABILITY_FLOOR,
                    severity="hard_veto",
                    message=(
                        f"Bot max_capital_allocation_pct "
                        f"({manifest.max_capital_allocation_pct:.2%}) must lie in "
                        f"[0.0%, {self.MAX_BOT_CAPITAL_ALLOCATION:.2%}]."
                    ),
                    remediation=(
                        "Cap bot capital authority at or below 10.0% of institutional NAV."
                    ),
                )
            )

        org_report: DogmaAuditReport | None = None
        if telemetry is not None:
            org_report = self.audit_org_sustainability(telemetry)
            violations.extend(org_report.violations)

        # Canon III: Cultivation over Extraction
        if not (0.0 <= manifest.max_extraction_ratio <= self.MAX_EXTRACTION_RATIO):
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_III_CULTIVATION_OVER_EXTRACTION,
                    severity="hard_veto",
                    message=(
                        f"Bot max_extraction_ratio ({manifest.max_extraction_ratio:.2%}) "
                        f"exceeds Canon III ceiling ({self.MAX_EXTRACTION_RATIO:.2%})."
                    ),
                    remediation=(
                        "Redesign fee/spread capture so counterparty ecosystem value "
                        "retains >= 70% of surplus."
                    ),
                )
            )

        if manifest.prohibits_predatory_spread_widening is not True:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_III_CULTIVATION_OVER_EXTRACTION,
                    severity="hard_veto",
                    message=(
                        "Bot manifest fails to prohibit predatory spread widening during "
                        "liquidity dislocations."
                    ),
                    remediation=(
                        "Set prohibits_predatory_spread_widening=True and enforce "
                        "dampening spread bounds in counter-cyclical quoting logic."
                    ),
                )
            )

        # Canon IV: Symbiotic Human-Agent Dyad
        partner_role = manifest.human_partner_role.strip()
        human_elev = manifest.human_elevation_mechanism.strip()
        agent_elev = manifest.agent_elevation_mechanism.strip()

        if not partner_role:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_IV_SYMBIOTIC_DYAD,
                    severity="hard_veto",
                    message="Bot manifest is missing a designated human_partner_role.",
                    remediation=(
                        "Assign an explicit guild human partner role accountable for "
                        "dyadic oversight."
                    ),
                )
            )

        if len(human_elev) < self.MIN_ELEVATION_MECHANISM_CHARS:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_IV_SYMBIOTIC_DYAD,
                    severity="hard_veto",
                    message=(
                        f"human_elevation_mechanism is missing or underspecified "
                        f"({len(human_elev)} chars < {self.MIN_ELEVATION_MECHANISM_CHARS})."
                    ),
                    remediation=(
                        "Specify a concrete mechanism (>= 20 chars) describing how the bot "
                        "expands human judgment, field mastery, or cognitive headroom."
                    ),
                )
            )

        if len(agent_elev) < self.MIN_ELEVATION_MECHANISM_CHARS:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_IV_SYMBIOTIC_DYAD,
                    severity="hard_veto",
                    message=(
                        f"agent_elevation_mechanism is missing or underspecified "
                        f"({len(agent_elev)} chars < {self.MIN_ELEVATION_MECHANISM_CHARS})."
                    ),
                    remediation=(
                        "Specify a concrete mechanism (>= 20 chars) describing how human "
                        "priors, domain critiques, and post-mortems calibrate the agent."
                    ),
                )
            )

        if manifest.requires_blind_human_prior is not True:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_IV_SYMBIOTIC_DYAD,
                    severity="warning",
                    message=(
                        "Bot operates without mandatory blind human prior commitment, "
                        "increasing anchoring risk."
                    ),
                    remediation=(
                        "Enable requires_blind_human_prior=True for all capital-committing "
                        "or underwriting workflows."
                    ),
                )
            )

        # Canon VI: Epistemic Honesty & Falsifiability
        valid_triggers = tuple(
            t.strip() for t in manifest.falsification_triggers if t and t.strip()
        )
        if len(valid_triggers) < self.MIN_FALSIFICATION_TRIGGERS:
            violations.append(
                CanonViolation(
                    canon=CanonId.CANON_VI_EPISTEMIC_HONESTY,
                    severity="hard_veto",
                    message=(
                        f"Bot manifest defines {len(valid_triggers)} falsification trigger(s); "
                        f"Canon VI requires at least {self.MIN_FALSIFICATION_TRIGGERS}."
                    ),
                    remediation=(
                        "Specify at least two measurable, pre-committed falsification "
                        "triggers that automatically suspend or revise bot hypotheses."
                    ),
                )
            )

        status = self._resolve_status(violations)
        violated_canons = {v.canon for v in violations}
        passed_canons = tuple(c for c in evaluated_canons if c not in violated_canons)
        score = self._score_bot_manifest(manifest, violations, org_report)

        return DogmaAuditReport(
            subject_id=manifest.bot_id,
            status=status,
            passed_canons=passed_canons,
            violations=tuple(violations),
            sustainability_score=score,
        )

    def compute_safe_kelly_allocation(
        self,
        *,
        win_probability: float,
        payoff_multiple: float,
        fragility_index: float,
        stage: LifecycleStage,
        telemetry: OrgHealthTelemetry,
    ) -> float:
        """Compute quarter-Kelly, fragility-dampened, stage-capped NAV fraction."""
        p = _ensure_finite("win_probability", win_probability)
        multiple = _ensure_finite("payoff_multiple", payoff_multiple)
        fragility = _ensure_finite("fragility_index", fragility_index)

        if not (0.0 <= p <= 1.0):
            raise ValueError(f"win_probability must be in [0.0, 1.0], got {win_probability}")
        if multiple < 0.0:
            raise ValueError(f"payoff_multiple must be >= 0.0, got {payoff_multiple}")
        if stage not in STAGE_NAV_CAPS:
            raise ValueError(f"Unsupported LifecycleStage: {stage!r}")

        if self.audit_org_sustainability(telemetry).status == VerdictStatus.VETOED:
            return 0.0

        b = max(multiple - 1.0, 0.0)
        if b <= 0.0:
            return 0.0

        kelly_fraction = p - (1.0 - p) / b
        if kelly_fraction <= 0.0:
            return 0.0

        clamped_fragility = _clamp(fragility, 0.0, 1.0)
        safe_fraction = (
            kelly_fraction
            * self.KELLY_SAFETY_MULTIPLIER
            * (1.0 - clamped_fragility)
        )
        return min(safe_fraction, STAGE_NAV_CAPS[stage])

    @staticmethod
    def _resolve_status(violations: list[CanonViolation]) -> VerdictStatus:
        if any(v.severity == "hard_veto" for v in violations):
            return VerdictStatus.VETOED
        if violations:
            return VerdictStatus.CONDITIONAL
        return VerdictStatus.APPROVED

    def _score_org_telemetry(
        self,
        telemetry: OrgHealthTelemetry,
        violations: list[CanonViolation],
    ) -> float:
        runway = telemetry.reserve_runway_months
        runway_ratio = 1.0 if math.isinf(runway) else _clamp(runway / 48.0, 0.0, 1.0)
        runway_pts = runway_ratio * 30.0

        drawdown_pts = (
            _clamp(1.0 - max(telemetry.trailing_drawdown_pct, 0.0) / 0.10, 0.0, 1.0)
            * 20.0
        )
        cognitive_pts = (
            _clamp((1.0 - telemetry.human_cognitive_load_index) / 0.60, 0.0, 1.0)
            * 15.0
        )
        mastery_pts = _clamp(telemetry.human_mastery_growth_score, 0.0, 1.0) * 10.0
        drift_pts = (
            _clamp(1.0 - telemetry.agent_drift_error_budget_used / 0.30, 0.0, 1.0)
            * 12.5
        )
        brier_pts = (
            _clamp(1.0 - telemetry.agent_brier_calibration / 0.30, 0.0, 1.0) * 12.5
        )

        raw = runway_pts + drawdown_pts + cognitive_pts + mastery_pts + drift_pts + brier_pts
        hard_veto_count = sum(1 for v in violations if v.severity == "hard_veto")
        warning_count = sum(1 for v in violations if v.severity == "warning")
        penalized = raw - (20.0 * hard_veto_count) - (5.0 * warning_count)
        return round(_clamp(penalized, 0.0, 100.0), 2)

    def _score_bot_manifest(
        self,
        manifest: BotManifest,
        violations: list[CanonViolation],
        org_report: DogmaAuditReport | None,
    ) -> float:
        extraction_margin = _clamp(
            1.0 - max(manifest.max_extraction_ratio, 0.0) / self.MAX_EXTRACTION_RATIO,
            0.0,
            1.0,
        )
        breaker_discipline = (
            _clamp(
                1.0
                - manifest.max_drawdown_circuit_breaker_pct
                / self.MAX_DRAWDOWN_CIRCUIT_BREAKER,
                0.0,
                1.0,
            )
            if manifest.max_drawdown_circuit_breaker_pct > 0.0
            else 0.0
        )
        valid_triggers = sum(
            1 for t in manifest.falsification_triggers if t and t.strip()
        )
        falsifiability_pts = _clamp(valid_triggers / 4.0, 0.0, 1.0) * 20.0
        blind_prior_pts = 15.0 if manifest.requires_blind_human_prior else 5.0
        spread_pts = 20.0 if manifest.prohibits_predatory_spread_widening else 0.0

        manifest_score = (
            25.0 * (0.5 + 0.5 * extraction_margin)
            + 20.0 * (0.5 + 0.5 * breaker_discipline)
            + falsifiability_pts
            + blind_prior_pts
            + spread_pts
        )

        base = (
            0.60 * manifest_score + 0.40 * org_report.sustainability_score
            if org_report is not None
            else manifest_score
        )
        hard_veto_count = sum(1 for v in violations if v.severity == "hard_veto")
        warning_count = sum(1 for v in violations if v.severity == "warning")
        penalized = base - (25.0 * hard_veto_count) - (8.0 * warning_count)
        return round(_clamp(penalized, 0.0, 100.0), 2)
