"""Zero-Dependency Symbiotic Guild Workbench HTTP Server & Anti-Anchoring UI.

Exposes a local stdlib ``ThreadingHTTPServer`` serving:
- ``GET /``: Self-contained Perennial Symbiotic Guild Workbench HTML+JS interface
- ``GET /api/status``: Institutional vault summary + SHA-256 ledger integrity status
- ``GET /api/candidates``: Ranked frontier niche scorecards & candidates (auto-seeding if empty)
- ``POST /api/seed``: Explicit catalog seeding from ``data/seed_niches.json``
- ``POST /api/proposals/agent-seal``: ``SignalCartographerBot`` redacted blind-prior seal
- ``POST /api/proposals/human-seal``: Human guild steward redacted blind-prior seal
- ``GET /api/proposals/<proposal_id>``: Redacted-until-deliberated proposal status
- ``POST /api/proposals/deliberate``: Dual-key reveal, synthesis, ledger logging & Kelly staging
"""

from __future__ import annotations

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from perennial.bots.signal_cartographer import SignalCartographerBot
from perennial.frameworks.discovery import NicheDiscoveryEngine
from perennial.models import BlindPrior, GuildCell, NicheCandidate
from perennial.vault.state_vault import InstitutionalVault

MAX_REQUEST_BODY_BYTES: int = 1_048_576  # 1 MiB


def _default_seed_catalog_path() -> Path:
    """Resolve ``data/seed_niches.json`` relative to repository root or CWD."""
    repo_candidate = Path(__file__).resolve().parents[3] / "data" / "seed_niches.json"
    if repo_candidate.is_file():
        return repo_candidate
    cwd_candidate = Path.cwd() / "data" / "seed_niches.json"
    return cwd_candidate


def _seed_vault_from_catalog(
    vault: InstitutionalVault,
    catalog_path: Path | None = None,
) -> int:
    """Load ``NicheCandidate`` records from ``data/seed_niches.json`` into ``vault``."""
    target = catalog_path if catalog_path is not None else _default_seed_catalog_path()
    if not target.is_file():
        return 0
    raw = json.loads(target.read_text(encoding="utf-8"))
    raw_niches = raw.get("niches", [])
    candidates = [NicheCandidate.from_dict(item) for item in raw_niches]
    if not candidates:
        return 0
    return vault.upsert_candidates(candidates)


def _ensure_candidates_present(vault: InstitutionalVault) -> list[NicheCandidate]:
    """Return candidates in ``vault``, seeding from ``data/seed_niches.json`` if empty."""
    existing = vault.list_candidates()
    if existing:
        return existing
    _seed_vault_from_catalog(vault)
    return vault.list_candidates()


def _parse_string_list(raw: Any, field_name: str) -> list[str]:
    """Normalize a JSON array or newline-delimited string into a clean list of strings."""
    if isinstance(raw, str):
        items = [line.strip() for line in raw.splitlines() if line.strip()]
    elif isinstance(raw, list | tuple):
        items = [str(item).strip() for item in raw if str(item).strip()]
    else:
        raise ValueError(f"{field_name} must be a list of strings.")
    return items


