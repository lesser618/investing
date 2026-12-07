"""Verification suite for Sharp upgrade: Cohort 001 CLI parity, WIP cap, redaction, and loopback hardening."""

from __future__ import annotations

from contextlib import redirect_stdout
from http.client import HTTPResponse
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from perennial.cli import main as cli_main
from perennial.ingest import build_redacted_scout_packets, run_ingestion_pipeline
from perennial.models import BlindPrior, GuildCell, SealPhase
from perennial.vault import InstitutionalVault
from perennial.vault.state_vault import MAX_ACTIVE_DOSSIERS
from perennial.workbench import create_workbench_server


def _make_prior(participant_type: str, prob: float) -> BlindPrior:
    return BlindPrior.create(
        participant_id=(
            "bot.signal_cartographer.v1"
            if participant_type == "agent"
            else "human.scout_gridwater.03"
        ),
        participant_type=participant_type,
        guild=GuildCell.FRONTIER_CARTOGRAPHY,
        success_probability=prob,
        confidence=0.78,
        primary_thesis="Independent field and telemetry thesis for Cohort 001 verification.",
        top_risks=("Dielectric packaging queue", "Certification bay backlog"),
        falsification_criteria=("Fewer than 3 utilities sign open-bushing MOUs in 180 days.",),
    )


def _run_cli(argv: list[str]) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = cli_main(argv)
    return rc, buf.getvalue()


