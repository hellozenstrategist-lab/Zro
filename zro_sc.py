"""Smart contract auditing, fuzzing, and GPU/hardware detection toolkit for Zro.

Runs strictly against local, user-specified repositories with path validation, timeouts,
and content-addressed SHA-256 artifact digests. Zero external Python dependencies.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Callable

import zro_maps as maps

# ---------------------------------------------------------------- Hardware & GPU detection
def _cmd_out(args: list[str], timeout: int = 8) -> tuple[int, str, str]:
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return -1, "", str(e)


def _mem_info_gb() -> tuple[float, float]:
    total_kb, avail_kb = 0, 0
    try:
        for ln in Path("/proc/meminfo").read_text().splitlines():
            if ln.startswith("MemTotal:"):
                total_kb = int(ln.split()[1])
            elif ln.startswith("MemAvailable:"):
                avail_kb = int(ln.split()[1])
    except OSError:
        pass
    return round(total_kb / (1024 * 1024), 1), round(avail_kb / (1024 * 1024), 1)


def detect_hardware() -> dict:
    """Detect NVIDIA/AMD/OpenCL/Vulkan GPUs, CPU cores, RAM, and fuzzing compute profile."""
    gpus: list[dict] = []
    backends: list[str] = []

    # 1. NVIDIA CUDA via nvidia-smi
    if shutil.which("nvidia-smi"):
        rc, out, _ = _cmd_out([
            "nvidia-smi",
            "--query-gpu=index,name,memory.total,memory.free,driver_version,compute_cap,utilization.gpu",
            "--format=csv,noheader,nounits",
        ])
        if rc == 0 and out:
            backends.append("CUDA")
            for ln in out.splitlines():
                parts = [p.strip() for p in ln.split(",")]
                if len(parts) >= 6:
                    gpus.append({
                        "vendor": "NVIDIA",
                        "backend": "CUDA",
                        "index": parts[0],
                        "name": parts[1],
                        "vram_total_mb": int(float(parts[2])) if parts[2].replace(".", "", 1).isdigit() else 0,
                        "vram_free_mb": int(float(parts[3])) if parts[3].replace(".", "", 1).isdigit() else 0,
                        "driver": parts[4],
                        "compute_cap": parts[5],
                        "util_pct": int(float(parts[6])) if len(parts) > 6 and parts[6].replace(".", "", 1).isdigit() else 0,
                    })

    # 2. AMD ROCm via rocm-smi / rocminfo
    if not gpus and (shutil.which("rocm-smi") or shutil.which("rocminfo")):
        rc, out, _ = _cmd_out(["rocminfo"]) if shutil.which("rocminfo") else _cmd_out(["rocm-smi", "--showproductname"])
        if rc == 0 and out:
            backends.append("ROCm")
            names = re.findall(r"Marketing Name:\s*(.+)", out) or re.findall(r"Card series:\s*(.+)", out)
            for idx, nm in enumerate(names[:4]):
                if "CPU" not in nm.upper():
                    gpus.append({"vendor": "AMD", "backend": "ROCm", "index": str(idx), "name": nm.strip()})

    # 3. OpenCL / Vulkan presence
    if shutil.which("clinfo"):
        rc, out, _ = _cmd_out(["clinfo", "-l"])
        if rc == 0 and out:
            backends.append("OpenCL")
    if shutil.which("vulkaninfo"):
        backends.append("Vulkan")

    nvcc = shutil.which("nvcc")
    if nvcc and "CUDA-Toolkit" not in backends:
        backends.append("CUDA-Toolkit")

    cpus = os.cpu_count() or 2
    mem_total_gb, mem_avail_gb = _mem_info_gb()
    has_gpu = len(gpus) > 0

    # Fuzzing resource recommendation
    fuzz_workers = max(1, min(cpus, 16))
    default_runs = 2048 if (cpus >= 6 and mem_avail_gb >= 4.0) else 512
    deep_runs = 10000 if (cpus >= 6 and mem_avail_gb >= 8.0) else 2048
    gpu_note = (
        f"GPU detected ({gpus[0]['name']}, {gpus[0].get('vram_total_mb', '?')} MiB VRAM, {gpus[0]['backend']} "
        f"cc {gpus[0].get('compute_cap', '?')}). Ready for GPU-accelerated fuzzing/selector/hash/RL workloads; "
        f"EVM fuzzers (Foundry/Echidna/Medusa) scale across {fuzz_workers} CPU threads + {mem_avail_gb} GiB free RAM."
        if has_gpu else
        f"No discrete GPU detected. EVM fuzzers (Foundry/Echidna/Medusa) will run across {fuzz_workers} CPU threads "
        f"and {mem_avail_gb} GiB free RAM."
    )

    return {
        "has_gpu": has_gpu,
        "gpus": gpus,
        "backends": backends,
        "nvcc": bool(nvcc),
        "cpu_cores": cpus,
        "mem_total_gb": mem_total_gb,
        "mem_avail_gb": mem_avail_gb,
        "profile": {
            "workers": fuzz_workers,
            "default_fuzz_runs": default_runs,
            "deep_fuzz_runs": deep_runs,
            "gpu_accel_ready": has_gpu,
            "note": gpu_note,
        },
    }


# ---------------------------------------------------------------- Smart Contract Toolchain Detection
SC_TOOLS = [
    {"key": "forge",    "name": "Foundry Forge", "role": "Build, unit tests, fuzzing & invariants", "cmd": ["forge", "--version"], "install": "curl -L https://foundry.paradigm.xyz | bash && foundryup"},
    {"key": "cast",     "name": "Foundry Cast",  "role": "ABI encode/decode, storage & calldata",   "cmd": ["cast", "--version"],  "install": "foundryup"},
    {"key": "anvil",    "name": "Foundry Anvil", "role": "Local deterministic EVM node / fork",     "cmd": ["anvil", "--version"], "install": "foundryup"},
    {"key": "chisel",   "name": "Foundry Chisel","role": "Interactive Solidity REPL",               "cmd": ["chisel", "--version"],"install": "foundryup"},
    {"key": "slither",  "name": "Slither",       "role": "Static analysis & detector suite",        "cmd": ["slither", "--version"],"install": "pipx install slither-analyzer"},
    {"key": "aderyn",   "name": "Aderyn",        "role": "Fast Rust Solidity static analyzer",      "cmd": ["aderyn", "--version"],"install": "cargo install aderyn"},
    {"key": "echidna",  "name": "Echidna",       "role": "Coverage-guided property fuzzer",         "cmd": ["echidna", "--version"],"install": "Install release from github.com/crytic/echidna"},
    {"key": "medusa",   "name": "Medusa",        "role": "Parallel Go EVM fuzzer",                  "cmd": ["medusa", "--version"],"install": "go install github.com/crytic/medusa@latest"},
    {"key": "ityfuzz",  "name": "ItyFuzz",       "role": "Hybrid / snapshot EVM fuzzer",            "cmd": ["ityfuzz", "--version"],"install": "cargo install ityfuzz"},
    {"key": "halmos",   "name": "Halmos",        "role": "Symbolic testing for Foundry",            "cmd": ["halmos", "--version"],"install": "pipx install halmos"},
    {"key": "myth",     "name": "Mythril",       "role": "EVM bytecode symbolic analyzer",          "cmd": ["myth", "version"],    "install": "pipx install mythril"},
    {"key": "solc",     "name": "solc",          "role": "Solidity compiler",                       "cmd": ["solc", "--version"],  "install": "pipx install solc-select && solc-select install latest"},
    {"key": "anchor",   "name": "Anchor",        "role": "Solana / Rust smart contract framework",  "cmd": ["anchor", "--version"],"install": "cargo install --git https://github.com/coral-xyz/anchor avm"},
]


def detect_tools() -> list[dict]:
    out = []
    for t in SC_TOOLS:
        path = shutil.which(t["key"])
        ver = ""
        if path:
            rc, stdout, _ = _cmd_out(t["cmd"], timeout=5)
            if rc == 0 and stdout:
                ver = stdout.splitlines()[0][:80]
        out.append({
            "key": t["key"],
            "name": t["name"],
            "role": t["role"],
            "installed": bool(path),
            "path": path or "",
            "version": ver,
            "install": t["install"],
        })
    return out


def env_status() -> dict:
    return {
        "hardware": detect_hardware(),
        "tools": detect_tools(),
    }


# ---------------------------------------------------------------- Smart Contract Project Detection
SC_EXTS = {".sol", ".vy", ".move", ".cairo", ".yul"}


def detect_sc_project(repo: Path) -> dict:
    """Detect smart contract framework, contract files, and existing fuzz/invariant tests."""
    frameworks = []
    if (repo / "foundry.toml").is_file():
        frameworks.append("foundry")
    if any((repo / f).is_file() for f in ("hardhat.config.js", "hardhat.config.ts", "hardhat.config.cjs")):
        frameworks.append("hardhat")
    if (repo / "Anchor.toml").is_file():
        frameworks.append("anchor")
    if (repo / "Move.toml").is_file():
        frameworks.append("move")
    if (repo / "Scarb.toml").is_file():
        frameworks.append("cairo")

    contracts: list[str] = []
    tests: list[str] = []
    fuzz_tests: list[str] = []
    invariant_tests: list[str] = []

    for cur, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in maps.SKIP and d != "lib" and not d.startswith("."))
        rcur = os.path.relpath(cur, repo)
        for f in sorted(files):
            ext = os.path.splitext(f)[1].lower()
            if ext not in SC_EXTS:
                continue
            rel = f if rcur == "." else f"{rcur}/{f}"
            is_test = f.endswith(".t.sol") or "/test/" in f"/{rel}" or rel.startswith("test/")
            if is_test:
                tests.append(rel)
                try:
                    txt = (Path(cur) / f).read_text(encoding="utf-8", errors="ignore")
                    fuzz_tests.extend(re.findall(r"function\s+(testFuzz_[A-Za-z0-9_]+)\s*\(", txt))
                    invariant_tests.extend(re.findall(r"function\s+(invariant_[A-Za-z0-9_]+)\s*\(", txt))
                except OSError:
                    pass
            else:
                contracts.append(rel)

    return {
        "is_smart_contract": bool(frameworks or contracts or tests),
        "frameworks": frameworks or (["solidity"] if contracts else []),
        "contracts": contracts[:80],
        "tests": tests[:80],
        "fuzz_tests": sorted(set(fuzz_tests))[:60],
        "invariant_tests": sorted(set(invariant_tests))[:60],
        "counts": {
            "contracts": len(contracts),
            "tests": len(tests),
            "fuzz_tests": len(set(fuzz_tests)),
            "invariant_tests": len(set(invariant_tests)),
        },
    }


# ---------------------------------------------------------------- Built-in Zero-Dep Smart Contract Auditor
SC_RULES: list[tuple[str, str, str, re.Pattern]] = [
    ("HIGH",   "reentrancy-call",      "Low-level external call (verify CEI order & reentrancy guard)",
     re.compile(r"\.call\s*(\{[^}]*value\s*:|\()")),
    ("HIGH",   "delegatecall-risk",    "delegatecall detected (verify trusted target & storage layout alignment)",
     re.compile(r"\.delegatecall\s*\(")),
    ("HIGH",   "tx-origin-auth",       "tx.origin used (phishing / authorization bypass risk; prefer msg.sender)",
     re.compile(r"\btx\.origin\b")),
    ("HIGH",   "selfdestruct",         "selfdestruct / suicide detected (deprecated / fund-lock & takeover risk)",
     re.compile(r"\b(selfdestruct|suicide)\s*\(")),
    ("HIGH",   "arbitrary-init",       "Unprotected initialize/init function (verify initializer modifier & proxy lock)",
     re.compile(r"function\s+initialize[A-Za-z0-9_]*\s*\([^)]*\)\s+(external|public)(?!.*\binitializer\b)")),
    ("MEDIUM", "ecrecover-malleable",  "Direct ecrecover (check address(0), EIP-2 s-value malleability & nonce/chainid)",
     re.compile(r"\becrecover\s*\(")),
    ("MEDIUM", "oracle-spot-price",    "Spot reserve/slot0/latestAnswer read (check TWAP, staleness & flash-loan manipulation)",
     re.compile(r"\b(getReserves|slot0|latestAnswer)\s*\(")),
    ("MEDIUM", "flashloan-callback",   "Flash loan callback (verify msg.sender is pool & initiator is authorized)",
     re.compile(r"\b(onFlashLoan|executeOperation|uniswapV2Call|uniswapV3FlashCallback|pancakeCall)\b")),
    ("MEDIUM", "unchecked-math",       "unchecked arithmetic block (verify overflow/underflow safety)",
     re.compile(r"\bunchecked\s*\{")),
    ("MEDIUM", "inline-assembly",      "Inline Yul/assembly block (audit memory safety, dirty high bits & return handling)",
     re.compile(r"\bassembly\s*(\(\"memory-safe\"\))?\s*\{")),
    ("LOW",    "weak-randomness",      "On-chain block entropy used (blockhash/prevrandao/timestamp manipulable by validators)",
     re.compile(r"\b(block\.prevrandao|block\.difficulty|blockhash\s*\()")),
    ("LOW",    "floating-pragma",      "Floating Solidity pragma (pin compiler version for deterministic builds)",
     re.compile(r"pragma\s+solidity\s*\^")),
]


def builtin_sc_audit(repo: Path, max_findings: int = 80) -> dict:
    """Zero-dependency read-only static heuristic audit for Solidity/Vyper contracts."""
    findings: list[dict] = []
    scanned = 0
    for cur, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in maps.SKIP and d != "lib" and not d.startswith("."))
        rcur = os.path.relpath(cur, repo)
        for f in sorted(files):
            ext = os.path.splitext(f)[1].lower()
            if ext not in (".sol", ".vy"):
                continue
            rel = f if rcur == "." else f"{rcur}/{f}"
            if f.endswith(".t.sol") or "/test/" in f"/{rel}" or rel.startswith("test/"):
                continue
            fp = Path(cur) / f
            scanned += 1
            try:
                if fp.stat().st_size > 300_000:
                    continue
                lines = fp.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue
            for idx, ln in enumerate(lines, start=1):
                stripped = ln.strip()
                if stripped.startswith(("//", "*", "/*")):
                    continue
                for sev, rule_id, desc, pat in SC_RULES:
                    if pat.search(ln):
                        findings.append({
                            "severity": sev,
                            "rule": rule_id,
                            "description": desc,
                            "file": rel,
                            "line": idx,
                            "snippet": stripped[:140],
                        })
                        if len(findings) >= max_findings:
                            break
                if len(findings) >= max_findings:
                    break
            if len(findings) >= max_findings:
                break

    sev_rank = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    findings.sort(key=lambda x: (sev_rank.get(x["severity"], 9), x["file"], x["line"]))
    counts = {s: sum(1 for x in findings if x["severity"] == s) for s in ("HIGH", "MEDIUM", "LOW")}
    digest = hashlib.sha256(json.dumps(findings, sort_keys=True).encode()).hexdigest()
    return {
        "tool": "zro-sc-audit",
        "repo": str(repo),
        "scanned_contracts": scanned,
        "counts": counts,
        "findings": findings,
        "artifact_digest": digest,
        "summary": f"Scanned {scanned} contract(s): {counts['HIGH']} HIGH, {counts['MEDIUM']} MEDIUM, {counts['LOW']} LOW leads.",
    }


# ---------------------------------------------------------------- Local Fuzzing & Tool Runners
def _run_tool_cmd(args: list[str], cwd: Path, timeout: int = 180) -> dict:
    t0 = time.time()
    env = dict(os.environ)
    env["PATH"] = f"{Path.home() / '.local/bin'}:{Path.home() / '.foundry/bin'}:{env.get('PATH', '')}"
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL, env=env)
        secs = round(time.time() - t0, 2)
        blob = (r.stdout + "\n" + r.stderr).strip()
        return {
            "ok": r.returncode == 0,
            "returncode": r.returncode,
            "stdout": r.stdout,
            "stderr": r.stderr,
            "secs": secs,
            "artifact_digest": hashlib.sha256(blob.encode("utf-8", errors="ignore")).hexdigest(),
        }
    except subprocess.TimeoutExpired:
        return {
            "ok": False, "returncode": -1, "stdout": "", "stderr": f"{args[0]} timed out after {timeout}s",
            "secs": round(time.time() - t0, 2), "artifact_digest": "",
        }
    except FileNotFoundError:
        return {
            "ok": False, "returncode": -1, "stdout": "", "stderr": f"{args[0]} is not installed",
            "secs": 0.0, "artifact_digest": "",
        }


def run_forge_fuzz(
    repo: Path,
    fuzz_runs: int = 1024,
    match_test: str = "",
    match_contract: str = "",
    seed: str = "",
    invariant_only: bool = False,
    timeout: int = 240,
) -> dict:
    """Run Foundry fuzzing or invariant testing in a local repo and parse structured results."""
    if not shutil.which("forge"):
        return {"tool": "forge", "ok": False, "error": "forge is not installed", "summary": "Foundry forge missing"}
    hw = detect_hardware()
    runs = max(32, min(int(fuzz_runs or hw["profile"]["default_fuzz_runs"]), 100_000))
    cmd = ["forge", "test", "--fuzz-runs", str(runs), "--threads", str(hw["profile"]["workers"]), "--json"]
    if invariant_only:
        cmd += ["--match-test", match_test or "invariant"]
    elif match_test:
        cmd += ["--match-test", match_test]
    if match_contract:
        cmd += ["--match-contract", match_contract]
    if seed and re.fullmatch(r"(0x)?[0-9a-fA-F]{1,64}", seed.strip()):
        cmd += ["--fuzz-seed", seed.strip()]

    res = _run_tool_cmd(cmd, cwd=repo, timeout=timeout)
    passed, failed, skipped = 0, 0, 0
    cases: list[dict] = []
    # Parse forge --json output (handles leading build messages before JSON object)
    raw = res["stdout"]
    j_idx = raw.find("{")
    if j_idx >= 0:
        try:
            data = json.loads(raw[j_idx:])
            for suite_name, suite in data.items():
                for tname, tinfo in (suite.get("test_results") or {}).items():
                    st = tinfo.get("status", "Unknown")
                    if st == "Success":
                        passed += 1
                    elif st == "Failure":
                        failed += 1
                    else:
                        skipped += 1
                    kind = tinfo.get("kind") or {}
                    cases.append({
                        "suite": suite_name,
                        "test": tname,
                        "status": st,
                        "reason": tinfo.get("reason") or "",
                        "counterexample": tinfo.get("counterexample"),
                        "fuzz_runs": (kind.get("Fuzz") or {}).get("runs") or (kind.get("Invariant") or {}).get("runs"),
                    })
        except ValueError:
            pass

    summary = (
        f"forge {'invariant' if invariant_only else 'fuzz'} ({runs} runs, {hw['profile']['workers']} threads): "
        f"{passed} passed, {failed} failed, {skipped} skipped in {res['secs']}s"
    )
    return {
        "tool": "forge-invariant" if invariant_only else "forge-fuzz",
        "ok": res["ok"],
        "returncode": res["returncode"],
        "fuzz_runs": runs,
        "threads": hw["profile"]["workers"],
        "gpu_detected": hw["gpus"][0]["name"] if hw["has_gpu"] else None,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "cases": cases[:60],
        "secs": res["secs"],
        "artifact_digest": res["artifact_digest"],
        "summary": summary,
        "stderr": res["stderr"][-1500:] if not res["ok"] else "",
    }


def run_external_analyzer(repo: Path, tool: str, timeout: int = 180) -> dict:
    """Run Slither, Aderyn, Halmos, Echidna, or Medusa if installed."""
    cmds = {
        "slither": ["slither", ".", "--json", "-"],
        "aderyn":  ["aderyn", "."],
        "halmos":  ["halmos"],
        "echidna": ["echidna", "."],
        "medusa":  ["medusa", "fuzz"],
    }
    if tool not in cmds:
        return {"tool": tool, "ok": False, "error": f"unknown analyzer {tool}"}
    if not shutil.which(tool):
        hint = next((t["install"] for t in SC_TOOLS if t["key"] == tool), "")
        return {"tool": tool, "ok": False, "error": f"{tool} is not installed. Install: {hint}", "summary": f"{tool} not installed"}
    res = _run_tool_cmd(cmds[tool], cwd=repo, timeout=timeout)
    return {
        "tool": tool,
        "ok": res["ok"],
        "returncode": res["returncode"],
        "secs": res["secs"],
        "artifact_digest": res["artifact_digest"],
        "stdout": res["stdout"][:6000],
        "stderr": res["stderr"][-1500:],
        "summary": f"{tool} exited {res['returncode']} in {res['secs']}s (sha256:{res['artifact_digest'][:12]})",
    }


def run_sc_action(
    repo: Path,
    action: str,
    emit: Callable[[dict], None],
    data_dir: Path,
    *,
    fuzz_runs: int = 1024,
    match_test: str = "",
    match_contract: str = "",
    seed: str = "",
) -> dict:
    """Stream smart contract audit / fuzzing / invariant / suite execution via SSE."""
    t0 = time.time()
    hw = detect_hardware()
    proj = detect_sc_project(repo)
    emit({
        "type": "sc_start",
        "repo": str(repo),
        "action": action,
        "frameworks": proj["frameworks"],
        "hardware": hw["profile"],
        "gpu": hw["gpus"][0]["name"] if hw["has_gpu"] else None,
    })

    results: list[dict] = []

    if action in ("audit", "suite"):
        emit({"type": "sc_log", "text": f"Running built-in read-only smart contract audit on {repo.name}…"})
        aud = builtin_sc_audit(repo)
        results.append(aud)
        emit({"type": "sc_result", "result": aud})

    if action in ("fuzz", "suite"):
        if "foundry" in proj["frameworks"] or action == "fuzz":
            emit({"type": "sc_log", "text": f"Running Foundry fuzzing ({fuzz_runs} runs, {hw['profile']['workers']} CPU threads)…"})
            fz = run_forge_fuzz(repo, fuzz_runs=fuzz_runs, match_test=match_test, match_contract=match_contract, seed=seed)
            results.append(fz)
            emit({"type": "sc_result", "result": fz})

    if action in ("invariant", "suite"):
        if proj["invariant_tests"] or action == "invariant":
            emit({"type": "sc_log", "text": f"Running Foundry invariant suite ({fuzz_runs} runs)…"})
            inv = run_forge_fuzz(repo, fuzz_runs=fuzz_runs, match_test=match_test, match_contract=match_contract, seed=seed, invariant_only=True)
            results.append(inv)
            emit({"type": "sc_result", "result": inv})

    if action in ("slither", "aderyn", "halmos", "echidna", "medusa"):
        emit({"type": "sc_log", "text": f"Running {action} on {repo.name}…"})
        ext = run_external_analyzer(repo, action)
        results.append(ext)
        emit({"type": "sc_result", "result": ext})
    elif action == "suite":
        for ext_tool in ("slither", "aderyn", "halmos"):
            if shutil.which(ext_tool):
                emit({"type": "sc_log", "text": f"Running installed analyzer {ext_tool}…"})
                ext = run_external_analyzer(repo, ext_tool)
                results.append(ext)
                emit({"type": "sc_result", "result": ext})

    secs = round(time.time() - t0, 2)
    bundle = {
        "repo": str(repo),
        "action": action,
        "when": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "secs": secs,
        "hardware": hw,
        "project": proj,
        "results": results,
    }
    digest = hashlib.sha256(json.dumps(bundle, sort_keys=True, default=str).encode()).hexdigest()
    bundle["receipt_digest"] = digest
    out_dir = data_dir / "sc_runs"
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / f"{digest[:16]}.json.tmp"
    tmp.write_text(json.dumps(bundle, indent=1, ensure_ascii=False, default=str))
    os.replace(tmp, out_dir / f"{digest[:16]}.json")

    emit({"type": "sc_done", "receipt_digest": digest, "secs": secs, "count": len(results)})
    return bundle
