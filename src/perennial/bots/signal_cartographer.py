"""Frontier Signal Cartographer Bot (Canon II, IV & VI).

Paired with a human ``Field Ethnographer & Domain Scout`` in
``GuildCell.FRONTIER_CARTOGRAPHY``, this bot scans candidate micro-markets for
asymmetric upside and cultivatability, prepares Socratic ethnographic field
agendas, and cryptographically locks an independent ``BlindPrior`` before
deliberating with its human counterpart.
"""

from __future__ import annotations

from collections.abc import Sequence

from perennial.bots.base import DogmaCompliantBot
from perennial.dogma import DogmaConstitution
from perennial.frameworks import NicheDiscoveryEngine
from perennial.ledger import EpistemicLedger
from perennial.models import (
    STAGE_NAV_CAPS,
    BlindPrior,
    BotManifest,
    BotRole,
    GuildCell,
    LifecycleStage,
    NicheCandidate,
    NicheScorecard,
    OrgHealthTelemetry,
    VerdictStatus,
)


def _normalize_unit_interval(value: float) -> float:
    """Normalize a 0..1 or 0..100 score onto [0.0, 1.0]."""
    scaled = value / 100.0 if value > 1.0 else value
    return max(0.0, min(1.0, scaled))


class SignalCartographerBot(DogmaCompliantBot):
    """Discovers overlooked structural niches and locks blind underwriting priors."""

    def __init__(
        self,
        *,
        manifest: BotManifest | None = None,
        constitution: DogmaConstitution | None = None,
        ledger: EpistemicLedger | None = None,
        discovery_engine: NicheDiscoveryEngine | None = None,
    ) -> None:
        super().__init__(manifest=manifest, constitution=constitution, ledger=ledger)
        self._discovery: NicheDiscoveryEngine = (
            discovery_engine if discovery_engine is not None else NicheDiscoveryEngine()
        )

    @classmethod
    def default_manifest(cls) -> BotManifest:
        """Return the constitutional charter for ``SignalCartographerBot``."""
        return BotManifest(
            bot_id="bot.signal_cartographer.v1",
            name="Frontier Signal Cartographer",
            version="1.0.0",
            role=BotRole.SIGNAL_CARTOGRAPHER,
            guild=GuildCell.FRONTIER_CARTOGRAPHY,
            human_partner_role="Field Ethnographer & Domain Scout",
            human_elevation_mechanism=(
                "Synthesizes fragmented patent, procurement, and standards telemetry "
                "into Socratic field-interview agendas and falsifiable bottleneck maps "
                "that sharpen human ethnographic discovery rather than issuing scores to rubber-stamp."
            ),
            agent_elevation_mechanism=(
                "Ingests disconfirming qualitative field ethnography, informal trust-network "
                "topologies, and Brier-scored post-mortems from domain scouts to recalibrate "
                "structural niche screening weights."
            ),
            max_extraction_ratio=0.15,
            max_capital_allocation_pct=STAGE_NAV_CAPS[LifecycleStage.SPORE],
            max_drawdown_circuit_breaker_pct=0.04,
            falsification_triggers=(
                "Rolling 12-month agent Brier calibration score degrades above 0.25 against field outcomes.",
                "More than 40% of top-ranked niches fail Stage 1 Spore ethnographic validation due to hidden incumbent lock-in.",
                "Prior divergence against paired Field Ethnographers collapses below 0.03 across five consecutive scans.",
            ),
            requires_blind_human_prior=True,
            prohibits_predatory_spread_widening=True,
        )

    def scan_and_prepare_dyad_briefs(
        self,
        candidates: Sequence[NicheCandidate],
        telemetry: OrgHealthTelemetry | None = None,
    ) -> list[NicheScorecard]:
        """Verify constitutional charter, rank candidate niches, and record scan summary."""
        self.verify_constitutional_charter(telemetry)
        ranked_scorecards = self._discovery.rank_niches(candidates, telemetry)

        if self.ledger is not None:
            approved = [
                s.niche_id for s in ranked_scorecards if s.status == VerdictStatus.APPROVED
            ]
            conditional = [
                s.niche_id
                for s in ranked_scorecards
                if s.status == VerdictStatus.CONDITIONAL
            ]
            vetoed = [
                s.niche_id for s in ranked_scorecards if s.status == VerdictStatus.VETOED
            ]
            self.ledger.record_event(
                "frontier_niche_scan",
                self.manifest.bot_id,
                {
                    "candidate_count": len(candidates),
                    "approved_count": len(approved),
                    "conditional_count": len(conditional),
                    "vetoed_count": len(vetoed),
                    "top_niche_id": ranked_scorecards[0].niche_id if ranked_scorecards else None,
                    "approved_niche_ids": approved,
                    "conditional_niche_ids": conditional,
                    "vetoed_niche_ids": vetoed,
                },
            )

        return ranked_scorecards

    def generate_agent_blind_prior(
        self,
        candidate: NicheCandidate,
        scorecard: NicheScorecard,
    ) -> BlindPrior:
        """Lock a deterministic SHA-256 ``BlindPrior`` before human scout reveal."""
        if candidate.niche_id != scorecard.niche_id:
            raise ValueError(
                f"Candidate niche_id {candidate.niche_id!r} does not match "
                f"scorecard niche_id {scorecard.niche_id!r}."
            )

        norm_nacs = _normalize_unit_interval(scorecard.nacs_score)
        norm_fragility = _normalize_unit_interval(candidate.counterparty_fragility_index)
        norm_crowding = _normalize_unit_interval(candidate.incumbent_crowding_index)
        norm_unlock = _normalize_unit_interval(candidate.coordination_unlockability)

        raw_prob = (
            0.18
            + 0.56 * norm_nacs
            + 0.14 * norm_unlock
            - 0.12 * norm_fragility
            - 0.06 * norm_crowding
        )
        if scorecard.status == VerdictStatus.VETOED:
            raw_prob = min(raw_prob, 0.22)
        elif scorecard.status == VerdictStatus.CONDITIONAL:
            raw_prob = min(raw_prob, 0.56)

        success_probability = round(max(0.05, min(0.92, raw_prob)), 4)

        signal_breadth = min(len(candidate.signal_sources), 5)
        raw_confidence = (
            0.48
            + 0.06 * signal_breadth
            + 0.10 * norm_unlock
            - 0.14 * norm_fragility
        )
        confidence = round(max(0.35, min(0.90, raw_confidence)), 4)

        primary_thesis = (
            f"Quantitative cartography rates {candidate.name} ({candidate.sector}) at "
            f"NACS={scorecard.nacs_score:.3f} ({scorecard.status.value}) with "
            f"{candidate.ten_year_upside_multiple:.1f}x 10-year structural upside, "
            f"coordination unlockability {candidate.coordination_unlockability:.2f}, "
            f"and recommended entry stage '{scorecard.recommended_stage.value}' "
            f"(<= {scorecard.max_position_pct_nav * 100.0:.2f}% NAV)."
        )

        risks: list[str] = [f"Bottleneck: {b}" for b in candidate.key_bottlenecks[:3]]
        for reason in scorecard.veto_reasons[:2]:
            risks.append(f"Constitutional constraint: {reason}")
        risks.append(
            f"Counterparty fragility index ({candidate.counterparty_fragility_index:.2f}) "
            f"and incumbent crowding ({candidate.incumbent_crowding_index:.2f})."
        )

        falsification_criteria: list[str] = []
        if candidate.key_bottlenecks:
            falsification_criteria.append(
                f"Stage 1 Spore probe fails to demonstrate a credible open-standard or "
                f"tooling unlock for primary bottleneck: '{candidate.key_bottlenecks[0]}'."
            )
        falsification_criteria.append(
            f"Field ethnography reveals effective ecosystem value extraction must exceed "
            f"0.25 (current estimate {candidate.estimated_extraction_ratio:.2f}) for unit viability."
        )
        if scorecard.human_field_scout_agenda:
            falsification_criteria.append(
                f"Independent scout disconfirms field thesis item: "
                f"'{scorecard.human_field_scout_agenda[0]}'."
            )
        else:
            falsification_criteria.append(
                "Fewer than three independent operators commit to non-exclusive interoperability within 180 days."
            )

        prior = BlindPrior.create(
            participant_id=self.manifest.bot_id,
            participant_type="agent",
            guild=self.manifest.guild,
            success_probability=success_probability,
            confidence=confidence,
            primary_thesis=primary_thesis,
            top_risks=tuple(risks),
            falsification_criteria=tuple(falsification_criteria),
        )

        if self.ledger is not None:
            self.ledger.record_event(
                "agent_blind_prior_locked",
                candidate.niche_id,
                {
                    "bot_id": self.manifest.bot_id,
                    "prior_hash": prior.prior_hash,
                    "success_probability": prior.success_probability,
                    "confidence": prior.confidence,
                    "scorecard_status": str(scorecard.status),
                },
            )

        return prior
