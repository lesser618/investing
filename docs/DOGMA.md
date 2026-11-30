# The Perennial Dogma: Seven Constitutional Canons for Investment Tools, Frameworks & Symbiotic Bots

**Institution:** The Perennial Institution (*Perennial Symbiotic Market Foundry*)  
**Constitutional Authority:** `ConstitutionalCouncil` (`GuildCell.CONSTITUTIONAL_COUNCIL`)  
**Code Contract Reference:** [`src/perennial/models.py`](../src/perennial/models.py)  
**Effective Date:** Sunday, November 29, 2026 (`America/Phoenix`)

---

## 1. Structural Critique: Why Legacy Capital Architectures Destroy Micro-Markets

Modern financial markets excel at pricing liquid megacaps and funding winner-take-all software monopolies, yet systematically fail at converting fragile `$5M–$250M` structural niches into durable `$500M–$10B` industrial ecosystems. Across physical metrology, grid modernization, municipal water remediation, regional freight assurance, and regenerative agro-inputs, promising micro-markets remain trapped in low-trust, fragmented equilibria because the three dominant capital architectures impose destructive objective functions upon them.

| Capital Regime | Core Objective Function | Structural Pathology in `$5M–$250M` Micro-Markets | Terminal Ecosystem Outcome |
| :--- | :--- | :--- | :--- |
| **Blitzscale Venture Capital** | Maximize 7–10 year closed-end fund IRR via `1-in-20` power-law monopoly exits (`100x` terminal multiple) | Injects `$50M–$150M` of unnatural subsidy capital into nascent `$25M` niches; subsidizes below-cost pricing to starve craft competitors; abandons sound `15x–35x` industrial niches whose compounding cadence exceeds 10-year fund horizons | Brittle single-vendor lock-in or synchronized post-subsidy wreckage when follow-on rounds evaporate |
| **Leveraged Private Equity Roll-Ups** | Maximize levered equity MOIC via `5x–7x` EBITDA debt loading, multiple expansion, and cost extraction | Consolidates regional operators into captive local monopolies; hikes customer markups (`extraction_ratio > 0.45`); stretches supplier payables past `90` days; strips maintenance capex and redundant test capacity | Degraded `N-1` supply-chain survival, hollowed-out technician mastery, and acute debt-refinancing fragility |
| **Predatory HFT & Pure Quant Bots** | Maximize short-horizon Sharpe ratio via order-flow anticipation and volatility spread capture | Pulls quotes during `"dislocated"` inventory shocks; widens bid-ask spreads when counterparties face acute working-capital distress; Goodharts proxy liquidity metrics while amplifying physical bullwhip oscillations | Counterparty insolvency cascades, erratic capacity utilization, and collapse of forward price discovery |

### The Perennial Inversion

The Perennial Institution inverts all three failure modes. Every analytical tool, capital vehicle, underwriting protocol, and semi-autonomous bot registered within the foundry exists to execute **Industrialogenesis**: discovering structurally orphaned micro-markets where high coordination friction suppresses latent demand, seeding the missing trust and clearing infrastructure, and cultivating polycentric, multi-vendor industries capable of compounding across decades.

To prevent our own tools and human principals from drifting toward short-term extraction, cognitive burnout, or leverage-induced insolvency, all institutional activity is governed by **Seven Immutable Constitutional Canons** (`CanonId`).

---

## 2. Lexicographic Constitutional Priority

The Seven Canons do **not** form a weighted linear scorecard where extreme expected returns can compensate for ethical, structural, or ergonomic violations. Instead, The Perennial Dogma enforces a strict **lexicographic priority ordering**:

$$\mathcal{P}_1(\text{Organizational & Dyadic Sustainability}) \succ_{\text{lex}} \mathcal{P}_2(\text{Non-Extractive Polycentric Cultivation}) \succ_{\text{lex}} \mathcal{P}_3(\text{Asymmetric Compounding Surplus})$$

Formally, for any candidate action $a$ (whether registering a `BotManifest`, underwriting a `NicheCandidate`, quoting a `StabilizationQuote`, or disbursing a `SurplusAllocation`):