WORKBENCH_HTML: str = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Perennial Symbiotic Guild Workbench</title>
  <style>
    :root {
      --bg: #0c1410;
      --panel: #132019;
      --panel-alt: #182920;
      --border: #284234;
      --text: #e8f0eb;
      --muted: #9db3a5;
      --accent: #4cc38a;
      --accent-strong: #2ea46c;
      --amber: #e5a93b;
      --danger: #e06c6c;
      --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      --sans: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: var(--sans);
      line-height: 1.5;
    }
    header {
      border-bottom: 1px solid var(--border);
      background: linear-gradient(180deg, #13221a 0%, #0e1813 100%);
      padding: 1.25rem 1.75rem;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 1rem;
    }
    header h1 {
      margin: 0;
      font-size: 1.35rem;
      letter-spacing: 0.02em;
    }
    header p {
      margin: 0.25rem 0 0;
      color: var(--muted);
      font-size: 0.9rem;
    }
    .pill {
      display: inline-flex;
      align-items: center;
      gap: 0.4rem;
      padding: 0.25rem 0.65rem;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
      border: 1px solid var(--border);
      background: var(--panel-alt);
    }
    .pill.ok { color: var(--accent); border-color: #2d6a4f; }
    .pill.warn { color: var(--amber); border-color: #7c5c1e; }
    .pill.veto { color: var(--danger); border-color: #7a2e2e; }
    main {
      max-width: 1360px;
      margin: 0 auto;
      padding: 1.5rem;
      display: grid;
      gap: 1.5rem;
    }
    .metrics-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
      gap: 0.9rem;
    }
    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1.1rem 1.25rem;
    }
    .metric-label {
      color: var(--muted);
      font-size: 0.78rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }
    .metric-value {
      font-size: 1.35rem;
      font-weight: 700;
      margin-top: 0.25rem;
      font-family: var(--mono);
    }
    .two-col {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));
      gap: 1.25rem;
    }
    h2 {
      margin: 0 0 0.8rem;
      font-size: 1.08rem;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 0.5rem;
    }
    h3 {
      margin: 0 0 0.6rem;
      font-size: 0.96rem;
      color: var(--accent);
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 0.88rem;
    }
    th, td {
      text-align: left;
      padding: 0.6rem 0.5rem;
      border-bottom: 1px solid var(--border);
      vertical-align: top;
    }
    th {
      color: var(--muted);
      font-weight: 600;
      font-size: 0.78rem;
      text-transform: uppercase;
    }
    label {
      display: block;
      font-size: 0.82rem;
      color: var(--muted);
      margin: 0.65rem 0 0.25rem;
    }
    input, select, textarea {
      width: 100%;
      background: #0b130f;
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 0.5rem 0.65rem;
      font-family: inherit;
      font-size: 0.9rem;
    }
    textarea { min-height: 66px; resize: vertical; }
    button {
      background: var(--accent-strong);
      color: #06120b;
      border: none;
      border-radius: 6px;
      padding: 0.55rem 0.95rem;
      font-weight: 700;
      font-size: 0.86rem;
      cursor: pointer;
      margin-top: 0.75rem;
    }
    button.secondary {
      background: var(--panel-alt);
      color: var(--text);
      border: 1px solid var(--border);
    }
    button:disabled {
      opacity: 0.45;
      cursor: not-allowed;
    }
    .hash-box {
      font-family: var(--mono);
      font-size: 0.76rem;
      background: #09100c;
      border: 1px dashed var(--border);
      border-radius: 6px;
      padding: 0.55rem;
      word-break: break-all;
      margin-top: 0.5rem;
      color: var(--muted);
    }
    .banner {
      padding: 0.7rem 1rem;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--panel-alt);
      font-size: 0.88rem;
    }
    ul.compact {
      margin: 0.35rem 0 0;
      padding-left: 1.15rem;
      font-size: 0.85rem;
    }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>Perennial Symbiotic Guild Workbench</h1>
      <p>Two-Phase Salted SHA-256 Blind-Prior Commit &amp; Reveal &bull; Canon I&ndash;VII Underwriting Vault</p>
    </div>
    <div id="chainBadge" class="pill ok" role="status" aria-live="polite">Checking Epistemic Ledger...</div>
  </header>

  <main>
    <div id="alertBanner" class="banner" role="status" aria-live="polite">
      Ready. Select a frontier niche below, seal both independent blind priors without anchoring, then unlock Dual-Key Deliberation.
    </div>

    <section aria-label="Institutional Sustainability Telemetry">
      <div class="metrics-grid" id="telemetryGrid"></div>
    </section>

    <section class="card" aria-label="Two-Phase Anti-Anchoring Underwriting Protocol">
      <h2>
        <span>Two-Phase Sealed Blind-Prior Commit &amp; Reveal Protocol</span>
        <span id="phaseBadge" class="pill warn">Phase: uninitialized</span>
      </h2>
      <div class="two-col">
        <div>
          <label for="proposalIdInput">Proposal ID</label>
          <input id="proposalIdInput" type="text" value="prop-sst-001">
        </div>
        <div>
          <label for="nicheSelect">Target Frontier Niche</label>
          <select id="nicheSelect"></select>
        </div>
      </div>

      <div class="two-col" style="margin-top: 1rem;">
        <div class="card" style="background: var(--panel-alt);">
          <h3>1A. SignalCartographerBot Blind Seal</h3>
          <p style="font-size: 0.85rem; color: var(--muted); margin-top: 0;">
            Locks the agent's quantitative blind prior in SQLite using salted SHA-256. Probability and thesis remain strictly redacted until the human steward seals.
          </p>
          <button id="btnAgentSeal" type="button">Seal Agent Blind Prior</button>
          <button id="btnRefreshProposal" type="button" class="secondary">Refresh Proposal Status</button>
          <div id="agentSealOutput" class="hash-box">Not yet sealed for this proposal.</div>
        </div>

        <div class="card" style="background: var(--panel-alt);">
          <h3>1B. Human Steward Independent Blind Prior</h3>
          <div class="two-col" style="grid-template-columns: 1fr 1fr; gap: 0.6rem;">
            <div>
              <label for="humanProb">Success Probability (0&ndash;1)</label>
              <input id="humanProb" type="number" min="0" max="1" step="0.01" value="0.68">
            </div>
            <div>
              <label for="humanConf">Confidence (0&ndash;1)</label>
              <input id="humanConf" type="number" min="0" max="1" step="0.01" value="0.80">
            </div>
          </div>
          <label for="humanThesis">Primary Ethnographic Thesis</label>
          <textarea id="humanThesis">Municipal utility procurement backlogs and cooperative test-bay sharing create durable non-extractive adoption pull.</textarea>
          <label for="humanRisks">Top Structural Risks (one per line)</label>
          <textarea id="humanRisks">Utility interconnection tariff delays across state commissions
