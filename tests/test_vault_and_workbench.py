"""Automated verification suite for InstitutionalVault and Symbiotic Guild Workbench."""

from __future__ import annotations

import hashlib
from http.client import HTTPResponse
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from perennial.models import (
    STAGE_NAV_CAPS,
    BlindPrior,
    GuildCell,
    LifecycleStage,
    NicheCandidate,
    OrgHealthTelemetry,
    SealPhase,
)
from perennial.vault import InstitutionalVault
from perennial.workbench import create_workbench_server


def _sample_candidate(
    niche_id: str = "substation_solid_state_transformers",
) -> NicheCandidate:
    return NicheCandidate(
        niche_id=niche_id,
        name="Modular Medium-Voltage Solid-State Transformer & Protection Cores",
        sector="Grid Modernization & Power Electronics",
        summary="15kV-class silicon-carbide solid-state transformer modules for municipal microgrids.",
        current_tam_musd=64.0,
        ten_year_upside_multiple=28.0,
        unmet_pain_intensity=0.89,
        incumbent_crowding_index=0.14,
        coordination_unlockability=0.86,
        estimated_extraction_ratio=0.14,
        positive_externality_score=0.88,
        counterparty_fragility_index=0.31,
        signal_sources=(
            "FERC regional interconnection queue withdrawal filings",
            "APPA municipal distribution procurement addenda",
            "IEEE P3105 working group telemetry minutes",
        ),
        key_bottlenecks=(
            "Sole-source 15kV SiC dielectric packaging foundry queue",
            "26-week NRTL BIL impulse certification test bay backlog",
        ),
    )


def _make_human_prior(prob: float = 0.68) -> BlindPrior:
    return BlindPrior.create(
        participant_id="steward.field_scout_01",
        participant_type="human",
        guild=GuildCell.FRONTIER_CARTOGRAPHY,
        success_probability=prob,
        confidence=0.82,
        primary_thesis=(
            "Municipal cooperative procurement alliances and shared BIL test bays "
            "create durable non-extractive demand pull."
        ),
        top_risks=(
            "State utility commission tariff approval lag",
            "Field commissioning technician training bottleneck",
        ),
        falsification_criteria=(
            "Fewer than two municipal utilities sign open-bushing pilot MOUs within 180 days",
        ),
    )


def _make_agent_prior(prob: float = 0.76) -> BlindPrior:
    return BlindPrior.create(
        participant_id="bot.signal_cartographer.v1",
        participant_type="agent",
        guild=GuildCell.FRONTIER_CARTOGRAPHY,
        success_probability=prob,
        confidence=0.78,
        primary_thesis=(
            "Quantitative NACS screening shows 28x structural upside with low crowding "
            "and high coordination unlockability."
        ),
        top_risks=(
            "15kV SiC module packaging foundry concentration",
            "NRTL certification queue saturation",
        ),
        falsification_criteria=(
            "Effective ecosystem extraction exceeds 0.25 to sustain unit economics",
        ),
    )


