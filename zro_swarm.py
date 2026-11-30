"""Zro async swarm engine — parallel reasoning, Anti Convergence protocol, and evidence ledger.

Implements:
- AsyncTaskManager: non-blocking background sub-agent pool with isolated contexts, live steering,
  status inspection, and parallel fan-out/gather barriers.
- SwarmLedger: append-only SHA-256 hash-chained event ledger, claim projection, 12 ordered proof
  gates, proof levels (RED / YELLOW / GREEN / STALE), and canonical trace receipts.
- AntiConvergenceEngine: staged multi-agent deliberation preserving independent inquiry:
    C1  Isolated parallel formation (strict barrier before any peer exposure)
    C2  Perspective persistence (stable analytical role per crew member)
    C3  Bounded, recorded partial peer exposure (declared sparse matrix + byte caps)
    C4  Within-round vote concealment (parallel digest-bound review, hidden peer votes)
    C5  Preserved dissent (objection map + echo/duplicate correlation detectors)
    C6  Evidence separation (structured claims with observation/impact/disposition vocabulary)
    C7  Fail-closed promotion (unresolved objections block draft handoff; claims preserved)
    C8  Human authority (terminal state is ready_for_human or blocked, never autonomous truth)
"""
from __future__ import annotations

import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable

PROTOCOL_VERSION = "zro-ac-v1"
RECEIPT_VERSION = "1.0"
ZERO_HASH = "0" * 64

MAX_TASK_BYTES = 6000
MAX_REPLY_BYTES = 2400

WORKERS = ("neon", "claude", "grok", "gpt")

# C2: Persistent analytical perspectives mapped onto the Zro crew
PERSPECTIVES = {
    "neon": {
        "role": "Builder & Mechanism Explorer",
        "focus": (
            "Develop concrete mechanisms, exploit/failure paths, exact file:line locations, "
            "alternate code paths, and actionable candidate fixes."
        ),
    },
    "claude": {
        "role": "Framer & Invariant Analyst",
        "focus": (
            "Define scope, trust boundaries, security invariants, actor/authority models, "
            "implicit assumptions, and explicit exclusions."
        ),
    },
    "grok": {
        "role": "Skeptic & Falsifier",
        "focus": (
            "Construct counterexamples, reachability blockers, false-positive traps, "
            "and concrete reasons why a candidate theory or fix may be wrong or incomplete."
        ),
    },
    "gpt": {
        "role": "Verifier & Impact Auditor",
        "focus": (
            "Separate source-observed facts from model leads, specify deterministic reproduction "
            "steps and negative controls, and bound real-world abuse impact without overclaiming."
        ),
    },
}

# C3: Declared directed exposure matrices for peer comparison (destination -> visible origins)
# Self-origin is always included; cross-agent edges determine communication density.
EXPOSURE_MATRICES = {
    "sparse_ring": {
        "description": "Sparse directed ring (4/12 cross-agent edges, 33.3% density)",
        "density": "4/12 (33.3%)",
        "matrix": {
            "neon": ["neon", "gpt"],
            "claude": ["claude", "neon"],
            "grok": ["grok", "claude"],
            "gpt": ["gpt", "grok"],
        },
    },
    "partial_pair": {
        "description": "Partial two-peer exposure (8/12 cross-agent edges, 66.7% density)",
        "density": "8/12 (66.7%)",
        "matrix": {
            "neon": ["neon", "claude", "gpt"],
            "claude": ["claude", "neon", "grok"],
            "grok": ["grok", "claude", "gpt"],
            "gpt": ["gpt", "grok", "neon"],
        },
    },
    "full": {
        "description": "Full sharing control (12/12 cross-agent edges, 100% density)",
        "density": "12/12 (100%)",
        "matrix": {w: list(WORKERS) for w in WORKERS},
    },
}

# 12 ordered proof gates (Anti Convergence §3.5)
ORDERED_GATES = (
    "Scope Admission",
    "Surface Mapping",
    "Invariant Definition",
    "Actor and Authority Model",
    "Reachability",
    "Exploit Chain",
    "Local Proof",
    "Falsification and Controls",
    "Novelty and Duplicate Analysis",
    "Impact and Economics",
    "Reportability",
    "Final QC and Packaging",
)

OBSERVATION_VOCAB = (
    "Model lead",
    "Source-observed",
    "Author-reported, not rerun",
    "Local reproduction demonstrated",
    "External corroboration established",
)

IMPACT_VOCAB = (
    "Unsupported",
    "Conditional mechanism",
    "Bounded impact supported",
    "Broad impact unverified",
)


def json_det(obj) -> str:
    """Canonical sorted-key, compact UTF-8 JSON encoding."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha256_hex(data: str | bytes) -> str:
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(raw).hexdigest()


def clip_bytes(text: str, limit: int) -> str:
    """Trim UTF-8 text safely to at most `limit` bytes."""
    raw = text.encode("utf-8")
    if len(raw) <= limit:
        return text
    return raw[: max(0, limit - 12)].decode("utf-8", errors="ignore").rstrip() + "\n[truncated]"


# ---------------------------------------------------------------- Correlated-output detectors
_WS_RE = re.compile(r"\s+")
_TOK_RE = re.compile(r"\w+", re.UNICODE)


def _norm_ws(text: str) -> str:
    return _WS_RE.sub(" ", text.casefold()).strip()


def _tokens(text: str) -> tuple[str, ...]:
    return tuple(_TOK_RE.findall(text.casefold()))


def detect_review_anomalies(draft: str, reviews: dict[str, dict]) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Build the objection map O_r with echo and duplicate-rationale detectors.

    reviews: {worker: {"verdict": "accept"|"revise", "rationale": str}}
    Returns: (objections_map, detector_hits)
      - Explicit revise votes keep the reviewer's rationale.
      - Echo takes precedence over duplicate detection.
      - Duplicate rule: >=3 accepting reviewers sharing the exact same >=8-token sequence.
    """
    draft_ws = _norm_ws(draft)
    explicit: dict[str, str] = {}
    echo_hits: list[str] = []
    token_groups: dict[tuple[str, ...], list[str]] = {}

    for worker, rev in reviews.items():
        verdict = rev.get("verdict", "revise")
        rationale = (rev.get("rationale") or "").strip()
        if verdict != "accept":
            explicit[worker] = rationale or "Requested revision without detailed rationale."
            continue
        if draft_ws and _norm_ws(rationale) == draft_ws:
            echo_hits.append(worker)
            continue
        toks = _tokens(rationale)
        if len(toks) >= 8:
            token_groups.setdefault(toks, []).append(worker)

    dup_hits: list[str] = []
    for toks, group in token_groups.items():
        if len(group) >= 3:
            dup_hits.extend(group)

    objections: dict[str, str] = dict(explicit)
    for w in echo_hits:
        objections[w] = "SyntheticEcho: accepting rationale echoed the draft text verbatim."
    for w in dup_hits:
        if w not in objections:
            objections[w] = "SyntheticDuplicate: >=3 accepting reviewers returned an identical rationale."

    return objections, {"echo": sorted(echo_hits), "duplicate": sorted(set(dup_hits))}


# ---------------------------------------------------------------- Claim extraction
_CLAIM_LINE_RE = re.compile(
    r"^\s*(?:[-*]\s*)?CLAIM\s*[:|]\s*(.+)$", re.IGNORECASE | re.MULTILINE
)


def parse_claims(text: str, author: str, existing: dict[str, dict]) -> list[dict]:
    """Extract structured candidate claims from a worker output without erasing prior claims."""
    added = []
    for m in _CLAIM_LINE_RE.finditer(text):
        raw = m.group(1).strip()
        parts = [p.strip() for p in raw.split("|")]
        title = parts[0][:140] if parts else raw[:140]
        if not title:
            continue
        loc = parts[1][:120] if len(parts) > 1 else "unspecified"
        obs = parts[2][:60] if len(parts) > 2 else "Model lead"
        imp = parts[3][:60] if len(parts) > 3 else "Conditional mechanism"
        if obs not in OBSERVATION_VOCAB:
            obs = "Source-observed" if ":" in loc and any(c.isdigit() for c in loc) else "Model lead"
        if imp not in IMPACT_VOCAB:
            imp = "Conditional mechanism"
        key = sha256_hex(f"{title.casefold()}|{loc.casefold()}")[:10]
        cid = f"CLM-{key}"
        if cid not in existing:
            claim = {
                "id": cid,
                "title": title,
                "location": loc,
                "observation": obs,
                "impact": imp,
                "disposition": "Unresolved",
                "proposed_by": [author],
                "supports": [],
                "contradictions": [],
                "objections": [],
            }
            existing[cid] = claim
            added.append(claim)
        else:
            if author not in existing[cid]["proposed_by"]:
                existing[cid]["proposed_by"].append(author)
    return added


def parse_review_reply(text: str) -> tuple[str, str]:
    """Parse a reviewer's reply into (verdict in {'accept','revise'}, rationale)."""
    cleaned = text.strip()
    first = cleaned.splitlines()[0].strip() if cleaned else ""
    head = re.sub(r"^[*#\s`>-]+", "", first).upper()
    if head.startswith(("ACCEPT", "PASS", "APPROVE")):
        verdict = "accept"
    else:
        verdict = "revise"
    rationale = re.sub(r"^[*#\s`>-]*(ACCEPT|PASS|APPROVE|REVISE|BLOCK)\b[:\s-]*", "", cleaned, count=1, flags=re.I).strip()
    return verdict, (rationale or cleaned)