1. **Non-Compensatory Hard Veto:** If $a$ triggers even one `"hard_veto"` `CanonViolation` across Canons I–VII, the Dogma Gatekeeper emits `VerdictStatus.VETOED`, regardless of projected `ten_year_upside_multiple` or raw financial yield.
2. **Pre-Emptive Sanctuary Halt:** Whenever institutional `OrgHealthTelemetry` breaches `CANON_I_SUSTAINABILITY_FLOOR` or `CANON_IV_SYMBIOTIC_DYAD` ceilings, new capital outflow halts automatically before human investment committees convene.

---

## 3. The Seven Constitutional Canons

### Canon I: Organizational Sustainability Floor (`CANON_I_SUSTAINABILITY_FLOOR`)

#### Formal Doctrine & Economic Mechanism
An institution cannot cultivate thirty-year industries if it can become a forced seller during a three-year liquidity winter. Legacy funds fail because operating overhead, redemption gates, and debt covenants synchronize distress at the exact trough when nascent industrial counterparties most need patient working capital. Canon I makes institutional solvency, zero fund-level leverage, and bounded human-agent operating load absolute prerequisites for market engagement.

#### Mathematical Invariants & Hard Bounds
1. **Unencumbered Liquid Reserve Runway (`>= 36.0` Months):**
   $$R_{\text{runway}} = \frac{\text{liquid\_reserves\_usd}}{\text{monthly\_operating\_burn\_usd}} \ge 36.0 \text{ months}$$
   - `R_runway < 36.0`: Immediate `VerdictStatus.VETOED` on all net-new capital allocations and `BotManifest` activations outside `BotRole.SUSTAINABILITY_SENTINEL`.
   - `36.0 <= R_runway < 42.0`: `VerdictStatus.CONDITIONAL` throttle; stage caps compress by `50%` until Canon VII reserve replenishment restores the `48.0`-month target buffer.
2. **Fragility-Adjusted `0.25x` Fractional Kelly Sizing & Stage NAV Caps:**
   For synthesized win probability $p \in [0, 1]$, net upside odds $b > 0$, loss probability $q = 1 - p$, and counterparty fragility index $\phi \in [0, 1]$ (`counterparty_fragility_index`):
   $$f^*_{\text{kelly}} = \max\left(0,\; \frac{p \cdot b - q}{b}\right), \qquad f_{\text{perennial}} = \min\left(\text{STAGE\_NAV\_CAPS}[s],\; 0.25 \cdot f^*_{\text{kelly}} \cdot (1 - \phi)\right)$$
   where `STAGE_NAV_CAPS` strictly bounds single-niche exposure at `0.5%` (`spore`), `2.5%` (`germination`), `6.0%` (`canopy`), and `10.0%` (`old_growth`) of `nav_usd`.
3. **Drawdown & Operational Stability Ceilings:**
   - Institutional trailing drawdown freeze: `trailing_drawdown_pct <= 0.12` (`12.0%` max portfolio NAV drawdown before mandatory risk-off review; `> 0.15` triggers hard deployment freeze).
   - Bot sleeve circuit breaker: `BotManifest.max_drawdown_circuit_breaker_pct <= 0.15` (`15.0%` max sleeve drawdown).
   - Human ergonomic ceiling: `human_cognitive_load_index <= 0.75`.
   - Agent runtime reliability ceiling: `agent_drift_error_budget_used <= 0.20`.

#### Bot Engineering Requirements & Anti-Goodharting Safeguards
- Every bot must query `OrgHealthTelemetry` prior to order emission; caching stale reserve telemetry beyond one execution epoch triggers an immediate `VETOED` audit violation.
- **Anti-Goodhart Rule:** Operating burn (`monthly_operating_burn_usd`) is computed on trailing 6-month gross cash outflows inclusive of compute, field travel, and base stipends; reclassifying recurring engineering or compute expenses as "capitalized niche seeding" to inflate `reserve_runway_months` is a constitutional breach audited by `GuildCell.CONSTITUTIONAL_COUNCIL`.

#### Failure Modes Prevented
- Pro-cyclical liquidation of illiquid Stage 2 (`germination`) bottleneck stakes at fire-sale discounts.
- Over-betting noisy early-stage point estimates via full-Kelly variance ruin.
- Silent human burnout and unmonitored model drift during rapid portfolio expansion.

---

### Canon II: Asymmetric Structural Niche Selection (`CANON_II_ASYMMETRIC_NICHE`)

