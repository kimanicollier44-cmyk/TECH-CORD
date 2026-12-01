# 🛰️ TECH-CORD // A-C-D-MATRIX-FORCE

![Cover](./assets/cover.png)

**Universal Autonomous Web3 Swarm — Dual-Mesh (Clearnet / Dark Web toggle).**

One `main.py`. Pure Python standard library. Zero dependencies. Fully deterministic.
No real network calls, no real message sending, no real darkweb access — every route,
bot, decoy and signature is a **labelled simulation**, and every real-world action sits
behind a **HOLD gate**.

[![CI](https://github.com/kimanicollier44-cmyk/TECH-CORD/actions/workflows/ci.yml/badge.svg)](https://github.com/kimanicollier44-cmyk/TECH-CORD/actions/workflows/ci.yml)
[![Docker Publish](https://github.com/kimanicollier44-cmyk/TECH-CORD/actions/workflows/docker-publish.yml/badge.svg)](https://github.com/kimanicollier44-cmyk/TECH-CORD/actions/workflows/docker-publish.yml)

---

## 🧰 Tech Stack

### Language & Runtime
![Python](https://img.shields.io/badge/Python-3.12-3776AB)
![Stdlib Only](https://img.shields.io/badge/Dependencies-ZERO-brightgreen)
![Deterministic](https://img.shields.io/badge/Output-Deterministic-blue)

### Architecture
![State Machine](https://img.shields.io/badge/Core-State%20Machine-orange)
![DAG Planner](https://img.shields.io/badge/Planner-DAG%20Tasks-orange)
![Agent Swarm](https://img.shields.io/badge/Agents-7%20Roles-orange)

### Security
![Blast Shield](https://img.shields.io/badge/Security-Blast%20Shield-red)
![Rate Limit](https://img.shields.io/badge/Security-Rate%20Limit%20Mask-red)
![Airgap Signer](https://img.shields.io/badge/Security-Airgap%20Signer-red)
![Honeypot](https://img.shields.io/badge/Security-HoneypotX%20Decoy-red)

### Networking & Mesh
![Clearnet](https://img.shields.io/badge/Mesh-Clearnet%20Sim-2496ED)
![Tor](https://img.shields.io/badge/Tor-simulated-7D4698)
![I2P](https://img.shields.io/badge/I2P-simulated-7D4698)
![LTE-6G](https://img.shields.io/badge/Wireless-LTE--6G%20Failover%20Sim-2496ED)

### Storage & Memory
![Q6G](https://img.shields.io/badge/Storage-Q6G%201TB%20Sim-purple)
![LRU Cache](https://img.shields.io/badge/Cache-LRU-purple)
![Vector Index](https://img.shields.io/badge/Memory-Hashed%20Vector%20Index-purple)

### DevOps
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)
![pytest](https://img.shields.io/badge/Tests-pytest-0A9EDC)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 🔄 What It Does — Step by Step

1. **Boot the Matrix.** The core orchestrator (a strict state machine) starts at `IDLE`.
2. **Plan.** You hand the planner a goal (a mini-PRD). It decomposes it into a 7-task DAG — intake → design → build → test → security → deploy → report — and topologically sorts it. Deploy also waits on the security review.
3. **Index memory.** The memory module sketches repos into hashed token vectors + AST counts, so the swarm can "recall" the most relevant repo for a query — a stand-in for a real embedding index.
4. **Scout.** The scout agent surveys a simulated target surface and fingerprints it.
5. **Build.** The builder records one simulated artefact (with a hash) per planned task. Nothing is written to disk.
6. **Test / fuzz.** The tester agent runs deterministic pseudo-fuzz cases over the artefacts and reports a verdict. Crashes: zero, by construction and by check.
7. **Deploy — STOP.** The deployer stages the plan and hits the **HOLD gate**. It never executes. A human operator has to approve any real deploy, outside this program.
8. **Mask the footprint.** The footprint_mask agent mints a rotating pseudonymous handle (simulation only — no traffic exists to mask).
9. **Bridge to the lab.** The netlab_bridge agent runs the scenario through the NetLab simulator for per-hop latency/loss numbers.
10. **Report.** The reporter hashes all run records into a deterministic report ID.
11. **Talk — into the outbox.** Discord / Telegram / WhatsApp bot bridges and the darkweb relay write **outbox records only**. Nothing is transmitted, ever. The darkweb relay refuses to record anything unless the mesh toggle is set to `DARKWEB`, and even then the route is labelled `.onion.sim` hops.
12. **Contain faults.** The blast shield computes how far a fault could spread through the service graph, then shows the smaller contained set once bulkheads are applied.
13. **Fail over.** The cellular gateway simulates a fibre → LTE-6G failover.
14. **Sign — with a human present.** The airgap signer refuses to sign unless the operator-present flag is passed, mirroring a physical button press. It uses a labelled **test key** and says so in every record.

---

## 🧭 Module Flowcharts

### Core — Matrix state machine

```mermaid
flowchart LR
    IDLE --> PLANNING --> EXECUTING --> VERIFYING --> REPORTING --> IDLE
    PLANNING --> HOLD
    EXECUTING --> HOLD
    HOLD --> IDLE
    EXECUTING --> FAULT --> IDLE
```

### Planner — DAG decomposer

```mermaid
flowchart TD
    G[Goal / mini-PRD] --> T1[Intake]
    T1 --> T2[Design] --> T3[Build] --> T4[Test]
    T4 --> T5[Security review]
    T5 --> T6[Deploy - HOLD gated]
    T4 --> T6
    T6 --> T7[Report]
```

### Memory — vector / AST index sim

```mermaid
flowchart LR
    D[Repo sketch] --> E[Hashed token vector]
    D --> A[AST sketch: defs / classes / imports]
    Q[Query] --> E
    E --> C[Cosine ranking] --> R[Top-k repos]
```

### Agents — the swarm

```mermaid
flowchart TD
    P[Plan] --> S[Scout] --> B[Builder] --> T[Tester / fuzz auditor]
    T --> D[Deployer - HOLD]
    B --> F[Footprint mask]
    S --> N[Netlab bridge]
    T --> R[Reporter]
    D --> R
```

### Comms — dual-mesh outbox

```mermaid
flowchart LR
    M[Message] --> H{Mesh toggle}
    H -->|CLEARNET| C[Discord / Telegram / WhatsApp bridges]
    H -->|DARKWEB| W[Darkweb relay - .onion.sim hops]
    C --> O[(OUTBOX - never sent)]
    W --> O
```

### Security — blast shield + rate limit mask

```mermaid
flowchart TD
    F[Fault in a service] --> G[Service graph walk]
    G --> U[Uncontained blast radius]
    G --> B[Bulkheads applied]
    B --> K[Contained set + stopped list]
    API[Incoming calls] --> RL[Token bucket] -->|tokens left| OK[Allowed]
    RL -->|empty| DENY[Denied + counted]
```

### Wireless + Services

```mermaid
flowchart LR
    FIB[Fibre primary] -->|fault simulated| FO[Failover]
    FO --> LTE[LTE-6G backup sim]
    SB[Sandbox-API] -->|whitelisted ops only| EX[add / mul / sha / len]
    HP[HoneypotX] -->|probe| BAN[Fake banner + log record]
```

### NetLab — simulator

```mermaid
flowchart LR
    SC[Scenario name] --> RNG[Seeded RNG]
    RNG --> H1[Hop 1] --> H2[Hop 2] --> H3[Hop 3] --> H4[Hop 4]
    H4 --> SUM[Total RTT + loss table]
```

### Hardware — mounts + airgap signer

```mermaid
flowchart TD
    HDD[HDD mount sim] --> MT[(Mount table)]
    PAY[Payload] --> GATE{Operator present?}
    GATE -->|no| HOLD[HOLD - refused]
    GATE -->|yes| SIGN[HMAC with TEST key - labelled]
    SIGN --> VER[Verify]
```

### Storage — Q6G + cache

```mermaid
flowchart LR
    PUT[put blob] --> Q6G[Q6G 1TB volume sim - manifest only]
    Q6G --> ACC[used / free accounting]
    GET[get key] --> LRU[LRU cache] -->|miss| MISS[miss counted]
    LRU -->|hit| HIT[hit + move to front]
```

---

## 😎 10 Reasons It's Cool

1. 🧩 The whole swarm — planner, 7 agents, mesh, security, storage — lives in **one file** you can read end to end.
2. 🎲 **Bit-for-bit deterministic**: same input, same output, every run. Demos and tests never flake.
3. 🌗 A **dual-mesh toggle** (clearnet / darkweb) that changes routing labels and nothing else — the concept, safely.
4. 🛡️ A **blast shield** that shows, in numbers, how bulkheads shrink a fault's reach.
5. 🍯 A **honeypot decoy** that answers probes with fake banners and logs every interaction.
6. 🔐 An **airgap signer flow** with a physical-presence gate — the right shape for real key custody.
7. 📦 A simulated **1TB Q6G volume** with honest used/free accounting and overflow refusal.
8. 🤖 A **fuzzing auditor agent** whose cases are seeded, so a "crash" would reproduce exactly.
9. 🚦 A **token-bucket rate limiter** with no wall clock — tick-based, so tests are exact.
10. 🧪 A built-in `checks` battery that proves every module does what the README claims.

## 🧯 10 Problems → 10 Solutions

| # | Problem | Solution in TECH-CORD |
|---|---------|------------------------|
| 1 | Agent demos depend on live APIs and break offline | Everything is simulated in-process; the demo runs anywhere Python runs |
| 2 | "Autonomous" tools send real messages by accident | Comms write to an **outbox**; `sent` is always `False` |
| 3 | Darkweb tooling is dangerous to even experiment with | Mesh routing is labelled `.sim` hops — the toggle teaches the shape with zero real access |
| 4 | One fault cascades across every service | Blast shield + bulkheads compute and shrink the blast radius |
| 5 | Deploys happen without a human in the loop | Deployer stages, then stops at a **HOLD gate** — `executed` is always `False` |
| 6 | Signing keys end up on networked machines | Airgap signer flow requires operator presence and uses a labelled test key |
| 7 | Fuzz results can't be reproduced | Seeded pseudo-fuzz: case *N* is identical on every machine |
| 8 | Rate limits are timing-flaky in tests | Tick-based token bucket — no wall clock involved |
| 9 | Plans arrive as unordered task soup | DAG planner with dependency-checked topological order |
| 10 | Storage demos quietly eat real disk | Q6G keeps a manifest only — metadata, never bytes |

---

## ⚙️ Install

```bash
# 1. Clone (once published)
git clone https://github.com/kimanicollier44-cmyk/TECH-CORD.git
cd TECH-CORD

# 2. Run the demo — no installs needed, stdlib only
python main.py demo

# 3. Run the self-check battery
python main.py checks

# 4. Run the tests (bare pytest — root conftest.py handles the path)
pip install pytest
pytest -q

# 5. Or run it in Docker
docker build -t tech-cord .
docker run --rm tech-cord
docker run --rm tech-cord checks
```

### CLI modes

```bash
python main.py plan "ship the demo"     # goal -> task DAG (JSON)
python main.py mesh clearnet            # simulated clearnet route
python main.py mesh darkweb             # simulated .onion route
python main.py agents "demo goal"       # full swarm pass
python main.py honeypot 22              # decoy probe record
python main.py storage                  # Q6G volume status
python main.py sign "payload"           # HOLD — refused without operator
python main.py sign "payload" --operator-present   # simulated signature
```

## 📋 Requirements

| Requirement | Version | Notes |
|-------------|---------|-------|
| Python | 3.10+ (3.12 in Docker) | Standard library only |
| Dependencies | **none** | `requirements.txt` is a comment |
| pytest | any recent | Only for running the test suite |
| Network | **none** | The program never opens a socket |
| Disk | a few KB | Q6G "1TB" is a manifest, not real storage |

## 🌲 File Tree

```
TECH-CORD/
├── main.py              # the whole swarm (core, planner, memory, agents,
│                        #  comms, security, wireless, services, netlab,
│                        #  hardware, storage, checks, demo, CLI)
├── tests/
│   └── test_main.py     # pytest suite covering every module
├── conftest.py          # puts repo root on sys.path for bare pytest
├── Dockerfile           # python:3.12-slim, runs the demo
├── .dockerignore
├── requirements.txt     # comment only — zero dependencies
├── README.md            # this file
├── ABOUT.txt            # GitHub About text (exactly 350 characters)
├── .gitignore
└── assets/
    └── cover.png        # cover image (uploaded by the operator)
```

## 🚧 HOLD Gates

| Gate | Where | What it blocks | How it opens (in a real build) |
|------|-------|----------------|--------------------------------|
| Deploy gate | `agents.deployer` | Any real deployment | Human operator approval, outside this program |
| Darkweb relay gate | `comms.darkweb_relay` | Recording a relay message on the clearnet mesh | Mesh toggle set to `DARKWEB` — and even then it is a simulation |
| Airgap sign gate | `hardware.airgap_signer` | Producing a signature | Operator physically present (flag here, button on real hardware) |
| Send gate | `comms` (all channels) | Transmitting any message | Never opens in this build — outbox only |
| Sandbox gate | `services.sandbox-api` | Non-whitelisted operations | Never — whitelist is fixed: `add`, `mul`, `sha`, `len` |

## 📌 Honest Status

- ✅ Built and verified locally: bare `pytest`, `python main.py checks`, and `python main.py demo` all pass; the demo output is byte-identical across runs.
- 🧪 **Everything is a simulation.** No sockets, no Tor, no I2P, no bot tokens, no real signing key, no real disk volume. Labels (`SIMULATION`, `.sim` hosts, `sent: False`) are there so nobody can mistake a record for a real action.
- 🚫 Not a tool for reaching the real dark web, sending real messages, or deploying real infrastructure — those stay behind the HOLD gates above, by design.
- 🖼️ `assets/cover.png` is uploaded by the operator; the README points at it from the top.

## 🧒 In Simple Words

Think of TECH-CORD like a toy control room for a robot team. You give the team a job.
One robot makes a plan. One looks around. One builds. One pokes the work to test it.
One writes the report. The team can *pretend* to talk on Discord, Telegram and the
hidden web — but the messages only go into a notebook, never out for real. If a robot
wants to do something real, like ship the work or sign a paper, it must stop and wait
for a person to say yes. It is a safe way to learn how the real thing would work.
