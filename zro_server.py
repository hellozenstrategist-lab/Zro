#!/usr/bin/env python3
"""Zro local harness server.

Serves the Zro UI and runs the swarm through the AI subscriptions already signed in on this
machine, using each vendor's own CLI in headless mode:

  Zro (lead)  -> claude  (Claude Code CLI)      [ZRO_LEAD=claude|grok|neon|gpt to change]
  Neon        -> agy     (Antigravity / Gemini)
  Claude      -> claude
  Grok        -> grok
  GPT         -> codex   (OpenAI Codex CLI)

Safety: binds 127.0.0.1 only; every API call needs the per-launch token embedded in the page and a
same-origin Origin/Host; prompts go over stdin (never argv); CLIs run with tools disabled where the
CLI allows it, in an empty scratch directory, with a hard timeout.

Run:  python3 zro_server.py [--port 18790] [--fake]
"""
from __future__ import annotations

import argparse, json, os, re, secrets, shutil, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import zro_jev as jev  # noqa: E402
import zro_maps as maps  # noqa: E402
import zro_sc as sc  # noqa: E402
import zro_swarm as swarm  # noqa: E402
import zro_tools as ztools  # noqa: E402
import zro_vault as vault  # noqa: E402

ROOT = Path(__file__).resolve().parent
TOKEN = secrets.token_urlsafe(24)
WORKDIR = Path(tempfile.mkdtemp(prefix="zro-run-"))  # empty cwd for every CLI call
TIMEOUT = int(os.environ.get("ZRO_TIMEOUT", "240"))
MAX_TEXT = 4000
FAKE = False

VALID_CLIS = {
    "agy":    "Gemini · Antigravity CLI",
    "claude": "Claude Code CLI",
    "grok":   "Grok CLI",
    "codex":  "ChatGPT · Codex CLI",
}
AGENTS = {
    "neon":   {"name": "Nyx", "cli": "agy",    "via": "Gemini · Antigravity CLI"},
    "claude": {"name": "Sol", "cli": "claude", "via": "Claude Code CLI"},
    "grok":   {"name": "Vex", "cli": "grok",   "via": "Grok CLI"},
    "gpt":    {"name": "Ace", "cli": "codex",  "via": "ChatGPT · Codex CLI"},
}
CLI_MODEL_PRESETS = {
    "agy": [
        {"id": "", "label": "CLI default"},
        {"id": "gemini-4-neon-xhigh", "label": "Gemini 4 Neon (XHigh)"},
        {"id": "gemini-4-neon-high", "label": "Gemini 4 Neon (High)"},
        {"id": "gemini-4-neon-medium", "label": "Gemini 4 Neon (Medium)"},
        {"id": "gemini-4-neon-low", "label": "Gemini 4 Neon (Low)"},
        {"id": "gemini-4-carbon-high", "label": "Gemini 4 Carbon (High)"},
        {"id": "gemini-4-hydrogen-high", "label": "Gemini 4 Hydrogen (High)"},
        {"id": "gemini-3.8-flash-medium", "label": "Gemini 3.8 Flash (Medium)"},
        {"id": "claude-opus-5-5-high", "label": "Claude Opus 5.5 (High · via agy)"},
        {"id": "claude-sonnet-5-5-high", "label": "Claude Sonnet 5.5 (High · via agy)"},
    ],
    "claude": [
        {"id": "", "label": "CLI default"},
        {"id": "opus", "label": "Claude Opus (latest)"},
        {"id": "sonnet", "label": "Claude Sonnet (latest)"},
        {"id": "fable", "label": "Claude Fable (latest)"},
        {"id": "haiku", "label": "Claude Haiku (latest)"},
    ],
    "grok": [
        {"id": "", "label": "CLI default (grok-4.7)"},
        {"id": "grok-4.7", "label": "Grok 4.7"},
        {"id": "grok-4.7-build-fast", "label": "Grok 4.7 Build Fast"},
        {"id": "grok-4.6", "label": "Grok 4.6"},
        {"id": "grok-4.5", "label": "Grok 4.5"},
    ],
    "codex": [
        {"id": "", "label": "CLI default"},
        {"id": "gpt-6-luna", "label": "GPT-6-Luna (ChatGPT)"},
        {"id": "gpt-5.6-luna", "label": "GPT-5.6-Luna (ChatGPT)"},
        {"id": "gpt-6.2-sol", "label": "GPT-6.2-Sol (ChatGPT)"},
        {"id": "gpt-6.2-astra", "label": "GPT-6.2-Astra (ChatGPT)"},
        {"id": "gpt-6.1-terra", "label": "GPT-6.1 Terra (ChatGPT)"},
        {"id": "gpt-6.1-sol", "label": "GPT-6.1-Sol (ChatGPT)"},
        {"id": "gpt-6-astra", "label": "GPT-6-Astra (ChatGPT)"},
        {"id": "gpt-6-sol", "label": "GPT-6-Sol (ChatGPT)"},
    ],
    "jev": [
        {"id": "openai/gpt-4o-mini", "label": "OpenAI GPT-4o Mini (fast router)"},
        {"id": "google/gemini-2.5-flash", "label": "Google Gemini 2.5 Flash"},
        {"id": "anthropic/claude-haiku-4.5", "label": "Anthropic Claude Haiku 4.5"},
        {"id": "openai/gpt-4o", "label": "OpenAI GPT-4o"},
        {"id": "anthropic/claude-sonnet-4", "label": "Anthropic Claude Sonnet 4"},
    ],
}
MODEL_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,79}$")
LEAD = os.environ.get("ZRO_LEAD", "claude")
MAPPER = os.environ.get("ZRO_MAPPER", "neon")  # who draws codebase maps
DATA = Path(os.environ.get("ZRO_DATA", ROOT / "data"))
SETTINGS = vault.Settings(DATA / "settings.json")
JEV = jev.JevRouter(DATA, SETTINGS)
TASK_MGR = swarm.AsyncTaskManager(max_workers=8, max_subagents=4)
if LEAD not in AGENTS:
    sys.exit(f"ZRO_LEAD must be one of {', '.join(AGENTS)}")


def _codex_presets() -> list[dict]:
    """Read live ChatGPT subscription models from ~/.codex/models_cache.json if present."""
    out = [{"id": "", "label": "CLI default"}]
    seen = {""}
    cache = Path.home() / ".codex/models_cache.json"
    try:
        if cache.is_file():
            d = json.loads(cache.read_text(encoding="utf-8"))
            rows = d.get("models") if isinstance(d, dict) else d
            if isinstance(rows, list):
                # Put Luna models first so they're easy to pick
                ranked = sorted(
                    (m for m in rows if isinstance(m, dict) and m.get("visibility", "list") == "list"),
                    key=lambda m: (0 if "luna" in str(m.get("slug") or "").lower() else 1),
                )
                for m in ranked:
                    slug = str(m.get("slug") or m.get("id") or "").strip()
                    name = str(m.get("display_name") or m.get("name") or slug).strip()
                    if slug and slug not in seen and MODEL_ID_RE.fullmatch(slug):
                        seen.add(slug)
                        out.append({"id": slug, "label": f"{name} ({slug})"})
    except (OSError, ValueError):
        pass
    if len(out) <= 1:
        return list(CLI_MODEL_PRESETS["codex"])
    return out


def active_lead() -> str:
    lv = SETTINGS.data.get("lead")
    return lv if lv in AGENTS else LEAD


def saved_backends() -> dict[str, str]:
    raw = SETTINGS.data.get("backends")
    out = {k: a["cli"] for k, a in AGENTS.items()}
    if isinstance(raw, dict):
        for k in out:
            v = raw.get(k)
            if isinstance(v, str) and v in VALID_CLIS:
                out[k] = v
    return out


def cli_backend_for(agent: str) -> str:
    return saved_backends().get(agent, AGENTS[agent]["cli"])


def via_for(agent: str) -> str:
    return VALID_CLIS[cli_backend_for(agent)]