#### Formal Doctrine & Economic Mechanism
Consensus capital crowds into narrative-heavy megamarkets while ignoring `$5M–$250M` industrial, metrological, and infrastructure sub-sectors because diligence costs per dollar deployed appear uneconomical to conventional asset gatherers. Yet many of these micro-markets remain small *only* because a missing verification standard, shared testbed, or working-capital clearinghouse suppresses adoption. Unlocking that coordination bottleneck shifts the industry cost-and-trust curve non-linearly, expanding total addressable market `10x–100x` without requiring predatory pricing.

#### Mathematical Invariants & Hard Bounds
1. **Initial Structural TAM Window:**
   $$\$5.0\text{M} \le \text{current\_tam\_musd} \le \$250.0\text{M}$$
   Markets below `$5.0M` stay in observational research until foundational demand matures; markets above `$250.0M` typically attract conventional institutional crowding unless structurally orphaned by regulatory/technical discontinuities.
2. **Long-Horizon Expansion Convexity:**
   $$\text{ten\_year\_upside\_multiple} \ge 10.0\times \quad (\text{target design envelope: } 10.0\times\text{–}100.0\times)$$
3. **Incumbent Crowding Ceiling:**
   $$\text{incumbent\_crowding\_index} \le 0.85 \quad (\text{hard veto above } 0.85;\; \text{preferred target } \le 0.30)$$
4. **Niche Asymmetric Cultivatability Score (`nacs_score`):**
   Evaluated across three bounded sub-dimensions in `NicheScorecard`:
   - `asymmetry_component`: Combines log-scaled `ten_year_upside_multiple`, `unmet_pain_intensity`, and `(1 - incumbent_crowding_index)`.
   - `cultivatability_component`: Weights `coordination_unlockability`, `positive_externality_score`, and `(1 - estimated_extraction_ratio / 0.30)`.
   - `resilience_potential_component`: Weights `(1 - counterparty_fragility_index)` and multi-node modularity potential.

#### Bot Engineering Requirements & Anti-Goodharting Safeguards
- `BotRole.SIGNAL_CARTOGRAPHER` bots must ingest primary operational artifacts (`signal_sources` such as interconnection queue withdrawals, municipal RFP addenda, NIST/ASME committee dockets, and maintenance backlog logs) rather than secondary venture databases or social-media sentiment feeds.
- **Anti-Goodhart Rule:** Bots are prohibited from inflating `ten_year_upside_multiple` by annexing adjacent commodity TAMs where the niche bottleneck provides no causal unlock; every upside projection must attach explicit `key_bottlenecks` verifiable by `GuildCell.FRONTIER_CARTOGRAPHY` field scouts.

#### Failure Modes Prevented
- Chasing overcrowded, zero-moat hype cycles (`incumbent_crowding_index > 0.85`) where customer acquisition subsidies destroy capital.
- Deploying permanent endowment capital into stagnant lifestyle micro-caps lacking structural expansion convexity.

---

### Canon III: Cultivation Over Extraction (`CANON_III_CULTIVATION_OVER_EXTRACTION`)

#### Formal Doctrine & Economic Mechanism
When an investor resolves a critical bottleneck in a thin market, the temptation is to convert that bottleneck into a tollbooth—charging monopolistic take-rates or widening market-making spreads when suppliers and buyers have no alternative. Such tollbooth extraction chokes downstream adoption, invites regulatory backlash, and motivates participants to route around the ecosystem. Canon III mandates that The Perennial Institution capture strictly no more than `30%` of created coordination surplus, leaving `>= 70%` with operators, customers, and commons infrastructure to accelerate ecosystem compounding.

#### Mathematical Invariants & Hard Bounds
1. **Maximum Extraction Ratio Ceiling (`<= 0.30`):**
   $$\text{BotManifest.max\_extraction\_ratio} \le 0.30$$
   $$\text{NicheCandidate.estimated\_extraction\_ratio} \le 0.30$$
   $$\text{StabilizationQuote.implied\_extraction\_ratio} \le 0.30$$
   Any niche, contract, or bot quoting or projecting an extraction ratio `> 0.30` receives an immediate `VerdictStatus.VETOED`.
2. **Strict Positive Externality Floor:**
   $$\text{NicheCandidate.positive\_externality\_score} > 0.0$$
   Zero-sum or negative-externality rent-transfer schemes (e.g., surprise medical billing arbitrage, patent-troll litigation shells, or synthetic ad-click arbitrage with `positive_externality_score <= 0.0`) are constitutionally prohibited regardless of raw cash yield.
