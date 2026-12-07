"""Persistent SQLite Institutional Vault & Salted SHA-256 Commit/Reveal Engine.

Implements durable state persistence for The Perennial Institution across:
- Organizational sustainability telemetry snapshots (Canon I & Canon IV)
- Asymmetric frontier niche candidates (Canon II & Canon III)
- Two-phase anti-anchoring sealed blind priors & dual-key deliberations (Canon IV & VI)
- Stage-capped cultivated portfolio positions (Canon I, II & V)
- Shared SHA-256 hash-chained EpistemicLedger on a single SQLite database connection
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import secrets
import sqlite3
import threading
from typing import Any, Self

from perennial.collaboration.dyad import DyadicEngine
from perennial.dogma.constitution import DogmaConstitution
from perennial.frameworks.discovery import NicheDiscoveryEngine
from perennial.frameworks.sustainability import SustainabilityEngine
from perennial.ledger.audit_store import (
    EpistemicLedger,
    atomic_write_json,
    configure_sqlite_connection,
)
from perennial.models import (
    STAGE_NAV_CAPS,
    BlindPrior,
    DyadicDeliberation,
    GuildCell,
    LifecycleStage,
    NicheCandidate,
    OrgHealthTelemetry,
    PortfolioPosition,
    SealedPriorStatus,
    SealPhase,
    VerdictStatus,
)


def _utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string with microsecond precision."""
    return datetime.now(UTC).isoformat(timespec="microseconds")


def _compute_salted_commitment(prior_hash: str, salt: str) -> str:
    """Compute ``SHA-256(prior_hash + ":" + salt)`` hex digest."""
    material = f"{prior_hash}:{salt}".encode("utf-8")
    return hashlib.sha256(material).hexdigest()


def _telemetry_to_storage_json(telemetry: OrgHealthTelemetry) -> str:
    """Serialize ``OrgHealthTelemetry`` constructor fields deterministically."""
    return json.dumps(
        {
            "nav_usd": telemetry.nav_usd,
            "liquid_reserves_usd": telemetry.liquid_reserves_usd,
            "monthly_operating_burn_usd": telemetry.monthly_operating_burn_usd,
            "trailing_drawdown_pct": telemetry.trailing_drawdown_pct,
            "human_cognitive_load_index": telemetry.human_cognitive_load_index,
            "human_mastery_growth_score": telemetry.human_mastery_growth_score,
            "agent_drift_error_budget_used": telemetry.agent_drift_error_budget_used,
            "agent_brier_calibration": telemetry.agent_brier_calibration,
        },
        sort_keys=True,
        separators=(",", ":"),
    )


def _telemetry_from_storage_json(raw_json: str) -> OrgHealthTelemetry:
    """Deserialize ``OrgHealthTelemetry`` from stored JSON."""
    raw = json.loads(raw_json)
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


def _blind_prior_from_dict(raw: dict[str, Any]) -> BlindPrior:
    """Reconstruct ``BlindPrior`` preserving its stored ``prior_hash`` for verification."""
    return BlindPrior(
        participant_id=str(raw["participant_id"]),
        participant_type=str(raw["participant_type"]),
        guild=GuildCell(str(raw["guild"])),
        success_probability=float(raw["success_probability"]),
        confidence=float(raw["confidence"]),
        primary_thesis=str(raw["primary_thesis"]),
        top_risks=tuple(str(r) for r in raw.get("top_risks", ())),
        falsification_criteria=tuple(
            str(f) for f in raw.get("falsification_criteria", ())
        ),
        prior_hash=str(raw["prior_hash"]),
    )


def _deliberation_from_dict(raw: dict[str, Any]) -> DyadicDeliberation:
    """Reconstruct ``DyadicDeliberation`` from stored JSON dictionary."""
    return DyadicDeliberation(
        proposal_id=str(raw["proposal_id"]),
        niche_id=str(raw["niche_id"]),
        human_prior=_blind_prior_from_dict(raw["human_prior"]),
        agent_prior=_blind_prior_from_dict(raw["agent_prior"]),
        prior_divergence=float(raw["prior_divergence"]),
        sycophancy_warning=bool(raw["sycophancy_warning"]),
        synthesized_probability=float(raw["synthesized_probability"]),
        epistemic_diversity_bonus=float(raw["epistemic_diversity_bonus"]),
        human_elevation_tasks=tuple(
            str(t) for t in raw.get("human_elevation_tasks", ())
        ),
        agent_calibration_tasks=tuple(
            str(t) for t in raw.get("agent_calibration_tasks", ())
        ),
        bilateral_elevation_score=float(raw["bilateral_elevation_score"]),
        dual_key_approved=bool(raw["dual_key_approved"]),
        rationale=str(raw["rationale"]),
    )


