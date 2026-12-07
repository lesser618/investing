"""Release v2.1.0 smoke tests: exports, bundled package data, strict 127.0.0.1, and temp-dir CLI E2E."""

from __future__ import annotations

from importlib import resources
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.error import URLError
from urllib.request import urlopen

import perennial
from perennial.data import resolve_data_path
from perennial.workbench.server import ALLOWED_LOOPBACK_HOSTS

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"


def _pick_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _run_cli_subprocess(
    args: list[str],
    *,
    cwd: Path,
    env: dict[str, str],
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "perennial", *args],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


class TestReleaseV210Smoke(unittest.TestCase):
    """End-to-end release hygiene and package verification for v2.1.0."""

    def test_public_exports_version_and_bundled_package_data(self) -> None:
        self.assertEqual(perennial.__version__, "2.1.0")
        self.assertEqual(ALLOWED_LOOPBACK_HOSTS, frozenset({"127.0.0.1"}))

        expected_exports = (
            "ALLOWED_LOOPBACK_HOSTS",
            "DEFAULT_SECTORS",
            "GauntletReport",
            "GauntletSimulator",
            "IngestionBatchReport",
            "InstitutionalVault",
            "LiveSignalIngestor",
            "NicheSignalSynthesizer",
            "PortfolioPosition",
            "RawSignalObservation",
            "SealPhase",
            "SealedPriorStatus",
            "ShockRegime",
            "SignalSourceKind",
            "StrategyArchetype",
            "StressScenarioKind",
            "StressScenarioVerdict",
            "StressScorecard",
            "atomic_write_json",
            "build_cohort_snapshot",
            "build_redacted_scout_bundle",
            "build_redacted_scout_packets",
            "compute_bundle_sha256",
            "configure_sqlite_connection",
            "create_workbench_server",
            "export_cohort_snapshot",
            "load_snapshot_observations",
            "run_adversarial_gauntlet",
            "run_gauntlet_stress",
            "run_ingestion_pipeline",
            "run_workbench_server",
            "verify_cohort_snapshot",
        )
        for symbol in expected_exports:
            self.assertIn(symbol, perennial.__all__)
            self.assertTrue(hasattr(perennial, symbol), f"Missing export: {symbol}")

        pkg_data = resources.files("perennial.data")
        for filename in ("seed_niches.json", "offline_signal_snapshot.json"):
            res = pkg_data.joinpath(filename)
            self.assertTrue(res.is_file(), f"Missing bundled package data: {filename}")
            self.assertEqual(
                res.read_text(encoding="utf-8"),
                (REPO_ROOT / "data" / filename).read_text(encoding="utf-8"),
            )
            self.assertTrue(resolve_data_path(filename).is_file())

    def test_temp_dir_cli_end_to_end_and_serve_health(self) -> None:
        env = os.environ.copy()
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = (
            f"{SRC_DIR}{os.pathsep}{existing_pp}" if existing_pp else str(SRC_DIR)
        )

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            db_path = tmp_path / "cohort_release.sqlite3"
            scout_path = tmp_path / "scout_packets.json"
            snapshot_path = tmp_path / "cohort_001_snapshot.json"

            # 0. --version
            ver_res = _run_cli_subprocess(["--version"], cwd=tmp_path, env=env)
            self.assertEqual(ver_res.returncode, 0, ver_res.stderr)
            self.assertIn("2.1.0", ver_res.stdout)

            # 1. ingest --offline (verifies bundled snapshot fallback outside repo root)
            ingest_res = _run_cli_subprocess(
                [
                    "ingest",
                    "--offline",
                    "--db",
                    str(db_path),
                    "--scout-packets",
                    "--scout-packet-out",
                    str(scout_path),
                    "--json",
                ],
                cwd=tmp_path,
                env=env,
            )
            self.assertEqual(ingest_res.returncode, 0, ingest_res.stderr)
            ingest_json = json.loads(ingest_res.stdout)
            self.assertEqual(ingest_json["mode"], "offline_snapshot")
            self.assertTrue(ingest_json["redacted"])
            self.assertTrue(ingest_json["ledger_integrity"]["chain_valid"])
            self.assertTrue(scout_path.is_file())

            # 2. vault-seal (agent + human)
            seal_agent = _run_cli_subprocess(
                [
                    "vault-seal",
                    "--db",
                    str(db_path),
                    "--proposal-id",
                    "prop-rel-001",
                    "--niche-id",
                    "robotics_harmonic_bearing_metrology",
                    "--participant-id",
                    "bot.signal_cartographer.v1",
                    "--participant-type",
                    "agent",
                    "--guild",
                    "frontier_cartography",
                    "--probability",
                    "0.6800",
                    "--confidence",
                    "0.7600",
                    "--thesis",
                    "Quant signal scan flags harmonic-drive metrology queue.",
                    "--risk",
                    "Test bench lead-time concentration",
                    "--falsification",
                    "Fewer than 3 robotics integrators sign open metrology charters in 180d.",
                    "--json",
                ],
                cwd=tmp_path,
                env=env,
            )
            self.assertEqual(seal_agent.returncode, 0, seal_agent.stderr)
            self.assertEqual(
                json.loads(seal_agent.stdout)["status"]["phase"],
                "awaiting_counterparty",
            )

            seal_human = _run_cli_subprocess(
                [
                    "vault-seal",
                    "--db",
                    str(db_path),
                    "--proposal-id",
                    "prop-rel-001",
                    "--niche-id",
                    "robotics_harmonic_bearing_metrology",
                    "--participant-id",
                    "human.scout_robotics.01",
                    "--participant-type",
                    "human",
                    "--guild",
                    "epistemic_underwriting",
                    "--probability",
                    "0.7700",
                    "--confidence",
                    "0.8100",
                    "--thesis",
                    "Field interviews confirm regional integrators will co-fund shared rigs.",
                    "--risk",
                    "Calibration lab accreditation lag",
                    "--falsification",
                    "Shared rig utilization stays under 30% after 2 quarters.",
                    "--json",
                ],
                cwd=tmp_path,
                env=env,
            )
            self.assertEqual(seal_human.returncode, 0, seal_human.stderr)
            self.assertEqual(
                json.loads(seal_human.stdout)["status"]["phase"],
                "ready_to_reveal",
            )

            # 3. vault-reveal
            reveal_res = _run_cli_subprocess(
                [
                    "vault-reveal",
                    "--db",
                    str(db_path),
                    "--proposal-id",
                    "prop-rel-001",
                    "--json",
                ],
                cwd=tmp_path,
                env=env,
            )
            self.assertEqual(reveal_res.returncode, 0, reveal_res.stderr)
            reveal_json = json.loads(reveal_res.stdout)
            self.assertTrue(reveal_json["deliberation"]["dual_key_approved"])
            self.assertTrue(reveal_json["ledger_integrity"]["chain_valid"])
            self.assertEqual(len(reveal_json["positions"]), 1)

            # 4. gauntlet --stress
            gauntlet_res = _run_cli_subprocess(
                [
                    "gauntlet",
                    "--stress",
                    "--db",
                    str(db_path),
                    "--num-paths",
                    "10",
                    "--horizon-months",
                    "24",
                    "--max-drawdown-bound",
                    "0.25",
                    "--json",
                ],
                cwd=tmp_path,
                env=env,
            )
            self.assertEqual(gauntlet_res.returncode, 0, gauntlet_res.stderr)
            gauntlet_json = json.loads(gauntlet_res.stdout)
            self.assertTrue(gauntlet_json["all_perennial_invariants_held"])
            self.assertEqual(gauntlet_json["stress_scorecard"]["overall_verdict"], "PASS")

            # 5. snapshot export + offline verify
            snap_res = _run_cli_subprocess(
                [
                    "snapshot",
                    "--db",
                    str(db_path),
                    "--out",
                    str(snapshot_path),
                    "--verify",
                    str(snapshot_path),
                    "--num-paths",
                    "10",
                    "--horizon-months",
                    "24",
                    "--json",
                ],
                cwd=tmp_path,
                env=env,
            )
            self.assertEqual(snap_res.returncode, 0, snap_res.stderr)
            snap_json = json.loads(snap_res.stdout)
            self.assertTrue(snap_json["redacted"])
            self.assertTrue(snap_json["verification"]["verified"])
            self.assertEqual(snap_json["verification"]["verdict"], "PASS")

            # Strict 127.0.0.1 rejection on non-127.0.0.1 host
            bad_serve = _run_cli_subprocess(
                ["serve", "--db", str(db_path), "--host", "::1", "--json"],
                cwd=tmp_path,
                env=env,
            )
            self.assertEqual(bad_serve.returncode, 2)
            self.assertIn("error", json.loads(bad_serve.stdout))

            # 6. serve 127.0.0.1 + GET /api/health
            port = _pick_loopback_port()
            proc = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "perennial",
                    "serve",
                    "--db",
                    str(db_path),
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                ],
                cwd=str(tmp_path),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            try:
                health_payload: dict[str, object] | None = None
                deadline = time.monotonic() + 10.0
                while time.monotonic() < deadline:
                    if proc.poll() is not None:
                        _, err = proc.communicate(timeout=2)
                        self.fail(f"Workbench exited early ({proc.returncode}): {err}")
                    try:
                        with urlopen(
                            f"http://127.0.0.1:{port}/api/health", timeout=2.0
                        ) as resp:
                            self.assertEqual(resp.status, 200)
                            health_payload = json.loads(resp.read().decode("utf-8"))
                            break
                    except (URLError, OSError):
                        time.sleep(0.1)

                self.assertIsNotNone(health_payload, "Timed out waiting for /api/health")
                assert health_payload is not None
                self.assertEqual(health_payload["status"], "ok")
                self.assertEqual(health_payload["version"], "2.1.0")
                self.assertEqual(health_payload["host"], "127.0.0.1")
                self.assertEqual(health_payload["port"], port)
                self.assertEqual(health_payload["journal_mode"], "wal")
                self.assertTrue(health_payload["chain_valid"])

                with urlopen(
                    f"http://127.0.0.1:{port}/api/cohort/summary", timeout=3.0
                ) as resp:
                    self.assertEqual(resp.status, 200)
                    cohort_summary = json.loads(resp.read().decode("utf-8"))
                    self.assertEqual(cohort_summary["journal_mode"], "wal")
                    self.assertTrue(cohort_summary["redacted"])
            finally:
                proc.terminate()
                try:
                    proc.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.communicate(timeout=5)


if __name__ == "__main__":
    unittest.main()
