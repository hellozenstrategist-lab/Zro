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