def _http_request(
    base_url: str,
    path: str,
    *,
    method: str = "GET",
    body: dict[str, object] | None = None,
) -> tuple[int, str, str]:
    """Perform an HTTP request and return ``(status_code, content_type, raw_body)``."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers: dict[str, str] = {"Connection": "close"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = Request(f"{base_url}{path}", data=data, headers=headers, method=method)
    try:
        resp: HTTPResponse
        with urlopen(req, timeout=10.0) as resp:
            raw = resp.read().decode("utf-8")
            return (resp.status, resp.headers.get("Content-Type", ""), raw)
    except HTTPError as err:
        raw = err.read().decode("utf-8")
        err.close()
        return (err.code, err.headers.get("Content-Type", ""), raw)


class TestInstitutionalVaultAndWorkbench(unittest.TestCase):
    """End-to-end persistence, anti-anchoring redaction, and HTTP workbench tests."""

    def test_persistent_vault_across_close_and_reopen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "nested" / "institution.sqlite3"
            custom_telemetry = OrgHealthTelemetry(
                nav_usd=120_000_000.0,
                liquid_reserves_usd=13_500_000.0,
                monthly_operating_burn_usd=250_000.0,
                trailing_drawdown_pct=0.015,
                human_cognitive_load_index=0.42,
                human_mastery_growth_score=0.84,
                agent_drift_error_budget_used=0.06,
                agent_brier_calibration=0.09,
            )
            candidate = _sample_candidate()
            human_prior = _make_human_prior(0.68)
            agent_prior = _make_agent_prior(0.76)

            # Session 1: Persist telemetry, candidate, and both sealed priors, then close.
            with InstitutionalVault(db_path) as vault1:
                default_tel = vault1.latest_telemetry()
                self.assertGreaterEqual(default_tel.reserve_runway_months, 36.0)

                tel_hash = vault1.save_telemetry(custom_telemetry)
                self.assertEqual(len(tel_hash), 64)
                self.assertEqual(vault1.latest_telemetry(), custom_telemetry)

                upserted = vault1.upsert_candidates([candidate])
                self.assertEqual(upserted, 1)
                self.assertEqual(vault1.list_candidates(), [candidate])

                vault1.commit_sealed_prior(
                    proposal_id="prop-persist-01",
                    niche_id=candidate.niche_id,
                    prior=agent_prior,
                    salt="agent-salt-fixed",
                )
                ready_status = vault1.commit_sealed_prior(
                    proposal_id="prop-persist-01",
                    niche_id=candidate.niche_id,
                    prior=human_prior,
                    salt="human-salt-fixed",
                )
                self.assertEqual(ready_status.phase, SealPhase.READY_TO_REVEAL)
                self.assertIsNone(ready_status.revealed_human_prior)
                self.assertIsNone(ready_status.revealed_agent_prior)

            # Session 2: Reopen, verify pre-deliberation redaction survived, then deliberate.
            with InstitutionalVault(db_path) as vault2:
                self.assertEqual(vault2.latest_telemetry(), custom_telemetry)
                self.assertEqual(vault2.list_candidates(), [candidate])

                pre_reveal = vault2.get_proposal_status("prop-persist-01")
                self.assertEqual(pre_reveal.phase, SealPhase.READY_TO_REVEAL)
                self.assertIsNone(pre_reveal.revealed_human_prior)
                self.assertIsNone(pre_reveal.revealed_agent_prior)

                delib = vault2.reveal_and_deliberate(proposal_id="prop-persist-01")
                self.assertTrue(delib.dual_key_approved)
                self.assertEqual(delib.human_prior, human_prior)
                self.assertEqual(delib.agent_prior, agent_prior)

                # Resolve both pre-registered predictions to verify Brier integration.
                brier_h = vault2.ledger.resolve_prediction(
                    "prop-persist-01:human", True
                )
                brier_a = vault2.ledger.resolve_prediction(
                    "prop-persist-01:agent", True
                )
                self.assertAlmostEqual(brier_h, (0.68 - 1.0) ** 2, places=6)
                self.assertAlmostEqual(brier_a, (0.76 - 1.0) ** 2, places=6)

            # Session 3: Reopen and verify deliberated state, staged position, and SHA-256 chain.
            with InstitutionalVault(db_path) as vault3:
                final_status = vault3.get_proposal_status("prop-persist-01")
                self.assertEqual(final_status.phase, SealPhase.DELIBERATED)
                self.assertEqual(final_status.revealed_human_prior, human_prior)
                self.assertEqual(final_status.revealed_agent_prior, agent_prior)
                self.assertIsNotNone(final_status.deliberation)
                assert final_status.deliberation is not None
                self.assertTrue(final_status.deliberation.dual_key_approved)

                positions = vault3.list_positions()
                self.assertEqual(len(positions), 1)
                pos = positions[0]
                self.assertEqual(pos.niche_id, candidate.niche_id)
                self.assertEqual(pos.dual_key_proposal_id, "prop-persist-01")
                self.assertEqual(pos.stage, LifecycleStage.GERMINATION)
                self.assertLessEqual(
                    pos.allocated_pct_nav,
                    STAGE_NAV_CAPS[LifecycleStage.GERMINATION],
                )
                self.assertAlmostEqual(
                    pos.allocated_usd,
                    round(pos.allocated_pct_nav * custom_telemetry.nav_usd, 2),
                    places=2,
                )

                chain_ok, event_count = vault3.ledger.verify_chain_integrity()
                self.assertTrue(chain_ok)
                self.assertGreaterEqual(event_count, 8)

                summary = vault3.vault_summary()
                self.assertEqual(summary["candidate_count"], 1)
                self.assertEqual(summary["position_count"], 1)
                self.assertEqual(summary["proposals"]["deliberated"], 1)
                self.assertTrue(summary["ledger"]["chain_valid"])
                self.assertIsNotNone(summary["ledger"]["mean_brier_score"])

    def test_strict_redaction_and_anti_anchoring_guards(self) -> None:
        with InstitutionalVault(":memory:") as vault:
            agent_prior = _make_agent_prior(0.74)
            human_prior = _make_human_prior(0.66)

            # Case 1: Only agent has sealed.
            agent_status = vault.commit_sealed_prior(
                proposal_id="prop-agent-only",
                niche_id="uncataloged_spore_niche",
                prior=agent_prior,
                salt="known-salt-123",
            )
            expected_commit = hashlib.sha256(
                f"{agent_prior.prior_hash}:known-salt-123".encode("utf-8")
            ).hexdigest()
            self.assertEqual(agent_status.phase, SealPhase.AWAITING_COUNTERPARTY)
            self.assertTrue(agent_status.agent_committed)
            self.assertFalse(agent_status.human_committed)
            self.assertEqual(agent_status.agent_commitment_hash, expected_commit)
            self.assertIsNone(agent_status.human_commitment_hash)
            self.assertIsNone(agent_status.revealed_agent_prior)
            self.assertIsNone(agent_status.revealed_human_prior)

            fetched_agent = vault.get_proposal_status("prop-agent-only")
            self.assertIsNone(fetched_agent.revealed_agent_prior)
            self.assertIsNone(fetched_agent.revealed_human_prior)

            # Audit log must NOT leak unrevealed probability or unsalted prior_hash.
            events_dump = json.dumps(vault.ledger.list_events())
            self.assertNotIn("0.74", events_dump)
            self.assertNotIn(agent_prior.prior_hash, events_dump)

            with self.assertRaisesRegex(
                ValueError,
                "Cannot reveal and deliberate until both human and agent blind priors are sealed.",
            ):
                vault.reveal_and_deliberate(proposal_id="prop-agent-only")

            # Duplicate agent seal on same proposal is rejected.
            with self.assertRaises(ValueError):
                vault.commit_sealed_prior(
                    proposal_id="prop-agent-only",
                    niche_id="uncataloged_spore_niche",
                    prior=agent_prior,
                )

            # Cross-niche mismatch on same proposal is rejected.
            with self.assertRaises(ValueError):
                vault.commit_sealed_prior(
                    proposal_id="prop-agent-only",
                    niche_id="different_niche",
                    prior=human_prior,
                )

            # Case 2: Only human has sealed on another proposal.
            human_status = vault.commit_sealed_prior(
                proposal_id="prop-human-only",
                niche_id="uncataloged_spore_niche",
                prior=human_prior,
            )
            self.assertEqual(human_status.phase, SealPhase.AWAITING_COUNTERPARTY)
            self.assertTrue(human_status.human_committed)
            self.assertFalse(human_status.agent_committed)
            self.assertIsNone(human_status.revealed_human_prior)
            self.assertIsNone(human_status.revealed_agent_prior)

            with self.assertRaisesRegex(
                ValueError,
                "Cannot reveal and deliberate until both human and agent blind priors are sealed.",
            ):
                vault.reveal_and_deliberate(proposal_id="prop-human-only")

            # Complete prop-agent-only and verify conservative SPORE cap fallback when candidate not in vault.
            both_sealed = vault.commit_sealed_prior(
                proposal_id="prop-agent-only",
                niche_id="uncataloged_spore_niche",
                prior=human_prior,
            )
            self.assertEqual(both_sealed.phase, SealPhase.READY_TO_REVEAL)
            self.assertIsNone(both_sealed.revealed_agent_prior)
            self.assertIsNone(both_sealed.revealed_human_prior)

            delib = vault.reveal_and_deliberate(proposal_id="prop-agent-only")
            self.assertTrue(delib.dual_key_approved)
            positions = vault.list_positions()
            self.assertEqual(len(positions), 1)
            self.assertEqual(positions[0].stage, LifecycleStage.SPORE)
            self.assertEqual(
                positions[0].allocated_pct_nav,
                STAGE_NAV_CAPS[LifecycleStage.SPORE],
            )

            # Case 3: Out-of-band SQLite tampering on salted hash is caught during reveal.
            vault.commit_sealed_prior(
                proposal_id="prop-tamper",
                niche_id="uncataloged_spore_niche",
                prior=agent_prior,
                salt="clean-salt",
            )
            vault.commit_sealed_prior(
                proposal_id="prop-tamper",
                niche_id="uncataloged_spore_niche",
                prior=human_prior,
                salt="clean-human-salt",
            )
            with vault.ledger.connection:
                vault.ledger.connection.execute(
                    "UPDATE sealed_proposals SET agent_commitment_hash = ? WHERE proposal_id = ?",
                    ("f" * 64, "prop-tamper"),
                )
            with self.assertRaisesRegex(ValueError, "Tamper mismatch"):
                vault.reveal_and_deliberate(proposal_id="prop-tamper")

    def test_workbench_http_roundtrip_ephemeral_port(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "workbench.sqlite3"
            with InstitutionalVault(db_path) as vault:
                server = create_workbench_server(
                    vault=vault,
                    host="127.0.0.1",
                    port=0,
                )
                host, bound_port = server.server_address[:2]
                base_url = f"http://{host}:{bound_port}"
                server_thread = threading.Thread(
                    target=server.serve_forever,
                    name="test-workbench-httpd",
                    daemon=True,
                )
                server_thread.start()
                try:
                    # 1. GET / serves self-contained HTML workbench UI.
                    code, ctype, html_body = _http_request(base_url, "/")
                    self.assertEqual(code, 200)
                    self.assertIn("text/html", ctype)
                    self.assertIn("Perennial Symbiotic Guild Workbench", html_body)

                    # 2. GET /api/status returns vault summary + ledger verification.
                    code, ctype, raw_status = _http_request(base_url, "/api/status")
                    self.assertEqual(code, 200)
                    self.assertIn("application/json", ctype)
                    status_json = json.loads(raw_status)
                    self.assertTrue(status_json["chain_valid"])
                    self.assertEqual(status_json["position_count"], 0)

                    # 3. GET /api/candidates auto-seeds from data/seed_niches.json.
                    code, _, raw_cands = _http_request(base_url, "/api/candidates")
                    self.assertEqual(code, 200)
                    cands_json = json.loads(raw_cands)
                    self.assertGreaterEqual(cands_json["count"], 6)
                    self.assertTrue(
                        any(
                            c["niche_id"] == "substation_solid_state_transformers"
                            for c in cands_json["candidates"]
                        )
                    )

                    # 4. POST /api/proposals/agent-seal hides agent probability & thesis!
                    code, _, raw_agent_seal = _http_request(
                        base_url,
                        "/api/proposals/agent-seal",
                        method="POST",
                        body={
                            "proposal_id": "prop-http-001",
                            "niche_id": "substation_solid_state_transformers",
                        },
                    )
                    self.assertEqual(code, 200)
                    self.assertNotIn("success_probability", raw_agent_seal)
                    agent_seal_json = json.loads(raw_agent_seal)
                    self.assertEqual(
                        agent_seal_json["phase"],
                        SealPhase.AWAITING_COUNTERPARTY.value,
                    )
                    self.assertTrue(agent_seal_json["agent_committed"])
                    self.assertFalse(agent_seal_json["human_committed"])
                    self.assertIsNotNone(agent_seal_json["agent_commitment_hash"])
                    self.assertEqual(len(agent_seal_json["agent_commitment_hash"]), 64)
                    self.assertIsNone(agent_seal_json["revealed_agent_prior"])
                    self.assertIsNone(agent_seal_json["revealed_human_prior"])

                    # GET /api/proposals/prop-http-001 also keeps prior redacted.
                    code, _, raw_poll = _http_request(
                        base_url, "/api/proposals/prop-http-001"
                    )
                    self.assertEqual(code, 200)
                    poll_json = json.loads(raw_poll)
                    self.assertIsNone(poll_json["revealed_agent_prior"])

                    # Premature deliberate returns HTTP 400.
                    code, _, raw_early_delib = _http_request(
                        base_url,
                        "/api/proposals/deliberate",
                        method="POST",
                        body={"proposal_id": "prop-http-001"},
                    )
                    self.assertEqual(code, 400)
                    self.assertIn(
                        "Cannot reveal and deliberate",
                        json.loads(raw_early_delib)["error"],
                    )

                    # 5. POST /api/proposals/human-seal advances phase to ready_to_reveal (still redacted!).
                    code, _, raw_human_seal = _http_request(
                        base_url,
                        "/api/proposals/human-seal",
                        method="POST",
                        body={
                            "proposal_id": "prop-http-001",
                            "niche_id": "substation_solid_state_transformers",
                            "success_probability": 0.67,
                            "confidence": 0.80,
                            "primary_thesis": (
                                "Field interviews with municipal power districts confirm "
                                "cooperative bushing standardization readiness."
                            ),
                            "top_risks": [
                                "Municipal procurement board approval latency",
                                "Substation protection relay firmware integration",
                            ],
                            "falsification_criteria": [
                                "Fewer than 2 municipal pilots convert within 6 months",
                            ],
                        },
                    )
                    self.assertEqual(code, 200)
                    human_seal_json = json.loads(raw_human_seal)
                    self.assertEqual(
                        human_seal_json["phase"],
                        SealPhase.READY_TO_REVEAL.value,
                    )
                    self.assertTrue(human_seal_json["human_committed"])
                    self.assertTrue(human_seal_json["agent_committed"])
                    self.assertIsNone(human_seal_json["revealed_human_prior"])
                    self.assertIsNone(human_seal_json["revealed_agent_prior"])

                    # 6. POST /api/proposals/deliberate reveals priors, approves Dual-Key, and stages position.
                    code, _, raw_delib = _http_request(
                        base_url,
                        "/api/proposals/deliberate",
                        method="POST",
                        body={"proposal_id": "prop-http-001"},
                    )
                    self.assertEqual(code, 200)
                    delib_json = json.loads(raw_delib)
                    self.assertTrue(delib_json["dual_key_approved"])
                    self.assertFalse(delib_json["sycophancy_warning"])
                    self.assertAlmostEqual(
                        delib_json["human_prior"]["success_probability"],
                        0.67,
                        places=4,
                    )
                    self.assertGreater(
                        delib_json["agent_prior"]["success_probability"],
                        0.55,
                    )

                    # Verify PortfolioPosition creation and ledger chain integrity via GET /api/status.
                    code, _, raw_final_status = _http_request(base_url, "/api/status")
                    self.assertEqual(code, 200)
                    final_status = json.loads(raw_final_status)
                    self.assertTrue(final_status["chain_valid"])
                    self.assertEqual(final_status["position_count"], 1)
                    self.assertEqual(
                        final_status["positions"][0]["niche_id"],
                        "substation_solid_state_transformers",
                    )
                    self.assertEqual(
                        final_status["positions"][0]["dual_key_proposal_id"],
                        "prop-http-001",
                    )
                    self.assertEqual(final_status["proposals"]["deliberated"], 1)
                finally:
                    server.shutdown()
                    server.server_close()
                    server_thread.join(timeout=5.0)


if __name__ == "__main__":
    unittest.main()