# ---------------------------------------------------------------- Hash-chained Evidence Ledger
class SwarmLedger:
    """Append-only SHA-256 hash-chained ledger with actor boundaries, claims, and 12 gates."""

    def __init__(self, case_id: str, emit: Callable[[dict], None] | None = None):
        self.case_id = case_id
        self.emit = emit
        self._lock = threading.Lock()
        self.events: list[dict] = []
        self.head = ZERO_HASH
        self.gates: dict[str, dict] = {
            name: {"index": i, "name": name, "status": "pending", "note": "", "actor": ""}
            for i, name in enumerate(ORDERED_GATES)
        }
        self.proof_level = "RED"
        self.claims: dict[str, dict] = {}

    def append(self, event_type: str, actor: str, payload: dict, request_id: str | None = None) -> dict:
        """Append a tamper-evident event. Enforces model: actor boundary."""
        privileged = {"evidence_admitted", "gate_passed", "proof_level_changed", "claim_linked"}
        if actor.startswith("model:") and event_type in privileged:
            raise PermissionError(f"Actor {actor!r} cannot mint privileged event {event_type!r}")
        with self._lock:
            seq = len(self.events) + 1
            req_id = request_id or f"req-{seq:04d}-{secrets.token_hex(3)}"
            prev = self.head
            digest = sha256_hex(json_det([self.case_id, seq, event_type, actor, req_id, payload, prev]))
            ev = {
                "seq": seq,
                "case_id": self.case_id,
                "ts": round(time.time(), 3),
                "type": event_type,
                "actor": actor,
                "request_id": req_id,
                "payload": payload,
                "prev_hash": prev,
                "hash": digest,
            }
            self.events.append(ev)
            self.head = digest
        if self.emit:
            self.emit({
                "type": "ledger",
                "seq": ev["seq"],
                "event": event_type,
                "actor": actor,
                "hash": digest[:12],
                "proof_level": self.proof_level,
                "summary": payload.get("summary") or event_type,
            })
        return ev

    def set_gate(self, gate_name: str, status: str, note: str = "", actor: str = "governor"):
        if gate_name not in self.gates:
            return
        if actor.startswith("model:"):
            raise PermissionError("Model actors cannot advance gates")
        with self._lock:
            g = self.gates[gate_name]
            g["status"] = status
            g["note"] = note[:160]
            g["actor"] = actor
            passed = sum(1 for x in self.gates.values() if x["status"] == "passed")
        self.append("gate_passed" if status == "passed" else "gate_updated", actor,
                    {"gate": gate_name, "status": status, "note": note[:160], "summary": f"gate {gate_name}: {status}"})
        if self.emit:
            self.emit({
                "type": "gate",
                "index": self.gates[gate_name]["index"],
                "name": gate_name,
                "status": status,
                "note": note[:160],
                "passed": passed,
                "total": len(ORDERED_GATES),
                "proof_level": self.proof_level,
            })

    def verify_chain(self) -> bool:
        """Verify internal hash chain integrity from h_0 to head."""
        prev = ZERO_HASH
        for ev in self.events:
            expected = sha256_hex(json_det([
                ev["case_id"], ev["seq"], ev["type"], ev["actor"],
                ev["request_id"], ev["payload"], prev,
            ]))
            if expected != ev["hash"] or ev["prev_hash"] != prev:
                return False
            prev = ev["hash"]
        return prev == self.head

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "case_id": self.case_id,
                "head": self.head,
                "proof_level": self.proof_level,
                "gates": [dict(self.gates[g]) for g in ORDERED_GATES],
                "gates_passed": sum(1 for g in self.gates.values() if g["status"] == "passed"),
                "claims": list(self.claims.values()),
                "events": list(self.events),
            }


# ---------------------------------------------------------------- Async Sub-Agent & Worker Pool
class AsyncTaskManager:
    """Non-blocking concurrent worker & sub-agent pool with isolated contexts and live steering."""

    def __init__(self, max_workers: int = 8, max_subagents: int = 4):
        self._pool = concurrent.futures.ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="zro-async")
        self._sub_sem = threading.BoundedSemaphore(max_subagents)
        self._lock = threading.Lock()
        self._tasks: dict[str, dict] = {}
        self._futures: dict[str, concurrent.futures.Future] = {}

    def spawn(self, agent: str, ask: str, runner: Callable[[list[str]], dict], kind: str = "subagent") -> str:
        """Spawn a non-blocking background task and return its task_id immediately."""
        tid = f"zro-{secrets.token_hex(4)}"
        rec = {
            "id": tid,
            "agent": agent,
            "kind": kind,
            "ask": ask[:300],
            "status": "queued",
            "steers": [],
            "created_at": time.time(),
            "started_at": None,
            "finished_at": None,
            "result": None,
            "error": None,
        }
        with self._lock:
            self._tasks[tid] = rec
            if len(self._tasks) > 80:
                oldest = sorted(self._tasks, key=lambda k: self._tasks[k]["created_at"])[:-60]
                for k in oldest:
                    if self._tasks[k]["status"] in ("done", "error"):
                        self._tasks.pop(k, None)
                        self._futures.pop(k, None)

        def _exec():
            with self._lock:
                rec["status"] = "running"
                rec["started_at"] = time.time()
                steers = list(rec["steers"])
            try:
                out = runner(steers)
                with self._lock:
                    rec["result"] = out
                    rec["status"] = "done"
                    rec["finished_at"] = time.time()
                return out
            except Exception as e:
                with self._lock:
                    rec["error"] = str(e)
                    rec["status"] = "error"
                    rec["finished_at"] = time.time()
                raise

        fut = self._pool.submit(_exec)
        with self._lock:
            self._futures[tid] = fut
        return tid

    def steer(self, task_id: str, instruction: str) -> dict | None:
        """Attach a live steering instruction to a task."""
        with self._lock:
            rec = self._tasks.get(task_id)
            if not rec:
                return None
            rec["steers"].append(instruction.strip()[:500])
            return dict(rec)

    def check(self, task_id: str) -> dict | None:
        with self._lock:
            rec = self._tasks.get(task_id)
            return dict(rec) if rec else None

    def collect(self, task_id: str, timeout: float = 300.0) -> dict:
        with self._lock:
            fut = self._futures.get(task_id)
        if not fut:
            raise KeyError(f"unknown task {task_id}")
        return fut.result(timeout=timeout)

    def list_tasks(self, limit: int = 20) -> list[dict]:
        with self._lock:
            rows = sorted(self._tasks.values(), key=lambda r: -r["created_at"])[:limit]
            return [{
                "id": r["id"],
                "agent": r["agent"],
                "kind": r["kind"],
                "ask": r["ask"],
                "status": r["status"],
                "steers": list(r["steers"]),
                "secs": round((r["finished_at"] or time.time()) - r["created_at"], 1),
                "preview": (r["result"] or {}).get("text", "")[:140] if isinstance(r["result"], dict) else "",
                "error": r["error"],
            } for r in rows]

    def acquire_subagent(self) -> bool:
        return self._sub_sem.acquire(blocking=False)

    def release_subagent(self):
        self._sub_sem.release()

    def gather_parallel(
        self,
        specs: dict[str, Callable[[], dict]],
        on_start: Callable[[str], None] | None = None,
        on_done: Callable[[str, dict | None, Exception | None], None] | None = None,
    ) -> dict[str, dict]:
        """Execute isolated worker callables concurrently under a barrier.

        Returns {worker_key: {"ok": bool, "data": dict|None, "error": str|None, "secs": float}}.
        """
        results: dict[str, dict] = {}
        futs: dict[concurrent.futures.Future, tuple[str, float]] = {}

        for key, fn in specs.items():
            if on_start:
                on_start(key)
            t0 = time.time()
            futs[self._pool.submit(fn)] = (key, t0)

        for fut in concurrent.futures.as_completed(futs):
            key, t0 = futs[fut]
            secs = round(time.time() - t0, 1)
            try:
                data = fut.result()
                results[key] = {"ok": True, "data": data, "error": None, "secs": secs}
                if on_done:
                    on_done(key, data, None)
            except Exception as e:
                results[key] = {"ok": False, "data": None, "error": str(e), "secs": secs}
                if on_done:
                    on_done(key, None, e)

        return results


# ---------------------------------------------------------------- Anti Convergence Swarm Runner
def _stage_prompt_proposal(
    worker: str,
    name: str,
    task: str,
    context_block: str,
    hunt: bool,
    directive: str = "",
    turbo: bool = False,
) -> str:
    p = PERSPECTIVES[worker]
    claim_fmt = (
        "List concrete candidate findings using lines formatted as:\n"
        "CLAIM: <short title> | <file:line or component> | <Model lead or Source-observed> | <Conditional mechanism or Bounded impact supported>\n"
        "Separate observed source facts from hypotheses. Never fabricate file paths or line numbers."
    ) if hunt else (
        "If you identify concrete defects or risks, tag them as:\n"
        "CLAIM: <short title> | <component> | <Model lead or Source-observed> | <Conditional mechanism>"
    )
    dir_blk = f"Jev router command for you:\n{directive}\n\n" if directive else ""
    tool_rule = (
        "ANTIGRAVITY TURBO MODE: You have full autonomous tool access in the working directory. "
        "Inspect files, run tests/fuzzers, verify hypotheses directly, and report concrete verified results (max 320 words)."
        if turbo else
        f"Write your independent analysis from your {p['role']} perspective (max 240 words, plain text, no tool use)."
    )
    return (
        f"You are {name}, persistent analytical perspective: {p['role']}.\n"
        f"Your responsibility: {p['focus']}\n"
        f"STAGE: ISOLATED PROPOSAL FORMATION (C1). You are working independently before any peer exposure.\n\n"
        f"{dir_blk}"
        f"{context_block}"
        f"Operator task:\n{clip_bytes(task, MAX_TASK_BYTES)}\n\n"
        f"{tool_rule}\n"
        f"{claim_fmt}"
    )


def _stage_prompt_compare(
    worker: str,
    name: str,
    task: str,
    visible_proposals: dict[str, str],
    names: dict[str, str],
    hunt: bool,
) -> str:
    p = PERSPECTIVES[worker]
    peers_txt = "\n\n".join(
        f"[{names[k]} ({PERSPECTIVES[k]['role']})]:\n{clip_bytes(txt, MAX_REPLY_BYTES)}"
        for k, txt in visible_proposals.items()
    )
    extra = (
        "Highlight contradictions, missing negative controls, reachability blockers, and any surviving high-signal claims."
        if hunt else
        "Highlight what your peers got right, what contradicts your analysis, and what must not be lost in synthesis."
    )
    return (
        f"You are {name}, persistent analytical perspective: {p['role']}.\n"
        f"STAGE: BOUNDED PEER COMPARISON (C3). You see ONLY your assigned subset of peer proposals.\n\n"
        f"Task:\n{clip_bytes(task, 1600)}\n\n"
        f"Assigned proposals:\n{peers_txt}\n\n"
        f"{extra} Keep it sharp (max 180 words, plain text, no tool use)."
    )