3. **Mandatory Anti-Predatory Market-Making Flag:**
   $$\text{BotManifest.prohibits\_predatory\_spread\_widening} \equiv \text{True}$$
   Any `BotManifest` submitted with `prohibits_predatory_spread_widening == False` is summarily `VETOED`.

#### Bot Engineering Requirements & Anti-Goodharting Safeguards
- `BotRole.COUNTERCYCLICAL_STABILIZER` bots must lean *against* physical supply-demand dislocations: accumulating standardized inventory when producers face transient demand air-pockets and releasing buffer inventory at bounded markups (`implied_extraction_ratio <= 0.30`) during supply squeezes.
- **Anti-Goodhart Rule:** Hidden ancillary fees, punitive late-payment traps, captive consumables lock-in, and exclusivity rebates are aggregated into `estimated_extraction_ratio`. Splitting tollbooth fees across affiliate entities to keep nominal platform take-rates below `0.30` triggers automatic clawback and `VETOED` decertification.

#### Failure Modes Prevented
- Private-equity-style price gouging that kills nascent industry adoption curves in their infancy.
- Liquidity evaporation and predatory spread widening during `"stressed"` and `"dislocated"` market regimes.

---

### Canon IV: The Symbiotic Human-Agent Dyad (`CANON_IV_SYMBIOTIC_DYAD`)

#### Formal Doctrine & Economic Mechanism
Autonomous bots operating without human physical-world judgment inevitably Goodhart proxy metrics and fail catastrophically across ontological regime boundaries. Conversely, humans operating with passive "human-in-the-loop" approval queues suffer alert fatigue, progressive skill atrophy, and anchoring to fluent machine outputs. Canon IV establishes **Bilateral Elevation** as a hard constitutional invariant: every organizational workflow must pair human domain stewards and specialized bots such that the human grows measurably sharper in causal judgment and craft mastery while the agent grows measurably better calibrated in empirical reality.

#### Mathematical Invariants & Hard Bounds
1. **Mandatory Dyadic Registration (`BotManifest`):**
   - `human_partner_role` must be explicitly bound (non-empty guild role).
   - `human_elevation_mechanism` and `agent_elevation_mechanism` must specify concrete, auditable workflows (non-empty mechanisms; generic strings fail council review).
   - `requires_blind_human_prior == True` is mandatory for all underwriting, capital-allocating, and threshold-modifying bots.
2. **Human Ergonomic & Mastery Invariants (`OrgHealthTelemetry`):**
   $$\text{human\_cognitive\_load\_index} \le 0.75, \qquad \text{human\_mastery\_growth\_score} > 0.0 \;\; (\text{target } \ge 0.60)$$
3. **Agent Reliability & Drift Budget (`OrgHealthTelemetry`):**
   $$\text{agent\_drift\_error\_budget\_used} \le 0.20$$
4. **Anti-Sycophancy & Divergence Gates (`DyadicDeliberation`):**
   Let $\Delta p = |p_{\text{human}} - p_{\text{agent}}|$ (`prior_divergence`):
   - If $\Delta p < 0.03$: `sycophancy_warning = True`; automatic `dual_key_approved` is blocked pending independent red-team verification that shared anchoring or prompt leakage did not compromise blind independence.
   - If $\Delta p > 0.25$: Naive averaging is prohibited; `dual_key_approved` awaits joint field-verification tasks resolving the ontological gap.

#### Bot Engineering Requirements & Anti-Goodharting Safeguards
- No capital deployment, Stage gate promotion, or `"dislocated"` market-making override may execute without cryptographic `dual_key_approved` co-signing by both the paired human steward and the Dogma-compliant agent system.
- **Anti-Goodhart Rule:** Bots may never optimize approval velocity or human agreement rate (`1 - prior_divergence`) as a training reward. Optimizing for human agreement breeds RLHF sycophancy and triggers immediate `VETOED` suspension by `GuildCell.TOOLSMITH_FOUNDRY`.

#### Failure Modes Prevented
- Rubber-stamp compliance theater, operator alert fatigue, and institutional loss of tacit engineering intuition.
- Unchecked autonomous flash-crashes and sycophantic echo chambers during underwriting.

