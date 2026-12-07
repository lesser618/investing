"""Deterministic Redacted Cohort 001 Snapshot Export & Offline Replay Verifier.

Exports self-contained, SHA-256 integrity-locked JSON bundles combining:
- Offline-deterministic signal ingestion observations, candidates, and redacted scout packets
- Sealed blind-prior SHA-256 commitments (strictly redacting unrevealed priors & salts)
- Active cultivated portfolio positions & ledger verification summary
- Multi-regime Gauntlet + Stress Scorecard verdicts
- ``bundle_sha256`` canonical digest & full offline-replay verification
"""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from enum import Enum
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from perennial.ingest import (
    build_redacted_scout_packets,
    load_snapshot_observations,
    run_ingestion_pipeline,
)
from perennial.ledger.audit_store import EpistemicLedger, atomic_write_json
from perennial.models import OrgHealthTelemetry, SealPhase
from perennial.simulation.gauntlet import run_adversarial_gauntlet, run_gauntlet_stress
from perennial.vault.state_vault import InstitutionalVault

SNAPSHOT_SCHEMA_VERSION: str = "2.1.0"
_FORBIDDEN_SECRET_KEYS: frozenset[str] = frozenset(
    {"human_salt", "agent_salt", "human_prior_json", "agent_prior_json"}
)