def _stage_prompt_draft(
    task: str,
    proposals: dict[str, str],
    comparisons: dict[str, str],
    claims: list[dict],
    subs_text: str,
    context_block: str,
    names: dict[str, str],
    hunt: bool,
    prior_draft: str = "",
    objections: dict[str, str] | None = None,
) -> str:
    props_txt = "\n\n".join(f"[{names[k]} · {PERSPECTIVES[k]['role']}]:\n{clip_bytes(v, 1400)}" for k, v in proposals.items())
    comps_txt = "\n\n".join(f"[{names[k]} comparison]:\n{clip_bytes(v, 900)}" for k, v in comparisons.items())
    claims_txt = "\n".join(
        f"- {c['id']}: {c['title']} ({c['location']}) [{c['observation']} · {c['impact']}]"
        for c in claims[:12]
    ) or "(no structured claims extracted)"
    if prior_draft and objections:
        obj_txt = "\n".join(f"- {names.get(k, k)}: {v}" for k, v in objections.items())
        return (
            f"You are Zro, Lead Synthesizer. STAGE: BOUNDED REVISION (D_2, full-sharing).\n"
            f"Address every reviewer objection below without erasing valid minority hypotheses or overclaiming proof.\n\n"
            f"Task:\n{clip_bytes(task, 1600)}\n\n"
            f"Previous draft (D_1):\n{clip_bytes(prior_draft, 2200)}\n\n"
            f"Preserved reviewer objections (O_1):\n{obj_txt}\n\n"
            f"Candidate claims:\n{claims_txt}\n\n"
            f"{subs_text}"
            f"Produce the revised draft D_2 (max 340 words, plain text, no tool use). "
            f"Clearly separate source-observed facts, unverified leads, and open uncertainties for human review."
        )
    hunt_rule = (
        "Structure the draft for a human security researcher: "
        "(1) Top candidate findings with claim IDs, locations, and evidence status, "
        "(2) Key blockers / falsification checks / negative controls needed before any proof claim, "
        "(3) Recommended next verification steps. Never claim autonomous confirmation or permission to exploit."
        if hunt else
        "Synthesize the strongest answer/fix incorporating the crew's diverse perspectives, preserving important caveats and dissent."
    )
    return (
        f"You are Zro, Lead Synthesizer. STAGE: SYNTHESIS DRAFT (D_1, full-sharing).\n\n"
        f"{context_block}"
        f"Task:\n{clip_bytes(task, 2000)}\n\n"
        f"Independent proposals:\n{props_txt}\n\n"
        f"Bounded comparisons:\n{comps_txt}\n\n"
        f"Candidate claims:\n{claims_txt}\n\n"
        f"{subs_text}"
        f"{hunt_rule} Max 340 words, plain text, no tool use."
    )


def _stage_prompt_review(
    worker: str,
    name: str,
    task: str,
    draft: str,
    draft_digest: str,
    round_num: int,
    own_proposal: str,
    prior_objections: dict[str, str] | None,
    names: dict[str, str],
    hunt: bool,
) -> str:
    p = PERSPECTIVES[worker]
    prior_txt = ""
    if prior_objections:
        prior_txt = "Prior round objections (O_1) that this revision had to resolve:\n" + "\n".join(
            f"- {names.get(k, k)}: {v}" for k, v in prior_objections.items()
        ) + "\n\n"
    criteria = (
        "Check whether the draft overclaims unverified impact, drops a valid minority bug hypothesis, "
        "confuses model leads with source-observed facts, or ignores a blocker."
        if hunt else
        "Check correctness, completeness, and whether any critical risk or objection was glossed over."
    )
    return (
        f"You are {name}, persistent analytical perspective: {p['role']}.\n"
        f"STAGE: CONCEALED REVIEW ROUND {round_num} (C4). Peer votes in this round are hidden.\n"
        f"Draft digest: sha256:{draft_digest}\n\n"
        f"Task:\n{clip_bytes(task, 1400)}\n\n"
        f"Your original proposal (memory):\n{clip_bytes(own_proposal, 900)}\n\n"
        f"{prior_txt}"
        f"Draft to review (D_{round_num}):\n{clip_bytes(draft, 2400)}\n\n"
        f"{criteria}\n"
        f"Start your reply with ACCEPT or REVISE, followed by a concise original rationale (max 110 words, "
        f"plain text, no tool use; do NOT copy the draft verbatim)."
    )


def save_receipt(data_dir: Path, receipt: dict) -> Path:
    d = data_dir / "runs"
    d.mkdir(parents=True, exist_ok=True)
    rid = receipt["receipt_digest"][:16]
    tmp = d / f"{rid}.json.tmp"
    tmp.write_text(json.dumps(receipt, indent=1, ensure_ascii=False))
    final = d / f"{rid}.json"
    os.replace(tmp, final)
    return final


def list_receipts(data_dir: Path, limit: int = 25) -> list[dict]:
    d = data_dir / "runs"
    if not d.is_dir():
        return []
    out = []
    for p in sorted(d.glob("*.json"), key=lambda x: -x.stat().st_mtime)[:limit]:
        try:
            r = json.loads(p.read_text())
            out.append({
                "id": p.stem,
                "case_id": r.get("case_id", ""),
                "mode": r.get("mode", "delegate"),
                "outcome": r.get("outcome", ""),
                "proof_level": r.get("proof_level", "RED"),
                "gates_passed": r.get("gates_passed", 0),
                "claims_count": len(r.get("claims", [])),
                "receipt_digest": r.get("receipt_digest", ""),
                "task": (r.get("task") or "")[:120],
                "when": r.get("when", ""),
                "secs": r.get("secs", 0),
            })
        except (OSError, ValueError):
            continue
    return out


def load_receipt(data_dir: Path, rid: str) -> dict | None:
    if not re.fullmatch(r"[a-f0-9]{8,64}", rid or ""):
        return None
    p = data_dir / "runs" / f"{rid}.json"
    return json.loads(p.read_text()) if p.is_file() else None


