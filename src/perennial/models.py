"""Core domain models, constitutional enums, and immutable data contracts.

Every investment tool, analytical framework, human-agent guild workflow, and
autonomous/semi-autonomous bot in The Perennial Institution exchanges typed,
serializable packets defined in this module.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
import hashlib
import json
from typing import Any

PERENNIAL_VERSION: str = "2.1.0"


class LifecycleStage(StrEnum):
    """Four-stage monotonic cultivation path from niche signal to resilient industry."""

    SPORE = "spore"              # Stage 1: Signal recon & ethnographic probe (<= 0.5% NAV)
    GERMINATION = "germination"  # Stage 2: Asymmetric seeding & bottleneck unlock (<= 2.5% NAV)
    CANOPY = "canopy"            # Stage 3: Multi-node ecosystem cultivation & dampening (<= 6.0% NAV)
    OLD_GROWTH = "old_growth"    # Stage 4: Resilient industry stewardship & commons (<= 10.0% NAV)


STAGE_NAV_CAPS: dict[LifecycleStage, float] = {
    LifecycleStage.SPORE: 0.005,
    LifecycleStage.GERMINATION: 0.025,
    LifecycleStage.CANOPY: 0.060,
    LifecycleStage.OLD_GROWTH: 0.100,
}


class CanonId(StrEnum):
    """The Seven Immutable Canons of The Perennial Dogma."""

    CANON_I_SUSTAINABILITY_FLOOR = "CANON_I_SUSTAINABILITY_FLOOR"
    CANON_II_ASYMMETRIC_NICHE = "CANON_II_ASYMMETRIC_NICHE"
    CANON_III_CULTIVATION_OVER_EXTRACTION = "CANON_III_CULTIVATION_OVER_EXTRACTION"
    CANON_IV_SYMBIOTIC_DYAD = "CANON_IV_SYMBIOTIC_DYAD"
    CANON_V_POLYCENTRIC_RESILIENCE = "CANON_V_POLYCENTRIC_RESILIENCE"
    CANON_VI_EPISTEMIC_HONESTY = "CANON_VI_EPISTEMIC_HONESTY"
    CANON_VII_REGENERATIVE_SURPLUS = "CANON_VII_REGENERATIVE_SURPLUS"


class GuildCell(StrEnum):
    """Human-Agent symbiotic organizational cells across The Perennial Institution."""

    FRONTIER_CARTOGRAPHY = "frontier_cartography"
    EPISTEMIC_UNDERWRITING = "epistemic_underwriting"
    MARKET_NURSERY = "market_nursery"
    SUSTAINABILITY_SANCTUARY = "sustainability_sanctuary"
    TOOLSMITH_FOUNDRY = "toolsmith_foundry"
    CONSTITUTIONAL_COUNCIL = "constitutional_council"


class BotRole(StrEnum):
    """Canonical roles for Dogma-governed Perennial bots."""

    SIGNAL_CARTOGRAPHER = "signal_cartographer"
    ECOSYSTEM_CULTIVATOR = "ecosystem_cultivator"
    COUNTERCYCLICAL_STABILIZER = "countercyclical_stabilizer"
    SUSTAINABILITY_SENTINEL = "sustainability_sentinel"


class VerdictStatus(StrEnum):
    """Constitutional & underwriting evaluation status."""

    APPROVED = "approved"
    CONDITIONAL = "conditional"
    VETOED = "vetoed"


def _serializable_dict(obj: Any) -> dict[str, Any]:
    """Convert frozen dataclass instances into JSON-ready dictionaries."""
    return asdict(obj)


@dataclass(frozen=True, slots=True)
class OrgHealthTelemetry:
    """Real-time organizational sustainability telemetry (Canon I & Canon IV)."""

    nav_usd: float
    liquid_reserves_usd: float
    monthly_operating_burn_usd: float
    trailing_drawdown_pct: float
    human_cognitive_load_index: float
    human_mastery_growth_score: float
    agent_drift_error_budget_used: float
    agent_brier_calibration: float

    @property
    def reserve_runway_months(self) -> float:
        """Months of base institutional burn covered by unencumbered liquid reserves."""
        if self.monthly_operating_burn_usd <= 0:
            return float("inf")
        return self.liquid_reserves_usd / self.monthly_operating_burn_usd

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["reserve_runway_months"] = round(self.reserve_runway_months, 2)
        return data


@dataclass(frozen=True, slots=True)
class BotManifest:
    """Constitutional registration charter required before any bot may execute."""

    bot_id: str
    name: str
    version: str
    role: BotRole
    guild: GuildCell
    human_partner_role: str
    human_elevation_mechanism: str
    agent_elevation_mechanism: str
    max_extraction_ratio: float
    max_capital_allocation_pct: float
    max_drawdown_circuit_breaker_pct: float
    falsification_triggers: tuple[str, ...]
    requires_blind_human_prior: bool = True
    prohibits_predatory_spread_widening: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class CanonViolation:
    """Specific constitutional violation or warning raised by the Dogma Gatekeeper."""

    canon: CanonId
    severity: str  # "hard_veto" | "warning"
    message: str
    remediation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class DogmaAuditReport:
    """Constitutional compliance ruling emitted by the Dogma Gatekeeper."""

    subject_id: str
    status: VerdictStatus
    passed_canons: tuple[CanonId, ...]
    violations: tuple[CanonViolation, ...]
    sustainability_score: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class NicheCandidate:
    """Candidate micro-market evaluated for asymmetric upside and cultivatability."""

    niche_id: str
    name: str
    sector: str
    summary: str
    current_tam_musd: float
    ten_year_upside_multiple: float
    unmet_pain_intensity: float
    incumbent_crowding_index: float
    coordination_unlockability: float
    estimated_extraction_ratio: float
    positive_externality_score: float
    counterparty_fragility_index: float
    signal_sources: tuple[str, ...]
    key_bottlenecks: tuple[str, ...]

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> NicheCandidate:
        return cls(
            niche_id=str(raw["niche_id"]),
            name=str(raw["name"]),
            sector=str(raw["sector"]),
            summary=str(raw["summary"]),
            current_tam_musd=float(raw["current_tam_musd"]),
            ten_year_upside_multiple=float(raw["ten_year_upside_multiple"]),
            unmet_pain_intensity=float(raw["unmet_pain_intensity"]),
            incumbent_crowding_index=float(raw["incumbent_crowding_index"]),
            coordination_unlockability=float(raw["coordination_unlockability"]),
            estimated_extraction_ratio=float(raw["estimated_extraction_ratio"]),
            positive_externality_score=float(raw["positive_externality_score"]),
            counterparty_fragility_index=float(raw["counterparty_fragility_index"]),
            signal_sources=tuple(str(s) for s in raw.get("signal_sources", ())),
            key_bottlenecks=tuple(str(b) for b in raw.get("key_bottlenecks", ())),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class NicheScorecard:
    """Dogma-screened discovery evaluation for a candidate niche market."""

    niche_id: str
    name: str
    status: VerdictStatus
    nacs_score: float
    asymmetry_component: float
    cultivatability_component: float
    resilience_potential_component: float
    recommended_stage: LifecycleStage
    max_position_pct_nav: float
    veto_reasons: tuple[str, ...]
    human_field_scout_agenda: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class EcosystemNode:
    """Participant node in a cultivated niche's value/supply network."""

    node_id: str
    name: str
    role: str  # e.g., "supplier", "operator", "verifier", "clearing_commons", "buyer_coop"
    revenue_share: float
    working_capital_days: float
    has_open_standard: bool
    redundant_providers: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class SupplyChainEdge:
    """Directed dependency edge between two ecosystem nodes."""

    source_id: str
    target_id: str
    criticality: float  # 0.0 (optional) to 1.0 (hard operational dependency)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class IndustryResilienceReport:
    """Structural assessment of a niche's progression toward a resilient industry."""

    niche_id: str
    current_stage: LifecycleStage
    recommended_next_stage: LifecycleStage
    ready_for_graduation: bool
    hhi_concentration: float
    single_points_of_failure: tuple[str, ...]
    n_minus_1_survival_score: float
    open_standard_adoption_pct: float
    resilience_index: float
    cultivation_interventions: tuple[str, ...]
    human_diplomacy_actions: tuple[str, ...]
    agent_automation_actions: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class BlindPrior:
    """Pre-committed independent belief locked before peer reveal (Anti-Anchoring)."""

    participant_id: str
    participant_type: str  # "human" | "agent"
    guild: GuildCell
    success_probability: float
    confidence: float
    primary_thesis: str
    top_risks: tuple[str, ...]
    falsification_criteria: tuple[str, ...]
    prior_hash: str

    @classmethod
    def create(
        cls,
        *,
        participant_id: str,
        participant_type: str,
        guild: GuildCell,
        success_probability: float,
        confidence: float,
        primary_thesis: str,
        top_risks: tuple[str, ...] | list[str],
        falsification_criteria: tuple[str, ...] | list[str],
    ) -> BlindPrior:
        normalized_type = participant_type.strip().lower()
        if normalized_type not in ("human", "agent"):
            raise ValueError(f"participant_type must be 'human' or 'agent', got {participant_type!r}")
        if not (0.0 <= success_probability <= 1.0):
            raise ValueError(f"success_probability must be in [0.0, 1.0], got {success_probability}")
        if not (0.0 <= confidence <= 1.0):
            raise ValueError(f"confidence must be in [0.0, 1.0], got {confidence}")
        risks_tuple = tuple(str(r).strip() for r in top_risks if str(r).strip())
        fals_tuple = tuple(str(f).strip() for f in falsification_criteria if str(f).strip())
        if not fals_tuple:
            raise ValueError("Canon VI requires at least one explicit falsification criterion.")
        payload = json.dumps(
            {
                "participant_id": participant_id,
                "participant_type": normalized_type,
                "guild": str(guild),
                "success_probability": round(success_probability, 6),
                "confidence": round(confidence, 6),
                "primary_thesis": primary_thesis.strip(),
                "top_risks": risks_tuple,
                "falsification_criteria": fals_tuple,
            },
            sort_keys=True,
        )
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        return cls(
            participant_id=participant_id,
            participant_type=normalized_type,
            guild=guild,
            success_probability=success_probability,
            confidence=confidence,
            primary_thesis=primary_thesis.strip(),
            top_risks=risks_tuple,
            falsification_criteria=fals_tuple,
            prior_hash=digest,
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class DyadicDeliberation:
    """Synthesized human-agent underwriting & bilateral elevation packet."""

    proposal_id: str
    niche_id: str
    human_prior: BlindPrior
    agent_prior: BlindPrior
    prior_divergence: float
    sycophancy_warning: bool
    synthesized_probability: float
    epistemic_diversity_bonus: float
    human_elevation_tasks: tuple[str, ...]
    agent_calibration_tasks: tuple[str, ...]
    bilateral_elevation_score: float
    dual_key_approved: bool
    rationale: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class StabilizationQuote:
    """Counter-cyclical market-making / inventory-buffer quote (Canon III & V)."""

    niche_id: str
    market_mid_price: float
    volatility_regime: str  # "calm" | "stressed" | "dislocated"
    bid_price: float
    ask_price: float
    half_spread_bps: float
    buffer_inventory_delta_units: float
    implied_extraction_ratio: float
    dogma_compliant: bool
    human_escalation_required: bool
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class SurplusAllocation:
    """Constitutional waterfall distribution of realized Stage 4 surplus (Canon VII)."""

    gross_realized_surplus_usd: float
    reserve_replenishment_usd: float
    human_agent_elevation_usd: float
    open_commons_reinvestment_usd: float
    frontier_niche_seed_pool_usd: float
    notes: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class SignalSourceKind(StrEnum):
    """Public-domain sensory channels used by Frontier Cartography."""

    USASPENDING_PROCUREMENT = "usaspending_procurement"
    OPENFDA_DEVICE_BOTTLENECK = "openfda_device_bottleneck"
    GITHUB_INFRA_STARVATION = "github_infra_starvation"
    SEED_CATALOG = "seed_catalog"


@dataclass(frozen=True, slots=True)
class RawSignalObservation:
    """Normalized anomaly observation ingested from a live public API or snapshot."""

    observation_id: str
    source_kind: SignalSourceKind
    title: str
    sector: str
    source_url: str
    observed_at_utc: str
    demand_dollars_musd: float
    pain_severity: float
    crowding_estimate: float
    unlockability_estimate: float
    bottleneck_evidence: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class IngestionBatchReport:
    """Summary of a live or snapshot signal-ingestion and niche-synthesis run."""

    batch_id: str
    mode: str  # "live" | "offline_snapshot"
    observations_collected: int
    candidates_synthesized: tuple[NicheCandidate, ...]
    ranked_scorecards: tuple[NicheScorecard, ...]
    source_counts: dict[str, int]
    errors: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class SealPhase(StrEnum):
    """Anti-anchoring state machine phases for sealed human-agent priors."""

    AWAITING_COUNTERPARTY = "awaiting_counterparty"
    READY_TO_REVEAL = "ready_to_reveal"
    DELIBERATED = "deliberated"


@dataclass(frozen=True, slots=True)
class SealedPriorStatus:
    """Redacted-safe view of a proposal's commit-and-reveal deliberation state."""

    proposal_id: str
    niche_id: str
    phase: SealPhase
    human_committed: bool
    agent_committed: bool
    human_commitment_hash: str | None
    agent_commitment_hash: str | None
    revealed_human_prior: BlindPrior | None
    revealed_agent_prior: BlindPrior | None
    deliberation: DyadicDeliberation | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class PortfolioPosition:
    """Active persistent niche cultivation position governed by stage caps."""

    niche_id: str
    name: str
    stage: LifecycleStage
    allocated_pct_nav: float
    allocated_usd: float
    nacs_score: float
    dual_key_proposal_id: str
    updated_at_utc: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ShockRegime(StrEnum):
    """Adversarial macroeconomic, microstructure, and organizational stress regimes."""

    REGENERATIVE_BASELINE = "regenerative_baseline"
    SUPPLY_CHAIN_CHOKES = "supply_chain_chokes"
    LIQUIDITY_WINTER = "liquidity_winter"
    PREDATORY_HFT_SPOOFING = "predatory_hft_spoofing"
    SYCOPHANCY_AND_DRIFT_CREEP = "sycophancy_and_drift_creep"


class StrategyArchetype(StrEnum):
    """Comparative institutional archetypes evaluated in the Monte Carlo gauntlet."""

    PERENNIAL_SYMBIOTIC = "perennial_symbiotic"
    BLITZSCALE_EXTRACTIVE_VC = "blitzscale_extractive_vc"
    UNCAPPED_FULL_KELLY_BOT = "uncapped_full_kelly_bot"


@dataclass(frozen=True, slots=True)
class RegimeSimulationSummary:
    """Aggregated Monte Carlo trajectory metrics for one regime and strategy."""

    regime: ShockRegime
    archetype: StrategyArchetype
    num_paths: int
    horizon_months: int
    survival_rate: float
    median_terminal_nav_multiple: float
    p10_terminal_nav_multiple: float
    mean_max_drawdown_pct: float
    min_runway_months_observed: float
    counterparty_ecosystem_health: float
    circuit_breaker_activations: int
    dogma_invariants_preserved: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class GauntletReport:
    """Complete multi-regime adversarial stress-test report."""

    seed: int
    num_paths: int
    horizon_months: int
    summaries: tuple[RegimeSimulationSummary, ...]
    perennial_outperformance_notes: tuple[str, ...]
    all_perennial_invariants_held: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class StressScenarioKind(StrEnum):
    """Targeted tail-risk stress scenarios for bound verification."""

    DRAWDOWN_SHOCK = "drawdown_shock"
    VOLATILITY_SPIKE = "volatility_spike"
    LIQUIDITY_SLIPPAGE_CRUNCH = "liquidity_slippage_crunch"


@dataclass(frozen=True, slots=True)
class StressScenarioVerdict:
    """Risk-bound evaluation outcome for a single adversarial stress scenario."""

    scenario: StressScenarioKind
    description: str
    verdict: str  # "PASS" | "FAIL"
    passed: bool
    survival_rate: float
    observed_max_drawdown_pct: float
    max_drawdown_bound: float
    min_runway_months_observed: float
    max_implied_extraction_ratio: float
    mean_slippage_bps: float
    dogma_invariants_preserved: bool
    breach_reasons: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class StressScorecard:
    """Aggregated PASS/FAIL scorecard across drawdown, volatility, and liquidity stress."""

    seed: int
    num_paths: int
    horizon_months: int
    max_drawdown_bound: float
    overall_verdict: str  # "PASS" | "FAIL"
    all_passed: bool
    scenarios: tuple[StressScenarioVerdict, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
