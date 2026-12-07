"""Append-only SQLite Epistemic Ledger with SHA-256 Hash-Chained Audit Trail.

Implements Canon VI (Epistemic Honesty) by recording immutable deliberation
packets, pre-committed probability forecasts, outcome resolutions, Brier
calibration scores, and verifiable cryptographic hash-chain integrity checks.
"""

from __future__ import annotations

from datetime import UTC, datetime
import hashlib
import json
import math
import os
from pathlib import Path
import sqlite3
import tempfile
from typing import Any, Self

from perennial.models import DyadicDeliberation


def _utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return datetime.now(UTC).isoformat(timespec="microseconds")


def _canonical_json(data: Any) -> str:
    """Serialize ``data`` into deterministic, whitespace-free canonical JSON."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


def configure_sqlite_connection(conn: sqlite3.Connection, db_str: str) -> None:
    """Configure SQLite WAL journal mode, timeouts, and foreign-key enforcement."""
    conn.execute("PRAGMA busy_timeout=5000;")
    conn.execute("PRAGMA foreign_keys=ON;")
    if db_str != ":memory:" and "mode=memory" not in db_str:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")


def atomic_write_json(
    path: str | Path,
    payload: Any,
    *,
    indent: int = 2,
    sort_keys: bool = True,
) -> Path:
    """Atomically write ``payload`` as UTF-8 JSON using temp-file + fsync + os.replace."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, indent=indent, sort_keys=sort_keys) + "\n"
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=target.parent,
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(serialized)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        raise
    return target