def run_swarm_protocol(
    *,
    task: str,
    mode: str,
    lead: str,
    names: dict[str, str],
    vias: dict[str, str],
    context_block: str,
    surface_info: dict | None,
    call_cli: Callable[[str, str], dict],
    task_mgr: AsyncTaskManager,
    emit: Callable[[dict], None],
    get_injected: Callable[[str], str],
    get_all_subs: Callable[[], str],
    remember: Callable[[str, str, str], None],
    mark_done: Callable[[str], None],
    set_draft: Callable[[str], None],
    data_dir: Path,
    topology: str = "sparse_ring",
    dispatch_directives: dict[str, str] | None = None,
    jev_route: dict | None = None,
    turbo: bool = False,
) -> dict:
    """Execute the full async Anti Convergence Zro swarm protocol.

    Returns a rich result dict suitable for SSE completion, Obsidian vault export, and receipt storage.
    """
    t0 = time.time()
    hunt = (mode == "hunt")
    case_id = f"case-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}"
    ledger = SwarmLedger(case_id=case_id, emit=emit)
    topo_cfg = EXPOSURE_MATRICES.get(topology, EXPOSURE_MATRICES["sparse_ring"])
    matrix = topo_cfg["matrix"]
    steps: list[dict] = []

    emit({"type": "route_stage", "stage": "preflight", "mode": mode, "topology": topology, "density": topo_cfg["density"]})
    ledger.append("case_seeded", "governor", {
        "mode": mode,
        "execution_mode": "antigravity_turbo" if turbo else "sandboxed",
        "protocol": PROTOCOL_VERSION,
        "topology": topology,
        "density": topo_cfg["density"],
        "task_digest": sha256_hex(task),
        "summary": f"case seeded ({'⚡ AntiGravity TURBO' if turbo else mode} · {topo_cfg['density']})",
    })
    ledger.set_gate("Scope Admission", "passed", "Operator-submitted task admitted under local read-only bounds")
    if surface_info:
        ledger.set_gate("Surface Mapping", "passed", surface_info.get("summary", "Read-only surface mapped")[:140])
    else:
        ledger.set_gate("Surface Mapping", "active", "Text-only task (no local repo surface scanned)")

    if jev_route:
        ledger.append("jev_dispatch", "governor", {
            "source": jev_route.get("source", ""),
            "model": jev_route.get("model", ""),
            "topology": topology,
            "rationale": jev_route.get("rationale", ""),
            "summary": f"Jev routed ({jev_route.get('source', 'jev')}) → {topology}",
        })

    remember("zro", "User", task)

    # ---------------- STAGE 1: ISOLATED PARALLEL FORMATION (C1) ----------------
    emit({"type": "route_stage", "stage": "propose"})
    emit({"type": "status", "agent": "zro", "anim": "ponder",
          "label": "Parallel formation (C1)", "sub": f"All 4 crew thinking independently · {topo_cfg['density']}"})

    prop_specs = {}
    prop_brief_digests = {}
    directives = dispatch_directives or {}
    for w in WORKERS:
        inj = get_injected(w)
        p_txt = _stage_prompt_proposal(w, names[w], task, context_block + inj, hunt, directive=directives.get(w, ""), turbo=turbo)
        prop_brief_digests[w] = sha256_hex(p_txt)
        prop_specs[w] = (lambda w_=w, p_=p_txt: call_cli(w_, p_))

    def _on_prop_start(w: str):
        emit({"type": "status", "agent": w, "anim": "typing-fast", "fallback": "work",
              "label": f"{names[w]} · {PERSPECTIVES[w]['role'].split('&')[0].strip()}", "sub": f"Isolated proposal · {vias[w]}"})

    def _on_prop_done(w: str, data: dict | None, err: Exception | None):
        if data:
            txt = data["text"].strip()
            remember(w, "Task (isolated)", task[:500])
            remember(w, names[w], txt)
            emit({"type": "agent_note", "agent": w, "stage": "proposal", "text": txt})
        elif err:
            emit({"type": "note", "text": f"{names[w]} proposal failed: {err}"})

    prop_res = task_mgr.gather_parallel(prop_specs, on_start=_on_prop_start, on_done=_on_prop_done)

    proposals: dict[str, str] = {}
    for w in WORKERS:
        r = prop_res[w]
        if r["ok"] and r["data"]:
            txt = r["data"]["text"].strip()
            proposals[w] = txt
            steps.append({"agent": w, "kind": "proposal", "text": txt})
            new_claims = parse_claims(txt, names[w], ledger.claims)
            ledger.append("proposal_recorded", f"model:{w}", {
                "worker": w,
                "role": PERSPECTIVES[w]["role"],
                "brief_digest": prop_brief_digests[w],
                "reply_digest": sha256_hex(txt),
                "claims_extracted": len(new_claims),
                "secs": r["secs"],
                "summary": f"{names[w]} isolated proposal ({r['secs']}s)",
            })
        else:
            ledger.append("worker_aborted", "governor", {
                "worker": w, "stage": "proposal", "error": r["error"],
                "summary": f"{names[w]} aborted in proposal",
            })

    if len(proposals) < 2:
        raise RuntimeError("Fewer than 2 crew workers completed isolated proposals; aborting swarm run.")

    ledger.set_gate("Invariant Definition", "passed" if "claude" in proposals else "active",
                    f"{names['claude']} invariant framing recorded" if "claude" in proposals else "Framer unavailable")
    if hunt:
        ledger.set_gate("Actor and Authority Model", "active", "Candidate actor/trust boundaries proposed; awaiting verification")

    # ---------------- STAGE 2: BOUNDED PARTIAL PEER EXPOSURE & COMPARISON (C3) ----------------
    emit({"type": "route_stage", "stage": "compare"})
    realized_matrix = {w: [o for o in matrix[w] if o in proposals] for w in proposals}
    ledger.append("exposure_declared", "governor", {
        "topology": topology,
        "declared_density": topo_cfg["density"],
        "max_reply_bytes": MAX_REPLY_BYTES,
        "realized_matrix": realized_matrix,
        "summary": f"bounded exposure {topo_cfg['density']} recorded",
    })
    emit({"type": "status", "agent": "zro", "anim": "work",
          "label": f"Sparse comparison ({topo_cfg['density']})", "sub": "Bounded partial peer exposure (C3)"})

    comp_specs = {}
    comp_brief_digests = {}
    for w in proposals:
        vis = {o: proposals[o] for o in realized_matrix[w]}
        inj = get_injected(w)
        c_txt = _stage_prompt_compare(w, names[w], task, vis, names, hunt) + ("\n\n" + inj if inj else "")
        comp_brief_digests[w] = sha256_hex(c_txt)
        comp_specs[w] = (lambda w_=w, p_=c_txt: call_cli(w_, p_))

    def _on_comp_start(w: str):
        peers = [names[o] for o in realized_matrix[w] if o != w]
        emit({"type": "status", "agent": w, "anim": "reading-docs", "fallback": "work",
              "label": f"{names[w]} comparing", "sub": f"Sees: {', '.join(peers) or 'self only'}"})

    def _on_comp_done(w: str, data: dict | None, err: Exception | None):
        if data:
            txt = data["text"].strip()
            remember(w, f"{names[w]} comparison", txt)
            emit({"type": "dm", "from": w, "to": "zro", "text": f"Comparison ({PERSPECTIVES[w]['role'].split('&')[0].strip()}): {txt[:180]}"})
        elif err:
            emit({"type": "note", "text": f"{names[w]} comparison failed: {err}"})

    comp_res = task_mgr.gather_parallel(comp_specs, on_start=_on_comp_start, on_done=_on_comp_done)

    comparisons: dict[str, str] = {}
    for w in proposals:
        r = comp_res[w]
        if r["ok"] and r["data"]:
            txt = r["data"]["text"].strip()
            comparisons[w] = txt
            steps.append({"agent": w, "kind": "compare", "text": txt})
            parse_claims(txt, names[w], ledger.claims)
            ledger.append("comparison_recorded", f"model:{w}", {
                "worker": w,
                "visible_origins": realized_matrix[w],
                "brief_digest": comp_brief_digests[w],
                "reply_digest": sha256_hex(txt),
                "secs": r["secs"],
                "summary": f"{names[w]} bounded comparison ({r['secs']}s)",
            })

    if ledger.claims:
        emit({"type": "claims", "claims": list(ledger.claims.values())})

    # ---------------- STAGE 3: LEAD SYNTHESIS DRAFT D_1 (FULL-SHARING, LABELED) ----------------
    emit({"type": "route_stage", "stage": "draft"})
    emit({"type": "status", "agent": "zro", "anim": "work",
          "label": "Zro is synthesizing D_1", "sub": "Full-sharing synthesis · digest-bound"})

    d1_prompt = _stage_prompt_draft(
        task, proposals, comparisons, list(ledger.claims.values()),
        get_all_subs(), context_block, names, hunt,
    )
    d1_out = call_cli(lead, d1_prompt)
    draft_1 = d1_out["text"].strip()
    d1_digest = sha256_hex(draft_1)
    set_draft(draft_1)
    steps.append({"agent": "zro", "kind": "draft", "text": draft_1})
    ledger.append("draft_created", f"model:{lead}", {
        "round": 1,
        "sharing": "full",
        "draft_digest": d1_digest,
        "model": d1_out["model"],
        "summary": f"draft D_1 sha256:{d1_digest[:10]}",
    })

    # ---------------- STAGE 4: CONCEALED PARALLEL REVIEW ROUND 1 (C4) ----------------
    def _run_review_round(round_num: int, draft_text: str, draft_digest: str, prior_obj: dict[str, str] | None):
        emit({"type": "route_stage", "stage": f"review_{round_num}"})
        emit({"type": "status", "agent": "zro", "anim": "waiting-on-agent", "fallback": "ponder",
              "label": f"Concealed review R{round_num} (C4)", "sub": f"Digest sha256:{draft_digest[:10]} · hidden peer votes"})
        rev_specs = {}
        rev_digests = {}
        for w in proposals:
            inj = get_injected(w)
            rp = _stage_prompt_review(
                w, names[w], task, draft_text, draft_digest, round_num,
                proposals[w], prior_obj, names, hunt,
            ) + ("\n\n" + inj if inj else "")
            rev_digests[w] = sha256_hex(rp)
            rev_specs[w] = (lambda w_=w, p_=rp: call_cli(w_, p_))

        def _on_rev_start(w: str):
            emit({"type": "status", "agent": w, "anim": "reviewing", "fallback": "work",
                  "label": f"{names[w]} reviewing R{round_num}", "sub": f"Hidden vote · {vias[w]}"})

        def _on_rev_done(w: str, data: dict | None, err: Exception | None):
            if data:
                verdict, rationale = parse_review_reply(data["text"])
                ui_verdict = "pass" if verdict == "accept" else "revise"
                remember(w, f"Review R{round_num} ({draft_digest[:8]})", data["text"].strip())
                emit({"type": "agent_note", "agent": w, "stage": f"review_{round_num}",
                      "text": data["text"].strip(), "verdict": ui_verdict})
                mark_done(w)
            elif err:
                emit({"type": "note", "text": f"{names[w]} review R{round_num} failed: {err}"})

        rev_res = task_mgr.gather_parallel(rev_specs, on_start=_on_rev_start, on_done=_on_rev_done)
        parsed: dict[str, dict] = {}
        for w in proposals:
            r = rev_res[w]
            if r["ok"] and r["data"]:
                verdict, rationale = parse_review_reply(r["data"]["text"])
                parsed[w] = {
                    "verdict": verdict,
                    "rationale": rationale,
                    "raw": r["data"]["text"].strip(),
                    "brief_digest": rev_digests[w],
                    "secs": r["secs"],
                }
                steps.append({
                    "agent": w, "kind": "review",
                    "text": f"[R{round_num}] {r['data']['text'].strip()}",
                    "verdict": "pass" if verdict == "accept" else "revise",
                })
                ledger.append("review_recorded", f"model:{w}", {
                    "round": round_num,
                    "worker": w,
                    "draft_digest": draft_digest,
                    "verdict": verdict,
                    "reply_digest": sha256_hex(r["data"]["text"]),
                    "secs": r["secs"],
                    "summary": f"{names[w]} R{round_num}: {verdict.upper()}",
                })
            else:
                parsed[w] = {"verdict": "revise", "rationale": f"Reviewer failed: {r['error']}", "raw": "", "secs": r["secs"]}
                ledger.append("worker_aborted", "governor", {
                    "worker": w, "stage": f"review_{round_num}", "error": r["error"],
                    "summary": f"{names[w]} aborted in review R{round_num}",
                })

        objections, det_hits = detect_review_anomalies(draft_text, parsed)
        if det_hits["echo"] or det_hits["duplicate"]:
            ledger.append("anomaly_detected", "governor", {
                "round": round_num, "hits": det_hits,
                "summary": f"detector flagged echo={len(det_hits['echo'])} dup={len(det_hits['duplicate'])}",
            })
            emit({"type": "note", "text": f"Anti Convergence detector flagged R{round_num}: echo={det_hits['echo']}, duplicate={det_hits['duplicate']}"})
        return parsed, objections, det_hits

    rev_1, obj_1, det_1 = _run_review_round(1, draft_1, d1_digest, None)

    draft_2 = None
    d2_digest = None
    rev_2 = None
    obj_2 = None
    det_2 = None
    final_draft = draft_1
    final_model = d1_out["model"]
    final_reviews = rev_1
    final_objections = obj_1

    # ---------------- STAGE 5: BOUNDED SINGLE REVISION & ROUND 2 REVIEW (C5, C7) ----------------
    if obj_1:
        emit({"type": "route_stage", "stage": "revise"})
        emit({"type": "status", "agent": "zro", "anim": "work",
              "label": f"Zro is revising ({len(obj_1)} objection{'s' if len(obj_1) != 1 else ''})",
              "sub": "Single bounded revision D_2 (C5)"})
        ledger.append("objections_preserved", "governor", {
            "round": 1,
            "objections": {names.get(k, k): v for k, v in obj_1.items()},
            "summary": f"{len(obj_1)} R1 objection(s) preserved for D_2",
        })
        d2_prompt = _stage_prompt_draft(
            task, proposals, comparisons, list(ledger.claims.values()),
            get_all_subs(), context_block, names, hunt,
            prior_draft=draft_1, objections=obj_1,
        )
        d2_out = call_cli(lead, d2_prompt)
        draft_2 = d2_out["text"].strip()
        d2_digest = sha256_hex(draft_2)
        set_draft(draft_2)
        steps.append({"agent": "zro", "kind": "revision", "text": draft_2})
        ledger.append("draft_created", f"model:{lead}", {
            "round": 2,
            "sharing": "full",
            "draft_digest": d2_digest,
            "model": d2_out["model"],
            "summary": f"revision D_2 sha256:{d2_digest[:10]}",
        })
        rev_2, obj_2, det_2 = _run_review_round(2, draft_2, d2_digest, obj_1)
        final_draft = draft_2
        final_model = d2_out["model"]
        final_reviews = rev_2
        final_objections = obj_2

    # ---------------- STAGE 6: FAIL-CLOSED HUMAN HANDOFF & CANONICAL RECEIPT (C7, C8) ----------------
    emit({"type": "route_stage", "stage": "handoff"})
    if not final_objections:
        outcome = "ready_for_human"
        ledger.set_gate("Falsification and Controls", "active", "Concealed review passed without objections; local proof still required")
        ledger.append("handoff_ready", "governor", {
            "outcome": outcome,
            "final_draft_digest": d2_digest or d1_digest,
            "summary": "ready_for_human (unanimous concealed review)",
        })
        display_text = (
            final_draft
            + f"\n\n— Zro Swarm ({mode} · {outcome} · receipt sha256:{{RECEIPT}} · proof: {ledger.proof_level}; human decision required)"
        )
    else:
        outcome = "blocked"
        ledger.append("handoff_blocked", "governor", {
            "outcome": outcome,
            "objections": {names.get(k, k): v for k, v in final_objections.items()},
            "claims_preserved": len(ledger.claims),
            "summary": f"BLOCKED ({len(final_objections)} unresolved objection(s); {len(ledger.claims)} claim(s) preserved)",
        })
        obj_lines = "\n".join(f"- **{names.get(k, k)}**: {v}" for k, v in final_objections.items())
        claim_lines = "\n".join(
            f"- `{c['id']}` {c['title']} (`{c['location']}` · {c['observation']} · {c['impact']})"
            for c in list(ledger.claims.values())[:10]
        )
        display_text = (
            f"BLOCKED (Fail-Closed Draft Handoff — {len(final_objections)} unresolved objection(s) after bounded revision).\n\n"
            f"Preserved Objections:\n{obj_lines}\n\n"
            + (f"Preserved Candidate Claims (not erased by draft block):\n{claim_lines}\n\n" if claim_lines else "")
            + f"Latest Unpromoted Draft (for human inspection only):\n{final_draft}\n\n"
            + f"— Zro Swarm ({mode} · BLOCKED · receipt sha256:{{RECEIPT}} · proof: {ledger.proof_level}; human decision required)"
        )

    secs = round(time.time() - t0, 1)
    snap = ledger.snapshot()

    trace_core = {
        "protocol_version": PROTOCOL_VERSION,
        "receipt_version": RECEIPT_VERSION,
        "case_id": case_id,
        "mode": mode,
        "execution_mode": "antigravity_turbo" if turbo else "sandboxed",
        "lead": lead,
        "task": task,
        "topology": topology,
        "density": topo_cfg["density"],
        "realized_matrix": realized_matrix,
        "proposals": proposals,
        "comparisons": comparisons,
        "draft_1": {"text": draft_1, "digest": d1_digest},
        "review_1": {"reviews": rev_1, "objections": obj_1, "detectors": det_1},
        "draft_2": {"text": draft_2, "digest": d2_digest} if draft_2 else None,
        "review_2": {"reviews": rev_2, "objections": obj_2, "detectors": det_2} if rev_2 else None,
        "outcome": outcome,
        "proof_level": ledger.proof_level,
        "gates_passed": snap["gates_passed"],
        "claims": snap["claims"],
        "ledger_head": snap["head"],
        "chain_valid": ledger.verify_chain(),
    }
    receipt_digest = sha256_hex(json_det(trace_core))
    receipt_record = {
        **trace_core,
        "receipt_digest": receipt_digest,
        "when": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "secs": secs,
        "gates": snap["gates"],
        "events": snap["events"],
    }
    save_receipt(data_dir, receipt_record)

    display_text = display_text.replace("{RECEIPT}", receipt_digest[:12])
    remember("zro", "Zro", display_text)

    route_summary = [
        {"agent": w, "verdict": "pass" if final_reviews[w]["verdict"] == "accept" else "revise"}
        for w in final_reviews
    ]
    emit({
        "type": "receipt",
        "case_id": case_id,
        "receipt_digest": receipt_digest,
        "outcome": outcome,
        "proof_level": ledger.proof_level,
        "gates_passed": snap["gates_passed"],
        "gates_total": len(ORDERED_GATES),
        "claims_count": len(snap["claims"]),
        "objections_count": len(final_objections),
        "chain_valid": receipt_record["chain_valid"],
    })
    emit({
        "type": "message",
        "agent": "zro",
        "text": display_text,
        "model": final_model,
        "outcome": outcome,
        "receipt": receipt_digest[:12],
        "route": route_summary,
    })

    return {
        "case_id": case_id,
        "outcome": outcome,
        "receipt_digest": receipt_digest,
        "proof_level": ledger.proof_level,
        "gates_passed": snap["gates_passed"],
        "topology": topology,
        "density": topo_cfg["density"],
        "claims": snap["claims"],
        "objections": {names.get(k, k): v for k, v in final_objections.items()},
        "steps": steps,
        "final": display_text,
        "model": final_model,
        "secs": secs,
    }