def _http_call(
    base_url: str,
    path: str,
    *,
    method: str = "GET",
    body: dict[str, object] | None = None,
    origin: str | None = None,
) -> tuple[int, str]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers: dict[str, str] = {"Connection": "close"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if origin is not None:
        headers["Origin"] = origin
    req = Request(f"{base_url}{path}", data=data, headers=headers, method=method)
    try:
        resp: HTTPResponse
        with urlopen(req, timeout=10.0) as resp:
            return resp.status, resp.read().decode("utf-8")
    except HTTPError as err:
        raw = err.read().decode("utf-8")
        err.close()
        return err.code, raw


class TestCohort001SharpUpgrade(unittest.TestCase):
    def test_max_active_dossiers_wip_cap_allows_counterparty_and_frees_after_deliberation(
        self,
    ) -> None:
        self.assertEqual(MAX_ACTIVE_DOSSIERS, 3)
        agent_prior = _make_prior("agent", 0.67)
        human_prior = _make_prior("human", 0.75)

        with InstitutionalVault(":memory:") as vault:
            for idx in range(1, 4):
                st = vault.commit_sealed_prior(
                    proposal_id=f"prop-c001-0{idx}",
                    niche_id=f"niche_{idx}",
                    prior=agent_prior,
                )
                self.assertEqual(st.phase, SealPhase.AWAITING_COUNTERPARTY)

            # Opening a 4th undeliberated proposal is blocked.
            with self.assertRaisesRegex(ValueError, "WIP cap"):
                vault.commit_sealed_prior(
                    proposal_id="prop-c001-04",
                    niche_id="niche_4",
                    prior=agent_prior,
                )

            # Counterparty seals on the existing 3 proposals are allowed.
            for idx in range(1, 4):
                st = vault.commit_sealed_prior(
                    proposal_id=f"prop-c001-0{idx}",
                    niche_id=f"niche_{idx}",
                    prior=human_prior,
                )
                self.assertEqual(st.phase, SealPhase.READY_TO_REVEAL)

            # Deliberating one proposal frees a WIP slot for a 4th proposal.
            delib = vault.reveal_and_deliberate(proposal_id="prop-c001-01")
            self.assertTrue(delib.dual_key_approved)

            fourth = vault.commit_sealed_prior(
                proposal_id="prop-c001-04",
                niche_id="niche_4",
                prior=agent_prior,
            )
            self.assertEqual(fourth.phase, SealPhase.AWAITING_COUNTERPARTY)

    def test_workbench_loopback_host_and_origin_enforcement(self) -> None:
        with InstitutionalVault(":memory:") as vault:
            for bad_host in ("0.0.0.0", "::1", "localhost", "192.168.1.5", ""):
                with self.assertRaises(ValueError):
                    create_workbench_server(vault=vault, host=bad_host, port=0)

            server = create_workbench_server(vault=vault, host="127.0.0.1", port=0)
            host, port = server.server_address[:2]
            base_url = f"http://{host}:{port}"
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                # Missing Origin is allowed; /api/health reports strict 127.0.0.1 liveness.
                h_code, h_raw = _http_call(base_url, "/api/health")
                self.assertEqual(h_code, 200)
                h_json = json.loads(h_raw)
                self.assertEqual(h_json["status"], "ok")
                self.assertEqual(h_json["host"], "127.0.0.1")
                self.assertTrue(h_json["chain_valid"])

                code, _ = _http_call(base_url, "/api/status")
                self.assertEqual(code, 200)

                # Loopback Origins are allowed.
                for ok_origin in (f"http://127.0.0.1:{port}", "http://[::1]:8765"):
                    code, _ = _http_call(base_url, "/api/status", origin=ok_origin)
                    self.assertEqual(code, 200)

                # Non-loopback Origins are rejected with HTTP 403 on GET and POST.
                for bad_origin in (
                    "https://evil.example",
                    "http://192.168.1.25:8765",
                    "http://127.0.0.1.evil.example",
                    "null",
                ):
                    get_code, get_raw = _http_call(
                        base_url, "/api/status", origin=bad_origin
                    )
                    self.assertEqual(get_code, 403)
                    self.assertIn("Forbidden", json.loads(get_raw)["error"])

                    post_code, _ = _http_call(
                        base_url,
                        "/api/seed",
                        method="POST",
                        body={},
                        origin=bad_origin,
                    )
                    self.assertEqual(post_code, 403)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5.0)

    def test_ingest_cli_redacted_scout_packets_and_db_persistence(self) -> None:
        report = run_ingestion_pipeline(live=False)
        packets = build_redacted_scout_packets(report)
        self.assertGreaterEqual(len(packets), 3)
        for pkt in packets:
            self.assertIn("human_field_scout_agenda", pkt)
            self.assertIn("signal_sources", pkt)
            self.assertNotIn("nacs_score", pkt)
            self.assertNotIn("asymmetry_component", pkt)

        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "cohort_001.sqlite3"
            out_path = Path(tmp_dir) / "scout_packets.json"
            rc, stdout = _run_cli(
                [
                    "ingest",
                    "--offline",
                    "--db",
                    str(db_path),
                    "--scout-packets",
                    "--scout-packet-out",
                    str(out_path),
                    "--json",
                ]
            )
            self.assertEqual(rc, 0)
            self.assertTrue(out_path.is_file())
            file_raw = out_path.read_text(encoding="utf-8")

            for text in (stdout, file_raw):
                for forbidden in (
                    "nacs_score",
                    "asymmetry_component",
                    "cultivatability_component",
                    "resilience_potential_component",
                    "success_probability",
                    "max_position_pct_nav",
                    "ten_year_upside_multiple",
                ):
                    self.assertNotIn(forbidden, text)

            parsed_out = json.loads(file_raw)
            self.assertTrue(parsed_out["redacted"])
            self.assertGreaterEqual(len(parsed_out["scout_packets"]), 3)

            with InstitutionalVault(db_path) as vault:
                self.assertEqual(
                    len(vault.list_candidates()),
                    len(report.candidates_synthesized),
                )
                chain_ok, _ = vault.ledger.verify_chain_integrity()
                self.assertTrue(chain_ok)

    def test_cli_vault_seal_reveal_gauntlet_and_serve_parity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "vault_cli.sqlite3"
            rc, _ = _run_cli(["ingest", "--offline", "--db", str(db_path), "--json"])
            self.assertEqual(rc, 0)

            rc, agent_out = _run_cli(
                [
                    "vault-seal",
                    "--db",
                    str(db_path),
                    "--proposal-id",
                    "prop-c001-gridwater-01",
                    "--niche-id",
                    "grid_substation_sf6_free_interrupters",
                    "--participant-id",
                    "bot.signal_cartographer.v1",
                    "--participant-type",
                    "agent",
                    "--guild",
                    "frontier_cartography",
                    "--probability",
                    "0.6750",
                    "--confidence",
                    "0.7200",
                    "--thesis",
                    "Quantitative docket scan shows 30-month substation switchgear queue.",
                    "--risk",
                    "Sole-source 15kV SiC packaging queue",
                    "--falsification",
                    "Fewer than 3 utilities accept open bushing footprints within 180 days.",
                    "--json",
                ]
            )
            self.assertEqual(rc, 0)
            self.assertNotIn("0.675", agent_out)
            agent_payload = json.loads(agent_out)
            self.assertEqual(
                agent_payload["status"]["phase"],
                SealPhase.AWAITING_COUNTERPARTY.value,
            )

            rc, human_out = _run_cli(
                [
                    "vault-seal",
                    "--db",
                    str(db_path),
                    "--proposal-id",
                    "prop-c001-gridwater-01",
                    "--niche-id",
                    "grid_substation_sf6_free_interrupters",
                    "--participant-id",
                    "human.scout_gridwater.03",
                    "--participant-type",
                    "human",
                    "--guild",
                    "epistemic_underwriting",
                    "--probability",
                    "0.7600",
                    "--confidence",
                    "0.8000",
                    "--thesis",
                    "Onsite utility superintendent interviews confirm co-funding appetite.",
                    "--risk",
                    "Relay technician retraining friction",
                    "--falsification",
                    "Fewer than 3 public-power utilities sign pilot charters by Q1.",
                    "--json",
                ]
            )
            self.assertEqual(rc, 0)
            self.assertNotIn("0.76", human_out)
            human_payload = json.loads(human_out)
            self.assertEqual(
                human_payload["status"]["phase"],
                SealPhase.READY_TO_REVEAL.value,
            )

            rc, reveal_out = _run_cli(
                [
                    "vault-reveal",
                    "--db",
                    str(db_path),
                    "--proposal-id",
                    "prop-c001-gridwater-01",
                    "--json",
                ]
            )
            self.assertEqual(rc, 0)
            reveal_payload = json.loads(reveal_out)
            self.assertTrue(reveal_payload["deliberation"]["dual_key_approved"])
            self.assertTrue(reveal_payload["ledger_integrity"]["chain_valid"])
            self.assertEqual(len(reveal_payload["positions"]), 1)

        rc, gauntlet_out = _run_cli(
            ["gauntlet", "--num-paths", "20", "--horizon-months", "36", "--json"]
        )
        self.assertEqual(rc, 0)
        gauntlet_payload = json.loads(gauntlet_out)
        self.assertTrue(gauntlet_payload["all_perennial_invariants_held"])
        self.assertEqual(len(gauntlet_payload["summaries"]), 15)

        for bad_cli_host in ("0.0.0.0", "::1", "localhost"):
            rc_bad_serve, bad_serve_out = _run_cli(
                ["serve", "--host", bad_cli_host, "--json"]
            )
            self.assertEqual(rc_bad_serve, 2)
            self.assertIn("error", json.loads(bad_serve_out))

        with patch("perennial.cli.run_workbench_server") as mock_serve:
            rc_serve, _ = _run_cli(
                ["serve", "--db", "data/cohort.sqlite", "--host", "127.0.0.1", "--port", "9001"]
            )
            self.assertEqual(rc_serve, 0)
            mock_serve.assert_called_once_with(
                db_path="data/cohort.sqlite",
                host="127.0.0.1",
                port=9001,
            )


if __name__ == "__main__":
    unittest.main()
