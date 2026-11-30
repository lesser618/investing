"""Signal-to-Niche Synthesis & Neglect-Alpha Calibration Engine.

Transforms normalized ``RawSignalObservation`` streams from USAspending, openFDA,
GitHub, and deterministic snapshots into deduplicated ``NicheCandidate`` packets,
isolating extractive/crowded noise traps before invoking ``SignalCartographerBot``
for constitutional NACS ranking.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import hashlib
import re

from perennial.bots.signal_cartographer import SignalCartographerBot
from perennial.ledger import EpistemicLedger
from perennial.models import (
    NicheCandidate,
    NicheScorecard,
    OrgHealthTelemetry,
    RawSignalObservation,
)


def _clamp(value: float, lower: float, upper: float) -> float:
    """Bound ``value`` deterministically within ``[lower, upper]``."""
    return min(max(value, lower), upper)


def _slugify(text: str, max_len: int = 44) -> str:
    """Normalize arbitrary text into a lowercase snake_case identifier."""
    cleaned = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    if not cleaned:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]
        return f"niche_{digest}"
    return cleaned[:max_len].rstrip("_")


@dataclass(frozen=True, slots=True)
class _ClusterBlueprint:
    """Canonical micro-market blueprint for grouping corroborating domain signals."""

    niche_id: str
    name: str
    sector: str
    summary_prefix: str
    keywords: tuple[str, ...]
    structural_bottleneck: str


_CANONICAL_BLUEPRINTS: tuple[_ClusterBlueprint, ...] = (
    _ClusterBlueprint(
        niche_id="robotics_harmonic_bearing_metrology",
        name="Harmonic-Drive Cross-Roller Bearing & Actuator Backlash Metrology",
        sector="robotics",
        summary_prefix=(
            "NIST-traceable inline torsional hysteresis, cross-roller bearing runout, "
            "and harmonic flexspline fatigue test benches unlocking mid-tier robotics "
            "sustainment and surgical/industrial positioning reliability."
        ),
        keywords=(
            "harmonic",
            "bearing",
            "cross-roller",
            "backlash",
            "actuator",
            "positioning",
            "gantry",
            "pole",
            "camera",
            "x-ray",
            "source-skin-distance",
            "depot",
            "calibration",
        ),
        structural_bottleneck=(
            "Absence of open machine-readable actuator hysteresis & bearing runout "
            "acceptance certificates across tier-2 servo integrators and depot repair bays"
        ),
    ),
    _ClusterBlueprint(
        niche_id="robotics_ethercat_safety_conformance",
        name="EtherCAT FSoE Safety-Encoder & Deterministic Servo Conformance Commons",
        sector="robotics",
        summary_prefix=(
            "Open-source FailSafe-over-EtherCAT (FSoE) encoder conformance harnesses, "
            "sub-microsecond cycle-jitter analyzers, and vendor-neutral slave/master "
            "reference stacks for industrial and mobile manipulation cells."
        ),
        keywords=(
            "ethercat",
            "fsoe",
            "ros2",
            "servo",
            "encoder",
            "slave",
            "master",
            "fieldbus",
            "igh",
            "soem",
            "jitter",
            "protocol",
        ),
        structural_bottleneck=(
            "Maintainer starvation on open EtherCAT/FSoE conformance suites forcing "
            "independent robot builders into expensive single-vendor certification lock-in"
        ),
    ),
    _ClusterBlueprint(
        niche_id="am_recycled_titanium_libs_spectroscopy",
        name="Recycled Titanium Powder Oxygen-Pickup Inline Laser Spectroscopy",
        sector="additive_manufacturing",
        summary_prefix=(
            "Inline laser-induced breakdown spectroscopy (LIBS) sieve-loop sensors and "
            "cryptographic batch genealogy certifying interstitial O/N/H limits in "
            "recycled Ti-6Al-4V and superalloy LPBF powders."
        ),
        keywords=(
            "titanium",
            "ti-6al-4v",
            "powder",
            "oxygen",
            "libs",
            "spectroscopy",
            "weld",
            "implant",
            "cervical",
            "porous",
            "embrittlement",
            "alloy",
            "feedstock",
        ),
        structural_bottleneck=(
            "Multi-week offline inert-gas fusion lab queues forcing aerospace and "
            "medical AM operators to scrap reusable sieved titanium powder lots"
        ),
    ),
    _ClusterBlueprint(
        niche_id="am_multilaser_lpbf_acoustic_qa",
        name="Multi-Laser LPBF Spatter-Plume Acoustic & Toolpath Closed-Loop QA",
        sector="additive_manufacturing",
        summary_prefix=(
            "Vendor-neutral scan-vector G-code/CLI toolpath compilers paired with "
            "ultrasonic spatter-plume acoustic tomography to eliminate multi-laser "
            "stitch-zone lack-of-fusion defects in contract metal additive shops."
        ),
        keywords=(
            "gcode",
            "g-code",
            "slicer",
            "lpbf",
            "spatter",
            "acoustic",
            "toolpath",
            "multi-laser",
            "melt-pool",
            "scan-vector",
            "stitch",
        ),
        structural_bottleneck=(
            "Unmaintained open toolpath parsers and proprietary OEM melt-pool logs "
            "blocking cross-machine closed-loop acoustic layer qualification"
        ),
    ),
    _ClusterBlueprint(
        niche_id="grid_substation_sf6_free_interrupters",
        name="Distribution Substation SF6-Free Vacuum Interrupter & Bushing Retrofit Kits",
        sector="industrial_grid_water",
        summary_prefix=(
            "Drop-in 15kV-38kV SF6-free vacuum interrupter cassettes and standardized "
            "composite dielectric bushing adapters cutting municipal and rural cooperative "
            "substation switchgear retrofit lead times."
        ),
        keywords=(
            "substation",
            "sf6",
            "vacuum",
            "interrupter",
            "switchgear",
            "bushing",
            "transformer",
            "15kv",
            "38kv",
            "doe",
            "grid",
        ),
        structural_bottleneck=(
            "Non-interchangeable legacy switchgear bushing geometries and 30-month "
            "high-voltage impulse test bay backlogs stranding rural distribution upgrades"
        ),
    ),
    _ClusterBlueprint(
        niche_id="municipal_scada_optical_diode_telemetry",
        name="Class III Municipal Water & SCADA Deterministic Optical Diode Gateways",
        sector="industrial_grid_water",
        summary_prefix=(
            "DIN-rail hardware-enforced unidirectional optical data diodes, sterile "
            "valve/pressure loop verifiers, and memory-safe Modbus/DNP3 protocol "
            "sanitizers for Class III water districts and critical process skids."
        ),
        keywords=(
            "scada",
            "modbus",
            "dnp3",
            "diode",
            "optical",
            "water",
            "valve",
            "pump",
            "steril",
            "packaging",
            "seal",
            "plc",
            "telemetry",
            "assay",
            "culture",
        ),
        structural_bottleneck=(
            "Starved open Modbus/DNP3 framing libraries and unverified analog valve/seal "
            "telemetry loops leaving small utilities exposed to silent process excursions"
        ),
    ),
)

_EXTRACTIVE_KEYWORDS: tuple[str, ...] = (
    "extractive",
    "rent-seeking",
    "arbitrage",
    "tollbooth",
    "captive drm",
    "drm powder",
    "drm lock-in",
    "fee-escalation",
    "upcoding",
    "surprise-billing",
    "click-bait",
    "ad-exchange",
    "predatory",
    "ransom",
)


class NicheSignalSynthesizer:
    """Deduplicates raw anomaly observations into calibrated ``NicheCandidate`` packets."""

    def __init__(
        self,
        *,
        ledger: EpistemicLedger | None = None,
        cartographer: SignalCartographerBot | None = None,
    ) -> None:
        self._ledger: EpistemicLedger | None = ledger
        self._cartographer: SignalCartographerBot | None = cartographer

    @staticmethod
    def is_extractive_observation(observation: RawSignalObservation) -> bool:
        """Detect rent-seeking, captive-DRM, or hyper-crowded noise observations."""
        text = f"{observation.title} {observation.bottleneck_evidence}".lower()
        if any(marker in text for marker in _EXTRACTIVE_KEYWORDS):
            return True
        if observation.crowding_estimate > 0.80:
            return True
        if (
            observation.pain_severity < 0.25
            and observation.unlockability_estimate < 0.25
        ):
            return True
        return False

    def synthesize_candidates(
        self,
        observations: Sequence[RawSignalObservation],
    ) -> list[NicheCandidate]:
        """Transform ``RawSignalObservation`` records into deduplicated ``NicheCandidate`` items."""
        deduped_obs = self._deduplicate_observations(observations)
        if not deduped_obs:
            return []

        clusters: dict[str, list[RawSignalObservation]] = {}
        cluster_meta: dict[str, tuple[_ClusterBlueprint | None, bool]] = {}

        for obs in deduped_obs:
            cluster_key, blueprint, is_extractive = self._route_observation(obs)
            if cluster_key not in clusters:
                clusters[cluster_key] = []
                cluster_meta[cluster_key] = (blueprint, is_extractive)
            clusters[cluster_key].append(obs)

        synthesized: list[NicheCandidate] = []
        for cluster_key, group in clusters.items():
            blueprint, is_extractive = cluster_meta[cluster_key]
            candidate = self._build_candidate(
                cluster_key=cluster_key,
                group=group,
                blueprint=blueprint,
                is_extractive=is_extractive,
            )
            synthesized.append(candidate)

        return synthesized

    def synthesize_and_rank(
        self,
        observations: Sequence[RawSignalObservation],
        *,
        telemetry: OrgHealthTelemetry | None = None,
        ledger: EpistemicLedger | None = None,
    ) -> tuple[tuple[NicheCandidate, ...], tuple[NicheScorecard, ...]]:
        """Synthesize candidates and rank them via ``SignalCartographerBot``."""
        candidates = tuple(self.synthesize_candidates(observations))
        effective_ledger = ledger if ledger is not None else self._ledger
        if self._cartographer is not None and ledger is None:
            bot = self._cartographer
        else:
            bot = SignalCartographerBot(ledger=effective_ledger)

        if not candidates:
            bot.verify_constitutional_charter(telemetry)
            return ((), ())

        ranked = tuple(
            bot.scan_and_prepare_dyad_briefs(candidates, telemetry=telemetry)
        )
        return (candidates, ranked)

    @staticmethod
    def _deduplicate_observations(
        observations: Sequence[RawSignalObservation],
    ) -> list[RawSignalObservation]:
        """Remove duplicate ``observation_id`` or identical source/title observations."""
        seen_ids: set[str] = set()
        seen_fingerprints: set[tuple[str, str, str, str]] = set()
        unique: list[RawSignalObservation] = []

        for obs in observations:
            if not isinstance(obs, RawSignalObservation):
                raise TypeError(
                    f"Expected RawSignalObservation, got {type(obs).__name__}"
                )
            obs_id = obs.observation_id.strip()
            fingerprint = (
                str(obs.source_kind),
                obs.sector.strip().lower(),
                " ".join(obs.title.lower().split()),
                obs.source_url.strip().lower(),
            )
            if obs_id in seen_ids or fingerprint in seen_fingerprints:
                continue
            seen_ids.add(obs_id)
            seen_fingerprints.add(fingerprint)
            unique.append(obs)

        return unique

    def _route_observation(
        self,
        obs: RawSignalObservation,
    ) -> tuple[str, _ClusterBlueprint | None, bool]:
        """Assign an observation to an isolated extractive bucket or domain blueprint."""
        sector = obs.sector.strip().lower() or "frontier_industrial"
        if self.is_extractive_observation(obs):
            trap_id = f"trap_{_slugify(obs.title, max_len=38)}"
            return (trap_id, None, True)

        haystack = f"{obs.title} {obs.bottleneck_evidence} {obs.source_url}".lower()
        best_bp: _ClusterBlueprint | None = None
        best_hits = 0

        for bp in _CANONICAL_BLUEPRINTS:
            if bp.sector != sector:
                continue
            hits = sum(1 for kw in bp.keywords if kw in haystack)
            if hits > best_hits:
                best_hits = hits
                best_bp = bp

        if best_bp is not None and best_hits > 0:
            return (best_bp.niche_id, best_bp, False)

        # Fallback for custom sectors or novel domain titles in live/test streams.
        fallback_id = f"{_slugify(sector, max_len=20)}_{_slugify(obs.title, max_len=28)}"
        return (fallback_id, None, False)

    @staticmethod
    def _build_candidate(
        *,
        cluster_key: str,
        group: Sequence[RawSignalObservation],
        blueprint: _ClusterBlueprint | None,
        is_extractive: bool,
    ) -> NicheCandidate:
        """Calibrate a ``NicheCandidate`` from one or more corroborating observations."""
        primary = group[0]
        sector = blueprint.sector if blueprint is not None else primary.sector

        distinct_kinds = {obs.source_kind for obs in group}
        corroboration_bonus = max(len(distinct_kinds) - 1, 0)

        mean_demand = sum(max(o.demand_dollars_musd, 1.0) for o in group) / len(group)
        max_pain = max(_clamp(o.pain_severity, 0.0, 1.0) for o in group)
        mean_pain = sum(_clamp(o.pain_severity, 0.0, 1.0) for o in group) / len(group)
        mean_crowding = sum(_clamp(o.crowding_estimate, 0.0, 1.0) for o in group) / len(
            group
        )
        max_unlock = max(_clamp(o.unlockability_estimate, 0.0, 1.0) for o in group)
        mean_unlock = sum(
            _clamp(o.unlockability_estimate, 0.0, 1.0) for o in group
        ) / len(group)

        signal_sources = tuple(
            dict.fromkeys(
                f"[{o.source_kind.value}] {o.title} ({o.source_url})" for o in group
            )
        )

        raw_bottlenecks: list[str] = [
            o.bottleneck_evidence for o in group if o.bottleneck_evidence.strip()
        ]
        if blueprint is not None and blueprint.structural_bottleneck not in raw_bottlenecks:
            raw_bottlenecks.append(blueprint.structural_bottleneck)
        elif not is_extractive and len(raw_bottlenecks) < 2:
            raw_bottlenecks.append(
                f"Lack of vendor-neutral open verification standard across {sector.replace('_', ' ')} counterparties"
            )

        if is_extractive:
            if len(raw_bottlenecks) < 2:
                raw_bottlenecks.append(
                    "Predatory rent-seeking extraction (>30% Canon III ceiling) and consensus crowding fragility"
                )
            tam_musd = round(_clamp(mean_demand, 25.0, 450.0), 2)
            pain = round(_clamp(0.50 * max_pain + 0.50 * mean_pain, 0.05, 0.45), 4)
            crowding = round(_clamp(max(mean_crowding, 0.45), 0.45, 0.98), 4)
            unlockability = round(
                _clamp(0.50 * max_unlock + 0.50 * mean_unlock, 0.05, 0.35), 4
            )
            upside_multiple = round(_clamp(2.5 + 5.0 * unlockability, 2.2, 8.0), 2)
            # Strictly > 0.35 whenever extractive flag is detected (Canon III hard veto).
            extraction_ratio = round(
                _clamp(0.39 + 0.26 * crowding - 0.08 * unlockability, 0.38, 0.72),
                4,
            )
            externality = round(_clamp(-0.20 - 0.35 * crowding, -0.80, -0.15), 4)
            fragility = round(_clamp(0.68 + 0.22 * crowding, 0.72, 0.95), 4)
            name = primary.title
            summary = (
                f"Extractive/crowded anomaly flagged during cartography ({sector}): "
                f"{primary.bottleneck_evidence}"
            )
        else:
            tam_musd = round(
                _clamp(mean_demand * (1.0 + 0.12 * corroboration_bonus), 18.0, 240.0),
                2,
            )
            pain = round(_clamp(0.65 * max_pain + 0.35 * mean_pain, 0.55, 0.96), 4)
            crowding = round(_clamp(mean_crowding, 0.08, 0.65), 4)
            unlockability = round(
                _clamp(
                    0.60 * max_unlock + 0.40 * mean_unlock + 0.02 * corroboration_bonus,
                    0.55,
                    0.95,
                ),
                4,
            )
            upside_multiple = round(
                _clamp(
                    8.5
                    + 13.5 * unlockability
                    + 5.5 * (1.0 - crowding)
                    + 1.5 * corroboration_bonus,
                    9.5,
                    32.0,
                ),
                2,
            )
            # Strictly <= 0.22 for genuine tooling/hardware bottlenecks (Canon III cultivation).
            extraction_ratio = round(
                _clamp(0.09 + 0.11 * crowding - 0.02 * unlockability, 0.08, 0.21),
                4,
            )
            externality = round(
                _clamp(
                    0.58 + 0.24 * unlockability + 0.12 * pain - 0.14 * crowding,
                    0.62,
                    0.95,
                ),
                4,
            )
            fragility = round(
                _clamp(
                    0.41
                    - 0.17 * unlockability
                    + 0.20 * crowding
                    - 0.03 * corroboration_bonus,
                    0.16,
                    0.44,
                ),
                4,
            )
            if blueprint is not None:
                name = blueprint.name
                corroborating_titles = "; ".join(o.title for o in group[:3])
                summary = (
                    f"{blueprint.summary_prefix} Corroborated by {len(group)} "
                    f"public-domain signal(s): {corroborating_titles}."
                )
            else:
                name = primary.title
                summary = (
                    f"Underserved {sector.replace('_', ' ')} engineering bottleneck "
                    f"synthesized from {len(group)} public signal(s): "
                    f"{primary.bottleneck_evidence}"
                )

        key_bottlenecks = tuple(dict.fromkeys(raw_bottlenecks))[:4]

        return NicheCandidate(
            niche_id=cluster_key,
            name=name,
            sector=sector,
            summary=summary,
            current_tam_musd=tam_musd,
            ten_year_upside_multiple=upside_multiple,
            unmet_pain_intensity=pain,
            incumbent_crowding_index=crowding,
            coordination_unlockability=unlockability,
            estimated_extraction_ratio=extraction_ratio,
            positive_externality_score=externality,
            counterparty_fragility_index=fragility,
            signal_sources=signal_sources,
            key_bottlenecks=key_bottlenecks,
        )
