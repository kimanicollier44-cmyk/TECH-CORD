"""Tests for TECH-CORD (pure stdlib simulation — no network anywhere)."""
import main as tc


# ---- core ---------------------------------------------------------------

def test_state_machine_full_cycle():
    sm = tc.MatrixStateMachine()
    path = sm.run_cycle()
    assert path[-1] == "IDLE"
    assert sm.state == "IDLE"


def test_state_machine_refuses_illegal_transition():
    sm = tc.MatrixStateMachine()
    assert sm.move("EXECUTING") is False
    assert sm.state == "IDLE"


def test_state_machine_hold_and_reset():
    sm = tc.MatrixStateMachine()
    assert sm.move("HOLD") is True
    assert sm.reset() is True
    assert sm.state == "IDLE"


# ---- planner --------------------------------------------------------------

def test_planner_seven_tasks_and_valid_topo():
    plan = tc.Planner().plan("ship the demo")
    assert plan["task_count"] == 7
    position = {tid: i for i, tid in enumerate(plan["order"])}
    for task in plan["tasks"]:
        for dep in task["depends_on"]:
            assert position[dep] < position[task["id"]]


def test_planner_deploy_waits_for_security():
    plan = tc.Planner().plan("anything")
    deploy = [t for t in plan["tasks"] if t["kind"] == "deploy"][0]
    kinds = {t["id"]: t["kind"] for t in plan["tasks"]}
    dep_kinds = {kinds[d] for d in deploy["depends_on"]}
    assert "security" in dep_kinds


def test_planner_deterministic():
    assert tc.Planner().plan("goal x") == tc.Planner().plan("goal x")


# ---- memory ---------------------------------------------------------------

def test_memory_search_ranks_relevant_doc_first():
    mem = tc.MemoryIndex()
    mem.add("parser-repo", "def parse import os class Node")
    mem.add("view-repo", "def render import sys class View")
    hits = mem.search("def parse")
    assert hits[0]["id"] == "parser-repo"
    assert len(mem) == 2


def test_memory_ast_sketch():
    mem = tc.MemoryIndex()
    rec = mem.add("r", "def a\ndef b\nclass C\nimport os")
    assert rec["ast"]["defs"] == 2
    assert rec["ast"]["classes"] == 1
    assert rec["ast"]["imports"] == 1


# ---- agents ---------------------------------------------------------------

def test_swarm_run_all():
    run = tc.AgentSwarm().run_all("demo goal")
    assert run["tester"]["crashes"] == 0
    assert run["tester"]["verdict"] == "PASS"
    assert run["builder"]["count"] == 7


def test_deployer_is_hold_gated():
    run = tc.AgentSwarm().run_all("demo goal")
    assert run["deployer"]["mode"] == tc.HOLD
    assert run["deployer"]["executed"] is False


def test_tester_deterministic():
    swarm = tc.AgentSwarm()
    built = swarm.builder(tc.Planner().plan("g"))
    assert swarm.tester(built["artefacts"]) == swarm.tester(built["artefacts"])


# ---- comms ----------------------------------------------------------------

def test_comms_outbox_never_sends():
    hub = tc.CommsHub()
    rec = hub.send("discord_bot", "#ops", "hello")
    assert rec["sent"] is False
    assert rec["mode"] == tc.SIM
    assert len(hub.outbox) == 1


def test_darkweb_relay_hold_on_clearnet():
    hub = tc.CommsHub()
    rec = hub.send("darkweb_relay", "x.onion.sim", "hi")
    assert rec["mode"] == tc.HOLD
    assert len(hub.outbox) == 0


def test_darkweb_route_is_simulation_only():
    hub = tc.CommsHub()
    hub.set_mesh("DARKWEB")
    route = hub.route()
    assert route["real_network"] is False
    assert route["scheme"] == "tor/i2p-sim"
    assert all(h.endswith(".onion.sim") for h in route["hops"])


def test_comms_rejects_unknown_channel():
    hub = tc.CommsHub()
    try:
        hub.send("smoke_signal", "hill", "hi")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown channel must raise")


# ---- security ---------------------------------------------------------------

