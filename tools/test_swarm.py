#!/usr/bin/env python3
"""Comprehensive verification suite for the upgraded Zro async Anti Convergence swarm."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import zro_maps as maps  # noqa: E402
import zro_sc as sc  # noqa: E402
import zro_swarm as swarm  # noqa: E402
import zro_tools as ztools  # noqa: E402


def test_ledger_chain_and_actor_boundary():
    led = swarm.SwarmLedger("case-test-001")
    led.append("case_seeded", "governor", {"summary": "seeded"})
    led.append("proposal_recorded", "model:neon", {"summary": "prop"})
    led.set_gate("Scope Admission", "passed", "ok", actor="governor")
    assert led.verify_chain(), "hash chain should verify"

    # Model actor MUST be blocked from privileged events & gate passage
    blocked_priv = False
    try:
        led.append("gate_passed", "model:grok", {"gate": "Local Proof"})
    except PermissionError:
        blocked_priv = True
    assert blocked_priv, "model: actor must not mint privileged events"

    blocked_gate = False
    try:
        led.set_gate("Local Proof", "passed", actor="model:gpt")
    except PermissionError:
        blocked_gate = True
    assert blocked_gate, "model: actor must not advance gates"

    # Tamper detection
    led.events[0]["payload"]["summary"] = "tampered"
    assert not led.verify_chain(), "tampered event must break hash chain"
    print("PASS: test_ledger_chain_and_actor_boundary")


def test_correlated_output_detectors():
    draft = "Missing HMAC verification in webhook.py allows forged refund events."
    # 1) Echo precedence
    revs_echo = {
        "neon": {"verdict": "accept", "rationale": "  missing hmac verification in webhook.py allows forged refund events. "},
        "claude": {"verdict": "accept", "rationale": "Independent check confirms boundary invariant is clearly violated here."},
        "grok": {"verdict": "accept", "rationale": "No blocker found on reachability for this unauthenticated endpoint."},
        "gpt": {"verdict": "accept", "rationale": "Source-observed and bounded impact looks well calibrated for review."},
    }
    obj, hits = swarm.detect_review_anomalies(draft, revs_echo)
    assert hits["echo"] == ["neon"] and "neon" in obj and "SyntheticEcho" in obj["neon"]

    # 2) Duplicate rationale (>=3 acceptors sharing >=8 \w+ tokens)
    shared = "This draft accurately captures the refund webhook vulnerability and bounds impact cleanly."
    revs_dup = {
        "neon": {"verdict": "accept", "rationale": shared},
        "claude": {"verdict": "accept", "rationale": shared.upper()},
        "grok": {"verdict": "accept", "rationale": shared + "   "},
        "gpt": {"verdict": "revise", "rationale": "Need explicit negative control."},
    }
    obj2, hits2 = swarm.detect_review_anomalies(draft, revs_dup)
    assert sorted(hits2["duplicate"]) == ["claude", "grok", "neon"]
    assert "gpt" in obj2 and "negative control" in obj2["gpt"]
    for w in ("neon", "claude", "grok"):
        assert "SyntheticDuplicate" in obj2[w]
    print("PASS: test_correlated_output_detectors")


def test_async_task_manager_parallel_and_steering():
    mgr = swarm.AsyncTaskManager(max_workers=6, max_subagents=4)
    t0 = time.time()

    def slow(tag):
        time.sleep(0.25)
        return {"text": f"done-{tag}"}

    res = mgr.gather_parallel({k: (lambda k_=k: slow(k_)) for k in swarm.WORKERS})
    elapsed = time.time() - t0
    assert all(res[k]["ok"] for k in swarm.WORKERS)
    assert elapsed < 0.75, f"expected parallel execution (<0.75s), got {elapsed:.2f}s"

    # Non-blocking spawn + steer + collect
    gate = threading.Event()

    def steerable(steers):
        gate.wait(timeout=2.0)
        return {"text": "ok", "steers": list(steers)}

    tid = mgr.spawn("grok", "check webhooks", steerable)
    mgr.steer(tid, "also check replay window")
    gate.set()
    out = mgr.collect(tid, timeout=5.0)
    assert out["text"] == "ok"
    chk = mgr.check(tid)
    assert chk and chk["status"] == "done" and "also check replay window" in chk["steers"]
    print(f"PASS: test_async_task_manager_parallel_and_steering ({elapsed:.2f}s parallel for 4x0.25s)")


def test_protocol_c1_c3_c4_revision_and_blocked():
    names = {"zro": "Zro", "neon": "Nyx", "claude": "Sol", "grok": "Vex", "gpt": "Ace"}
    vias = {k: "mock" for k in swarm.WORKERS}
    mgr = swarm.AsyncTaskManager(max_workers=6, max_subagents=4)
    seen_prompts: dict[str, list[str]] = {k: [] for k in ("zro", *swarm.WORKERS)}

    def mock_cli_revise_then_pass(agent: str, prompt: str) -> dict:
        seen_prompts[agent].append(prompt)
        if "STAGE: ISOLATED PROPOSAL FORMATION" in prompt:
            return {"text": f"UNIQUE_PROP_{agent}\nCLAIM: Forged webhook ({agent}) | pay.py:42 | Source-observed | Conditional mechanism", "model": "mock"}
        if "STAGE: BOUNDED PEER COMPARISON" in prompt:
            return {"text": f"COMP_{agent} checked assigned peers.", "model": "mock"}
        if "STAGE: SYNTHESIS DRAFT" in prompt:
            return {"text": "DRAFT_1 synthesized candidate findings.", "model": "mock"}
        if "STAGE: BOUNDED REVISION" in prompt:
            return {"text": "DRAFT_2 addressed skeptic objection with negative control.", "model": "mock"}
        if "STAGE: CONCEALED REVIEW ROUND 1" in prompt:
            if agent == "grok":
                return {"text": "REVISE Missing negative control for valid HMAC signature case.", "model": "mock"}
            return {"text": f"ACCEPT {agent} verified draft 1 boundaries and independent evidence separation cleanly.", "model": "mock"}
        if "STAGE: CONCEALED REVIEW ROUND 2" in prompt:
            return {"text": f"ACCEPT {agent} confirms revision D_2 resolved prior negative control objection cleanly.", "model": "mock"}
        return {"text": "ok", "model": "mock"}

    with tempfile.TemporaryDirectory() as td:
        events = []
        res = swarm.run_swarm_protocol(
            task="Audit pay.py webhook handling",
            mode="hunt",
            lead="claude",
            names=names,
            vias=vias,
            context_block="",
            surface_info={"summary": "1 hotspot"},
            call_cli=mock_cli_revise_then_pass,
            task_mgr=mgr,
            emit=events.append,
            get_injected=lambda _: "",
            get_all_subs=lambda: "",
            remember=lambda *_: None,
            mark_done=lambda _: None,
            set_draft=lambda _: None,
            data_dir=Path(td),
            topology="sparse_ring",
        )
        assert res["outcome"] == "ready_for_human"
        assert len(res["claims"]) == 4

        # Verify C1: no proposal prompt contains any peer's proposal token
        for w in swarm.WORKERS:
            prop_p = [p for p in seen_prompts[w] if "STAGE: ISOLATED PROPOSAL FORMATION" in p][0]
            for other in swarm.WORKERS:
                assert f"UNIQUE_PROP_{other}" not in prop_p, "C1 violated: peer leaked into proposal!"

        # Verify C3: sparse_ring delivers ONLY declared origins (self + 1 peer)
        for w in swarm.WORKERS:
            comp_p = [p for p in seen_prompts[w] if "STAGE: BOUNDED PEER COMPARISON" in p][0]
            allowed = set(swarm.EXPOSURE_MATRICES["sparse_ring"]["matrix"][w])
            for other in swarm.WORKERS:
                if other in allowed:
                    assert f"UNIQUE_PROP_{other}" in comp_p, f"C3 missing allowed {other} -> {w}"
                else:
                    assert f"UNIQUE_PROP_{other}" not in comp_p, f"C3 leaked forbidden {other} -> {w}"

        # Verify receipt saved and chain valid
        loaded = swarm.load_receipt(Path(td), res["receipt_digest"][:16])
        assert loaded and loaded["chain_valid"] is True and loaded["outcome"] == "ready_for_human"

        # Now test BLOCKED fail-closed outcome (persistent objection in R2 preserves claims!)
        def mock_cli_always_block(agent: str, prompt: str) -> dict:
            if "STAGE: CONCEALED REVIEW ROUND" in prompt and agent == "grok":
                return {"text": "REVISE Unresolved reachability blocker remains.", "model": "mock"}
            return mock_cli_revise_then_pass(agent, prompt)

        res_blk = swarm.run_swarm_protocol(
            task="Audit pay.py webhook handling",
            mode="hunt",
            lead="claude",
            names=names,
            vias=vias,
            context_block="",
            surface_info=None,
            call_cli=mock_cli_always_block,
            task_mgr=mgr,
            emit=lambda _: None,
            get_injected=lambda _: "",
            get_all_subs=lambda: "",
            remember=lambda *_: None,
            mark_done=lambda _: None,
            set_draft=lambda _: None,
            data_dir=Path(td),
            topology="sparse_ring",
        )
        assert res_blk["outcome"] == "blocked"
        assert "Vex" in res_blk["objections"]
        assert len(res_blk["claims"]) == 4, "C7/§6.2: blocked draft must NOT erase candidate claims"
    print("PASS: test_protocol_c1_c3_c4_revision_and_blocked")


def test_security_surface_scanner():
    with tempfile.TemporaryDirectory() as td:
        repo = Path(td) / "demoapp"
        (repo / "src").mkdir(parents=True)
        (repo / "src/webhook.py").write_text(
            "def handle_stripe_webhook(req):\n"
            "    # TODO: verify hmac signature\n"
            "    refund_id = req.json['id']\n"
            "    cursor.execute('SELECT * FROM refunds WHERE id=' + refund_id)\n"
        )
        surf = maps.security_surface(repo)
        assert surf["hotspot_files"] == 1
        assert "payment" in surf["categories"] and "sql" in surf["categories"]
        assert "src/webhook.py" in surf["excerpt"] and "L4:" in surf["excerpt"]
    print("PASS: test_security_surface_scanner")


def test_http_sse_server_fake_mode():
    port = 18799
    with tempfile.TemporaryDirectory() as td:
        env = dict(**__import__("os").environ, ZRO_DATA=td)
        proc = subprocess.Popen(
            [sys.executable, str(ROOT / "zro_server.py"), "--port", str(port), "--fake"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
        )
        base = f"http://127.0.0.1:{port}"
        try:
            for _ in range(40):
                try:
                    if urllib.request.urlopen(base + "/healthz", timeout=1).read() == b"ok":
                        break
                except Exception:
                    time.sleep(0.1)
            html = urllib.request.urlopen(base + "/").read().decode()
            tok = re.search(r'zro-token" content="([^"]+)', html).group(1)
            assert "Bug Hunt" in html, "UI must include Bug Hunt mode"

            def req(path, body=None):
                r = urllib.request.Request(
                    base + path,
                    data=json.dumps(body).encode() if body is not None else None,
                    headers={"X-Zro-Token": tok, "Content-Type": "application/json"},
                    method="POST" if body is not None else "GET",
                )
                return urllib.request.urlopen(r, timeout=60)

            def sse(path, body):
                evs = []
                for raw in req(path, body):
                    line = raw.decode()
                    if line.startswith("data: "):
                        evs.append(json.loads(line[6:]))
                return evs

            # Create fixture repo for Bug Hunt
            repo = Path(td) / "target_repo"
            (repo / "app").mkdir(parents=True)
            (repo / "app/auth.py").write_text("def verify_jwt(token):\n    return eval(token)\n")

            evs = sse("/api/run", {"agent": "zro", "mode": "hunt", "text": f"Bug hunt {repo} for auth bypasses"})
            types = [e["type"] for e in evs]
            assert "jev_route" in types and "receipt" in types and "ledger" in types and "gate" in types and "message" in types and "done" in types
            stages = [e.get("stage") for e in evs if e["type"] == "route_stage"]
            assert stages == ["scout", "legit", "online_dup", "vault_dup", "final_qc", "handoff"], f"unexpected 5-stage order: {stages}"
            rcpt = next(e for e in evs if e["type"] == "receipt")
            assert rcpt["outcome"] == "ready_for_human" and rcpt["chain_valid"] is True

            # Test AntiGravity TURBO mode
            ag_evs = sse("/api/run", {"agent": "zro", "mode": "antigravity", "text": f"Fix auth bypass in {repo}"})
            ag_types = [e["type"] for e in ag_evs]
            assert "jev_route" in ag_types and "receipt" in ag_types and "done" in ag_types
            ag_rcpt = next(e for e in ag_evs if e["type"] == "receipt")
            ag_detail = json.loads(req(f"/api/runs/{ag_rcpt['receipt_digest'][:16]}").read())
            assert ag_detail["execution_mode"] == "antigravity_turbo"

            runs = json.loads(req("/api/runs").read())["runs"]
            assert len(runs) == 2
            detail = json.loads(req(f"/api/runs/{rcpt['receipt_digest'][:16]}").read())
            assert detail["receipt_digest"] == rcpt["receipt_digest"]

            # Test per-bot model selection API (/api/models)
            m0 = json.loads(req("/api/models").read())
            assert "presets" in m0 and "neon" in m0["presets"]
            m1 = json.loads(req("/api/models", {
                "lead": "grok",
                "models": {"neon": "gemini-4-neon-high", "claude": "opus", "grok": "grok-4.7", "gpt": "o3", "zro": "grok-4.7"},
                "jev_model": "google/gemini-2.5-flash",
            }).read())
            assert m1["lead"] == "grok"
            assert m1["models"]["neon"] == "gemini-4-neon-high" and m1["models"]["claude"] == "opus"
            assert m1["jev_model"] == "google/gemini-2.5-flash"

            # Verify invalid flag-like model IDs are rejected with HTTP 400
            bad_rejected = False
            try:
                req("/api/models", {"models": {"neon": "--danger"}})
            except urllib.error.HTTPError as he:
                bad_rejected = (he.code == 400)
            assert bad_rejected, "invalid model ID must be rejected with 400"

            # Test persistent memory API (/api/memory & /api/memory/clear)
            assert json.loads(req("/api/memory", {
                "threads": {"zro": [["hero"], ["you", "saved message"]]},
                "mode": "goal",
                "cur": "zro",
            }).read())["ok"] is True
            mem = json.loads(req("/api/memory").read())
            assert mem["mode"] == "goal" and mem["threads"]["zro"][-1] == ["you", "saved message"]
            assert (Path(td) / "memory.json").is_file()
            assert json.loads(req("/api/memory/clear", {"agent": "zro"}).read())["ok"] is True
            mem2 = json.loads(req("/api/memory").read())
            assert "zro" not in mem2["threads"]

            # Test async interrupt + /api/tasks
            sub_evs = sse("/api/interrupt", {"agent": "grok", "text": "check JWT alg none"})
            assert any(e["type"] == "sub_result" for e in sub_evs)
            tasks = json.loads(req("/api/tasks").read())["tasks"]
            assert len(tasks) >= 1 and tasks[0]["status"] == "done"
        finally:
            proc.terminate()
            proc.wait(timeout=5)
    print("PASS: test_http_sse_server_fake_mode")


def test_smart_contract_tools_and_gpu():
    env = sc.env_status()
    hw = env["hardware"]
    assert hw["cpu_cores"] >= 1 and hw["profile"]["workers"] >= 1
    assert any(t["key"] == "forge" for t in env["tools"])

    with tempfile.TemporaryDirectory() as td:
        repo = Path(td) / "vault_sc"
        (repo / "src").mkdir(parents=True)
        (repo / "test").mkdir(parents=True)
        (repo / "foundry.toml").write_text("[profile.default]\nsrc = 'src'\nout = 'out'\nlibs = ['lib']\n")
        (repo / "src/Vault.sol").write_text(
            "pragma solidity ^0.8.20;\n"
            "contract Vault {\n"
            "    mapping(address => uint256) public bal;\n"
            "    function withdraw() external {\n"
            "        require(tx.origin == msg.sender);\n"
            "        (bool ok,) = msg.sender.call{value: bal[msg.sender]}(\"\");\n"
            "        require(ok);\n"
            "        bal[msg.sender] = 0;\n"
            "    }\n"
            "}\n"
        )
        (repo / "test/Vault.t.sol").write_text(
            "contract VaultTest {\n"
            "    function testFuzz_deposit(uint256 x) public {}\n"
            "    function invariant_solvency() public {}\n"
            "}\n"
        )
        proj = sc.detect_sc_project(repo)
        assert proj["is_smart_contract"] and "foundry" in proj["frameworks"]
        assert proj["counts"]["fuzz_tests"] == 1 and proj["counts"]["invariant_tests"] == 1

        aud = sc.builtin_sc_audit(repo)
        rules = {f["rule"] for f in aud["findings"]}
        assert "reentrancy-call" in rules and "tx-origin-auth" in rules and "floating-pragma" in rules
        assert aud["artifact_digest"]

        evs = []
        bundle = sc.run_sc_action(repo, "audit", evs.append, Path(td))
        assert bundle["receipt_digest"] and any(e["type"] == "sc_done" for e in evs)
    print(f"PASS: test_smart_contract_tools_and_gpu (GPU: {hw['gpus'][0]['name'] if hw['has_gpu'] else 'none'})")


def test_hunt_pipeline_strict_gating():
    names = {"zro": "Zro", "neon": "Nyx", "claude": "Sol", "grok": "Vex", "gpt": "Ace"}
    vias = {k: "mock" for k in swarm.WORKERS}

    def run_case(scout_reply, legit_reply="LEGIT ok", online_reply="NOVEL ok", vault_reply="NEW_TO_VAULT ok"):
        called = []
        evs = []

        def mock_cli(agent: str, prompt: str) -> dict:
            called.append(agent)
            if "Stage 1 SCOUT" in prompt:
                return {"text": scout_reply, "model": "mock"}
            if "Stage 2 LEGITIMACY VERIFIER" in prompt:
                return {"text": legit_reply, "model": "mock"}
            if "Stage 3 ONLINE DUPLICATION CHECKER" in prompt:
                return {"text": online_reply, "model": "mock"}
            if "Stage 4 OBSIDIAN VAULT CHECKER" in prompt:
                return {"text": vault_reply, "model": "mock"}
            return {"text": "QC_PASS ok", "model": "mock"}

        with tempfile.TemporaryDirectory() as td:
            res = swarm.run_hunt_pipeline(
                task="Check contract", mode="hunt", lead="claude", names=names, vias=vias,
                context_block="", surface_info=None, call_cli=mock_cli, emit=evs.append,
                get_injected=lambda _: "", get_all_subs=lambda: "", remember=lambda *_: None,
                mark_done=lambda _: None, set_draft=lambda _: None, vault_search_fn=lambda _: [],
                data_dir=Path(td), fake=True,
            )
        dms = [(e["from"], e["to"]) for e in evs if e["type"] in ("dm", "handoff")]
        return res, called, dms

    # 1) 0 claims from Nyx -> MUST NOT message Sol, Vex, Ace, or Zro QC
    r1, c1, d1 = run_case("I cannot inspect this target.")
    assert r1["outcome"] == "blocked" and r1["stopped_at"] == "scout"
    assert c1 == ["neon"] and d1 == [("zro", "neon")], f"unexpected calls/dms on 0 claims: {c1} / {d1}"

    # 2) Sol REJECT -> MUST NOT message Vex, Ace, or Zro QC
    r2, c2, d2 = run_case("CLAIM: Bug | A.sol:1 | Model lead | Conditional mechanism", legit_reply="REJECT false positive")
    assert r2["outcome"] == "blocked" and r2["stopped_at"] == "legit"
    assert c2 == ["neon", "claude"] and d2 == [("zro", "neon"), ("neon", "claude")], f"unexpected: {c2} / {d2}"

    # 3) Vex DUPLICATE -> MUST NOT message Ace or Zro QC
    r3, c3, d3 = run_case("CLAIM: Bug | A.sol:1 | Model lead | Conditional mechanism", online_reply="DUPLICATE CVE-2026-0001")
    assert r3["outcome"] == "blocked" and r3["stopped_at"] == "online_dup"
    assert c3 == ["neon", "claude", "grok"] and d3 == [("zro", "neon"), ("neon", "claude"), ("claude", "grok")]

    # 4) Ace VAULT_DUPLICATE -> MUST NOT call Zro QC
    r4, c4, d4 = run_case("CLAIM: Bug | A.sol:1 | Model lead | Conditional mechanism", vault_reply="VAULT_DUPLICATE [[Zro/Jobs/old]]")
    assert r4["outcome"] == "blocked" and r4["stopped_at"] == "vault_dup"
    assert c4 == ["neon", "claude", "grok", "gpt"] and d4 == [("zro", "neon"), ("neon", "claude"), ("claude", "grok"), ("grok", "gpt")]
    print("PASS: test_hunt_pipeline_strict_gating")


def test_goal_loop_retries_until_qc_pass():
    names = {"zro": "Zro", "neon": "Nyx", "claude": "Sol", "grok": "Vex", "gpt": "Ace"}
    vias = {k: "mock" for k in swarm.WORKERS}
    round_calls = {"legit": 0}
    seen_round2_ctx = {"has_ssv": False}

    def mock_cli(agent: str, prompt: str) -> dict:
        if "Stage 1 SCOUT" in prompt:
            if "SSVNetwork.sol" in prompt and "Pinned file excerpt" in prompt:
                seen_round2_ctx["has_ssv"] = True
            return {"text": "CLAIM: Accounting drift | SSVNetwork.sol:12 | Source-observed | Conditional mechanism", "model": "mock"}
        if "Stage 2 LEGITIMACY VERIFIER" in prompt:
            round_calls["legit"] += 1
            if round_calls["legit"] == 1:
                return {"text": "REJECT Unsubstantiated in Round 1; inspect SSVNetwork.sol first.", "model": "mock"}
            return {"text": "LEGIT Verified real state transition bug in SSVNetwork.sol:12.", "model": "mock"}
        if "Stage 3 ONLINE DUPLICATION CHECKER" in prompt:
            return {"text": "NOVEL No matching public advisory found.", "model": "mock"}
        if "Stage 4 OBSIDIAN VAULT CHECKER" in prompt:
            return {"text": "NEW_TO_VAULT Not previously recorded.", "model": "mock"}
        if "Stage 5 FINAL QC & REPORTER" in prompt:
            return {"text": "QC_PASS Verified novel bug in SSVNetwork.sol:12 ready for human review.", "model": "mock"}
        return {"text": "ok", "model": "mock"}

    with tempfile.TemporaryDirectory() as td:
        repo = Path(td) / "ssv_repo"
        (repo / "contracts").mkdir(parents=True)
        (repo / "contracts/SSVNetwork.sol").write_text("pragma solidity 0.8.20;\ncontract SSVNetwork { uint256 public ops; }\n")
        evs = []
        res = swarm.run_goal_loop(
            task="Find accounting bug in SSVNetwork",
            lead="claude",
            names=names,
            vias=vias,
            context_block="",
            surface_info=None,
            call_cli=mock_cli,
            emit=evs.append,
            get_injected=lambda _: "",
            get_all_subs=lambda: "",
            remember=lambda *_: None,
            mark_done=lambda _: None,
            set_draft=lambda _: None,
            vault_search_fn=lambda _: [],
            deepen_context_fn=lambda qc_txt: maps.extract_mentioned_files(repo, qc_txt),
            cancel_event=threading.Event(),
            data_dir=Path(td),
            fake=True,
            max_rounds=4,
        )
        assert res["outcome"] == "ready_for_human" and res["rounds"] == 2
        assert seen_round2_ctx["has_ssv"], "Round 2 must automatically receive pinned SSVNetwork.sol excerpt"
        rounds_emitted = [e["round"] for e in evs if e["type"] == "goal_round"]
        assert rounds_emitted == [1, 2]
    print("PASS: test_goal_loop_retries_until_qc_pass")


def test_harness_tools_read_search_audit():
    with tempfile.TemporaryDirectory() as td:
        repo = Path(td) / "demo_sc"
        (repo / "contracts").mkdir(parents=True)
        (repo / "contracts/Vault.sol").write_text(
            "pragma solidity ^0.8.20;\n"
            "contract Vault {\n"
            "    function withdraw() external {\n"
            "        (bool ok,) = msg.sender.call{value: 1 ether}(\"\");\n"
            "        require(ok);\n"
            "    }\n"
            "}\n"
        )
        agent_reply = (
            "Need to inspect Vault.sol and run audit.\n"
            "TOOL: READ_FILE contracts/Vault.sol 1-10\n"
            "TOOL: SEARCH_CODE call{value\n"
            "TOOL: RUN_AUDIT\n"
            "TOOL: READ_FILE ../../etc/passwd\n"
        )
        out, new_repo, summaries = ztools.execute_harness_actions(agent_reply, Path(td), repo, fake=True, max_actions=5)
        assert new_repo == repo
        assert "L4:" in out and "(bool ok,) = msg.sender.call{value: 1 ether}" in out
        assert "contracts/Vault.sol:4:" in out
        assert "reentrancy-call" in out
        assert "refused path outside repo" in out
        assert len(summaries) == 4
    print("PASS: test_harness_tools_read_search_audit")


if __name__ == "__main__":
    test_ledger_chain_and_actor_boundary()
    test_correlated_output_detectors()
    test_async_task_manager_parallel_and_steering()
    test_protocol_c1_c3_c4_revision_and_blocked()
    test_security_surface_scanner()
    test_smart_contract_tools_and_gpu()
    test_hunt_pipeline_strict_gating()
    test_goal_loop_retries_until_qc_pass()
    test_harness_tools_read_search_audit()
    test_http_sse_server_fake_mode()
    print("\nALL ZRO SWARM TESTS PASSED!")
