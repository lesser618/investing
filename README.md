# The Perennial Institution

**Symbiotic Market Foundry, Constitutional Dogma Engine & Niche Industry Cultivation Operating System**

The Perennial Institution is an evergreen, zero-external-dependency Python 3.15 institutional operating system built for a singular structural mandate: **discovering overlooked, high-upside micro-markets and patiently cultivating them into polycentric, open-standard, resilient industries**—while enforcing **organizational sustainability** and **mutualistic human-agent elevation** as non-negotiable constitutional invariants.

## Quickstart (5-Line Local-First)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
perennial ingest --offline
perennial gauntlet --stress
perennial serve
```

---

## 1. Institutional Vision & Why Legacy Capital Models Fail Niche Industries

Conventional financial institutions systematically destroy or overlook the most fertile frontier micro-markets because their fund structures, fee models, and automation incentives violate industrial ecology:

| Capital Model | Core Structural Failure Mode | Failure Mechanism in Emerging Niche Markets | The Perennial Counter-Architecture |
| :--- | :--- | :--- | :--- |
| **Venture Capital (VC)** | **10-Year Closed-End Fund Clock & Monopoly Blitzscaling** | Forces $50M–$300M micro-markets to prematurely centralize, enclose open protocols, or burn unit economics chasing artificial 100x blitzscale exits. | **Monotonic Four-Stage Cultivation (`Spore -> Germination -> Canopy -> Old Growth`)** with strict stage-gated NAV caps (`0.5% -> 2.5% -> 6.0% -> 10.0%`). |
| **Private Equity (PE)** | **Leveraged Debt Extraction & Working-Capital Starvation** | Loads fragile industrial suppliers with debt, strips redundancy, extends payables, and converts resilient craft/supply networks into brittle single points of failure. | **Canon III Anti-Extraction Ceiling & Canon V Polycentricity** targeting low HHI concentration, `N-1` node survivability, and open-standard interoperability. |
| **Predatory HFT / Market Makers** | **Pro-Cyclical Liquidity Withdrawal & Spread Blowouts** | Quotes tight spreads only in calm markets, then widens spreads 10x–50x or vanishes during physical supply/demand shocks—amplifying boom-bust producer bankruptcies. | **`CounterCyclicalStabilizerBot`** anchored to fundamental reproduction cost with bounded carrying-cost spreads and physical/clearing buffer absorption. |
| **Extractive AI Automation** | **Human Deskilling & Rubber-Stamp Sycophancy** | Replaces domain mastery with passive "click-approve" prompts, causing human skill atrophy, anchoring bias, and uncalibrated silent model drift. | **Blind-First Cryptographic Dyads (`BlindPrior` + `DyadicEngine`)** requiring independent pre-committed SHA-256 priors, Brier calibration, and bilateral elevation tasks. |

---

## 2. Constitutional Architecture: Seven Canons & Six Symbiotic Guilds

All capital allocation, ecosystem interventions, and autonomous/semi-autonomous bots are governed by immutable constitutional specifications:

- **[The Perennial Dogma](docs/DOGMA.md)** — The seven constitutional canons, hard veto thresholds, and safe Kelly sizing rules.
- **[Institutional Charter](docs/INSTITUTIONAL_CHARTER.md)** — Evergreen capital structure, guild topology, pacing guardrails, and Sanctuary governance.
- **[Human-Agent Collaboration Protocol](docs/HUMAN_AGENT_COLLABORATION.md)** — Blind-first dyadic underwriting, anti-sycophancy checks, and bilateral mastery loops.
- **[Niche Cultivation Framework](docs/CULTIVATION_FRAMEWORK.md)** — Quantitative NACS discovery scoring, HHI/`N-1` network resilience engineering, and Stage 1–4 graduation gates.

### The Seven Immutable Canons (`CanonId`)

| Canon | Constitutional Principle | Runtime Enforcement Mechanism |
| :--- | :--- | :--- |
| **Canon I** | **Sustainability Floor** | Enforces liquid reserve runway floors, trailing drawdown circuit breakers, human cognitive-load pacing, and agent drift error budgets before expansion. |
| **Canon II** | **Asymmetric Structural Niches** | Screens overlooked, high-pain, low-crowding micro-markets via the Niche Asymmetry & Cultivatability Score (`NACS`) with fractional Safe Kelly caps. |
| **Canon III** | **Cultivation Over Extraction** | Hard-vetoes predatory rent extraction, hidden spread blowouts, and zero-sum value capture (`max_extraction_ratio` ceilings on niches and bots). |
| **Canon IV** | **Symbiotic Human-Agent Dyad** | Every bot must pair with a named human guild partner, lock blind priors before peer reveal, and emit concrete human mastery + agent calibration actions. |
| **Canon V** | **Polycentric Industry Resilience** | Evaluates supply-chain graphs for Herfindahl-Hirschman concentration (`HHI`), single points of failure (`SPOFs`), `N-1` survivability, and open standards. |
| **Canon VI** | **Epistemic Honesty & Falsifiability** | Requires explicit falsification criteria on every thesis/bot charter and logs all deliberations and Brier-scored predictions to a SHA-256 hash-chained SQLite ledger. |
| **Canon VII** | **Regenerative Surplus Waterfall** | Channels realized Stage 4 `Old Growth` surplus sequentially into Reserve Replenishment, Human-Agent Elevation, Open Commons, and Next-Cohort Spore Seeding. |

### The Six Symbiotic Guild Cells (`GuildCell`)

| Guild Cell | Human Counterpart | Agent / Bot Counterpart | Core Mandate |
| :--- | :--- | :--- | :--- |
| `frontier_cartography` | Field Ethnographer & Domain Scout | `SignalCartographerBot` | Uncover latent bottlenecks in underserved niches; pair quantitative telemetry with on-site ethnography. |
| `epistemic_underwriting` | Principal Thesis Underwriter | `DyadicEngine` | Synthesize blind SHA-256 human & agent priors, penalize sycophancy, and compute Safe Kelly allocations. |
| `market_nursery` | Venture Architect & Market Structure Steward | `EcosystemCultivatorBot` & `CounterCyclicalStabilizerBot` | Seed missing clearing/verification nodes, foster open standards, and dampen boom-bust price whipsaws. |
| `sustainability_sanctuary` | Institutional Stewardship Ombuds | `SustainabilitySentinelBot` | Guard reserve runway, prevent human cognitive burnout, audit Brier drift, and govern surplus waterfalls. |
| `toolsmith_foundry` | Systems & Verification Architect | Constitutional Test & Ledger Harness | Maintain zero-dependency deterministic engines, cryptographic ledgers, and simulation harnesses. |
| `constitutional_council` | Senior Constitutional Steward | `DogmaConstitution` | Adjudicate hard vetoes, stage graduations, and emergency Sanctuary freezes. |

---

## 3. Regenerative Institutional Flywheel

```mermaid
flowchart LR
    C["1. Dogma Gatekeeper<br/>(Charter & Breakers)"] --> S["2. Frontier Cartography<br/>(SignalCartographerBot)"]
    S --> D["3. Blind-First Dyad<br/>(SHA-256 Priors + Safe Kelly)"]
    D --> N["4. Market Nursery<br/>(EcosystemCultivatorBot)"]
    N --> B["5. Buffer Stabilization<br/>(CounterCyclicalStabilizerBot)"]
    B --> W["6. Sanctuary & Surplus Waterfall<br/>(SustainabilitySentinelBot + Ledger)"]
    W --> C