def test_blast_shield_bulkheads_contain():
    shield = tc.BlastShield(tc.DEMO_GRAPH, tc.DEMO_BULKHEADS)
    result = shield.assess("api")
    assert len(result["contained"]) < len(result["uncontained"])
    assert result["verdict"] == "CONTAINED"
    assert result["stopped"]


def test_rate_limit_mask():
    limiter = tc.RateLimitMask(capacity=3, refill_per_tick=1)
    assert [limiter.allow() for _ in range(4)] == [True, True, True, False]
    limiter.tick()
    assert limiter.allow() is True
    stats = limiter.stats()
    assert stats["allowed"] == 4 and stats["denied"] == 1


# ---- wireless ---------------------------------------------------------------

def test_cellular_failover_round_trip():
    gw = tc.CellularGateway()
    assert gw.failover()["to"] == "lte-6g"
    assert gw.failover()["to"] == "fibre"
    assert gw.failovers == 2


# ---- services ---------------------------------------------------------------

def test_sandbox_whitelist():
    sandbox = tc.SandboxExecutor()
    assert sandbox.execute("add", [2, 3])["result"] == 5
    assert sandbox.execute("mul", [2, 3, 4])["result"] == 24
    assert sandbox.execute("shell", ["rm", "-rf"])["ok"] is False


def test_honeypot_decoy_only():
    pot = tc.HoneypotX()
    rec = pot.probe(22, "SSH-2.0-probe")
    assert rec["decoy"] is True
    assert rec["real_service"] is False
    assert pot.summary()["probes"] == 1


# ---- netlab -----------------------------------------------------------------

def test_netlab_deterministic_and_simulated():
    a = tc.NetLab().run("scenario")
    b = tc.NetLab().run("scenario")
    assert a == b
    assert a["real_network"] is False
    assert a["total_rtt_ms"] == sum(h["rtt_ms"] for h in a["path"])


# ---- hardware ---------------------------------------------------------------

def test_signer_hold_without_operator():
    signer = tc.AirgapSigner()
    result = signer.sign("payload")
    assert result["signed"] is False
    assert result["mode"] == tc.HOLD


def test_signer_signs_and_verifies_with_operator():
    signer = tc.AirgapSigner()
    signed = signer.sign("payload", operator_present=True)
    assert signed["signed"] is True
    assert signer.verify("payload", signed["signature"]) is True
    assert signer.verify("tampered", signed["signature"]) is False


def test_hdd_mount_unmount():
    hdd = tc.HddMount()
    rec = hdd.mount("/dev/sim0", "/mnt/hdd", 500)
    assert rec["mounted"] is True
    assert hdd.unmount("/mnt/hdd") is True
    assert hdd.unmount("/mnt/hdd") is False


# ---- storage ----------------------------------------------------------------

def test_q6g_accounting_and_overflow():
    q6g = tc.Q6GMount()
    assert q6g.put("a", 100)["ok"] is True
    assert q6g.status()["free_gb"] == 924
    assert q6g.put("huge", 5000)["ok"] is False


def test_cache_lru_eviction():
    cache = tc.CacheManager(capacity=2)
    cache.put("a", "1")
    cache.put("b", "2")
    assert cache.get("a") == "1"  # a is now most-recent
    cache.put("c", "3")           # evicts b
    assert cache.get("b") is None
    assert cache.get("c") == "3"


# ---- checks + demo + CLI ------------------------------------------------------

def test_run_checks_all_pass():
    results = tc.run_checks()
    assert results, "checks battery must not be empty"
    assert all(ok for _, ok in results)


def test_demo_is_deterministic():
    assert tc.run_demo() == tc.run_demo()


def test_cli_checks_exit_zero(capsys):
    assert tc.main(["checks"]) == 0
    out = capsys.readouterr().out
    assert "CHECKS " in out


def test_cli_demo_and_plan(capsys):
    assert tc.main(["demo"]) == 0
    assert tc.main(["plan", "test goal"]) == 0
    out = capsys.readouterr().out
    assert "TECH-CORD" in out
    assert "task_count" in out