---

### Canon V: Polycentric Ecosystem Resilience (`CANON_V_POLYCENTRIC_RESILIENCE`)

#### Formal Doctrine & Economic Mechanism
Conventional investors build moats by creating bottlenecks: exclusive supplier lock-in, proprietary data formats, and horizontal consolidation. While monopoly choke-points maximize short-term enterprise value for a single firm, they render the surrounding industry brittle to single-facility fires, founder succession failures, or regulatory shocks. Drawing on Elinor Ostrom's governance of polycentric commons, Canon V requires The Perennial Institution to actively eliminate single points of failure—even inside companies we fund—and graduate niches only when value creation is distributed across redundant, interoperable participants.

#### Mathematical Invariants & Hard Bounds
To graduate from Stage 3 (`LifecycleStage.CANOPY`) to Stage 4 (`LifecycleStage.OLD_GROWTH`), `IndustryResilienceReport` must simultaneously satisfy all four topological gates:
1. **Deconcentrated Revenue Topology (Herfindahl-Hirschman Index):**
   $$\text{HHI} = \sum_{i=1}^{N} s_i^2 < 0.25, \qquad \text{where } s_i = \frac{\text{revenue\_share}_i}{\sum_{j=1}^{N} \text{revenue\_share}_j}$$
2. **Zero Structural Single Points of Failure:**
   $$|\text{single\_points\_of\_failure}| = 0 \quad (\forall \text{ critical roles, } \text{redundant\_providers}_i \ge 2)$$
3. **High `N-1` Node-Removal Survivability:**
   $$\text{n\_minus\_1\_survival\_score} \ge 0.85$$
   Removing any single node $v_k$ from the directed dependency graph $G = (V, E)$ leaves at least `85%` of criticality-weighted industry throughput intact.
4. **Open Interoperability Standard Adoption:**
   $$\text{open\_standard\_adoption\_pct} \ge 0.75 \;\; (75.0\%)$$

#### Bot Engineering Requirements & Anti-Goodharting Safeguards
- `BotRole.ECOSYSTEM_CULTIVATOR` continuously computes graph centrality, `working_capital_days` asymmetries, and `N-1` cut-set vulnerabilities across portfolio supply chains, surfacing concrete `cultivation_interventions`, `human_diplomacy_actions`, and `agent_automation_actions`.
- **Anti-Goodhart Rule:** Creating nominal shell subsidiaries under common beneficial ownership does not increment `redundant_providers` or reduce `hhi_concentration`; beneficial ownership and shared physical facility dependencies are collapsed into a single parent entity prior to computing HHI and `N-1` survival.

#### Failure Modes Prevented
- Supply-chain paralysis when a sole-source component foundry, assay lab, or clearing node suffers an outage.
- Proprietary interface lock-in that fragments small markets into incompatible silos.

---

### Canon VI: Epistemic Honesty & Falsifiability (`CANON_VI_EPISTEMIC_HONESTY`)

#### Formal Doctrine & Economic Mechanism
Long-horizon patient capital faces one existential epistemic hazard: confusing patience with denial. Without pre-committed, objective disconfirmation criteria locked *before* capital is deployed, sunk-cost escalation and narrative rationalization convert patient endowments into zombie-company museums. Canon VI enforces Popperian falsifiability, cryptographic pre-commitment of independent beliefs, and strict proper scoring-rule calibration across both human stewards and machine models.

#### Mathematical Invariants & Hard Bounds
1. **Pre-Registered Bot Falsification Triggers (`>= 2`):**
   $$|\text{BotManifest.falsification\_triggers}| \ge 2$$
   Every registered bot must declare at least two concrete, observable falsification conditions under which its causal model is deemed invalid and execution halts automatically.
2. **Cryptographic SHA-256 Blind Prior Pre-Commitment (`BlindPrior`):**
   - Every `BlindPrior` must specify `success_probability` $\in [0.0, 1.0]$, `confidence` $\in [0.0, 1.0]$, `primary_thesis`, `top_risks`, and `len(falsification_criteria) >= 1`.
   - `BlindPrior.create()` serializes the canonical sorted JSON payload and computes an immutable SHA-256 `prior_hash` *before* either participant views peer beliefs.