class _ThreadSafeEpistemicLedger(EpistemicLedger):
    """Thread-safe ``EpistemicLedger`` sharing a single connection and lock with the vault."""

    def __init__(self, db_path: str | Path, lock: threading.RLock) -> None:
        self._lock: threading.RLock = lock
        self.db_path = db_path
        db_str = str(db_path)
        if db_str != ":memory:" and not db_str.startswith("file:"):
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        self._conn = sqlite3.connect(db_str, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        configure_sqlite_connection(self._conn, db_str)
        self._closed = False
        with self._lock:
            self._initialize_schema()

    @property
    def journal_mode(self) -> str:
        with self._lock:
            return super().journal_mode

    def close(self) -> None:
        with self._lock:
            super().close()

    def record_event(
        self,
        event_type: str,
        subject_id: str,
        payload: dict[str, Any],
    ) -> str:
        with self._lock:
            return super().record_event(event_type, subject_id, payload)

    def record_deliberation(self, deliberation: DyadicDeliberation) -> str:
        with self._lock:
            return super().record_deliberation(deliberation)

    def record_prediction(
        self,
        *,
        prediction_id: str,
        participant_id: str,
        participant_type: str,
        niche_id: str,
        predicted_probability: float,
        thesis: str,
    ) -> str:
        with self._lock:
            return super().record_prediction(
                prediction_id=prediction_id,
                participant_id=participant_id,
                participant_type=participant_type,
                niche_id=niche_id,
                predicted_probability=predicted_probability,
                thesis=thesis,
            )

    def resolve_prediction(self, prediction_id: str, outcome: int | bool) -> float:
        with self._lock:
            return super().resolve_prediction(prediction_id, outcome)

    def compute_brier_score(self, participant_id: str | None = None) -> float | None:
        with self._lock:
            return super().compute_brier_score(participant_id)

    def verify_chain_integrity(self) -> tuple[bool, int]:
        with self._lock:
            return super().verify_chain_integrity()

    def list_events(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            return super().list_events(limit=limit)


MAX_ACTIVE_DOSSIERS: int = 3


class InstitutionalVault:
    """Persistent SQLite institutional state vault and anti-anchoring seal coordinator."""

    DEFAULT_DB_PATH: Path = Path(".perennial_state") / "institution.sqlite3"
    MAX_ACTIVE_DOSSIERS: int = MAX_ACTIVE_DOSSIERS

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path: str | Path = db_path
        self._lock: threading.RLock = threading.RLock()
        self._ledger: EpistemicLedger = _ThreadSafeEpistemicLedger(db_path, self._lock)
        self._constitution: DogmaConstitution = DogmaConstitution()
        self._sustainability: SustainabilityEngine = SustainabilityEngine(
            self._constitution
        )
        self._discovery: NicheDiscoveryEngine = NicheDiscoveryEngine(
            self._constitution
        )
        self._dyad: DyadicEngine = DyadicEngine()
        self._closed: bool = False
        with self._lock:
            self._initialize_vault_schema()

    def close(self) -> None:
        """Close the shared SQLite vault and ledger connection idempotently."""
        with self._lock:
            if not self._closed:
                self._ledger.close()
                self._closed = True

    def __enter__(self) -> Self:
        self._ensure_open()
        return self

    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        self.close()

    @property
    def ledger(self) -> EpistemicLedger:
        """Return the shared SHA-256 hash-chained ``EpistemicLedger``."""
        self._ensure_open()
        return self._ledger

    @property
    def journal_mode(self) -> str:
        """Return active SQLite journal mode for the vault connection."""
        with self._lock:
            self._ensure_open()
            return self._ledger.journal_mode

    def save_telemetry(self, telemetry: OrgHealthTelemetry) -> str:
        """Persist an ``OrgHealthTelemetry`` snapshot and return its ledger entry hash."""
        if not isinstance(telemetry, OrgHealthTelemetry):
            raise TypeError(
                f"telemetry must be OrgHealthTelemetry, got {type(telemetry).__name__}"
            )
        with self._lock:
            conn = self._conn()
            recorded_at = _utc_now_iso()
            payload_json = _telemetry_to_storage_json(telemetry)
            entry_hash = self._ledger.record_event(
                event_type="TELEMETRY_SNAPSHOT",
                subject_id="perennial_institution",
                payload=telemetry.to_dict(),
            )
            with conn:
                conn.execute(
                    """
                    INSERT INTO telemetry_snapshots (
                        recorded_at_utc, payload_json, ledger_entry_hash
                    )
                    VALUES (?, ?, ?)
                    """,
                    (recorded_at, payload_json, entry_hash),
                )
            return entry_hash

    def latest_telemetry(self) -> OrgHealthTelemetry:
        """Return the most recently persisted telemetry or baseline healthy defaults."""
        with self._lock:
            conn = self._conn()
            row = conn.execute(
                """
                SELECT payload_json
                FROM telemetry_snapshots
                ORDER BY snapshot_id DESC
                LIMIT 1
                """
            ).fetchone()
            if row is None:
                return self._sustainability.default_healthy_telemetry()
            return _telemetry_from_storage_json(str(row["payload_json"]))

    def upsert_candidates(self, candidates: Sequence[NicheCandidate]) -> int:
        """Insert or update ``NicheCandidate`` records and return count processed."""
        validated: list[NicheCandidate] = []
        for candidate in candidates:
            if not isinstance(candidate, NicheCandidate):
                raise TypeError(
                    f"All items must be NicheCandidate, got {type(candidate).__name__}"
                )
            validated.append(candidate)

        if not validated:
            with self._lock:
                self._ensure_open()
            return 0

        with self._lock:
            conn = self._conn()
            now_utc = _utc_now_iso()
            with conn:
                for candidate in validated:
                    payload_json = json.dumps(
                        candidate.to_dict(),
                        sort_keys=True,
                        separators=(",", ":"),
                    )
                    conn.execute(
                        """
                        INSERT INTO niche_candidates (
                            niche_id, name, sector, payload_json, updated_at_utc
                        )
                        VALUES (?, ?, ?, ?, ?)
                        ON CONFLICT(niche_id) DO UPDATE SET
                            name = excluded.name,
                            sector = excluded.sector,
                            payload_json = excluded.payload_json,
                            updated_at_utc = excluded.updated_at_utc
                        """,
                        (
                            candidate.niche_id,
                            candidate.name,
                            candidate.sector,
                            payload_json,
                            now_utc,
                        ),
                    )
            self._ledger.record_event(
                event_type="NICHE_CANDIDATES_UPSERTED",
                subject_id="frontier_catalog",
                payload={
                    "upserted_count": len(validated),
                    "niche_ids": [c.niche_id for c in validated],
                },
            )
            return len(validated)

    def list_candidates(self) -> list[NicheCandidate]:
        """Return all persisted ``NicheCandidate`` records in deterministic order."""
        with self._lock:
            conn = self._conn()
            rows = conn.execute(
                """
                SELECT payload_json
                FROM niche_candidates
                ORDER BY rowid ASC
                """
            ).fetchall()
            return [
                NicheCandidate.from_dict(json.loads(str(row["payload_json"])))
                for row in rows
            ]

    def commit_sealed_prior(
        self,
        *,
        proposal_id: str,
        niche_id: str,
        prior: BlindPrior,
        salt: str | None = None,
    ) -> SealedPriorStatus:
        """Seal an independent human or agent ``BlindPrior`` with salted SHA-256 redaction."""
        clean_proposal_id = proposal_id.strip()
        clean_niche_id = niche_id.strip()
        if not clean_proposal_id:
            raise ValueError("proposal_id must be a non-empty string.")
        if not clean_niche_id:
            raise ValueError("niche_id must be a non-empty string.")
        if not isinstance(prior, BlindPrior):
            raise TypeError(f"prior must be BlindPrior, got {type(prior).__name__}")
        if prior.participant_type not in ("human", "agent"):
            raise ValueError(
                f"prior.participant_type must be 'human' or 'agent', got {prior.participant_type!r}"
            )

        DyadicEngine._verify_commitment(prior, label=f"{prior.participant_type}_prior")

        effective_salt = (
            str(salt) if salt is not None and str(salt) != "" else secrets.token_hex(16)
        )
        commitment_hash = _compute_salted_commitment(prior.prior_hash, effective_salt)
        prior_json = json.dumps(prior.to_dict(), sort_keys=True, separators=(",", ":"))

        with self._lock:
            conn = self._conn()
            now_utc = _utc_now_iso()
            existing = conn.execute(
                """
                SELECT proposal_id, niche_id, phase,
                       human_committed, agent_committed,
                       human_commitment_hash, agent_commitment_hash
                FROM sealed_proposals
                WHERE proposal_id = ?
                """,
                (clean_proposal_id,),
            ).fetchone()

            if existing is None:
                active_row = conn.execute(
                    """
                    SELECT COUNT(*) AS cnt
                    FROM sealed_proposals
                    WHERE phase != ?
                    """,
                    (SealPhase.DELIBERATED.value,),
                ).fetchone()
                active_count = int(active_row["cnt"]) if active_row is not None else 0
                if active_count >= self.MAX_ACTIVE_DOSSIERS:
                    raise ValueError(
                        f"Active dossier WIP cap reached ({active_count}/{self.MAX_ACTIVE_DOSSIERS} "
                        f"undeliberated proposals); reveal or resolve an existing proposal before opening {clean_proposal_id!r}."
                    )

                human_committed = 1 if prior.participant_type == "human" else 0
                agent_committed = 1 if prior.participant_type == "agent" else 0
                human_hash = commitment_hash if human_committed else None
                agent_hash = commitment_hash if agent_committed else None
                human_salt = effective_salt if human_committed else None
                agent_salt = effective_salt if agent_committed else None
                human_prior_json = prior_json if human_committed else None
                agent_prior_json = prior_json if agent_committed else None
                next_phase = SealPhase.AWAITING_COUNTERPARTY

                with conn:
                    conn.execute(
                        """
                        INSERT INTO sealed_proposals (
                            proposal_id, niche_id, phase,
                            human_committed, agent_committed,
                            human_commitment_hash, agent_commitment_hash,
                            human_salt, agent_salt,
                            human_prior_json, agent_prior_json,
                            deliberation_json, created_at_utc, updated_at_utc, deliberated_at_utc
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, NULL)
                        """,
                        (
                            clean_proposal_id,
                            clean_niche_id,
                            next_phase.value,
                            human_committed,
                            agent_committed,
                            human_hash,
                            agent_hash,
                            human_salt,
                            agent_salt,
                            human_prior_json,
                            agent_prior_json,
                            now_utc,
                            now_utc,
                        ),
                    )
            else:
                stored_niche_id = str(existing["niche_id"])
                stored_phase = SealPhase(str(existing["phase"]))
                if stored_niche_id != clean_niche_id:
                    raise ValueError(
                        f"Proposal {clean_proposal_id!r} is bound to niche_id "
                        f"{stored_niche_id!r}, cannot commit for {clean_niche_id!r}."
                    )
                if stored_phase == SealPhase.DELIBERATED:
                    raise ValueError(
                        f"Proposal {clean_proposal_id!r} has already been deliberated and is immutable."
                    )

                human_committed = int(existing["human_committed"])
                agent_committed = int(existing["agent_committed"])

                if prior.participant_type == "human":
                    if human_committed:
                        raise ValueError(
                            f"Human blind prior is already sealed for proposal {clean_proposal_id!r}."
                        )
                    human_committed = 1
                    next_phase = (
                        SealPhase.READY_TO_REVEAL
                        if agent_committed
                        else SealPhase.AWAITING_COUNTERPARTY
                    )
                    with conn:
                        conn.execute(
                            """
                            UPDATE sealed_proposals
                            SET phase = ?,
                                human_committed = 1,
                                human_commitment_hash = ?,
                                human_salt = ?,
                                human_prior_json = ?,
                                updated_at_utc = ?
                            WHERE proposal_id = ?
                            """,
                            (
                                next_phase.value,
                                commitment_hash,
                                effective_salt,
                                prior_json,
                                now_utc,
                                clean_proposal_id,
                            ),
                        )
                else:
                    if agent_committed:
                        raise ValueError(
                            f"Agent blind prior is already sealed for proposal {clean_proposal_id!r}."
                        )
                    agent_committed = 1
                    next_phase = (
                        SealPhase.READY_TO_REVEAL
                        if human_committed
                        else SealPhase.AWAITING_COUNTERPARTY
                    )
                    with conn:
                        conn.execute(
                            """
                            UPDATE sealed_proposals
                            SET phase = ?,
                                agent_committed = 1,
                                agent_commitment_hash = ?,
                                agent_salt = ?,
                                agent_prior_json = ?,
                                updated_at_utc = ?
                            WHERE proposal_id = ?
                            """,
                            (
                                next_phase.value,
                                commitment_hash,
                                effective_salt,
                                prior_json,
                                now_utc,
                                clean_proposal_id,
                            ),
                        )

            self._ledger.record_event(
                event_type="SEALED_PRIOR_COMMITTED",
                subject_id=clean_proposal_id,
                payload={
                    "proposal_id": clean_proposal_id,
                    "niche_id": clean_niche_id,
                    "participant_id": prior.participant_id,
                    "participant_type": prior.participant_type,
                    "guild": str(prior.guild),
                    "commitment_hash": commitment_hash,
                    "phase": next_phase.value,
                },
            )
            return self.get_proposal_status(clean_proposal_id)

    def get_proposal_status(self, proposal_id: str) -> SealedPriorStatus:
        """Return proposal status with strict anti-anchoring redaction until deliberated."""
        clean_proposal_id = proposal_id.strip()
        if not clean_proposal_id:
            raise ValueError("proposal_id must be a non-empty string.")

        with self._lock:
            conn = self._conn()
            row = conn.execute(
                """
                SELECT proposal_id, niche_id, phase,
                       human_committed, agent_committed,
                       human_commitment_hash, agent_commitment_hash,
                       human_prior_json, agent_prior_json, deliberation_json
                FROM sealed_proposals
                WHERE proposal_id = ?
                """,
                (clean_proposal_id,),
            ).fetchone()

            if row is None:
                raise ValueError(f"Unknown proposal_id: {clean_proposal_id!r}")

            return self._status_from_row(row)

    def list_proposal_statuses(self) -> list[SealedPriorStatus]:
        """Return all proposal statuses in deterministic order with strict redaction."""
        with self._lock:
            conn = self._conn()
            rows = conn.execute(
                """
                SELECT proposal_id, niche_id, phase,
                       human_committed, agent_committed,
                       human_commitment_hash, agent_commitment_hash,
                       human_prior_json, agent_prior_json, deliberation_json
                FROM sealed_proposals
                ORDER BY created_at_utc ASC, rowid ASC
                """
            ).fetchall()
            return [self._status_from_row(row) for row in rows]

    @staticmethod
    def _status_from_row(row: sqlite3.Row) -> SealedPriorStatus:
        """Build a redacted-safe ``SealedPriorStatus`` from a ``sealed_proposals`` row."""
        phase = SealPhase(str(row["phase"]))
        human_committed = bool(int(row["human_committed"]))
        agent_committed = bool(int(row["agent_committed"]))
        human_hash = (
            str(row["human_commitment_hash"])
            if row["human_commitment_hash"] is not None
            else None
        )
        agent_hash = (
            str(row["agent_commitment_hash"])
            if row["agent_commitment_hash"] is not None
            else None
        )

        if phase != SealPhase.DELIBERATED:
            return SealedPriorStatus(
                proposal_id=str(row["proposal_id"]),
                niche_id=str(row["niche_id"]),
                phase=phase,
                human_committed=human_committed,
                agent_committed=agent_committed,
                human_commitment_hash=human_hash,
                agent_commitment_hash=agent_hash,
                revealed_human_prior=None,
                revealed_agent_prior=None,
                deliberation=None,
            )

        revealed_human = (
            _blind_prior_from_dict(json.loads(str(row["human_prior_json"])))
            if row["human_prior_json"] is not None
            else None
        )
        revealed_agent = (
            _blind_prior_from_dict(json.loads(str(row["agent_prior_json"])))
            if row["agent_prior_json"] is not None
            else None
        )
        deliberation = (
            _deliberation_from_dict(json.loads(str(row["deliberation_json"])))
            if row["deliberation_json"] is not None
            else None
        )

        return SealedPriorStatus(
            proposal_id=str(row["proposal_id"]),
            niche_id=str(row["niche_id"]),
            phase=phase,
            human_committed=human_committed,
            agent_committed=agent_committed,
            human_commitment_hash=human_hash,
            agent_commitment_hash=agent_hash,
            revealed_human_prior=revealed_human,
            revealed_agent_prior=revealed_agent,
            deliberation=deliberation,
        )

    def reveal_and_deliberate(
        self,
        *,
        proposal_id: str,
        telemetry: OrgHealthTelemetry | None = None,
        auto_stage_position: bool = True,
    ) -> DyadicDeliberation:
        """Verify salted blind priors, execute dual-key deliberation, and stage approved positions."""
        clean_proposal_id = proposal_id.strip()
        if not clean_proposal_id:
            raise ValueError("proposal_id must be a non-empty string.")
        if telemetry is not None and not isinstance(telemetry, OrgHealthTelemetry):
            raise TypeError(
                f"telemetry must be OrgHealthTelemetry or None, got {type(telemetry).__name__}"
            )

        with self._lock:
            conn = self._conn()
            row = conn.execute(
                """
                SELECT proposal_id, niche_id, phase,
                       human_committed, agent_committed,
                       human_commitment_hash, agent_commitment_hash,
                       human_salt, agent_salt,
                       human_prior_json, agent_prior_json
                FROM sealed_proposals
                WHERE proposal_id = ?
                """,
                (clean_proposal_id,),
            ).fetchone()

            if row is None:
                raise ValueError(f"Unknown proposal_id: {clean_proposal_id!r}")

            phase = SealPhase(str(row["phase"]))
            if (
                phase == SealPhase.AWAITING_COUNTERPARTY
                or not bool(int(row["human_committed"]))
                or not bool(int(row["agent_committed"]))
            ):
                raise ValueError(
                    "Cannot reveal and deliberate until both human and agent blind priors are sealed."
                )
            if phase == SealPhase.DELIBERATED:
                raise ValueError(
                    f"Proposal {clean_proposal_id!r} has already been deliberated."
                )

            niche_id = str(row["niche_id"])
            human_prior = _blind_prior_from_dict(
                json.loads(str(row["human_prior_json"]))
            )
            agent_prior = _blind_prior_from_dict(
                json.loads(str(row["agent_prior_json"]))
            )
            human_salt = str(row["human_salt"])
            agent_salt = str(row["agent_salt"])
            stored_human_commit = str(row["human_commitment_hash"])
            stored_agent_commit = str(row["agent_commitment_hash"])

            DyadicEngine._verify_commitment(human_prior, label="human_prior")
            DyadicEngine._verify_commitment(agent_prior, label="agent_prior")

            recomputed_human_commit = _compute_salted_commitment(
                human_prior.prior_hash, human_salt
            )
            if recomputed_human_commit != stored_human_commit:
                raise ValueError(
                    f"Tamper mismatch on human salted commitment hash for proposal {clean_proposal_id!r}."
                )

            recomputed_agent_commit = _compute_salted_commitment(
                agent_prior.prior_hash, agent_salt
            )
            if recomputed_agent_commit != stored_agent_commit:
                raise ValueError(
                    f"Tamper mismatch on agent salted commitment hash for proposal {clean_proposal_id!r}."
                )

            effective_telemetry = (
                telemetry if telemetry is not None else self.latest_telemetry()
            )

            delib = self._dyad.deliberate(
                proposal_id=clean_proposal_id,
                niche_id=niche_id,
                human_prior=human_prior,
                agent_prior=agent_prior,
                telemetry=effective_telemetry,
            )

            self._ledger.record_deliberation(delib)
            self._ledger.record_prediction(
                prediction_id=f"{clean_proposal_id}:human",
                participant_id=human_prior.participant_id,
                participant_type="human",
                niche_id=niche_id,
                predicted_probability=human_prior.success_probability,
                thesis=human_prior.primary_thesis,
            )
            self._ledger.record_prediction(
                prediction_id=f"{clean_proposal_id}:agent",
                participant_id=agent_prior.participant_id,
                participant_type="agent",
                niche_id=niche_id,
                predicted_probability=agent_prior.success_probability,
                thesis=agent_prior.primary_thesis,
            )

            now_utc = _utc_now_iso()
            delib_json = json.dumps(
                delib.to_dict(), sort_keys=True, separators=(",", ":")
            )

            with conn:
                conn.execute(
                    """
                    UPDATE sealed_proposals
                    SET phase = ?,
                        deliberation_json = ?,
                        updated_at_utc = ?,
                        deliberated_at_utc = ?
                    WHERE proposal_id = ?
                    """,
                    (
                        SealPhase.DELIBERATED.value,
                        delib_json,
                        now_utc,
                        now_utc,
                        clean_proposal_id,
                    ),
                )

            if delib.dual_key_approved and auto_stage_position:
                self._stage_approved_position(
                    conn=conn,
                    proposal_id=clean_proposal_id,
                    niche_id=niche_id,
                    synthesized_probability=delib.synthesized_probability,
                    telemetry=effective_telemetry,
                    updated_at_utc=now_utc,
                )

            return delib

    def record_cohort_artifact(
        self,
        *,
        artifact_id: str,
        cohort_id: str = "cohort_001",
        artifact_kind: str,
        payload: dict[str, Any],
        redacted: bool = True,
    ) -> dict[str, Any]:
        """Persist a hashed cohort artifact in ``cohort_artifacts`` and log to ledger."""
        clean_id = artifact_id.strip()
        clean_cohort = cohort_id.strip()
        clean_kind = artifact_kind.strip()
        if not clean_id:
            raise ValueError("artifact_id must be a non-empty string.")
        if not clean_cohort:
            raise ValueError("cohort_id must be a non-empty string.")
        if not clean_kind:
            raise ValueError("artifact_kind must be a non-empty string.")
        if not isinstance(payload, dict):
            raise TypeError(f"payload must be a dict, got {type(payload).__name__}")

        payload_json = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        artifact_sha256 = hashlib.sha256(payload_json.encode("utf-8")).hexdigest()
        created_at_utc = _utc_now_iso()

        with self._lock:
            conn = self._conn()
            existing = conn.execute(
                """
                SELECT artifact_id, cohort_id, artifact_kind, artifact_sha256,
                       redacted, ledger_entry_hash, created_at_utc
                FROM cohort_artifacts
                WHERE artifact_id = ?
                """,
                (clean_id,),
            ).fetchone()
            if (
                existing is not None
                and str(existing["artifact_sha256"]) == artifact_sha256
                and str(existing["cohort_id"]) == clean_cohort
                and str(existing["artifact_kind"]) == clean_kind
                and bool(int(existing["redacted"])) == bool(redacted)
            ):
                return {
                    "artifact_id": clean_id,
                    "cohort_id": clean_cohort,
                    "artifact_kind": clean_kind,
                    "artifact_sha256": artifact_sha256,
                    "redacted": bool(redacted),
                    "ledger_entry_hash": str(existing["ledger_entry_hash"]),
                    "created_at_utc": str(existing["created_at_utc"]),
                }

            entry_hash = self._ledger.record_event(
                event_type="COHORT_ARTIFACT_RECORDED",
                subject_id=clean_id,
                payload={
                    "artifact_id": clean_id,
                    "cohort_id": clean_cohort,
                    "artifact_kind": clean_kind,
                    "artifact_sha256": artifact_sha256,
                    "redacted": bool(redacted),
                },
            )
            with conn:
                conn.execute(
                    """
                    INSERT INTO cohort_artifacts (
                        artifact_id, cohort_id, artifact_kind, artifact_sha256,
                        redacted, payload_json, ledger_entry_hash, created_at_utc
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(artifact_id) DO UPDATE SET
                        cohort_id = excluded.cohort_id,
                        artifact_kind = excluded.artifact_kind,
                        artifact_sha256 = excluded.artifact_sha256,
                        redacted = excluded.redacted,
                        payload_json = excluded.payload_json,
                        ledger_entry_hash = excluded.ledger_entry_hash,
                        created_at_utc = excluded.created_at_utc
                    """,
                    (
                        clean_id,
                        clean_cohort,
                        clean_kind,
                        artifact_sha256,
                        1 if redacted else 0,
                        payload_json,
                        entry_hash,
                        created_at_utc,
                    ),
                )
            return {
                "artifact_id": clean_id,
                "cohort_id": clean_cohort,
                "artifact_kind": clean_kind,
                "artifact_sha256": artifact_sha256,
                "redacted": bool(redacted),
                "ledger_entry_hash": entry_hash,
                "created_at_utc": created_at_utc,
            }

    def list_cohort_artifacts(
        self,
        *,
        cohort_id: str | None = None,
        artifact_kind: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return persisted ``cohort_artifacts`` ordered chronologically."""
        clauses: list[str] = []
        params: list[str] = []
        if cohort_id is not None and cohort_id.strip():
            clauses.append("cohort_id = ?")
            params.append(cohort_id.strip())
        if artifact_kind is not None and artifact_kind.strip():
            clauses.append("artifact_kind = ?")
            params.append(artifact_kind.strip())
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        with self._lock:
            conn = self._conn()
            rows = conn.execute(
                f"""
                SELECT artifact_id, cohort_id, artifact_kind, artifact_sha256,
                       redacted, payload_json, ledger_entry_hash, created_at_utc
                FROM cohort_artifacts
                {where_sql}
                ORDER BY rowid ASC
                """,
                tuple(params),
            ).fetchall()
            return [self._artifact_from_row(row) for row in rows]

    def get_cohort_artifact(self, artifact_id: str) -> dict[str, Any]:
        """Return a single ``cohort_artifacts`` record by ``artifact_id``."""
        clean_id = artifact_id.strip()
        if not clean_id:
            raise ValueError("artifact_id must be a non-empty string.")
        with self._lock:
            conn = self._conn()
            row = conn.execute(
                """
                SELECT artifact_id, cohort_id, artifact_kind, artifact_sha256,
                       redacted, payload_json, ledger_entry_hash, created_at_utc
                FROM cohort_artifacts
                WHERE artifact_id = ?
                """,
                (clean_id,),
            ).fetchone()
            if row is None:
                raise ValueError(f"Unknown artifact_id: {clean_id!r}")
            return self._artifact_from_row(row)

    @staticmethod
    def _artifact_from_row(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "artifact_id": str(row["artifact_id"]),
            "cohort_id": str(row["cohort_id"]),
            "artifact_kind": str(row["artifact_kind"]),
            "artifact_sha256": str(row["artifact_sha256"]),
            "redacted": bool(int(row["redacted"])),
            "payload": json.loads(str(row["payload_json"])),
            "ledger_entry_hash": str(row["ledger_entry_hash"]),
            "created_at_utc": str(row["created_at_utc"]),
        }

    def list_positions(self) -> list[PortfolioPosition]:
        """Return all active cultivated ``PortfolioPosition`` records."""
        with self._lock:
            conn = self._conn()
            rows = conn.execute(
                """
                SELECT niche_id, name, stage, allocated_pct_nav, allocated_usd,
                       nacs_score, dual_key_proposal_id, updated_at_utc
                FROM portfolio_positions
                ORDER BY niche_id ASC
                """
            ).fetchall()
            return [
                PortfolioPosition(
                    niche_id=str(row["niche_id"]),
                    name=str(row["name"]),
                    stage=LifecycleStage(str(row["stage"])),
                    allocated_pct_nav=float(row["allocated_pct_nav"]),
                    allocated_usd=float(row["allocated_usd"]),
                    nacs_score=float(row["nacs_score"]),
                    dual_key_proposal_id=str(row["dual_key_proposal_id"]),
                    updated_at_utc=str(row["updated_at_utc"]),
                )
                for row in rows
            ]

    def vault_summary(self) -> dict[str, Any]:
        """Return a comprehensive JSON-serializable summary of institutional vault state."""
        with self._lock:
            conn = self._conn()
            telemetry = self.latest_telemetry()
            sustainability_audit = self._constitution.audit_org_sustainability(telemetry)
            candidates = self.list_candidates()
            positions = self.list_positions()
            chain_valid, verified_events = self._ledger.verify_chain_integrity()
            mean_brier = self._ledger.compute_brier_score()

            phase_rows = conn.execute(
                """
                SELECT phase, COUNT(*) AS cnt
                FROM sealed_proposals
                GROUP BY phase
                """
            ).fetchall()
            phase_counts: dict[str, int] = {
                SealPhase.AWAITING_COUNTERPARTY.value: 0,
                SealPhase.READY_TO_REVEAL.value: 0,
                SealPhase.DELIBERATED.value: 0,
            }
            for row in phase_rows:
                phase_counts[str(row["phase"])] = int(row["cnt"])

            total_allocated_pct = round(
                sum(pos.allocated_pct_nav for pos in positions), 6
            )
            total_allocated_usd = round(sum(pos.allocated_usd for pos in positions), 2)
            artifact_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM cohort_artifacts"
            ).fetchone()
            artifact_count = int(artifact_row["cnt"]) if artifact_row is not None else 0

            return {
                "db_path": str(self.db_path),
                "journal_mode": self.journal_mode,
                "telemetry": telemetry.to_dict(),
                "sustainability_audit": sustainability_audit.to_dict(),
                "candidate_count": len(candidates),
                "position_count": len(positions),
                "cohort_artifact_count": artifact_count,
                "total_allocated_pct_nav": total_allocated_pct,
                "total_allocated_usd": total_allocated_usd,
                "positions": [pos.to_dict() for pos in positions],
                "proposals": {
                    "total": sum(phase_counts.values()),
                    "awaiting_counterparty": phase_counts[
                        SealPhase.AWAITING_COUNTERPARTY.value
                    ],
                    "ready_to_reveal": phase_counts[SealPhase.READY_TO_REVEAL.value],
                    "deliberated": phase_counts[SealPhase.DELIBERATED.value],
                },
                "ledger": {
                    "chain_valid": chain_valid,
                    "verified_entry_count": verified_events,
                    "mean_brier_score": mean_brier,
                },
            }

    def _stage_approved_position(
        self,
        *,
        conn: sqlite3.Connection,
        proposal_id: str,
        niche_id: str,
        synthesized_probability: float,
        telemetry: OrgHealthTelemetry,
        updated_at_utc: str,
    ) -> PortfolioPosition | None:
        candidate_row = conn.execute(
            "SELECT payload_json FROM niche_candidates WHERE niche_id = ?",
            (niche_id,),
        ).fetchone()

        if candidate_row is not None:
            candidate = NicheCandidate.from_dict(
                json.loads(str(candidate_row["payload_json"]))
            )
            scorecard = self._discovery.evaluate_niche(candidate, telemetry=telemetry)
            if scorecard.status == VerdictStatus.VETOED:
                return None
            stage = scorecard.recommended_stage
            allocated_pct = self._constitution.compute_safe_kelly_allocation(
                win_probability=synthesized_probability,
                payoff_multiple=candidate.ten_year_upside_multiple,
                fragility_index=candidate.counterparty_fragility_index,
                stage=stage,
                telemetry=telemetry,
            )
            name = candidate.name
            nacs_score = scorecard.nacs_score
        else:
            if (
                self._constitution.audit_org_sustainability(telemetry).status
                == VerdictStatus.VETOED
            ):
                return None
            stage = LifecycleStage.SPORE
            allocated_pct = STAGE_NAV_CAPS[LifecycleStage.SPORE]
            name = niche_id
            nacs_score = 0.0

        if allocated_pct <= 0.0:
            return None

        rounded_pct = round(allocated_pct, 6)
        allocated_usd = round(rounded_pct * telemetry.nav_usd, 2)
        position = PortfolioPosition(
            niche_id=niche_id,
            name=name,
            stage=stage,
            allocated_pct_nav=rounded_pct,
            allocated_usd=allocated_usd,
            nacs_score=nacs_score,
            dual_key_proposal_id=proposal_id,
            updated_at_utc=updated_at_utc,
        )

        with conn:
            conn.execute(
                """
                INSERT INTO portfolio_positions (
                    niche_id, name, stage, allocated_pct_nav, allocated_usd,
                    nacs_score, dual_key_proposal_id, updated_at_utc
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(niche_id) DO UPDATE SET
                    name = excluded.name,
                    stage = excluded.stage,
                    allocated_pct_nav = excluded.allocated_pct_nav,
                    allocated_usd = excluded.allocated_usd,
                    nacs_score = excluded.nacs_score,
                    dual_key_proposal_id = excluded.dual_key_proposal_id,
                    updated_at_utc = excluded.updated_at_utc
                """,
                (
                    position.niche_id,
                    position.name,
                    position.stage.value,
                    position.allocated_pct_nav,
                    position.allocated_usd,
                    position.nacs_score,
                    position.dual_key_proposal_id,
                    position.updated_at_utc,
                ),
            )

        self._ledger.record_event(
            event_type="PORTFOLIO_POSITION_STAGED",
            subject_id=niche_id,
            payload=position.to_dict(),
        )
        return position

    def _initialize_vault_schema(self) -> None:
        conn = self._conn()
        with conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS telemetry_snapshots (
                    snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recorded_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    ledger_entry_hash TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS niche_candidates (
                    niche_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    sector TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    updated_at_utc TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sealed_proposals (
                    proposal_id TEXT PRIMARY KEY,
                    niche_id TEXT NOT NULL,
                    phase TEXT NOT NULL,
                    human_committed INTEGER NOT NULL DEFAULT 0,
                    agent_committed INTEGER NOT NULL DEFAULT 0,
                    human_commitment_hash TEXT,
                    agent_commitment_hash TEXT,
                    human_salt TEXT,
                    agent_salt TEXT,
                    human_prior_json TEXT,
                    agent_prior_json TEXT,
                    deliberation_json TEXT,
                    created_at_utc TEXT NOT NULL,
                    updated_at_utc TEXT NOT NULL,
                    deliberated_at_utc TEXT
                );

                CREATE TABLE IF NOT EXISTS portfolio_positions (
                    niche_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    allocated_pct_nav REAL NOT NULL,
                    allocated_usd REAL NOT NULL,
                    nacs_score REAL NOT NULL,
                    dual_key_proposal_id TEXT NOT NULL,
                    updated_at_utc TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS cohort_artifacts (
                    artifact_id TEXT PRIMARY KEY,
                    cohort_id TEXT NOT NULL,
                    artifact_kind TEXT NOT NULL,
                    artifact_sha256 TEXT NOT NULL,
                    redacted INTEGER NOT NULL DEFAULT 1,
                    payload_json TEXT NOT NULL,
                    ledger_entry_hash TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL
                );
                """
            )

    def _conn(self) -> sqlite3.Connection:
        self._ensure_open()
        return self._ledger.connection

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError("InstitutionalVault connection is closed.")