def _to_json_clean(value: Any) -> Any:
    """Recursively convert dataclasses, enums, and numbers into canonical JSON types."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return value
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return _to_json_clean(value.to_dict())
    if is_dataclass(value) and not isinstance(value, type):
        return _to_json_clean(asdict(value))
    if isinstance(value, dict):
        return {str(k): _to_json_clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_to_json_clean(v) for v in value]
    return str(value)


def compute_canonical_sha256(value: Any) -> str:
    """Compute canonical SHA-256 hex digest of any JSON-cleanable object."""
    canonical = json.dumps(_to_json_clean(value), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_bundle_sha256(bundle: dict[str, Any]) -> str:
    """Compute canonical SHA-256 digest of a snapshot bundle excluding ``bundle_sha256``."""
    core = {k: v for k, v in bundle.items() if k != "bundle_sha256"}
    return compute_canonical_sha256(core)


def _telemetry_from_dict(raw: dict[str, Any]) -> OrgHealthTelemetry:
    return OrgHealthTelemetry(
        nav_usd=float(raw["nav_usd"]),
        liquid_reserves_usd=float(raw["liquid_reserves_usd"]),
        monthly_operating_burn_usd=float(raw["monthly_operating_burn_usd"]),
        trailing_drawdown_pct=float(raw["trailing_drawdown_pct"]),
        human_cognitive_load_index=float(raw["human_cognitive_load_index"]),
        human_mastery_growth_score=float(raw["human_mastery_growth_score"]),
        agent_drift_error_budget_used=float(raw["agent_drift_error_budget_used"]),
        agent_brier_calibration=float(raw["agent_brier_calibration"]),
    )


def _build_ingest_section(
    *,
    telemetry: OrgHealthTelemetry,
    snapshot_path: str | Path | None,
    vault_candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    observations = load_snapshot_observations(snapshot_path)
    report = run_ingestion_pipeline(
        live=False,
        snapshot_path=snapshot_path,
        telemetry=telemetry,
        ledger=None,
    )
    return _to_json_clean(
        {
            "batch_id": report.batch_id,
            "mode": report.mode,
            "observations_collected": len(observations),
            "source_counts": dict(report.source_counts),
            "observations": [obs.to_dict() for obs in observations],
            "candidates": [c.to_dict() for c in report.candidates_synthesized],
            "vault_candidates": vault_candidates,
            "redacted_scout_packets": build_redacted_scout_packets(report),
        }
    )


def _build_gauntlet_section(
    *,
    seed: int,
    num_paths: int,
    horizon_months: int,
    max_drawdown_bound: float,
) -> dict[str, Any]:
    gauntlet_report = run_adversarial_gauntlet(
        seed=seed,
        num_paths=num_paths,
        horizon_months=horizon_months,
    )
    stress_scorecard = run_gauntlet_stress(
        seed=seed,
        num_paths=num_paths,
        horizon_months=horizon_months,
        max_drawdown_bound=max_drawdown_bound,
    )
    return _to_json_clean(
        {
            "seed": gauntlet_report.seed,
            "num_paths": gauntlet_report.num_paths,
            "horizon_months": gauntlet_report.horizon_months,
            "all_perennial_invariants_held": gauntlet_report.all_perennial_invariants_held,
            "summaries": gauntlet_report.summaries,
            "perennial_outperformance_notes": gauntlet_report.perennial_outperformance_notes,
            "stress_scorecard": stress_scorecard,
        }
    )


def build_cohort_snapshot(
    vault: InstitutionalVault,
    *,
    cohort_id: str = "cohort_001",
    seed: int = 20261129,
    num_paths: int = 30,
    horizon_months: int = 36,
    max_drawdown_bound: float = 0.25,
    snapshot_path: str | Path | None = None,
) -> dict[str, Any]:
    """Assemble a deterministic, anti-anchoring-redacted Cohort JSON bundle."""
    clean_cohort_id = cohort_id.strip()
    if not clean_cohort_id:
        raise ValueError("cohort_id must be a non-empty string.")

    telemetry = vault.latest_telemetry()
    vault_candidates = [c.to_dict() for c in vault.list_candidates()]
    ingest_section = _build_ingest_section(
        telemetry=telemetry,
        snapshot_path=snapshot_path,
        vault_candidates=vault_candidates,
    )

    sealed_priors: list[dict[str, Any]] = []
    for st in vault.list_proposal_statuses():
        if st.phase == SealPhase.DELIBERATED:
            sealed_priors.append(_to_json_clean(st.to_dict()))
        else:
            sealed_priors.append(
                _to_json_clean(
                    {
                        "proposal_id": st.proposal_id,
                        "niche_id": st.niche_id,
                        "phase": st.phase.value,
                        "human_committed": st.human_committed,
                        "agent_committed": st.agent_committed,
                        "human_commitment_hash": st.human_commitment_hash,
                        "agent_commitment_hash": st.agent_commitment_hash,
                        "revealed_human_prior": None,
                        "revealed_agent_prior": None,
                        "deliberation": None,
                    }
                )
            )

    chain_valid, _ = vault.ledger.verify_chain_integrity()
    mean_brier = vault.ledger.compute_brier_score()
    domain_events = [
        evt
        for evt in vault.ledger.list_events(limit=10_000)
        if evt.get("event_type") != "COHORT_ARTIFACT_RECORDED"
    ]
    domain_head_hash = (
        str(domain_events[-1]["entry_hash"])
        if domain_events
        else EpistemicLedger.GENESIS_HASH
    )

    gauntlet_section = _build_gauntlet_section(
        seed=seed,
        num_paths=num_paths,
        horizon_months=horizon_months,
        max_drawdown_bound=max_drawdown_bound,
    )

    section_hashes = {
        "ingest_sha256": compute_canonical_sha256(ingest_section),
        "vault_seals_sha256": compute_canonical_sha256(sealed_priors),
        "gauntlet_sha256": compute_canonical_sha256(gauntlet_section),
    }

    bundle_core: dict[str, Any] = _to_json_clean(
        {
            "schema_version": SNAPSHOT_SCHEMA_VERSION,
            "cohort_id": clean_cohort_id,
            "deterministic": True,
            "redacted": True,
            "replay_params": {
                "seed": seed,
                "num_paths": num_paths,
                "horizon_months": horizon_months,
                "max_drawdown_bound": round(max_drawdown_bound, 4),
            },
            "telemetry": telemetry.to_dict(),
            "ingest": ingest_section,
            "sealed_priors": sealed_priors,
            "positions": [p.to_dict() for p in vault.list_positions()],
            "ledger": {
                "chain_valid": chain_valid,
                "mean_brier_score": mean_brier,
                "sealed_event_count": len(domain_events),
                "domain_head_entry_hash": domain_head_hash,
            },
            "gauntlet": gauntlet_section,
            "section_hashes": section_hashes,
        }
    )
    bundle_core["bundle_sha256"] = compute_bundle_sha256(bundle_core)
    return bundle_core


def export_cohort_snapshot(
    vault: InstitutionalVault,
    *,
    out_path: str | Path | None = None,
    cohort_id: str = "cohort_001",
    seed: int = 20261129,
    num_paths: int = 30,
    horizon_months: int = 36,
    max_drawdown_bound: float = 0.25,
    snapshot_path: str | Path | None = None,
    record_artifact: bool = True,
) -> tuple[dict[str, Any], Path | None]:
    """Build, record in ``cohort_artifacts``, and optionally atomically write snapshot JSON."""
    bundle = build_cohort_snapshot(
        vault,
        cohort_id=cohort_id,
        seed=seed,
        num_paths=num_paths,
        horizon_months=horizon_months,
        max_drawdown_bound=max_drawdown_bound,
        snapshot_path=snapshot_path,
    )
    if record_artifact:
        vault.record_cohort_artifact(
            artifact_id=f"{bundle['cohort_id']}:snapshot:{bundle['bundle_sha256'][:12]}",
            cohort_id=bundle["cohort_id"],
            artifact_kind="cohort_snapshot_bundle",
            payload=bundle,
            redacted=True,
        )
    written_path: Path | None = None
    if out_path is not None:
        written_path = atomic_write_json(out_path, bundle, indent=2, sort_keys=True)
    return bundle, written_path


def _check_redaction(bundle: dict[str, Any]) -> list[str]:
    """Validate strict anti-anchoring redaction across sealed priors and scout packets."""
    errors: list[str] = []
    if bundle.get("redacted") is not True:
        errors.append("Bundle 'redacted' flag must be True.")

    serialized_all = json.dumps(bundle, sort_keys=True)
    for forbidden_key in _FORBIDDEN_SECRET_KEYS:
        if f'"{forbidden_key}"' in serialized_all:
            errors.append(f"Bundle leaks forbidden secret key {forbidden_key!r}.")

    for idx, proposal in enumerate(bundle.get("sealed_priors", ())):
        if not isinstance(proposal, dict):
            errors.append(f"sealed_priors[{idx}] must be an object.")
            continue
        phase = str(proposal.get("phase", ""))
        if phase != SealPhase.DELIBERATED.value:
            for hidden_field in (
                "revealed_human_prior",
                "revealed_agent_prior",
                "deliberation",
            ):
                if proposal.get(hidden_field) is not None:
                    errors.append(
                        f"Unrevealed proposal {proposal.get('proposal_id')!r} leaks {hidden_field!r}."
                    )
            prop_blob = json.dumps(proposal, sort_keys=True)
            for leak_token in ('"success_probability"', '"primary_thesis"', '"prior_hash"'):
                if leak_token in prop_blob:
                    errors.append(
                        f"Unrevealed proposal {proposal.get('proposal_id')!r} leaks {leak_token}."
                    )

    ingest = bundle.get("ingest", {})
    for idx, pkt in enumerate(ingest.get("redacted_scout_packets", ())):
        pkt_blob = json.dumps(pkt, sort_keys=True)
        for leak_token in (
            '"nacs_score"',
            '"asymmetry_component"',
            '"success_probability"',
            '"ten_year_upside_multiple"',
        ):
            if leak_token in pkt_blob:
                errors.append(
                    f"ingest.redacted_scout_packets[{idx}] leaks {leak_token}."
                )
    return errors


def verify_cohort_snapshot(
    bundle_or_path: dict[str, Any] | str | Path,
    *,
    snapshot_path: str | Path | None = None,
    replay_offline: bool = True,
) -> dict[str, Any]:
    """Verify ``bundle_sha256``, redaction invariants, and deterministic offline replay."""
    if isinstance(bundle_or_path, (str, Path)):
        raw_path = Path(bundle_or_path)
        if not raw_path.is_file():
            raise FileNotFoundError(f"Snapshot bundle not found at {raw_path}.")
        bundle = json.loads(raw_path.read_text(encoding="utf-8"))
    elif isinstance(bundle_or_path, dict):
        bundle = bundle_or_path
    else:
        raise TypeError(
            f"bundle_or_path must be dict, str, or Path, got {type(bundle_or_path).__name__}"
        )

    errors: list[str] = []
    expected_sha = str(bundle.get("bundle_sha256", ""))
    computed_sha = compute_bundle_sha256(bundle)
    hash_match = bool(expected_sha) and expected_sha == computed_sha
    if not hash_match:
        errors.append(
            f"bundle_sha256 mismatch: expected {expected_sha!r}, computed {computed_sha!r}."
        )

    section_hashes = bundle.get("section_hashes")
    if not isinstance(section_hashes, dict):
        hash_match = False
        errors.append("Missing or invalid section_hashes.")
    else:
        expected_sections = {
            "ingest_sha256": bundle.get("ingest"),
            "vault_seals_sha256": bundle.get("sealed_priors"),
            "gauntlet_sha256": bundle.get("gauntlet"),
        }
        for key, section_val in expected_sections.items():
            if section_hashes.get(key) != compute_canonical_sha256(section_val):
                hash_match = False
                errors.append(f"section_hashes.{key} mismatch.")

    redaction_errors = _check_redaction(bundle)
    redaction_valid = len(redaction_errors) == 0
    errors.extend(redaction_errors)

    offline_replay_valid = True
    if replay_offline:
        try:
            telemetry = _telemetry_from_dict(bundle["telemetry"])
            replay_params = bundle["replay_params"]
            expected_ingest = bundle["ingest"]
            replayed_ingest = _build_ingest_section(
                telemetry=telemetry,
                snapshot_path=snapshot_path,
                vault_candidates=list(expected_ingest.get("vault_candidates", [])),
            )
            if replayed_ingest != expected_ingest:
                offline_replay_valid = False
                errors.append("Offline ingest replay does not match bundle['ingest'].")

            replayed_gauntlet = _build_gauntlet_section(
                seed=int(replay_params["seed"]),
                num_paths=int(replay_params["num_paths"]),
                horizon_months=int(replay_params["horizon_months"]),
                max_drawdown_bound=float(replay_params["max_drawdown_bound"]),
            )
            if replayed_gauntlet != bundle["gauntlet"]:
                offline_replay_valid = False
                errors.append(
                    "Offline gauntlet+stress replay does not match bundle['gauntlet']."
                )
        except (KeyError, TypeError, ValueError) as exc:
            offline_replay_valid = False
            errors.append(f"Offline replay failed: {exc}")

    verified = len(errors) == 0
    return {
        "verified": verified,
        "verdict": "PASS" if verified else "FAIL",
        "cohort_id": bundle.get("cohort_id"),
        "bundle_sha256": expected_sha,
        "computed_sha256": computed_sha,
        "hash_match": hash_match,
        "redaction_valid": redaction_valid,
        "offline_replay_valid": offline_replay_valid,
        "errors": errors,
    }
