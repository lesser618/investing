"""Verification suite for Perennial v2.1: WAL, atomic JSON, cohort_artifacts, snapshot, stress, and workbench."""

from __future__ import annotations

from contextlib import redirect_stdout
from http.client import HTTPResponse
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from perennial.cli import main as cli_main
from perennial.ledger import EpistemicLedger, atomic_write_json
from perennial.models import BlindPrior, GuildCell, SealPhase, StressScenarioKind
from perennial.simulation import run_gauntlet_stress
from perennial.vault import InstitutionalVault, verify_cohort_snapshot
from perennial.workbench import create_workbench_server


def _run_cli(argv: list[str]) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = cli_main(argv)
    return rc, buf.getvalue()


def _make_prior(participant_type: str, prob: float) -> BlindPrior:
    return BlindPrior.create(
        participant_id=(
            "bot.signal_cartographer.v1"
            if participant_type == "agent"
            else "human.scout_robotics.01"
        ),
        participant_type=participant_type,
        guild=GuildCell.FRONTIER_CARTOGRAPHY,
        success_probability=prob,
        confidence=0.80,
        primary_thesis="Independent v2.1 Cohort 001 verification thesis.",
        top_risks=("Dielectric packaging bottleneck", "Calibration test bay queue"),
        falsification_criteria=(
            "Fewer than 3 regional machine integrators adopt open specs in 180 days.",
        ),
    )


def _http_get(base_url: str, path: str, *, origin: str | None = None) -> tuple[int, str]:
    headers: dict[str, str] = {"Connection": "close"}
    if origin is not None:
        headers["Origin"] = origin
    req = Request(f"{base_url}{path}", headers=headers, method="GET")
    try:
        resp: HTTPResponse
        with urlopen(req, timeout=10.0) as resp:
            return resp.status, resp.read().decode("utf-8")
    except HTTPError as err:
        raw = err.read().decode("utf-8")
        err.close()
        return err.code, raw