3. **Proper Scoring Rule Calibration (`agent_brier_calibration`):**
   $$\text{BS} = \frac{1}{M} \sum_{m=1}^{M} (p_m - o_m)^2 \le 0.25$$
   where $p_m$ is predicted milestone probability and $o_m \in \{0, 1\}$ is realized empirical resolution. Exceeding `0.25` triggers mandatory `VerdictStatus.CONDITIONAL` sizing haircuts and a `GuildCell.TOOLSMITH_FOUNDRY` recalibration audit; exceeding `0.30` triggers `VerdictStatus.VETOED` suspension of autonomous probability weighting.

#### Bot Engineering Requirements & Anti-Goodharting Safeguards
- Falsification triggers must reference exogenous empirical observables (e.g., independent lab qPCR viability rates, utility field failure rates, customer reorder cohorts at unsubsidized pricing) rather than internal mark-to-model valuations.
- **Anti-Goodhart Rule:** Retroactively editing `falsification_criteria` after `prior_hash` commitment invalidates the cryptographic digest and triggers an automatic `CANON_VI_EPISTEMIC_HONESTY` hard veto; hypothesis revisions require logging a new epoch `BlindPrior` while preserving the original prediction in the Brier ledger.

#### Failure Modes Prevented
- Hindsight bias, thesis drift, and sunk-cost escalation in structurally broken theses.
- Overconfident, uncalibrated LLM probability outputs masquerading as quantitative precision.

---

### Canon VII: Regenerative Surplus & Commons Recycling (`CANON_VII_REGENERATIVE_SURPLUS`)

#### Formal Doctrine & Economic Mechanism
When a cultivated niche graduates into a resilient Stage 4 (`old_growth`) industry, steady cash-flow dividends, equipment lease repayments, and partial secondary liquidity events generate realized institutional surplus. Conventional funds distribute 100% of realized gains out of the ecosystem, starving future frontier discovery and leaving industry commons underfunded. Canon VII locks realized surplus into a constitutional four-tier **Evergreen Surplus Waterfall** (`SurplusAllocation`) that heals reserves first, elevates human-agent capacity second, strengthens open industry commons third, and seeds the next generation of Stage 1 `spore` niches fourth.

#### Mathematical Invariants & Hard Bounds
Given `gross_realized_surplus_usd` $S > 0$ and current liquid reserve shortfall $\Delta R = \max(0,\; 48.0 \cdot \text{monthly\_operating\_burn\_usd} - \text{liquid\_reserves\_usd})$:

1. **Tier 1 — Sanctuary Reserve Replenishment (`reserve_replenishment_usd`):**
   First-priority sweep restores the `48.0`-month target buffer (`12.0` months above the `36.0`-month hard floor), with a minimum baseline allocation of `25.0%` of $S$ even when fully buffered:
   $$W_1 = \min\left(S,\; \max(\Delta R,\; 0.25 \cdot S)\right)$$
2. **Tier 2 — Bilateral Human-Agent Elevation (`human_agent_elevation_usd`):**
   Funds human field sabbaticals, physical metrology apprenticeships, and agent verification/calibration compute (`26.67%` of post-Tier-1 residual, equal to `20.0%` of $S$ at steady state):
   $$W_2 = \frac{0.20}{0.75} \cdot (S - W_1)$$
3. **Tier 3 — Open Commons Reinvestment (`open_commons_reinvestment_usd`):**
   Funds open-source clearing protocols, public reference testbeds, and royalty-free interoperability standards (`33.33%` of post-Tier-1 residual, equal to `25.0%` of $S$ at steady state):
   $$W_3 = \frac{0.25}{0.75} \cdot (S - W_1)$$
4. **Tier 4 — Frontier Niche Seed Pool (`frontier_niche_seed_pool_usd`):**
   Recycles patient capital into new Stage 1 `spore` and Stage 2 `germination` cohorts (`40.00%` of post-Tier-1 residual, equal to `30.0%` of $S$ at steady state):
   $$W_4 = S - (W_1 + W_2 + W_3)$$
   Strict conservation invariant: $W_1 + W_2 + W_3 + W_4 \equiv S$, with $W_k \ge 0\;\forall k$.

