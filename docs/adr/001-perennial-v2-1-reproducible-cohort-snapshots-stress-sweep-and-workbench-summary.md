# ADR-001: Perennial v2.1 Reproducible Cohort Snapshots, Stress Sweep, and Workbench Summary

- Status: Accepted
- Date: 2026-12-07

## Decision
Unify deterministic Cohort 001 JSON snapshots, adverse-regime gauntlet stress sweeps, and 127.0.0.1 /api/cohort/summary over SQLite WAL cohort_artifacts with strict anti-anchoring redaction.

## Tradeoff
Replays offline synthesis and Monte Carlo seeds during snapshot verification in exchange for zero cloud services or third-party dependencies.
