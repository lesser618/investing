"""Unit tests for DogmaConstitution and SustainabilityEngine (Canons I, III, IV, VI, VII)."""

from __future__ import annotations

from dataclasses import replace
import unittest

from perennial.dogma import DogmaConstitution
from perennial.frameworks import SustainabilityEngine
from perennial.models import (
    STAGE_NAV_CAPS,
    BotManifest,
    BotRole,
    CanonId,
    GuildCell,
    LifecycleStage,
    VerdictStatus,
)


class TestDogmaAndSustainability(unittest.TestCase):
    def setUp(self) -> None:
        self.constitution = DogmaConstitution()
        self.sustainability = SustainabilityEngine(self.constitution)
        self.healthy = self.sustainability.default_healthy_telemetry()

    def _valid_manifest(self) -> BotManifest:
        return BotManifest(
            bot_id="bot-cartographer-01",
            name="Frontier Signal Cartographer",
            version="1.0.0",
            role=BotRole.SIGNAL_CARTOGRAPHER,
            guild=GuildCell.FRONTIER_CARTOGRAPHY,
            human_partner_role="Field Ethnographer & Domain Scout",
            human_elevation_mechanism=(
                "Synthesizes fragmented patent, procurement, and tariff anomalies into "
                "targeted shop-floor interview agendas."
            ),
            agent_elevation_mechanism=(
                "Ingests ground-truth operator failure modes and resolved Brier outcomes "
                "from field scouts to recalibrate structural weights."
            ),
            max_extraction_ratio=0.18,
            max_capital_allocation_pct=0.025,
            max_drawdown_circuit_breaker_pct=0.02,
            falsification_triggers=(
                "Customer unit-cost reduction fails to exceed 15% after 6 months of pilot deployment.",
                "Two or more independent suppliers exit due to negative working-capital margin.",
            ),
            requires_blind_human_prior=True,
            prohibits_predatory_spread_widening=True,
        )

    def test_healthy_org_telemetry_approved(self) -> None:
        report = self.constitution.audit_org_sustainability(self.healthy)
        self.assertEqual(report.status, VerdictStatus.APPROVED)
        self.assertEqual(report.violations, ())
        self.assertGreaterEqual(report.sustainability_score, 80.0)
        ready, blockers = self.sustainability.evaluate_expansion_readiness(self.healthy)
        self.assertTrue(ready)
        self.assertEqual(blockers, ())

    def test_runway_breach_triggers_canon_i_veto(self) -> None:
        low_runway = replace(self.healthy, liquid_reserves_usd=4_500_000.0)  # 20 months < 36
        report = self.constitution.audit_org_sustainability(low_runway)
        self.assertEqual(report.status, VerdictStatus.VETOED)
        canons = {v.canon for v in report.violations if v.severity == "hard_veto"}
        self.assertIn(CanonId.CANON_I_SUSTAINABILITY_FLOOR, canons)

        # Safe Kelly sizing must immediately drop to 0.0 when org telemetry is vetoed
        alloc = self.constitution.compute_safe_kelly_allocation(
            win_probability=0.75,
            payoff_multiple=20.0,
            fragility_index=0.10,
            stage=LifecycleStage.GERMINATION,
            telemetry=low_runway,
        )
        self.assertEqual(alloc, 0.0)

    def test_cognitive_overload_and_agent_drift_veto(self) -> None:
        overloaded = replace(
            self.healthy,
            human_cognitive_load_index=0.84,
            agent_drift_error_budget_used=0.26,
        )
        report = self.constitution.audit_org_sustainability(overloaded)
        self.assertEqual(report.status, VerdictStatus.VETOED)
        canon_iv_vetoes = [
            v for v in report.violations
            if v.canon == CanonId.CANON_IV_SYMBIOTIC_DYAD and v.severity == "hard_veto"
        ]
        self.assertEqual(len(canon_iv_vetoes), 2)

    def test_extractive_rubber_stamp_bot_is_vetoed(self) -> None:
        predatory = replace(
            self._valid_manifest(),
            bot_id="bot-predatory-arb",
            max_extraction_ratio=0.55,
            prohibits_predatory_spread_widening=False,
            human_elevation_mechanism="None",
            falsification_triggers=("Only one trigger",),
        )
        report = self.constitution.audit_bot_manifest(predatory, self.healthy)
        self.assertEqual(report.status, VerdictStatus.VETOED)
        violated_canons = {v.canon for v in report.violations}
        self.assertIn(CanonId.CANON_III_CULTIVATION_OVER_EXTRACTION, violated_canons)
        self.assertIn(CanonId.CANON_IV_SYMBIOTIC_DYAD, violated_canons)
        self.assertIn(CanonId.CANON_VI_EPISTEMIC_HONESTY, violated_canons)

    def test_valid_bot_manifest_approved(self) -> None:
        report = self.constitution.audit_bot_manifest(self._valid_manifest(), self.healthy)
        self.assertEqual(report.status, VerdictStatus.APPROVED)
        self.assertEqual(report.violations, ())
        self.assertGreater(report.sustainability_score, 75.0)

    def test_safe_kelly_respects_stage_caps_and_negative_edge(self) -> None:
        for stage, cap in STAGE_NAV_CAPS.items():
            alloc = self.constitution.compute_safe_kelly_allocation(
                win_probability=0.90,
                payoff_multiple=30.0,
                fragility_index=0.05,
                stage=stage,
                telemetry=self.healthy,
            )
            self.assertGreater(alloc, 0.0)
            self.assertLessEqual(alloc, cap)

        zero_edge = self.constitution.compute_safe_kelly_allocation(
            win_probability=0.10,
            payoff_multiple=2.0,
            fragility_index=0.20,
            stage=LifecycleStage.SPORE,
            telemetry=self.healthy,
        )
        self.assertEqual(zero_edge, 0.0)

    def test_canon_vii_surplus_waterfall_conservation(self) -> None:
        surplus = 12_500_000.0
        dist = self.sustainability.allocate_surplus(
            realized_surplus_usd=surplus,
            telemetry=self.healthy,
        )
        total = (
            dist.reserve_replenishment_usd
            + dist.human_agent_elevation_usd
            + dist.open_commons_reinvestment_usd
            + dist.frontier_niche_seed_pool_usd
        )
        self.assertAlmostEqual(total, surplus, places=6)
        self.assertAlmostEqual(dist.reserve_replenishment_usd, 0.20 * surplus, places=6)

        # When reserves sit below 42 months target, priority 1 tops up reserves first
        depleted = replace(self.healthy, liquid_reserves_usd=8_100_000.0)  # 36m < 42m target ($9.45M)
        dist_topup = self.sustainability.allocate_surplus(
            realized_surplus_usd=4_000_000.0,
            telemetry=depleted,
        )
        self.assertAlmostEqual(dist_topup.reserve_replenishment_usd, 1_350_000.0, places=6)
        total_topup = (
            dist_topup.reserve_replenishment_usd
            + dist_topup.human_agent_elevation_usd
            + dist_topup.open_commons_reinvestment_usd
            + dist_topup.frontier_niche_seed_pool_usd
        )
        self.assertAlmostEqual(total_topup, 4_000_000.0, places=6)


if __name__ == "__main__":
    unittest.main()