# ---------------------------------------------------------------- 5-Stage Bug-Hunt Pipeline
# Stage 1: Nyx (neon)   -> Scout
# Stage 2: Sol (claude) -> Legitimacy Check
# Stage 3: Vex (grok)   -> Online Duplication Check
# Stage 4: Ace (gpt)    -> Obsidian Vault Check
# Stage 5: Zro (lead)   -> Final QC & Report

def online_dup_search(query: str, fake: bool = False, limit: int = 5) -> list[dict]:
    """Lightweight public advisory / GitHub / DuckDuckGo search for Stage 3 online duplicate checks."""
    if fake:
        return [{"source": "fake-web", "title": f"No exact public duplicate matched for: {query[:60]}", "url": ""}]
    q = re.sub(r"\s+", " ", query).strip()[:140]
    if not q:
        return []
    hits: list[dict] = []
    # 1. GitHub Global Security Advisories (public unauthenticated endpoint, rate-limited gracefully)
    try:
        url = "https://api.github.com/advisories?" + urllib.parse.urlencode({"per_page": str(limit), "q": q})
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "Zro-DupCheck/1.0"})
        with urllib.request.urlopen(req, timeout=7) as resp:
            rows = json.loads(resp.read().decode("utf-8"))
        if isinstance(rows, list):
            for r in rows[:limit]:
                hits.append({
                    "source": "github-advisory",
                    "id": r.get("ghsa_id") or r.get("cve_id") or "",
                    "title": str(r.get("summary") or "")[:140],
                    "url": str(r.get("html_url") or ""),
                })
    except Exception:
        pass
    # 2. GitHub public issues/PRs search for known bug reports
    try:
        url = "https://api.github.com/search/issues?" + urllib.parse.urlencode({"q": f"{q} vulnerability OR bug", "per_page": str(limit)})
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "Zro-DupCheck/1.0"})
        with urllib.request.urlopen(req, timeout=7) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for r in (data.get("items") or [])[:limit]:
            hits.append({
                "source": "github-issue",
                "title": str(r.get("title") or "")[:140],
                "url": str(r.get("html_url") or ""),
            })
    except Exception:
        pass
    return hits[:8]


def _verdict_tag(text: str, positive_words: tuple[str, ...]) -> str:
    head = re.sub(r"^[*#\s`>-]+", "", (text.strip().splitlines()[0] if text.strip() else "")).upper()
    return "pass" if any(head.startswith(w) for w in positive_words) else "revise"