def saved_models() -> dict[str, str]:
    raw = SETTINGS.data.get("models")
    out = {k: "" for k in ("zro", *AGENTS)}
    if isinstance(raw, dict):
        for k in out:
            v = raw.get(k)
            if isinstance(v, str) and (not v.strip() or MODEL_ID_RE.fullmatch(v.strip())):
                out[k] = v.strip()
    return out


def model_for(agent: str, override: str = "") -> str:
    cand = (override or "").strip()
    if cand and MODEL_ID_RE.fullmatch(cand):
        return cand
    return saved_models().get(agent, "")


def models_status() -> dict:
    bks = saved_backends()
    cli_presets = {**CLI_MODEL_PRESETS, "codex": _codex_presets()}
    per_agent_presets = {k: cli_presets[bks[k]] for k in AGENTS}
    per_agent_presets["jev"] = cli_presets["jev"]
    return {
        "lead": active_lead(),
        "backends": bks,
        "valid_clis": VALID_CLIS,
        "models": saved_models(),
        "presets": per_agent_presets,
        "cli_presets": cli_presets,
        "jev_model": JEV.model,
        "agents": {k: {"name": a["name"], "cli": bks[k], "via": VALID_CLIS[bks[k]]} for k, a in AGENTS.items()},
    }

PERSONA = {
    "zro": ("You are Zro, the lead of a local Anti Convergence AI agent swarm. You're cool, confident and clear, "
            "but rigorously evidence-driven. Keep replies tight. Never claim work or proof happened that didn't."),
    "neon": "You are {name}, Builder & Mechanism Explorer in the Zro swarm. Develop concrete mechanisms, code paths, and fixes.",
    "claude": "You are {name}, Framer & Invariant Analyst in the Zro swarm. Check scope, invariants, trust boundaries, and authority.",
    "grok": "You are {name}, Skeptic & Falsifier in the Zro swarm. Construct counterexamples, blockers, and false-positive traps.",
    "gpt": "You are {name}, Verifier & Impact Auditor in the Zro swarm. Separate observed facts from leads and bound real impact.",
}


class CliError(Exception):
    pass


# ---------------------------------------------------------------- CLI adapters
TURBO_TIMEOUT = int(os.environ.get("ZRO_TURBO_TIMEOUT", "420"))


def _run(args: list[str], stdin: str, cwd: Path | None = None, timeout: int | None = None) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    nvm = Path.home() / ".nvm/versions/node/v24.22.2/bin"  # Node-based CLIs need a modern node
    if nvm.is_dir():
        env["PATH"] = f"{nvm}:{env.get('PATH', '')}"
    t_lim = timeout or TIMEOUT
    try:
        return subprocess.run(args, input=stdin, capture_output=True, text=True, timeout=t_lim,
                              cwd=cwd or WORKDIR, env=env)
    except subprocess.TimeoutExpired as e:
        raise CliError(f"{args[0]} timed out after {t_lim}s") from e
    except FileNotFoundError as e:
        raise CliError(f"{args[0]} is not installed") from e


def _auth_hint(cli: str, blob: str) -> str:
    if re.search(r"auth|login|sign in|unauthori[sz]ed|credential|ineligible", blob, re.I):
        return {"claude": "run `claude` and sign in", "grok": "run `grok login`", "agy": "run `agy` and sign in",
                "codex": "run `codex login`"}.get(cli, "sign in to the CLI")
    return ""


def call_cli(agent: str, prompt: str, turbo: bool = False, cwd: Path | None = None, model_override: str = "") -> dict:
    """Run one agent's CLI headless. Returns {text, model}.

    When turbo=True (AntiGravity mode), enables each CLI's full autonomous tool-use flags
    and runs inside `cwd` with an extended timeout.
    """
    cli = cli_backend_for(agent)
    mdl = model_for(agent, model_override)
    t_lim = TURBO_TIMEOUT if turbo else TIMEOUT
    run_cwd = cwd if (turbo and cwd and cwd.is_dir()) else WORKDIR
    if FAKE:
        time.sleep(0.35)
        nm = AGENTS[agent]["name"]
        tag = mdl or ("fake-antigravity" if turbo else "fake")
        if "Reply with ONLY this JSON" in prompt:
            return {"text": '{"summary": "Fake map.", "areas": {}, "next": ["Wire the real mapper"]}', "model": tag}
        if "Stage 1 SCOUT" in prompt:
            return {
                "text": (
                    f"[{nm} Scout] Found candidate auth bypass in target.\n"
                    f"CLAIM: Missing signature verification on webhook handler | src/payments/webhook.py:18 | Source-observed | Conditional mechanism"
                ),
                "model": tag,
            }
        if "Stage 2 LEGITIMACY VERIFIER" in prompt:
            return {"text": f"LEGIT {nm} verified the webhook signature check is missing on an unauthenticated route and breaks the authenticity invariant.", "model": tag}
        if "Stage 3 ONLINE DUPLICATION CHECKER" in prompt:
            return {"text": f"NOVEL {nm} checked public advisories and issues; no prior CVE or duplicate report matches this root cause.", "model": tag}
        if "Stage 4 OBSIDIAN VAULT CHECKER" in prompt:
            return {"text": f"NEW_TO_VAULT {nm} searched your Obsidian vault and confirmed this finding has not been logged previously.", "model": tag}
        if "Stage 5 FINAL QC & REPORTER" in prompt:
            return {"text": f"QC_PASS Final QC complete: 1 legit, novel, non-duplicate finding ready for human verification and local proof.", "model": tag}
        if "STAGE: ISOLATED PROPOSAL FORMATION" in prompt:
            return {
                "text": (
                    f"[{nm} isolated analysis{' · AntiGravity TURBO' if turbo else ''}] Checked target from {swarm.PERSPECTIVES[agent]['role']} angle.\n"
                    f"CLAIM: Missing signature verification on webhook handler ({nm}) | src/payments/webhook.py:18 | Source-observed | Conditional mechanism"
                ),
                "model": tag,
            }
        if "STAGE: BOUNDED PEER COMPARISON" in prompt:
            return {"text": f"[{nm} comparison] Cross-checked assigned peer proposal; core invariant holds and requires negative control test.", "model": tag}
        if "STAGE: CONCEALED REVIEW ROUND" in prompt:
            return {"text": f"ACCEPT {nm} verified that the draft preserves evidence separation, bounds impact claims, and keeps dissent visible for human review.", "model": tag}
        if "STAGE: SYNTHESIS DRAFT" in prompt or "STAGE: BOUNDED REVISION" in prompt:
            return {"text": f"[fake Zro synthesis{' · AntiGravity TURBO' if turbo else ''}] Synthesized independent crew findings with evidence boundaries and verification steps ready for human review.", "model": tag}
        return {"text": f"[fake {nm}] " + prompt.strip().splitlines()[-1][:160], "model": tag}
    if cli == "claude":
        cmd = (["claude", "--dangerously-skip-permissions", "--no-session-persistence", "--no-chrome",
                "--max-turns", "12", "--output-format", "json"]
               if turbo else
               ["claude", "--safe-mode", "--tools", "", "--no-session-persistence", "--no-chrome",
                "--permission-prompts", "none", "--max-turns", "1", "--output-format", "json"])
        if mdl:
            cmd += ["--model", mdl]
        cmd.append("-p")
        r = _run(cmd, prompt, cwd=run_cwd, timeout=t_lim)
        try:
            j = json.loads(r.stdout)
        except ValueError:
            raise CliError(f"claude gave no JSON (exit {r.returncode}). {_auth_hint(cli, r.stdout + r.stderr)}".strip())
        if j.get("is_error") or not isinstance(j.get("result"), str):
            raise CliError(f"claude failed: {str(j.get('result'))[:200]} {_auth_hint(cli, json.dumps(j))}".strip())
        return {"text": j["result"], "model": ", ".join(j.get("modelUsage", {})) or mdl or "claude"}
    if cli == "grok":
        cmd = (["grok", "--always-approve", "--max-turns", "12", "--output-format", "json"]
               if turbo else
               ["grok", "--tools", "", "--no-memory", "--no-subagents", "--disable-web-search",
                "--max-turns", "1", "--output-format", "json"])
        if mdl:
            cmd += ["--model", mdl]
        cmd.append("-p")
        r = _run(cmd, prompt, cwd=run_cwd, timeout=t_lim)
        try:
            j = json.loads(r.stdout)
        except ValueError:
            raise CliError(f"grok gave no JSON (exit {r.returncode}). {_auth_hint(cli, r.stdout + r.stderr)}".strip())
        if j.get("stopReason") != "end_turn" or not isinstance(j.get("text"), str):
            raise CliError(f"grok stopped: {j.get('stopReason')} {_auth_hint(cli, json.dumps(j))}".strip())
        return {"text": j["text"], "model": ", ".join(j.get("modelUsage", {})) or mdl or "grok"}
    if cli == "agy":
        event = {"event": "user", "message": {"role": "user", "content": [{"type": "text", "text": prompt}]}}
        cmd = (["agy", "--dangerously-skip-permissions", "--mode", "auto", "--settings", '{"useG1Credits":false}',
                "--input-format", "stream-json", "--output-format", "stream-json",
                "--print-timeout", f"{t_lim - 10}s"]
               if turbo else
               ["agy", "--disable-slash-commands", "--sandbox", "--settings", '{"useG1Credits":false}',
                "--input-format", "stream-json", "--output-format", "stream-json",
                "--print-timeout", f"{t_lim - 10}s"])
        if mdl:
            cmd += ["--model", mdl]
        cmd.append("--print=")
        r = _run(cmd, json.dumps(event) + "\n", cwd=run_cwd, timeout=t_lim)
        res = None
        for line in r.stdout.splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("event") == "result":
                res = e.get("result", {})
        if not res or res.get("status") != "SUCCESS" or not isinstance(res.get("response"), str):
            raise CliError(f"agy (Gemini) failed: {(res or {}).get('status') or r.stderr[-200:]} "
                           f"{_auth_hint(cli, r.stdout + r.stderr)}".strip())
        return {"text": res["response"].strip(), "model": mdl or "gemini (antigravity)"}
    if cli == "codex":
        cmd = (["codex", "exec", "--skip-git-repo-check", "--dangerously-bypass-approvals-and-sandbox", "--json"]
               if turbo else
               ["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--json"])
        if mdl:
            cmd += ["--model", mdl]
        cmd.append("-")
        r = _run(cmd, prompt, cwd=run_cwd, timeout=t_lim)
        text = None
        for line in r.stdout.splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            it = e.get("item") or {}
            if e.get("type") == "item.completed" and it.get("type") == "agent_message":
                text = it.get("text")
            if e.get("type") in ("error", "turn.failed"):
                raise CliError(f"codex failed: {str(e)[:200]} {_auth_hint(cli, line)}".strip())
        if not isinstance(text, str):
            raise CliError(f"codex gave no answer (exit {r.returncode}). {_auth_hint(cli, r.stdout + r.stderr)}".strip())
        return {"text": text, "model": mdl or "codex"}
    raise CliError(f"unknown cli {cli}")


