"""Asymmetric Niche Discovery & Neglect-Alpha Screening Engine.

Evaluates micro-markets under Canon II (Asymmetric Niche) and Canon III
(Cultivation over Extraction), computing the Niche Asymmetry & Cultivatability
Score (NACS), safe Kelly stage sizing, and human field-scouting agendas.
"""

from __future__ import annotations

from collections.abc import Sequence
import math

from perennial.dogma.constitution import DogmaConstitution
from perennial.frameworks.sustainability import SustainabilityEngine
from perennial.models import (
    LifecycleStage,
    NicheCandidate,
    NicheScorecard,
    OrgHealthTelemetry,
    VerdictStatus,
)


def _clamp(value: float, lower: float, upper: float) -> float:
    """Bound ``value`` deterministically within ``[lower, upper]``."""
    return min(max(value, lower), upper)


class NicheDiscoveryEngine:
    """Frontier micro-market discovery, dogma veto screening, and NACS ranking."""

    MAX_EXTRACTION_RATIO: float = 0.30
    MAX_CROWDING_INDEX: float = 0.80
    MIN_TEN_YEAR_MULTIPLE: float = 3.0
    MAX_MICRO_TAM_MUSD: float = 1000.0
    APPROVAL_NACS_THRESHOLD: float = 65.0
    GERMINATION_NACS_THRESHOLD: float = 75.0

    def __init__(self, constitution: DogmaConstitution | None = None) -> None:
        self.constitution: DogmaConstitution = (
            constitution if constitution is not None else DogmaConstitution()
        )
        self._sustainability = SustainabilityEngine(self.constitution)

    def evaluate_niche(
        self,
        candidate: NicheCandidate,
        telemetry: OrgHealthTelemetry | None = None,
    ) -> NicheScorecard:
        """Screen and score a candidate micro-market into a ``NicheScorecard``."""
        if not isinstance(candidate, NicheCandidate):
            raise TypeError(
                f"candidate must be NicheCandidate, got {type(candidate).__name__}"
            )
        if telemetry is not None and not isinstance(telemetry, OrgHealthTelemetry):
            raise TypeError(
                f"telemetry must be OrgHealthTelemetry or None, got {type(telemetry).__name__}"
            )

        veto_reasons: list[str] = []

        # Canon III Hard Vetoes
        if candidate.estimated_extraction_ratio > self.constitution.MAX_EXTRACTION_RATIO:
            veto_reasons.append(
                f"Canon III Veto: estimated_extraction_ratio "
                f"({candidate.estimated_extraction_ratio:.2%}) exceeds "
                f"{self.constitution.MAX_EXTRACTION_RATIO:.0%} non-predatory ceiling."
            )
        if candidate.positive_externality_score <= 0.0:
            veto_reasons.append(
                f"Canon III Veto: positive_externality_score "
                f"({candidate.positive_externality_score:.2f}) must be strictly positive."
            )

        # Canon II Hard Vetoes
        if candidate.incumbent_crowding_index > self.MAX_CROWDING_INDEX:
            veto_reasons.append(
                f"Canon II Veto: incumbent_crowding_index "
                f"({candidate.incumbent_crowding_index:.2f}) exceeds "
                f"{self.MAX_CROWDING_INDEX:.2f} consensus crowding ceiling."
            )
        if candidate.ten_year_upside_multiple < self.MIN_TEN_YEAR_MULTIPLE:
            veto_reasons.append(
                f"Canon II Veto: ten_year_upside_multiple "
                f"({candidate.ten_year_upside_multiple:.2f}x) is below "
                f"{self.MIN_TEN_YEAR_MULTIPLE:.1f}x structural asymmetry floor."
            )
        if candidate.current_tam_musd > self.MAX_MICRO_TAM_MUSD:
            veto_reasons.append(
                f"Canon II Veto: current_tam_musd (${candidate.current_tam_musd:,.1f}M) "
                f"exceeds ${self.MAX_MICRO_TAM_MUSD:,.0f}M frontier micro-market cap."
            )
        elif candidate.current_tam_musd <= 0.0:
            veto_reasons.append(
                f"Canon II Veto: current_tam_musd (${candidate.current_tam_musd:,.1f}M) "
                f"must be positive."
            )

        asymmetry = self._score_asymmetry(candidate)
        cultivatability = self._score_cultivatability(candidate)
        resilience_potential = self._score_resilience_potential(candidate)

        nacs_score = round(
            _clamp(
                0.40 * asymmetry
                + 0.35 * cultivatability
                + 0.25 * resilience_potential,
                0.0,
                100.0,
            ),
            2,
        )

        if veto_reasons:
            status = VerdictStatus.VETOED
        elif nacs_score >= self.APPROVAL_NACS_THRESHOLD:
            status = VerdictStatus.APPROVED
        else:
            status = VerdictStatus.CONDITIONAL

        if (
            status == VerdictStatus.APPROVED
            and nacs_score >= self.GERMINATION_NACS_THRESHOLD
            and candidate.counterparty_fragility_index <= 0.45
            and len(candidate.signal_sources) >= 2
        ):
            recommended_stage = LifecycleStage.GERMINATION
        else:
            recommended_stage = LifecycleStage.SPORE

        effective_telemetry = (
            telemetry
            if telemetry is not None
            else self._sustainability.default_healthy_telemetry()
        )

        if status == VerdictStatus.VETOED:
            max_position_pct_nav = 0.0
        else:
            win_prob = _clamp(
                0.25
                + 0.45 * (nacs_score / 100.0)
                + 0.10 * _clamp(candidate.coordination_unlockability, 0.0, 1.0),
                0.05,
                0.85,
            )
            max_position_pct_nav = self.constitution.compute_safe_kelly_allocation(
                win_probability=win_prob,
                payoff_multiple=candidate.ten_year_upside_multiple,
                fragility_index=candidate.counterparty_fragility_index,
                stage=recommended_stage,
                telemetry=effective_telemetry,
            )

        scout_agenda = self._build_scout_agenda(candidate)

        return NicheScorecard(
            niche_id=candidate.niche_id,
            name=candidate.name,
            status=status,
            nacs_score=nacs_score,
            asymmetry_component=asymmetry,
            cultivatability_component=cultivatability,
            resilience_potential_component=resilience_potential,
            recommended_stage=recommended_stage,
            max_position_pct_nav=max_position_pct_nav,
            veto_reasons=tuple(veto_reasons),
            human_field_scout_agenda=scout_agenda,
        )

    def rank_niches(
        self,
        candidates: Sequence[NicheCandidate],
        telemetry: OrgHealthTelemetry | None = None,
    ) -> list[NicheScorecard]:
        """Evaluate and rank candidate niches by constitutional status and NACS."""
        status_priority = {
            VerdictStatus.APPROVED: 0,
            VerdictStatus.CONDITIONAL: 1,
            VerdictStatus.VETOED: 2,
        }
        scorecards = [self.evaluate_niche(c, telemetry=telemetry) for c in candidates]
        scorecards.sort(
            key=lambda s: (status_priority[s.status], -s.nacs_score, s.niche_id)
        )
        return scorecards

    def _score_asymmetry(self, candidate: NicheCandidate) -> float:
        multiple = max(candidate.ten_year_upside_multiple, 1.0)
        upside_pts = _clamp(math.log(multiple) / math.log(15.0), 0.0, 1.0) * 45.0
        uncrowded_pts = (
            1.0 - _clamp(candidate.incumbent_crowding_index, 0.0, 1.0)
        ) * 30.0

        tam = candidate.current_tam_musd
        if tam <= 0.0 or tam > self.MAX_MICRO_TAM_MUSD:
            tam_pts = 0.0
        elif tam <= 250.0:
            tam_pts = 25.0 - 5.0 * _clamp(abs(tam - 100.0) / 150.0, 0.0, 1.0)
        else:
            tam_pts = (
                20.0
                * (1.0 - _clamp((tam - 250.0) / (self.MAX_MICRO_TAM_MUSD - 250.0), 0.0, 1.0))
            )

        return round(_clamp(upside_pts + uncrowded_pts + tam_pts, 0.0, 100.0), 2)

    def _score_cultivatability(self, candidate: NicheCandidate) -> float:
        pain_pts = _clamp(candidate.unmet_pain_intensity, 0.0, 1.0) * 35.0
        unlock_pts = _clamp(candidate.coordination_unlockability, 0.0, 1.0) * 35.0
        non_extractive_pts = (
            _clamp(
                1.0
                - max(candidate.estimated_extraction_ratio, 0.0)
                / self.MAX_EXTRACTION_RATIO,
                0.0,
                1.0,
            )
            * 15.0
        )
        externality_pts = _clamp(candidate.positive_externality_score, 0.0, 1.0) * 15.0
        return round(
            _clamp(
                pain_pts + unlock_pts + non_extractive_pts + externality_pts,
                0.0,
                100.0,
            ),
            2,
        )

    @staticmethod
    def _score_resilience_potential(candidate: NicheCandidate) -> float:
        antifragility_pts = (
            1.0 - _clamp(candidate.counterparty_fragility_index, 0.0, 1.0)
        ) * 45.0
        externality_pts = _clamp(candidate.positive_externality_score, 0.0, 1.0) * 30.0
        signal_pts = _clamp(len(candidate.signal_sources) / 3.0, 0.0, 1.0) * 12.5
        bottleneck_pts = _clamp(len(candidate.key_bottlenecks) / 3.0, 0.0, 1.0) * 12.5
        return round(
            _clamp(
                antifragility_pts + externality_pts + signal_pts + bottleneck_pts,
                0.0,
                100.0,
            ),
            2,
        )

    @staticmethod
    def _build_scout_agenda(candidate: NicheCandidate) -> tuple[str, ...]:
        cleaned = [b.strip() for b in candidate.key_bottlenecks if b and b.strip()]
        if not cleaned:
            return (
                f"Conduct ethnographic counterparty discovery interviews across "
                f"{candidate.name} ({candidate.sector}) to map primary bottlenecks.",
            )
        return tuple(
            f"Field-verify bottleneck unlock in {candidate.name}: {bottleneck}"
            for bottleneck in cleaned
        )