```

---

## 4. Codebase Architecture Map

Zero external runtime dependencies (`pyproject.toml` `dependencies = []`), pure Python standard library (`dataclasses`, `sqlite3`, `hashlib`, `enum`, `argparse`, `json`, `math`, `unittest`):

```text
investing/
├── pyproject.toml                         # Zero-dependency package manifest & `perennial` CLI script
├── README.md                              # Institutional overview, architecture map & CLI quickstart
├── data/
│   └── seed_niches.json                   # Curated candidate niches (approved, conditional, vetoed) & sample ecosystems
├── docs/
│   ├── DOGMA.md                           # The Seven Constitutional Canons & quantitative invariants
│   ├── INSTITUTIONAL_CHARTER.md           # Evergreen governance, guild structure & Sanctuary pacing
│   ├── HUMAN_AGENT_COLLABORATION.md       # Blind-first dyadic protocol & anti-deskilling guarantees
│   └── CULTIVATION_FRAMEWORK.md           # NACS scoring, Spore->Old Growth stages & HHI/N-1 resilience math
├── src/
│   └── perennial/
│       ├── __init__.py                    # Public institutional API exports
│       ├── __main__.py                    # `python -m perennial` module entry point
│       ├── models.py                      # Immutable typed domain contracts, enums & SHA-256 BlindPrior locks
│       ├── cli.py                         # Interactive Markdown/ASCII & `--json` CLI workflows
│       ├── dogma/                         # DogmaConstitution gatekeeper & fractional Safe Kelly allocator
│       ├── collaboration/                 # DyadicEngine blind-prior synthesis & bilateral elevation generator
│       ├── frameworks/                    # NicheDiscoveryEngine, IndustryCultivationEngine & SustainabilityEngine
│       ├── ledger/                        # Tamper-evident SHA-256 hash-chained SQLite WAL EpistemicLedger & atomic JSON writes
│       ├── simulation/                    # Multi-regime adversarial Monte Carlo gauntlet & risk-bound stress scorecard
│       ├── data/                          # Bundled package-data fallback JSON catalogs (`seed_niches.json`, `offline_signal_snapshot.json`)
│       ├── vault/                         # InstitutionalVault (SQLite WAL, cohort_artifacts) & redacted Cohort snapshot/verify
│       ├── workbench/                     # Strict `127.0.0.1`-only zero-CDN HTTP workbench (`GET /api/health`, `GET /api/cohort/summary`)
│       └── bots/
│           ├── base.py                    # DogmaCompliantBot ABC & DogmaViolationError circuit breaker
│           ├── signal_cartographer.py     # SignalCartographerBot (Frontier Cartography Guild)
│           ├── ecosystem_cultivator.py    # EcosystemCultivatorBot (Market Nursery Guild)
│           ├── countercyclical_stabilizer.py # CounterCyclicalStabilizerBot (Market Nursery Guild)
│           └── sustainability_sentinel.py # SustainabilitySentinelBot (Sustainability Sanctuary Guild)
└── tests/                                 # Comprehensive stdlib `unittest` suite across all layers
```

---

## 5. Quickstart & CLI Verification Commands

### Windows PowerShell

```powershell
# 1. Run the complete 6-stage institutional lifecycle flywheel
$env:PYTHONPATH='src'; python -m perennial simulate-flywheel