# ---------------------------------------------------------------- swarm logic & persistent memory
HISTORY: dict[str, list[tuple[str, str]]] = {}  # thread -> [(speaker, text)]
UI_MEMORY: dict = {"threads": {}, "goals": [], "goals_title": "", "mode": "delegate", "cur": "zro"}
HLOCK = threading.Lock()


def _mem_path() -> Path:
    return DATA / "memory.json"


def load_memory():
    """Load persisted conversation history & UI threads from DATA/memory.json."""
    p = _mem_path()
    try:
        if not p.is_file():
            return
        d = json.loads(p.read_text(encoding="utf-8"))
        with HLOCK:
            raw_h = d.get("history")
            if isinstance(raw_h, dict):
                HISTORY.clear()
                for k, rows in raw_h.items():
                    if isinstance(rows, list):
                        HISTORY[k] = [(str(r[0]), str(r[1])[:4000]) for r in rows[-40:] if isinstance(r, list) and len(r) == 2]
            for k in ("threads", "goals", "goals_title", "mode", "cur"):
                if k in d:
                    UI_MEMORY[k] = d[k]
    except (OSError, ValueError):
        pass


def save_memory():
    """Atomically persist HISTORY and UI_MEMORY to DATA/memory.json."""
    p = _mem_path()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        with HLOCK:
            blob = {
                "history": {k: [[w, t] for w, t in rows[-40:]] for k, rows in HISTORY.items()},
                "threads": UI_MEMORY.get("threads") or {},
                "goals": UI_MEMORY.get("goals") or [],
                "goals_title": UI_MEMORY.get("goals_title") or "",
                "mode": UI_MEMORY.get("mode") or "delegate",
                "cur": UI_MEMORY.get("cur") or "zro",
            }
        tmp = p.with_suffix(".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(blob, fh, ensure_ascii=False)
        os.replace(tmp, p)
    except OSError:
        pass


def transcript(thread: str, n: int = 8) -> str:
    with HLOCK:
        rows = HISTORY.get(thread, [])[-n:]
    return "\n".join(f"{who}: {txt}" for who, txt in rows)


def remember(thread: str, who: str, text: str):
    with HLOCK:
        HISTORY.setdefault(thread, []).append((who, text[:4000]))
        del HISTORY[thread][:-40]
    save_memory()


NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,15}")


def clean_names(raw) -> dict:
    """User-chosen display names for the crew (Zro stays Zro). Falls back to the defaults."""
    names = {k: a["name"] for k, a in AGENTS.items()}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if k in AGENTS and isinstance(v, str) and NAME_RE.fullmatch(v.strip()) and v.strip().lower() != "zro":
                names[k] = v.strip()
    names["zro"] = "Zro"
    return names


def prompt_for(role: str, body: str, N: dict, thread: str | None = None) -> str:
    hist = transcript(thread) if thread else ""
    crew = (f"The crew: Zro (lead), {N['neon']} (drafter), {N['claude']}, {N['grok']} and {N['gpt']} (reviewers, in that order).")
    return (PERSONA[role].format(name=N.get(role, "Zro")) + " " + crew + "\n\n" +
            (f"Recent conversation:\n{hist}\n\n" if hist else "") + body.strip() + "\n\nAnswer in plain text (no tool use).")


JOB: dict = {"active": False, "cancel": threading.Event()}
JLOCK = threading.Lock()
PATH_RE = re.compile(r"(~?/[^\s'\"`,;]+)")
GH_URL_RE = re.compile(r"https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:[/\s,)]|$)")
ETH_ADDR_RE = re.compile(r"\b(0x[a-fA-F0-9]{40})\b")
GOAL_MAX_ROUNDS = int(os.environ.get("ZRO_GOAL_MAX_ROUNDS", "6"))


