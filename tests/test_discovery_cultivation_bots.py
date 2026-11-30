"""End-to-end integration tests for Niche Discovery, Cultivation, Symbiotic Bots, Seed Data, and CLI."""

from __future__ import annotations

from contextlib import redirect_stdout
from dataclasses import replace
import io
import json
from pathlib import Path
import unittest

from perennial import (
    CounterCyclicalStabilizerBot,
    DogmaViolationError,
    EcosystemCultivatorBot,
    EcosystemNode,
    EpistemicLedger,
    LifecycleStage,
    NicheCandidate,
    SignalCartographerBot,
    SupplyChainEdge,
    SustainabilityEngine,
    SustainabilitySentinelBot,
    VerdictStatus,
    default_institutional_bots,
)
from perennial.cli import main as cli_main


REPO_ROOT = Path(__file__).resolve().parents[1]
SEED_DATA_PATH = REPO_ROOT / "data" / "seed_niches.json"


class TestDiscoveryCultivationBotsAndCli(unittest.TestCase):
    def setUp(self) -> None:
        self.raw_seed = json.loads(SEED_DATA_PATH.read_text(encoding="utf-8"))
        self.candidates = [
            NicheCandidate.from_dict(item) for item in self.raw_seed["niches"]
        ]
        self.telemetry = SustainabilityEngine().default_healthy_telemetry()

    def test_all_default_institutional_bots_pass_constitutional_charter(self) -> None:
        with EpistemicLedger(":memory:") as ledger:
            bots = default_institutional_bots(ledger=ledger)
            self.assertEqual(len(bots), 4)
            for bot in bots:
                report = bot.verify_constitutional_charter(self.telemetry)
                self.assertEqual(report.status, VerdictStatus.APPROVED)
            valid, count = ledger.verify_chain_integrity()
            self.assertTrue(valid)
            self.assertEqual(count, 4)

    def test_predatory_bot_execution_raises_dogma_violation_error(self) -> None:
        bad_manifest = replace(
            CounterCyclicalStabilizerBot.default_manifest(),
            bot_id="bot.predatory.hft",
            max_extraction_ratio=0.65,
            prohibits_predatory_spread_widening=False,
        )
        rogue_bot = CounterCyclicalStabilizerBot(manifest=bad_manifest)
        with self.assertRaises(DogmaViolationError):
            rogue_bot.quote_stabilization_band(
                niche_id="substation_solid_state_transformers",
                fundamental_anchor_price=100.0,
                observed_market_price=80.0,
                realized_volatility_pct=0.25,
                current_inventory_units=200.0,
                max_inventory_units=1000.0,
                telemetry=self.telemetry,
            )

    def test_seed_niches_discovery_approves_regenerative_and_vetoes_traps(self) -> None:
        cartographer = SignalCartographerBot()
        ranked = cartographer.scan_and_prepare_dyad_briefs(
            self.candidates,
            telemetry=self.telemetry,
        )
        self.assertEqual(len(ranked), 8)

        by_id = {s.niche_id: s for s in ranked}
        trap_a = by_id["out_of_network_er_billing_rollup_arbitrage"]
        trap_b = by_id["synthetic_seo_ad_click_arbitrage_farms"]
        self.assertEqual(trap_a.status, VerdictStatus.VETOED)
        self.assertEqual(trap_a.max_position_pct_nav, 0.0)
        self.assertEqual(trap_b.status, VerdictStatus.VETOED)
        self.assertEqual(trap_b.max_position_pct_nav, 0.0)

        approved = [s for s in ranked if s.status == VerdictStatus.APPROVED]
        self.assertEqual(len(approved), 6)
        top = approved[0]
        self.assertGreater(top.max_position_pct_nav, 0.0)
        self.assertTrue(len(top.human_field_scout_agenda) >= 1)

        # Agent blind prior generation produces valid SHA-256 commitment
        top_candidate = next(c for c in self.candidates if c.niche_id == top.niche_id)
        prior = cartographer.generate_agent_blind_prior(top_candidate, top)
        self.assertEqual(prior.participant_type, "agent")
        self.assertEqual(len(prior.prior_hash), 64)

    def test_ecosystem_cultivator_distinguishes_fragile_vs_old_growth_ready(self) -> None:
        cultivator = EcosystemCultivatorBot()
        ecosystems = self.raw_seed["sample_ecosystems"]

        # 1. Germination ecosystem with SPOFs should NOT graduate prematurely
        sst_raw = ecosystems["substation_solid_state_transformers"]
        sst_nodes = [EcosystemNode(**n) for n in sst_raw["nodes"]]
        sst_edges = [SupplyChainEdge(**e) for e in sst_raw["edges"]]
        sst_report = cultivator.diagnose_and_cultivate(
            niche_id="substation_solid_state_transformers",
            current_stage=LifecycleStage(sst_raw["current_stage"]),
            nodes=sst_nodes,
            edges=sst_edges,
            telemetry=self.telemetry,
        )
        self.assertGreaterEqual(len(sst_report.single_points_of_failure), 2)
        self.assertFalse(sst_report.ready_for_graduation)

        # 2. Canopy polycentric ecosystem with zero SPOFs & low HHI should graduate to OLD_GROWTH
        pfas_raw = ecosystems["municipal_pfas_electrochemical_mineralization"]
        pfas_nodes = [EcosystemNode(**n) for n in pfas_raw["nodes"]]
        pfas_edges = [SupplyChainEdge(**e) for e in pfas_raw["edges"]]
        pfas_report = cultivator.diagnose_and_cultivate(
            niche_id="municipal_pfas_electrochemical_mineralization",
            current_stage=LifecycleStage(pfas_raw["current_stage"]),
            nodes=pfas_nodes,
            edges=pfas_edges,
            telemetry=self.telemetry,
        )
        self.assertEqual(pfas_report.single_points_of_failure, ())
        self.assertLess(pfas_report.hhi_concentration, 0.25)
        self.assertTrue(pfas_report.ready_for_graduation)
        self.assertEqual(pfas_report.recommended_next_stage, LifecycleStage.OLD_GROWTH)

    def test_countercyclical_stabilizer_dampens_shocks_and_escalates_dislocations(self) -> None:
        stabilizer = CounterCyclicalStabilizerBot()

        # Crash below anchor -> absorbs surplus inventory (+delta), calm regime -> no escalation
        q_crash = stabilizer.quote_stabilization_band(
            niche_id="substation_solid_state_transformers",
            fundamental_anchor_price=100.0,
            observed_market_price=85.0,
            realized_volatility_pct=0.12,
            current_inventory_units=300.0,
            max_inventory_units=1000.0,
            telemetry=self.telemetry,
        )
        self.assertEqual(q_crash.volatility_regime, "calm")
        self.assertGreater(q_crash.buffer_inventory_delta_units, 0.0)
        self.assertGreater(q_crash.market_mid_price, 85.0)
        self.assertTrue(q_crash.dogma_compliant)
        self.assertFalse(q_crash.human_escalation_required)

        # Shortage spike with dislocated volatility -> releases inventory (-delta) & escalates to human steward
        q_spike = stabilizer.quote_stabilization_band(
            niche_id="substation_solid_state_transformers",
            fundamental_anchor_price=100.0,
            observed_market_price=135.0,
            realized_volatility_pct=0.48,
            current_inventory_units=500.0,
            max_inventory_units=1000.0,
            telemetry=self.telemetry,
        )
        self.assertEqual(q_spike.volatility_regime, "dislocated")
        self.assertLess(q_spike.buffer_inventory_delta_units, 0.0)
        self.assertLess(q_spike.market_mid_price, 135.0)
        self.assertLessEqual(
            q_spike.implied_extraction_ratio,
            stabilizer.manifest.max_extraction_ratio,
        )
        self.assertTrue(q_spike.human_escalation_required)

    def test_sentinel_runs_even_during_org_runway_crisis(self) -> None:
        crisis_telemetry = replace(self.telemetry, liquid_reserves_usd=2_250_000.0)  # 10m < 36m
        sentinel = SustainabilitySentinelBot()
        summary = sentinel.run_sanctuary_check(
            telemetry=crisis_telemetry,
            realized_surplus_usd=5_000_000.0,
        )
        self.assertFalse(summary["expansion_ready"])

    def test_all_cli_subcommands_execute_cleanly_in_json_mode(self) -> None:
        commands = [
            ["status", "--surplus-usd", "2500000", "--json"],
            ["audit-dogma", "--simulate-extractive-bot", "--json"],
            ["scan-niches", "--data", str(SEED_DATA_PATH), "--json"],
            ["deliberate", "--data", str(SEED_DATA_PATH), "--json"],
            ["cultivate", "--data", str(SEED_DATA_PATH), "--json"],
            ["simulate-flywheel", "--data", str(SEED_DATA_PATH), "--json"],
        ]
        for argv in commands:
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_main(argv)
            self.assertEqual(rc, 0, msg=f"CLI failed for {argv}")
            parsed = json.loads(buf.getvalue())
            self.assertIsInstance(parsed, dict)


if __name__ == "__main__":
    unittest.main()