def run_hunt_pipeline(
    *,
    task: str,
    mode: str,
    lead: str,
    names: dict[str, str],
    vias: dict[str, str],
    context_block: str,
    surface_info: dict | None,
    call_cli: Callable[[str, str], dict],
    emit: Callable[[dict], None],
    get_injected: Callable[[str], str],
    get_all_subs: Callable[[], str],
    remember: Callable[[str, str, str], None],
    mark_done: Callable[[str], None],
    set_draft: Callable[[str], None],
    vault_search_fn: Callable[[str], list[dict]],
    data_dir: Path,
    dispatch_directives: dict[str, str] | None = None,
    jev_route: dict | None = None,
    turbo: bool = False,
    fake: bool = False,
    emit_final_message: bool = True,
) -> dict:
    """Execute Zro's 5-stage bug-hunting pipeline:
    1. Scout (Nyx) -> 2. Legitimacy Check (Sol) -> 3. Online Duplicate Check (Vex) ->
    4. Obsidian Vault Check (Ace) -> 5. Final QC & Report (Zro).
    """
    t0 = time.time()
    case_id = f"hunt-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}"
    ledger = SwarmLedger(case_id=case_id, emit=emit)
    directives = dispatch_directives or {}
    steps: list[dict] = []
    tool_rule = (
        "ANTIGRAVITY TURBO MODE: You have full autonomous tool access in the working directory."
        if turbo else
        "Answer in plain text (no tool use)."
    )

    emit({"type": "route_stage", "stage": "scout", "pipeline": "hunt5", "mode": mode})
    ledger.append("case_seeded", "governor", {
        "mode": mode,
        "pipeline": "hunt_5stage",
        "execution_mode": "antigravity_turbo" if turbo else "sandboxed",
        "protocol": PROTOCOL_VERSION,
        "task_digest": sha256_hex(task),
        "summary": f"5-stage hunt seeded ({'⚡ AntiGravity' if turbo else 'Bug Hunt'})",
    })
    ledger.set_gate("Scope Admission", "passed", "Operator bug-hunt task admitted")
    if surface_info:
        ledger.set_gate("Surface Mapping", "passed", surface_info.get("summary", "Surface mapped")[:140])
    else:
        ledger.set_gate("Surface Mapping", "active", "Text-only target (no local repo surface)")
    if jev_route:
        ledger.append("jev_dispatch", "governor", {
            "source": jev_route.get("source", ""),
            "model": jev_route.get("model", ""),
            "rationale": jev_route.get("rationale", ""),
            "summary": f"Jev routed 5-stage hunt ({jev_route.get('source', 'jev')})",
        })
    remember("zro", "User", task)

    stages_rec: dict[str, dict] = {}
    objections: dict[str, str] = {}

    def _finalize(outcome: str, stopped_at: str, body_text: str, model_name: str, summary_tail: str, route_summary: list[dict]) -> dict:
        secs = round(time.time() - t0, 1)
        snap = ledger.snapshot()
        trace_core = {
            "protocol_version": PROTOCOL_VERSION,
            "receipt_version": RECEIPT_VERSION,
            "pipeline": "hunt_5stage",
            "case_id": case_id,
            "mode": mode,
            "execution_mode": "antigravity_turbo" if turbo else "sandboxed",
            "lead": lead,
            "task": task,
            "stopped_at": stopped_at,
            "stages": stages_rec,
            "outcome": outcome,
            "proof_level": ledger.proof_level,
            "gates_passed": snap["gates_passed"],
            "claims": snap["claims"],
            "objections": objections,
            "ledger_head": snap["head"],
            "chain_valid": ledger.verify_chain(),
        }
        receipt_digest = sha256_hex(json_det(trace_core))
        receipt_record = {
            **trace_core,
            "receipt_digest": receipt_digest,
            "when": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "secs": secs,
            "gates": snap["gates"],
            "events": snap["events"],
        }
        save_receipt(data_dir, receipt_record)
        display_text = f"{body_text}\n\n— Zro 5-Stage Hunt ({outcome} · {summary_tail} · receipt sha256:{receipt_digest[:12]})"
        remember("zro", "Zro", display_text)
        emit({
            "type": "receipt",
            "case_id": case_id,
            "receipt_digest": receipt_digest,
            "outcome": outcome,
            "stopped_at": stopped_at,
            "proof_level": ledger.proof_level,
            "gates_passed": snap["gates_passed"],
            "gates_total": len(ORDERED_GATES),
            "claims_count": len(snap["claims"]),
            "objections_count": len(objections),
            "chain_valid": receipt_record["chain_valid"],
        })
        if emit_final_message:
            emit({
                "type": "message",
                "agent": "zro",
                "text": display_text,
                "model": model_name,
                "outcome": outcome,
                "receipt": receipt_digest[:12],
                "route": route_summary,
            })
        return {
            "case_id": case_id,
            "outcome": outcome,
            "stopped_at": stopped_at,
            "receipt_digest": receipt_digest,
            "proof_level": ledger.proof_level,
            "gates_passed": snap["gates_passed"],
            "claims": snap["claims"],
            "objections": objections,
            "steps": steps,
            "final": display_text,
            "qc_text": body_text,
            "model": model_name,
            "secs": secs,
        }

    # ---------------- STAGE 1: SCOUT (Nyx / neon) ----------------
    emit({"type": "status", "agent": "neon", "anim": "scanning", "fallback": "work",
          "label": f"1/5 · {names['neon']} is scouting", "sub": f"Finding candidate bugs · {vias['neon']}"})
    emit({"type": "handoff", "from": "zro", "to": "neon",
          "text": directives.get("neon") or f"Scout the target for concrete vulnerability leads: {task[:220]}"})
    s1_prompt = (
        f"You are {names['neon']}, Stage 1 SCOUT in the Zro 5-stage bug-hunting pipeline.\n"
        f"Your ONLY job is to scout the target and surface concrete, high-signal vulnerability hypotheses.\n"
        + (f"Jev command for you: {directives['neon']}\n\n" if directives.get("neon") else "\n")
        + f"{context_block}{get_injected('neon')}"
        f"Target / Task:\n{clip_bytes(task, MAX_TASK_BYTES)}\n\n"
        f"List your top candidate bug leads (max 280 words). For each concrete candidate, you MUST include a line:\n"
        f"CLAIM: <short title> | <file:line or component> | <Source-observed or Model lead> | <Conditional mechanism or Bounded impact supported>\n"
        f"If you need more source files, repos, URLs, grep searches, fuzzing, or auditing tools, emit one or more lines:\n"
        f"TOOL: READ_FILE <rel_path> [start-end] | TOOL: SEARCH_CODE <pattern> | TOOL: CLONE_REPO <https://github.com/owner/repo> | TOOL: FETCH_URL <https://...> | TOOL: RUN_AUDIT | TOOL: RUN_FUZZ [test] | TOOL: INSTALL_TOOL <slither|aderyn|halmos|solc>\n"
        f"If you have no concrete candidate yet, do NOT fabricate a CLAIM — emit TOOL: requests for what you need.\n"
        f"{tool_rule}"
    )
    t_s1 = time.time()
    scout_out = call_cli("neon", s1_prompt)
    scout_text = scout_out["text"].strip()
    set_draft(scout_text)
    remember("neon", "Zro (Scout)", task[:500])
    remember("neon", names["neon"], scout_text)
    parse_claims(scout_text, names["neon"], ledger.claims)
    steps.append({"agent": "neon", "kind": "scout", "text": scout_text})
    stages_rec["1_scout"] = {"agent": "neon", "claims": len(ledger.claims), "text": scout_text}
    emit({"type": "agent_note", "agent": "neon", "stage": "scout", "text": scout_text})
    mark_done("neon")
    ledger.append("scout_completed", "model:neon", {
        "reply_digest": sha256_hex(scout_text),
        "claims_found": len(ledger.claims),
        "secs": round(time.time() - t_s1, 1),
        "summary": f"{names['neon']} scouted {len(ledger.claims)} claim(s)",
    })
    if ledger.claims:
        emit({"type": "claims", "claims": list(ledger.claims.values())})

    # GATE 1: Only send candidates to Sol if Nyx actually found >= 1 concrete CLAIM
    if not ledger.claims:
        objections[names["neon"]] = f"Scout found 0 concrete candidates: {scout_text[:220]}"
        ledger.append("gate_halted", "governor", {
            "stage": "scout", "summary": f"Stopped at Stage 1: {names['neon']} found 0 candidates (Sol/Vex/Ace not messaged)",
        })
        emit({"type": "note", "text": f"⛔ Gate 1 halted: {names['neon']} found 0 concrete candidates — not forwarding to {names['claude']}."})
        return _finalize(
            "blocked", "scout",
            f"Stopped at Stage 1 (Scout — {names['neon']} found 0 verifiable candidates; downstream agents were NOT messaged):\n\n{scout_text}",
            scout_out["model"], f"Scout:{names['neon']} (0 candidates · halted)", [{"agent": "neon", "verdict": "revise"}],
        )

    # ---------------- STAGE 2: LEGITIMACY CHECK (Sol / claude) ----------------
    emit({"type": "route_stage", "stage": "legit", "pipeline": "hunt5"})
    emit({"type": "status", "agent": "claude", "anim": "reviewing", "fallback": "work",
          "label": f"2/5 · {names['claude']} checking legitimacy", "sub": f"Verifying real root cause & reachability · {vias['claude']}"})
    emit({"type": "dm", "from": "neon", "to": "claude", "text": f"Scouted {len(ledger.claims)} candidate(s) — verify if legit."})
    s2_prompt = (
        f"You are {names['claude']}, Stage 2 LEGITIMACY VERIFIER in the Zro 5-stage bug-hunting pipeline.\n"
        f"Your job is to rigorously verify whether {names['neon']}'s scouted finding(s) are LEGIT or FALSE POSITIVES.\n"
        f"Check: does the mechanism actually exist, is it reachable by an attacker, what security invariant breaks, and what negative controls are needed?\n"
        + (f"Jev command for you: {directives['claude']}\n\n" if directives.get("claude") else "\n")
        + f"{context_block}{get_injected('claude')}"
        f"Target / Task:\n{clip_bytes(task, 1800)}\n\n"
        f"Stage 1 Scout report from {names['neon']}:\n{clip_bytes(scout_text, MAX_REPLY_BYTES)}\n\n"
        f"Start your reply with LEGIT or REJECT, then state clearly for each claim whether it is legit, reachable, or a false positive (max 240 words).\n"
        f"{tool_rule}"
    )
    t_s2 = time.time()
    legit_out = call_cli("claude", s2_prompt)
    legit_text = legit_out["text"].strip()
    legit_verdict = _verdict_tag(legit_text, ("LEGIT", "PASS", "VALID", "CONFIRMED", "ACCEPT"))
    remember("claude", f"{names['neon']} scout", scout_text[:600])
    remember("claude", names["claude"], legit_text)
    steps.append({"agent": "claude", "kind": "legit_check", "text": legit_text, "verdict": legit_verdict})
    stages_rec["2_legit"] = {"agent": "claude", "verdict": legit_verdict, "text": legit_text}
    emit({"type": "agent_note", "agent": "claude", "stage": "legit", "text": legit_text, "verdict": legit_verdict})
    mark_done("claude")
    ledger.set_gate("Invariant Definition", "passed" if legit_verdict == "pass" else "active",
                    f"{names['claude']} legitimacy check: {'LEGIT' if legit_verdict == 'pass' else 'REJECTED'}")
    ledger.set_gate("Reachability", "passed" if legit_verdict == "pass" else "active",
                    f"Legitimacy verdict: {legit_verdict.upper()}")
    ledger.append("legit_checked", "model:claude", {
        "verdict": legit_verdict,
        "reply_digest": sha256_hex(legit_text),
        "secs": round(time.time() - t_s2, 1),
        "summary": f"{names['claude']} legitimacy: {'LEGIT' if legit_verdict == 'pass' else 'REJECT'}",
    })

    # GATE 2: Only forward to Vex if Sol confirmed LEGIT
    if legit_verdict != "pass":
        objections[names["claude"]] = f"Legitimacy check rejected candidate(s): {legit_text[:220]}"
        ledger.append("gate_halted", "governor", {
            "stage": "legit", "summary": f"Stopped at Stage 2: {names['claude']} rejected leads (Vex/Ace not messaged)",
        })
        emit({"type": "note", "text": f"⛔ Gate 2 halted: {names['claude']} rejected the lead(s) — not forwarding to {names['grok']}."})
        return _finalize(
            "blocked", "legit",
            f"Stopped at Stage 2 (Legitimacy Check — {names['claude']} rejected {names['neon']}'s candidate(s); {names['grok']} & {names['gpt']} were NOT messaged):\n\n{legit_text}",
            legit_out["model"], f"Scout:{names['neon']} → Legit:REJECT (halted)",
            [{"agent": "neon", "verdict": "pass"}, {"agent": "claude", "verdict": "revise"}],
        )

    # ---------------- STAGE 3: ONLINE DUPLICATION CHECK (Vex / grok) ----------------
    emit({"type": "route_stage", "stage": "online_dup", "pipeline": "hunt5"})
    emit({"type": "status", "agent": "grok", "anim": "scanning", "fallback": "work",
          "label": f"3/5 · {names['grok']} checking online duplicates", "sub": f"Searching public advisories & issues · {vias['grok']}"})
    emit({"type": "dm", "from": "claude", "to": "grok", "text": "Passed legitimacy gate (LEGIT) — run online duplication check."})
    dup_query = " ".join([c["title"] for c in list(ledger.claims.values())[:2]]) or task[:100]
    web_hits = online_dup_search(dup_query, fake=fake)
    web_block = (
        "Live online advisory/issue search results:\n"
        + "\n".join(f"- [{h['source']}] {h.get('id', '')} {h['title']} {h.get('url', '')}".strip() for h in web_hits)
        + "\n\n"
    ) if web_hits else "Live online search returned 0 matching public advisories/issues.\n\n"
    s3_prompt = (
        f"You are {names['grok']}, Stage 3 ONLINE DUPLICATION CHECKER in the Zro 5-stage bug-hunting pipeline.\n"
        f"Your job is to determine whether the scouted & triaged finding(s) are ALREADY KNOWN / PUBLIC DUPLICATES online "
        f"(CVEs, GHSA, public GitHub issues/PRs, Code4rena/Sherlock/Immunefi/Solodit reports, or well-known design issues).\n"
        + (f"Jev command for you: {directives['grok']}\n\n" if directives.get("grok") else "\n")
        + f"{web_block}{get_injected('grok')}"
        f"Target / Task:\n{clip_bytes(task, 1400)}\n\n"
        f"Scout report ({names['neon']}):\n{clip_bytes(scout_text, 1400)}\n\n"
        f"Legitimacy check ({names['claude']}):\n{clip_bytes(legit_text, 1200)}\n\n"
        f"Start your reply with NOVEL or DUPLICATE, cite any matching advisory/issue/URL or explain why it appears novel (max 220 words).\n"
        f"{tool_rule}"
    )
    t_s3 = time.time()
    online_out = call_cli("grok", s3_prompt)
    online_text = online_out["text"].strip()
    online_verdict = _verdict_tag(online_text, ("NOVEL", "UNIQUE", "PASS", "NEW", "ACCEPT"))
    remember("grok", "Online dup check", dup_query[:300])
    remember("grok", names["grok"], online_text)
    steps.append({"agent": "grok", "kind": "online_dup", "text": online_text, "verdict": online_verdict})
    stages_rec["3_online_dup"] = {"agent": "grok", "verdict": online_verdict, "web_hits": web_hits, "text": online_text}
    emit({"type": "agent_note", "agent": "grok", "stage": "online_dup", "text": online_text, "verdict": online_verdict})
    mark_done("grok")
    ledger.append("online_dup_checked", "model:grok", {
        "verdict": online_verdict,
        "web_hits": len(web_hits),
        "reply_digest": sha256_hex(online_text),
        "secs": round(time.time() - t_s3, 1),
        "summary": f"{names['grok']} online dup: {'NOVEL' if online_verdict == 'pass' else 'DUPLICATE'} ({len(web_hits)} hit(s))",
    })

    # GATE 3: Only forward to Ace if Vex confirmed NOVEL online
    if online_verdict != "pass":
        objections[names["grok"]] = f"Online duplicate detected: {online_text[:220]}"
        ledger.append("gate_halted", "governor", {
            "stage": "online_dup", "summary": f"Stopped at Stage 3: {names['grok']} flagged online duplicate ({names['gpt']} not messaged)",
        })
        emit({"type": "note", "text": f"⛔ Gate 3 halted: {names['grok']} flagged an online duplicate — not forwarding to {names['gpt']}."})
        return _finalize(
            "blocked", "online_dup",
            f"Stopped at Stage 3 (Online Duplication Check — {names['grok']} flagged a public duplicate; {names['gpt']} was NOT messaged):\n\n{online_text}",
            online_out["model"], f"Scout:{names['neon']} → Legit:OK → Online:DUP (halted)",
            [{"agent": "neon", "verdict": "pass"}, {"agent": "claude", "verdict": "pass"}, {"agent": "grok", "verdict": "revise"}],
        )

    # ---------------- STAGE 4: OBSIDIAN VAULT CHECK (Ace / gpt) ----------------
    emit({"type": "route_stage", "stage": "vault_dup", "pipeline": "hunt5"})
    emit({"type": "status", "agent": "gpt", "anim": "reading-docs", "fallback": "work",
          "label": f"4/5 · {names['gpt']} checking Obsidian vault", "sub": f"Checking prior notes & jobs · {vias['gpt']}"})
    emit({"type": "dm", "from": "grok", "to": "gpt", "text": "Passed online check (NOVEL) — check Obsidian vault."})
    vault_hits = vault_search_fn(dup_query + " " + task[:160])
    if vault_hits:
        emit({"type": "vault", "notes": [{"title": h["title"], "note": h["note"], "uri": h["uri"]} for h in vault_hits]})
        vault_block = (
            "Matching notes found in the user's Obsidian vault (including prior Zro/Jobs):\n"
            + "\n".join(f"- [[{h['note']}]]: …{h['snippet'][:240]}…" for h in vault_hits)
            + "\n\n"
        )
    else:
        vault_block = "Obsidian vault check: no matching prior notes or Zro job reports found (or no vault connected).\n\n"
    s4_prompt = (
        f"You are {names['gpt']}, Stage 4 OBSIDIAN VAULT CHECKER in the Zro 5-stage bug-hunting pipeline.\n"
        f"Your job is to check the user's Obsidian vault matches below and determine whether this bug/root-cause was ALREADY "
        f"recorded, reported, or killed in a previous session.\n"
        + (f"Jev command for you: {directives['gpt']}\n\n" if directives.get("gpt") else "\n")
        + f"{vault_block}{get_injected('gpt')}"
        f"Scout report ({names['neon']}):\n{clip_bytes(scout_text, 1200)}\n\n"
        f"Legitimacy ({names['claude']}): LEGIT | Online dup ({names['grok']}): NOVEL\n\n"
        f"Start your reply with NEW_TO_VAULT or VAULT_DUPLICATE, citing any matching [[note]] if already covered (max 200 words).\n"
        f"{tool_rule}"
    )
    t_s4 = time.time()
    vault_out = call_cli("gpt", s4_prompt)
    vault_text = vault_out["text"].strip()
    vault_verdict = _verdict_tag(vault_text, ("NEW_TO_VAULT", "NEW", "NOVEL", "CLEAR", "PASS", "ACCEPT"))
    remember("gpt", "Vault dup check", dup_query[:300])
    remember("gpt", names["gpt"], vault_text)
    steps.append({"agent": "gpt", "kind": "vault_dup", "text": vault_text, "verdict": vault_verdict})
    stages_rec["4_vault_dup"] = {"agent": "gpt", "verdict": vault_verdict, "vault_hits": [h["note"] for h in vault_hits], "text": vault_text}
    emit({"type": "agent_note", "agent": "gpt", "stage": "vault_dup", "text": vault_text, "verdict": vault_verdict})
    mark_done("gpt")
    ledger.set_gate("Novelty and Duplicate Analysis", "passed" if vault_verdict == "pass" else "active",
                    f"Online: NOVEL · Vault: {'NEW' if vault_verdict == 'pass' else 'DUP'}")
    ledger.append("vault_dup_checked", "model:gpt", {
        "verdict": vault_verdict,
        "vault_hits": len(vault_hits),
        "reply_digest": sha256_hex(vault_text),
        "secs": round(time.time() - t_s4, 1),
        "summary": f"{names['gpt']} vault check: {'NEW' if vault_verdict == 'pass' else 'IN VAULT'} ({len(vault_hits)} match(es))",
    })

    # GATE 4: Only forward to Zro Final QC if Ace confirmed NEW_TO_VAULT
    if vault_verdict != "pass":
        objections[names["gpt"]] = f"Obsidian vault duplicate detected: {vault_text[:220]}"
        ledger.append("gate_halted", "governor", {
            "stage": "vault_dup", "summary": f"Stopped at Stage 4: {names['gpt']} found existing Obsidian vault note",
        })
        emit({"type": "note", "text": f"⛔ Gate 4 halted: {names['gpt']} found a duplicate in your Obsidian vault — not forwarding to Final QC."})
        return _finalize(
            "blocked", "vault_dup",
            f"Stopped at Stage 4 (Obsidian Vault Check — {names['gpt']} found this already logged in your vault):\n\n{vault_text}",
            vault_out["model"], f"Scout:{names['neon']} → Legit:OK → Online:NOVEL → Vault:DUP (halted)",
            [{"agent": "neon", "verdict": "pass"}, {"agent": "claude", "verdict": "pass"}, {"agent": "grok", "verdict": "pass"}, {"agent": "gpt", "verdict": "revise"}],
        )

    # ---------------- STAGE 5: FINAL QC & REPORT (Zro / lead) ----------------
    emit({"type": "route_stage", "stage": "final_qc", "pipeline": "hunt5"})
    emit({"type": "dm", "from": "gpt", "to": "zro", "text": "Passed all 4 gates (NEW_TO_VAULT) — ready for Final QC & report."})
    emit({"type": "status", "agent": "zro", "anim": "work",
          "label": "5/5 · Zro running Final QC & report", "sub": "Packaging verified human-ready report"})
    qc_prompt = (
        f"You are Zro, Stage 5 FINAL QC & REPORTER in the Zro 5-stage bug-hunting pipeline.\n"
        f"All 4 upstream gates PASSED (Scout → Legit → Online Novel → New to Obsidian Vault).\n"
        f"Produce the clean, executive bug-hunt report for the human researcher.\n\n"
        f"Task:\n{clip_bytes(task, 1600)}\n\n"
        f"1. SCOUT ({names['neon']}):\n{clip_bytes(scout_text, 1400)}\n\n"
        f"2. LEGITIMACY CHECK ({names['claude']} · LEGIT):\n{clip_bytes(legit_text, 1200)}\n\n"
        f"3. ONLINE DUP CHECK ({names['grok']} · NOVEL):\n{clip_bytes(online_text, 1000)}\n\n"
        f"4. OBSIDIAN VAULT CHECK ({names['gpt']} · NEW_TO_VAULT):\n{clip_bytes(vault_text, 1000)}\n\n"
        f"{get_all_subs()}"
        f"Start with QC_PASS or QC_BLOCK, then deliver the structured final report: "
        f"(a) Verified novel findings (with claim IDs & file:line), "
        f"(b) Reproduction & verification steps for human review (max 380 words).\n"
        f"{tool_rule}"
    )
    t_s5 = time.time()
    qc_out = call_cli(lead, qc_prompt)
    qc_text = qc_out["text"].strip()
    qc_verdict = _verdict_tag(qc_text, ("QC_PASS", "PASS", "READY", "ACCEPT"))
    steps.append({"agent": "zro", "kind": "final_qc", "text": qc_text, "verdict": qc_verdict})
    stages_rec["5_final_qc"] = {"agent": "zro", "verdict": qc_verdict, "text": qc_text}

    if qc_verdict != "pass":
        objections["Zro (Final QC)"] = f"Final QC blocked report: {qc_text[:220]}"

    outcome = "ready_for_human" if not objections else "blocked"
    ledger.set_gate("Reportability", "passed" if outcome == "ready_for_human" else "active", f"Pipeline outcome: {outcome}")
    ledger.set_gate("Final QC and Packaging", "passed" if qc_verdict == "pass" else "active",
                    f"Zro Final QC: {'QC_PASS' if qc_verdict == 'pass' else 'QC_BLOCK'}")
    ledger.append("final_qc_completed", "governor", {
        "outcome": outcome,
        "qc_verdict": qc_verdict,
        "secs": round(time.time() - t_s5, 1),
        "summary": f"Final QC → {outcome}",
    })
    emit({"type": "route_stage", "stage": "handoff", "pipeline": "hunt5"})
    return _finalize(
        outcome, "final_qc", qc_text, qc_out["model"],
        f"Scout:{names['neon']} → Legit:OK → Online:NOVEL → Vault:NEW → QC:{'PASS' if qc_verdict == 'pass' else 'BLOCK'}",
        [{"agent": "neon", "verdict": "pass"}, {"agent": "claude", "verdict": "pass"},
         {"agent": "grok", "verdict": "pass"}, {"agent": "gpt", "verdict": "pass"}],
    )