def auto_fetch_contract_source(text: str, emit) -> Path | None:
    """If the user provides an Etherscan URL or 0x contract address, fetch verified Solidity source via Sourcify."""
    if FAKE:
        return None
    m = ETH_ADDR_RE.search(text)
    if not m:
        return None
    addr = m.group(1)
    low = text.lower()
    chain_id = (
        "42161" if "arbiscan" in low or "arbitrum" in low else
        "10" if "optimistic.etherscan" in low or "optimism" in low else
        "8453" if "basescan" in low or " base " in low else
        "137" if "polygonscan" in low or "polygon" in low else
        "56" if "bscscan" in low else "1"
    )
    dest = DATA / "contracts" / f"{chain_id}-{addr.lower()}"
    if dest.is_dir() and any(dest.rglob("*.sol")):
        emit({"type": "note", "text": f"Using cached verified source for {addr[:10]}… at {dest}"})
        return dest
    import urllib.request
    emit({"type": "status", "agent": "zro", "anim": "scanning", "fallback": "work",
          "label": f"Fetching verified source {addr[:10]}…", "sub": f"Sourcify (chain {chain_id})"})
    try:
        url = f"https://sourcify.dev/server/files/any/{chain_id}/{addr}"
        req = urllib.request.Request(url, headers={"User-Agent": "Zro-SC/1.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
        files = data.get("files") if isinstance(data, dict) else (data if isinstance(data, list) else [])
        wrote = 0
        for f in files:
            nm = str(f.get("name") or "")
            content = f.get("content")
            if not nm.endswith((".sol", ".vy")) or not isinstance(content, str):
                continue
            safe_rel = Path(*[p for p in Path(nm).parts if p not in ("", ".", "..", "/")])
            target = (dest / "src" / safe_rel).resolve()
            if dest.resolve() not in target.parents:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            wrote += 1
        if wrote > 0:
            emit({"type": "note", "text": f"Fetched {wrote} verified contract file(s) for {addr[:10]}… → {dest}"})
            return dest
    except Exception as e:
        emit({"type": "note", "text": f"Sourcify lookup for {addr[:10]}… returned no verified source ({str(e)[:80]})"})
    return None


def auto_clone_github(text: str, emit) -> Path | None:
    """If the user mentions a public GitHub repo URL, shallow-clone it into DATA/repos/ for real source inspection."""
    if FAKE:
        return None
    m = GH_URL_RE.search(text)
    if not m:
        return None
    owner, name = m.group(1), m.group(2)
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", owner) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", name):
        return None
    dest = DATA / "repos" / f"{owner}-{name}"
    if (dest / ".git").is_dir():
        emit({"type": "note", "text": f"Using local clone of {owner}/{name} at {dest}"})
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://github.com/{owner}/{name}.git"
    emit({"type": "status", "agent": "zro", "anim": "scanning", "fallback": "work",
          "label": f"Cloning {owner}/{name}", "sub": "Shallow read-only clone for real source inspection"})
    try:
        r = subprocess.run(
            ["git", "-c", "core.hooksPath=/dev/null", "clone", "--depth", "1", "--single-branch", url, str(dest)],
            capture_output=True, text=True, timeout=90, stdin=subprocess.DEVNULL,
        )
        if r.returncode == 0 and dest.is_dir():
            emit({"type": "note", "text": f"Cloned {owner}/{name} → {dest} (ready for real file:line inspection)"})
            return dest
        emit({"type": "note", "text": f"Could not clone {owner}/{name}: {r.stderr.strip()[:140]}"})
    except (OSError, subprocess.TimeoutExpired) as e:
        emit({"type": "note", "text": f"Clone skipped for {owner}/{name}: {e}"})
    return None


def cli_of(agent: str) -> str:
    return active_lead() if agent == "zro" else agent


def injected(agent: str) -> str:
    """Sub-agent findings the user asked a commander for, to fold into that commander's next step."""
    with JLOCK:
        rows = [r for r in JOB.get("subs", []) if r["agent"] == agent and not r.get("used")]
        for r in rows:
            r["used"] = True
    return "".join(f"Your sub-agent found (the user asked for this mid-job):\n{r['text']}\n\n" for r in rows)


def all_subs(N) -> str:
    with JLOCK:
        rows = list(JOB.get("subs", []))
    return "".join(f"{N[r['agent']]}'s sub-agent found:\n{r['text']}\n\n" for r in rows)


def vault_context(text: str, emit) -> str:
    v = SETTINGS.vault
    if not (v and SETTINGS.data.get("context")):
        return ""
    hits = vault.search(v, text, skip_zro_jobs=True)
    if hits:
        emit({"type": "vault", "notes": [{"title": h["title"], "note": h["note"], "uri": h["uri"]} for h in hits]})
        with JLOCK:
            JOB["vault_notes"] = [h["note"] for h in hits]
    return vault.context_block(hits)


def save_to_vault(rec: dict, N: dict, emit):
    v = SETTINGS.vault
    if not (v and SETTINGS.data.get("autosave")):
        return
    try:
        with JLOCK:
            rec["subs"] = list(JOB.get("subs", []))
            rec["vault_notes"] = JOB.get("vault_notes", [])
        for r in rec["subs"]:
            rec["steps"].append({"agent": r["agent"], "kind": "sub", "text": f"Asked: {r['ask']}\n\n{r['text']}"})
        path = vault.save_job(v, rec, N, {k: a["via"] for k, a in AGENTS.items()} | {"zro": AGENTS[LEAD]["via"]})
        emit({"type": "vault_saved", "rel": str(path.relative_to(v)), "uri": vault.uri(path)})
    except (OSError, vault.VaultError) as e:
        emit({"type": "note", "text": f"Couldn't save to the vault: {e}"})


def run_job(agent: str, mode: str, text: str, emit, N: dict, topology: str = "sparse_ring", max_rounds: int = GOAL_MAX_ROUNDS):
    cancel_ev = threading.Event()
    with JLOCK:
        JOB.clear(); JOB.update(active=True, text=text, agent=agent, mode=mode, subs=[], done=set(), cancel=cancel_ev)
    try:
        _run_job(agent, mode, text, emit, N, topology=topology, max_rounds=max_rounds, cancel_ev=cancel_ev)
    finally:
        with JLOCK:
            JOB["active"] = False


def _run_job(agent: str, mode: str, text: str, emit, N: dict, topology: str = "sparse_ring",
             max_rounds: int = GOAL_MAX_ROUNDS, cancel_ev: threading.Event | None = None):
    """Stream a job. emit(dict) sends one event to the browser. N = display names."""
    t0 = time.time()
    # Support typing `/goal ...` directly in any mode
    if agent == "zro" and re.match(r"^/goal\b", text.strip(), re.I):
        text = re.sub(r"^/goal\s*", "", text.strip(), count=1, flags=re.I).strip() or text
        mode = "goal"
    rec = {"text": text, "mode": mode if agent == "zro" else "direct", "agent": agent, "steps": []}
    ctx = vault_context(text, emit)
    if agent != "zro":
        emit({"type": "status", "agent": agent, "anim": "work", "label": f"{N[agent]} is thinking", "sub": AGENTS[agent]["via"]})
        out = call_cli(agent, prompt_for(agent, ctx + injected(agent) + f"The user says to you directly:\n{text}", N, thread=agent))
        remember(agent, "User", text); remember(agent, N[agent], out["text"])
        emit({"type": "message", "agent": agent, "text": out["text"], "model": out["model"]})
        rec.update(final=out["text"], model=out["model"], secs=round(time.time() - t0, 1)); save_to_vault(rec, N, emit)
        emit({"type": "done", "secs": round(time.time() - t0, 1)})
        return

    lead = active_lead()
    if mode == "ask":
        emit({"type": "status", "agent": "zro", "anim": "ponder", "label": "Zro is pondering", "sub": f"via {AGENTS[lead]['via']}"})
        out = call_cli(lead, prompt_for("zro", ctx + injected("zro") + f"The user asks you:\n{text}", N, thread="zro"), model_override=model_for("zro"))
        remember("zro", "User", text); remember("zro", "Zro", out["text"])
        emit({"type": "message", "agent": "zro", "text": out["text"], "model": out["model"]})
        rec.update(final=out["text"], model=out["model"], secs=round(time.time() - t0, 1)); save_to_vault(rec, N, emit)
        emit({"type": "done", "secs": round(time.time() - t0, 1)})
        return

    # Acquire target sources: local path, bounty/scope URL (Immunefi, etc.), GitHub repo, or 0x contract address
    mapctx = ""
    surface_info = None
    is_sc_repo = False
    acq = ztools.acquire_target_sources(text, DATA, emit, fake=FAKE)
    repo_box = [acq["repo"]]
    if acq.get("scope_context"):
        mapctx += acq["scope_context"]
    found_repo = repo_box[0]
    if found_repo:
        repo = found_repo
        m = run_map(repo, emit, N, inside_job=True)
        if m:
            rec["map"] = m["md_name"]
            top = ", ".join(f"{a['name']} {a['progress']}% ({a['status']})" for a in m["tree"]["children"][:14])
            mapctx = f"Codebase map of {repo} by {N[MAPPER]}: {m['tree']['progress']}% complete. {m.get('summary', '')}\nAreas: {top}\n\n"
        surface_info = maps.security_surface(repo, max_bytes=3600 if mode in ("hunt", "antigravity", "goal") else 2000)
        if surface_info["excerpt"]:
            mapctx += surface_info["excerpt"]
            emit({"type": "note", "text": f"Security surface: {surface_info['summary']}"})
        sc_proj = sc.detect_sc_project(repo)
        if sc_proj["is_smart_contract"]:
            is_sc_repo = True
            sc_aud = sc.builtin_sc_audit(repo, max_findings=20)
            hw = sc.detect_hardware()
            sc_lines = "\n".join(
                f"- [{f['severity']}] {f['rule']} at {f['file']}:{f['line']} — {f['description']} | `{f['snippet']}`"
                for f in sc_aud["findings"][:12]
            )
            mapctx += (
                f"Smart contract project ({', '.join(sc_proj['frameworks'])}): "
                f"{sc_proj['counts']['contracts']} contracts, {sc_proj['counts']['fuzz_tests']} fuzz tests, "
                f"{sc_proj['counts']['invariant_tests']} invariant tests.\n"
                f"Local fuzzing hardware: {hw['profile']['note']}\n"
                + (f"Static smart contract audit leads ({sc_aud['summary']}):\n{sc_lines}\n\n" if sc_lines else "\n")
            )
            emit({"type": "note", "text": f"Smart contract audit: {sc_aud['summary']}"})

    is_goal = (mode == "goal")
    turbo = (mode == "antigravity") or (is_goal and "--turbo" in text)
    if turbo:
        emit({"type": "note", "text": "⚡ AntiGravity TURBO mode armed — full autonomous CLI tool access enabled" + (f" in {found_repo}" if found_repo else "")})

    # Jev (Vercel AI Gateway router) decides mode refinement, topology, and per-agent tailored commands
    emit({"type": "status", "agent": "zro", "anim": "scanning", "fallback": "ponder",
          "label": "Jev is routing commands", "sub": f"Vercel AI Gateway · {JEV.model}"})
    jev_plan = JEV.decide(text, "hunt" if (turbo or is_goal) else mode, N, is_sc=is_sc_repo, has_repo=bool(found_repo), fake=FAKE)
    effective_mode = "goal" if is_goal else ("antigravity" if turbo else (jev_plan.get("mode") if jev_plan.get("mode") in ("delegate", "hunt") else mode))
    effective_topo = topology if topology in swarm.EXPOSURE_MATRICES else jev_plan.get("topology", "sparse_ring")
    if topology == "sparse_ring" and jev_plan.get("topology") in swarm.EXPOSURE_MATRICES:
        effective_topo = jev_plan["topology"]
    emit({
        "type": "jev_route",
        "source": jev_plan.get("source", "jev"),
        "model": jev_plan.get("model", ""),
        "mode": effective_mode,
        "topology": effective_topo,
        "sc_action": jev_plan.get("sc_action", "none"),
        "rationale": jev_plan.get("rationale", ""),
        "dispatch": {N.get(k, k): v for k, v in (jev_plan.get("dispatch") or {}).items()},
    })
    rec["mode"] = effective_mode

    # In AntiGravity mode, automatically run Foundry fuzzing if Jev requested it on a local Foundry repo
    if turbo and found_repo and is_sc_repo and not FAKE and jev_plan.get("sc_action") in ("fuzz", "invariant", "suite"):
        emit({"type": "status", "agent": "zro", "anim": "work", "label": "AntiGravity auto-fuzzing", "sub": f"Foundry {jev_plan['sc_action']} in {found_repo.name}"})
        fz = sc.run_forge_fuzz(found_repo, invariant_only=(jev_plan["sc_action"] == "invariant"))
        mapctx += f"Automated AntiGravity Foundry run ({fz['summary']}):\n" + json.dumps(fz.get("cases", [])[:10], default=str)[:1400] + "\n\n"
        emit({"type": "note", "text": f"⚡ Auto-fuzz: {fz['summary']}"})

    def _mark_done(w: str):
        with JLOCK:
            JOB["done"].add(w)

    def _set_draft(d_txt: str):
        with JLOCK:
            JOB["draft"] = d_txt

    def _swarm_cli(a: str, p: str) -> dict:
        ovr = model_for("zro") if (a == lead and ("STAGE: SYNTHESIS DRAFT" in p or "STAGE: BOUNDED REVISION" in p or "Stage 5 FINAL QC" in p)) else ""
        return call_cli(a, p, turbo=turbo, cwd=found_repo, model_override=ovr)

    def _vault_dup_search(q: str) -> list[dict]:
        v = SETTINGS.vault
        return vault.search(v, q, k=6, skip_zro_jobs=False) if v else []

    def _deepen(qc_txt: str) -> str:
        return maps.extract_mentioned_files(repo_box[0], qc_txt) if repo_box[0] else ""

    def _exec_tools(agent_blob: str) -> str:
        out_txt, new_repo, _ = ztools.execute_harness_actions(agent_blob, DATA, repo_box[0], emit, fake=FAKE)
        if new_repo and new_repo != repo_box[0]:
            repo_box[0] = new_repo
        return out_txt

    if is_goal:
        res = swarm.run_goal_loop(
            task=text,
            lead=lead,
            names=N,
            vias={k: via_for(k) for k in AGENTS},
            context_block=ctx + mapctx,
            surface_info=surface_info,
            call_cli=_swarm_cli,
            emit=emit,
            get_injected=injected,
            get_all_subs=lambda: all_subs(N),
            remember=remember,
            mark_done=_mark_done,
            set_draft=_set_draft,
            vault_search_fn=_vault_dup_search,
            deepen_context_fn=_deepen,
            tool_exec_fn=_exec_tools,
            cancel_event=cancel_ev or threading.Event(),
            data_dir=DATA,
            dispatch_directives=jev_plan.get("dispatch"),
            jev_route=jev_plan,
            turbo=turbo,
            fake=FAKE,
            max_rounds=max_rounds,
        )
    elif effective_mode in ("hunt", "antigravity") or turbo:
        res = swarm.run_hunt_pipeline(
            task=text,
            mode=effective_mode,
            lead=lead,
            names=N,
            vias={k: via_for(k) for k in AGENTS},
            context_block=ctx + mapctx,
            surface_info=surface_info,
            call_cli=_swarm_cli,
            emit=emit,
            get_injected=injected,
            get_all_subs=lambda: all_subs(N),
            remember=remember,
            mark_done=_mark_done,
            set_draft=_set_draft,
            vault_search_fn=_vault_dup_search,
            data_dir=DATA,
            dispatch_directives=jev_plan.get("dispatch"),
            jev_route=jev_plan,
            turbo=turbo,
            fake=FAKE,
        )
    else:
        res = swarm.run_swarm_protocol(
            task=text,
            mode=effective_mode,
            lead=lead,
            names=N,
            vias={k: via_for(k) for k in AGENTS},
            context_block=ctx + mapctx,
            surface_info=surface_info,
            call_cli=_swarm_cli,
            task_mgr=TASK_MGR,
            emit=emit,
            get_injected=injected,
            get_all_subs=lambda: all_subs(N),
            remember=remember,
            mark_done=_mark_done,
            set_draft=_set_draft,
            data_dir=DATA,
            topology=effective_topo,
            dispatch_directives=jev_plan.get("dispatch"),
            jev_route=jev_plan,
            turbo=turbo,
        )
    rec.update(
        steps=res["steps"],
        final=res["final"],
        model=res["model"],
        secs=round(time.time() - t0, 1),
        outcome=res["outcome"],
        receipt_digest=res["receipt_digest"],
        proof_level=res["proof_level"],
        gates_passed=res["gates_passed"],
        claims=res["claims"],
        objections=res["objections"],
    )
    save_to_vault(rec, N, emit)
    emit({"type": "done", "secs": round(time.time() - t0, 1)})


# ---------------------------------------------------------------- maps
def run_map(repo: Path, emit, N: dict, inside_job=False) -> dict | None:
    mp = MAPPER
    emit({"type": "dm", "from": "zro", "to": mp, "text": f"Map {repo.name} so we can see what's done"})
    emit({"type": "status", "agent": mp, "anim": "scanning", "fallback": "work", "label": f"{N[mp]} is mapping {repo.name}",
          "sub": "Scanning files and git history (read-only)"})
    t0 = time.time()
    tree, meta = maps.scan(repo, progress=lambda c: emit({"type": "status", "agent": mp, "anim": "scanning", "fallback": "work",
                                                            "label": f"{N[mp]} is mapping {repo.name}", "sub": f"{c} files scanned"}))
    if not tree["children"]:
        emit({"type": "note", "text": f"{repo.name} has no source files to map"})
        return None
    maps.label_heuristic(tree)
    emit({"type": "status", "agent": mp, "anim": "whiteboard", "fallback": "work", "label": f"{N[mp]} is drawing the map",
          "sub": f"{tree['files']} files · {tree['loc']} lines · {AGENTS[mp]['via']}"})
    labels, by = {"summary": "", "areas": {}, "next": []}, "scan"
    try:
        ids = {a["id"] for a in maps.areas_for_model(tree)}
        out = call_cli(mp, maps.prompt(repo, tree, meta, N[mp]))
        labels, by = maps.parse_labels(out["text"], ids), N[mp]
    except (CliError, maps.MapError) as e:
        emit({"type": "note", "text": f"{N[mp]} couldn't label it ({e}); showing the scan-based map"})
    maps.apply_labels(tree, labels, by)
    m = {"id": maps.map_id(repo), "name": repo.name, "path": str(repo), "when": maps.now_str(), "mapper": N[mp], "mapper_key": mp,
         "summary": labels["summary"], "next": labels["next"], "git": meta["git"], "capped": meta["capped"],
         "secs": round(time.time() - t0, 1), "tree": maps.trim(tree)}
    m["md_name"] = vault.safe_name(f"{repo.name} map")
    v = SETTINGS.vault
    if v and SETTINGS.data.get("autosave"):
        try:
            cv = vault.write(v, f"Maps/{m['md_name']}.canvas", maps.canvas(m), unique=False)
            md = vault.write(v, f"Maps/{m['md_name']}.md", maps.markdown(m, str(cv.relative_to(v))), unique=False)
            m["vault"] = {"md": vault.uri(md), "canvas": vault.uri(cv), "rel": str(md.relative_to(v))}
        except (OSError, vault.VaultError) as e:
            emit({"type": "note", "text": f"Couldn't save the map to the vault: {e}"})
    maps.save(DATA, m)
    emit({"type": "dm", "from": mp, "to": "zro", "text": f"{repo.name} is {tree['progress']}% done. Map's up."})
    emit({"type": "map", "map": m, "inside_job": inside_job})
    return m


# ---------------------------------------------------------------- interrupts: async sub-agent delegation
def run_interrupt(agent: str, ask: str, emit, N: dict):
    t0 = time.time()
    if agent == "zro":
        picked, reason = JEV.pick_interrupt_agent(ask, N, fake=FAKE)
        emit({"type": "note", "text": f"Jev routed interrupt → {N[picked]} ({reason})"})
        agent = picked
    cli, me = cli_of(agent), N[agent]
    with JLOCK:
        active, task, draft = JOB.get("active"), JOB.get("text", ""), JOB.get("draft", "")
    jobctx = (f"The crew is mid-job on: {task}\n" + (f"Current draft:\n{draft[:1500]}\n" if draft else "") + "\n") if active else ""
    if not TASK_MGR.acquire_subagent():
        raise CliError("four async sub-agents are already running. Give them a sec")
    try:
        emit({"type": "status", "agent": agent, "anim": "phone-call", "fallback": "work", "label": f"{me} is briefing a sub-agent", "sub": AGENTS[cli]["via"]})
        role = "zro" if agent == "zro" else agent
        brief = call_cli(cli, prompt_for(role, jobctx + f"The user interrupted you with this:\n{ask}\n\nSpin up an isolated Zro sub-agent for it. "
                                          "Write the sub-agent's brief: what to do and what to hand back (max 70 words). Output only the brief.", N))["text"].strip()

        def _sub_runner(steers: list[str]) -> dict:
            steer_blk = ("\nLive steering instructions:\n" + "\n".join(f"- {s}" for s in steers) + "\n") if steers else ""
            return call_cli(cli, f"You are an isolated Zro async sub-agent working for {me}. Do exactly this and report back "
                                 f"in at most 160 words, plain text, no tool use.\n\n{jobctx}Brief from {me}:\n{brief}{steer_blk}")

        tid = TASK_MGR.spawn(agent, ask, _sub_runner, kind="subagent")
        emit({"type": "sub_start", "agent": agent, "id": tid, "ask": ask, "brief": brief})
        emit({"type": "status", "agent": agent, "anim": "typing-fast", "fallback": "work", "label": f"{me}'s sub-agent is on it", "sub": brief[:90]})
        out = TASK_MGR.collect(tid, timeout=TIMEOUT + 15)
        res = out["text"].strip()
        folded = False
        with JLOCK:
            if JOB.get("active"):
                JOB["subs"].append({"agent": agent, "ask": ask, "text": res, "task_id": tid}); folded = True
        emit({"type": "sub_result", "agent": agent, "id": tid, "text": res, "model": out["model"], "folded": folded,
              "late": folded and agent in JOB.get("done", set())})
        emit({"type": "done", "secs": round(time.time() - t0, 1)})
    finally:
        TASK_MGR.release_subagent()


def providers(check: bool = False) -> dict:
    out = {}
    for key, a in AGENTS.items():
        cli_bin = cli_backend_for(key)
        info = {"name": a["name"], "via": via_for(key), "cli": cli_bin, "installed": bool(shutil.which(cli_bin)) or FAKE}
        if check and info["installed"]:
            t = time.time()
            try:
                r = call_cli(key, "Reply with exactly: ZRO-OK")
                info.update(ok="ZRO-OK" in r["text"], model=r["model"])
            except CliError as e:
                info.update(ok=False, error=str(e))
            info["secs"] = round(time.time() - t, 1)
        out[key] = info
    ld = active_lead()
    return {"lead": ld, "lead_via": via_for(ld), "agents": out, "fake": FAKE, "models": saved_models(), "backends": saved_backends()}


def scroll_feed(cat: str = "memes", sub: str = "") -> list[dict]:
    """Fetch live embeddable doom-scroll items (Reddit media, YouTube Shorts/tech RSS, Hacker News)."""
    import hashlib
    import urllib.request
    import xml.etree.ElementTree as ET
    ua = "Mozilla/5.0 (X11; Linux x86_64) ZroScrollBreak/1.0"
    items: list[dict] = []

    if cat == "shorts":
        # Public YouTube Atom feeds (embeddable via youtube-nocookie.com/embed/<id>)
        channels = [
            ("Fireship", "UCsBjURrPoezykLs9EqgamOA"),
            ("LiveOverflow", "UClcE-kVhqyiHCcjYwcpfj9w"),
            ("Computerphile", "UC9-y-6csu5WGm29I7JiwpnA"),
            ("3Blue1Brown", "UCYO_jab_esuFRV4b17AJtAw"),
        ]
        ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
        for ch_name, cid in channels:
            try:
                req = urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}", headers={"User-Agent": ua})
                with urllib.request.urlopen(req, timeout=6) as r:
                    root = ET.fromstring(r.read())
                for entry in root.findall("a:entry", ns)[:5]:
                    vid = entry.findtext("yt:videoId", default="", namespaces=ns)
                    title = entry.findtext("a:title", default="", namespaces=ns)
                    if vid and re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
                        items.append({
                            "kind": "yt", "id": vid, "source": f"YouTube · {ch_name}",
                            "title": title[:140], "url": f"https://www.youtube.com/watch?v={vid}",
                        })
            except Exception:
                continue
        return items[:20]

    if cat == "hn":
        try:
            req = urllib.request.Request("https://hacker-news.firebaseio.com/v0/topstories.json", headers={"User-Agent": ua})
            with urllib.request.urlopen(req, timeout=6) as r:
                ids = json.loads(r.read().decode("utf-8"))[:15]
            for hid in ids:
                try:
                    req2 = urllib.request.Request(f"https://hacker-news.firebaseio.com/v0/item/{hid}.json", headers={"User-Agent": ua})
                    with urllib.request.urlopen(req2, timeout=4) as r2:
                        it = json.loads(r2.read().decode("utf-8")) or {}
                    if it.get("title"):
                        items.append({
                            "kind": "card", "id": f"hn-{hid}", "source": "Hacker News",
                            "title": str(it["title"])[:160],
                            "meta": f"▲ {it.get('score', 0)} · {it.get('descendants', 0)} comments · by {it.get('by', '')}",
                            "url": it.get("url") or f"https://news.ycombinator.com/item?id={hid}",
                        })
                except Exception:
                    continue
        except Exception:
            pass
        return items

    if cat == "sec":
        # Live security & systems feed from Lobste.rs + Hacker News security/crypto stories
        try:
            req = urllib.request.Request("https://lobste.rs/t/security.json", headers={"User-Agent": ua})
            with urllib.request.urlopen(req, timeout=6) as r:
                rows = json.loads(r.read().decode("utf-8"))[:15]
            for it in rows:
                if it.get("title"):
                    items.append({
                        "kind": "card", "id": f"lob-{it.get('short_id', '')}",
                        "source": "Lobste.rs · Security",
                        "title": str(it["title"])[:160],
                        "meta": f"▲ {it.get('score', 0)} · {it.get('comment_count', 0)} comments · {', '.join((it.get('tags') or [])[:3])}",
                        "url": it.get("url") or it.get("comments_url") or "",
                    })
        except Exception:
            pass
        return items

    # Live embedded meme / custom subreddit media feed via meme-api.com (no Reddit 429 blocks)
    clean_sub = re.sub(r"[^A-Za-z0-9_]", "", sub or "")[:40]
    api_url = f"https://meme-api.com/gimme/{clean_sub}/20" if clean_sub else "https://meme-api.com/gimme/ProgrammerHumor/20"
    try:
        req = urllib.request.Request(api_url, headers={"User-Agent": ua})
        with urllib.request.urlopen(req, timeout=7) as r:
            data = json.loads(r.read().decode("utf-8"))
        for m in (data.get("memes") or []):
            if m.get("nsfw"):
                continue
            img = str(m.get("url") or "")
            if img.startswith("https://"):
                items.append({
                    "kind": "media",
                    "id": f"mm-{hashlib.sha1(img.encode()).hexdigest()[:8]}",
                    "source": f"r/{m.get('subreddit', clean_sub or 'memes')}",
                    "title": str(m.get("title") or "")[:160],
                    "meta": f"▲ {m.get('ups', 0)} · by u/{m.get('author', '')}",
                    "video": "",
                    "image": img,
                    "url": str(m.get("postLink") or img),
                })
    except Exception:
        pass
    return items[:20]


