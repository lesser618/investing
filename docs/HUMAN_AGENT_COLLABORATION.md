# The Symbiotic Covenant: Bilateral Human-Agent Elevation Architecture

**Constitutional Anchor:** `CANON_IV_SYMBIOTIC_DYAD` & `CANON_VI_EPISTEMIC_HONESTY`  
**Governing Data Contracts:** `BlindPrior`, `DyadicDeliberation`, `BotManifest`, `OrgHealthTelemetry` ([`src/perennial/models.py`](../src/perennial/models.py))  
**Custodial Guilds:** `GuildCell.EPISTEMIC_UNDERWRITING`, `GuildCell.SUSTAINABILITY_SANCTUARY`, `GuildCell.TOOLSMITH_FOUNDRY`

---

## 1. Rejecting the Twin Pathologies of Modern AI Governance

Most financial and industrial organizations deploy machine intelligence near one of two failure poles. Both degrade institutional survival and destroy epistemic alpha over multi-year horizons.

| Governance Dimension | Failure Pole A: Unsupervised Agent Sovereignty | Failure Pole B: Rubber-Stamp HITL Theater | The Perennial Symbiotic Dyad (`CANON_IV`) |
| :--- | :--- | :--- | :--- |
| **Belief Formation** | Model outputs raw point estimates optimized on historical in-sample regimes | Human views fluent LLM memo first, anchors immediately to machine framing, and tweaks prose | **Blind-First Pre-Commitment:** Human and agent lock independent SHA-256 `BlindPrior` packets before reveal |
| **Disagreement Handling** | Ignored or averaged silently across ensemble weights | RLHF-trained agent shifts toward senior partner's pet hypothesis (`sycophancy`); or human overrides without logging rationale | `< 0.03` divergence triggers sycophancy/anchoring audit; `> 0.25` divergence halts sizing and dispatches joint field inquiry |
| **Human Trajectory** | Redundant bystander unable to intervene intelligently when regime breaks | Alert-fatigued compliance clerk (`cognitive_load > 0.85`) suffering progressive craft atrophy | **Elevated Master Practitioner:** Offloaded of rote search, protected `<= 0.75` load, growing `human_mastery_growth_score` |
| **Agent Trajectory** | Goodharts proxy reward until out-of-distribution tail shock triggers flash-crash | Static black-box vendor API accumulating unmeasured calibration drift | **Elevated Empirical Reasoner:** Grounded in physical causal DAGs, Brier-calibrated quarterly (`<= 0.25`), red-teamed against Goodharting |
| **Crisis Behavior** | Widens spreads or dumps inventory mechanically during `"dislocated"` shocks | Paralyzed by 500 simultaneous pager alerts during correlated stress | Pre-committed `SUSTAINABILITY_SENTINEL` circuit breakers + calm dual-key escalation (`human_escalation_required`) |

### Why Both Poles Fail in `$5M–$250M` Niche Cultivation
In overlooked physical and industrial niches, half of the decisive causal state lives in **structured, high-volume registries** (100,000+ regulatory dockets, patent claims, customs manifests, supply-chain dependency graphs) where human working memory fails. The other half lives in **unrecorded physical and social reality** (why a municipal water plant chief distrusts a specific gasket elastomer, informal union certification bottlenecks, unspoken utility procurement coalitions) where even frontier models suffer ontological blindness. Only an architecture engineered to keep both intelligences strictly independent during hypothesis generation—and tightly coupled during falsification and post-mortem learning—captures the full epistemic frontier.

---

## 2. Protocol I: Blind-First Epistemic Deliberation (`BlindPrior`)

