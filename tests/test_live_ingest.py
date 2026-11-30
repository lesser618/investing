"""Unit and integration tests for Track A Live Signal Cartography (`perennial.ingest`)."""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from perennial.frameworks.sustainability import SustainabilityEngine
from perennial.ingest import (
    LiveSignalIngestor,
    NicheSignalSynthesizer,
    load_snapshot_observations,
    run_ingestion_pipeline,
)
from perennial.ledger import EpistemicLedger
from perennial.models import (
    LifecycleStage,
    RawSignalObservation,
    SignalSourceKind,
    VerdictStatus,
)


def _mock_live_api_fetcher(
    captured_headers: list[dict[str, str]],
):
    """Build a deterministic mock HTTP fetcher returning realistic API payloads."""

    def _fetcher(url: str, headers: dict[str, str] | None = None) -> Any:
        captured_headers.append(dict(headers or {}))

        if "api.usaspending.gov" in url:
            return json.dumps(
                {
                    "results": [
                        {
                            "agency_id": 97,
                            "abbreviation": "DOD",
                            "agency_name": "Department of Defense",
                            "active_fy": "2026",
                            "active_fq": "4",
                            "obligated_amount": 1_720_000_000_000.0,
                            "budget_authority_amount": 2_240_000_000_000.0,
                        },
                        {
                            "agency_id": 89,
                            "abbreviation": "DOE",
                            "agency_name": "Department of Energy",
                            "active_fy": "2026",
                            "active_fq": "4",
                            "obligated_amount": 77_500_000_000.0,
                            "budget_authority_amount": 123_800_000_000.0,
                        },
                        {
                            "agency_id": 68,
                            "abbreviation": "EPA",
                            "agency_name": "Environmental Protection Agency",
                            "active_fy": "2026",
                            "active_fq": "4",
                            "obligated_amount": 25_800_000_000.0,
                            "budget_authority_amount": 56_700_000_000.0,
                        },
                        {
                            "agency_id": 80,
                            "abbreviation": "NASA",
                            "agency_name": "National Aeronautics and Space Administration",
                            "active_fy": "2026",
                            "active_fq": "4",
                            "obligated_amount": 28_500_000_000.0,
                            "budget_authority_amount": 39_900_000_000.0,
                        },
                    ]
                }
            ).encode("utf-8")

        if "api.fda.gov/device/recall.json" in url:
            return {
                "meta": {"results": {"limit": 5, "total": 3}},
                "results": [
                    {
                        "product_res_number": "Z-0001-2008",
                        "event_date_posted": "2026-10-14",
                        "recalling_firm": "Bio-logic System Corp",
                        "root_cause_description": "Device Design",
                        "product_description": "Telescoping Camera Pole & Positioning Actuator Assembly",
                        "reason_for_recall": "Camera positioning pole assembly may weaken and drift from calibration under cyclic load.",
                        "openfda": {"device_name": "Robotic Positioning Mast"},
                    },
                    {
                        "product_res_number": "Z-0001-2007",
                        "event_date_posted": "2026-10-19",
                        "recalling_firm": "GE Precision Implants",
                        "root_cause_description": "Process control",
                        "product_description": "Titanium Anterior Cervical Post LPBF Subassembly",
                        "reason_for_recall": "Laser weld defect and titanium powder oxygen embrittlement between post body and screw.",
                        "openfda": {"device_name": "Cervical Titanium Implant"},
                    },
                    {
                        "product_res_number": "Z-0001-2009",
                        "event_date_posted": "2026-11-02",
                        "recalling_firm": "AquaPure Skid Controls",
                        "root_cause_description": "Component design",
                        "product_description": "Ultrapure Water Filtration Diaphragm Valve & Pressure Module",
                        "reason_for_recall": "Valve seal elastomer degradation caused unmonitored sterile filtration pressure excursion.",
                        "openfda": {"device_name": "Water Purification Skid"},
                    },
                ],
            }

        if "api.github.com/search/repositories" in url:
            if "topic:ethercat" in url:
                return {
                    "total_count": 1,
                    "incomplete_results": False,
                    "items": [
                        {
                            "full_name": "suda-morris/FreeECAT",
                            "html_url": "https://github.com/suda-morris/FreeECAT",
                            "description": "EtherCAT Slave and IgH Master open hardware and deterministic servo stack",
                            "stargazers_count": 65,
                            "forks_count": 32,
                            "open_issues_count": 5,
                            "pushed_at": "2019-04-12T11:41:38Z",
                            "updated_at": "2026-11-16T06:36:17Z",
                        }
                    ],
                }
            if "topic:gcode" in url:
                return {
                    "total_count": 1,
                    "incomplete_results": False,
                    "items": [
                        {
                            "full_name": "open-am/lpbf-gcode-acoustic-verifier",
                            "html_url": "https://github.com/open-am/lpbf-gcode-acoustic-verifier",
                            "description": "Open multi-laser LPBF G-code scan-vector parser and spatter acoustic tool",
                            "stargazers_count": 112,
                            "forks_count": 41,
                            "open_issues_count": 9,
                            "pushed_at": "2021-02-08T08:15:00Z",
                            "updated_at": "2026-10-01T12:00:00Z",
                        }
                    ],
                }
            if "topic:modbus" in url:
                return {
                    "total_count": 1,
                    "incomplete_results": False,
                    "items": [
                        {
                            "full_name": "ot-commons/modbus-optical-diode-bridge",
                            "html_url": "https://github.com/ot-commons/modbus-optical-diode-bridge",
                            "description": "Deterministic Modbus/DNP3 register sanitizer for municipal SCADA optical diodes",
                            "stargazers_count": 88,
                            "forks_count": 29,
                            "open_issues_count": 7,
                            "pushed_at": "2020-07-19T16:20:00Z",
                            "updated_at": "2026-09-22T09:10:00Z",
                        }
                    ],
                }

        raise URLError(f"Unexpected URL in test mock: {url}")

    return _fetcher