# 2. Scan and rank candidate micro-markets + generate Field Ethnographer agendas
$env:PYTHONPATH='src'; python -m perennial scan-niches

# 3. Audit all 4 institutional bots AND verify constitutional veto of a predatory bot
$env:PYTHONPATH='src'; python -m perennial audit-dogma --simulate-extractive-bot

# 4. Run Blind-First Human-Agent Dyadic Underwriting with SHA-256 prior locks
$env:PYTHONPATH='src'; python -m perennial deliberate

# 5. Diagnose ecosystem HHI / SPOFs / N-1 survival & quote counter-cyclical buffers
$env:PYTHONPATH='src'; python -m perennial cultivate

# 6. Check Sustainability Sanctuary status & stress-test a 10-month runway circuit breaker
$env:PYTHONPATH='src'; python -m perennial status
$env:PYTHONPATH='src'; python -m perennial status --runway-months 10 --surplus-usd 2500000

# 7. Run adversarial Monte Carlo gauntlet + risk-bound stress scenarios (Perennial v2.1)
$env:PYTHONPATH='src'; python -m perennial gauntlet --stress --max-drawdown-bound 0.25 --json

# 8. Export & verify deterministic redacted Cohort 001 JSON snapshot bundle (with offline replay)
$env:PYTHONPATH='src'; python -m perennial snapshot --db .perennial_state/institution.sqlite3 --out .perennial_state/cohort_001_snapshot.json --json
$env:PYTHONPATH='src'; python -m perennial snapshot --verify .perennial_state/cohort_001_snapshot.json --json

# 9. Launch the loopback-only (127.0.0.1) zero-CDN Symbiotic Guild Workbench (includes Cohort 001 summary panel)
$env:PYTHONPATH='src'; python -m perennial serve --db .perennial_state/institution.sqlite3 --host 127.0.0.1 --port 8765

# 10. Emit machine-readable JSON on any subcommand
$env:PYTHONPATH='src'; python -m perennial simulate-flywheel --json

# 11. Execute the full zero-dependency unit test suite
$env:PYTHONPATH='src'; python -m unittest discover -s tests -v
```

### POSIX (`bash` / `zsh`)

```bash
PYTHONPATH=src python3 -m perennial simulate-flywheel
PYTHONPATH=src python3 -m perennial scan-niches
PYTHONPATH=src python3 -m perennial audit-dogma --simulate-extractive-bot
PYTHONPATH=src python3 -m perennial deliberate
PYTHONPATH=src python3 -m perennial cultivate
PYTHONPATH=src python3 -m perennial gauntlet --stress --max-drawdown-bound 0.25 --json
PYTHONPATH=src python3 -m perennial snapshot --db .perennial_state/institution.sqlite3 --out .perennial_state/cohort_001_snapshot.json --json
PYTHONPATH=src python3 -m perennial snapshot --verify .perennial_state/cohort_001_snapshot.json --json
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