#### Bot Engineering Requirements & Anti-Goodharting Safeguards
- Treasury accounting pipelines validate exact cent-level conservation across `SurplusAllocation` packets and prohibit diverting `open_commons_reinvestment_usd` into proprietary IP owned exclusively by Perennial.
- **Anti-Goodhart Rule:** Unrealized mark-to-market write-ups in illiquid Stage 2 or Stage 3 holdings may **never** be booked as `gross_realized_surplus_usd`; only settled cash receipts clear the Canon VII waterfall.

#### Failure Modes Prevented
- Endowment depletion via premature distribution of paper markups.
- Tragedy of the commons in matured Stage 4 industries whose shared standards and testbeds require ongoing maintenance.

---

## 4. Master Constitutional Gatekeeper Matrix (`DogmaConstitution`)

| Canon ID | Primary Telemetry / Data Contract | Warning Threshold (`CONDITIONAL`) | Hard Veto Threshold (`VETOED`) | Automated Gatekeeper Remediation |
| :--- | :--- | :--- | :--- | :--- |
| `CANON_I_SUSTAINABILITY_FLOOR` | `OrgHealthTelemetry`, `BotManifest`, `STAGE_NAV_CAPS` | `36.0 <= reserve_runway_months < 42.0` or `0.10 < trailing_drawdown_pct <= 0.12` | `reserve_runway_months < 36.0`, `max_capital_allocation_pct > STAGE_NAV_CAPS`, or `max_drawdown_circuit_breaker_pct > 0.15` | Freeze net-new capital commitments; route 100% of realized cash inflows to Tier 1 reserve replenishment |
| `CANON_II_ASYMMETRIC_NICHE` | `NicheCandidate`, `NicheScorecard` | `0.65 < incumbent_crowding_index <= 0.85` or `current_tam_musd` near boundary | `incumbent_crowding_index > 0.85`, `ten_year_upside_multiple < 10.0`, or `current_tam_musd` outside `[$5M, $250M]` | Reject candidate from capital nursery; redirect `SIGNAL_CARTOGRAPHER` toward uncrowded upstream bottlenecks |
| `CANON_III_CULTIVATION_OVER_EXTRACTION` | `BotManifest`, `NicheCandidate`, `StabilizationQuote` | `0.22 < estimated_extraction_ratio <= 0.30` | `max_extraction_ratio > 0.30`, `estimated_extraction_ratio > 0.30`, `implied_extraction_ratio > 0.30`, `positive_externality_score <= 0.0`, or `prohibits_predatory_spread_widening == False` | Decertify bot/quote immediately; restructure pricing toward shared clearing fees `<= 0.20` |
| `CANON_IV_SYMBIOTIC_DYAD` | `OrgHealthTelemetry`, `BotManifest`, `DyadicDeliberation` | `0.65 < human_cognitive_load_index <= 0.75`, `prior_divergence < 0.03`, or `prior_divergence > 0.25` | `human_cognitive_load_index > 0.75`, `agent_drift_error_budget_used > 0.20`, `requires_blind_human_prior == False`, or missing elevation mechanisms | Throttle alert cadence, trigger mandatory human recovery rotation, block unverified `dual_key_approved` execution |
| `CANON_V_POLYCENTRIC_RESILIENCE` | `EcosystemNode`, `SupplyChainEdge`, `IndustryResilienceReport` | `0.25 <= hhi_concentration < 0.35` in `canopy` stage | Stage 4 promotion attempted while `hhi_concentration >= 0.25`, `len(single_points_of_failure) > 0`, or `open_standard_adoption_pct < 0.75` | Hold niche in `canopy`; fund second-source supplier qualification and open-protocol adapters |
| `CANON_VI_EPISTEMIC_HONESTY` | `BlindPrior`, `BotManifest`, `OrgHealthTelemetry` | `0.20 < agent_brier_calibration <= 0.25` | `len(falsification_triggers) < 2`, empty `falsification_criteria`, invalid `prior_hash`, or `agent_brier_calibration > 0.30` | Quarantine uncalibrated model weights; enforce post-mortem Brier decomposition in `toolsmith_foundry` |
| `CANON_VII_REGENERATIVE_SURPLUS` | `SurplusAllocation`, `OrgHealthTelemetry` | Reserve buffer `< 48.0` months absorbs `> 50%` of waterfall | Distribution of unrealized paper gains or diversion of Tier 3 commons pool to proprietary IP | Revert invalid disbursement; prioritize Tier 1 cash sweep until `48.0`-month buffer is restored |
