"""Command-line interface and lifecycle workflows for The Perennial Institution.

Supports interactive Markdown/ASCII reporting and machine-readable ``--json``
output across all six institutional workflows:
- ``status``: Sustainability Sanctuary check + stress/circuit-breaker overrides
- ``audit-dogma``: Constitutional bot charter audit + predatory bot veto proof
- ``scan-niches``: Frontier Niche Cartography ranking + ethnographic scout briefs
- ``deliberate``: Blind-first human-agent dyadic underwriting + SHA-256 ledger lock
- ``cultivate``: Supply-graph resilience diagnosis + counter-cyclical stabilization
- ``simulate-flywheel``: End-to-end 6-stage institutional flywheel demonstration
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import asdict, dataclass, is_dataclass, replace
from enum import Enum
import json
import math
from pathlib import Path
import sys
from typing import Any

from perennial.bots import (
    CounterCyclicalStabilizerBot,
    DogmaViolationError,
    EcosystemCultivatorBot,
    SignalCartographerBot,
    SustainabilitySentinelBot,
    default_institutional_bots,
)
from perennial.collaboration import DyadicEngine
from perennial.dogma import DogmaConstitution
from perennial.frameworks import SustainabilityEngine
from perennial.ledger import EpistemicLedger
from perennial.models import (
    BlindPrior,
    BotManifest,
    BotRole,
    EcosystemNode,
    GuildCell,
    LifecycleStage,
    NicheCandidate,
    NicheScorecard,
    OrgHealthTelemetry,
    SupplyChainEdge,
    VerdictStatus,
)


@dataclass(frozen=True, slots=True)
class SampleEcosystemSpec:
    """Parsed sample ecosystem bundle loaded from ``data/seed_niches.json``."""

    niche_id: str
    name: str
    current_stage: LifecycleStage
    nodes: tuple[EcosystemNode, ...]
    edges: tuple[SupplyChainEdge, ...]
    fundamental_anchor_price: float = 100.0
    current_inventory_units: float = 450.0
    max_inventory_units: float = 1000.0


def _to_jsonable(obj: Any) -> Any:
    """Recursively convert typed domain models and enums into JSON-safe values."""
    if obj is None or isinstance(obj, (bool, int, str)):
        return obj
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, Path):
        return str(obj)
    if hasattr(obj, "to_dict") and callable(obj.to_dict):
        return _to_jsonable(obj.to_dict())
    if is_dataclass(obj) and not isinstance(obj, type):
        return _to_jsonable(asdict(obj))
    if isinstance(obj, dict):
        return {str(k): _to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_to_jsonable(v) for v in obj]
    return str(obj)


def _emit_json(payload: dict[str, Any]) -> None:
    """Write deterministic formatted JSON to stdout."""
    print(json.dumps(_to_jsonable(payload), indent=2, sort_keys=False))


def _render_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    """Render an ASCII-clean GitHub-flavored Markdown table."""
    str_headers = [str(h) for h in headers]
    normalized_rows = (
        [[str(cell) for cell in row] for row in rows]
        if rows
        else [["(none)" if idx == 0 else "-" for idx in range(len(str_headers))]]
    )
    widths = [len(h) for h in str_headers]
    for row in normalized_rows:
        for idx, cell in enumerate(row):
            if idx < len(widths):
                widths[idx] = max(widths[idx], len(cell))

    header_line = (
        "| "
        + " | ".join(h.ljust(widths[i]) for i, h in enumerate(str_headers))
        + " |"
    )
    sep_line = (
        "| "
        + " | ".join(":" + "-" * max(3, widths[i] - 1) for i in range(len(widths)))
        + " |"
    )
    body_lines = [
        "| "
        + " | ".join(
            (row[i] if i < len(row) else "").ljust(widths[i])
            for i in range(len(widths))
        )
        + " |"
        for row in normalized_rows
    ]
    return "\n".join([header_line, sep_line, *body_lines])


def _resolve_seed_data_path(explicit_path: str | None = None) -> Path:
    """Resolve ``data/seed_niches.json`` relative to cwd or repository root."""
    repo_root = Path(__file__).resolve().parents[2]
    if explicit_path is not None:
        direct = Path(explicit_path)
        if direct.exists():
            return direct
        repo_relative = repo_root / explicit_path
        if repo_relative.exists():
            return repo_relative
        raise FileNotFoundError(
            f"Seed niche dataset not found at {explicit_path!r} "
            f"(checked {direct.resolve()} and {repo_relative})."
        )

    cwd_default = Path.cwd() / "data" / "seed_niches.json"
    if cwd_default.exists():
        return cwd_default
    repo_default = repo_root / "data" / "seed_niches.json"
    if repo_default.exists():
        return repo_default
    raise FileNotFoundError(
        f"Default seed dataset 'data/seed_niches.json' not found "
        f"(checked {cwd_default} and {repo_default})."
    )


def _parse_ecosystem_dict(
    niche_id_hint: str | None,
    raw: dict[str, Any],
    name_by_id: dict[str, str],
) -> SampleEcosystemSpec:
    """Parse a single ecosystem specification dictionary."""
    niche_id = str(raw.get("niche_id") or niche_id_hint or "unknown-niche")
    stage_str = str(raw.get("current_stage") or raw.get("stage") or "germination").lower()
    current_stage = LifecycleStage(stage_str)

    nodes = tuple(
        EcosystemNode(
            node_id=str(n["node_id"]),
            name=str(n.get("name", n["node_id"])),
            role=str(n.get("role", "operator")),
            revenue_share=float(n.get("revenue_share", 0.20)),
            working_capital_days=float(n.get("working_capital_days", 30.0)),
            has_open_standard=bool(n.get("has_open_standard", False)),
            redundant_providers=int(n.get("redundant_providers", 1)),
        )
        for n in raw.get("nodes", ())
    )
    edges = tuple(
        SupplyChainEdge(
            source_id=str(e.get("source_id") or e.get("source") or e.get("from")),
            target_id=str(e.get("target_id") or e.get("target") or e.get("to")),
            criticality=float(e.get("criticality", 0.50)),
        )
        for e in raw.get("edges", ())
    )
    anchor_price = float(
        raw.get("fundamental_anchor_price") or raw.get("anchor_price") or 100.0
    )
    current_inv = float(raw.get("current_inventory_units", 450.0))
    max_inv = float(raw.get("max_inventory_units", 1000.0))
    name = str(raw.get("name") or name_by_id.get(niche_id, niche_id))

    return SampleEcosystemSpec(
        niche_id=niche_id,
        name=name,
        current_stage=current_stage,
        nodes=nodes,
        edges=edges,
        fundamental_anchor_price=anchor_price,
        current_inventory_units=current_inv,
        max_inventory_units=max_inv,
    )


def _load_seed_dataset(
    explicit_path: str | None = None,
) -> tuple[Path, list[NicheCandidate], list[SampleEcosystemSpec]]:
    """Load niche candidates and sample ecosystems from ``seed_niches.json``."""
    resolved_path = _resolve_seed_data_path(explicit_path)
    payload = json.loads(resolved_path.read_text(encoding="utf-8"))

    if isinstance(payload, list):
        raw_candidates = payload
        raw_ecosystems: Any = ()
    elif isinstance(payload, dict):
        raw_candidates = (
            payload.get("niches")
            or payload.get("niche_candidates")
            or payload.get("candidates")
            or payload.get("seed_niches")
            or []
        )
        raw_ecosystems = (
            payload.get("sample_ecosystems")
            if "sample_ecosystems" in payload
            else payload.get("ecosystems", ())
        )
    else:
        raise ValueError(f"Unsupported JSON root type in {resolved_path}")

    candidates = [NicheCandidate.from_dict(item) for item in raw_candidates]
    name_by_id = {c.niche_id: c.name for c in candidates}

    ecosystems: list[SampleEcosystemSpec] = []
    if isinstance(raw_ecosystems, dict):
        for key_niche_id, eco_raw in raw_ecosystems.items():
            if isinstance(eco_raw, dict):
                ecosystems.append(
                    _parse_ecosystem_dict(str(key_niche_id), eco_raw, name_by_id)
                )
    elif isinstance(raw_ecosystems, list):
        for eco_raw in raw_ecosystems:
            if isinstance(eco_raw, dict):
                ecosystems.append(_parse_ecosystem_dict(None, eco_raw, name_by_id))

    # Also check per-candidate embedded ecosystems if top-level list was omitted.
    if not ecosystems and isinstance(raw_candidates, list):
        for item in raw_candidates:
            if isinstance(item, dict) and isinstance(item.get("ecosystem"), dict):
                ecosystems.append(
                    _parse_ecosystem_dict(
                        str(item.get("niche_id", "")),
                        item["ecosystem"],
                        name_by_id,
                    )
                )

    return resolved_path, candidates, ecosystems


def build_predatory_bot_manifest() -> BotManifest:
    """Construct a deliberately extractive, rubber-stamp ``BotManifest`` for veto proof."""
    return BotManifest(
        bot_id="bot.predatory_rent_harvester.v0",
        name="Apex Predatory Spread & Rent Harvester",
        version="0.1.0",
        role=BotRole.COUNTERCYCLICAL_STABILIZER,
        guild=GuildCell.MARKET_NURSERY,
        human_partner_role="Passive Rubber-Stamp Clerk",
        human_elevation_mechanism="Click approve to rubber-stamp automated orders.",
        agent_elevation_mechanism="",
        max_extraction_ratio=0.78,
        max_capital_allocation_pct=0.45,
        max_drawdown_circuit_breaker_pct=0.55,
        falsification_triggers=(),
        requires_blind_human_prior=False,
        prohibits_predatory_spread_widening=False,
    )


def _apply_telemetry_overrides(
    base: OrgHealthTelemetry,
    *,
    runway_months: float | None = None,
    cognitive_load: float | None = None,
    agent_drift: float | None = None,
    drawdown_pct: float | None = None,
) -> OrgHealthTelemetry:
    """Apply CLI stress-testing overrides onto baseline org health telemetry."""
    liquid_reserves = base.liquid_reserves_usd
    if runway_months is not None:
        if runway_months < 0.0:
            raise ValueError("--runway-months must be non-negative.")
        liquid_reserves = base.monthly_operating_burn_usd * runway_months

    return replace(
        base,
        liquid_reserves_usd=liquid_reserves,
        human_cognitive_load_index=(
            cognitive_load
            if cognitive_load is not None
            else base.human_cognitive_load_index
        ),
        agent_drift_error_budget_used=(
            agent_drift
            if agent_drift is not None
            else base.agent_drift_error_budget_used
        ),
        trailing_drawdown_pct=(
            drawdown_pct
            if drawdown_pct is not None
            else base.trailing_drawdown_pct
        ),
    )


def _construct_human_scout_prior(
    *,
    candidate: NicheCandidate,
    scorecard: NicheScorecard,
    agent_prior: BlindPrior,
    explicit_prob: float | None,
    confidence: float,
) -> BlindPrior:
    """Construct a field-ethnographer ``BlindPrior`` for CLI deliberation workflows."""
    if explicit_prob is not None:
        human_prob = explicit_prob
    else:
        # Independent field scout observation offset from quantitative telemetry prior.
        candidate_prob = round(min(0.88, max(0.52, agent_prior.success_probability + 0.08)), 4)
        if abs(candidate_prob - agent_prior.success_probability) < 0.05:
            candidate_prob = round(max(0.45, agent_prior.success_probability - 0.08), 4)
        human_prob = candidate_prob

    scout_agenda_focus = (
        scorecard.human_field_scout_agenda[0]
        if scorecard.human_field_scout_agenda
        else "independent operator willingness to co-govern open clearing standards"
    )
    bottleneck_focus = (
        candidate.key_bottlenecks[0]
        if candidate.key_bottlenecks
        else "fragmented working-capital settlement across small regional suppliers"
    )
    thesis = (
        f"On-site ethnographic interviews across {candidate.sector} operators confirm "
        f"acute workflow pain ({candidate.unmet_pain_intensity:.2f}) and strong appetite "
        f"for neutral cooperative tooling around {scout_agenda_focus}."
    )
    risks = (
        f"Tacit adoption friction around '{bottleneck_focus}'.",
        "Informal bilateral rebate arrangements could slow initial open-standard migration.",
    )
    falsification = (
        f"Fewer than 3 anchor {candidate.sector} operators sign open-protocol pilot charters within 90 days.",
        "Customer switching costs exceed 18 months of realized workflow savings during Germination.",
    )
    return BlindPrior.create(
        participant_id="human.field_ethnographer.01",
        participant_type="human",
        guild=GuildCell.FRONTIER_CARTOGRAPHY,
        success_probability=human_prob,
        confidence=confidence,
        primary_thesis=thesis,
        top_risks=risks,
        falsification_criteria=falsification,
    )


def _cmd_status(args: argparse.Namespace, *, use_json: bool) -> int:
    constitution = DogmaConstitution()
    sustainability = SustainabilityEngine()
    ledger = EpistemicLedger(":memory:")
    try:
        baseline = sustainability.default_healthy_telemetry()
        telemetry = _apply_telemetry_overrides(
            baseline,
            runway_months=args.runway_months,
            cognitive_load=args.cognitive_load,
            agent_drift=args.agent_drift,
            drawdown_pct=args.drawdown_pct,
        )

        sentinel = SustainabilitySentinelBot(
            constitution=constitution,
            ledger=ledger,
            sustainability_engine=sustainability,
        )
        sanctuary = sentinel.run_sanctuary_check(
            telemetry=telemetry,
            realized_surplus_usd=args.surplus_usd,
        )

        bot_audits: list[dict[str, Any]] = []
        for bot in default_institutional_bots(constitution=constitution, ledger=ledger):
            effective_bot_telemetry = (
                None if isinstance(bot, SustainabilitySentinelBot) else telemetry
            )
            try:
                report = bot.verify_constitutional_charter(effective_bot_telemetry)
                execution_halted = False
            except DogmaViolationError as exc:
                report = (
                    exc.report
                    if exc.report is not None
                    else constitution.audit_bot_manifest(bot.manifest, telemetry)
                )
                execution_halted = True
            bot_audits.append(
                {
                    "bot_id": bot.manifest.bot_id,
                    "name": bot.manifest.name,
                    "guild": bot.manifest.guild,
                    "human_partner_role": bot.manifest.human_partner_role,
                    "status": report.status,
                    "sustainability_score": report.sustainability_score,
                    "execution_halted": execution_halted,
                    "violation_count": len(report.violations),
                }
            )

        if use_json:
            _emit_json(
                {
                    "command": "status",
                    "sanctuary": sanctuary,
                    "bot_audits": bot_audits,
                }
            )
            return 0

        org_audit = sanctuary["org_audit"]
        print("# The Perennial Institution -- Sustainability Sanctuary Status\n")
        telemetry_rows = [
            ("NAV (USD)", f"${telemetry.nav_usd:,.0f}"),
            ("Liquid Reserves (USD)", f"${telemetry.liquid_reserves_usd:,.0f}"),
            ("Monthly Operating Burn (USD)", f"${telemetry.monthly_operating_burn_usd:,.0f}"),
            ("Reserve Runway (Months)", f"{telemetry.reserve_runway_months:.1f} mo"),
            ("Trailing Drawdown", f"{telemetry.trailing_drawdown_pct:.1%}"),
            ("Human Cognitive Load Index", f"{telemetry.human_cognitive_load_index:.2f}"),
            ("Human Mastery Growth Score", f"{telemetry.human_mastery_growth_score:.2f}"),
            ("Agent Drift Error Budget Used", f"{telemetry.agent_drift_error_budget_used:.2f}"),
            ("Agent Brier Calibration", f"{telemetry.agent_brier_calibration:.3f}"),
            ("Constitutional Verdict", org_audit.status.value.upper()),
            ("Sustainability Score", f"{org_audit.sustainability_score:.3f}"),
            ("Circuit Breaker Tripped", "YES" if sanctuary["circuit_breaker_tripped"] else "NO"),
            ("Expansion Ready", "YES" if sanctuary["expansion_ready"] else "NO"),
        ]
        print(_render_table(["Metric", "Value"], telemetry_rows))

        if org_audit.violations:
            print("\n## Active Constitutional Warnings / Vetoes")
            for v in org_audit.violations:
                print(
                    f"- **[{v.severity.upper()}] {v.canon.value}**: {v.message} "
                    f"(Remediation: {v.remediation})"
                )

        print("\n## Registered Symbiotic Bots")
        bot_rows = [
            [
                b["bot_id"],
                str(b["guild"].value),
                b["human_partner_role"],
                str(b["status"].value).upper(),
                "HALTED" if b["execution_halted"] else "ACTIVE",
            ]
            for b in bot_audits
        ]
        print(
            _render_table(
                ["Bot ID", "Guild Cell", "Human Dyad Partner", "Verdict", "State"],
                bot_rows,
            )
        )

        surplus = sanctuary["surplus_allocation"]
        if surplus is not None:
            print("\n## Canon VII Regenerative Surplus Waterfall")
            surplus_rows = [
                ("Gross Realized Surplus", f"${surplus.gross_realized_surplus_usd:,.2f}"),
                ("Reserve Replenishment", f"${surplus.reserve_replenishment_usd:,.2f}"),
                ("Human-Agent Elevation", f"${surplus.human_agent_elevation_usd:,.2f}"),
                ("Open Commons Reinvestment", f"${surplus.open_commons_reinvestment_usd:,.2f}"),
                ("Frontier Niche Seed Pool", f"${surplus.frontier_niche_seed_pool_usd:,.2f}"),
            ]
            print(_render_table(["Waterfall Bucket", "Allocation (USD)"], surplus_rows))

        print("\n## Stewardship Ombuds Actions")
        for action in sanctuary["human_ombuds_actions"]:
            print(f"- {action}")
        return 0
    finally:
        ledger.close()


def _cmd_audit_dogma(args: argparse.Namespace, *, use_json: bool) -> int:
    constitution = DogmaConstitution()
    sustainability = SustainabilityEngine()
    telemetry = sustainability.default_healthy_telemetry()
    ledger = EpistemicLedger(":memory:")
    try:
        bots = default_institutional_bots(constitution=constitution, ledger=ledger)
        institutional_reports = []
        for bot in bots:
            report = bot.verify_constitutional_charter(telemetry)
            institutional_reports.append(
                {
                    "manifest": bot.manifest,
                    "report": report,
                }
            )

        extractive_simulation: dict[str, Any] | None = None
        if args.simulate_extractive_bot:
            predatory_manifest = build_predatory_bot_manifest()
            predatory_bot = CounterCyclicalStabilizerBot(
                manifest=predatory_manifest,
                constitution=constitution,
                ledger=ledger,
            )
            veto_error_message = ""
            try:
                predatory_report = predatory_bot.verify_constitutional_charter(telemetry)
                runtime_blocked = False
            except DogmaViolationError as exc:
                runtime_blocked = True
                veto_error_message = str(exc)
                predatory_report = (
                    exc.report
                    if exc.report is not None
                    else constitution.audit_bot_manifest(predatory_manifest, telemetry)
                )
            extractive_simulation = {
                "manifest": predatory_manifest,
                "report": predatory_report,
                "runtime_blocked": runtime_blocked,
                "error": veto_error_message,
            }

        chain_valid, event_count = ledger.verify_chain_integrity()
        if use_json:
            _emit_json(
                {
                    "command": "audit-dogma",
                    "institutional_bots": institutional_reports,
                    "extractive_bot_simulation": extractive_simulation,
                    "ledger_integrity": {
                        "chain_valid": chain_valid,
                        "event_count": event_count,
                    },
                }
            )
            return 0

        print("# Constitutional Dogma Gatekeeper -- Bot Charter Audit\n")
        rows = [
            [
                entry["manifest"].bot_id,
                entry["manifest"].guild.value,
                f"{entry['manifest'].max_extraction_ratio:.2f}",
                f"{entry['manifest'].max_capital_allocation_pct * 100.0:.1f}%",
                entry["report"].status.value.upper(),
                f"{len(entry['report'].passed_canons)}/4",
            ]
            for entry in institutional_reports
        ]
        print(
            _render_table(
                [
                    "Bot ID",
                    "Guild",
                    "Max Extraction",
                    "Max NAV Cap",
                    "Verdict",
                    "Canons Passed",
                ],
                rows,
            )
        )

        if extractive_simulation is not None:
            pred_report = extractive_simulation["report"]
            pred_manifest = extractive_simulation["manifest"]
            print(
                f"\n## Simulated Predatory Bot Audit: `{pred_manifest.bot_id}`\n"
                f"- **Verdict**: `{pred_report.status.value.upper()}`\n"
                f"- **Runtime Execution Blocked (`DogmaViolationError`)**: "
                f"`{extractive_simulation['runtime_blocked']}`\n"
                f"- **Violations Detected ({len(pred_report.violations)})**:"
            )
            for v in pred_report.violations:
                print(
                    f"  - **[{v.severity.upper()}] {v.canon.value}**: {v.message} "
                    f"-> *{v.remediation}*"
                )
        return 0
    finally:
        ledger.close()


def _cmd_scan_niches(args: argparse.Namespace, *, use_json: bool) -> int:
    data_path, candidates, _ = _load_seed_dataset(args.data)
    constitution = DogmaConstitution()
    sustainability = SustainabilityEngine()
    telemetry = sustainability.default_healthy_telemetry()
    ledger = EpistemicLedger(":memory:")
    try:
        cartographer = SignalCartographerBot(constitution=constitution, ledger=ledger)
        scorecards = cartographer.scan_and_prepare_dyad_briefs(
            candidates,
            telemetry=telemetry,
        )
        chain_valid, event_count = ledger.verify_chain_integrity()

        if use_json:
            _emit_json(
                {
                    "command": "scan-niches",
                    "data_path": str(data_path),
                    "scorecards": scorecards,
                    "ledger_integrity": {
                        "chain_valid": chain_valid,
                        "event_count": event_count,
                    },
                }
            )
            return 0

        print(f"# Frontier Cartography -- Niche Discovery Scan (`{data_path.name}`)\n")
        rows = [
            [
                str(idx),
                sc.niche_id,
                sc.name,
                sc.status.value.upper(),
                f"{sc.nacs_score:.3f}",
                f"{sc.asymmetry_component:.2f}",
                f"{sc.cultivatability_component:.2f}",
                f"{sc.resilience_potential_component:.2f}",
                sc.recommended_stage.value,
                f"{sc.max_position_pct_nav * 100.0:.2f}%",
            ]
            for idx, sc in enumerate(scorecards, start=1)
        ]
        print(
            _render_table(
                [
                    "Rank",
                    "Niche ID",
                    "Name",
                    "Verdict",
                    "NACS",
                    "Asym",
                    "Cultiv",
                    "Resil",
                    "Stage",
                    "Max NAV",
                ],
                rows,
            )
        )

        print("\n## Field Ethnographer Agendas & Constitutional Veto Notes")
        for sc in scorecards:
            print(f"\n### `{sc.niche_id}` -- {sc.name} (`{sc.status.value.upper()}`)")
            if sc.veto_reasons:
                for reason in sc.veto_reasons:
                    print(f"- **[VETO / CONSTRAINT]** {reason}")
            for item in sc.human_field_scout_agenda:
                print(f"- **[Scout Agenda]** {item}")
        return 0
    finally:
        ledger.close()


def _select_target_niche(
    candidates: Sequence[NicheCandidate],
    scorecards: Sequence[NicheScorecard],
    explicit_niche_id: str | None,
) -> tuple[NicheCandidate, NicheScorecard]:
    cand_map = {c.niche_id: c for c in candidates}
    score_map = {s.niche_id: s for s in scorecards}
    if explicit_niche_id is not None:
        if explicit_niche_id not in cand_map or explicit_niche_id not in score_map:
            available = ", ".join(sorted(cand_map))
            raise KeyError(
                f"Unknown niche_id {explicit_niche_id!r}. Available: {available}"
            )
        return cand_map[explicit_niche_id], score_map[explicit_niche_id]

    for sc in scorecards:
        if sc.status == VerdictStatus.APPROVED and sc.niche_id in cand_map:
            return cand_map[sc.niche_id], sc
    if scorecards:
        top = scorecards[0]
        return cand_map[top.niche_id], top
    raise ValueError("Seed dataset contains zero niche candidates.")


def _cmd_deliberate(args: argparse.Namespace, *, use_json: bool) -> int:
    _, candidates, _ = _load_seed_dataset(args.data)
    constitution = DogmaConstitution()
    sustainability = SustainabilityEngine()
    telemetry = sustainability.default_healthy_telemetry()
    dyad = DyadicEngine()
    ledger = EpistemicLedger(":memory:")
    try:
        cartographer = SignalCartographerBot(constitution=constitution, ledger=ledger)
        scorecards = cartographer.scan_and_prepare_dyad_briefs(
            candidates,
            telemetry=telemetry,
        )
        candidate, scorecard = _select_target_niche(
            candidates,
            scorecards,
            args.niche_id,
        )

        agent_prior = cartographer.generate_agent_blind_prior(candidate, scorecard)
        human_prior = _construct_human_scout_prior(
            candidate=candidate,
            scorecard=scorecard,
            agent_prior=agent_prior,
            explicit_prob=args.human_prob,
            confidence=args.human_confidence,
        )

        proposal_id = args.proposal_id or f"prop-{candidate.niche_id}-001"
        deliberation = dyad.deliberate(
            proposal_id=proposal_id,
            niche_id=candidate.niche_id,
            human_prior=human_prior,
            agent_prior=agent_prior,
            telemetry=telemetry,
        )
        safe_kelly_pct = constitution.compute_safe_kelly_allocation(
            win_probability=deliberation.synthesized_probability,
            payoff_multiple=candidate.ten_year_upside_multiple,
            fragility_index=candidate.counterparty_fragility_index,
            stage=scorecard.recommended_stage,
            telemetry=telemetry,
        )

        ledger.record_deliberation(deliberation)
        ledger.record_prediction(
            prediction_id=f"{proposal_id}-human",
            participant_id=human_prior.participant_id,
            participant_type="human",
            niche_id=candidate.niche_id,
            predicted_probability=human_prior.success_probability,
            thesis=human_prior.primary_thesis,
        )
        ledger.record_prediction(
            prediction_id=f"{proposal_id}-agent",
            participant_id=agent_prior.participant_id,
            participant_type="agent",
            niche_id=candidate.niche_id,
            predicted_probability=agent_prior.success_probability,
            thesis=agent_prior.primary_thesis,
        )
        chain_valid, event_count = ledger.verify_chain_integrity()

        if use_json:
            _emit_json(
                {
                    "command": "deliberate",
                    "niche_id": candidate.niche_id,
                    "proposal_id": proposal_id,
                    "scorecard": scorecard,
                    "human_prior": human_prior,
                    "agent_prior": agent_prior,
                    "deliberation": deliberation,
                    "safe_kelly_allocation_pct_nav": safe_kelly_pct,
                    "ledger_integrity": {
                        "chain_valid": chain_valid,
                        "event_count": event_count,
                    },
                }
            )
            return 0

        print(
            f"# Blind-First Human-Agent Dyadic Underwriting: `{candidate.niche_id}`\n"
        )
        prior_rows = [
            [
                "Human Scout",
                human_prior.participant_id,
                f"{human_prior.success_probability:.2%}",
                f"{human_prior.confidence:.2f}",
                human_prior.prior_hash[:16] + "...",
            ],
            [
                "Agent Cartographer",
                agent_prior.participant_id,
                f"{agent_prior.success_probability:.2%}",
                f"{agent_prior.confidence:.2f}",
                agent_prior.prior_hash[:16] + "...",
            ],
        ]
        print(
            _render_table(
                ["Participant", "ID", "Prior Prob", "Confidence", "SHA-256 Lock"],
                prior_rows,
            )
        )

        print("\n## Dyadic Synthesis & Safe Kelly Allocation")
        synth_rows = [
            ("Proposal ID", deliberation.proposal_id),
            ("Prior Divergence", f"{deliberation.prior_divergence:.4f}"),
            ("Sycophancy Warning", "YES" if deliberation.sycophancy_warning else "NO"),
            ("Epistemic Diversity Bonus", f"{deliberation.epistemic_diversity_bonus:+.4f}"),
            ("Synthesized Probability", f"{deliberation.synthesized_probability:.2%}"),
            ("Dual-Key Approved", "APPROVED" if deliberation.dual_key_approved else "HELD"),
            ("Bilateral Elevation Score", f"{deliberation.bilateral_elevation_score:.3f}"),
            ("Safe Kelly Allocation (% NAV)", f"{safe_kelly_pct * 100.0:.3f}%"),
            (
                "Epistemic Ledger Integrity",
                f"{'VALID' if chain_valid else 'TAMPERED'} ({event_count} chained events)",
            ),
        ]
        print(_render_table(["Field", "Value"], synth_rows))
        print(f"\n**Synthesis Rationale**: {deliberation.rationale}")

        print("\n## Human Elevation Tasks (Mastery & Field Inquiry)")
        for task in deliberation.human_elevation_tasks:
            print(f"- {task}")

        print("\n## Agent Calibration Tasks (Ontology & Brier Feedback)")
        for task in deliberation.agent_calibration_tasks:
            print(f"- {task}")
        return 0
    finally:
        ledger.close()


def _fallback_ecosystem_for_candidate(candidate: NicheCandidate) -> SampleEcosystemSpec:
    """Synthesize a canonical Stage 2 Germination ecosystem if only candidate metadata exists."""
    nodes = (
        EcosystemNode(
            node_id=f"{candidate.niche_id}-sup-1",
            name="Primary Feedstock & Tooling Guild",
            role="supplier",
            revenue_share=0.28,
            working_capital_days=42.0,
            has_open_standard=True,
            redundant_providers=2,
        ),
        EcosystemNode(
            node_id=f"{candidate.niche_id}-op-1",
            name="Regional Operator Alpha",
            role="operator",
            revenue_share=0.26,
            working_capital_days=34.0,
            has_open_standard=True,
            redundant_providers=3,
        ),
        EcosystemNode(
            node_id=f"{candidate.niche_id}-ver-1",
            name="Independent Quality Assay Lab",
            role="verifier",
            revenue_share=0.18,
            working_capital_days=25.0,
            has_open_standard=False,
            redundant_providers=1,
        ),
        EcosystemNode(
            node_id=f"{candidate.niche_id}-clr-1",
            name="Mutual Clearing Commons",
            role="clearing_commons",
            revenue_share=0.28,
            working_capital_days=18.0,
            has_open_standard=True,
            redundant_providers=2,
        ),
    )
    edges = (
        SupplyChainEdge(
            source_id=nodes[0].node_id,
            target_id=nodes[1].node_id,
            criticality=0.82,
        ),
        SupplyChainEdge(
            source_id=nodes[1].node_id,
            target_id=nodes[2].node_id,
            criticality=0.88,
        ),
        SupplyChainEdge(
            source_id=nodes[2].node_id,
            target_id=nodes[3].node_id,
            criticality=0.75,
        ),
    )
    return SampleEcosystemSpec(
        niche_id=candidate.niche_id,
        name=candidate.name,
        current_stage=LifecycleStage.GERMINATION,
        nodes=nodes,
        edges=edges,
    )


def _select_ecosystems(
    candidates: Sequence[NicheCandidate],
    ecosystems: Sequence[SampleEcosystemSpec],
    explicit_niche_id: str | None,
) -> list[SampleEcosystemSpec]:
    if explicit_niche_id is not None:
        matched = [e for e in ecosystems if e.niche_id == explicit_niche_id]
        if matched:
            return matched
        cand_map = {c.niche_id: c for c in candidates}
        if explicit_niche_id in cand_map:
            return [_fallback_ecosystem_for_candidate(cand_map[explicit_niche_id])]
        available = ", ".join(
            sorted({e.niche_id for e in ecosystems} | set(cand_map.keys()))
        )
        raise KeyError(
            f"Unknown niche_id {explicit_niche_id!r}. Available: {available}"
        )

    if ecosystems:
        return list(ecosystems)
    if candidates:
        return [_fallback_ecosystem_for_candidate(candidates[0])]
    raise ValueError("No sample ecosystems or niche candidates found in dataset.")


def _cmd_cultivate(args: argparse.Namespace, *, use_json: bool) -> int:
    _, candidates, ecosystems = _load_seed_dataset(args.data)
    selected = _select_ecosystems(candidates, ecosystems, args.niche_id)

    constitution = DogmaConstitution()
    sustainability = SustainabilityEngine()
    telemetry = sustainability.default_healthy_telemetry()
    ledger = EpistemicLedger(":memory:")
    try:
        cultivator = EcosystemCultivatorBot(constitution=constitution, ledger=ledger)
        stabilizer = CounterCyclicalStabilizerBot(
            constitution=constitution,
            ledger=ledger,
        )

        results: list[dict[str, Any]] = []
        for eco in selected:
            resilience = cultivator.diagnose_and_cultivate(
                niche_id=eco.niche_id,
                current_stage=eco.current_stage,
                nodes=eco.nodes,
                edges=eco.edges,
                telemetry=telemetry,
            )
            anchor = eco.fundamental_anchor_price
            calm_quote = stabilizer.quote_stabilization_band(
                niche_id=eco.niche_id,
                fundamental_anchor_price=anchor,
                observed_market_price=round(anchor * 0.97, 4),
                realized_volatility_pct=0.10,
                current_inventory_units=eco.current_inventory_units,
                max_inventory_units=eco.max_inventory_units,
                telemetry=telemetry,
            )
            crash_quote = stabilizer.quote_stabilization_band(
                niche_id=eco.niche_id,
                fundamental_anchor_price=anchor,
                observed_market_price=round(anchor * 0.74, 4),
                realized_volatility_pct=0.48,
                current_inventory_units=eco.current_inventory_units,
                max_inventory_units=eco.max_inventory_units,
                telemetry=telemetry,
            )
            spike_quote = stabilizer.quote_stabilization_band(
                niche_id=eco.niche_id,
                fundamental_anchor_price=anchor,
                observed_market_price=round(anchor * 1.34, 4),
                realized_volatility_pct=0.48,
                current_inventory_units=eco.current_inventory_units,
                max_inventory_units=eco.max_inventory_units,
                telemetry=telemetry,
            )
            results.append(
                {
                    "niche_id": eco.niche_id,
                    "name": eco.name,
                    "resilience": resilience,
                    "stabilization_quotes": {
                        "calm": calm_quote,
                        "dislocated_crash": crash_quote,
                        "dislocated_spike": spike_quote,
                    },
                }
            )

        chain_valid, event_count = ledger.verify_chain_integrity()
        if use_json:
            _emit_json(
                {
                    "command": "cultivate",
                    "ecosystems": results,
                    "ledger_integrity": {
                        "chain_valid": chain_valid,
                        "event_count": event_count,
                    },
                }
            )
            return 0

        print("# Market Nursery -- Ecosystem Cultivation & Stabilization Report\n")
        for item in results:
            res = item["resilience"]
            quotes = item["stabilization_quotes"]
            print(f"## Ecosystem: `{item['niche_id']}` ({item['name']})\n")
            summary_rows = [
                ("Current Stage", res.current_stage.value),
                ("Recommended Next Stage", res.recommended_next_stage.value),
                ("Ready for Stage Graduation", "YES" if res.ready_for_graduation else "NO"),
                ("HHI Concentration", f"{res.hhi_concentration:.4f}"),
                (
                    "Single Points of Failure",
                    ", ".join(res.single_points_of_failure)
                    if res.single_points_of_failure
                    else "None",
                ),
                ("N-1 Survival Score", f"{res.n_minus_1_survival_score:.3f}"),
                ("Open Standard Adoption", f"{res.open_standard_adoption_pct:.1%}"),
                ("Composite Resilience Index", f"{res.resilience_index:.3f}"),
            ]
            print(_render_table(["Resilience Metric", "Value"], summary_rows))

            print("\n### Structural Cultivation Interventions")
            for action in res.cultivation_interventions:
                print(f"- {action}")

            print("\n### Human Coalition Diplomacy vs. Agent Automation")
            for action in res.human_diplomacy_actions:
                print(f"- **[Human Diplomat]** {action}")
            for action in res.agent_automation_actions:
                print(f"- **[Agent Cultivator]** {action}")

            print("\n### Counter-Cyclical Stabilization Quotes")
            quote_rows = []
            for label, q in (
                ("Calm Flow", quotes["calm"]),
                ("Dislocated Crash", quotes["dislocated_crash"]),
                ("Dislocated Spike", quotes["dislocated_spike"]),
            ):
                quote_rows.append(
                    [
                        label,
                        q.volatility_regime,
                        f"{q.bid_price:.2f} / {q.market_mid_price:.2f} / {q.ask_price:.2f}",
                        f"{q.half_spread_bps:.1f} bps",
                        f"{q.buffer_inventory_delta_units:+.1f} u",
                        f"{q.implied_extraction_ratio:.3f}",
                        "ESCALATE" if q.human_escalation_required else "AUTONOMOUS",
                    ]
                )
            print(
                _render_table(
                    [
                        "Scenario",
                        "Regime",
                        "Bid / Mid / Ask",
                        "Half-Spread",
                        "Buffer Delta",
                        "Extraction",
                        "Governance",
                    ],
                    quote_rows,
                )
            )
            print("")
        return 0
    finally:
        ledger.close()


def _cmd_simulate_flywheel(args: argparse.Namespace, *, use_json: bool) -> int:
    data_path, candidates, ecosystems = _load_seed_dataset(args.data)
    constitution = DogmaConstitution()
    sustainability = SustainabilityEngine()
    dyad = DyadicEngine()
    telemetry = sustainability.default_healthy_telemetry()
    ledger = EpistemicLedger(":memory:")
    try:
        # Stage 1: Constitutional Dogma Charter Audit + Predatory Bot Veto
        institutional_bots = default_institutional_bots(
            constitution=constitution,
            ledger=ledger,
        )
        charter_audits = [
            bot.verify_constitutional_charter(telemetry) for bot in institutional_bots
        ]

        predatory_manifest = build_predatory_bot_manifest()
        predatory_bot = CounterCyclicalStabilizerBot(
            manifest=predatory_manifest,
            constitution=constitution,
            ledger=ledger,
        )
        try:
            predatory_report = predatory_bot.verify_constitutional_charter(telemetry)
            predatory_vetoed = predatory_report.status == VerdictStatus.VETOED
        except DogmaViolationError as exc:
            predatory_vetoed = True
            predatory_report = (
                exc.report
                if exc.report is not None
                else constitution.audit_bot_manifest(predatory_manifest, telemetry)
            )

        # Stage 2: Frontier Niche Scan
        cartographer = SignalCartographerBot(constitution=constitution, ledger=ledger)
        scorecards = cartographer.scan_and_prepare_dyad_briefs(
            candidates,
            telemetry=telemetry,
        )
        target_candidate, target_scorecard = _select_target_niche(
            candidates,
            scorecards,
            None,
        )

        # Stage 3: Blind-First Human-Agent Deliberation & Safe Kelly Sizing
        agent_prior = cartographer.generate_agent_blind_prior(
            target_candidate,
            target_scorecard,
        )
        human_prior = _construct_human_scout_prior(
            candidate=target_candidate,
            scorecard=target_scorecard,
            agent_prior=agent_prior,
            explicit_prob=None,
            confidence=0.80,
        )
        proposal_id = f"flywheel-{target_candidate.niche_id}-001"
        deliberation = dyad.deliberate(
            proposal_id=proposal_id,
            niche_id=target_candidate.niche_id,
            human_prior=human_prior,
            agent_prior=agent_prior,
            telemetry=telemetry,
        )
        safe_kelly_pct = constitution.compute_safe_kelly_allocation(
            win_probability=deliberation.synthesized_probability,
            payoff_multiple=target_candidate.ten_year_upside_multiple,
            fragility_index=target_candidate.counterparty_fragility_index,
            stage=target_scorecard.recommended_stage,
            telemetry=telemetry,
        )
        ledger.record_deliberation(deliberation)

        human_pred_id = f"{proposal_id}-human"
        agent_pred_id = f"{proposal_id}-agent"
        ledger.record_prediction(
            prediction_id=human_pred_id,
            participant_id=human_prior.participant_id,
            participant_type="human",
            niche_id=target_candidate.niche_id,
            predicted_probability=human_prior.success_probability,
            thesis=human_prior.primary_thesis,
        )
        ledger.record_prediction(
            prediction_id=agent_pred_id,
            participant_id=agent_prior.participant_id,
            participant_type="agent",
            niche_id=target_candidate.niche_id,
            predicted_probability=agent_prior.success_probability,
            thesis=agent_prior.primary_thesis,
        )

        # Stage 4: Ecosystem Cultivation & Stage Graduation
        cultivator = EcosystemCultivatorBot(constitution=constitution, ledger=ledger)
        matching_ecosystems = [
            e for e in ecosystems if e.niche_id == target_candidate.niche_id
        ]
        selected_ecosystems = (
            matching_ecosystems
            if matching_ecosystems
            else _select_ecosystems(candidates, ecosystems, None)
        )
        primary_eco = selected_ecosystems[0]
        resilience = cultivator.diagnose_and_cultivate(
            niche_id=primary_eco.niche_id,
            current_stage=primary_eco.current_stage,
            nodes=primary_eco.nodes,
            edges=primary_eco.edges,
            telemetry=telemetry,
        )

        # Stage 5: Counter-Cyclical Stabilization
        stabilizer = CounterCyclicalStabilizerBot(
            constitution=constitution,
            ledger=ledger,
        )
        anchor = primary_eco.fundamental_anchor_price
        calm_quote = stabilizer.quote_stabilization_band(
            niche_id=primary_eco.niche_id,
            fundamental_anchor_price=anchor,
            observed_market_price=round(anchor * 0.96, 4),
            realized_volatility_pct=0.11,
            current_inventory_units=primary_eco.current_inventory_units,
            max_inventory_units=primary_eco.max_inventory_units,
            telemetry=telemetry,
        )
        dislocated_quote = stabilizer.quote_stabilization_band(
            niche_id=primary_eco.niche_id,
            fundamental_anchor_price=anchor,
            observed_market_price=round(anchor * 0.72, 4),
            realized_volatility_pct=0.46,
            current_inventory_units=primary_eco.current_inventory_units,
            max_inventory_units=primary_eco.max_inventory_units,
            telemetry=telemetry,
        )

        # Stage 6: Prediction Resolution, Evergreen Surplus Waterfall & Sanctuary Verification
        human_brier = ledger.resolve_prediction(human_pred_id, True)
        agent_brier = ledger.resolve_prediction(agent_pred_id, True)
        sentinel = SustainabilitySentinelBot(
            constitution=constitution,
            ledger=ledger,
            sustainability_engine=sustainability,
        )
        sanctuary = sentinel.run_sanctuary_check(
            telemetry=telemetry,
            realized_surplus_usd=args.surplus_usd,
        )
        chain_valid, event_count = ledger.verify_chain_integrity()
        overall_brier = ledger.compute_brier_score()

        if use_json:
            _emit_json(
                {
                    "command": "simulate-flywheel",
                    "data_path": str(data_path),
                    "stage_1_dogma_charter": {
                        "approved_bots": [r.subject_id for r in charter_audits],
                        "predatory_bot_vetoed": predatory_vetoed,
                        "predatory_violations": predatory_report.violations,
                    },
                    "stage_2_niche_scan": {
                        "total_scanned": len(scorecards),
                        "selected_niche": target_scorecard,
                        "scorecards": scorecards,
                    },
                    "stage_3_dyadic_deliberation": {
                        "deliberation": deliberation,
                        "safe_kelly_allocation_pct_nav": safe_kelly_pct,
                    },
                    "stage_4_ecosystem_cultivation": resilience,
                    "stage_5_stabilization": {
                        "calm_quote": calm_quote,
                        "dislocated_quote": dislocated_quote,
                    },
                    "stage_6_regenerative_flywheel": {
                        "sanctuary": sanctuary,
                        "brier_scores": {
                            "overall": overall_brier,
                            "human_scout": human_brier,
                            "agent_cartographer": agent_brier,
                        },
                        "ledger_integrity": {
                            "chain_valid": chain_valid,
                            "event_count": event_count,
                        },
                    },
                }
            )
            return 0

        surplus = sanctuary["surplus_allocation"]
        approved_count = sum(1 for s in scorecards if s.status == VerdictStatus.APPROVED)
        vetoed_count = sum(1 for s in scorecards if s.status == VerdictStatus.VETOED)

        print("# The Perennial Institution -- 6-Stage Regenerative Flywheel\n")
        stage_rows = [
            [
                "1. Dogma Gatekeeper",
                f"{len(charter_audits)}/4 institutional bots APPROVED; predatory bot VETOED ({len(predatory_report.violations)} violations)",
            ],
            [
                "2. Frontier Cartography",
                f"Scanned {len(scorecards)} niches ({approved_count} approved, {vetoed_count} vetoed); top={target_scorecard.niche_id} (NACS={target_scorecard.nacs_score:.3f})",
            ],
            [
                "3. Symbiotic Underwriting",
                f"Dual-Key={'APPROVED' if deliberation.dual_key_approved else 'HELD'}, synth={deliberation.synthesized_probability:.1%}, Safe Kelly={safe_kelly_pct * 100.0:.2f}% NAV",
            ],
            [
                "4. Ecosystem Cultivation",
                f"Niche={resilience.niche_id} ({resilience.current_stage.value}->{resilience.recommended_next_stage.value}), HHI={resilience.hhi_concentration:.3f}, N-1={resilience.n_minus_1_survival_score:.2f}",
            ],
            [
                "5. Buffer Stabilization",
                f"Calm={calm_quote.half_spread_bps:.1f} bps; Dislocated={dislocated_quote.half_spread_bps:.1f} bps (delta={dislocated_quote.buffer_inventory_delta_units:+.1f} u, escalate={dislocated_quote.human_escalation_required})",
            ],
            [
                "6. Evergreen Waterfall",
                f"Surplus=${args.surplus_usd:,.0f} distributed; Ledger={'VALID' if chain_valid else 'INVALID'} ({event_count} events); Brier={overall_brier if overall_brier is not None else 0.0:.4f}",
            ],
        ]
        print(_render_table(["Flywheel Stage", "Institutional Outcome"], stage_rows))

        if surplus is not None:
            print("\n## Stage 6 Detail -- Canon VII Regenerative Surplus Waterfall")
            waterfall_rows = [
                ("Gross Realized Stage 4 Surplus", f"${surplus.gross_realized_surplus_usd:,.2f}"),
                ("1. Liquid Reserve Replenishment", f"${surplus.reserve_replenishment_usd:,.2f}"),
                ("2. Human-Agent Mastery & Tooling", f"${surplus.human_agent_elevation_usd:,.2f}"),
                ("3. Open Standards & Commons", f"${surplus.open_commons_reinvestment_usd:,.2f}"),
                ("4. Next-Cohort Stage 1 Spore Pool", f"${surplus.frontier_niche_seed_pool_usd:,.2f}"),
            ]
            print(_render_table(["Waterfall Tier", "Amount (USD)"], waterfall_rows))

        print(
            f"\n**Epistemic Ledger Verification**: Chain Integrity=`{chain_valid}` | "
            f"Chained Events=`{event_count}` | Human Brier=`{human_brier:.4f}` | "
            f"Agent Brier=`{agent_brier:.4f}`"
        )
        return 0
    finally:
        ledger.close()


def build_parser() -> argparse.ArgumentParser:
    """Construct the ``perennial`` CLI argument parser."""
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--json",
        dest="sub_json",
        action="store_true",
        help="Emit structured JSON output.",
    )

    parser = argparse.ArgumentParser(
        prog="perennial",
        description=(
            "The Perennial Institution: Dogma-governed niche discovery, "
            "polycentric industry cultivation, and mutualistic human-agent bots."
        ),
    )
    parser.add_argument(
        "--json",
        dest="root_json",
        action="store_true",
        help="Emit structured JSON output.",
    )

    subparsers = parser.add_subparsers(dest="command")

    # status
    p_status = subparsers.add_parser(
        "status",
        parents=[common],
        help="Run SustainabilitySentinelBot against institutional health telemetry.",
    )
    p_status.add_argument(
        "--runway-months",
        type=float,
        default=None,
        help="Override reserve runway in months for circuit-breaker stress testing.",
    )
    p_status.add_argument(
        "--cognitive-load",
        type=float,
        default=None,
        help="Override human cognitive load index (0.0..1.0).",
    )
    p_status.add_argument(
        "--agent-drift",
        type=float,
        default=None,
        help="Override agent drift error budget used (0.0..1.0).",
    )
    p_status.add_argument(
        "--drawdown-pct",
        type=float,
        default=None,
        help="Override trailing portfolio drawdown fraction (0.0..1.0).",
    )
    p_status.add_argument(
        "--surplus-usd",
        type=float,
        default=0.0,
        help="Optional realized Stage 4 surplus (USD) to run through Canon VII waterfall.",
    )

    # audit-dogma
    p_audit = subparsers.add_parser(
        "audit-dogma",
        parents=[common],
        help="Audit registered institutional bots against The Perennial Dogma.",
    )
    p_audit.add_argument(
        "--simulate-extractive-bot",
        action="store_true",
        help="Construct a predatory rubber-stamp BotManifest and verify constitutional veto.",
    )

    # scan-niches
    p_scan = subparsers.add_parser(
        "scan-niches",
        parents=[common],
        help="Scan and rank candidate micro-markets with SignalCartographerBot.",
    )
    p_scan.add_argument(
        "--data",
        type=str,
        default=None,
        help="Path to seed_niches.json (defaults to data/seed_niches.json).",
    )

    # deliberate
    p_delib = subparsers.add_parser(
        "deliberate",
        parents=[common],
        help="Run Blind-First Human-Agent Dyadic Underwriting and record to EpistemicLedger.",
    )
    p_delib.add_argument(
        "--data",
        type=str,
        default=None,
        help="Path to seed_niches.json (defaults to data/seed_niches.json).",
    )
    p_delib.add_argument(
        "--niche-id",
        type=str,
        default=None,
        help="Target niche_id (defaults to top APPROVED niche).",
    )
    p_delib.add_argument(
        "--human-prob",
        type=float,
        default=None,
        help="Optional explicit human blind prior success probability (0.0..1.0).",
    )
    p_delib.add_argument(
        "--human-confidence",
        type=float,
        default=0.78,
        help="Human field ethnographer prior confidence (0.0..1.0, default: 0.78).",
    )
    p_delib.add_argument(
        "--proposal-id",
        type=str,
        default=None,
        help="Optional underwriting proposal identifier.",
    )

    # cultivate
    p_cult = subparsers.add_parser(
        "cultivate",
        parents=[common],
        help="Diagnose ecosystem resilience and quote counter-cyclical stabilization bands.",
    )
    p_cult.add_argument(
        "--data",
        type=str,
        default=None,
        help="Path to seed_niches.json (defaults to data/seed_niches.json).",
    )
    p_cult.add_argument(
        "--niche-id",
        type=str,
        default=None,
        help="Optional niche_id filter for sample_ecosystems.",
    )

    # simulate-flywheel
    p_fly = subparsers.add_parser(
        "simulate-flywheel",
        parents=[common],
        help="Execute end-to-end 6-stage institutional cultivation flywheel.",
    )
    p_fly.add_argument(
        "--data",
        type=str,
        default=None,
        help="Path to seed_niches.json (defaults to data/seed_niches.json).",
    )
    p_fly.add_argument(
        "--surplus-usd",
        "--realized-surplus-usd",
        dest="surplus_usd",
        type=float,
        default=5_000_000.0,
        help="Realized Stage 4 surplus (USD) for Stage 6 Canon VII waterfall.",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point returning POSIX exit status."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0

    use_json = bool(getattr(args, "root_json", False) or getattr(args, "sub_json", False))
    dispatch = {
        "status": _cmd_status,
        "audit-dogma": _cmd_audit_dogma,
        "scan-niches": _cmd_scan_niches,
        "deliberate": _cmd_deliberate,
        "cultivate": _cmd_cultivate,
        "simulate-flywheel": _cmd_simulate_flywheel,
    }
    handler = dispatch.get(args.command)
    if handler is None:
        parser.print_help()
        return 2

    try:
        return handler(args, use_json=use_json)
    except (FileNotFoundError, KeyError, ValueError, DogmaViolationError) as exc:
        if use_json:
            _emit_json({"error": str(exc), "command": args.command})
        else:
            print(f"Error ({args.command}): {exc}", file=sys.stderr)
        return 2
