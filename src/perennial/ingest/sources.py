"""Live public-domain signal adapters and deterministic snapshot fallback.

Implements zero-external-dependency HTTP connectors over ``urllib.request`` for:
1. USAspending top-tier agency procurement obligations & unobligated engineering backlogs.
2. openFDA medical/laboratory/industrial device recall hardware failure modes.
3. GitHub Search API maintainer-starved industrial & robotics protocol tooling.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
import hashlib
import json
import math
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
import urllib.request

from perennial.models import RawSignalObservation, SignalSourceKind

FetcherCallable = Callable[[str, dict[str, str] | None], Any]

DEFAULT_SECTORS: tuple[str, ...] = (
    "robotics",
    "additive_manufacturing",
    "industrial_grid_water",
)

_REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SNAPSHOT_PATH = _REPO_ROOT / "data" / "offline_signal_snapshot.json"


def _clamp(value: float, lower: float, upper: float) -> float:
    """Bound ``value`` deterministically within ``[lower, upper]``."""
    return min(max(value, lower), upper)


def _utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _normalize_iso_timestamp(raw: str | None, fallback: str) -> str:
    """Normalize YYYY-MM-DD or ISO-8601 timestamps into UTC ISO strings."""
    if not raw or not str(raw).strip():
        return fallback
    text = str(raw).strip()
    if len(text) == 10 and text[4:5] == "-" and text[7:8] == "-":
        return f"{text}T00:00:00Z"
    if len(text) == 8 and text.isdigit():
        return f"{text[:4]}-{text[4:6]}-{text[6:8]}T00:00:00Z"
    return text


def _short_digest(*parts: str) -> str:
    """Create a deterministic 10-hex-character identifier suffix."""
    joined = "|".join(p.strip() for p in parts)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:10]


def _resolve_snapshot_path(snapshot_path: str | Path | None) -> Path:
    """Resolve explicit or default offline signal snapshot path."""
    if snapshot_path is not None:
        return Path(snapshot_path)
    if DEFAULT_SNAPSHOT_PATH.exists():
        return DEFAULT_SNAPSHOT_PATH
    cwd_candidate = Path.cwd() / "data" / "offline_signal_snapshot.json"
    if cwd_candidate.exists():
        return cwd_candidate
    return DEFAULT_SNAPSHOT_PATH


def _observation_from_mapping(raw: Mapping[str, Any]) -> RawSignalObservation:
    """Deserialize a mapping into a validated ``RawSignalObservation``."""
    raw_kind = raw["source_kind"]
    source_kind = (
        raw_kind
        if isinstance(raw_kind, SignalSourceKind)
        else SignalSourceKind(str(raw_kind).strip())
    )
    return RawSignalObservation(
        observation_id=str(raw["observation_id"]).strip(),
        source_kind=source_kind,
        title=str(raw["title"]).strip(),
        sector=str(raw["sector"]).strip(),
        source_url=str(raw["source_url"]).strip(),
        observed_at_utc=str(raw["observed_at_utc"]).strip(),
        demand_dollars_musd=round(float(raw["demand_dollars_musd"]), 2),
        pain_severity=round(_clamp(float(raw["pain_severity"]), 0.0, 1.0), 4),
        crowding_estimate=round(_clamp(float(raw["crowding_estimate"]), 0.0, 1.0), 4),
        unlockability_estimate=round(
            _clamp(float(raw["unlockability_estimate"]), 0.0, 1.0), 4
        ),
        bottleneck_evidence=str(raw["bottleneck_evidence"]).strip(),
    )


def load_snapshot_observations(
    snapshot_path: str | Path | None = None,
) -> list[RawSignalObservation]:
    """Load deterministic ``RawSignalObservation`` items from ``offline_signal_snapshot.json``."""
    resolved = _resolve_snapshot_path(snapshot_path)
    payload = json.loads(resolved.read_text(encoding="utf-8"))
    if isinstance(payload, Mapping):
        raw_items = payload.get("observations", [])
    elif isinstance(payload, list):
        raw_items = payload
    else:
        raise ValueError(
            f"Snapshot JSON at {resolved} must be a dict or list, got {type(payload).__name__}"
        )
    if not isinstance(raw_items, Sequence):
        raise ValueError(f"'observations' in {resolved} must be a sequence.")
    return [_observation_from_mapping(item) for item in raw_items]


_SECTOR_AGENCY_ABBREVIATIONS: dict[str, tuple[str, ...]] = {
    "robotics": ("DOD", "NASA", "DOC", "NSF"),
    "additive_manufacturing": ("NASA", "DOD", "DOC", "DOE"),
    "industrial_grid_water": ("DOE", "EPA", "DOT", "DOI"),
}

_SECTOR_PROCUREMENT_ARCHETYPES: dict[str, tuple[str, str]] = {
    "robotics": (
        "Depot Robotics Harmonic-Drive & Cross-Roller Bearing Metrology Backlog",
        (
            "Mid-tier defense and space sustainment awards face multi-quarter "
            "lead times on NIST-traceable actuator backlash, harmonic-drive "
            "torsional stiffness, and cross-roller bearing runout test benches"
        ),
    ),
    "additive_manufacturing": (
        "Qualified Metal LPBF Recycled Titanium Powder & Inline Spectroscopy Gap",
        (
            "Flight and defense powder-bed fusion programs experience severe "
            "unobligated qualification queues due to offline interstitial "
            "oxygen/nitrogen assay bottlenecks on sieved Ti-6Al-4V feedstock"
        ),
    ),
    "industrial_grid_water": (
        "Substation SF6-Free Vacuum Interrupter & Municipal SCADA Retrofit Queue",
        (
            "Grid and water infrastructure obligations accumulate multi-year "
            "execution lags across 15kV-38kV vacuum interrupter bushing retrofits "
            "and hardware-enforced municipal OT optical telemetry gateways"
        ),
    ),
}


class LiveSignalIngestor:
    """Zero-dependency public API signal cartographer with deterministic fallback."""

    USER_AGENT: str = "Perennial-Institution-Cartographer/1.0"
    USASPENDING_TOPTIER_URL: str = (
        "https://api.usaspending.gov/api/v2/references/toptier_agencies/"
        "?sort=budget_authority_amount&order=desc"
    )
    OPENFDA_DEVICE_RECALL_URL: str = "https://api.fda.gov/device/recall.json?limit=5"
    GITHUB_REPO_SEARCH_URL: str = "https://api.github.com/search/repositories"

    SECTOR_GITHUB_TOPICS: dict[str, str] = {
        "robotics": "ethercat",
        "additive_manufacturing": "gcode",
        "industrial_grid_water": "modbus",
    }

    def __init__(
        self,
        *,
        timeout_seconds: float = 6.0,
        fetcher: FetcherCallable | None = None,
        snapshot_path: str | Path | None = None,
    ) -> None:
        if timeout_seconds <= 0:
            raise ValueError(f"timeout_seconds must be positive, got {timeout_seconds}")
        self.timeout_seconds: float = float(timeout_seconds)
        self._fetcher: FetcherCallable | None = fetcher
        self.snapshot_path: Path = _resolve_snapshot_path(snapshot_path)

    def _fetch_json(
        self,
        url: str,
        extra_headers: dict[str, str] | None = None,
    ) -> Any:
        """Fetch and decode JSON from ``url`` using ``self._fetcher`` or ``urllib.request``."""
        headers: dict[str, str] = {
            "User-Agent": self.USER_AGENT,
            "Accept": "application/json",
        }
        if extra_headers:
            headers.update(extra_headers)

        if self._fetcher is not None:
            raw_result = self._fetcher(url, headers)
            if isinstance(raw_result, bytes):
                return json.loads(raw_result.decode("utf-8", errors="replace"))
            if isinstance(raw_result, str):
                return json.loads(raw_result)
            return raw_result

        request = urllib.request.Request(url, headers=headers, method="GET")
        with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
            body = response.read().decode("utf-8", errors="replace")
            return json.loads(body)

    def fetch_usaspending_signals(
        self,
        sectors: Sequence[str] = DEFAULT_SECTORS,
    ) -> list[RawSignalObservation]:
        """Query USAspending top-tier agency obligations and extract procurement bottlenecks."""
        normalized_sectors = [s.strip() for s in sectors if s and s.strip()]
        if not normalized_sectors:
            return []

        payload = self._fetch_json(self.USASPENDING_TOPTIER_URL)
        results = payload.get("results", []) if isinstance(payload, Mapping) else []
        if not isinstance(results, Sequence) or not results:
            raise ValueError("USAspending payload returned no agency 'results'.")

        by_abbrev: dict[str, Mapping[str, Any]] = {}
        valid_agencies: list[Mapping[str, Any]] = []
        for entry in results:
            if isinstance(entry, Mapping):
                valid_agencies.append(entry)
                abbrev = str(entry.get("abbreviation") or "").strip().upper()
                if abbrev:
                    by_abbrev[abbrev] = entry

        if not valid_agencies:
            raise ValueError("USAspending 'results' contained no valid agency mappings.")

        observed_at = _utc_now_iso()
        observations: list[RawSignalObservation] = []

        for idx, sector in enumerate(normalized_sectors):
            target_abbrevs = _SECTOR_AGENCY_ABBREVIATIONS.get(sector, ())
            matched = [by_abbrev[a] for a in target_abbrevs if a in by_abbrev]
            if not matched:
                matched = [valid_agencies[idx % len(valid_agencies)]]

            total_budget = sum(
                max(float(a.get("budget_authority_amount") or 0.0), 0.0)
                for a in matched
            )
            total_obligated = sum(
                max(float(a.get("obligated_amount") or 0.0), 0.0)
                for a in matched
            )
            unobligated = max(total_budget - total_obligated, 0.0)
            unobligated_ratio = (
                _clamp(unobligated / total_budget, 0.04, 0.85)
                if total_budget > 0.0
                else 0.28
            )
            budget_billions = max(total_budget / 1_000_000_000.0, 0.25)

            demand_musd = round(
                _clamp(
                    32.0
                    + 16.5 * math.log1p(budget_billions)
                    + 42.0 * unobligated_ratio,
                    24.0,
                    185.0,
                ),
                2,
            )
            pain_severity = round(
                _clamp(0.76 + 0.24 * unobligated_ratio, 0.74, 0.93),
                4,
            )
            crowding_estimate = round(
                _clamp(0.24 - 0.12 * unobligated_ratio, 0.12, 0.28),
                4,
            )
            unlockability = round(
                _clamp(0.80 + 0.14 * unobligated_ratio, 0.78, 0.91),
                4,
            )

            agency_labels = ", ".join(
                str(a.get("abbreviation") or a.get("agency_name") or "Federal")
                for a in matched[:3]
            )
            active_fy = str(matched[0].get("active_fy") or "2026")
            archetype_title, archetype_note = _SECTOR_PROCUREMENT_ARCHETYPES.get(
                sector,
                (
                    f"Federal Mid-Tier {sector.replace('_', ' ').title()} Qualification Backlog",
                    f"Unobligated procurement authority across {agency_labels} highlights sub-tier qualification bottlenecks",
                ),
            )

            obs_id = f"usa-{sector}-{_short_digest(sector, agency_labels, active_fy)}"
            evidence = (
                f"{archetype_note} (FY{active_fy} {agency_labels}: "
                f"${total_budget / 1e9:,.1f}B budget authority vs "
                f"${total_obligated / 1e9:,.1f}B obligated; "
                f"{unobligated_ratio * 100.0:.1f}% unobligated execution gap)."
            )

            observations.append(
                RawSignalObservation(
                    observation_id=obs_id,
                    source_kind=SignalSourceKind.USASPENDING_PROCUREMENT,
                    title=f"{archetype_title} ({agency_labels})",
                    sector=sector,
                    source_url=self.USASPENDING_TOPTIER_URL,
                    observed_at_utc=observed_at,
                    demand_dollars_musd=demand_musd,
                    pain_severity=pain_severity,
                    crowding_estimate=crowding_estimate,
                    unlockability_estimate=unlockability,
                    bottleneck_evidence=evidence,
                )
            )

        return observations

    def fetch_openfda_device_signals(
        self,
        sectors: Sequence[str] = DEFAULT_SECTORS,
    ) -> list[RawSignalObservation]:
        """Query openFDA device recalls to isolate hardware/metrology failure bottlenecks."""
        normalized_sectors = [s.strip() for s in sectors if s and s.strip()]
        if not normalized_sectors:
            return []

        payload = self._fetch_json(self.OPENFDA_DEVICE_RECALL_URL)
        results = payload.get("results", []) if isinstance(payload, Mapping) else []
        if not isinstance(results, Sequence) or not results:
            raise ValueError("openFDA device recall payload returned no 'results'.")

        fallback_now = _utc_now_iso()
        observations: list[RawSignalObservation] = []
        seen_recall_keys: set[str] = set()
        sector_counts: dict[str, int] = {s: 0 for s in normalized_sectors}

        for idx, record in enumerate(results):
            if not isinstance(record, Mapping):
                continue

            recall_num = str(
                record.get("product_res_number")
                or record.get("res_event_number")
                or record.get("cfres_id")
                or f"idx-{idx}"
            ).strip()
            if recall_num in seen_recall_keys:
                continue
            seen_recall_keys.add(recall_num)

            product_desc = " ".join(str(record.get("product_description") or "").split())
            reason = " ".join(str(record.get("reason_for_recall") or "").split())
            root_cause = " ".join(str(record.get("root_cause_description") or "Hardware nonconformance").split())
            recalling_firm = " ".join(str(record.get("recalling_firm") or "OEM Manufacturer").split())
            openfda_meta = record.get("openfda")
            device_name = ""
            if isinstance(openfda_meta, Mapping):
                raw_dev = openfda_meta.get("device_name")
                if isinstance(raw_dev, list) and raw_dev:
                    device_name = str(raw_dev[0]).strip()
                elif isinstance(raw_dev, str):
                    device_name = raw_dev.strip()

            sector, failure_label, pain_boost = self._classify_fda_recall_sector(
                text=f"{product_desc} {reason} {root_cause} {device_name}",
                allowed_sectors=normalized_sectors,
                sector_counts=sector_counts,
                fallback_index=idx,
            )
            if sector_counts.get(sector, 0) >= 2:
                continue
            sector_counts[sector] = sector_counts.get(sector, 0) + 1

            short_product = (device_name or product_desc or "Regulated Hardware Assembly")[:72].rstrip(" ,;:-")
            short_reason = (reason or root_cause)[:180].rstrip(" ,;:-")
            posted_utc = _normalize_iso_timestamp(
                record.get("event_date_posted") or record.get("event_date_initiated"),
                fallback_now,
            )

            demand_musd = round(
                _clamp(44.0 + 28.0 * pain_boost + 4.5 * (idx % 4), 34.0, 118.0),
                2,
            )
            pain_severity = round(_clamp(0.80 + 0.11 * pain_boost, 0.78, 0.93), 4)
            crowding_estimate = round(_clamp(0.19 - 0.04 * pain_boost, 0.13, 0.25), 4)
            unlockability = round(_clamp(0.82 + 0.07 * pain_boost, 0.80, 0.90), 4)

            obs_id = f"fda-{sector}-{_short_digest(recall_num, sector)}"
            source_url = (
                f"https://api.fda.gov/device/recall.json"
                f"?search=product_res_number:%22{quote(recall_num)}%22&limit=1"
            )
            evidence = (
                f"FDA Recall {recall_num} ({recalling_firm}; root cause: {root_cause}) "
                f"exposes {failure_label.lower()}: {short_reason}."
            )

            observations.append(
                RawSignalObservation(
                    observation_id=obs_id,
                    source_kind=SignalSourceKind.OPENFDA_DEVICE_BOTTLENECK,
                    title=f"FDA Hardware Recall {recall_num}: {failure_label} in {short_product}",
                    sector=sector,
                    source_url=source_url,
                    observed_at_utc=posted_utc,
                    demand_dollars_musd=demand_musd,
                    pain_severity=pain_severity,
                    crowding_estimate=crowding_estimate,
                    unlockability_estimate=unlockability,
                    bottleneck_evidence=evidence,
                )
            )

        if not observations:
            raise ValueError("openFDA recall results yielded zero parseable observations.")

        return observations

    def fetch_github_starvation_signals(
        self,
        sectors: Sequence[str] = DEFAULT_SECTORS,
    ) -> list[RawSignalObservation]:
        """Query GitHub Search API for maintainer-starved industrial protocol repositories."""
        normalized_sectors = [s.strip() for s in sectors if s and s.strip()]
        if not normalized_sectors:
            return []

        fallback_now = _utc_now_iso()
        observations: list[RawSignalObservation] = []
        sector_errors: list[str] = []

        for sector in normalized_sectors:
            topic = self.SECTOR_GITHUB_TOPICS.get(
                sector,
                sector.lower().replace("_", "-"),
            )
            url = (
                f"{self.GITHUB_REPO_SEARCH_URL}"
                f"?q=topic:{quote(topic)}+stars:15..600&sort=updated&order=asc&per_page=3"
            )
            try:
                payload = self._fetch_json(url)
            except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
                sector_errors.append(f"{sector}({topic}): {type(exc).__name__}: {exc}")
                continue

            items = payload.get("items", []) if isinstance(payload, Mapping) else []
            if not isinstance(items, Sequence) or not items:
                sector_errors.append(f"{sector}({topic}): empty repository search items")
                continue

            valid_repos = [r for r in items if isinstance(r, Mapping)]
            if not valid_repos:
                continue

            # Select the highest-leverage starved repository (adoption * staleness).
            best_repo = max(
                valid_repos,
                key=lambda r: (
                    int(r.get("stargazers_count") or 0)
                    + 2 * int(r.get("forks_count") or 0)
                    + 3 * int(r.get("open_issues_count") or 0)
                ),
            )

            full_name = str(best_repo.get("full_name") or f"open-infra/{topic}").strip()
            html_url = str(best_repo.get("html_url") or url).strip()
            description = " ".join(
                str(best_repo.get("description") or f"Open {topic} industrial protocol library").split()
            )[:160]
            stars = max(int(best_repo.get("stargazers_count") or 25), 1)
            forks = max(int(best_repo.get("forks_count") or 0), 0)
            open_issues = max(int(best_repo.get("open_issues_count") or 0), 0)
            pushed_at = str(best_repo.get("pushed_at") or best_repo.get("updated_at") or fallback_now).strip()
            staleness_years = self._estimate_staleness_years(pushed_at)

            adoption_factor = _clamp(
                math.log1p(stars + 2 * forks) / math.log1p(700.0),
                0.20,
                1.0,
            )
            starvation_factor = _clamp(staleness_years / 5.0, 0.25, 1.0)

            demand_musd = round(
                _clamp(26.0 + 42.0 * adoption_factor + 18.0 * starvation_factor, 24.0, 92.0),
                2,
            )
            pain_severity = round(
                _clamp(0.76 + 0.10 * starvation_factor + 0.06 * adoption_factor, 0.76, 0.92),
                4,
            )
            crowding_estimate = round(
                _clamp(0.21 - 0.08 * starvation_factor, 0.11, 0.22),
                4,
            )
            unlockability = round(
                _clamp(0.84 + 0.08 * starvation_factor, 0.83, 0.93),
                4,
            )

            obs_id = f"gh-{sector}-{_short_digest(full_name, topic)}"
            evidence = (
                f"Maintainer-starved {topic.upper()} infrastructure repo '{full_name}' "
                f"({stars} stars, {forks} forks, {open_issues} open issues, last push {pushed_at}; "
                f"~{staleness_years:.1f}y staleness): {description}."
            )

            observations.append(
                RawSignalObservation(
                    observation_id=obs_id,
                    source_kind=SignalSourceKind.GITHUB_INFRA_STARVATION,
                    title=f"Starved {topic.upper()} Protocol Commons: {full_name}",
                    sector=sector,
                    source_url=html_url,
                    observed_at_utc=_normalize_iso_timestamp(
                        best_repo.get("updated_at") or pushed_at,
                        fallback_now,
                    ),
                    demand_dollars_musd=demand_musd,
                    pain_severity=pain_severity,
                    crowding_estimate=crowding_estimate,
                    unlockability_estimate=unlockability,
                    bottleneck_evidence=evidence,
                )
            )

        if not observations and sector_errors:
            raise URLError("; ".join(sector_errors))

        return observations

    def collect_observations(
        self,
        *,
        sectors: Sequence[str] = DEFAULT_SECTORS,
        live: bool = True,
    ) -> tuple[list[RawSignalObservation], str, tuple[str, ...]]:
        """Collect observations from live APIs or deterministic snapshot with graceful fallback.

        Returns ``(observations, mode, errors)`` where ``mode`` is one of:
        - ``"offline_snapshot"`` when ``live=False``
        - ``"live"`` when ``live=True`` and at least one live observation succeeds
        - ``"offline_fallback"`` when ``live=True`` and all live endpoints fail
        """
        normalized_sectors = tuple(
            dict.fromkeys(s.strip() for s in sectors if s and s.strip())
        )
        sector_set = set(normalized_sectors)

        if not live:
            snap_obs = [
                obs
                for obs in load_snapshot_observations(self.snapshot_path)
                if not sector_set or obs.sector in sector_set
            ]
            return (snap_obs, "offline_snapshot", ())

        live_observations: list[RawSignalObservation] = []
        errors: list[str] = []

        adapters: tuple[
            tuple[str, Callable[[Sequence[str]], list[RawSignalObservation]]],
            ...,
        ] = (
            (
                SignalSourceKind.USASPENDING_PROCUREMENT.value,
                self.fetch_usaspending_signals,
            ),
            (
                SignalSourceKind.OPENFDA_DEVICE_BOTTLENECK.value,
                self.fetch_openfda_device_signals,
            ),
            (
                SignalSourceKind.GITHUB_INFRA_STARVATION.value,
                self.fetch_github_starvation_signals,
            ),
        )

        for source_name, adapter_fn in adapters:
            try:
                fetched = adapter_fn(normalized_sectors)
                live_observations.extend(fetched)
            except (
                HTTPError,
                URLError,
                TimeoutError,
                OSError,
                ValueError,
                KeyError,
                json.JSONDecodeError,
            ) as exc:
                errors.append(f"{source_name}: {type(exc).__name__}: {exc}")

        if live_observations:
            return (live_observations, "live", tuple(errors))

        fallback_obs = [
            obs
            for obs in load_snapshot_observations(self.snapshot_path)
            if not sector_set or obs.sector in sector_set
        ]
        return (fallback_obs, "offline_fallback", tuple(errors))

    @staticmethod
    def _classify_fda_recall_sector(
        *,
        text: str,
        allowed_sectors: Sequence[str],
        sector_counts: Mapping[str, int],
        fallback_index: int,
    ) -> tuple[str, str, float]:
        """Map an FDA device recall narrative onto a hardware/metrology bottleneck sector."""
        lowered = text.lower()
        allowed_set = set(allowed_sectors)

        if "additive_manufacturing" in allowed_set and any(
            kw in lowered
            for kw in (
                "weld",
                "titanium",
                "alloy",
                "laser",
                "implant",
                "cervical",
                "spinal",
                "porous",
                "powder",
                "metallurg",
                "sinter",
            )
        ):
            return ("additive_manufacturing", "Metallurgical Joinery & Inline NDT QA", 0.88)

        if "robotics" in allowed_set and any(
            kw in lowered
            for kw in (
                "pole",
                "camera",
                "gantry",
                "arm",
                "actuator",
                "encoder",
                "motor",
                "harmonic",
                "bearing",
                "position",
                "x-ray",
                "source-skin-distance",
                "calibration",
                "robot",
            )
        ):
            return ("robotics", "Electromechanical Positioning & Calibration Metrology", 0.82)

        if "industrial_grid_water" in allowed_set and any(
            kw in lowered
            for kw in (
                "steril",
                "packaging",
                "valve",
                "pump",
                "water",
                "fluid",
                "seal",
                "membrane",
                "filter",
                "pressure",
                "culture",
                "assay",
            )
        ):
            return ("industrial_grid_water", "Sterile Seal & Process-Control Telemetry", 0.76)

        least_populated = min(
            allowed_sectors,
            key=lambda s: (sector_counts.get(s, 0), allowed_sectors.index(s)),
        )
        _ = fallback_index
        return (least_populated, "Precision Hardware Process-Control Assurance", 0.72)

    @staticmethod
    def _estimate_staleness_years(iso_timestamp: str) -> float:
        """Estimate years elapsed since ``iso_timestamp`` against UTC reference."""
        cleaned = iso_timestamp.strip()
        if cleaned.endswith("Z"):
            cleaned = cleaned[:-1] + "+00:00"
        try:
            pushed_dt = datetime.fromisoformat(cleaned)
            if pushed_dt.tzinfo is None:
                pushed_dt = pushed_dt.replace(tzinfo=UTC)
            now_dt = datetime.now(UTC)
            delta_days = max((now_dt - pushed_dt).total_seconds() / 86400.0, 30.0)
            return round(_clamp(delta_days / 365.25, 0.25, 10.0), 2)
        except ValueError:
            return 2.5
