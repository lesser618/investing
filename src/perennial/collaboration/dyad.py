"""Symbiotic Human-Agent Dyadic Deliberation & Bilateral Elevation Engine.

Enforces Canon IV (Symbiotic Dyad) and Canon VI (Epistemic Honesty) by verifying
cryptographic blind-prior commitments before reveal, flagging sycophancy or
anchoring collapse, pooling calibrated beliefs, and generating mutual elevation
tasks for both the human guild partner and the agent system.
"""

from __future__ import annotations

import math

from perennial.models import BlindPrior, DyadicDeliberation, OrgHealthTelemetry


def _clamp(value: float, lower: float, upper: float) -> float:
    """Bound ``value`` deterministically within ``[lower, upper]``."""
    return min(max(value, lower), upper)


class DyadicEngine:
    """Anti-anchoring dual-key underwriting and bilateral elevation engine."""

    MIN_HEALTHY_DIVERGENCE: float = 0.03
    HIGH_DIVERGENCE_ESCALATION: float = 0.25
    SYCOPHANCY_STRICT_THRESHOLD: float = 0.015
    MIN_APPROVAL_PROBABILITY: float = 0.55
    MAX_COGNITIVE_LOAD: float = 0.75
    MAX_DRIFT_BUDGET: float = 0.20

    def deliberate(
        self,
        *,
        proposal_id: str,
        niche_id: str,
        human_prior: BlindPrior,
        agent_prior: BlindPrior,
        telemetry: OrgHealthTelemetry | None = None,
    ) -> DyadicDeliberation:
        """Synthesize verified blind priors into a dual-key underwriting ruling."""
        clean_proposal_id = proposal_id.strip()
        clean_niche_id = niche_id.strip()
        if not clean_proposal_id:
            raise ValueError("proposal_id must be a non-empty string.")
        if not clean_niche_id:
            raise ValueError("niche_id must be a non-empty string.")
        if not isinstance(human_prior, BlindPrior):
            raise TypeError(
                f"human_prior must be BlindPrior, got {type(human_prior).__name__}"
            )
        if not isinstance(agent_prior, BlindPrior):
            raise TypeError(
                f"agent_prior must be BlindPrior, got {type(agent_prior).__name__}"
            )
        if telemetry is not None and not isinstance(telemetry, OrgHealthTelemetry):
            raise TypeError(
                f"telemetry must be OrgHealthTelemetry or None, got {type(telemetry).__name__}"
            )

        if human_prior.participant_type != "human":
            raise ValueError(
                f"human_prior.participant_type must be 'human', got {human_prior.participant_type!r}"
            )
        if agent_prior.participant_type != "agent":
            raise ValueError(
                f"agent_prior.participant_type must be 'agent', got {agent_prior.participant_type!r}"
            )

        self._verify_commitment(human_prior, label="human_prior")
        self._verify_commitment(agent_prior, label="agent_prior")

        prior_divergence = abs(
            human_prior.success_probability - agent_prior.success_probability
        )

        human_risk_norm = {r.strip().lower() for r in human_prior.top_risks if r.strip()}
        agent_risk_norm = {r.strip().lower() for r in agent_prior.top_risks if r.strip()}
        identical_risks = (
            set(human_prior.top_risks) == set(agent_prior.top_risks)
            or human_risk_norm == agent_risk_norm
        )

        sycophancy_warning = (prior_divergence < self.SYCOPHANCY_STRICT_THRESHOLD) or (
            prior_divergence < self.MIN_HEALTHY_DIVERGENCE and identical_risks
        )

        synthesized_probability = self._pool_probabilities(human_prior, agent_prior)
        epistemic_diversity_bonus = self._compute_diversity_bonus(
            human_prior=human_prior,
            agent_prior=agent_prior,
        )

        human_tasks = self._build_human_elevation_tasks(
            niche_id=clean_niche_id,
            human_prior=human_prior,
            agent_prior=agent_prior,
            prior_divergence=prior_divergence,
            sycophancy_warning=sycophancy_warning,
            telemetry=telemetry,
        )
        agent_tasks = self._build_agent_calibration_tasks(
            niche_id=clean_niche_id,
            human_prior=human_prior,
            agent_prior=agent_prior,
            prior_divergence=prior_divergence,
            sycophancy_warning=sycophancy_warning,
            telemetry=telemetry,
        )

        bilateral_elevation_score = self._compute_elevation_score(
            human_prior=human_prior,
            agent_prior=agent_prior,
            prior_divergence=prior_divergence,
            sycophancy_warning=sycophancy_warning,
            diversity_bonus=epistemic_diversity_bonus,
            telemetry=telemetry,
        )

        telemetry_ok = telemetry is None or (
            telemetry.human_cognitive_load_index <= self.MAX_COGNITIVE_LOAD
            and telemetry.agent_drift_error_budget_used <= self.MAX_DRIFT_BUDGET
        )
        dual_key_approved = (
            synthesized_probability >= self.MIN_APPROVAL_PROBABILITY
            and not sycophancy_warning
            and prior_divergence <= self.HIGH_DIVERGENCE_ESCALATION
            and telemetry_ok
        )

        rationale = self._build_rationale(
            dual_key_approved=dual_key_approved,
            synthesized_probability=synthesized_probability,
            prior_divergence=prior_divergence,
            sycophancy_warning=sycophancy_warning,
            diversity_bonus=epistemic_diversity_bonus,
            telemetry=telemetry,
        )

        return DyadicDeliberation(
            proposal_id=clean_proposal_id,
            niche_id=clean_niche_id,
            human_prior=human_prior,
            agent_prior=agent_prior,
            prior_divergence=round(prior_divergence, 6),
            sycophancy_warning=sycophancy_warning,
            synthesized_probability=round(synthesized_probability, 6),
            epistemic_diversity_bonus=round(epistemic_diversity_bonus, 6),
            human_elevation_tasks=human_tasks,
            agent_calibration_tasks=agent_tasks,
            bilateral_elevation_score=bilateral_elevation_score,
            dual_key_approved=dual_key_approved,
            rationale=rationale,
        )

    @staticmethod
    def _verify_commitment(prior: BlindPrior, *, label: str) -> None:
        recomputed = BlindPrior.create(
            participant_id=prior.participant_id,
            participant_type=prior.participant_type,
            guild=prior.guild,
            success_probability=prior.success_probability,
            confidence=prior.confidence,
            primary_thesis=prior.primary_thesis,
            top_risks=prior.top_risks,
            falsification_criteria=prior.falsification_criteria,
        )
        if recomputed.prior_hash != prior.prior_hash:
            raise ValueError(
                f"Tamper mismatch on {label}: committed prior_hash "
                f"{prior.prior_hash!r} != recomputed {recomputed.prior_hash!r}."
            )

    @staticmethod
    def _pool_probabilities(human_prior: BlindPrior, agent_prior: BlindPrior) -> float:
        p_h = human_prior.success_probability
        p_a = agent_prior.success_probability
        if abs(p_h - p_a) < 1e-12:
            return p_h

        total_conf = human_prior.confidence + agent_prior.confidence
        if total_conf > 0.0:
            w_h = human_prior.confidence / total_conf
            w_a = agent_prior.confidence / total_conf
        else:
            w_h = 0.5
            w_a = 0.5

        if p_h in (0.0, 1.0) or p_a in (0.0, 1.0):
            return w_h * p_h + w_a * p_a

        eps = 1e-6
        p_h_safe = _clamp(p_h, eps, 1.0 - eps)
        p_a_safe = _clamp(p_a, eps, 1.0 - eps)
        logit = w_h * math.log(p_h_safe / (1.0 - p_h_safe)) + w_a * math.log(
            p_a_safe / (1.0 - p_a_safe)
        )
        pooled = 1.0 / (1.0 + math.exp(-logit))
        return _clamp(pooled, min(p_h, p_a), max(p_h, p_a))

    @staticmethod
    def _compute_diversity_bonus(
        *,
        human_prior: BlindPrior,
        agent_prior: BlindPrior,
    ) -> float:
        h_risks = {r.strip().lower() for r in human_prior.top_risks if r.strip()}
        a_risks = {r.strip().lower() for r in agent_prior.top_risks if r.strip()}
        risk_union = h_risks | a_risks
        risk_complementarity = (
            1.0 - (len(h_risks & a_risks) / len(risk_union)) if risk_union else 0.0
        )

        h_fals = {
            f.strip().lower() for f in human_prior.falsification_criteria if f.strip()
        }
        a_fals = {
            f.strip().lower() for f in agent_prior.falsification_criteria if f.strip()
        }
        fals_union = h_fals | a_fals
        fals_complementarity = (
            1.0 - (len(h_fals & a_fals) / len(fals_union)) if fals_union else 0.0
        )

        return 0.05 * (0.60 * risk_complementarity + 0.40 * fals_complementarity)

    def _build_human_elevation_tasks(
        self,
        *,
        niche_id: str,
        human_prior: BlindPrior,
        agent_prior: BlindPrior,
        prior_divergence: float,
        sycophancy_warning: bool,
        telemetry: OrgHealthTelemetry | None,
    ) -> tuple[str, ...]:
        tasks: list[str] = []
        human_risk_lower = {r.strip().lower() for r in human_prior.top_risks}
        agent_unique_risks = [
            r for r in agent_prior.top_risks if r.strip().lower() not in human_risk_lower
        ]

        if agent_unique_risks:
            tasks.append(
                f"Conduct primary counterparty field checks in {niche_id} on "
                f"agent-surfaced structural risk: '{agent_unique_risks[0]}'."
            )
        else:
            tasks.append(
                f"Probe non-consensus second-order failure modes in {niche_id} "
                f"beyond shared risk priors."
            )

        tasks.append(
            f"Stress-test quantitative falsification tripwire: "
            f"'{agent_prior.falsification_criteria[0]}'."
        )

        if sycophancy_warning:
            tasks.append(
                "Execute an independent red-team pre-mortem before re-committing "
                "blind human prior to eliminate anchoring convergence."
            )
        if prior_divergence > self.HIGH_DIVERGENCE_ESCALATION:
            tasks.append(
                f"Convene Constitutional Council structured dissent review to "
                f"adjudicate {prior_divergence:.1%} human-agent probability gap."
            )
        if telemetry is not None and telemetry.human_cognitive_load_index > 0.65:
            tasks.append(
                "Delegate routine data ingestion and covenant tracking to guild "
                "automation to restore human cognitive headroom."
            )

        return tuple(tasks)

    def _build_agent_calibration_tasks(
        self,
        *,
        niche_id: str,
        human_prior: BlindPrior,
        agent_prior: BlindPrior,
        prior_divergence: float,
        sycophancy_warning: bool,
        telemetry: OrgHealthTelemetry | None,
    ) -> tuple[str, ...]:
        tasks: list[str] = []
        agent_risk_lower = {r.strip().lower() for r in agent_prior.top_risks}
        human_unique_risks = [
            r for r in human_prior.top_risks if r.strip().lower() not in agent_risk_lower
        ]

        if human_unique_risks:
            tasks.append(
                f"Encode human tacit field risk '{human_unique_risks[0]}' into "
                f"automated {niche_id} structural feature monitors."
            )
        else:
            tasks.append(
                f"Expand {niche_id} anomaly feature space to capture qualitative "
                f"counterparty trust signals."
            )

        tasks.append(
            f"Register automated Epistemic Ledger Brier tracking and alert on "
            f"human falsification trigger: '{human_prior.falsification_criteria[0]}'."
        )

        if sycophancy_warning:
            tasks.append(
                "Run adversarial counterfactual prior perturbation to purge "
                "sycophantic mimicry from agent underwriting pipeline."
            )
        if prior_divergence > self.HIGH_DIVERGENCE_ESCALATION:
            tasks.append(
                f"Generate SHAP/causal attribution breakdown explaining the "
                f"{prior_divergence:.1%} divergence from human field thesis."
            )
        if telemetry is not None and (
            telemetry.agent_drift_error_budget_used > 0.15
            or telemetry.agent_brier_calibration > 0.18
        ):
            tasks.append(
                "Execute out-of-sample Brier recalibration sweep across resolved "
                "micro-market cohorts before increasing autonomous weight."
            )

        return tuple(tasks)

    def _compute_elevation_score(
        self,
        *,
        human_prior: BlindPrior,
        agent_prior: BlindPrior,
        prior_divergence: float,
        sycophancy_warning: bool,
        diversity_bonus: float,
        telemetry: OrgHealthTelemetry | None,
    ) -> float:
        # 1. Healthy epistemic tension (0..30)
        if sycophancy_warning:
            tension_pts = 5.0
        elif self.MIN_HEALTHY_DIVERGENCE <= prior_divergence <= self.HIGH_DIVERGENCE_ESCALATION:
            tension_pts = 30.0
        elif prior_divergence < self.MIN_HEALTHY_DIVERGENCE:
            tension_pts = 18.0
        else:
            excess = prior_divergence - self.HIGH_DIVERGENCE_ESCALATION
            tension_pts = max(10.0, 25.0 - 30.0 * excess)

        # 2. Complementary risk & falsification coverage (0..30)
        diversity_pts = _clamp(diversity_bonus / 0.05, 0.0, 1.0) * 30.0

        # 3. Falsifiability & thesis rigor (0..20)
        total_fals = len(human_prior.falsification_criteria) + len(
            agent_prior.falsification_criteria
        )
        rigor_pts = _clamp(total_fals / 4.0, 0.0, 1.0) * 12.0
        thesis_pts = (
            8.0
            if len(human_prior.primary_thesis) >= 20
            and len(agent_prior.primary_thesis) >= 20
            else 4.0
        )

        # 4. Organizational dyadic health (0..20)
        if telemetry is None:
            org_pts = 16.0
        else:
            load_ok = _clamp(
                (1.0 - telemetry.human_cognitive_load_index) / 0.60, 0.0, 1.0
            )
            mastery_ok = _clamp(telemetry.human_mastery_growth_score, 0.0, 1.0)
            drift_ok = _clamp(
                1.0 - telemetry.agent_drift_error_budget_used / 0.30, 0.0, 1.0
            )
            org_pts = 20.0 * (0.40 * load_ok + 0.30 * mastery_ok + 0.30 * drift_ok)

        total = tension_pts + diversity_pts + rigor_pts + thesis_pts + org_pts
        return round(_clamp(total, 0.0, 100.0), 2)

    def _build_rationale(
        self,
        *,
        dual_key_approved: bool,
        synthesized_probability: float,
        prior_divergence: float,
        sycophancy_warning: bool,
        diversity_bonus: float,
        telemetry: OrgHealthTelemetry | None,
    ) -> str:
        blockers: list[str] = []
        if synthesized_probability < self.MIN_APPROVAL_PROBABILITY:
            blockers.append(
                f"synthesized probability {synthesized_probability:.1%} < "
                f"{self.MIN_APPROVAL_PROBABILITY:.0%} threshold"
            )
        if sycophancy_warning:
            blockers.append(
                f"sycophancy/anchoring warning triggered (divergence={prior_divergence:.2%})"
            )
        if prior_divergence > self.HIGH_DIVERGENCE_ESCALATION:
            blockers.append(
                f"prior divergence {prior_divergence:.1%} exceeds "
                f"{self.HIGH_DIVERGENCE_ESCALATION:.0%} escalation ceiling"
            )
        if telemetry is not None:
            if telemetry.human_cognitive_load_index > self.MAX_COGNITIVE_LOAD:
                blockers.append(
                    f"human cognitive load {telemetry.human_cognitive_load_index:.2f} > "
                    f"{self.MAX_COGNITIVE_LOAD:.2f}"
                )
            if telemetry.agent_drift_error_budget_used > self.MAX_DRIFT_BUDGET:
                blockers.append(
                    f"agent drift budget {telemetry.agent_drift_error_budget_used:.2f} > "
                    f"{self.MAX_DRIFT_BUDGET:.2f}"
                )

        if dual_key_approved:
            return (
                f"Dual-key APPROVED: calibrated synthesis={synthesized_probability:.1%}, "
                f"healthy divergence={prior_divergence:.1%}, "
                f"epistemic diversity bonus=+{diversity_bonus:.2%}."
            )
        return (
            f"Dual-key HELD: synthesis={synthesized_probability:.1%}; blocked by "
            + "; ".join(blockers)
            + "."
        )
