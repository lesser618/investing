"""Counter-Cyclical Buffer Stabilizer Bot (Canon III, IV & V).

Paired with a human ``Market Structure Steward`` in ``GuildCell.MARKET_NURSERY``,
this bot quotes two-sided physical/clearing buffer liquidity anchored toward
fundamental reproduction cost so nascent industrial producers and buyer
cooperatives are shielded from boom-bust inventory whipsaws without predatory
spread widening.
"""

from __future__ import annotations

from perennial.bots.base import DogmaCompliantBot
from perennial.dogma import DogmaConstitution
from perennial.ledger import EpistemicLedger
from perennial.models import (
    BotManifest,
    BotRole,
    GuildCell,
    OrgHealthTelemetry,
    StabilizationQuote,
)

_SPREAD_BPS_PER_EXTRACTION_UNIT = 400.0


class CounterCyclicalStabilizerBot(DogmaCompliantBot):
    """Provides non-predatory counter-cyclical buffer liquidity for niche markets."""

    def __init__(
        self,
        *,
        manifest: BotManifest | None = None,
        constitution: DogmaConstitution | None = None,
        ledger: EpistemicLedger | None = None,
    ) -> None:
        super().__init__(manifest=manifest, constitution=constitution, ledger=ledger)

    @classmethod
    def default_manifest(cls) -> BotManifest:
        """Return the constitutional charter for ``CounterCyclicalStabilizerBot``."""
        return BotManifest(
            bot_id="bot.countercyclical_stabilizer.v1",
            name="Counter-Cyclical Buffer Stabilizer",
            version="1.0.0",
            role=BotRole.COUNTERCYCLICAL_STABILIZER,
            guild=GuildCell.MARKET_NURSERY,
            human_partner_role="Market Structure Steward",
            human_elevation_mechanism=(
                "Automates bounded-spread inventory dampening during routine flow while "
                "escalating structural regime dislocations and warehouse headroom saturation "
                "with full fundamental-anchor diagnostics for human clearinghouse stewardship."
            ),
            agent_elevation_mechanism=(
                "Recalibrates fundamental reproduction-cost anchors and inventory-turn "
                "decay parameters from Market Structure Steward supply-shock reviews and "
                "physical clearinghouse audit feedback."
            ),
            max_extraction_ratio=0.20,
            max_capital_allocation_pct=0.05,
            max_drawdown_circuit_breaker_pct=0.035,
            falsification_triggers=(
                "Realized producer spot-price variance fails to decline relative to unbuffered peer benchmarks over 180 days.",
                "Buffer inventory remains pinned above 85% utilization for more than 45 days, indicating structural anchor miscalibration.",
                "Implied spread extraction ratio approaches constitutional ceiling without commensurate inventory risk absorption.",
            ),
            requires_blind_human_prior=True,
            prohibits_predatory_spread_widening=True,
        )

    def quote_stabilization_band(
        self,
        *,
        niche_id: str,
        fundamental_anchor_price: float,
        observed_market_price: float,
        realized_volatility_pct: float,
        current_inventory_units: float,
        max_inventory_units: float,
        telemetry: OrgHealthTelemetry | None = None,
    ) -> StabilizationQuote:
        """Compute a Dogma-compliant counter-cyclical stabilization quote."""
        self.verify_constitutional_charter(telemetry)

        if fundamental_anchor_price <= 0.0 or observed_market_price <= 0.0:
            raise ValueError(
                "fundamental_anchor_price and observed_market_price must be strictly positive."
            )
        if realized_volatility_pct < 0.0:
            raise ValueError("realized_volatility_pct must be non-negative.")
        if max_inventory_units <= 0.0:
            raise ValueError("max_inventory_units must be strictly positive.")
        if current_inventory_units < 0.0:
            raise ValueError("current_inventory_units must be non-negative.")

        if realized_volatility_pct < 0.15:
            volatility_regime = "calm"
            base_anchor_pull = 0.35
        elif realized_volatility_pct <= 0.35:
            volatility_regime = "stressed"
            base_anchor_pull = 0.50
        else:
            volatility_regime = "dislocated"
            base_anchor_pull = 0.65

        inventory_utilization = min(1.0, current_inventory_units / max_inventory_units)
        remaining_buy_units = max(0.0, max_inventory_units - current_inventory_units)
        remaining_sell_units = min(max_inventory_units, current_inventory_units)

        price_gap = fundamental_anchor_price - observed_market_price
        relative_dislocation = price_gap / fundamental_anchor_price

        if price_gap > 0.0:
            # Market crashed below fundamental anchor: lean upward and absorb surplus inventory.
            directional_headroom = remaining_buy_units / max_inventory_units
            absorption_fraction = min(0.50, abs(relative_dislocation) * 1.25)
            buffer_inventory_delta_units = round(
                remaining_buy_units * absorption_fraction,
                4,
            )
            action_summary = (
                f"absorbing +{buffer_inventory_delta_units:.2f} surplus units into buffer"
            )
        elif price_gap < 0.0:
            # Shortage spiked price above fundamental anchor: lean downward and release buffer stock.
            directional_headroom = remaining_sell_units / max_inventory_units
            release_fraction = min(0.50, abs(relative_dislocation) * 1.25)
            buffer_inventory_delta_units = -round(
                remaining_sell_units * release_fraction,
                4,
            )
            action_summary = (
                f"releasing {buffer_inventory_delta_units:.2f} buffer units to relieve scarcity"
            )
        else:
            directional_headroom = 1.0
            buffer_inventory_delta_units = 0.0
            action_summary = "holding neutral buffer inventory at fundamental equilibrium"

        effective_anchor_weight = min(0.85, base_anchor_pull * directional_headroom)
        market_mid_price = round(
            observed_market_price + effective_anchor_weight * price_gap,
            4,
        )

        # Compute non-predatory carrying-cost half-spread capped strictly by manifest extraction limit.
        uncapped_half_spread_bps = 18.0 + 130.0 * realized_volatility_pct
        max_allowed_half_spread_bps = (
            self.manifest.max_extraction_ratio * _SPREAD_BPS_PER_EXTRACTION_UNIT
        )
        if self.manifest.prohibits_predatory_spread_widening:
            half_spread_bps = round(
                min(uncapped_half_spread_bps, max_allowed_half_spread_bps),
                2,
            )
        else:
            half_spread_bps = round(uncapped_half_spread_bps, 2)

        implied_extraction_ratio = round(
            half_spread_bps / _SPREAD_BPS_PER_EXTRACTION_UNIT,
            4,
        )
        spread_fraction = half_spread_bps / 10_000.0
        bid_price = round(market_mid_price * (1.0 - spread_fraction), 4)
        ask_price = round(market_mid_price * (1.0 + spread_fraction), 4)

        dogma_compliant = (
            self.manifest.prohibits_predatory_spread_widening
            and implied_extraction_ratio <= self.manifest.max_extraction_ratio + 1e-9
        )
        human_escalation_required = (
            volatility_regime == "dislocated"
            or inventory_utilization >= 0.80
            or not dogma_compliant
        )

        escalation_note = (
            " Escalated to human Market Structure Steward for structural review."
            if human_escalation_required
            else " Routine autonomous dampening within guild band."
        )
        explanation = (
            f"Regime={volatility_regime} (vol={realized_volatility_pct:.1%}, "
            f"utilization={inventory_utilization:.1%}): fair mid {market_mid_price:.4f} "
            f"leans {effective_anchor_weight:.1%} from spot {observed_market_price:.4f} "
            f"toward anchor {fundamental_anchor_price:.4f} ({action_summary}; "
            f"half-spread capped at {half_spread_bps:.1f} bps, "
            f"implied extraction={implied_extraction_ratio:.3f} <= "
            f"{self.manifest.max_extraction_ratio:.3f}).{escalation_note}"
        )

        quote = StabilizationQuote(
            niche_id=niche_id,
            market_mid_price=market_mid_price,
            volatility_regime=volatility_regime,
            bid_price=bid_price,
            ask_price=ask_price,
            half_spread_bps=half_spread_bps,
            buffer_inventory_delta_units=buffer_inventory_delta_units,
            implied_extraction_ratio=implied_extraction_ratio,
            dogma_compliant=dogma_compliant,
            human_escalation_required=human_escalation_required,
            explanation=explanation,
        )

        if self.ledger is not None:
            self.ledger.record_event(
                "countercyclical_stabilization_quote",
                niche_id,
                quote.to_dict(),
            )

        return quote
