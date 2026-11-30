"""Polycentric Industry Cultivation & Ecosystem Resilience Engine.

Implements Canon V (Polycentric Resilience) by auditing value-network Herfindahl
concentration, single points of failure (SPOFs), N-1 contingency survival, open
interoperability standard adoption, and monotonic lifecycle graduation criteria.
"""

from __future__ import annotations

from collections.abc import Sequence

from perennial.models import (
    EcosystemNode,
    IndustryResilienceReport,
    LifecycleStage,
    SupplyChainEdge,
)


def _clamp(value: float, lower: float, upper: float) -> float:
    """Bound ``value`` deterministically within ``[lower, upper]``."""
    return min(max(value, lower), upper)


class IndustryCultivationEngine:
    """Structural resilience auditor and cultivation playbook synthesizer."""

    OLD_GROWTH_MAX_HHI: float = 0.25
    OLD_GROWTH_MIN_OPEN_STD_PCT: float = 0.70
    OLD_GROWTH_MIN_RESILIENCE_INDEX: float = 75.0
    CRITICAL_EDGE_SPOF_THRESHOLD: float = 0.80

    def assess_resilience(
        self,
        *,
        niche_id: str,
        current_stage: LifecycleStage,
        nodes: Sequence[EcosystemNode],
        edges: Sequence[SupplyChainEdge],
    ) -> IndustryResilienceReport:
        """Assess structural ecosystem resilience and lifecycle graduation readiness."""
        clean_niche_id = niche_id.strip()
        if not clean_niche_id:
            raise ValueError("niche_id must be a non-empty string.")
        if not isinstance(current_stage, LifecycleStage):
            raise TypeError(
                f"current_stage must be LifecycleStage, got {type(current_stage).__name__}"
            )
        if not nodes:
            raise ValueError("nodes must contain at least one EcosystemNode.")

        node_ids: set[str] = set()
        for node in nodes:
            if not isinstance(node, EcosystemNode):
                raise TypeError(
                    f"All nodes must be EcosystemNode, got {type(node).__name__}"
                )
            if node.revenue_share < 0.0:
                raise ValueError(
                    f"Node {node.node_id!r} has negative revenue_share: {node.revenue_share}"
                )
            if node.redundant_providers < 0:
                raise ValueError(
                    f"Node {node.node_id!r} has negative redundant_providers: {node.redundant_providers}"
                )
            if node.node_id in node_ids:
                raise ValueError(f"Duplicate node_id detected: {node.node_id!r}")
            node_ids.add(node.node_id)

        max_connected_criticality: dict[str, float] = {n.node_id: 0.0 for n in nodes}
        for edge in edges:
            if not isinstance(edge, SupplyChainEdge):
                raise TypeError(
                    f"All edges must be SupplyChainEdge, got {type(edge).__name__}"
                )
            if edge.source_id not in node_ids or edge.target_id not in node_ids:
                raise ValueError(
                    f"SupplyChainEdge ({edge.source_id!r} -> {edge.target_id!r}) "
                    f"references unknown node_id."
                )
            if not (0.0 <= edge.criticality <= 1.0):
                raise ValueError(
                    f"Edge criticality must be in [0.0, 1.0], got {edge.criticality}"
                )
            if edge.criticality > max_connected_criticality[edge.source_id]:
                max_connected_criticality[edge.source_id] = edge.criticality
            if edge.criticality > max_connected_criticality[edge.target_id]:
                max_connected_criticality[edge.target_id] = edge.criticality

        hhi_concentration = self._compute_hhi(nodes)
        spofs = self._identify_spofs(nodes, max_connected_criticality)
        open_std_pct = round(
            sum(1 for n in nodes if n.has_open_standard) / len(nodes),
            4,
        )
        n_minus_1_score = self._compute_n_minus_1_survival(
            nodes=nodes,
            max_connected_criticality=max_connected_criticality,
            spof_count=len(spofs),
        )
        wc_health = self._compute_working_capital_health(nodes)

        resilience_index = round(
            _clamp(
                100.0
                * (
                    0.35 * n_minus_1_score
                    + 0.30 * (1.0 - hhi_concentration)
                    + 0.20 * open_std_pct
                    + 0.15 * wc_health
                ),
                0.0,
                100.0,
            ),
            2,
        )

        ready, next_stage = self._evaluate_graduation(
            current_stage=current_stage,
            node_count=len(nodes),
            hhi_concentration=hhi_concentration,
            spof_count=len(spofs),
            open_std_pct=open_std_pct,
            resilience_index=resilience_index,
        )

        interventions, diplomacy_actions, automation_actions = (
            self._build_cultivation_playbook(
                niche_id=clean_niche_id,
                nodes=nodes,
                spofs=spofs,
                hhi_concentration=hhi_concentration,
                open_std_pct=open_std_pct,
                ready_for_graduation=ready,
                next_stage=next_stage,
            )
        )

        return IndustryResilienceReport(
            niche_id=clean_niche_id,
            current_stage=current_stage,
            recommended_next_stage=next_stage,
            ready_for_graduation=ready,
            hhi_concentration=round(hhi_concentration, 4),
            single_points_of_failure=spofs,
            n_minus_1_survival_score=n_minus_1_score,
            open_standard_adoption_pct=open_std_pct,
            resilience_index=resilience_index,
            cultivation_interventions=interventions,
            human_diplomacy_actions=diplomacy_actions,
            agent_automation_actions=automation_actions,
        )

    @staticmethod
    def _compute_hhi(nodes: Sequence[EcosystemNode]) -> float:
        total_rev = sum(n.revenue_share for n in nodes)
        if total_rev <= 0.0:
            equal_share = 1.0 / len(nodes)
            return len(nodes) * (equal_share**2)
        return sum((n.revenue_share / total_rev) ** 2 for n in nodes)

    def _identify_spofs(
        self,
        nodes: Sequence[EcosystemNode],
        max_connected_criticality: dict[str, float],
    ) -> tuple[str, ...]:
        spofs: list[str] = []
        for node in nodes:
            max_crit = max_connected_criticality[node.node_id]
            if node.redundant_providers == 0 or (
                node.redundant_providers == 1
                and max_crit >= self.CRITICAL_EDGE_SPOF_THRESHOLD
            ):
                spofs.append(node.node_id)
        return tuple(spofs)

    def _compute_n_minus_1_survival(
        self,
        *,
        nodes: Sequence[EcosystemNode],
        max_connected_criticality: dict[str, float],
        spof_count: int,
    ) -> float:
        weighted_sum = 0.0
        total_weight = 0.0
        for node in nodes:
            crit = max_connected_criticality[node.node_id]
            weight = 1.0 + crit
            if node.redundant_providers == 0:
                node_survival = max(0.0, 1.0 - max(crit, 0.70))
            elif node.redundant_providers == 1:
                node_survival = (
                    0.55 if crit >= self.CRITICAL_EDGE_SPOF_THRESHOLD else 0.80
                )
            elif node.redundant_providers == 2:
                node_survival = 0.92
            else:
                node_survival = min(1.0, 0.95 + 0.02 * (node.redundant_providers - 3))
            weighted_sum += weight * node_survival
            total_weight += weight

        base_survival = weighted_sum / total_weight if total_weight > 0.0 else 0.0
        spof_penalty_factor = max(0.0, 1.0 - 0.15 * spof_count)
        return round(_clamp(base_survival * spof_penalty_factor, 0.0, 1.0), 4)

    @staticmethod
    def _compute_working_capital_health(nodes: Sequence[EcosystemNode]) -> float:
        avg_wc_days = sum(max(n.working_capital_days, 0.0) for n in nodes) / len(nodes)
        return _clamp(1.0 - max(0.0, avg_wc_days - 30.0) / 90.0, 0.0, 1.0)

    def _evaluate_graduation(
        self,
        *,
        current_stage: LifecycleStage,
        node_count: int,
        hhi_concentration: float,
        spof_count: int,
        open_std_pct: float,
        resilience_index: float,
    ) -> tuple[bool, LifecycleStage]:
        if current_stage == LifecycleStage.SPORE:
            ready = (
                node_count >= 2
                and hhi_concentration < 0.70
                and resilience_index >= 35.0
            )
            return (
                ready,
                LifecycleStage.GERMINATION if ready else LifecycleStage.SPORE,
            )

        if current_stage == LifecycleStage.GERMINATION:
            ready = (
                node_count >= 3
                and spof_count <= 1
                and hhi_concentration < 0.40
                and open_std_pct >= 0.40
                and resilience_index >= 55.0
            )
            return (
                ready,
                LifecycleStage.CANOPY if ready else LifecycleStage.GERMINATION,
            )

        if current_stage == LifecycleStage.CANOPY:
            ready = (
                hhi_concentration < self.OLD_GROWTH_MAX_HHI
                and spof_count == 0
                and open_std_pct >= self.OLD_GROWTH_MIN_OPEN_STD_PCT
                and resilience_index >= self.OLD_GROWTH_MIN_RESILIENCE_INDEX
            )
            return (
                ready,
                LifecycleStage.OLD_GROWTH if ready else LifecycleStage.CANOPY,
            )

        return (False, LifecycleStage.OLD_GROWTH)

    def _build_cultivation_playbook(
        self,
        *,
        niche_id: str,
        nodes: Sequence[EcosystemNode],
        spofs: tuple[str, ...],
        hhi_concentration: float,
        open_std_pct: float,
        ready_for_graduation: bool,
        next_stage: LifecycleStage,
    ) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
        interventions: list[str] = []
        diplomacy: list[str] = []
        automation: list[str] = []

        node_by_id = {n.node_id: n for n in nodes}
        if spofs:
            spof_names = ", ".join(f"{sid} ({node_by_id[sid].role})" for sid in spofs)
            interventions.append(
                f"Seed second-source provider capacity to eliminate SPOF nodes: {spof_names}."
            )
            diplomacy.append(
                f"Negotiate mutual standby & multi-homing agreements across {spof_names}."
            )

        if hhi_concentration >= self.OLD_GROWTH_MAX_HHI:
            interventions.append(
                f"Deconcentrate revenue topology (HHI={hhi_concentration:.2f} >= 0.25) "
                f"by incubating independent regional operators and buyer cooperatives."
            )
            diplomacy.append(
                "Structure neutral clearing-commons governance charter preventing "
                "dominant-node tollbooth capture."
            )

        closed_nodes = [n.name for n in nodes if not n.has_open_standard]
        if open_std_pct < self.OLD_GROWTH_MIN_OPEN_STD_PCT and closed_nodes:
            interventions.append(
                f"Publish royalty-free interoperability schema for closed nodes: "
                f"{', '.join(closed_nodes[:3])}."
            )
            automation.append(
                f"Deploy open-spec conformance test harness and reference SDK for "
                f"{niche_id} participants."
            )

        slow_wc_nodes = [n for n in nodes if n.working_capital_days > 45.0]
        if slow_wc_nodes:
            interventions.append(
                f"Provide receivables clearing liquidity facility to compress "
                f">45d working-capital cycles at {slow_wc_nodes[0].name}."
            )
            automation.append(
                "Automate milestone-verified settlement telemetry to shorten "
                "counterparty working-capital turn times."
            )

        if not interventions:
            interventions.append(
                f"Maintain polycentric commons stewardship in {niche_id}"
                + (
                    f" and execute graduation to {next_stage.value}."
                    if ready_for_graduation
                    else "."
                )
            )
        if not diplomacy:
            diplomacy.append(
                f"Convene quarterly multi-stakeholder {niche_id} standards & "
                f"anti-fragility council."
            )
        if not automation:
            automation.append(
                f"Continuously monitor real-time HHI, N-1 contingency survival, "
                f"and settlement latency across {niche_id}."
            )

        return (tuple(interventions), tuple(diplomacy), tuple(automation))