class TestCohort001V21(unittest.TestCase):
    def test_sqlite_wal_atomic_json_and_cohort_artifacts_table(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)
            ledger_path = tmp / "ledger.sqlite3"
            with EpistemicLedger(ledger_path) as ledger:
                self.assertEqual(ledger.journal_mode, "wal")

            json_path = tmp / "nested" / "atomic_test.json"
            written = atomic_write_json(json_path, {"b": 2, "a": 1})
            self.assertEqual(written, json_path)
            self.assertEqual(json.loads(json_path.read_text(encoding="utf-8")), {"a": 1, "b": 2})
            leftovers = [p for p in json_path.parent.iterdir() if p.name.endswith(".tmp")]
            self.assertEqual(leftovers, [])

            vault_path = tmp / "vault.sqlite3"
            with InstitutionalVault(vault_path) as vault:
                self.assertEqual(vault.journal_mode, "wal")
                art1 = vault.record_cohort_artifact(
                    artifact_id="cohort_001:scout_bundle:01",
                    cohort_id="cohort_001",
                    artifact_kind="redacted_scout_bundle",
                    payload={"packet_count": 3, "redacted": True},
                    redacted=True,
                )
                art1_repeat = vault.record_cohort_artifact(
                    artifact_id="cohort_001:scout_bundle:01",
                    cohort_id="cohort_001",
                    artifact_kind="redacted_scout_bundle",
                    payload={"packet_count": 3, "redacted": True},
                    redacted=True,
                )
                self.assertEqual(art1["artifact_sha256"], art1_repeat["artifact_sha256"])
                self.assertEqual(art1["ledger_entry_hash"], art1_repeat["ledger_entry_hash"])

            with InstitutionalVault(vault_path) as vault_reopened:
                artifacts = vault_reopened.list_cohort_artifacts(cohort_id="cohort_001")
                self.assertEqual(len(artifacts), 1)
                fetched = vault_reopened.get_cohort_artifact("cohort_001:scout_bundle:01")
                self.assertEqual(fetched["payload"], {"packet_count": 3, "redacted": True})
                chain_ok, _ = vault_reopened.ledger.verify_chain_integrity()
                self.assertTrue(chain_ok)

    def test_gauntlet_stress_scenarios_and_drawdown_bound_verdicts(self) -> None:
        sc_pass_a = run_gauntlet_stress(
            seed=20261129,
            num_paths=20,
            horizon_months=36,
            max_drawdown_bound=0.25,
        )
        sc_pass_b = run_gauntlet_stress(
            seed=20261129,
            num_paths=20,
            horizon_months=36,
            max_drawdown_bound=0.25,
        )
        self.assertEqual(sc_pass_a, sc_pass_b)
        self.assertEqual(sc_pass_a.overall_verdict, "PASS")
        self.assertTrue(sc_pass_a.all_passed)
        kinds = {s.scenario for s in sc_pass_a.scenarios}
        self.assertEqual(
            kinds,
            {
                StressScenarioKind.DRAWDOWN_SHOCK,
                StressScenarioKind.VOLATILITY_SPIKE,
                StressScenarioKind.LIQUIDITY_SLIPPAGE_CRUNCH,
            },
        )

        rc_pass, out_pass = _run_cli(
            [
                "gauntlet",
                "--stress",
                "--num-paths",
                "15",
                "--horizon-months",
                "24",
                "--max-drawdown-bound",
                "0.25",
                "--json",
            ]
        )
        self.assertEqual(rc_pass, 0)
        payload_pass = json.loads(out_pass)
        self.assertEqual(payload_pass["stress_scorecard"]["overall_verdict"], "PASS")

        rc_fail, out_fail = _run_cli(
            [
                "gauntlet",
                "--stress",
                "--num-paths",
                "15",
                "--horizon-months",
                "24",
                "--max-drawdown-bound",
                "0.005",
                "--json",
            ]
        )
        self.assertEqual(rc_fail, 1)
        payload_fail = json.loads(out_fail)
        self.assertEqual(payload_fail["stress_scorecard"]["overall_verdict"], "FAIL")
        self.assertFalse(payload_fail["stress_scorecard"]["all_passed"])
        self.assertTrue(
            any(
                "observed_max_drawdown_pct" in " ".join(sc["breach_reasons"])
                for sc in payload_fail["stress_scorecard"]["scenarios"]
            )
        )

    def test_snapshot_export_redaction_determinism_and_offline_replay_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)
            db_path = tmp / "cohort001.sqlite3"
            out_a = tmp / "snapshot_a.json"
            out_b = tmp / "snapshot_b.json"

            with InstitutionalVault(db_path) as vault:
                vault.commit_sealed_prior(
                    proposal_id="prop-v21-unrevealed",
                    niche_id="robotics_harmonic_bearing_metrology",
                    prior=_make_prior("agent", 0.7123),
                    salt="secret-agent-salt",
                )

            rc1, exp1_out = _run_cli(
                [
                    "snapshot",
                    "--db",
                    str(db_path),
                    "--out",
                    str(out_a),
                    "--num-paths",
                    "15",
                    "--horizon-months",
                    "24",
                    "--json",
                ]
            )
            self.assertEqual(rc1, 0)
            rc2, exp2_out = _run_cli(
                [
                    "snapshot",
                    "--db",
                    str(db_path),
                    "--out",
                    str(out_b),
                    "--num-paths",
                    "15",
                    "--horizon-months",
                    "24",
                    "--json",
                ]
            )
            self.assertEqual(rc2, 0)

            exp1 = json.loads(exp1_out)
            exp2 = json.loads(exp2_out)
            self.assertEqual(exp1["bundle_sha256"], exp2["bundle_sha256"])

            raw_bundle = out_a.read_text(encoding="utf-8")
            self.assertEqual(raw_bundle, out_b.read_text(encoding="utf-8"))
            self.assertNotIn("0.7123", raw_bundle)
            self.assertNotIn("secret-agent-salt", raw_bundle)
            self.assertNotIn("Independent v2.1 Cohort 001 verification thesis.", raw_bundle)

            bundle = json.loads(raw_bundle)
            self.assertEqual(bundle["cohort_id"], "cohort_001")
            self.assertTrue(bundle["redacted"])
            self.assertEqual(set(bundle["section_hashes"]), {"ingest_sha256", "vault_seals_sha256", "gauntlet_sha256"})
            self.assertGreaterEqual(bundle["ingest"]["observations_collected"], 6)
            self.assertEqual(len(bundle["sealed_priors"]), 1)
            self.assertEqual(
                bundle["sealed_priors"][0]["phase"],
                SealPhase.AWAITING_COUNTERPARTY.value,
            )
            self.assertIsNone(bundle["sealed_priors"][0]["revealed_agent_prior"])
            self.assertEqual(
                bundle["gauntlet"]["stress_scorecard"]["overall_verdict"], "PASS"
            )

            # Verify cohort_artifacts recorded the snapshot bundle.
            with InstitutionalVault(db_path) as vault_check:
                arts = vault_check.list_cohort_artifacts(
                    cohort_id="cohort_001", artifact_kind="cohort_snapshot_bundle"
                )
                self.assertEqual(len(arts), 1)

            # CLI --verify passes cleanly.
            rc_ver, ver_out = _run_cli(["snapshot", "--verify", str(out_a), "--json"])
            self.assertEqual(rc_ver, 0)
            ver_json = json.loads(ver_out)
            self.assertEqual(ver_json["verdict"], "PASS")
            self.assertTrue(ver_json["hash_match"])
            self.assertTrue(ver_json["redaction_valid"])
            self.assertTrue(ver_json["offline_replay_valid"])

            # Tampering fails verification.
            tampered_path = tmp / "snapshot_tampered.json"
            tampered = json.loads(raw_bundle)
            tampered["cohort_id"] = "cohort_999"
            tampered_path.write_text(json.dumps(tampered), encoding="utf-8")
            rc_bad, bad_out = _run_cli(
                ["snapshot", "--verify", str(tampered_path), "--json"]
            )
            self.assertEqual(rc_bad, 1)
            bad_json = json.loads(bad_out)
            self.assertEqual(bad_json["verdict"], "FAIL")
            self.assertFalse(bad_json["hash_match"])

            # Unredacted prior leak fails redaction verification even if hash is recomputed.
            leaked = json.loads(raw_bundle)
            leaked["sealed_priors"][0]["revealed_agent_prior"] = {
                "success_probability": 0.7123
            }
            verify_leak = verify_cohort_snapshot(leaked, replay_offline=False)
            self.assertFalse(verify_leak["verified"])
            self.assertFalse(verify_leak["redaction_valid"])

    def test_workbench_cohort_summary_endpoint_and_zero_cdn_panel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "workbench_v21.sqlite3"
            with InstitutionalVault(db_path) as vault:
                vault.commit_sealed_prior(
                    proposal_id="prop-ui-01",
                    niche_id="robotics_harmonic_bearing_metrology",
                    prior=_make_prior("agent", 0.6942),
                )
            rc_g, _ = _run_cli(
                [
                    "gauntlet",
                    "--stress",
                    "--db",
                    str(db_path),
                    "--num-paths",
                    "10",
                    "--horizon-months",
                    "24",
                    "--json",
                ]
            )
            self.assertEqual(rc_g, 0)
            snap_out = Path(tmp_dir) / "ui_snapshot.json"
            rc_s, snap_raw = _run_cli(
                [
                    "snapshot",
                    "--db",
                    str(db_path),
                    "--out",
                    str(snap_out),
                    "--num-paths",
                    "10",
                    "--horizon-months",
                    "24",
                    "--json",
                ]
            )
            self.assertEqual(rc_s, 0)
            snap_bundle_sha = json.loads(snap_raw)["bundle_sha256"]

            with InstitutionalVault(db_path) as vault:
                server = create_workbench_server(vault=vault, host="127.0.0.1", port=0)
                host, port = server.server_address[:2]
                base_url = f"http://{host}:{port}"
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    code_html, html_body = _http_get(base_url, "/")
                    self.assertEqual(code_html, 200)
                    self.assertIn("Cohort 001 Summary", html_body)
                    self.assertIn("/api/cohort/summary", html_body)
                    for cdn_marker in ("https://", "http://", "cdn.", "unpkg", "jsdelivr"):
                        self.assertNotIn(cdn_marker, html_body.lower())

                    code_sum, raw_sum = _http_get(base_url, "/api/cohort/summary")
                    self.assertEqual(code_sum, 200)
                    self.assertNotIn("0.6942", raw_sum)
                    summary = json.loads(raw_sum)
                    self.assertEqual(summary["cohort_id"], "cohort_001")
                    self.assertEqual(summary["journal_mode"], "wal")
                    self.assertTrue(summary["redacted"])
                    self.assertEqual(len(summary["sealed_proposals"]), 1)
                    self.assertIsNone(summary["sealed_proposals"][0]["revealed_agent_prior"])
                    self.assertEqual(len(summary["cohort_artifacts"]), 3)
                    self.assertEqual(
                        summary["stress_scorecard"]["overall_verdict"], "PASS"
                    )
                    self.assertTrue(summary["gauntlet_summary"]["all_perennial_invariants_held"])
                    self.assertEqual(len(summary["snapshot_hashes"]["vault_seals_sha256"]), 64)
                    self.assertEqual(
                        summary["snapshot_hashes"]["latest_snapshot_bundle_sha256"],
                        snap_bundle_sha,
                    )
                    self.assertIsNotNone(summary["snapshot_hashes"]["ledger_head_entry_hash"])

                    code_403, _ = _http_get(
                        base_url,
                        "/api/cohort/summary",
                        origin="https://evil.example",
                    )
                    self.assertEqual(code_403, 403)
                finally:
                    server.shutdown()
                    server.server_close()
                    thread.join(timeout=5.0)


if __name__ == "__main__":
    unittest.main()
