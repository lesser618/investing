# Changelog

All notable changes to The Perennial Institution are documented in this file.

## [2.1.0] - 2026-12-06

### Added
- **Bundled Package Data (`src/perennial/data/`)**: Packaged `seed_niches.json` and `offline_signal_snapshot.json` inside `perennial.data` with `pyproject.toml` package-data configuration and cwd/repo/package-data fallback loaders (`read_data_text`, `resolve_data_path`) across `perennial.ingest.sources`, `perennial.cli`, and `perennial.workbench.server`.
- **Expanded Public API & CLI Version**: Exported all v2.0 and v2.1 public classes, enums, and functions in `perennial.__init__` (`__version__ == "2.1.0"`) and added `-V` / `--version` to `perennial.cli`.
- **Workbench Health Endpoint**: Added `GET /api/health` on the local workbench server reporting liveness, version, bound host/port, SQLite `journal_mode`, and SHA-256 ledger `chain_valid` status.
- **Cohort 001 Persistence, Stress Gauntlet & Snapshot Bundles**: SQLite WAL mode (`configure_sqlite_connection`), atomic JSON writes (`atomic_write_json`), `cohort_artifacts` table, bounded stress scenarios (`run_gauntlet_stress`, `gauntlet --stress`), deterministic redacted Cohort 001 JSON snapshot export/offline replay verification (`snapshot --out` / `--verify`), and zero-CDN Cohort 001 summary UI (`GET /api/cohort/summary`).
- **Release Smoke Suite (`tests/test_release_v210_smoke.py`)**: End-to-end temp-dir CLI subprocess verification (`--version` -> `ingest --offline` -> `vault-seal` -> `vault-reveal` -> `gauntlet --stress` -> `snapshot` -> `serve` `127.0.0.1` `/api/health`).

### Changed
- **Strict IPv4 Loopback Binding**: Restricted `ALLOWED_LOOPBACK_HOSTS` in `perennial.workbench.server` (and `perennial serve`) strictly to `frozenset({"127.0.0.1"})`, rejecting `0.0.0.0`, `::1`, `localhost`, and non-loopback hosts, and fixed Windows Winsock TCP reset races when rejecting non-loopback `Origin` `POST` requests.
- **Release Hygiene**: Updated `.gitignore` for SQLite WAL/SHM sidecars, `.pytest_cache/`, build artifacts, and coverage outputs; added a 5-line quickstart to `README.md`.

### Verified
- **Test Suite**: **37** tests passing (`37 passed` via `.venv\Scripts\pytest.exe -q` and `Ran 37 tests ... OK` via `python -m unittest discover -s tests -v`), with `python scripts/swarm_ctl.py validate` returning `PASS`.
