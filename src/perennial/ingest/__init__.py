"""Live Public-Domain Signal Cartography & Niche Synthesis Pipeline.

Exports ``LiveSignalIngestor``, ``NicheSignalSynthesizer``,
``load_snapshot_observations``, and ``run_ingestion_pipeline`` for Track A
Frontier Cartography across USAspending, openFDA, and GitHub public APIs.
"""

from __future__ import annotations

from collections.abc import Sequence
import hashlib
from pathlib import Path
from typing import Any

from perennial.ingest.sources import (
    DEFAULT_SECTORS,
    LiveSignalIngestor,
    load_snapshot_observations,
)
from perennial.ingest.synthesizer import NicheSignalSynthesizer
from perennial.ledger import EpistemicLedger
from perennial.models import IngestionBatchReport, OrgHealthTelemetry, VerdictStatus

__all__ = [
    "DEFAULT_SECTORS",
    "LiveSignalIngestor",
    "NicheSignalSynthesizer",
    "build_redacted_scout_bundle",
    "build_redacted_scout_packets",
    "load_snapshot_observations",
    "run_ingestion_pipeline",
]


def run_ingestion_pipeline(
    *,
    sectors: Sequence[str] = (
        "robotics",
        "additive_manufacturing",
        "industrial_grid_water",
    ),
    live: bool = True,
    snapshot_path: str | Path | None = None,
    telemetry: OrgHealthTelemetry | None = None,
    ledger: EpistemicLedger | None = None,
    timeout_seconds: float = 6.0,
) -> IngestionBatchReport:
    """Execute end-to-end public signal ingestion, niche synthesis, and NACS ranking."""
    ingestor = LiveSignalIngestor(
        timeout_seconds=timeout_seconds,
        snapshot_path=snapshot_path,
    )
    observations, mode, errors = ingestor.collect_observations(
        sectors=sectors,
        live=live,
    )

    synthesizer = NicheSignalSynthesizer(ledger=ledger)
    candidates, ranked_scorecards = synthesizer.synthesize_and_rank(
        observations,
        telemetry=telemetry,
        ledger=ledger,
    )

    source_counts: dict[str, int] = {}
    for obs in observations:
        kind_key = str(obs.source_kind.value)
        source_counts[kind_key] = source_counts.get(kind_key, 0) + 1

    normalized_sectors = [s.strip() for s in sectors if s and s.strip()]
    digest_input = "|".join(
        [mode, ",".join(normalized_sectors)]
        + [obs.observation_id for obs in observations]
    )
    batch_digest = hashlib.sha256(digest_input.encode("utf-8")).hexdigest()[:12]
    batch_id = f"ingest-{mode}-{batch_digest}"

    report = IngestionBatchReport(
        batch_id=batch_id,
        mode=mode,
        observations_collected=len(observations),
        candidates_synthesized=candidates,
        ranked_scorecards=ranked_scorecards,
        source_counts=source_counts,
        errors=errors,
    )

    if ledger is not None:
        approved_ids = [
            s.niche_id
            for s in ranked_scorecards
            if s.status == VerdictStatus.APPROVED
        ]
        vetoed_ids = [
            s.niche_id
            for s in ranked_scorecards
            if s.status == VerdictStatus.VETOED
        ]
        ledger.record_event(
            "signal_ingestion_batch",
            batch_id,
            {
                "batch_id": batch_id,
                "mode": mode,
                "sectors": normalized_sectors,
                "observations_collected": report.observations_collected,
                "candidates_synthesized": len(report.candidates_synthesized),
                "approved_niche_ids": approved_ids,
                "vetoed_niche_ids": vetoed_ids,
                "source_counts": source_counts,
                "errors": list(errors),
            },
        )

    return report


def build_redacted_scout_packets(
    report: IngestionBatchReport,
    *,
    include_conditional: bool = False,
) -> list[dict[str, Any]]:
    """Build anti-anchoring scout field packets with scores, sub-weights, and probabilities stripped."""
    allowed_statuses = (
        {VerdictStatus.APPROVED, VerdictStatus.CONDITIONAL}
        if include_conditional
        else {VerdictStatus.APPROVED}
    )
    candidates_by_id = {c.niche_id: c for c in report.candidates_synthesized}
    packets: list[dict[str, Any]] = []

    for scorecard in report.ranked_scorecards:
        if scorecard.status not in allowed_statuses:
            continue
        candidate = candidates_by_id.get(scorecard.niche_id)
        packets.append(
            {
                "niche_id": scorecard.niche_id,
                "name": scorecard.name,
                "sector": candidate.sector if candidate is not None else "",
                "summary": candidate.summary if candidate is not None else "",
                "status": scorecard.status.value,
                "recommended_stage": scorecard.recommended_stage.value,
                "signal_sources": (
                    list(candidate.signal_sources) if candidate is not None else []
                ),
                "key_bottlenecks": (
                    list(candidate.key_bottlenecks) if candidate is not None else []
                ),
                "human_field_scout_agenda": list(scorecard.human_field_scout_agenda),
            }
        )
    return packets


def build_redacted_scout_bundle(
    report: IngestionBatchReport,
    *,
    include_conditional: bool = False,
) -> dict[str, Any]:
    """Build a complete redacted scout-packet bundle for anti-anchoring Week 1/2 field export."""
    packets = build_redacted_scout_packets(
        report,
        include_conditional=include_conditional,
    )
    return {
        "batch_id": report.batch_id,
        "mode": report.mode,
        "observations_collected": report.observations_collected,
        "source_counts": dict(report.source_counts),
        "errors": list(report.errors),
        "redacted": True,
        "packet_count": len(packets),
        "scout_packets": packets,
    }
