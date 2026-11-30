"""Polycentric Ecosystem Cultivator Bot (Canon III, IV & V).

Paired with a human ``Venture Architect & Standards Diplomat`` in
``GuildCell.MARKET_NURSERY``, this bot diagnoses supply-network concentration
(HHI), single points of failure (SPOFs), N-1 survivability, and open-standard
adoption, separating technical graph-cultivation automations from high-context
human coalition diplomacy.
"""

from __future__ import annotations

from collections.abc import Sequence

from perennial.bots.base import DogmaCompliantBot
from perennial.dogma import DogmaConstitution
from perennial.frameworks import IndustryCultivationEngine
from perennial.ledger import EpistemicLedger
from perennial.models import (
    STAGE_NAV_CAPS,
    BotManifest,
    BotRole,
    EcosystemNode,
    GuildCell,
    IndustryResilienceReport,
    LifecycleStage,
    OrgHealthTelemetry,
    SupplyChainEdge,
)


class EcosystemCultivatorBot(DogmaCompliantBot):
    """Diagnoses ecosystem fragility and orchestrates polycentric cultivation."""

    def __init__(
        self,
        *,
        manifest: BotManifest | None = None,
        constitution: DogmaConstitution | None = None,
        ledger: EpistemicLedger | None = None,
        cultivation_engine: IndustryCultivationEngine | None = None,
    ) -> None:
        super().__init__(manifest=manifest, constitution=constitution, ledger=ledger)
        self._cultivation: IndustryCultivationEngine = (
            cultivation_engine
            if cultivation_engine is not None
            else IndustryCultivationEngine()
        )

    @classmethod
    def default_manifest(cls) -> BotManifest:
        """Return the constitutional charter for ``EcosystemCultivatorBot``."""
        return BotManifest(
            bot_id="bot.ecosystem_cultivator.v1",
            name="Polycentric Ecosystem Cultivator",
            version="1.0.0",
            role=BotRole.ECOSYSTEM_CULTIVATOR,
            guild=GuildCell.MARKET_NURSERY,
            human_partner_role="Venture Architect & Standards Diplomat",
            human_elevation_mechanism=(
                "Quantifies supply-graph HHI concentration, N-1 single points of failure, "
                "and working-capital bottlenecks so human diplomats dedicate full attention "
                "to multi-stakeholder coalition governance and open-standard diplomacy."
            ),
            agent_elevation_mechanism=(
                "Incorporates coalition governance friction, regulatory constraints, and "
                "real-world open-standard interoperability outcomes reported by Venture "
                "Architects into graph resilience simulations."
            ),
            max_extraction_ratio=0.18,
            max_capital_allocation_pct=STAGE_NAV_CAPS[LifecycleStage.CANOPY],
            max_drawdown_circuit_breaker_pct=0.04,
            falsification_triggers=(
                "Ecosystem HHI concentration rises above 0.28 for two consecutive quarters despite cultivation capital.",
                "N-1 node removal survival score fails to improve within 12 months of Germination-to-Canopy seeding.",
                "Open-standard adoption stagnates below 50% due to proprietary fork capture by a seeded operator.",
            ),
            requires_blind_human_prior=True,
            prohibits_predatory_spread_widening=True,
        )

    def diagnose_and_cultivate(
        self,
        *,
        niche_id: str,
        current_stage: LifecycleStage,
        nodes: Sequence[EcosystemNode],
        edges: Sequence[SupplyChainEdge],
        telemetry: OrgHealthTelemetry | None = None,
    ) -> IndustryResilienceReport:
        """Verify charter, evaluate network resilience, and log cultivation diagnosis."""
        self.verify_constitutional_charter(telemetry)
        report = self._cultivation.assess_resilience(
            niche_id=niche_id,
            current_stage=current_stage,
            nodes=nodes,
            edges=edges,
        )

        if self.ledger is not None:
            self.ledger.record_event(
                "ecosystem_cultivation_diagnosis",
                niche_id,
                {
                    "bot_id": self.manifest.bot_id,
                    "current_stage": str(report.current_stage),
                    "recommended_next_stage": str(report.recommended_next_stage),
                    "ready_for_graduation": report.ready_for_graduation,
                    "hhi_concentration": report.hhi_concentration,
                    "single_points_of_failure": list(report.single_points_of_failure),
                    "n_minus_1_survival_score": report.n_minus_1_survival_score,
                    "open_standard_adoption_pct": report.open_standard_adoption_pct,
                    "resilience_index": report.resilience_index,
                },
            )

        return report