# ---------------------------------------------------------------- HTTP
class H(BaseHTTPRequestHandler):
    server_version = "zro"

    def log_message(self, format, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), format % args))

    def _send(self, code, body: bytes, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj).encode())

    def _host_ok(self):
        host = self.headers.get("Host", "")
        return re.fullmatch(r"(127\.0\.0\.1|localhost):\d+", host) is not None

    def _api_ok(self):
        if not self._host_ok():
            return False
        origin = self.headers.get("Origin")
        if origin and origin != f"http://{self.headers.get('Host')}":
            return False
        return secrets.compare_digest(self.headers.get("X-Zro-Token", ""), TOKEN)

    def do_GET(self):
        if not self._host_ok():
            return self._send(421, b"bad host", "text/plain")
        path = self.path.split("?")[0]
        if path == "/healthz":
            return self._send(200, b"ok", "text/plain")
        if path in ("/", "/zro.html"):
            html = (ROOT / "zro.html").read_text()
            html = html.replace("<head>", f'<head>\n<meta name="zro-token" content="{TOKEN}">', 1)
            body = html.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: https:; media-src https: blob:; connect-src 'self'; frame-src https://platform.twitter.com https://www.tiktok.com https://www.instagram.com https://www.youtube-nocookie.com; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
            self.end_headers()
            return self.wfile.write(body)
        static = {"/zro-gallery.html": "text/html; charset=utf-8", "/zro-engine.js": "text/javascript",
                  **{f"/zro-pack-{k}.js": "text/javascript" for k in ("core", "a", "b", "c", "d")}}
        if path in static and (ROOT / path[1:]).is_file():
            return self._send(200, (ROOT / path[1:]).read_bytes(), static[path])
        if path.startswith("/api/") and not self._api_ok():
            return self._json(403, {"error": "forbidden"})
        if path == "/api/providers":
            return self._json(200, providers(check=False))
        if path == "/api/vault":
            return self._json(200, vault.status(SETTINGS))
        if path == "/api/vault/search":
            v = SETTINGS.vault
            q = (parse_qs(urlparse(self.path).query).get("q") or [""])[0][:200]
            return self._json(200, {"hits": vault.search(v, q, k=8) if v else []})
        if path == "/api/maps":
            return self._json(200, {"maps": maps.listing(DATA)})
        if path.startswith("/api/maps/"):
            m = maps.load(DATA, path.rsplit("/", 1)[1])
            return self._json(200, m) if m else self._json(404, {"error": "no such map"})
        if path == "/api/runs":
            return self._json(200, {"runs": swarm.list_receipts(DATA)})
        if path.startswith("/api/runs/"):
            r = swarm.load_receipt(DATA, path.rsplit("/", 1)[1])
            return self._json(200, r) if r else self._json(404, {"error": "no such run receipt"})
        if path == "/api/tasks":
            return self._json(200, {"tasks": TASK_MGR.list_tasks()})
        if path == "/api/sc/env":
            return self._json(200, sc.env_status())
        if path == "/api/jev":
            return self._json(200, JEV.status())
        if path == "/api/models":
            return self._json(200, models_status())
        if path == "/api/scroll/feed":
            qs = parse_qs(urlparse(self.path).query)
            cat = (qs.get("cat") or ["memes"])[0][:20]
            sub = (qs.get("sub") or [""])[0][:80]
            return self._json(200, {"cat": cat, "sub": sub, "items": scroll_feed(cat, sub)})
        if path == "/api/memory":
            with HLOCK:
                out = {
                    "threads": UI_MEMORY.get("threads") or {},
                    "goals": UI_MEMORY.get("goals") or [],
                    "goals_title": UI_MEMORY.get("goals_title") or "",
                    "mode": UI_MEMORY.get("mode") or "delegate",
                    "cur": UI_MEMORY.get("cur") or "zro",
                    "history_counts": {k: len(v) for k, v in HISTORY.items()},
                }
            return self._json(200, out)
        self._send(404, b"not found", "text/plain")

    def do_POST(self):
        if not self._api_ok():
            return self._json(403, {"error": "forbidden"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            max_len = 500_000 if self.path == "/api/memory" else 20_000
            if n > max_len:
                return self._json(413, {"error": "too large"})
            req = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self._json(400, {"error": "bad json"})
        if self.path == "/api/memory":
            with HLOCK:
                if isinstance(req.get("threads"), dict):
                    clean_t = {}
                    for k, rows in req["threads"].items():
                        if k in ("zro", *AGENTS) and isinstance(rows, list):
                            # Filter out non-serializable sub-agent widget placeholders, keep last 120 entries
                            clean_t[k] = [r for r in rows[-120:] if isinstance(r, list) and r and r[0] != "sub"]
                    UI_MEMORY["threads"] = clean_t
                if isinstance(req.get("goals"), list):
                    UI_MEMORY["goals"] = req["goals"][:12]
                if isinstance(req.get("goals_title"), str):
                    UI_MEMORY["goals_title"] = req["goals_title"][:80]
                if req.get("mode") in ("delegate", "hunt", "antigravity", "goal", "ask"):
                    UI_MEMORY["mode"] = req["mode"]
                if req.get("cur") in ("zro", *AGENTS):
                    UI_MEMORY["cur"] = req["cur"]
            save_memory()
            return self._json(200, {"ok": True})
        if self.path == "/api/memory/clear":
            ag = req.get("agent")
            with HLOCK:
                if req.get("all"):
                    HISTORY.clear()
                    UI_MEMORY["threads"] = {}
                    UI_MEMORY["goals"] = []
                    UI_MEMORY["goals_title"] = ""
                elif ag in ("zro", *AGENTS):
                    HISTORY.pop(ag, None)
                    (UI_MEMORY.get("threads") or {}).pop(ag, None)
            save_memory()
            return self._json(200, {"ok": True})
        if self.path == "/api/providers/check":
            return self._json(200, providers(check=True))
        if self.path == "/api/jev/check":
            return self._json(200, JEV.ping())
        if self.path == "/api/models":
            cur_b = saved_backends()
            if isinstance(req.get("backends"), dict):
                for k, v in req["backends"].items():
                    if k not in cur_b:
                        continue
                    if v not in VALID_CLIS:
                        return self._json(400, {"error": f"bad backend for {k}: {v}"})
                    cur_b[k] = v
                SETTINGS.data["backends"] = cur_b
            cur_m = saved_models()
            if isinstance(req.get("models"), dict):
                for k, v in req["models"].items():
                    if k not in cur_m:
                        continue
                    if not isinstance(v, str):
                        return self._json(400, {"error": f"bad model for {k}"})
                    s = v.strip()
                    if s and not MODEL_ID_RE.fullmatch(s):
                        return self._json(400, {"error": f"invalid model id for {k}: {s[:40]}"})
                    cur_m[k] = s
                SETTINGS.data["models"] = cur_m
            if "lead" in req:
                if req["lead"] not in AGENTS:
                    return self._json(400, {"error": f"lead must be one of {', '.join(AGENTS)}"})
                SETTINGS.data["lead"] = req["lead"]
            if "jev_model" in req and isinstance(req["jev_model"], str):
                jm = req["jev_model"].strip()
                if jm and not re.fullmatch(r"[a-z0-9._-]+/[a-z0-9._-]+", jm):
                    return self._json(400, {"error": "jev_model must look like provider/model-id"})
                if jm:
                    SETTINGS.data["jev_model"] = jm
            SETTINGS.save()
            return self._json(200, models_status())
        if self.path == "/api/jev/config":
            if "enabled" in req and isinstance(req["enabled"], bool):
                SETTINGS.data["jev_enabled"] = req["enabled"]
            if isinstance(req.get("model"), str) and re.fullmatch(r"[a-z0-9._-]+/[a-z0-9._-]+", req["model"].strip()):
                SETTINGS.data["jev_model"] = req["model"].strip()
            if isinstance(req.get("api_key"), str):
                JEV.save_key(req["api_key"])
            SETTINGS.save()
            return self._json(200, JEV.status())
        if self.path == "/api/jev/route":
            text = str(req.get("text") or "").strip()
            if not text or len(text) > MAX_TEXT:
                return self._json(400, {"error": "need 1-4000 chars of text"})
            N = clean_names(req.get("names"))
            plan = JEV.decide(text, req.get("mode", "delegate"), N, is_sc=bool(req.get("is_sc")), has_repo=bool(req.get("has_repo")), fake=FAKE)
            return self._json(200, plan)
        if self.path == "/api/vault":
            try:
                if "vault" in req:
                    SETTINGS.data["vault"] = str(vault.check_vault_path(req["vault"], create=bool(req.get("create")))) if req["vault"] else None
                for k in ("autosave", "context"):
                    if isinstance(req.get(k), bool):
                        SETTINGS.data[k] = req[k]
                SETTINGS.save()
            except (vault.VaultError, OSError) as e:
                return self._json(400, {"error": str(e)})
            return self._json(200, vault.status(SETTINGS))
        if self.path == "/api/map":
            try:
                repo = maps.check_repo(req.get("path"))
            except maps.MapError as e:
                return self._json(400, {"error": str(e)})
            N = clean_names(req.get("names"))
            return self._stream(lambda emit: (run_map(repo, emit, N), emit({"type": "done", "secs": 0})))
        if self.path == "/api/interrupt":
            agent, ask = req.get("agent"), req.get("text")
            if agent not in ("zro", *AGENTS) or not isinstance(ask, str) or not ask.strip() or len(ask) > 2000:
                return self._json(400, {"error": "need agent and 1-2000 chars of text"})
            N = clean_names(req.get("names"))
            return self._stream(lambda emit: run_interrupt(agent, ask.strip(), emit, N))
        if self.path == "/api/tasks/steer":
            tid, inst = req.get("task_id"), req.get("instruction")
            if not isinstance(tid, str) or not isinstance(inst, str) or not inst.strip():
                return self._json(400, {"error": "need task_id and instruction"})
            updated = TASK_MGR.steer(tid, inst)
            return self._json(200, {"task": updated}) if updated else self._json(404, {"error": "no such task"})
        if self.path == "/api/sc/inspect":
            try:
                repo = maps.check_repo(req.get("path"))
            except maps.MapError as e:
                return self._json(400, {"error": str(e)})
            return self._json(200, {"project": sc.detect_sc_project(repo), "audit": sc.builtin_sc_audit(repo)})
        if self.path == "/api/sc/run":
            try:
                repo = maps.check_repo(req.get("path"))
            except maps.MapError as e:
                return self._json(400, {"error": str(e)})
            action = req.get("action", "audit")
            if action not in ("audit", "fuzz", "invariant", "slither", "aderyn", "halmos", "echidna", "medusa", "suite"):
                return self._json(400, {"error": "unknown smart contract action"})
            fuzz_runs = int(req.get("fuzz_runs") or 1024)
            match_test = str(req.get("match_test") or "")[:120]
            match_contract = str(req.get("match_contract") or "")[:120]
            seed = str(req.get("seed") or "")[:70]
            return self._stream(lambda emit: sc.run_sc_action(
                repo, action, emit, DATA,
                fuzz_runs=fuzz_runs, match_test=match_test, match_contract=match_contract, seed=seed,
            ))
        if self.path == "/api/stop":
            with JLOCK:
                ev = JOB.get("cancel")
                was_active = bool(JOB.get("active"))
                if isinstance(ev, threading.Event):
                    ev.set()
            return self._json(200, {"stopped": was_active})
        if self.path != "/api/run":
            return self._json(404, {"error": "not found"})
        agent, mode, text = req.get("agent"), req.get("mode", "delegate"), req.get("text")
        topology = req.get("topology", "sparse_ring")
        max_rounds = int(req.get("max_rounds") or GOAL_MAX_ROUNDS)
        if agent not in ("zro", *AGENTS) or mode not in ("delegate", "hunt", "antigravity", "goal", "ask") or not isinstance(text, str) \
                or not text.strip() or len(text) > MAX_TEXT:
            return self._json(400, {"error": "need agent, mode (delegate|hunt|antigravity|goal|ask) and 1-4000 chars of text"})

        N = clean_names(req.get("names"))
        return self._stream(lambda emit: run_job(agent, mode, text.strip(), emit, N, topology=topology, max_rounds=max_rounds))

    def _stream(self, fn):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        lock = threading.Lock()

        def emit(ev):
            with lock:
                self.wfile.write(f"data: {json.dumps(ev, default=list)}\n\n".encode())
                self.wfile.flush()
        try:
            fn(emit)
        except CliError as e:
            emit({"type": "error", "text": str(e)})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:  # keep the stream well-formed
            emit({"type": "error", "text": f"server error: {e.__class__.__name__}"})


def load_token():
    """Keep the API token stable across restarts so an open app window keeps working."""
    global TOKEN
    f = DATA / "token"
    try:
        t = f.read_text().strip()
        if re.fullmatch(r"[A-Za-z0-9_-]{24,64}", t):
            TOKEN = t
            return
    except OSError:
        pass
    DATA.mkdir(parents=True, exist_ok=True)
    fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write(TOKEN)


def main():
    global FAKE
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=18790)
    ap.add_argument("--fake", action="store_true", help="don't call real CLIs (UI testing)")
    a = ap.parse_args()
    FAKE = a.fake
    load_token()
    load_memory()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), H)
    print(f"Zro is up: http://127.0.0.1:{a.port}/  (lead: {AGENTS[LEAD]['via']}{', FAKE mode' if FAKE else ''})", flush=True)
    try:
        srv.serve_forever()
    finally:
        shutil.rmtree(WORKDIR, ignore_errors=True)


if __name__ == "__main__":
    main()
