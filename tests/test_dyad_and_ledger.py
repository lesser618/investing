"""Unit tests for Blind-First Human-Agent DyadicEngine and SHA-256 EpistemicLedger."""

from __future__ import annotations

from dataclasses import replace
import unittest

from perennial.collaboration import DyadicEngine
from perennial.frameworks import SustainabilityEngine
from perennial.ledger import EpistemicLedger
from perennial.models import BlindPrior, GuildCell


class TestDyadAndLedger(unittest.TestCase):
    def setUp(self) -> None:
        self.dyad = DyadicEngine()
        self.telemetry = SustainabilityEngine().default_healthy_telemetry()

    def _make_priors(
        self,
        *,
        h_prob: float = 0.72,
        a_prob: float = 0.63,
        same_risks: bool = False,
    ) -> tuple[BlindPrior, BlindPrior]:
        h_risks = (
            ("Founder succession bottleneck", "Municipal procurement cycle delay")
            if not same_risks
            else ("Shared generic risk",)
        )
        a_risks = (
            ("Specialty alloy single-foundry concentration", "Working-capital 65d receivable lag")
            if not same_risks
            else ("Shared generic risk",)
        )
        human = BlindPrior.create(
            participant_id="steward-maya",
            participant_type="human",
            guild=GuildCell.EPISTEMIC_UNDERWRITING,
            success_probability=h_prob,
            confidence=0.80,
            primary_thesis="Direct interviews with 9 utility maintenance leads confirm acute transformer backlog.",
            top_risks=h_risks,
            falsification_criteria=(
                "Fewer than 3 municipal utilities sign binding pilot LOIs within 90 days.",
                "Remanufactured core loss exceeds DOE efficiency spec by >4%.",
            ),
        )
        agent = BlindPrior.create(
            participant_id="bot-cartographer-01",
            participant_type="agent",
            guild=GuildCell.EPISTEMIC_UNDERWRITING,
            success_probability=a_prob,
            confidence=0.75,
            primary_thesis="FERC filing delays + grain-oriented steel import spreads show 4.2sd bottleneck.",
            top_risks=a_risks,
            falsification_criteria=(
                "Lead-time spread compresses below 16 weeks before capital deployment.",
                "Gross unit margin after scrap recovery drops below 22%.",
            ),
        )
        return human, agent

    def test_constructive_divergence_ratifies_dual_key(self) -> None:
        human, agent = self._make_priors(h_prob=0.72, a_prob=0.63)
        result = self.dyad.deliberate(
            proposal_id="prop-001",
            niche_id="grid-transformer-reman",
            human_prior=human,
            agent_prior=agent,
            telemetry=self.telemetry,
        )
        self.assertTrue(result.dual_key_approved)
        self.assertFalse(result.sycophancy_warning)
        self.assertGreater(result.epistemic_diversity_bonus, 0.03)
        self.assertGreater(result.bilateral_elevation_score, 75.0)
        self.assertTrue(len(result.human_elevation_tasks) >= 2)
        self.assertTrue(len(result.agent_calibration_tasks) >= 2)

    def test_sycophancy_and_high_divergence_hold_approval(self) -> None:
        # 1. Sycophantic near-zero divergence
        h_sync, a_sync = self._make_priors(h_prob=0.70, a_prob=0.705, same_risks=True)
        res_sync = self.dyad.deliberate(
            proposal_id="prop-sync",
            niche_id="grid-transformer-reman",
            human_prior=h_sync,
            agent_prior=a_sync,
            telemetry=self.telemetry,
        )
        self.assertTrue(res_sync.sycophancy_warning)
        self.assertFalse(res_sync.dual_key_approved)

        # 2. High epistemic split (> 0.25) triggers field reconciliation rather than naive averaging
        h_split, a_split = self._make_priors(h_prob=0.86, a_prob=0.52)
        res_split = self.dyad.deliberate(
            proposal_id="prop-split",
            niche_id="grid-transformer-reman",
            human_prior=h_split,
            agent_prior=a_split,
            telemetry=self.telemetry,
        )
        self.assertFalse(res_split.dual_key_approved)
        self.assertIn("divergence", res_split.rationale)

    def test_prior_hash_tampering_rejected(self) -> None:
        human, agent = self._make_priors()
        tampered_agent = replace(agent, success_probability=0.92)
        with self.assertRaises(ValueError):
            self.dyad.deliberate(
                proposal_id="prop-tamper",
                niche_id="grid-transformer-reman",
                human_prior=human,
                agent_prior=tampered_agent,
            )

    def test_epistemic_ledger_hash_chain_and_brier_calibration(self) -> None:
        human, agent = self._make_priors()
        delib = self.dyad.deliberate(
            proposal_id="prop-ledger-1",
            niche_id="grid-transformer-reman",
            human_prior=human,
            agent_prior=agent,
            telemetry=self.telemetry,
        )

        with EpistemicLedger(":memory:") as ledger:
            h1 = ledger.record_deliberation(delib)
            self.assertEqual(len(h1), 64)

            ledger.record_prediction(
                prediction_id="pred-h-1",
                participant_id="steward-maya",
                participant_type="human",
                niche_id="grid-transformer-reman",
                predicted_probability=0.80,
                thesis="3 pilot LOIs within 90 days",
            )
            ledger.record_prediction(
                prediction_id="pred-a-1",
                participant_id="bot-cartographer-01",
                participant_type="agent",
                niche_id="grid-transformer-reman",
                predicted_probability=0.70,
                thesis="Transformer backlog remains >16 weeks",
            )

            err_h = ledger.resolve_prediction("pred-h-1", True)
            err_a = ledger.resolve_prediction("pred-a-1", True)
            self.assertAlmostEqual(err_h, 0.04, places=6)
            self.assertAlmostEqual(err_a, 0.09, places=6)
            self.assertAlmostEqual(ledger.compute_brier_score("steward-maya") or 0.0, 0.04, places=6)
            self.assertAlmostEqual(ledger.compute_brier_score() or 0.0, 0.065, places=6)

            valid, count = ledger.verify_chain_integrity()
            self.assertTrue(valid)
            self.assertEqual(count, 5)

            # Out-of-band SQL mutation must break SHA-256 chain integrity verification
            ledger.connection.execute(
                "UPDATE audit_events SET subject_id = 'tampered' WHERE seq = 2"
            )
            ledger.connection.commit()
            valid_after, _ = ledger.verify_chain_integrity()
            self.assertFalse(valid_after)


if __name__ == "__main__":
    unittest.main()