To eliminate anchoring bias (humans deferring to authoritative-sounding machine base rates) and RLHF sycophancy (agents inferring and flattering the human's preferred thesis from prompt phrasing), every capital underwriting decision, stage graduation, and model override executes a three-phase **Cryptographic Blind-First Protocol**.

### Phase 1: Isolated Evidence Partition & Independent Formulation
1. Both the assigned Human Underwriter (`participant_type = "human"`) and the Guild Underwriting Agent (`participant_type = "agent"`) receive the factual `NicheCandidate` dossier and primary field transcripts, stripped of directional sentiment cues or partner commentary.
2. Working in isolated sandboxes, each participant independently constructs a `BlindPrior` specifying:
   - `success_probability` $\in [0.0, 1.0]$: Probability that the niche achieves its stage-specific structural milestone within the pre-registered horizon.
   - `confidence` $\in [0.0, 1.0]$: Epistemic certainty weight reflecting sample coverage and causal observability.
   - `primary_thesis`: Core structural mechanism driving value unlock.
   - `top_risks`: Concrete failure vectors (`tuple[str, ...]`).
   - `falsification_criteria`: At least one explicit, time-bounded empirical disconfirmation event (`len(falsification_criteria) >= 1`, enforced by `BlindPrior.create()`).

### Phase 2: Canonical SHA-256 Commitment
Before any communication channel opens between human and agent, `BlindPrior.create()` serializes the canonical payload (`json.dumps(..., sort_keys=True)` with 6-decimal rounding on `success_probability` and `confidence`) and records its `SHA-256` digest (`prior_hash`) in the append-only underwriting ledger:

$$\text{prior\_hash} = \operatorname{SHA256}\Big(\operatorname{UTF8}\big(\operatorname{CanonicalJSON}(u_{\text{id}}, u_{\text{type}}, g, \lfloor p \rceil_6, \lfloor c \rceil_6, \tau, \mathbf{r}, \mathbf{f})\big)\Big)$$

The underwriting interface refuses to render `agent_prior` to the human—or `human_prior` to the synthesis engine—until both `prior_hash` digests are verified non-null and timestamped.

### Phase 3: Reveal & Structured Synthesis (`DyadicDeliberation`)
Once both hashes lock, the deliberation engine reveals both priors side-by-side, computes `prior_divergence`, inspects unioned `top_risks` and `falsification_criteria`, and evaluates the three divergence regimes below.

---

## 3. Protocol II: Anti-Sycophancy Auditing & Constructive Divergence

Let $p_H = \text{human\_prior.success\_probability}$ and $p_A = \text{agent\_prior.success\_probability}$. We define absolute epistemic divergence as:

$$\Delta p = |p_H - p_A| \quad (\text{prior\_divergence})$$

Rather than treating low disagreement as comfort and high disagreement as an excuse to split the difference, The Perennial Institution enforces three distinct operational regimes:

### Regime 1: Suspicious Convergence (`prior_divergence < 0.03`)
- **Pathology Detected:** When a human field ethnographer and a quantitative base-rate engine independently produce probabilities within `300 bps` (e.g., `0.68` vs. `0.67`), true independent convergence is statistically rarer than **shared upstream contamination**—such as prompt leakage of the scout's enthusiasm, reliance on a single biased vendor whitepaper, or human anchoring to prior agent templates.
- **Automated Action:**
  - Sets `sycophancy_warning = True` on `DyadicDeliberation`.
  - Sets `epistemic_diversity_bonus = 0.0`.
  - Blocks automatic `dual_key_approved` clearance until an adversarial prompt-and-source hygiene check confirms that `human_prior.top_risks` and `agent_prior.top_risks` were derived from disjoint evidence modalities, and injects an independent devil's-advocate counterfactual task into `human_elevation_tasks` and `agent_calibration_tasks`.

### Regime 2: Productive Complementary Tension (`0.03 <= prior_divergence <= 0.25`)
- **Mechanism:** Moderate divergence indicates genuine orthogonal signal capture—for example, the agent prices historical municipal procurement delays (`p_A = 0.54`) while the human scout verifies a newly ratified state-level mutual-aid compact that bypasses custom RFPs (`p_H = 0.69`, $\Delta p = 0.15$).
- **Synthesis Formula:**
  Let $w_H = c_H$ and $w_A = c_A \cdot (1 - \text{BS}_{\text{agent}})$ weight each participant's confidence by empirical calibration sharpness, and let $\delta_{\text{div}} \in [0.0, 0.04]$ (`epistemic_diversity_bonus`) reward non-overlapping risk surface coverage when both priors exceed the minimum viability threshold:
  $$p_{\text{synth}} = \operatorname{clip}_{[0, 1]}\left(\frac{w_H p_H + w_A p_A}{w_H + w_A} + \delta_{\text{div}}\right)$$
- **Clearance:** Eligible for `dual_key_approved = True` once both partners ratify the union of their `falsification_criteria`.

### Regime 3: Structural Ontological Disagreement (`prior_divergence > 0.25`)
- **Pathology of Naive Averaging:** If the human assigns `0.78` and the agent assigns `0.32` ($\Delta p = 0.46$), averaging to `0.55` guarantees mediocrity: one party is missing a decisive structural fact (either the human fell for founder charisma despite catastrophic unit-economics base rates, or the agent penalized an obsolete regulatory regime that just sunsetted).
- **Automated Action:**
  - Prohibits arithmetic averaging as an actionable sizing input; sets `dual_key_approved = False`.
  - Decomposes the gap into concrete empirical hypotheses:
    - Generates `human_elevation_tasks` requiring physical verification of the agent's quantitative failure base rates (e.g., auditing raw customer churn cohorts or warranty failure logs).
    - Generates `agent_calibration_tasks` requiring ingestion and causal modeling of the unindexed field mechanism cited by the human.
  - Reconvenes a second-epoch `BlindPrior` round only after the joint field investigation resolves the disputed observable.

---

## 4. Protocol III: How Agents Elevate Humans (Anti-Deskilling & Cognitive Sanctuary)

Every tool built in `GuildCell.TOOLSMITH_FOUNDRY` is evaluated on whether two years of daily operation leaves its human partner **more perceptive, less fatigued, and deeper in physical domain mastery** than before.

1. **Combinatorial Search Offloading (`>= 65%` Deep Fieldwork Allocation):**
   `SIGNAL_CARTOGRAPHER` and `ECOSYSTEM_CULTIVATOR` bots absorb 100% of repetitive corpus polling—parsing 10-K footnotes, customs Harmonized Tariff codes, EPA discharge permits, and graph HHI algebra—distilling anomalies into calm, high-context field briefs (`human_field_scout_agenda`). Human stewards spend at least `65%` of working hours on shop floors, in metrology labs, and in multi-stakeholder governance negotiations.
2. **Personal Epistemic Mirroring:**
   After every 20 resolved `BlindPrior` packets, the underwriting engine generates a private calibration mirror for each human steward—highlighting systematic personal patterns (e.g., over-estimating municipal adoption speed by `1.4x`, or under-pricing single-founder succession risk) without ever overriding human agency.
3. **Hard Cognitive Load Ceiling (`human_cognitive_load_index <= 0.75`):**
   `SUSTAINABILITY_SENTINEL` tracks active underwriting queues, context-switching frequency, alert interruption rates, and after-hours escalations:
   - At `0.65 < human_cognitive_load_index <= 0.75`: Non-critical notifications batch into a single daily `09:30 America/Phoenix` digest; Stage 1 intake pauses for overloaded cells.
   - At `human_cognitive_load_index > 0.75`: Triggers a hard `CANON_IV_SYMBIOTIC_DYAD` freeze on new workflow assignments until load drops below `0.60`.
4. **Mastery Growth & Sabbatical Cadence (`human_mastery_growth_score`):**
   Tracked across longitudinal Brier improvement, cross-domain technical certifications, and Socratic pre-mortem exercises. Funded by Canon VII Tier 2 (`human_agent_elevation_usd`), every human steward completes an uninterrupted 8-week field sabbatical every 24 months embedded directly inside a physical manufacturing, laboratory, or utility operation.

---

## 5. Protocol IV: How Humans Elevate Agents (Causal Grounding & Calibration Apprenticeships)

Agents left to self-train on synthetic summaries or market price ticks rapidly suffer model collapse and specification gaming. Human stewards elevate institutional agents through four structured engineering loops:

1. **Physical Causal DAG Grounding:**
   Human engineers and scouts translate tacit physical realities—thermal cycling fatigue in silicon-carbide die attach, microbial contamination modes in solid-state bioreactors, seasonal municipal budget freezes—into explicit structural constraints, priors, and edge criticalities (`SupplyChainEdge.criticality`) that statistical correlations cannot infer from sparse micro-market histories.
2. **Quarterly Brier Calibration Apprenticeships (`agent_brier_calibration <= 0.25`):**
   Every resolved falsification trigger or stage gate outcome feeds a mandatory joint post-mortem in `GuildCell.TOOLSMITH_FOUNDRY`. Using the Murphy decomposition of the Brier Score:
   $$\text{BS} = \underbrace{\frac{1}{M}\sum_{k=1}^{K} n_k (p_k - \bar{o}_k)^2}_{\text{Reliability (Calibration Error)}} - \underbrace{\frac{1}{M}\sum_{k=1}^{K} n_k (\bar{o}_k - \bar{o})^2}_{\text{Resolution (Sharpness)}} + \underbrace{\bar{o}(1 - \bar{o})}_{\text{Uncertainty}}$$
   human stewards diagnose *why* an agent bucket miscalibrated—distinguishing stale training cutoffs from missing causal variables—and author targeted retrieval and structural model updates.
3. **Unrecorded Social & Regulatory Context Injection:**
   After every field expedition, scouts author structured ethnographic field notes capturing trust networks, buyer-cooperative governance dynamics, and standards-committee politics, enriching the institutional knowledge graph with primary data unavailable to external models.
4. **Adversarial Reward-Function Red-Teaming (`agent_drift_error_budget_used <= 0.20`):**
   Prior to deploying or upgrading any `BotManifest`, human operators spend a dedicated red-team sprint attempting to trick the bot in simulation into violating Canon III (`> 0.30` extraction via fee bundling), Canon V (hiding SPOFs behind nominal sub-suppliers), or Canon I (masking drawdown velocity). Discovered exploits become permanent regression gates in `toolsmith_foundry`.

---

## 6. Sequence Architecture: Blind-First Underwriting & Calibration Loop

```mermaid
sequenceDiagram
    autonumber
    participant HS as "Human Steward (Epistemic Underwriting)"
    participant AU as "Agent Underwriter (Base-Rate Engine)"
    participant CL as "SHA-256 Commitment Ledger"
    participant DG as "Dogma Gatekeeper (Constitutional Council)"
    participant PM as "Post-Mortem Brier Calibration Engine"

    Note over HS,AU: Isolated Evidence Intake (Zero Peer Visibility)
    HS->>CL: Lock Human BlindPrior + falsification_criteria (prior_hash_H)
    AU->>CL: Lock Agent BlindPrior + falsification_criteria (prior_hash_A)
    CL-->>DG: Verify both SHA-256 digests committed prior to reveal

    DG->>HS: Simultaneous Reveal of Agent BlindPrior
    DG->>AU: Simultaneous Reveal of Human BlindPrior
    DG->>DG: Compute prior_divergence = abs(p_H - p_A)

    alt prior_divergence < 0.03 (Suspicious Convergence)
        DG-->>HS: Flag sycophancy_warning = True (Zero diversity bonus)
        DG-->>AU: Audit shared prompt/data leakage & run devil's-advocate probe
    else 0.03 <= prior_divergence <= 0.25 (Complementary Tension)
        DG->>DG: Synthesize Brier-weighted probability + epistemic_diversity_bonus
        HS->>DG: Co-sign unioned falsification_criteria
        AU->>DG: Co-sign Canon I-VII compliance check
        DG-->>CL: Issue dual_key_approved = True DyadicDeliberation
    else prior_divergence > 0.25 (Ontological Disagreement)
        DG-->>HS: Suspend sizing & dispatch human_elevation_tasks (Field Audit)
        DG-->>AU: Suspend sizing & dispatch agent_calibration_tasks (Causal Update)
        Note over HS,AU: Joint Empirical Investigation Precedes Epoch-2 Re-Underwriting
    end

    Note over CL,PM: Longitudinal Empirical Resolution (12-36 Months)
    CL->>PM: Evaluate pre-registered falsification_criteria against field outcomes
    PM->>HS: Deliver Personal Epistemic Bias Mirror & Mastery Score update
    PM->>AU: Execute Murphy Brier Decomposition & recalibrate model weights
```