def run_goal_loop(
    *,
    task: str,
    lead: str,
    names: dict[str, str],
    vias: dict[str, str],
    context_block: str,
    surface_info: dict | None,
    call_cli: Callable[[str, str], dict],
    emit: Callable[[dict], None],
    get_injected: Callable[[str], str],
    get_all_subs: Callable[[], str],
    remember: Callable[[str, str, str], None],
    mark_done: Callable[[str], None],
    set_draft: Callable[[str], None],
    vault_search_fn: Callable[[str], list[dict]],
    deepen_context_fn: Callable[[str], str],
    cancel_event: threading.Event,
    data_dir: Path,
    tool_exec_fn: Callable[[str], str] | None = None,
    dispatch_directives: dict[str, str] | None = None,
    jev_route: dict | None = None,
    turbo: bool = False,
    fake: bool = False,
    max_rounds: int = 6,
) -> dict:
    """Persistent /goal loop: keeps running the 5-stage hunt pipeline until QC_PASS (ready_for_human),
    user cancellation, or max_rounds is reached — carrying forward feedback, negative precedents,
    and newly extracted source files between rounds.
    """
    t0 = time.time()
    cap = max(1, min(int(max_rounds or 6), 12))
    accumulated_ctx = context_block
    prior_feedback: list[str] = []
    all_steps: list[dict] = []
    last_res: dict | None = None
    stopped_by_user = False

    emit({"type": "note", "text": f"🎯 /goal loop armed (up to {cap} rounds — won't stop until QC_PASS or Stop is clicked)"})

    for rnd in range(1, cap + 1):
        if cancel_event.is_set():
            stopped_by_user = True
            break
        emit({"type": "goal_round", "round": rnd, "max_rounds": cap})
        round_ctx = accumulated_ctx
        if prior_feedback:
            fb_blk = "\n\n".join(prior_feedback[-3:])
            round_ctx = (
                f"=== GOAL LOOP ROUND {rnd}/{cap} — PRIOR ROUND FEEDBACK & KILLED LEADS ===\n"
                f"Previous round(s) were QC_BLOCKED. Do NOT repeat rejected/unsubstantiated hypotheses.\n"
                f"Follow the concrete next verification steps below and cite exact file:line evidence:\n"
                f"{clip_bytes(fb_blk, 2600)}\n=== END PRIOR FEEDBACK ===\n\n"
                + accumulated_ctx
            )

        res = run_hunt_pipeline(
            task=task,
            mode="goal",
            lead=lead,
            names=names,
            vias=vias,
            context_block=round_ctx,
            surface_info=surface_info,
            call_cli=call_cli,
            emit=emit,
            get_injected=get_injected,
            get_all_subs=get_all_subs,
            remember=remember,
            mark_done=mark_done,
            set_draft=set_draft,
            vault_search_fn=vault_search_fn,
            data_dir=data_dir,
            dispatch_directives=dispatch_directives,
            jev_route=jev_route if rnd == 1 else None,
            turbo=turbo,
            fake=fake,
            emit_final_message=False,
        )
        last_res = res
        for st in res["steps"]:
            all_steps.append({**st, "text": f"[Round {rnd}/{cap}] {st['text']}"})

        if res["outcome"] == "ready_for_human":
            emit({"type": "note", "text": f"🎯 Goal achieved on Round {rnd}/{cap}! (receipt sha256:{res['receipt_digest'][:12]})"})
            final_msg = f"🎯 GOAL ACHIEVED (Round {rnd}/{cap})\n\n" + res["final"]
            emit({
                "type": "message",
                "agent": "zro",
                "text": final_msg,
                "model": res["model"],
                "outcome": res["outcome"],
                "receipt": res["receipt_digest"][:12],
                "rounds": rnd,
            })
            return {**res, "steps": all_steps, "final": final_msg, "rounds": rnd, "secs": round(time.time() - t0, 1)}

        # Not yet achieved -> carry forward feedback + execute any TOOL: requests + pull mentioned source files!
        qc_notes = res.get("qc_text") or res.get("final", "")
        step_blob = "\n".join(st.get("text", "") for st in res.get("steps", []))
        prior_feedback.append(f"Round {rnd} stopped at {res.get('stopped_at', 'qc')}:\n{qc_notes[:1200]}")
        added_parts = []
        if tool_exec_fn:
            t_out = tool_exec_fn(step_blob)
            if t_out:
                added_parts.append(t_out)
        extra_files = deepen_context_fn(qc_notes + "\n" + step_blob)
        if extra_files and extra_files not in accumulated_ctx:
            added_parts.append(extra_files)
        if added_parts:
            accumulated_ctx = "\n".join(added_parts) + "\n" + accumulated_ctx
            emit({"type": "note", "text": f"🎯 Round {rnd}/{cap} blocked — loaded new tool output / source files for Round {rnd + 1}…"})
        elif rnd < cap and not cancel_event.is_set():
            emit({"type": "note", "text": f"🎯 Round {rnd}/{cap} blocked ({len(res.get('objections', {}))} blocker(s)) — retrying in Round {rnd + 1}/{cap} with prior feedback…"})

    # Ended due to user stop or max_rounds
    assert last_res is not None
    reason = "STOPPED BY USER" if stopped_by_user else f"MAX ROUNDS REACHED ({cap}/{cap})"
    final_msg = f"🎯 GOAL LOOP ENDED — {reason}\n\n" + last_res["final"]
    emit({
        "type": "message",
        "agent": "zro",
        "text": final_msg,
        "model": last_res["model"],
        "outcome": last_res["outcome"],
        "receipt": last_res["receipt_digest"][:12],
        "rounds": len(prior_feedback),
    })
    return {**last_res, "steps": all_steps, "final": final_msg, "rounds": len(prior_feedback), "secs": round(time.time() - t0, 1)}