Field technician retraining bottleneck during early skid commissioning</textarea>
          <label for="humanFals">Explicit Falsification Criteria (Canon VI, one per line)</label>
          <textarea id="humanFals">Fewer than two municipal cooperatives sign open-bushing pilot MOUs within 6 months</textarea>
          <button id="btnHumanSeal" type="button">Seal Human Blind Prior</button>
          <div id="humanSealOutput" class="hash-box">Not yet sealed for this proposal.</div>
        </div>
      </div>

      <div style="margin-top: 1rem; border-top: 1px solid var(--border); padding-top: 1rem;">
        <button id="btnDeliberate" type="button" disabled>2. Reveal Sealed Priors &amp; Execute Dual-Key Deliberation</button>
        <button id="btnNewProposal" type="button" class="secondary">Generate Fresh Proposal ID</button>
        <div id="deliberationPanel" style="margin-top: 0.9rem;"></div>
      </div>
    </section>

    <section class="card" aria-label="Frontier Niche Discovery Catalog">
      <h2>
        <span>Ranked Frontier Niche Scorecards (Canon II &amp; III)</span>
        <button id="btnReseed" type="button" class="secondary" style="margin-top:0;">Re-Sync Seed Catalog</button>
      </h2>
      <div style="overflow-x: auto;">
        <table>
          <thead>
            <tr>
              <th>Niche</th>
              <th>Verdict</th>
              <th>NACS</th>
              <th>Stage &amp; Cap</th>
              <th>Field Scout Agenda</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody id="candidatesBody"></tbody>
        </table>
      </div>
    </section>

    <div class="two-col">
      <section class="card" aria-label="Active Cultivated Portfolio Positions">
        <h2>Active Cultivated Portfolio Positions</h2>
        <div style="overflow-x: auto;">
          <table>
            <thead>
              <tr>
                <th>Niche</th>
                <th>Stage</th>
                <th>% NAV</th>
                <th>Allocated USD</th>
                <th>Proposal</th>
              </tr>
            </thead>
            <tbody id="positionsBody"></tbody>
          </table>
        </div>
      </section>

      <section class="card" aria-label="Epistemic Ledger Hash Chain">
        <h2>SHA-256 Epistemic Ledger Trail</h2>
        <div style="overflow-x: auto;">
          <table>
            <thead>
              <tr>
                <th>Seq</th>
                <th>Event</th>
                <th>Subject</th>
                <th>Entry SHA-256</th>
              </tr>
            </thead>
            <tbody id="eventsBody"></tbody>
          </table>
        </div>
      </section>
    </div>
  </main>

  <script>
    const el = (id) => document.getElementById(id);
    const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[c]));

    function setBanner(msg) {
      el("alertBanner").textContent = msg;
    }

    async function api(path, options = {}) {
      const opts = { ...options };
      if (opts.body && typeof opts.body === "object") {
        opts.headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
        opts.body = JSON.stringify(opts.body);
      }
      const res = await fetch(path, opts);
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.error || ("HTTP " + res.status));
      }
      return data;
    }

    async function loadDashboard() {
      const [status, catalog] = await Promise.all([
        api("/api/status"),
        api("/api/candidates")
      ]);
      renderStatus(status);
      renderCandidates(catalog.ranked_scorecards || []);
      await refreshProposalQuietly();
    }

    function renderStatus(status) {
      const t = status.telemetry;
      const audit = status.sustainability_audit;
      const metrics = [
        ["Institutional NAV", "$" + Number(t.nav_usd).toLocaleString()],
        ["Liquid Reserves", "$" + Number(t.liquid_reserves_usd).toLocaleString()],
        ["Reserve Runway", t.reserve_runway_months + " mo"],
        ["Human Cog. Load", Number(t.human_cognitive_load_index).toFixed(2)],
        ["Agent Drift Used", Number(t.agent_drift_error_budget_used).toFixed(2)],
        ["Agent Brier Score", Number(t.agent_brier_calibration).toFixed(3)],
        ["Dogma Sustainability", audit.status.toUpperCase() + " (" + audit.sustainability_score + ")"]
      ];
      el("telemetryGrid").innerHTML = metrics.map(([k, v]) =>
        `<div class="card"><div class="metric-label">${esc(k)}</div><div class="metric-value">${esc(v)}</div></div>`
      ).join("");

      const badge = el("chainBadge");
      badge.className = "pill " + (status.chain_valid ? "ok" : "veto");
      badge.textContent = status.chain_valid
        ? `Ledger Verified (${status.verified_entry_count} SHA-256 links)`
        : "Ledger Integrity Breach!";

      const pos = status.positions || [];
      el("positionsBody").innerHTML = pos.length ? pos.map((p) => `
        <tr>
          <td><strong>${esc(p.name)}</strong><br><span style="color:var(--muted);font-size:0.78rem;">${esc(p.niche_id)}</span></td>
          <td><span class="pill ok">${esc(p.stage)}</span></td>
          <td style="font-family:var(--mono);">${(p.allocated_pct_nav * 100).toFixed(3)}%</td>
          <td style="font-family:var(--mono);">$${Number(p.allocated_usd).toLocaleString()}</td>
          <td style="font-family:var(--mono);">${esc(p.dual_key_proposal_id)}</td>
        </tr>
      `).join("") : `<tr><td colspan="5" style="color:var(--muted);">No positions staged yet. Complete a Dual-Key Deliberation above.</td></tr>`;

      const evts = (status.recent_events || []).slice().reverse();
      el("eventsBody").innerHTML = evts.length ? evts.map((e) => `
        <tr>
          <td style="font-family:var(--mono);">#${e.seq}</td>
          <td>${esc(e.event_type)}</td>
          <td>${esc(e.subject_id)}</td>
          <td style="font-family:var(--mono);font-size:0.75rem;">${esc(e.entry_hash.slice(0, 18))}...</td>
        </tr>
      `).join("") : `<tr><td colspan="4" style="color:var(--muted);">No ledger events recorded yet.</td></tr>`;
    }

    function renderCandidates(scorecards) {
      const sel = el("nicheSelect");
      const currentVal = sel.value;
      sel.innerHTML = scorecards.map((s) =>
        `<option value="${esc(s.niche_id)}">${esc(s.name)} [${s.status.toUpperCase()} | NACS ${s.nacs_score}]</option>`
      ).join("");
      if (currentVal && [...sel.options].some((o) => o.value === currentVal)) {
        sel.value = currentVal;
      }

      el("candidatesBody").innerHTML = scorecards.map((s) => {
        const cls = s.status === "approved" ? "ok" : (s.status === "conditional" ? "warn" : "veto");
        const agenda = (s.human_field_scout_agenda || [])[0] || "";
        return `
          <tr>
            <td><strong>${esc(s.name)}</strong><br><span style="color:var(--muted);font-size:0.78rem;">${esc(s.niche_id)}</span></td>
            <td><span class="pill ${cls}">${esc(s.status)}</span></td>
            <td style="font-family:var(--mono);">${s.nacs_score}</td>
            <td>${esc(s.recommended_stage)} (&le; ${(s.max_position_pct_nav * 100).toFixed(2)}% NAV)</td>
            <td style="font-size:0.8rem;color:var(--muted);">${esc(agenda)}</td>
            <td><button type="button" class="secondary" style="margin-top:0;" onclick="selectNiche('${esc(s.niche_id)}')">Select</button></td>
          </tr>
        `;
      }).join("");
    }

    window.selectNiche = function(nicheId) {
      el("nicheSelect").value = nicheId;
      el("proposalIdInput").value = "prop-" + nicheId.slice(0, 12) + "-" + Math.floor(100 + Math.random() * 900);
      renderProposalState(null);
      setBanner("Selected niche '" + nicheId + "' with a fresh Proposal ID.");
    };

    function renderProposalState(st) {
      if (!st) {
        el("phaseBadge").textContent = "Phase: unsealed";
        el("phaseBadge").className = "pill warn";
        el("agentSealOutput").textContent = "Not yet sealed for this proposal.";
        el("humanSealOutput").textContent = "Not yet sealed for this proposal.";
        el("btnDeliberate").disabled = true;
        el("deliberationPanel").innerHTML = "";
        return;
      }
      el("phaseBadge").textContent = "Phase: " + st.phase;
      el("phaseBadge").className = "pill " + (st.phase === "deliberated" ? "ok" : "warn");
      el("agentSealOutput").textContent = st.agent_committed
        ? "SEALED (Salted SHA-256: " + st.agent_commitment_hash + ") — Probability: " +
          (st.revealed_agent_prior ? st.revealed_agent_prior.success_probability : "[REDACTED UNTIL REVEAL]")
        : "Awaiting SignalCartographerBot seal.";
      el("humanSealOutput").textContent = st.human_committed
        ? "SEALED (Salted SHA-256: " + st.human_commitment_hash + ") — Probability: " +
          (st.revealed_human_prior ? st.revealed_human_prior.success_probability : "[REDACTED UNTIL REVEAL]")
        : "Awaiting Human Steward seal.";
      el("btnDeliberate").disabled = st.phase !== "ready_to_reveal";
      if (st.deliberation) {
        renderDeliberation(st.deliberation);
      }
    }

    function renderDeliberation(d) {
      const cls = d.dual_key_approved ? "ok" : "veto";
      el("deliberationPanel").innerHTML = `
        <div class="card" style="background:#0e1b14;">
          <h3>Dual-Key Synthesis Ruling: <span class="pill ${cls}">${d.dual_key_approved ? "APPROVED" : "HELD"}</span></h3>
          <p style="margin:0.4rem 0;">${esc(d.rationale)}</p>
          <div class="two-col" style="margin-top:0.75rem;">
            <div>
              <strong>Revealed Agent Prior (${(d.agent_prior.success_probability * 100).toFixed(1)}%, conf ${(d.agent_prior.confidence * 100).toFixed(0)}%)</strong>
              <p style="font-size:0.84rem;color:var(--muted);">${esc(d.agent_prior.primary_thesis)}</p>
              <strong>Agent Calibration Tasks</strong>
              <ul class="compact">${d.agent_calibration_tasks.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
            </div>
            <div>
              <strong>Revealed Human Prior (${(d.human_prior.success_probability * 100).toFixed(1)}%, conf ${(d.human_prior.confidence * 100).toFixed(0)}%)</strong>
              <p style="font-size:0.84rem;color:var(--muted);">${esc(d.human_prior.primary_thesis)}</p>
              <strong>Human Elevation Tasks (Bilateral Score: ${d.bilateral_elevation_score})</strong>
              <ul class="compact">${d.human_elevation_tasks.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
            </div>
          </div>
        </div>
      `;
    }

    async function refreshProposalQuietly() {
      const pid = el("proposalIdInput").value.trim();
      if (!pid) return;
      try {
        const st = await api("/api/proposals/" + encodeURIComponent(pid));
        renderProposalState(st);
      } catch (_) {
        renderProposalState(null);
      }
    }

    el("btnAgentSeal").addEventListener("click", async () => {
      try {
        const st = await api("/api/proposals/agent-seal", {
          method: "POST",
          body: {
            proposal_id: el("proposalIdInput").value.trim(),
            niche_id: el("nicheSelect").value
          }
        });
        renderProposalState(st);
        setBanner("Agent blind prior cryptographically sealed (probability hidden).");
        const status = await api("/api/status");
        renderStatus(status);
      } catch (err) {
        setBanner("Agent seal error: " + err.message);
      }
    });

    el("btnHumanSeal").addEventListener("click", async () => {
      try {
        const st = await api("/api/proposals/human-seal", {
          method: "POST",
          body: {
            proposal_id: el("proposalIdInput").value.trim(),
            niche_id: el("nicheSelect").value,
            success_probability: parseFloat(el("humanProb").value),
            confidence: parseFloat(el("humanConf").value),
            primary_thesis: el("humanThesis").value,
            top_risks: el("humanRisks").value.split("\\n").map((s) => s.trim()).filter(Boolean),
            falsification_criteria: el("humanFals").value.split("\\n").map((s) => s.trim()).filter(Boolean)
          }
        });
        renderProposalState(st);
        setBanner("Human steward blind prior sealed.");
        const status = await api("/api/status");
        renderStatus(status);
      } catch (err) {
        setBanner("Human seal error: " + err.message);
      }
    });

    el("btnDeliberate").addEventListener("click", async () => {
      try {
        const pid = el("proposalIdInput").value.trim();
        const delib = await api("/api/proposals/deliberate", {
          method: "POST",
          body: { proposal_id: pid }
        });
        renderDeliberation(delib);
        await loadDashboard();
        setBanner("Dual-key deliberation complete: " + delib.rationale);
      } catch (err) {
        setBanner("Deliberation error: " + err.message);
      }
    });

    el("btnRefreshProposal").addEventListener("click", refreshProposalQuietly);
    el("btnNewProposal").addEventListener("click", () => {
      const nid = el("nicheSelect").value || "niche";
      el("proposalIdInput").value = "prop-" + nid.slice(0, 10) + "-" + Math.floor(100 + Math.random() * 900);
      renderProposalState(null);
      setBanner("Initialized fresh proposal ID.");
    });
    el("btnReseed").addEventListener("click", async () => {
      await api("/api/seed", { method: "POST", body: {} });
      await loadDashboard();
      setBanner("Seed niche catalog synchronized.");
    });

    loadDashboard().catch((err) => setBanner("Failed to initialize workbench: " + err.message));
  </script>