class EpistemicLedger:
    """Tamper-evident SQLite audit store and Brier calibration ledger."""

    GENESIS_HASH: str = "0" * 64

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self.db_path: str | Path = db_path
        db_str = str(db_path)
        if db_str != ":memory:" and not db_str.startswith("file:"):
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        self._conn: sqlite3.Connection = sqlite3.connect(db_str)
        self._conn.row_factory = sqlite3.Row
        configure_sqlite_connection(self._conn, db_str)
        self._closed: bool = False
        self._initialize_schema()

    @property
    def journal_mode(self) -> str:
        """Return active SQLite journal mode (e.g. 'wal' or 'memory')."""
        self._ensure_open()
        row = self._conn.execute("PRAGMA journal_mode;").fetchone()
        return str(row[0]).lower() if row is not None else "unknown"

    @property
    def connection(self) -> sqlite3.Connection:
        """Expose underlying SQLite connection for read diagnostics."""
        self._ensure_open()
        return self._conn

    def __enter__(self) -> Self:
        self._ensure_open()
        return self

    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        self.close()

    def close(self) -> None:
        """Close the SQLite connection idempotently."""
        if not self._closed:
            self._conn.close()
            self._closed = True

    def record_event(
        self,
        event_type: str,
        subject_id: str,
        payload: dict[str, Any],
    ) -> str:
        """Append a SHA-256 hash-chained event to the ledger and return ``entry_hash``."""
        self._ensure_open()
        clean_type = event_type.strip()
        clean_subject = subject_id.strip()
        if not clean_type:
            raise ValueError("event_type must be a non-empty string.")
        if not clean_subject:
            raise ValueError("subject_id must be a non-empty string.")
        if not isinstance(payload, dict):
            raise TypeError(f"payload must be a dict, got {type(payload).__name__}")

        payload_json = _canonical_json(payload)
        parsed_roundtrip = json.loads(payload_json)
        timestamp_utc = _utc_now_iso()

        with self._conn:
            row = self._conn.execute(
                "SELECT seq, entry_hash FROM audit_events ORDER BY seq DESC LIMIT 1"
            ).fetchone()
            if row is None:
                next_seq = 1
                prev_hash = self.GENESIS_HASH
            else:
                next_seq = int(row["seq"]) + 1
                prev_hash = str(row["entry_hash"])

            entry_hash = self._compute_entry_hash(
                seq=next_seq,
                timestamp_utc=timestamp_utc,
                event_type=clean_type,
                subject_id=clean_subject,
                payload=parsed_roundtrip,
                prev_hash=prev_hash,
            )

            self._conn.execute(
                """
                INSERT INTO audit_events (
                    seq, timestamp_utc, event_type, subject_id,
                    payload_json, prev_hash, entry_hash
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    next_seq,
                    timestamp_utc,
                    clean_type,
                    clean_subject,
                    payload_json,
                    prev_hash,
                    entry_hash,
                ),
            )

        return entry_hash

    def record_deliberation(self, deliberation: DyadicDeliberation) -> str:
        """Record a ``DyadicDeliberation`` packet onto the hash chain."""
        if not isinstance(deliberation, DyadicDeliberation):
            raise TypeError(
                f"deliberation must be DyadicDeliberation, got {type(deliberation).__name__}"
            )
        return self.record_event(
            event_type="DYADIC_DELIBERATION",
            subject_id=deliberation.proposal_id,
            payload=deliberation.to_dict(),
        )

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
        """Register an immutable probabilistic forecast for future Brier scoring."""
        self._ensure_open()
        clean_pred_id = prediction_id.strip()
        clean_part_id = participant_id.strip()
        clean_part_type = participant_type.strip().lower()
        clean_niche_id = niche_id.strip()
        clean_thesis = thesis.strip()

        if not clean_pred_id:
            raise ValueError("prediction_id must be a non-empty string.")
        if not clean_part_id:
            raise ValueError("participant_id must be a non-empty string.")
        if clean_part_type not in ("human", "agent"):
            raise ValueError(
                f"participant_type must be 'human' or 'agent', got {participant_type!r}"
            )
        if not clean_niche_id:
            raise ValueError("niche_id must be a non-empty string.")
        if not clean_thesis:
            raise ValueError("thesis must be a non-empty string.")

        prob = float(predicted_probability)
        if not math.isfinite(prob) or not (0.0 <= prob <= 1.0):
            raise ValueError(
                f"predicted_probability must be in [0.0, 1.0], got {predicted_probability!r}"
            )

        created_at = _utc_now_iso()
        try:
            with self._conn:
                self._conn.execute(
                    """
                    INSERT INTO predictions (
                        prediction_id, participant_id, participant_type,
                        niche_id, predicted_probability, thesis, created_at_utc
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        clean_pred_id,
                        clean_part_id,
                        clean_part_type,
                        clean_niche_id,
                        prob,
                        clean_thesis,
                        created_at,
                    ),
                )
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                f"Duplicate prediction_id {clean_pred_id!r} already exists in ledger."
            ) from exc

        return self.record_event(
            event_type="PREDICTION_RECORDED",
            subject_id=clean_pred_id,
            payload={
                "prediction_id": clean_pred_id,
                "participant_id": clean_part_id,
                "participant_type": clean_part_type,
                "niche_id": clean_niche_id,
                "predicted_probability": prob,
                "thesis": clean_thesis,
                "created_at_utc": created_at,
            },
        )

    def resolve_prediction(self, prediction_id: str, outcome: int | bool) -> float:
        """Resolve a recorded prediction with binary outcome and return its Brier error."""
        self._ensure_open()
        clean_pred_id = prediction_id.strip()
        if not clean_pred_id:
            raise ValueError("prediction_id must be a non-empty string.")

        if isinstance(outcome, bool):
            outcome_int = 1 if outcome else 0
        elif isinstance(outcome, int) and outcome in (0, 1):
            outcome_int = outcome
        else:
            raise ValueError(f"outcome must be bool or int in {{0, 1}}, got {outcome!r}")

        row = self._conn.execute(
            """
            SELECT participant_id, predicted_probability, resolved_outcome
            FROM predictions
            WHERE prediction_id = ?
            """,
            (clean_pred_id,),
        ).fetchone()

        if row is None:
            raise ValueError(f"Unknown prediction_id: {clean_pred_id!r}")
        if row["resolved_outcome"] is not None:
            raise ValueError(f"Prediction {clean_pred_id!r} has already been resolved.")

        prob = float(row["predicted_probability"])
        brier_component = (prob - float(outcome_int)) ** 2
        resolved_at = _utc_now_iso()

        with self._conn:
            self._conn.execute(
                """
                UPDATE predictions
                SET resolved_outcome = ?, brier_component = ?, resolved_at_utc = ?
                WHERE prediction_id = ?
                """,
                (outcome_int, brier_component, resolved_at, clean_pred_id),
            )

        self.record_event(
            event_type="PREDICTION_RESOLVED",
            subject_id=clean_pred_id,
            payload={
                "prediction_id": clean_pred_id,
                "participant_id": str(row["participant_id"]),
                "predicted_probability": prob,
                "outcome": outcome_int,
                "brier_component": brier_component,
                "resolved_at_utc": resolved_at,
            },
        )
        return brier_component

    def compute_brier_score(self, participant_id: str | None = None) -> float | None:
        """Compute mean Brier score across resolved predictions (lower is better)."""
        self._ensure_open()
        if participant_id is not None:
            clean_part = participant_id.strip()
            rows = self._conn.execute(
                """
                SELECT brier_component
                FROM predictions
                WHERE resolved_outcome IS NOT NULL AND participant_id = ?
                ORDER BY rowid ASC
                """,
                (clean_part,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """
                SELECT brier_component
                FROM predictions
                WHERE resolved_outcome IS NOT NULL
                ORDER BY rowid ASC
                """
            ).fetchall()

        if not rows:
            return None

        values = [float(r["brier_component"]) for r in rows]
        return sum(values) / len(values)

    def verify_chain_integrity(self) -> tuple[bool, int]:
        """Recompute all SHA-256 links and return ``(is_valid, verified_entry_count)``."""
        self._ensure_open()
        rows = self._conn.execute(
            """
            SELECT seq, timestamp_utc, event_type, subject_id,
                   payload_json, prev_hash, entry_hash
            FROM audit_events
            ORDER BY seq ASC
            """
        ).fetchall()

        expected_seq = 1
        expected_prev = self.GENESIS_HASH
        verified_count = 0

        for row in rows:
            seq = int(row["seq"])
            prev_hash = str(row["prev_hash"])
            entry_hash = str(row["entry_hash"])
            raw_payload = str(row["payload_json"])

            if seq != expected_seq or prev_hash != expected_prev:
                return (False, verified_count)

            try:
                parsed_payload = json.loads(raw_payload)
            except json.JSONDecodeError:
                return (False, verified_count)

            if _canonical_json(parsed_payload) != raw_payload:
                return (False, verified_count)

            recomputed_hash = self._compute_entry_hash(
                seq=seq,
                timestamp_utc=str(row["timestamp_utc"]),
                event_type=str(row["event_type"]),
                subject_id=str(row["subject_id"]),
                payload=parsed_payload,
                prev_hash=prev_hash,
            )
            if recomputed_hash != entry_hash:
                return (False, verified_count)

            verified_count += 1
            expected_seq += 1
            expected_prev = entry_hash

        return (True, verified_count)

    def list_events(self, limit: int = 50) -> list[dict[str, Any]]:
        """Return up to ``limit`` latest audit events in chronological chain order."""
        self._ensure_open()
        if limit <= 0:
            raise ValueError(f"limit must be positive, got {limit}")

        rows = self._conn.execute(
            """
            SELECT seq, timestamp_utc, event_type, subject_id,
                   payload_json, prev_hash, entry_hash
            FROM (
                SELECT seq, timestamp_utc, event_type, subject_id,
                       payload_json, prev_hash, entry_hash
                FROM audit_events
                ORDER BY seq DESC
                LIMIT ?
            )
            ORDER BY seq ASC
            """,
            (int(limit),),
        ).fetchall()

        return [
            {
                "seq": int(r["seq"]),
                "timestamp_utc": str(r["timestamp_utc"]),
                "event_type": str(r["event_type"]),
                "subject_id": str(r["subject_id"]),
                "payload": json.loads(str(r["payload_json"])),
                "prev_hash": str(r["prev_hash"]),
                "entry_hash": str(r["entry_hash"]),
            }
            for r in rows
        ]

    def _initialize_schema(self) -> None:
        with self._conn:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS audit_events (
                    seq INTEGER PRIMARY KEY,
                    timestamp_utc TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    subject_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL UNIQUE
                );

                CREATE TABLE IF NOT EXISTS predictions (
                    prediction_id TEXT PRIMARY KEY,
                    participant_id TEXT NOT NULL,
                    participant_type TEXT NOT NULL,
                    niche_id TEXT NOT NULL,
                    predicted_probability REAL NOT NULL,
                    thesis TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    resolved_outcome INTEGER,
                    brier_component REAL,
                    resolved_at_utc TEXT
                );
                """
            )

    @staticmethod
    def _compute_entry_hash(
        *,
        seq: int,
        timestamp_utc: str,
        event_type: str,
        subject_id: str,
        payload: dict[str, Any],
        prev_hash: str,
    ) -> str:
        envelope = _canonical_json(
            {
                "seq": seq,
                "timestamp_utc": timestamp_utc,
                "event_type": event_type,
                "subject_id": subject_id,
                "payload": payload,
                "prev_hash": prev_hash,
            }
        )
        return hashlib.sha256(envelope.encode("utf-8")).hexdigest()

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError("EpistemicLedger connection is closed.")