class TestLiveSignalIngestionAndSynthesis(unittest.TestCase):
    def setUp(self) -> None:
        self.telemetry = SustainabilityEngine().default_healthy_telemetry()

    def test_offline_snapshot_pipeline_is_deterministic_and_vetoes_extractive_noise(
        self,
    ) -> None:
        observations = load_snapshot_observations()
        self.assertEqual(len(observations), 10)
        sectors_seen = {obs.sector for obs in observations}
        self.assertEqual(
            sectors_seen,
            {"robotics", "additive_manufacturing", "industrial_grid_water"},
        )

        with EpistemicLedger(":memory:") as ledger:
            report_a = run_ingestion_pipeline(
                live=False,
                telemetry=self.telemetry,
                ledger=ledger,
            )
            report_b = run_ingestion_pipeline(
                live=False,
                telemetry=self.telemetry,
            )

            self.assertEqual(report_a.mode, "offline_snapshot")
            self.assertEqual(report_a.batch_id, report_b.batch_id)
            self.assertEqual(report_a.observations_collected, 10)
            self.assertEqual(report_a.errors, ())
            self.assertEqual(
                [s.niche_id for s in report_a.ranked_scorecards],
                [s.niche_id for s in report_b.ranked_scorecards],
            )

            # 9 regenerative observations deduplicate into 6 domain niches + 1 extractive trap = 7.
            self.assertEqual(len(report_a.candidates_synthesized), 7)
            self.assertEqual(len(report_a.ranked_scorecards), 7)

            candidates_by_id = {
                c.niche_id: c for c in report_a.candidates_synthesized
            }
            approved = [
                s
                for s in report_a.ranked_scorecards
                if s.status == VerdictStatus.APPROVED
            ]
            vetoed = [
                s
                for s in report_a.ranked_scorecards
                if s.status == VerdictStatus.VETOED
            ]
            self.assertEqual(len(approved), 6)
            self.assertEqual(len(vetoed), 1)

            for sc in approved:
                cand = candidates_by_id[sc.niche_id]
                self.assertLessEqual(cand.estimated_extraction_ratio, 0.22)
                self.assertGreater(cand.current_tam_musd, 0.0)
                self.assertLessEqual(cand.current_tam_musd, 250.0)
                self.assertGreater(sc.max_position_pct_nav, 0.0)

            germination_cards = [
                s
                for s in approved
                if s.recommended_stage == LifecycleStage.GERMINATION
            ]
            self.assertGreaterEqual(len(germination_cards), 3)

            trap_card = vetoed[0]
            trap_cand = candidates_by_id[trap_card.niche_id]
            self.assertGreater(trap_cand.estimated_extraction_ratio, 0.35)
            self.assertEqual(trap_card.max_position_pct_nav, 0.0)
            self.assertTrue(
                any("Canon III Veto" in r for r in trap_card.veto_reasons)
            )

            valid_chain, event_count = ledger.verify_chain_integrity()
            self.assertTrue(valid_chain)
            self.assertEqual(event_count, 3)
            event_types = [e["event_type"] for e in ledger.list_events()]
            self.assertIn("signal_ingestion_batch", event_types)
            self.assertIn("frontier_niche_scan", event_types)

    def test_offline_sector_subset_filtering(self) -> None:
        report = run_ingestion_pipeline(
            sectors=("robotics",),
            live=False,
            telemetry=self.telemetry,
        )
        self.assertEqual(report.mode, "offline_snapshot")
        self.assertEqual(report.observations_collected, 3)
        self.assertTrue(
            all(c.sector == "robotics" for c in report.candidates_synthesized)
        )
        self.assertTrue(
            all(s.status == VerdictStatus.APPROVED for s in report.ranked_scorecards)
        )

    def test_mocked_http_fetcher_parses_all_three_live_sources(self) -> None:
        captured_headers: list[dict[str, str]] = []
        ingestor = LiveSignalIngestor(
            timeout_seconds=4.5,
            fetcher=_mock_live_api_fetcher(captured_headers),
        )
        observations, mode, errors = ingestor.collect_observations(live=True)

        self.assertEqual(mode, "live")
        self.assertEqual(errors, ())
        self.assertEqual(len(observations), 9)
        self.assertGreaterEqual(len(captured_headers), 5)
        for hdrs in captured_headers:
            self.assertEqual(
                hdrs.get("User-Agent"),
                "Perennial-Institution-Cartographer/1.0",
            )

        kinds = {obs.source_kind for obs in observations}
        self.assertEqual(
            kinds,
            {
                SignalSourceKind.USASPENDING_PROCUREMENT,
                SignalSourceKind.OPENFDA_DEVICE_BOTTLENECK,
                SignalSourceKind.GITHUB_INFRA_STARVATION,
            },
        )

        synthesizer = NicheSignalSynthesizer()
        candidates, ranked = synthesizer.synthesize_and_rank(
            observations,
            telemetry=self.telemetry,
        )
        self.assertEqual(len(candidates), 6)
        self.assertEqual(len(ranked), 6)
        self.assertTrue(
            all(s.status == VerdictStatus.APPROVED for s in ranked)
        )
        # Multi-source clusters (USAspending + openFDA / GitHub) have >= 2 signal sources.
        multi_source_candidates = [
            c for c in candidates if len(c.signal_sources) >= 2
        ]
        self.assertGreaterEqual(len(multi_source_candidates), 3)

    def test_partial_endpoint_rate_limit_retains_live_mode_with_error_log(self) -> None:
        base_fetcher = _mock_live_api_fetcher([])

        def _flaky_fetcher(url: str, headers: dict[str, str] | None = None) -> Any:
            if "api.github.com" in url:
                raise HTTPError(
                    url=url,
                    code=403,
                    msg="API rate limit exceeded",
                    hdrs=None,  # type: ignore[arg-type]
                    fp=None,
                )
            return base_fetcher(url, headers)

        ingestor = LiveSignalIngestor(fetcher=_flaky_fetcher)
        observations, mode, errors = ingestor.collect_observations(live=True)
        self.assertEqual(mode, "live")
        self.assertEqual(len(observations), 6)
        self.assertEqual(len(errors), 1)
        self.assertIn("github_infra_starvation", errors[0])

    def test_total_network_failure_falls_back_gracefully_to_snapshot(self) -> None:
        def _failing_fetcher(url: str, headers: dict[str, str] | None = None) -> Any:
            _ = headers
            if "usaspending" in url:
                raise TimeoutError("USAspending socket timed out after 6.0s")
            raise URLError(f"DNS lookup failed for {url}")

        ingestor = LiveSignalIngestor(fetcher=_failing_fetcher)
        observations, mode, errors = ingestor.collect_observations(live=True)
        self.assertEqual(mode, "offline_fallback")
        self.assertEqual(len(observations), 10)
        self.assertEqual(len(errors), 3)

        with patch(
            "urllib.request.urlopen",
            side_effect=TimeoutError("Simulated total network blackout"),
        ):
            with EpistemicLedger(":memory:") as ledger:
                report = run_ingestion_pipeline(
                    live=True,
                    telemetry=self.telemetry,
                    ledger=ledger,
                    timeout_seconds=1.5,
                )
                self.assertEqual(report.mode, "offline_fallback")
                self.assertEqual(report.observations_collected, 10)
                self.assertEqual(len(report.errors), 3)
                self.assertEqual(len(report.ranked_scorecards), 7)

    def test_synthesizer_deduplicates_duplicate_observations(self) -> None:
        obs_a = RawSignalObservation(
            observation_id="dup-001",
            source_kind=SignalSourceKind.GITHUB_INFRA_STARVATION,
            title="Starved EtherCAT Servo Encoder Conformance Tool",
            sector="robotics",
            source_url="https://github.com/example/ethercat-fsoe",
            observed_at_utc="2026-11-29T18:00:00Z",
            demand_dollars_musd=48.0,
            pain_severity=0.85,
            crowding_estimate=0.14,
            unlockability_estimate=0.90,
            bottleneck_evidence="Maintainer starvation on open EtherCAT FSoE conformance suite.",
        )
        obs_a_clone = RawSignalObservation(
            observation_id="dup-002",
            source_kind=SignalSourceKind.GITHUB_INFRA_STARVATION,
            title="Starved EtherCAT Servo Encoder Conformance Tool",
            sector="robotics",
            source_url="https://github.com/example/ethercat-fsoe",
            observed_at_utc="2026-11-29T18:05:00Z",
            demand_dollars_musd=48.0,
            pain_severity=0.85,
            crowding_estimate=0.14,
            unlockability_estimate=0.90,
            bottleneck_evidence="Maintainer starvation on open EtherCAT FSoE conformance suite.",
        )
        synthesizer = NicheSignalSynthesizer()
        candidates = synthesizer.synthesize_candidates([obs_a, obs_a_clone])
        self.assertEqual(len(candidates), 1)
        self.assertEqual(len(candidates[0].signal_sources), 1)


if __name__ == "__main__":
    unittest.main()