</body>
</html>
"""


class _WorkbenchHTTPServer(ThreadingHTTPServer):
    """Daemon-threaded HTTP server bound to an ``InstitutionalVault``."""

    daemon_threads: bool = True

    def __init__(
        self,
        server_address: tuple[str, int],
        handler_class: type[BaseHTTPRequestHandler],
        *,
        vault: InstitutionalVault,
    ) -> None:
        self.vault: InstitutionalVault = vault
        self.discovery: NicheDiscoveryEngine = NicheDiscoveryEngine()
        super().__init__(server_address, handler_class)


class _WorkbenchRequestHandler(BaseHTTPRequestHandler):
    """JSON & HTML request handler enforcing anti-anchoring redaction invariants."""

    server: _WorkbenchHTTPServer  # type: ignore[assignment]

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        """Suppress noisy stderr access logging during programmatic & test execution."""
        return

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        route = parsed.path

        if route in ("/", "/index.html"):
            self._send_html(HTTPStatus.OK, WORKBENCH_HTML)
            return

        if route == "/api/status":
            summary = self.server.vault.vault_summary()
            chain_valid, verified_count = (
                self.server.vault.ledger.verify_chain_integrity()
            )
            recent_events = self.server.vault.ledger.list_events(limit=20)
            payload = {
                **summary,
                "chain_valid": chain_valid,
                "verified_entry_count": verified_count,
                "recent_events": recent_events,
            }
            self._send_json(HTTPStatus.OK, payload)
            return

        if route == "/api/candidates":
            candidates = _ensure_candidates_present(self.server.vault)
            telemetry = self.server.vault.latest_telemetry()
            ranked = self.server.discovery.rank_niches(candidates, telemetry=telemetry)
            self._send_json(
                HTTPStatus.OK,
                {
                    "count": len(candidates),
                    "candidates": [c.to_dict() for c in candidates],
                    "ranked_scorecards": [s.to_dict() for s in ranked],
                },
            )
            return

        if route == "/api/positions":
            positions = self.server.vault.list_positions()
            self._send_json(
                HTTPStatus.OK,
                {
                    "count": len(positions),
                    "positions": [p.to_dict() for p in positions],
                },
            )
            return

        if route.startswith("/api/proposals/"):
            raw_id = route.removeprefix("/api/proposals/")
            proposal_id = unquote(raw_id).strip()
            if not proposal_id or "/" in proposal_id:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "Invalid proposal_id in URL path."},
                )
                return
            try:
                status = self.server.vault.get_proposal_status(proposal_id)
            except ValueError as exc:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.OK, status.to_dict())
            return

        self._send_json(
            HTTPStatus.NOT_FOUND,
            {"error": f"Unknown endpoint: {route}"},
        )

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        route = parsed.path

        try:
            body = self._read_json_body()
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        if route == "/api/seed":
            seeded_count = _seed_vault_from_catalog(self.server.vault)
            candidates = self.server.vault.list_candidates()
            telemetry = self.server.vault.latest_telemetry()
            ranked = self.server.discovery.rank_niches(candidates, telemetry=telemetry)
            self._send_json(
                HTTPStatus.OK,
                {
                    "seeded_count": seeded_count,
                    "candidates": [c.to_dict() for c in candidates],
                    "ranked_scorecards": [s.to_dict() for s in ranked],
                },
            )
            return

        if route == "/api/proposals/agent-seal":
            self._handle_agent_seal(body)
            return

        if route == "/api/proposals/human-seal":
            self._handle_human_seal(body)
            return

        if route == "/api/proposals/deliberate":
            self._handle_deliberate(body)
            return

        self._send_json(
            HTTPStatus.NOT_FOUND,
            {"error": f"Unknown POST endpoint: {route}"},
        )

    def _handle_agent_seal(self, body: dict[str, Any]) -> None:
        proposal_id = str(body.get("proposal_id", "")).strip()
        niche_id = str(body.get("niche_id", "")).strip()
        salt_raw = body.get("salt")
        salt = str(salt_raw) if salt_raw is not None else None

        if not proposal_id or not niche_id:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "Both 'proposal_id' and 'niche_id' are required."},
            )
            return

        candidates = _ensure_candidates_present(self.server.vault)
        candidate = next((c for c in candidates if c.niche_id == niche_id), None)
        if candidate is None:
            self._send_json(
                HTTPStatus.NOT_FOUND,
                {"error": f"Unknown niche_id: {niche_id!r}"},
            )
            return

        try:
            telemetry = self.server.vault.latest_telemetry()
            # Instantiate with ledger=None so unrevealed probability is never logged in plaintext
            bot = SignalCartographerBot(ledger=None)
            bot.verify_constitutional_charter(telemetry)
            scorecard = self.server.discovery.evaluate_niche(
                candidate, telemetry=telemetry
            )
            agent_prior = bot.generate_agent_blind_prior(candidate, scorecard)
            status = self.server.vault.commit_sealed_prior(
                proposal_id=proposal_id,
                niche_id=niche_id,
                prior=agent_prior,
                salt=salt,
            )
        except (ValueError, TypeError, RuntimeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        self._send_json(HTTPStatus.OK, status.to_dict())

    def _handle_human_seal(self, body: dict[str, Any]) -> None:
        proposal_id = str(body.get("proposal_id", "")).strip()
        niche_id = str(body.get("niche_id", "")).strip()
        if not proposal_id or not niche_id:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "Both 'proposal_id' and 'niche_id' are required."},
            )
            return

        try:
            if "success_probability" not in body or "confidence" not in body:
                raise ValueError(
                    "Fields 'success_probability' and 'confidence' are required."
                )
            primary_thesis = str(body.get("primary_thesis", "")).strip()
            if not primary_thesis:
                raise ValueError("Field 'primary_thesis' must be non-empty.")

            participant_id = (
                str(body.get("participant_id", "human.guild_steward")).strip()
                or "human.guild_steward"
            )
            guild_raw = str(
                body.get("guild", GuildCell.FRONTIER_CARTOGRAPHY.value)
            ).strip()
            guild = GuildCell(guild_raw)

            top_risks = _parse_string_list(body.get("top_risks", []), "top_risks")
            falsification_criteria = _parse_string_list(
                body.get("falsification_criteria", []),
                "falsification_criteria",
            )
            salt_raw = body.get("salt")
            salt = str(salt_raw) if salt_raw is not None else None

            human_prior = BlindPrior.create(
                participant_id=participant_id,
                participant_type="human",
                guild=guild,
                success_probability=float(body["success_probability"]),
                confidence=float(body["confidence"]),
                primary_thesis=primary_thesis,
                top_risks=top_risks,
                falsification_criteria=falsification_criteria,
            )
            status = self.server.vault.commit_sealed_prior(
                proposal_id=proposal_id,
                niche_id=niche_id,
                prior=human_prior,
                salt=salt,
            )
        except (ValueError, TypeError, KeyError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        self._send_json(HTTPStatus.OK, status.to_dict())

    def _handle_deliberate(self, body: dict[str, Any]) -> None:
        proposal_id = str(body.get("proposal_id", "")).strip()
        if not proposal_id:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "Field 'proposal_id' is required."},
            )
            return

        auto_stage = bool(body.get("auto_stage_position", True))
        try:
            deliberation = self.server.vault.reveal_and_deliberate(
                proposal_id=proposal_id,
                auto_stage_position=auto_stage,
            )
        except (ValueError, TypeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        self._send_json(HTTPStatus.OK, deliberation.to_dict())

    def _read_json_body(self) -> dict[str, Any]:
        length_header = self.headers.get("Content-Length", "0").strip()
        try:
            content_length = int(length_header)
        except ValueError as exc:
            raise ValueError(f"Invalid Content-Length header: {length_header!r}") from exc

        if content_length < 0 or content_length > MAX_REQUEST_BODY_BYTES:
            raise ValueError(
                f"Request body length {content_length} outside allowed range."
            )
        if content_length == 0:
            return {}

        raw_bytes = self.rfile.read(content_length)
        try:
            decoded = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"Malformed JSON request body: {exc}") from exc

        if not isinstance(decoded, dict):
            raise ValueError("JSON request body must be an object.")
        return decoded

    def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
        self.send_response(int(status))
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def _send_html(self, status: HTTPStatus, html_doc: str) -> None:
        encoded = html_doc.encode("utf-8")
        self.send_response(int(status))
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)


def create_workbench_server(
    *,
    vault: InstitutionalVault,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> ThreadingHTTPServer:
    """Create a configured ``ThreadingHTTPServer`` bound to ``(host, port)`` and ``vault``."""
    if not isinstance(vault, InstitutionalVault):
        raise TypeError(
            f"vault must be InstitutionalVault, got {type(vault).__name__}"
        )
    return _WorkbenchHTTPServer(
        (host, int(port)),
        _WorkbenchRequestHandler,
        vault=vault,
    )


def run_workbench_server(
    *,
    db_path: str | Path = InstitutionalVault.DEFAULT_DB_PATH,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> None:
    """Open ``InstitutionalVault`` at ``db_path`` and serve the workbench until interrupted."""
    with InstitutionalVault(db_path) as vault:
        _ensure_candidates_present(vault)
        server = create_workbench_server(vault=vault, host=host, port=port)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
