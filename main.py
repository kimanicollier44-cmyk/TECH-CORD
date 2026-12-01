#!/usr/bin/env python3
"""TECH-CORD // A-C-D-MATRIX-FORCE

Universal Autonomous Web3 Swarm — Dual-Mesh (Clearnet / Dark Web toggle).

ONE file, pure Python standard library, zero dependencies, fully
deterministic (seeded). NO real network calls, NO real message sending,
NO real darkweb access. Every route, mesh hop, bot message, decoy and
signature in this program is a labelled SIMULATION recorded in an
outbox / ledger. Anything that would be a real-world action in a
production build sits behind a HOLD gate and refuses to run here.

Modules
-------
core        Matrix state machine orchestrator
planner     DAG task + PRD decomposer
memory      Cross-repo vector / AST index simulation
agents      scout, builder, tester (fuzzing auditor), deployer,
            reporter, footprint_mask, netlab_bridge
comms       discord_bot, telegram_bot, whatsapp_bridge,
            darkweb_relay (Tor .onion + I2P) — outbox records only
security    blast_shield (blast-radius containment),
            rate_limit_mask (token-bucket limiter)
wireless    cellular_gateway (LTE-6G failover simulation)
services    sandbox-api executor, honeypotx decoy
netlab      network simulator
hardware    hdd_mount, airgap_signer (HOLD gated)
storage     q6g_mount (1TB volume simulation), cache_manager (LRU)

CLI modes: demo, checks, plan, mesh, agents, honeypot, storage, sign
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import random
import sys
from collections import OrderedDict

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

PROJECT = "TECH-CORD"
CODENAME = "A-C-D-MATRIX-FORCE"
VERSION = "1.0.0"
DEFAULT_SEED = 187

HOLD = "HOLD"          # a real-world action that this build refuses to run
SIM = "SIMULATION"     # a labelled simulation record


def _digest(*parts: str) -> str:
    """Deterministic SHA-256 hex digest of the given parts."""
    h = hashlib.sha256()
    for part in parts:
        h.update(str(part).encode("utf-8"))
        h.update(b"|")
    return h.hexdigest()


def _rng(seed: int, label: str) -> random.Random:
    """A seeded RNG that is stable for a given (seed, label) pair."""
    return random.Random(_digest(str(seed), label))


# --------------------------------------------------------------------------
# CORE — Matrix state machine orchestrator
# --------------------------------------------------------------------------

class MatrixStateMachine:
    """The core orchestrator. A small, strict state machine.

    States: IDLE -> PLANNING -> EXECUTING -> VERIFYING -> REPORTING -> IDLE
    Any state can fall into HOLD (a gate refused) or FAULT (an error);
    HOLD and FAULT both return to IDLE only through an explicit reset.
    """

    STATES = ("IDLE", "PLANNING", "EXECUTING", "VERIFYING",
              "REPORTING", "HOLD", "FAULT")

    TRANSITIONS = {
        "IDLE": {"PLANNING", "HOLD"},
        "PLANNING": {"EXECUTING", "HOLD", "FAULT"},
        "EXECUTING": {"VERIFYING", "HOLD", "FAULT"},
        "VERIFYING": {"REPORTING", "FAULT"},
        "REPORTING": {"IDLE", "FAULT"},
        "HOLD": {"IDLE"},
        "FAULT": {"IDLE"},
    }

    def __init__(self) -> None:
        self.state = "IDLE"
        self.history: list[str] = ["IDLE"]

    def move(self, target: str) -> bool:
        """Move to `target` if the transition is legal. Returns success."""
        if target in self.TRANSITIONS.get(self.state, set()):
            self.state = target
            self.history.append(target)
            return True
        return False

    def reset(self) -> bool:
        return self.move("IDLE")

    def run_cycle(self) -> list[str]:
        """Run one clean orchestration cycle and return the path taken."""
        path = [self.state]
        for step in ("PLANNING", "EXECUTING", "VERIFYING", "REPORTING", "IDLE"):
            if self.move(step):
                path.append(step)
        return path


# --------------------------------------------------------------------------
# PLANNER — DAG task + PRD decomposer
# --------------------------------------------------------------------------

class Task:
    """One node in a plan DAG."""

    def __init__(self, task_id: str, title: str, kind: str,
                 depends_on: tuple[str, ...] = ()) -> None:
        self.task_id = task_id
        self.title = title
        self.kind = kind
        self.depends_on = tuple(depends_on)

    def to_dict(self) -> dict:
        return {
            "id": self.task_id,
            "title": self.title,
            "kind": self.kind,
            "depends_on": list(self.depends_on),
        }


class Planner:
    """Decomposes a goal (a mini-PRD) into a deterministic task DAG.

    The decomposer is rule-based and seeded: the same goal text always
    produces the same DAG. Stages: intake -> design -> build -> test ->
    deploy -> report, with a security review fanning in before deploy.
    """

    STAGES = (
        ("intake", "Parse PRD and pin requirements"),
        ("design", "Design components and interfaces"),
        ("build", "Build the components"),
        ("test", "Test and fuzz the build"),
        ("security", "Security review and blast-radius check"),
        ("deploy", "Stage the deployment (HOLD gated)"),
        ("report", "Write the delivery report"),
    )

    def __init__(self, seed: int = DEFAULT_SEED) -> None:
        self.seed = seed

    def decompose(self, goal: str) -> list[Task]:
        goal = (goal or "untitled goal").strip()
        tasks: list[Task] = []
        prev: str | None = None
        for idx, (kind, title) in enumerate(self.STAGES):
            tid = f"T{idx + 1:02d}-{kind}"
            deps: tuple[str, ...] = ()
            if prev is not None:
                deps = (prev,)
            if kind == "deploy" and tasks:
                # deploy also waits on the security review
                sec = [t.task_id for t in tasks if t.kind == "security"]
                deps = tuple(sorted(set(deps) | set(sec)))
            tasks.append(Task(tid, f"{title} — {goal}", kind, deps))
            prev = tid
        return tasks

    @staticmethod
    def topo_sort(tasks: list[Task]) -> list[Task]:
        """Kahn topological sort; deterministic (ties broken by id)."""
        by_id = {t.task_id: t for t in tasks}
        indegree = {t.task_id: len(t.depends_on) for t in tasks}
        ready = sorted(tid for tid, d in indegree.items() if d == 0)
        ordered: list[Task] = []
        while ready:
            tid = ready.pop(0)
            ordered.append(by_id[tid])
            for other in tasks:
                if tid in other.depends_on:
                    indegree[other.task_id] -= 1
                    if indegree[other.task_id] == 0:
                        ready.append(other.task_id)
                        ready.sort()
        if len(ordered) != len(tasks):
            raise ValueError("plan DAG has a cycle")
        return ordered

    def plan(self, goal: str) -> dict:
        tasks = self.topo_sort(self.decompose(goal))
        return {
            "goal": goal,
            "task_count": len(tasks),
            "order": [t.task_id for t in tasks],
            "tasks": [t.to_dict() for t in tasks],
            "plan_id": _digest("plan", goal, str(self.seed))[:16],
        }


# --------------------------------------------------------------------------
# MEMORY — cross-repo vector / AST index simulation
# --------------------------------------------------------------------------

class MemoryIndex:
    """A simulated cross-repo index.

    Each "document" (a repo file sketch) is turned into a hashed token
    vector — a stand-in for a real embedding — and a tiny AST sketch
    (counts of def/class/import lines). Similarity is cosine over the
    hashed vectors. Fully deterministic, no external model.
    """

    DIM = 64

    def __init__(self) -> None:
        self.docs: dict[str, dict] = {}

    def _embed(self, text: str) -> list[float]:
        vec = [0.0] * self.DIM
        for token in text.lower().split():
            slot = int(_digest("tok", token)[:8], 16) % self.DIM
            vec[slot] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    @staticmethod
    def _ast_sketch(text: str) -> dict:
        return {
            "defs": text.count("def "),
            "classes": text.count("class "),
            "imports": text.count("import "),
            "lines": text.count("\n") + 1,
        }

    def add(self, doc_id: str, text: str) -> dict:
        record = {
            "id": doc_id,
            "vector": self._embed(text),
            "ast": self._ast_sketch(text),
            "sha": _digest("doc", doc_id, text)[:16],
        }
        self.docs[doc_id] = record
        return {"id": doc_id, "sha": record["sha"], "ast": record["ast"]}

    @staticmethod
    def _cosine(a: list[float], b: list[float]) -> float:
        return sum(x * y for x, y in zip(a, b))

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        qv = self._embed(query)
        scored = [
            {"id": doc_id, "score": round(self._cosine(qv, rec["vector"]), 6)}
            for doc_id, rec in self.docs.items()
        ]
        scored.sort(key=lambda r: (-r["score"], r["id"]))
        return scored[:top_k]

    def __len__(self) -> int:
        return len(self.docs)


# --------------------------------------------------------------------------
# AGENTS — scout, builder, tester, deployer, reporter, footprint_mask,
#          netlab_bridge
# --------------------------------------------------------------------------

class AgentSwarm:
    """The seven swarm agents. Every agent returns a deterministic
    record; none of them touches the real world. The deployer's real
    step is HOLD gated — it stages a plan and stops.
    """

    AGENTS = ("scout", "builder", "tester", "deployer", "reporter",
              "footprint_mask", "netlab_bridge")

    def __init__(self, seed: int = DEFAULT_SEED) -> None:
        self.seed = seed

    def scout(self, target: str) -> dict:
        """Survey a (simulated) target surface and list findings."""
        rng = _rng(self.seed, f"scout:{target}")
        surfaces = ["api", "docs", "config", "tests", "ci", "deps"]
        picked = sorted(rng.sample(surfaces, k=3))
        return {
            "agent": "scout", "mode": SIM, "target": target,
            "surfaces": picked,
            "fingerprint": _digest("scout", target)[:12],
        }

    def builder(self, plan: dict) -> dict:
        """'Build' each planned task — records artefacts, writes nothing."""
        artefacts = [
            {"task": t["id"], "artefact": f"artefact-{t['id'].lower()}.sim",
             "sha": _digest("build", t["id"], t["title"])[:12]}
            for t in plan["tasks"]
        ]
        return {"agent": "builder", "mode": SIM,
                "artefacts": artefacts, "count": len(artefacts)}

    def tester(self, artefacts: list[dict], fuzz_cases: int = 16) -> dict:
        """Fuzzing auditor: deterministic pseudo-fuzz over artefacts."""
        rng = _rng(self.seed, "tester")
        cases = []
        for i in range(fuzz_cases):
            payload = rng.randbytes(8).hex() if hasattr(rng, "randbytes") \
                else _digest("fuzz", str(i))[:16]
            cases.append({
                "case": i,
                "payload": payload,
                "verdict": "rejected" if i % 5 else "accepted-logged",
            })
        return {
            "agent": "tester", "mode": SIM,
            "artefacts_seen": len(artefacts),
            "fuzz_cases": cases,
            "crashes": 0,
            "verdict": "PASS" if artefacts else "NOTHING-TO-TEST",
        }

    def deployer(self, plan: dict) -> dict:
        """Stage a deployment plan, then STOP at the HOLD gate."""
        return {
            "agent": "deployer", "mode": HOLD,
            "staged_tasks": [t["id"] for t in plan["tasks"]],
            "gate": "real deploy is HOLD — operator approval required",
            "executed": False,
        }

    def reporter(self, records: list[dict]) -> dict:
        """Summarise a run into a deterministic report record."""
        body = json.dumps(records, sort_keys=True)
        return {
            "agent": "reporter", "mode": SIM,
            "records": len(records),
            "report_id": _digest("report", body)[:16],
            "digest": _digest(body),
        }

    def footprint_mask(self, identity: str) -> dict:
        """Produce a rotating pseudonymous handle (simulation only)."""
        return {
            "agent": "footprint_mask", "mode": SIM,
            "handle": "op-" + _digest("mask", identity, str(self.seed))[:10],
            "note": "pseudonym rotation is simulated; no traffic is sent",
        }

    def netlab_bridge(self, scenario: str) -> dict:
        """Hand a scenario to the netlab simulator (see NetLab)."""
        lab = NetLab(self.seed)
        return {"agent": "netlab_bridge", "mode": SIM,
                "result": lab.run(scenario)}

    def run_all(self, goal: str) -> dict:
        """Full swarm pass over one goal, orchestrated in plan order."""
        planner = Planner(self.seed)
        plan = planner.plan(goal)
        scout = self.scout(goal)
        built = self.builder(plan)
        tested = self.tester(built["artefacts"])
        deployed = self.deployer(plan)
        masked = self.footprint_mask(goal)
        bridge = self.netlab_bridge(goal)
        report = self.reporter([scout, built, tested, deployed])
        return {
            "goal": goal, "plan": plan, "scout": scout, "builder": built,
            "tester": tested, "deployer": deployed,
            "footprint_mask": masked, "netlab_bridge": bridge,
            "report": report,
        }


# --------------------------------------------------------------------------
# COMMS — discord / telegram / whatsapp bots + darkweb relay.
# Everything lands in an OUTBOX. Nothing is ever transmitted.
# --------------------------------------------------------------------------

class Outbox:
    """Append-only record of messages that WOULD be sent."""

    def __init__(self) -> None:
        self.records: list[dict] = []

    def add(self, channel: str, destination: str, body: str) -> dict:
        record = {
            "channel": channel, "destination": destination, "body": body,
            "mode": SIM, "sent": False,
            "receipt": _digest("outbox", channel, destination, body,
                               str(len(self.records)))[:16],
        }
        self.records.append(record)
        return record

    def __len__(self) -> int:
        return len(self.records)


class CommsHub:
    """Bot bridges + the dual-mesh relay.

    Mesh modes: CLEARNET (simulated public routing) and DARKWEB
    (simulated Tor .onion / I2P routing). The toggle only changes the
    labels on the simulated hops — no real Tor, no real I2P, no real
    network of any kind.
    """

    CHANNELS = ("discord_bot", "telegram_bot", "whatsapp_bridge")

    def __init__(self, seed: int = DEFAULT_SEED) -> None:
        self.seed = seed
        self.outbox = Outbox()
        self.mesh = "CLEARNET"

    def set_mesh(self, mesh: str) -> str:
        mesh = mesh.upper()
        if mesh not in ("CLEARNET", "DARKWEB"):
            raise ValueError(f"unknown mesh: {mesh}")
        self.mesh = mesh
        return self.mesh

    def route(self, hops: int = 3) -> dict:
        """Describe the simulated route for the current mesh."""
        rng = _rng(self.seed, f"route:{self.mesh}")
        if self.mesh == "CLEARNET":
            nodes = [f"relay-{rng.randint(10, 99)}.clearnet.sim"
                     for _ in range(hops)]
            scheme = "https-sim"
        else:
            nodes = [
                _digest("onion", str(i), str(self.seed))[:16] + ".onion.sim"
                for i in range(hops)
            ]
            scheme = "tor/i2p-sim"
        return {"mesh": self.mesh, "scheme": scheme, "hops": nodes,
                "mode": SIM, "real_network": False}

    def send(self, channel: str, destination: str, body: str) -> dict:
        if channel not in self.CHANNELS and channel != "darkweb_relay":
            raise ValueError(f"unknown channel: {channel}")
        if channel == "darkweb_relay" and self.mesh != "DARKWEB":
            return {"channel": channel, "mode": HOLD,
                    "reason": "darkweb_relay requires the DARKWEB mesh "
                              "toggle; nothing was recorded"}
        record = self.outbox.add(channel, destination, body)
        record["route"] = self.route()
        return record


# --------------------------------------------------------------------------
# SECURITY — blast_shield + rate_limit_mask
# --------------------------------------------------------------------------

class BlastShield:
    """Blast-radius containment simulation.

    Given a service graph, compute which services a fault in one node
    could reach, then show the contained set once bulkheads (per-lane
    isolation) are applied.
    """

    def __init__(self, graph: dict[str, list[str]],
                 bulkheads: set[str] | None = None) -> None:
        self.graph = graph
        self.bulkheads = bulkheads or set()

    def blast_radius(self, origin: str, contained: bool = False) -> list[str]:
        seen: set[str] = set()
        stack = [origin]
        while stack:
            node = stack.pop()
            if node in seen:
                continue
            seen.add(node)
            if contained and node in self.bulkheads and node != origin:
                continue  # bulkhead stops the spread here
            stack.extend(self.graph.get(node, []))
        return sorted(seen)

    def assess(self, origin: str) -> dict:
        raw = self.blast_radius(origin, contained=False)
        held = self.blast_radius(origin, contained=True)
        return {
            "origin": origin, "mode": SIM,
            "uncontained": raw, "contained": held,
            "stopped": sorted(set(raw) - set(held)),
            "verdict": "CONTAINED" if len(held) < len(raw) else "FULL-REACH",
        }


class RateLimitMask:
    """Deterministic token-bucket limiter (no wall clock — tick based)."""

    def __init__(self, capacity: int = 10, refill_per_tick: int = 2) -> None:
        self.capacity = capacity
        self.refill = refill_per_tick
        self.tokens = capacity
        self.allowed = 0
        self.denied = 0

    def tick(self) -> int:
        self.tokens = min(self.capacity, self.tokens + self.refill)
        return self.tokens

    def allow(self) -> bool:
        if self.tokens > 0:
            self.tokens -= 1
            self.allowed += 1
            return True
        self.denied += 1
        return False

    def stats(self) -> dict:
        return {"capacity": self.capacity, "tokens": self.tokens,
                "allowed": self.allowed, "denied": self.denied}


# --------------------------------------------------------------------------
# WIRELESS — cellular gateway (LTE-6G failover simulation)
# --------------------------------------------------------------------------

class CellularGateway:
    """Simulated dual-uplink gateway: primary fibre, LTE-6G failover."""

    LINKS = ("fibre", "lte-6g")

    def __init__(self, seed: int = DEFAULT_SEED) -> None:
        self.seed = seed
        self.active = "fibre"
        self.failovers = 0

    def probe(self, link: str) -> dict:
        rng = _rng(self.seed, f"probe:{link}")
        return {"link": link, "mode": SIM,
                "rtt_ms": rng.randint(4, 60) if link == "fibre"
                else rng.randint(18, 90),
                "loss_pct": round(rng.uniform(0.0, 1.5), 2)}

    def failover(self) -> dict:
        """Switch the active link; returns the switch record."""
        before = self.active
        self.active = "lte-6g" if self.active == "fibre" else "fibre"
        self.failovers += 1
        return {"from": before, "to": self.active,
                "failovers": self.failovers, "mode": SIM,
                "real_network": False}


# --------------------------------------------------------------------------
# SERVICES — sandbox-api executor + honeypotx decoy
# --------------------------------------------------------------------------

class SandboxExecutor:
    """A tiny whitelisted 'sandbox-api': evaluates named toy operations
    on integers. Unknown operations are refused. Nothing is executed
    outside this process.
    """

    OPS = ("add", "mul", "sha", "len")

    def execute(self, op: str, args: list) -> dict:
        if op not in self.OPS:
            return {"op": op, "mode": SIM, "ok": False,
                    "error": "operation not whitelisted"}
        if op == "add":
            result = sum(int(a) for a in args)
        elif op == "mul":
            result = 1
            for a in args:
                result *= int(a)
        elif op == "sha":
            result = _digest("sandbox", *[str(a) for a in args])[:16]
        else:  # len
            result = len(args)
        return {"op": op, "mode": SIM, "ok": True, "result": result}


class HoneypotX:
    """Decoy service simulation. Attacker probes are logged as records;
    every response is a fake banner from a fixed table. No real socket
    is ever opened.
    """

    BANNERS = {
        22: "SSH-2.0-OpenSSH_8.9-sim",
        80: "HTTP/1.1 200 OK (decoy)",
        443: "HTTP/2 200 (decoy)",
        3306: "mysql-decoy 8.0-sim",
    }

    def __init__(self) -> None:
        self.log: list[dict] = []

    def probe(self, port: int, payload: str = "") -> dict:
        banner = self.BANNERS.get(port, "unknown-service (decoy)")
        record = {
            "port": port, "banner": banner, "mode": SIM,
            "decoy": True, "real_service": False,
            "interaction": _digest("honeypot", str(port), payload)[:12],
        }
        self.log.append(record)
        return record

    def summary(self) -> dict:
        return {"probes": len(self.log),
                "ports": sorted({r["port"] for r in self.log}),
                "mode": SIM}


# --------------------------------------------------------------------------
# NETLAB — network simulator
# --------------------------------------------------------------------------

class NetLab:
    """Deterministic packet-path simulator: per-hop latency and loss."""

    def __init__(self, seed: int = DEFAULT_SEED) -> None:
        self.seed = seed

    def run(self, scenario: str, hops: int = 4) -> dict:
        rng = _rng(self.seed, f"netlab:{scenario}")
        path = []
        total_rtt = 0
        for i in range(hops):
            rtt = rng.randint(2, 80)
            total_rtt += rtt
            path.append({"hop": i + 1, "node": f"node-{i + 1}.netlab.sim",
                         "rtt_ms": rtt,
                         "loss_pct": round(rng.uniform(0.0, 2.0), 2)})
        return {"scenario": scenario, "mode": SIM, "path": path,
                "total_rtt_ms": total_rtt, "real_network": False}


# --------------------------------------------------------------------------
# HARDWARE — hdd_mount + airgap_signer (signing is HOLD gated)
# --------------------------------------------------------------------------

class HddMount:
    """Simulated external HDD mount table."""

    def __init__(self) -> None:
        self.mounts: dict[str, dict] = {}

    def mount(self, device: str, mountpoint: str, size_gb: int) -> dict:
        record = {"device": device, "mountpoint": mountpoint,
                  "size_gb": size_gb, "mode": SIM, "mounted": True,
                  "fs_uuid": _digest("hdd", device, mountpoint)[:12]}
        self.mounts[mountpoint] = record
        return record

    def unmount(self, mountpoint: str) -> bool:
        return self.mounts.pop(mountpoint, None) is not None


class AirgapSigner:
    """Air-gapped signing simulation.

    A real airgap signer never touches this machine's network and its
    key never leaves the device. Here the 'key' is a labelled test
    string and the signature is an HMAC — a stand-in that proves the
    flow, not a real signature. Producing a signature for release is
    HOLD gated: `sign` refuses unless the caller passes the explicit
    `operator_present` flag, mirroring a human pressing the device
    button.
    """

    TEST_KEY = "tech-cord-airgap-TEST-key-not-a-real-key"

    def __init__(self, key: str = TEST_KEY) -> None:
        self.key = key

    def fingerprint(self) -> str:
        return _digest("airgap-fp", self.key)[:16]

    def sign(self, payload: str, operator_present: bool = False) -> dict:
        if not operator_present:
            return {"mode": HOLD, "signed": False,
                    "reason": "airgap signer requires the operator to be "
                              "physically present (HOLD gate)"}
        sig = hmac.new(self.key.encode(), payload.encode(),
                       hashlib.sha256).hexdigest()
        return {"mode": SIM, "signed": True, "payload_sha":
                _digest(payload)[:16], "signature": sig,
                "fingerprint": self.fingerprint(),
                "warning": "test key only — not a real signature"}

    def verify(self, payload: str, signature: str) -> bool:
        expected = hmac.new(self.key.encode(), payload.encode(),
                            hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)


# --------------------------------------------------------------------------
# STORAGE — q6g_mount (1TB volume simulation) + cache_manager (LRU)
# --------------------------------------------------------------------------

class Q6GMount:
    """Simulated 1TB Q6G volume: a manifest of named blobs with sizes.
    Stores metadata only — no real disk is consumed.
    """

    CAPACITY_GB = 1024

    def __init__(self) -> None:
        self.blobs: dict[str, dict] = {}

    def put(self, name: str, size_gb: int) -> dict:
        if self.used_gb() + size_gb > self.CAPACITY_GB:
            return {"name": name, "ok": False, "mode": SIM,
                    "error": "volume full (simulated)"}
        record = {"name": name, "size_gb": size_gb,
                  "sha": _digest("q6g", name, str(size_gb))[:16]}
        self.blobs[name] = record
        return {"name": name, "ok": True, "mode": SIM, **record}

    def used_gb(self) -> int:
        return sum(b["size_gb"] for b in self.blobs.values())

    def status(self) -> dict:
        return {"capacity_gb": self.CAPACITY_GB, "used_gb": self.used_gb(),
                "free_gb": self.CAPACITY_GB - self.used_gb(),
                "blobs": len(self.blobs), "mode": SIM}


class CacheManager:
    """Bounded LRU cache."""

    def __init__(self, capacity: int = 4) -> None:
        self.capacity = capacity
        self.store: OrderedDict[str, str] = OrderedDict()
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> str | None:
        if key in self.store:
            self.hits += 1
            self.store.move_to_end(key)
            return self.store[key]
        self.misses += 1
        return None

    def put(self, key: str, value: str) -> None:
        self.store[key] = value
        self.store.move_to_end(key)
        while len(self.store) > self.capacity:
            self.store.popitem(last=False)

    def stats(self) -> dict:
        return {"size": len(self.store), "capacity": self.capacity,
                "hits": self.hits, "misses": self.misses}


# --------------------------------------------------------------------------
# Default demo service graph for the blast shield
# --------------------------------------------------------------------------

DEMO_GRAPH = {
    "api": ["planner", "memory", "sandbox"],
    "planner": ["agents"],
    "memory": ["q6g"],
    "agents": ["comms", "deployer"],
    "sandbox": ["q6g"],
    "comms": [],
    "deployer": [],
    "q6g": [],
}
DEMO_BULKHEADS = {"agents", "sandbox"}


# --------------------------------------------------------------------------
# CHECKS — internal self-check battery
# --------------------------------------------------------------------------

def run_checks() -> list[tuple[str, bool]]:
    """Run the full self-check battery. Returns (name, passed) pairs."""
    results: list[tuple[str, bool]] = []

    def check(name: str, fn) -> None:
        try:
            results.append((name, bool(fn())))
        except Exception:
            results.append((name, False))

    # core
    sm = MatrixStateMachine()
    check("core: full cycle returns to IDLE",
          lambda: sm.run_cycle()[-1] == "IDLE" and sm.state == "IDLE")
    check("core: illegal transition refused",
          lambda: MatrixStateMachine().move("EXECUTING") is False)

    # planner
    planner = Planner()
    plan = planner.plan("ship the demo")
    check("planner: 7 tasks in DAG", lambda: plan["task_count"] == 7)
    check("planner: topo order respects dependencies",
          lambda: _topo_valid(plan))
    check("planner: deterministic plan id",
          lambda: Planner().plan("ship the demo")["plan_id"]
          == plan["plan_id"])

    # memory
    mem = MemoryIndex()
    mem.add("repo-a", "def parse import os class Node")
    mem.add("repo-b", "def render import sys class View")
    check("memory: indexes 2 docs", lambda: len(mem) == 2)
    check("memory: search returns ranked hits",
          lambda: mem.search("def parse")[0]["id"] == "repo-a")

    # agents
    swarm = AgentSwarm()
    run = swarm.run_all("demo goal")
    check("agents: tester reports no crashes",
          lambda: run["tester"]["crashes"] == 0)
    check("agents: deployer stops at HOLD",
          lambda: run["deployer"]["mode"] == HOLD
          and run["deployer"]["executed"] is False)

    # comms
    hub = CommsHub()
    rec = hub.send("discord_bot", "#ops", "hello (sim)")
    check("comms: message lands in outbox unsent",
          lambda: rec["sent"] is False and len(hub.outbox) == 1)
    check("comms: darkweb relay HOLD on clearnet",
          lambda: hub.send("darkweb_relay", "x.onion.sim", "hi")["mode"]
          == HOLD)
    hub.set_mesh("DARKWEB")
    check("comms: darkweb route is labelled simulation",
          lambda: hub.route()["real_network"] is False
          and hub.route()["scheme"] == "tor/i2p-sim")

    # security
    shield = BlastShield(DEMO_GRAPH, DEMO_BULKHEADS)
    check("security: bulkheads shrink the blast radius",
          lambda: len(shield.assess("api")["contained"])
          < len(shield.assess("api")["uncontained"]))
    limiter = RateLimitMask(capacity=3, refill_per_tick=1)
    seq = [limiter.allow() for _ in range(5)]
    check("security: rate limiter denies past capacity",
          lambda: seq == [True, True, True, False, False])

    # wireless
    gw = CellularGateway()
    check("wireless: failover switches to LTE-6G",
          lambda: gw.failover()["to"] == "lte-6g")

    # services
    sandbox = SandboxExecutor()
    check("services: sandbox runs whitelisted op",
          lambda: sandbox.execute("add", [2, 3])["result"] == 5)
    check("services: sandbox refuses unknown op",
          lambda: sandbox.execute("shell", ["rm"])["ok"] is False)
    honey = HoneypotX()
    honey.probe(22, "SSH-2.0-probe")
    check("services: honeypot logs decoy probe",
          lambda: honey.summary()["probes"] == 1
          and honey.log[0]["real_service"] is False)

    # netlab
    lab = NetLab()
    check("netlab: simulated path has no real network",
          lambda: lab.run("demo")["real_network"] is False)

    # hardware
    signer = AirgapSigner()
    check("hardware: signer HOLD without operator",
          lambda: signer.sign("payload")["signed"] is False)
    signed = signer.sign("payload", operator_present=True)
    check("hardware: operator-present signature verifies",
          lambda: signed["signed"]
          and signer.verify("payload", signed["signature"]))
    hdd = HddMount()
    hdd.mount("/dev/sim0", "/mnt/hdd", 500)
    check("hardware: hdd mount + unmount",
          lambda: hdd.unmount("/mnt/hdd") is True)

    # storage
    q6g = Q6GMount()
    q6g.put("snapshot-a", 100)
    check("storage: q6g accounting",
          lambda: q6g.status()["free_gb"] == 924)
    check("storage: q6g refuses overflow",
          lambda: q6g.put("huge", 5000)["ok"] is False)
    cache = CacheManager(capacity=2)
    cache.put("a", "1")
    cache.put("b", "2")
    cache.put("c", "3")
    check("storage: LRU evicts oldest",
          lambda: cache.get("a") is None and cache.get("c") == "3")

    return results


def _topo_valid(plan: dict) -> bool:
    position = {tid: i for i, tid in enumerate(plan["order"])}
    return all(position[dep] < position[t["id"]]
               for t in plan["tasks"] for dep in t["depends_on"])


# --------------------------------------------------------------------------
# DEMO
# --------------------------------------------------------------------------

def run_demo() -> dict:
    """One deterministic end-to-end simulated run."""
    sm = MatrixStateMachine()
    cycle = sm.run_cycle()
    swarm = AgentSwarm()
    run = swarm.run_all("launch the TECH-CORD demo swarm")
    hub = CommsHub()
    hub.send("telegram_bot", "@ops", "swarm cycle complete (sim)")
    hub.set_mesh("DARKWEB")
    relay = hub.send("darkweb_relay", "relay.onion.sim", "status (sim)")
    shield = BlastShield(DEMO_GRAPH, DEMO_BULKHEADS).assess("api")
    gw = CellularGateway()
    failover = gw.failover()
    q6g = Q6GMount()
    q6g.put("demo-snapshot", 42)
    return {
        "project": PROJECT, "codename": CODENAME, "version": VERSION,
        "mode": SIM,
        "matrix_cycle": cycle,
        "plan_id": run["plan"]["plan_id"],
        "tasks": run["plan"]["order"],
        "tester_verdict": run["tester"]["verdict"],
        "deployer_gate": run["deployer"]["gate"],
        "outbox_records": len(hub.outbox),
        "darkweb_route_scheme": relay["route"]["scheme"],
        "blast_shield": shield["verdict"],
        "failover": failover,
        "q6g": q6g.status(),
        "report_id": run["report"]["report_id"],
    }


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def _print(obj) -> None:
    print(json.dumps(obj, indent=2, sort_keys=True))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tech-cord",
        description="TECH-CORD // A-C-D-MATRIX-FORCE — simulated "
                    "autonomous Web3 swarm (no real network).")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("demo", help="run the end-to-end simulation")
    sub.add_parser("checks", help="run the self-check battery")

    p_plan = sub.add_parser("plan", help="decompose a goal into a DAG")
    p_plan.add_argument("goal")

    p_mesh = sub.add_parser("mesh", help="show a simulated mesh route")
    p_mesh.add_argument("mode", choices=["clearnet", "darkweb"])

    p_agents = sub.add_parser("agents", help="run the agent swarm")
    p_agents.add_argument("goal")

    p_honey = sub.add_parser("honeypot", help="probe the decoy service")
    p_honey.add_argument("port", type=int)

    p_storage = sub.add_parser("storage", help="show Q6G volume status")

    p_sign = sub.add_parser("sign", help="airgap sign (HOLD gated)")
    p_sign.add_argument("payload")
    p_sign.add_argument("--operator-present", action="store_true",
                        help="simulate the operator pressing the button")

    args = parser.parse_args(argv)

    if args.cmd in (None, "demo"):
        _print(run_demo())
        return 0

    if args.cmd == "checks":
        results = run_checks()
        for name, ok in results:
            print(f"[{'PASS' if ok else 'FAIL'}] {name}")
        passed = sum(1 for _, ok in results if ok)
        print(f"CHECKS {passed}/{len(results)}")
        return 0 if passed == len(results) else 1

    if args.cmd == "plan":
        _print(Planner().plan(args.goal))
        return 0

    if args.cmd == "mesh":
        hub = CommsHub()
        hub.set_mesh(args.mode)
        _print(hub.route())
        return 0

    if args.cmd == "agents":
        _print(AgentSwarm().run_all(args.goal))
        return 0

    if args.cmd == "honeypot":
        pot = HoneypotX()
        _print(pot.probe(args.port, "probe"))
        return 0

    if args.cmd == "storage":
        q6g = Q6GMount()
        q6g.put("seed-snapshot", 128)
        _print(q6g.status())
        return 0

    if args.cmd == "sign":
        _print(AirgapSigner().sign(args.payload,
                                   operator_present=args.operator_present))
        return 0

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
