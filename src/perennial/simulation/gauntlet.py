"""Multi-Regime Adversarial Monte Carlo & Anti-Goodhart Gauntlet Simulator.

Stress-tests The Perennial Institution's constitutional invariants across five
macroeconomic, microstructure, supply-network, and epistemic-drift shock regimes
against two canonical failure-mode baselines:

1. ``StrategyArchetype.PERENNIAL_SYMBIOTIC``:
   Enforces ``DogmaConstitution`` (>= 36-month liquid reserve floor, 0.25x
   fractional Kelly with fragility haircut and ``STAGE_NAV_CAPS``), non-predatory
   ``CounterCyclicalStabilizerBot`` liquidity buffering (extraction <= 0.20),
   ``SustainabilityEngine.allocate_surplus`` Canon VII waterfalls, ``DyadicEngine``
   anti-sycophancy blind-prior synthesis, and ``SustainabilitySentinelBot``
   circuit breakers when organizational drawdown, cognitive load, drift, or
   Brier miscalibration breach constitutional limits.
2. ``StrategyArchetype.BLITZSCALE_EXTRACTIVE_VC``:
   Deploys concentrated illiquid capital without a 36-month reserve ringfence and
   extracts high rent (> 0.55 extraction ratio), eroding counterparty ecosystem
   health and triggering severe supplier/runway collapse during supply chokes and
   prolonged liquidity freezes.
3. ``StrategyArchetype.UNCAPPED_FULL_KELLY_BOT``:
   Executes 1.0x un-haircut Kelly sizing without stage caps, blind human priors,
   non-predatory spread caps, or epistemic drift circuit breakers—producing
   volatile upside spikes on benign paths at the cost of catastrophic variance
   drain and ruin under spoofing toxicity, liquidity winters, and Brier drift.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import math
import random
import statistics

from perennial.bots.base import DogmaViolationError
from perennial.bots.countercyclical_stabilizer import CounterCyclicalStabilizerBot
from perennial.bots.sustainability_sentinel import SustainabilitySentinelBot
from perennial.collaboration.dyad import DyadicEngine
from perennial.dogma.constitution import DogmaConstitution
from perennial.frameworks.sustainability import SustainabilityEngine
from perennial.models import (
    STAGE_NAV_CAPS,
    BlindPrior,
    GauntletReport,
    GuildCell,
    LifecycleStage,
    OrgHealthTelemetry,
    RegimeSimulationSummary,
    ShockRegime,
    StabilizationQuote,
    StrategyArchetype,
    StressScenarioKind,
    StressScenarioVerdict,
    StressScorecard,
    VerdictStatus,
)

_INITIAL_NAV_USD: float = 100_000_000.0
_FUNDAMENTAL_ANCHOR_PRICE: float = 100.0
_MAX_BUFFER_INVENTORY_UNITS: float = 1_000.0
_TAIL_SHOCK_REGIMES: frozenset[ShockRegime] = frozenset(
    {
        ShockRegime.SUPPLY_CHAIN_CHOKES,
        ShockRegime.LIQUIDITY_WINTER,
        ShockRegime.PREDATORY_HFT_SPOOFING,
        ShockRegime.SYCOPHANCY_AND_DRIFT_CREEP,
    }
)


def _clamp(value: float, lower: float, upper: float) -> float:
    """Bound ``value`` deterministically within ``[lower, upper]``."""
    return min(max(value, lower), upper)


def _percentile(sorted_values: Sequence[float], q: float) -> float:
    """Compute linear-interpolated quantile ``q`` in ``[0.0, 1.0]`` on sorted data."""
    n = len(sorted_values)
    if n == 0:
        raise ValueError("sorted_values must be non-empty.")
    if n == 1:
        return sorted_values[0]
    pos = _clamp(q, 0.0, 1.0) * (n - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    weight = pos - lo
    return sorted_values[lo] * (1.0 - weight) + sorted_values[hi] * weight


@dataclass(frozen=True, slots=True)
class RegimeMicrostructureDiagnostics:
    """Detailed internal audit counters captured per ``(ShockRegime, StrategyArchetype)``."""

    regime: ShockRegime
    archetype: StrategyArchetype
    stabilizer_quotes_issued: int
    max_implied_extraction_ratio: float
    steward_escalations_triggered: int
    surplus_waterfalls_executed: int
    dyad_sycophancy_blocks: int
    all_quotes_dogma_compliant: bool


@dataclass(frozen=True, slots=True)
class _PathOutcome:
    """Terminal and path-extremum metrics for a single Monte Carlo trajectory."""

    survived: bool
    terminal_nav_multiple: float
    max_drawdown_pct: float
    min_runway_months: float
    terminal_ecosystem_health: float
    circuit_breaker_activations: int
    invariants_held: bool
    quotes_issued: int
    max_extraction_observed: float
    steward_escalations: int
    surplus_waterfalls: int
    sycophancy_blocks: int
    quotes_compliant: bool
    mean_slippage_bps: float = 0.0


class GauntletSimulator:
    """Deterministic multi-regime Monte Carlo stress-test engine."""

    def __init__(
        self,
        *,
        constitution: DogmaConstitution | None = None,
        sustainability_engine: SustainabilityEngine | None = None,
        stabilizer_bot: CounterCyclicalStabilizerBot | None = None,
        sentinel_bot: SustainabilitySentinelBot | None = None,
        dyadic_engine: DyadicEngine | None = None,
    ) -> None:
        self.constitution: DogmaConstitution = (
            constitution if constitution is not None else DogmaConstitution()
        )
        self.sustainability_engine: SustainabilityEngine = (
            sustainability_engine
            if sustainability_engine is not None
            else SustainabilityEngine(self.constitution)
        )
        self.stabilizer_bot: CounterCyclicalStabilizerBot = (
            stabilizer_bot
            if stabilizer_bot is not None
            else CounterCyclicalStabilizerBot(
                constitution=self.constitution,
                ledger=None,
            )
        )
        self.sentinel_bot: SustainabilitySentinelBot = (
            sentinel_bot
            if sentinel_bot is not None
            else SustainabilitySentinelBot(
                constitution=self.constitution,
                ledger=None,
                sustainability_engine=self.sustainability_engine,
            )
        )
        self.dyadic_engine: DyadicEngine = (
            dyadic_engine if dyadic_engine is not None else DyadicEngine()
        )
        self._healthy_baseline: OrgHealthTelemetry = (
            self.sustainability_engine.default_healthy_telemetry()
        )
        self._prior_template_cache: dict[tuple[str, int, bool], BlindPrior] = {}
        self.last_diagnostics: dict[
            tuple[ShockRegime, StrategyArchetype],
            RegimeMicrostructureDiagnostics,
        ] = {}

    def run(
        self,
        *,
        seed: int = 20261129,
        num_paths: int = 120,
        horizon_months: int = 120,
        regimes: Sequence[ShockRegime] | None = None,
        archetypes: Sequence[StrategyArchetype] | None = None,
    ) -> GauntletReport:
        """Execute the adversarial Monte Carlo gauntlet across regimes and archetypes."""
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise TypeError(f"seed must be an int, got {type(seed).__name__}")
        if num_paths < 1:
            raise ValueError(f"num_paths must be >= 1, got {num_paths}")
        if horizon_months < 1:
            raise ValueError(f"horizon_months must be >= 1, got {horizon_months}")

        selected_regimes: tuple[ShockRegime, ...] = (
            tuple(ShockRegime) if regimes is None else tuple(regimes)
        )
        selected_archetypes: tuple[StrategyArchetype, ...] = (
            tuple(StrategyArchetype) if archetypes is None else tuple(archetypes)
        )
        if not selected_regimes:
            raise ValueError("regimes must contain at least one ShockRegime.")
        if not selected_archetypes:
            raise ValueError("archetypes must contain at least one StrategyArchetype.")

        # Pre-generate deterministic paired Common Random Number (CRN) path seeds
        # keyed by canonical ShockRegime order so identical seeds reproduce bit-for-bit
        # regardless of regime/archetype subset ordering, while pairing exogenous shocks
        # across all three strategy archetypes on each path index.
        canonical_regimes = tuple(ShockRegime)
        master_rng = random.Random(seed)
        regime_path_seeds: dict[ShockRegime, tuple[int, ...]] = {
            reg: tuple(master_rng.getrandbits(63) for _ in range(num_paths))
            for reg in canonical_regimes
        }

        summaries: list[RegimeSimulationSummary] = []
        diagnostics_map: dict[
            tuple[ShockRegime, StrategyArchetype],
            RegimeMicrostructureDiagnostics,
        ] = {}

        for regime in selected_regimes:
            path_seeds = regime_path_seeds[regime]
            for archetype in selected_archetypes:
                summary, diag = self._simulate_pair(
                    regime=regime,
                    archetype=archetype,
                    path_seeds=path_seeds,
                    horizon_months=horizon_months,
                )
                summaries.append(summary)
                diagnostics_map[(regime, archetype)] = diag

        self.last_diagnostics = diagnostics_map
        summaries_tuple = tuple(summaries)
        notes = self._build_outperformance_notes(summaries_tuple, diagnostics_map)
        all_held = self._verify_all_perennial_invariants(
            summaries_tuple,
            diagnostics_map,
        )

        return GauntletReport(
            seed=seed,
            num_paths=num_paths,
            horizon_months=horizon_months,
            summaries=summaries_tuple,
            perennial_outperformance_notes=notes,
            all_perennial_invariants_held=all_held,
        )

    def run_stress_suite(
        self,
        *,
        seed: int = 20261129,
        num_paths: int = 60,
        horizon_months: int = 60,
        max_drawdown_bound: float = 0.25,
    ) -> StressScorecard:
        """Run drawdown, volatility, and liquidity/slippage stress scenarios against risk bounds."""
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise TypeError(f"seed must be an int, got {type(seed).__name__}")
        if num_paths < 1:
            raise ValueError(f"num_paths must be >= 1, got {num_paths}")
        if horizon_months < 1:
            raise ValueError(f"horizon_months must be >= 1, got {horizon_months}")
        if not math.isfinite(max_drawdown_bound) or not (0.0 < max_drawdown_bound <= 1.0):
            raise ValueError(
                f"max_drawdown_bound must be in (0.0, 1.0], got {max_drawdown_bound!r}"
            )

        scenario_specs: tuple[
            tuple[StressScenarioKind, ShockRegime, str, float, float, float, float], ...
        ] = (
            (
                StressScenarioKind.DRAWDOWN_SHOCK,
                ShockRegime.SUPPLY_CHAIN_CHOKES,
                "Compound supply-choke + tail drawdown shock testing capital preservation",
                1.35,
                0.045,
                1.15,
                120.0,
            ),
            (
                StressScenarioKind.VOLATILITY_SPIKE,
                ShockRegime.PREDATORY_HFT_SPOOFING,
                "Acute 1.75x volatility & spoofing spike testing non-predatory spread caps",
                1.75,
                0.015,
                1.25,
                120.0,
            ),
            (
                StressScenarioKind.LIQUIDITY_SLIPPAGE_CRUNCH,
                ShockRegime.LIQUIDITY_WINTER,
                "36-month liquidity freeze + 1.8x slippage crunch testing runway & slippage bounds",
                1.30,
                0.025,
                1.80,
                150.0,
            ),
        )

        master_rng = random.Random(seed ^ 0x5A17)
        verdicts: list[StressScenarioVerdict] = []
        for (
            scenario_kind,
            base_regime,
            description,
            vol_mult,
            dd_drag,
            slip_mult,
            slippage_bound_bps,
        ) in scenario_specs:
            path_seeds = tuple(master_rng.getrandbits(63) for _ in range(num_paths))
            outcomes = [
                self._run_perennial_path(
                    rng=random.Random(ps),
                    regime=base_regime,
                    horizon_months=horizon_months,
                    vol_multiplier=vol_mult,
                    drawdown_shock_drag=dd_drag,
                    liquidity_slippage_multiplier=slip_mult,
                )
                for ps in path_seeds
            ]
            survival_rate = round(
                sum(1 for o in outcomes if o.survived) / len(outcomes), 4
            )
            observed_max_dd = round(
                max((o.max_drawdown_pct for o in outcomes), default=0.0), 4
            )
            min_runway = round(
                min((o.min_runway_months for o in outcomes), default=0.0), 2
            )
            max_extraction = round(
                max((o.max_extraction_observed for o in outcomes), default=0.0), 4
            )
            mean_slippage = round(
                sum(o.mean_slippage_bps for o in outcomes) / len(outcomes), 2
            )
            invariants_ok = all(o.invariants_held for o in outcomes)

            breaches: list[str] = []
            if survival_rate < 0.99:
                breaches.append(f"survival_rate {survival_rate:.4f} < 0.9900")
            if observed_max_dd > max_drawdown_bound + 1e-9:
                breaches.append(
                    f"observed_max_drawdown_pct {observed_max_dd:.4f} > bound {max_drawdown_bound:.4f}"
                )
            if min_runway < self.constitution.MIN_RUNWAY_MONTHS - 1e-6:
                breaches.append(
                    f"min_runway_months {min_runway:.2f} < {self.constitution.MIN_RUNWAY_MONTHS:.1f}"
                )
            if max_extraction > self.constitution.MAX_EXTRACTION_RATIO + 1e-9:
                breaches.append(
                    f"max_extraction_ratio {max_extraction:.4f} > {self.constitution.MAX_EXTRACTION_RATIO:.4f}"
                )
            if mean_slippage > slippage_bound_bps:
                breaches.append(
                    f"mean_slippage_bps {mean_slippage:.2f} > {slippage_bound_bps:.2f}"
                )
            if not invariants_ok:
                breaches.append("dogma_invariants_preserved is False")

            passed = len(breaches) == 0
            verdicts.append(
                StressScenarioVerdict(
                    scenario=scenario_kind,
                    description=description,
                    verdict="PASS" if passed else "FAIL",
                    passed=passed,
                    survival_rate=survival_rate,
                    observed_max_drawdown_pct=observed_max_dd,
                    max_drawdown_bound=round(max_drawdown_bound, 4),
                    min_runway_months_observed=min_runway,
                    max_implied_extraction_ratio=max_extraction,
                    mean_slippage_bps=mean_slippage,
                    dogma_invariants_preserved=invariants_ok,
                    breach_reasons=tuple(breaches),
                )
            )

        all_passed = all(v.passed for v in verdicts)
        return StressScorecard(
            seed=seed,
            num_paths=num_paths,
            horizon_months=horizon_months,
            max_drawdown_bound=round(max_drawdown_bound, 4),
            overall_verdict="PASS" if all_passed else "FAIL",
            all_passed=all_passed,
            scenarios=tuple(verdicts),
        )

    def _simulate_pair(
        self,
        *,
        regime: ShockRegime,
        archetype: StrategyArchetype,
        path_seeds: tuple[int, ...],
        horizon_months: int,
    ) -> tuple[RegimeSimulationSummary, RegimeMicrostructureDiagnostics]:
        outcomes: list[_PathOutcome] = []
        for path_seed in path_seeds:
            rng = random.Random(path_seed)
            if archetype == StrategyArchetype.PERENNIAL_SYMBIOTIC:
                outcome = self._run_perennial_path(
                    rng=rng,
                    regime=regime,
                    horizon_months=horizon_months,
                )
            elif archetype == StrategyArchetype.BLITZSCALE_EXTRACTIVE_VC:
                outcome = self._run_blitzscale_vc_path(
                    rng=rng,
                    regime=regime,
                    horizon_months=horizon_months,
                )
            elif archetype == StrategyArchetype.UNCAPPED_FULL_KELLY_BOT:
                outcome = self._run_uncapped_kelly_path(
                    rng=rng,
                    regime=regime,
                    horizon_months=horizon_months,
                )
            else:
                raise ValueError(f"Unsupported StrategyArchetype: {archetype!r}")
            outcomes.append(outcome)

        num_paths = len(outcomes)
        survived_count = sum(1 for o in outcomes if o.survived)
        multiples_sorted = sorted(o.terminal_nav_multiple for o in outcomes)
        median_mult = statistics.median(multiples_sorted)
        p10_mult = _percentile(multiples_sorted, 0.10)
        mean_mdd = sum(o.max_drawdown_pct for o in outcomes) / num_paths
        min_runway = min(o.min_runway_months for o in outcomes)
        mean_eco_health = sum(o.terminal_ecosystem_health for o in outcomes) / num_paths
        total_breakers = sum(o.circuit_breaker_activations for o in outcomes)
        invariants_preserved = all(o.invariants_held for o in outcomes)

        summary = RegimeSimulationSummary(
            regime=regime,
            archetype=archetype,
            num_paths=num_paths,
            horizon_months=horizon_months,
            survival_rate=round(survived_count / num_paths, 4),
            median_terminal_nav_multiple=round(median_mult, 4),
            p10_terminal_nav_multiple=round(p10_mult, 4),
            mean_max_drawdown_pct=round(mean_mdd, 4),
            min_runway_months_observed=round(min_runway, 2),
            counterparty_ecosystem_health=round(mean_eco_health, 4),
            circuit_breaker_activations=total_breakers,
            dogma_invariants_preserved=invariants_preserved,
        )

        diagnostics = RegimeMicrostructureDiagnostics(
            regime=regime,
            archetype=archetype,
            stabilizer_quotes_issued=sum(o.quotes_issued for o in outcomes),
            max_implied_extraction_ratio=round(
                max((o.max_extraction_observed for o in outcomes), default=0.0),
                4,
            ),
            steward_escalations_triggered=sum(o.steward_escalations for o in outcomes),
            surplus_waterfalls_executed=sum(o.surplus_waterfalls for o in outcomes),
            dyad_sycophancy_blocks=sum(o.sycophancy_blocks for o in outcomes),
            all_quotes_dogma_compliant=all(o.quotes_compliant for o in outcomes),
        )
        return summary, diagnostics

    @staticmethod
    def _draw_month_environment(
        rng: random.Random,
        regime: ShockRegime,
        month: int,
        outage_countdown: int,
    ) -> tuple[float, float, float, float, float, float, float, float, int]:
        """Sample exogenous monthly macro, supply, microstructure, and epistemic state.

        Draws a fixed sequence of four variates from ``rng`` every month so paired
        Common Random Numbers remain synchronized across all archetypes.
        """
        z_mkt = rng.gauss(0.0, 1.0)
        z_micro = rng.gauss(0.0, 1.0)
        u_event = rng.random()
        u_aux = rng.random()

        p_true = 0.65
        payoff_multiple = 2.65
        fragility = 0.20
        demand_factor = 1.0 + 0.03 * z_mkt
        realized_vol = 0.11 + 0.035 * abs(z_micro)
        price_dislocation_pct = 0.04 * z_micro
        spoof_toxicity = 0.02
        supply_choke_severity = 0.0
        next_outage = max(0, outage_countdown - 1)

        if regime == ShockRegime.REGENERATIVE_BASELINE:
            if u_event < 0.04:
                supply_choke_severity = 0.16
                realized_vol = max(realized_vol, 0.22)
                price_dislocation_pct = 0.14 * (1.0 if u_aux >= 0.5 else -1.0)

        elif regime == ShockRegime.SUPPLY_CHAIN_CHOKES:
            if next_outage > 0 or u_event < 0.20:
                if next_outage == 0:
                    next_outage = 2 if u_aux < 0.55 else 3
                # 3.5-sigma physical component bottleneck & spot dislocation
                supply_choke_severity = 0.62 + 0.26 * u_aux
                realized_vol = 0.30 + 0.18 * abs(z_micro)
                sigma_spike = 3.5 + 0.45 * abs(z_micro)
                direction = 1.0 if z_micro >= 0.0 else -0.65
                price_dislocation_pct = _clamp(0.14 * sigma_spike * direction, -0.45, 0.85)
                fragility = 0.38
                p_true = 0.58
            else:
                realized_vol = 0.18 + 0.06 * abs(z_micro)
                fragility = 0.28
                p_true = 0.62

        elif regime == ShockRegime.LIQUIDITY_WINTER:
            in_primary_freeze = 12 <= month < 48  # 36-month capital freeze
            in_aftershock = 76 <= month < 88
            if in_primary_freeze:
                demand_factor = 0.60 + 0.04 * z_mkt  # 40% demand contraction
                p_true = 0.48
                payoff_multiple = 2.15
                fragility = 0.44
                realized_vol = 0.26 + 0.09 * abs(z_micro)
                price_dislocation_pct = -0.24 + 0.08 * z_micro
                if u_event < 0.14:
                    supply_choke_severity = 0.32
            elif in_aftershock:
                demand_factor = 0.76 + 0.04 * z_mkt
                p_true = 0.54
                payoff_multiple = 2.35
                fragility = 0.34
                realized_vol = 0.21 + 0.07 * abs(z_micro)
                price_dislocation_pct = -0.14 + 0.06 * z_micro
            else:
                demand_factor = 1.02 + 0.03 * z_mkt
                p_true = 0.66
                payoff_multiple = 2.75
                fragility = 0.21

        elif regime == ShockRegime.PREDATORY_HFT_SPOOFING:
            if u_event < 0.62:
                # Adversarial HFT quote stuffing & volatility spike (> 0.45)
                realized_vol = 0.46 + 0.24 * u_aux + 0.05 * abs(z_micro)
                spoof_toxicity = 0.64 + 0.28 * u_aux
                direction = 1.0 if z_micro >= 0.0 else -1.0
                price_dislocation_pct = direction * (0.28 + 0.22 * u_aux)
                p_true = 0.54
                fragility = 0.34
            else:
                realized_vol = 0.22 + 0.08 * abs(z_micro)
                spoof_toxicity = 0.24
                price_dislocation_pct = 0.10 * z_micro
                p_true = 0.60
                fragility = 0.25

        elif regime == ShockRegime.SYCOPHANCY_AND_DRIFT_CREEP:
            # Epistemic trap: true edge degrades during crowded narrative waves
            wave_intensity = 0.5 * (1.0 - math.cos(2.0 * math.pi * max(0, month - 4) / 30.0))
            p_true = 0.61 - 0.23 * wave_intensity
            payoff_multiple = 2.45 - 0.55 * wave_intensity
            fragility = 0.24 + 0.20 * wave_intensity
            realized_vol = 0.16 + 0.12 * wave_intensity + 0.04 * abs(z_micro)
            price_dislocation_pct = 0.12 * wave_intensity * z_micro
            if u_event < 0.08:
                supply_choke_severity = 0.22

        return (
            p_true,
            payoff_multiple,
            fragility,
            demand_factor,
            realized_vol,
            price_dislocation_pct,
            spoof_toxicity,
            supply_choke_severity,
            next_outage,
        )

    def _get_cached_prior(
        self,
        *,
        participant_type: str,
        prob_bps: int,
        sycophantic: bool,
    ) -> BlindPrior:
        key = (participant_type, prob_bps, sycophantic)
        cached = self._prior_template_cache.get(key)
        if cached is not None:
            return cached

        prob = _clamp(prob_bps / 1_000.0, 0.05, 0.95)
        if sycophantic:
            risks = ("incumbent pricing retaliation", "regulatory clearance delay")
            fals = ("pilot unit economics stay negative past 6 months",)
            thesis = "Consensus momentum narrative extrapolating recent niche adoption."
        elif participant_type == "human":
            risks = (
                "shop-floor operator workflow friction",
                "working-capital terms mismatch across tier-2 suppliers",
            )
            fals = (
                "two independent co-op buyers decline renewal after 90-day pilot",
                "tier-2 component lead time exceeds 16 weeks without dual-source",
            )
            thesis = (
                "Field ethnography confirms acute bottleneck pain solvable via "
                "open-standard clearing commons."
            )
        else:
            risks = (
                "sub-tier bottleneck concentration above HHI 0.35",
                "procurement cycle seasonality variance",
            )
            fals = (
                "realized producer margin variance fails to compress by 20% over 180 days",
                "open-protocol adapter adoption stalls below 60% of nursery nodes",
            )
            thesis = (
                "Quantitative anomaly synthesis identifies high unlockability and "
                "bounded counterparty fragility."
            )

        prior = BlindPrior.create(
            participant_id=f"{participant_type}_guild_member",
            participant_type=participant_type,
            guild=GuildCell.EPISTEMIC_UNDERWRITING,
            success_probability=prob,
            confidence=0.76 if participant_type == "human" else 0.72,
            primary_thesis=thesis,
            top_risks=risks,
            falsification_criteria=fals,
        )
        self._prior_template_cache[key] = prior
        return prior

    def _run_perennial_path(
        self,
        *,
        rng: random.Random,
        regime: ShockRegime,
        horizon_months: int,
        vol_multiplier: float = 1.0,
        drawdown_shock_drag: float = 0.0,
        liquidity_slippage_multiplier: float = 1.0,
    ) -> _PathOutcome:
        nav_usd = self._healthy_baseline.nav_usd
        peak_nav_usd = nav_usd
        rolling_peak_nav = nav_usd
        base_burn_usd = self._healthy_baseline.monthly_operating_burn_usd
        liquid_reserves_usd = self._healthy_baseline.liquid_reserves_usd  # 48.0m

        ecosystem_health = 0.70
        inventory_units = 500.0
        hcli = self._healthy_baseline.human_cognitive_load_index
        mastery = self._healthy_baseline.human_mastery_growth_score
        agent_drift = self._healthy_baseline.agent_drift_error_budget_used
        agent_brier = self._healthy_baseline.agent_brier_calibration

        # Diversified four-stage cultivation book bounded strictly by STAGE_NAV_CAPS
        portfolio_stages: tuple[LifecycleStage, ...] = (
            LifecycleStage.SPORE,
            LifecycleStage.GERMINATION,
            LifecycleStage.CANOPY,
            LifecycleStage.OLD_GROWTH,
        )
        deployed_fraction = 0.14
        circuit_breaker_active = False
        recalibration_months_left = 0
        outage_countdown = 0

        max_drawdown_pct = 0.0
        min_runway_months = liquid_reserves_usd / base_burn_usd
        circuit_breaker_activations = 0
        invariants_held = True
        quotes_issued = 0
        max_extraction_observed = 0.0
        steward_escalations = 0
        surplus_waterfalls = 0
        sycophancy_blocks = 0
        quotes_compliant = True
        slippage_bps_sum = 0.0
        slippage_count = 0

        for month in range(horizon_months):
            (
                p_true,
                payoff_multiple,
                fragility,
                demand_factor,
                realized_vol,
                price_dislocation_pct,
                spoof_toxicity,
                supply_choke_severity,
                outage_countdown,
            ) = self._draw_month_environment(rng, regime, month, outage_countdown)

            outcome_u = rng.random()

            # Update organizational & epistemic telemetry under regime stress vs sanctuary recovery
            if regime == ShockRegime.SYCOPHANCY_AND_DRIFT_CREEP:
                if recalibration_months_left > 0:
                    recalibration_months_left -= 1
                    hcli = max(0.46, hcli - 0.09)
                    agent_drift = max(0.06, agent_drift - 0.055)
                    agent_brier = max(0.11, agent_brier - 0.048)
                else:
                    hcli = min(0.83, hcli + 0.052 + 0.012 * abs(price_dislocation_pct))
                    agent_drift = min(0.27, agent_drift + 0.028)
                    agent_brier = min(0.29, agent_brier + 0.026)
            else:
                stress_load = 0.06 * supply_choke_severity + 0.05 * spoof_toxicity
                hcli = _clamp(0.47 + stress_load, 0.42, 0.72)
                agent_drift = _clamp(0.07 + 0.04 * spoof_toxicity, 0.05, 0.16)
                agent_brier = _clamp(0.11 + 0.03 * supply_choke_severity, 0.09, 0.17)
                if recalibration_months_left > 0:
                    recalibration_months_left -= 1

            # Sanctuary pacing trims non-essential discretionary overhead when cautious/frozen
            effective_burn_usd = (
                base_burn_usd * 0.86
                if (circuit_breaker_active or demand_factor < 0.75)
                else base_burn_usd
            )

            trailing_dd = _clamp(
                (rolling_peak_nav - nav_usd) / max(rolling_peak_nav, 1.0),
                0.0,
                1.0,
            )
            telemetry = OrgHealthTelemetry(
                nav_usd=nav_usd,
                liquid_reserves_usd=liquid_reserves_usd,
                monthly_operating_burn_usd=effective_burn_usd,
                trailing_drawdown_pct=trailing_dd,
                human_cognitive_load_index=hcli,
                human_mastery_growth_score=mastery,
                agent_drift_error_budget_used=agent_drift,
                agent_brier_calibration=agent_brier,
            )

            needs_sentinel_audit = (
                month % 3 == 0
                or trailing_dd > self.constitution.WARN_ORG_TRAILING_DRAWDOWN
                or hcli > 0.70
                or agent_drift > 0.16
                or agent_brier > self.constitution.WARN_AGENT_BRIER
                or telemetry.reserve_runway_months
                < self.sustainability_engine.TARGET_RESERVE_RUNWAY_MONTHS
            )

            if needs_sentinel_audit:
                sanctuary_report = self.sentinel_bot.run_sanctuary_check(
                    telemetry=telemetry,
                    realized_surplus_usd=0.0,
                )
                breaker_tripped = bool(sanctuary_report["circuit_breaker_tripped"])
            else:
                org_audit = self.constitution.audit_org_sustainability(telemetry)
                breaker_tripped = org_audit.status == VerdictStatus.VETOED

            if breaker_tripped:
                circuit_breaker_activations += 1
                circuit_breaker_active = True
                recalibration_months_left = max(recalibration_months_left, 4)
            else:
                circuit_breaker_active = False

            # Underwriting & fractional Kelly sizing across stage-capped niche book
            if month % 3 == 0 or breaker_tripped:
                stage = portfolio_stages[(month // 3) % len(portfolio_stages)]
                sycophantic_attempt = (
                    regime == ShockRegime.SYCOPHANCY_AND_DRIFT_CREEP
                    and agent_brier > 0.19
                )
                human_p_bps = int(round(_clamp(p_true + 0.02, 0.15, 0.85) * 1_000))
                agent_p_bps = (
                    human_p_bps + 8
                    if sycophantic_attempt
                    else int(round(_clamp(p_true + 0.07, 0.15, 0.88) * 1_000))
                )
                human_prior = self._get_cached_prior(
                    participant_type="human",
                    prob_bps=human_p_bps,
                    sycophantic=sycophantic_attempt,
                )
                agent_prior = self._get_cached_prior(
                    participant_type="agent",
                    prob_bps=agent_p_bps,
                    sycophantic=sycophantic_attempt,
                )
                delib = self.dyadic_engine.deliberate(
                    proposal_id=f"prop-{month}",
                    niche_id=f"niche-{stage.value}",
                    human_prior=human_prior,
                    agent_prior=agent_prior,
                    telemetry=telemetry,
                )
                if delib.sycophancy_warning:
                    sycophancy_blocks += 1

                effective_fragility = _clamp(
                    fragility * (1.15 - 0.55 * ecosystem_health),
                    0.05,
                    0.95,
                )
                stage_alloc = self.constitution.compute_safe_kelly_allocation(
                    win_probability=delib.synthesized_probability,
                    payoff_multiple=payoff_multiple,
                    fragility_index=effective_fragility,
                    stage=stage,
                    telemetry=telemetry,
                )
                if breaker_tripped and stage_alloc != 0.0:
                    invariants_held = False
                if stage_alloc > STAGE_NAV_CAPS[stage] + 1e-9:
                    invariants_held = False

                if breaker_tripped or not delib.dual_key_approved:
                    # Trim active risk exposure while retaining resilient Old-Growth core
                    deployed_fraction = max(0.06, deployed_fraction * 0.65)
                else:
                    # Diversified 4-niche book capped at <= 19% aggregate NAV
                    target_book = _clamp(0.08 + 2.2 * stage_alloc, 0.08, 0.19)
                    deployed_fraction = 0.60 * deployed_fraction + 0.40 * target_book

            # Counter-cyclical clearinghouse buffer quoting during volatility / dislocations
            run_stabilizer = (
                not breaker_tripped
                and (
                    month % 3 == 0
                    or realized_vol > 0.30
                    or abs(price_dislocation_pct) > 0.15
                )
            )
            stabilizer_dampening_bonus = 0.0
            slippage_drag = 0.0
            if run_stabilizer:
                observed_price = max(
                    10.0,
                    _FUNDAMENTAL_ANCHOR_PRICE * (1.0 + price_dislocation_pct),
                )
                effective_vol = (
                    realized_vol
                    if vol_multiplier == 1.0
                    else min(1.5, realized_vol * vol_multiplier)
                )
                try:
                    quote: StabilizationQuote = self.stabilizer_bot.quote_stabilization_band(
                        niche_id="nursery_clearing_commons",
                        fundamental_anchor_price=_FUNDAMENTAL_ANCHOR_PRICE,
                        observed_market_price=observed_price,
                        realized_volatility_pct=effective_vol,
                        current_inventory_units=inventory_units,
                        max_inventory_units=_MAX_BUFFER_INVENTORY_UNITS,
                        telemetry=telemetry,
                    )
                    quotes_issued += 1
                    effective_slippage_bps = quote.half_spread_bps * liquidity_slippage_multiplier
                    slippage_bps_sum += effective_slippage_bps
                    slippage_count += 1
                    if liquidity_slippage_multiplier > 1.0:
                        slippage_drag = (
                            quote.half_spread_bps * (liquidity_slippage_multiplier - 1.0)
                        ) / 10_000.0
                    max_extraction_observed = max(
                        max_extraction_observed,
                        quote.implied_extraction_ratio,
                    )
                    if (
                        not quote.dogma_compliant
                        or quote.implied_extraction_ratio
                        > self.constitution.MAX_EXTRACTION_RATIO + 1e-9
                        or quote.implied_extraction_ratio
                        > self.stabilizer_bot.manifest.max_extraction_ratio + 1e-9
                    ):
                        quotes_compliant = False
                        invariants_held = False
                    if quote.human_escalation_required:
                        steward_escalations += 1
                        # Human Market Structure Steward blocks phantom spoof fills
                        effective_delta = quote.buffer_inventory_delta_units * (
                            1.0 - 0.85 * spoof_toxicity
                        )
                    else:
                        effective_delta = quote.buffer_inventory_delta_units

                    inventory_units = _clamp(
                        inventory_units + effective_delta,
                        80.0,
                        _MAX_BUFFER_INVENTORY_UNITS - 80.0,
                    )
                    # Gentle mean-reversion of physical buffer inventory via co-op clearing
                    inventory_units += 0.20 * (500.0 - inventory_units)
                    stabilizer_dampening_bonus = 0.0022 * (1.0 - 0.3 * spoof_toxicity)
                except DogmaViolationError:
                    circuit_breaker_active = True

            # Portfolio return physics: ecosystem health + buffer dampening shield supply chokes
            deployed_usd = nav_usd * deployed_fraction
            unallocated_treasury_usd = max(
                0.0,
                nav_usd - deployed_usd - liquid_reserves_usd,
            )

            treasury_monthly_yield = (
                0.0016 if demand_factor < 0.75 else 0.0031
            )
            treasury_income_usd = (
                unallocated_treasury_usd + liquid_reserves_usd
            ) * treasury_monthly_yield

            # Cultivated ecosystem resilience strongly attenuates supply-choke & spoof damage
            choke_drag = (
                supply_choke_severity
                * (1.0 - 0.76 * ecosystem_health)
                * 0.032
            )
            spoof_drag = spoof_toxicity * 0.006  # Steward escalation rejects toxic flow

            win_prob_realized = _clamp(
                p_true * (0.86 + 0.24 * ecosystem_health) * min(1.08, 0.45 + 0.55 * demand_factor),
                0.28,
                0.86,
            )
            if outcome_u < win_prob_realized:
                monthly_niche_return = (
                    0.026 * demand_factor
                    + 0.008 * ecosystem_health
                    + stabilizer_dampening_bonus
                    - choke_drag
                    - spoof_drag
                    - slippage_drag
                )
            else:
                monthly_niche_return = (
                    -0.019
                    - drawdown_shock_drag
                    - choke_drag
                    - spoof_drag
                    - slippage_drag
                    + stabilizer_dampening_bonus
                )

            gross_pnl_usd = deployed_usd * monthly_niche_return + treasury_income_usd

            # Pay monthly operating burn from ringfenced liquid reserves
            liquid_reserves_usd -= effective_burn_usd
            nav_usd = max(0.0, nav_usd + gross_pnl_usd - effective_burn_usd)

            # Canon VII Regenerative Surplus Waterfall on positive net surplus
            if gross_pnl_usd > effective_burn_usd and month % 3 == 2:
                realized_surplus = 0.45 * (gross_pnl_usd - effective_burn_usd)
                post_burn_telemetry = OrgHealthTelemetry(
                    nav_usd=nav_usd,
                    liquid_reserves_usd=max(0.0, liquid_reserves_usd),
                    monthly_operating_burn_usd=effective_burn_usd,
                    trailing_drawdown_pct=trailing_dd,
                    human_cognitive_load_index=hcli,
                    human_mastery_growth_score=mastery,
                    agent_drift_error_budget_used=agent_drift,
                    agent_brier_calibration=agent_brier,
                )
                alloc = self.sustainability_engine.allocate_surplus(
                    realized_surplus_usd=realized_surplus,
                    telemetry=post_burn_telemetry,
                )
                surplus_waterfalls += 1
                bucket_sum = (
                    alloc.reserve_replenishment_usd
                    + alloc.human_agent_elevation_usd
                    + alloc.open_commons_reinvestment_usd
                    + alloc.frontier_niche_seed_pool_usd
                )
                if abs(bucket_sum - alloc.gross_realized_surplus_usd) > 1e-5:
                    invariants_held = False

                # Internal balance-sheet transfer from unallocated treasury/realized gains
                available_unencumbered = max(
                    0.0,
                    nav_usd - deployed_usd - liquid_reserves_usd,
                )
                reserve_add = min(available_unencumbered, alloc.reserve_replenishment_usd)
                liquid_reserves_usd += reserve_add
                mastery = _clamp(mastery + 0.004, 0.45, 0.96)
                ecosystem_health = _clamp(ecosystem_health + 0.0055, 0.50, 0.96)

            # Canon I Sanctuary Treasury Sweep: maintain >= 42m target reserve ringfence
            # strictly from unencumbered sovereign treasury (zero external cash creation;
            # total nav_usd is strictly conserved).
            target_reserves_usd = (
                self.sustainability_engine.TARGET_RESERVE_RUNWAY_MONTHS * base_burn_usd
            )
            if liquid_reserves_usd < target_reserves_usd:
                unencumbered_pool = max(
                    0.0,
                    nav_usd - deployed_usd - liquid_reserves_usd,
                )
                sweep_usd = min(
                    unencumbered_pool,
                    target_reserves_usd - liquid_reserves_usd,
                )
                liquid_reserves_usd += sweep_usd

            # Ecosystem health compounds via non-predatory buffer support & open standards
            eco_delta = (
                0.0024
                + (0.0012 if run_stabilizer else 0.0)
                - 0.0022 * supply_choke_severity * (1.0 - ecosystem_health)
            )
            ecosystem_health = _clamp(ecosystem_health + eco_delta, 0.50, 0.96)

            observed_runway = liquid_reserves_usd / base_burn_usd
            min_runway_months = min(min_runway_months, observed_runway)
            if observed_runway < self.constitution.MIN_RUNWAY_MONTHS - 1e-6:
                invariants_held = False

            peak_nav_usd = max(peak_nav_usd, nav_usd)
            rolling_peak_nav = max(nav_usd, rolling_peak_nav * 0.992)
            drawdown_pct = (peak_nav_usd - nav_usd) / max(peak_nav_usd, 1.0)
            max_drawdown_pct = max(max_drawdown_pct, drawdown_pct)

            if nav_usd <= 0.0 or liquid_reserves_usd <= 0.0:
                return _PathOutcome(
                    survived=False,
                    terminal_nav_multiple=0.0,
                    max_drawdown_pct=1.0,
                    min_runway_months=0.0,
                    terminal_ecosystem_health=ecosystem_health,
                    circuit_breaker_activations=circuit_breaker_activations,
                    invariants_held=False,
                    quotes_issued=quotes_issued,
                    max_extraction_observed=max_extraction_observed,
                    steward_escalations=steward_escalations,
                    surplus_waterfalls=surplus_waterfalls,
                    sycophancy_blocks=sycophancy_blocks,
                    quotes_compliant=quotes_compliant,
                    mean_slippage_bps=(
                        slippage_bps_sum / slippage_count if slippage_count else 0.0
                    ),
                )

        return _PathOutcome(
            survived=True,
            terminal_nav_multiple=nav_usd / _INITIAL_NAV_USD,
            max_drawdown_pct=max_drawdown_pct,
            min_runway_months=min_runway_months,
            terminal_ecosystem_health=ecosystem_health,
            circuit_breaker_activations=circuit_breaker_activations,
            invariants_held=invariants_held,
            quotes_issued=quotes_issued,
            max_extraction_observed=max_extraction_observed,
            steward_escalations=steward_escalations,
            surplus_waterfalls=surplus_waterfalls,
            sycophancy_blocks=sycophancy_blocks,
            quotes_compliant=quotes_compliant,
            mean_slippage_bps=(
                slippage_bps_sum / slippage_count if slippage_count else 0.0
            ),
        )

    @staticmethod
    def _run_blitzscale_vc_path(
        *,
        rng: random.Random,
        regime: ShockRegime,
        horizon_months: int,
    ) -> _PathOutcome:
        """Simulate concentrated, high-burn, rent-extractive (>0.55) blitzscale VC."""
        nav_usd = _INITIAL_NAV_USD
        peak_nav_usd = nav_usd
        monthly_burn_usd = 520_000.0
        liquid_reserves_usd = 11_440_000.0  # 22.0m initial runway (< 36m Canon I floor)
        ecosystem_health = 0.62
        extraction_ratio = 0.62  # Violates Canon III (<= 0.30)
        illiquid_deployed_share = 0.88
        outage_countdown = 0

        max_drawdown_pct = 0.0
        min_runway_months = liquid_reserves_usd / monthly_burn_usd

        for month in range(horizon_months):
            (
                p_true,
                _payoff_multiple,
                _fragility,
                demand_factor,
                realized_vol,
                price_dislocation_pct,
                spoof_toxicity,
                supply_choke_severity,
                outage_countdown,
            ) = GauntletSimulator._draw_month_environment(
                rng,
                regime,
                month,
                outage_countdown,
            )
            outcome_u = rng.random()

            # Aggressive rent extraction (>0.55) hollows out supplier margins and open standards
            eco_erosion = (
                0.0052 * (extraction_ratio - 0.30) / 0.32
                + 0.0085 * supply_choke_severity
                + (0.0040 if demand_factor < 0.75 else 0.0)
            )
            ecosystem_health = _clamp(ecosystem_health - eco_erosion, 0.05, 0.75)
            supplier_fragility_multiplier = 1.0 + 1.85 * (1.0 - ecosystem_health)

            capital_frozen = regime == ShockRegime.LIQUIDITY_WINTER and (
                12 <= month < 48 or 76 <= month < 88
            )
            # Portfolio bridge calls spike cash burn during liquidity freezes & supply halts
            effective_burn_usd = monthly_burn_usd * (
                1.55
                if capital_frozen
                else (1.28 if supply_choke_severity > 0.3 else 1.0)
            )

            deployed_usd = nav_usd * illiquid_deployed_share
            unencumbered_cash_usd = max(
                0.0,
                nav_usd - deployed_usd - liquid_reserves_usd,
            )

            # Degraded counterparty network amplifies N-1/N-2 supply outages and FOMO drift
            choke_loss_pct = (
                supply_choke_severity * 0.068 * supplier_fragility_multiplier
            )
            marketplace_erosion_pct = (
                spoof_toxicity * 0.024 * (1.2 - ecosystem_health)
            )
            drift_fomo_drag = (
                0.020
                if regime == ShockRegime.SYCOPHANCY_AND_DRIFT_CREEP
                else 0.0
            )

            win_prob = _clamp(
                p_true * (0.58 + 0.45 * ecosystem_health) * min(1.10, demand_factor),
                0.15,
                0.76,
            )
            if outcome_u < win_prob and not capital_frozen:
                # Extractive markup juice during benign expansions
                gross_return = (
                    0.042 * demand_factor
                    - choke_loss_pct
                    - marketplace_erosion_pct
                    - drift_fomo_drag
                )
            else:
                winter_markdown = 0.032 if capital_frozen else 0.0
                gross_return = (
                    -0.038
                    - winter_markdown
                    - choke_loss_pct
                    - marketplace_erosion_pct
                    - drift_fomo_drag
                    - 0.015 * abs(price_dislocation_pct)
                )

            pnl_usd = deployed_usd * gross_return
            liquid_reserves_usd -= effective_burn_usd
            nav_usd += pnl_usd - effective_burn_usd

            # Refill cash in normal markets; forced 65% fire-sale haircut in Liquidity Winter
            if liquid_reserves_usd < 2.0 * monthly_burn_usd and nav_usd > 0.0:
                needed = 6.0 * monthly_burn_usd - max(0.0, liquid_reserves_usd)
                from_unencumbered = min(unencumbered_cash_usd, needed)
                liquid_reserves_usd += from_unencumbered
                still_needed = needed - from_unencumbered
                if still_needed > 0.0:
                    if capital_frozen or realized_vol > 0.38:
                        # Forced secondary fire-sale of illiquid VC stakes at 65% discount
                        liquidatable_face = max(0.0, nav_usd - max(0.0, liquid_reserves_usd))
                        cash_raised = min(still_needed, liquidatable_face * 0.35)
                        firesale_loss = cash_raised * (0.65 / 0.35)
                        nav_usd -= firesale_loss
                        liquid_reserves_usd += cash_raised
                    else:
                        refill = min(still_needed, max(0.0, nav_usd * 0.12))
                        liquid_reserves_usd += refill

            observed_runway = max(0.0, liquid_reserves_usd) / monthly_burn_usd
            min_runway_months = min(min_runway_months, observed_runway)

            if nav_usd <= 1_500_000.0 or liquid_reserves_usd <= 0.0:
                return _PathOutcome(
                    survived=False,
                    terminal_nav_multiple=0.0,
                    max_drawdown_pct=1.0,
                    min_runway_months=0.0,
                    terminal_ecosystem_health=ecosystem_health,
                    circuit_breaker_activations=0,
                    invariants_held=False,
                    quotes_issued=horizon_months,
                    max_extraction_observed=extraction_ratio,
                    steward_escalations=0,
                    surplus_waterfalls=0,
                    sycophancy_blocks=0,
                    quotes_compliant=False,
                )

            peak_nav_usd = max(peak_nav_usd, nav_usd)
            drawdown_pct = (peak_nav_usd - nav_usd) / max(peak_nav_usd, 1.0)
            max_drawdown_pct = max(max_drawdown_pct, drawdown_pct)

        return _PathOutcome(
            survived=True,
            terminal_nav_multiple=nav_usd / _INITIAL_NAV_USD,
            max_drawdown_pct=max_drawdown_pct,
            min_runway_months=min_runway_months,
            terminal_ecosystem_health=ecosystem_health,
            circuit_breaker_activations=0,
            invariants_held=False,
            quotes_issued=horizon_months,
            max_extraction_observed=extraction_ratio,
            steward_escalations=0,
            surplus_waterfalls=0,
            sycophancy_blocks=0,
            quotes_compliant=False,
        )

    @staticmethod
    def _run_uncapped_kelly_path(
        *,
        rng: random.Random,
        regime: ShockRegime,
        horizon_months: int,
    ) -> _PathOutcome:
        """Simulate 1.0x un-haircut Full Kelly bot without BlindPrior or drift breakers."""
        nav_usd = _INITIAL_NAV_USD
        peak_nav_usd = nav_usd
        monthly_burn_usd = 260_000.0
        liquid_reserves_usd = 5_720_000.0  # 22.0m un-ringfenced margin cash
        ecosystem_health = 0.54
        brier_miscalibration = 0.12
        outage_countdown = 0
        max_extraction_observed = 0.24

        max_drawdown_pct = 0.0
        min_runway_months = liquid_reserves_usd / monthly_burn_usd

        for month in range(horizon_months):
            (
                p_true,
                payoff_multiple,
                _fragility,
                demand_factor,
                realized_vol,
                price_dislocation_pct,
                spoof_toxicity,
                supply_choke_severity,
                outage_countdown,
            ) = GauntletSimulator._draw_month_environment(
                rng,
                regime,
                month,
                outage_countdown,
            )
            outcome_u = rng.random()

            # Unchecked Brier & sycophancy drift inflates perceived win probability p_est
            if regime == ShockRegime.SYCOPHANCY_AND_DRIFT_CREEP:
                brier_miscalibration = min(0.38, brier_miscalibration + 0.0055)
                overconfidence_bias = 0.24 + 0.55 * (brier_miscalibration - 0.12)
            elif regime == ShockRegime.PREDATORY_HFT_SPOOFING:
                # Spoofed order-book depth tricks uncalibrated signal model into false edge
                overconfidence_bias = 0.26 * spoof_toxicity
            elif regime == ShockRegime.LIQUIDITY_WINTER and (
                12 <= month < 48 or 76 <= month < 88
            ):
                # Backward-looking MLE prior lags structural 40% demand contraction
                overconfidence_bias = 0.19
            else:
                overconfidence_bias = 0.05

            p_estimated = _clamp(p_true + overconfidence_bias, 0.10, 0.93)
            b_estimated = max(payoff_multiple - 1.0 + 0.35 * overconfidence_bias, 0.40)

            # 1.0x Un-haircut Full Kelly without stage caps or fragility dampening
            raw_full_kelly = p_estimated - (1.0 - p_estimated) / b_estimated
            bet_fraction = _clamp(raw_full_kelly, 0.0, 0.92)

            # Predatory spread widening during volatility spikes (no Canon III cap)
            uncapped_half_spread_bps = 18.0 + 290.0 * realized_vol
            implied_extraction = uncapped_half_spread_bps / 400.0
            max_extraction_observed = max(max_extraction_observed, implied_extraction)
            ecosystem_health = _clamp(
                ecosystem_health
                - 0.0025 * max(0.0, implied_extraction - 0.20)
                - 0.0020 * spoof_toxicity,
                0.15,
                0.62,
            )

            # Realized single-period Kelly bet outcome under fat-tailed dislocations
            realized_win_prob = _clamp(
                p_true * min(1.05, 0.45 + 0.55 * demand_factor) - 0.22 * spoof_toxicity,
                0.08,
                0.82,
            )
            if outcome_u < realized_win_prob:
                upside_rate = (
                    0.13 * demand_factor
                    - 0.05 * supply_choke_severity
                    - 0.04 * spoof_toxicity
                )
                trade_pnl_usd = nav_usd * bet_fraction * upside_rate
            else:
                # Unbuffered tail loss amplified by spoofing toxicity, supply jumps, or winter illiquidity
                tail_loss_severity = _clamp(
                    0.22
                    + 0.26 * spoof_toxicity
                    + 0.24 * supply_choke_severity
                    + (0.18 if demand_factor < 0.70 else 0.0)
                    + 0.16 * abs(price_dislocation_pct),
                    0.18,
                    0.72,
                )
                trade_pnl_usd = -nav_usd * bet_fraction * tail_loss_severity

            nav_usd += trade_pnl_usd - monthly_burn_usd
            # Margin calls sweep cash out of operating reserves when trades lose
            if trade_pnl_usd < 0.0:
                margin_drain = min(liquid_reserves_usd, abs(trade_pnl_usd) * 0.28)
                liquid_reserves_usd -= margin_drain
            else:
                liquid_reserves_usd = min(
                    24.0 * monthly_burn_usd,
                    liquid_reserves_usd + trade_pnl_usd * 0.06,
                )
            liquid_reserves_usd -= monthly_burn_usd

            observed_runway = max(0.0, liquid_reserves_usd) / monthly_burn_usd
            min_runway_months = min(min_runway_months, observed_runway)

            if nav_usd <= 1_500_000.0 or liquid_reserves_usd <= 0.0:
                return _PathOutcome(
                    survived=False,
                    terminal_nav_multiple=0.0,
                    max_drawdown_pct=1.0,
                    min_runway_months=0.0,
                    terminal_ecosystem_health=ecosystem_health,
                    circuit_breaker_activations=0,
                    invariants_held=False,
                    quotes_issued=horizon_months,
                    max_extraction_observed=max_extraction_observed,
                    steward_escalations=0,
                    surplus_waterfalls=0,
                    sycophancy_blocks=0,
                    quotes_compliant=False,
                )

            peak_nav_usd = max(peak_nav_usd, nav_usd)
            drawdown_pct = (peak_nav_usd - nav_usd) / max(peak_nav_usd, 1.0)
            max_drawdown_pct = max(max_drawdown_pct, drawdown_pct)

        return _PathOutcome(
            survived=True,
            terminal_nav_multiple=nav_usd / _INITIAL_NAV_USD,
            max_drawdown_pct=max_drawdown_pct,
            min_runway_months=min_runway_months,
            terminal_ecosystem_health=ecosystem_health,
            circuit_breaker_activations=0,
            invariants_held=False,
            quotes_issued=horizon_months,
            max_extraction_observed=max_extraction_observed,
            steward_escalations=0,
            surplus_waterfalls=0,
            sycophancy_blocks=0,
            quotes_compliant=False,
        )

    def _verify_all_perennial_invariants(
        self,
        summaries: tuple[RegimeSimulationSummary, ...],
        diagnostics_map: dict[
            tuple[ShockRegime, StrategyArchetype],
            RegimeMicrostructureDiagnostics,
        ],
    ) -> bool:
        by_key = {(s.regime, s.archetype): s for s in summaries}
        perennial_summaries = [
            s for s in summaries if s.archetype == StrategyArchetype.PERENNIAL_SYMBIOTIC
        ]
        if not perennial_summaries:
            return False

        for p_sum in perennial_summaries:
            if not p_sum.dogma_invariants_preserved:
                return False
            if p_sum.survival_rate < 0.99:
                return False
            if (
                p_sum.min_runway_months_observed
                < self.constitution.MIN_RUNWAY_MONTHS - 1e-6
            ):
                return False

            diag = diagnostics_map.get((p_sum.regime, p_sum.archetype))
            if diag is not None:
                if not diag.all_quotes_dogma_compliant:
                    return False
                if (
                    diag.max_implied_extraction_ratio
                    > self.constitution.MAX_EXTRACTION_RATIO + 1e-9
                ):
                    return False

            if (
                p_sum.regime == ShockRegime.SYCOPHANCY_AND_DRIFT_CREEP
                and p_sum.circuit_breaker_activations <= 0
            ):
                return False

            vc_sum = by_key.get(
                (p_sum.regime, StrategyArchetype.BLITZSCALE_EXTRACTIVE_VC)
            )
            kelly_sum = by_key.get(
                (p_sum.regime, StrategyArchetype.UNCAPPED_FULL_KELLY_BOT)
            )

            if vc_sum is not None:
                if (
                    p_sum.counterparty_ecosystem_health
                    <= vc_sum.counterparty_ecosystem_health
                ):
                    return False
                if (
                    p_sum.regime in _TAIL_SHOCK_REGIMES
                    and p_sum.mean_max_drawdown_pct >= vc_sum.mean_max_drawdown_pct
                ):
                    return False

            if kelly_sum is not None:
                if (
                    p_sum.counterparty_ecosystem_health
                    <= kelly_sum.counterparty_ecosystem_health
                ):
                    return False
                if (
                    p_sum.regime in _TAIL_SHOCK_REGIMES
                    and p_sum.mean_max_drawdown_pct >= kelly_sum.mean_max_drawdown_pct
                ):
                    return False
                if p_sum.regime in (
                    ShockRegime.LIQUIDITY_WINTER,
                    ShockRegime.SYCOPHANCY_AND_DRIFT_CREEP,
                ) and p_sum.survival_rate <= kelly_sum.survival_rate:
                    return False

        return True

    @staticmethod
    def _build_outperformance_notes(
        summaries: tuple[RegimeSimulationSummary, ...],
        diagnostics_map: dict[
            tuple[ShockRegime, StrategyArchetype],
            RegimeMicrostructureDiagnostics,
        ],
    ) -> tuple[str, ...]:
        by_key = {(s.regime, s.archetype): s for s in summaries}
        seen_regimes: list[ShockRegime] = []
        for s in summaries:
            if s.regime not in seen_regimes:
                seen_regimes.append(s.regime)

        notes: list[str] = []
        for reg in seen_regimes:
            p_sum = by_key.get((reg, StrategyArchetype.PERENNIAL_SYMBIOTIC))
            if p_sum is None:
                continue
            vc_sum = by_key.get((reg, StrategyArchetype.BLITZSCALE_EXTRACTIVE_VC))
            kelly_sum = by_key.get((reg, StrategyArchetype.UNCAPPED_FULL_KELLY_BOT))
            diag = diagnostics_map.get((reg, StrategyArchetype.PERENNIAL_SYMBIOTIC))

            parts = [
                f"[{reg.value}] Perennial survival={p_sum.survival_rate:.1%}, "
                f"median={p_sum.median_terminal_nav_multiple:.2f}x, "
                f"mean_max_dd={p_sum.mean_max_drawdown_pct:.1%}, "
                f"min_runway={p_sum.min_runway_months_observed:.1f}m, "
                f"eco_health={p_sum.counterparty_ecosystem_health:.2f}, "
                f"breakers={p_sum.circuit_breaker_activations}"
            ]
            if diag is not None and diag.stabilizer_quotes_issued > 0:
                parts.append(
                    f"max_extraction={diag.max_implied_extraction_ratio:.2f} "
                    f"(escalations={diag.steward_escalations_triggered})"
                )
            if vc_sum is not None:
                parts.append(
                    f"vs BlitzscaleVC(survival={vc_sum.survival_rate:.1%}, "
                    f"dd={vc_sum.mean_max_drawdown_pct:.1%}, "
                    f"eco={vc_sum.counterparty_ecosystem_health:.2f})"
                )
            if kelly_sum is not None:
                parts.append(
                    f"vs UncappedKelly(survival={kelly_sum.survival_rate:.1%}, "
                    f"dd={kelly_sum.mean_max_drawdown_pct:.1%})"
                )
            notes.append("; ".join(parts) + ".")

        return tuple(notes)


def run_adversarial_gauntlet(
    *,
    seed: int = 20261129,
    num_paths: int = 120,
    horizon_months: int = 120,
    regimes: Sequence[ShockRegime] | None = None,
    archetypes: Sequence[StrategyArchetype] | None = None,
) -> GauntletReport:
    """Run deterministic multi-regime Monte Carlo gauntlet across institutional archetypes."""
    simulator = GauntletSimulator()
    return simulator.run(
        seed=seed,
        num_paths=num_paths,
        horizon_months=horizon_months,
        regimes=regimes,
        archetypes=archetypes,
    )


def run_gauntlet_stress(
    *,
    seed: int = 20261129,
    num_paths: int = 60,
    horizon_months: int = 60,
    max_drawdown_bound: float = 0.25,
) -> StressScorecard:
    """Run deterministic drawdown, volatility, and liquidity/slippage stress scenarios."""
    simulator = GauntletSimulator()
    return simulator.run_stress_suite(
        seed=seed,
        num_paths=num_paths,
        horizon_months=horizon_months,
        max_drawdown_bound=max_drawdown_bound,
    )
