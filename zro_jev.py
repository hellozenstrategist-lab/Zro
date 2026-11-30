"""Jev — AI command & message router for the Zro swarm, powered by Vercel AI Gateway.

Jev inspects incoming user commands/messages before the swarm runs and decides:
- Which mode & Anti Convergence topology to use (hunt vs delegate, sparse_ring vs partial_pair)
- Which crew members (Nyx, Sol, Vex, Ace) should handle what specific focus/command
- Whether local smart contract tools (audit, forge fuzz, invariant) should run in preflight
- Which commander is best suited for an interrupt sub-agent

Secrets hygiene: the Vercel AI Gateway API key (vck_...) is stored ONLY in `<data_dir>/jev.key`
(0600 permissions) or read from environment variables — never hardcoded in source files.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

GATEWAY_URL = os.environ.get("ZRO_JEV_URL", "https://ai-gateway.vercel.sh/v1/chat/completions")
DEFAULT_MODEL = os.environ.get("ZRO_JEV_MODEL", "openai/gpt-4o-mini")
FALLBACK_MODELS = ("openai/gpt-4o-mini", "google/gemini-2.5-flash", "anthropic/claude-haiku-4.5")
WORKERS = ("neon", "claude", "grok", "gpt")
VALID_TOPOLOGIES = ("sparse_ring", "partial_pair", "full")
VALID_SC_ACTIONS = ("none", "audit", "fuzz", "invariant", "suite")


class JevError(Exception):
    pass


def _mask(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 10:
        return key[:3] + "…"
    return f"{key[:8]}…{key[-4:]}"


class JevRouter:
    """Vercel AI Gateway dispatcher for Zro."""

    def __init__(self, data_dir: Path, settings=None):
        self.data_dir = data_dir
        self.settings = settings
        self.key_path = data_dir / "jev.key"

    def get_key(self) -> str:
        for env_name in ("VERCEL_AI_GATEWAY_API_KEY", "VERCEL_AI_API_KEY", "AI_GATEWAY_API_KEY"):
            v = os.environ.get(env_name, "").strip()
            if v:
                return v
        try:
            if self.key_path.is_file():
                return self.key_path.read_text(encoding="utf-8").strip()
        except OSError:
            pass
        return ""

    def save_key(self, raw: str):
        key = raw.strip()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        if not key:
            try:
                self.key_path.unlink()
            except FileNotFoundError:
                pass
            return
        fd = os.open(self.key_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(key)

    @property
    def enabled(self) -> bool:
        if self.settings is not None and "jev_enabled" in self.settings.data:
            return bool(self.settings.data["jev_enabled"])
        return bool(self.get_key())

    @property
    def model(self) -> str:
        if self.settings is not None and self.settings.data.get("jev_model"):
            return str(self.settings.data["jev_model"])
        return DEFAULT_MODEL

    def status(self) -> dict:
        key = self.get_key()
        return {
            "name": "Jev",
            "role": "AI Command & Message Router",
            "provider": "Vercel AI Gateway",
            "gateway_url": GATEWAY_URL,
            "model": self.model,
            "configured": bool(key),
            "enabled": self.enabled and bool(key),
            "key_masked": _mask(key),
        }

    def _call_gateway(self, system: str, user: str, max_tokens: int = 420, timeout: int = 25) -> tuple[str, str]:
        key = self.get_key()
        if not key:
            raise JevError("Jev Vercel AI key is not configured")

        models_to_try = [self.model] + [m for m in FALLBACK_MODELS if m != self.model]
        last_err = ""
        for mdl in models_to_try:
            payload = {
                "model": mdl,
                "temperature": 0.1,
                "max_tokens": max_tokens,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            }
            req = urllib.request.Request(
                GATEWAY_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                    "User-Agent": "Zro-Jev-Router/1.0",
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                choices = body.get("choices") or []
                msg = (choices[0].get("message") or {}).get("content") if choices else None
                if isinstance(msg, str) and msg.strip():
                    return msg.strip(), body.get("model") or mdl
                last_err = f"empty response from {mdl}"
            except urllib.error.HTTPError as e:
                err_txt = ""
                try:
                    err_txt = e.read().decode("utf-8", errors="ignore")[:220]
                except Exception:
                    pass
                last_err = f"HTTP {e.code} ({mdl}): {err_txt}"
                if e.code in (401, 403):
                    raise JevError(f"Vercel AI auth failed: {last_err}") from e
            except Exception as e:
                last_err = f"{mdl}: {e}"
        raise JevError(f"Vercel AI Gateway failed: {last_err}")

    def ping(self) -> dict:
        t0 = time.time()
        try:
            txt, mdl = self._call_gateway(
                "You are Jev, Zro's router. Reply with exactly: JEV-OK",
                "Health check.",
                max_tokens=16,
                timeout=15,
            )
            return {
                "ok": "JEV-OK" in txt.upper() or bool(txt),
                "model": mdl,
                "reply": txt[:60],
                "secs": round(time.time() - t0, 2),
            }
        except JevError as e:
            return {"ok": False, "error": str(e), "secs": round(time.time() - t0, 2)}

    def _heuristic_decide(self, text: str, mode: str, names: dict[str, str], is_sc: bool = False) -> dict:
        low = text.lower()
        hunt_kw = any(w in low for w in ("bug", "vuln", "exploit", "audit", "reentrancy", "fuzz", "invariant", "bypass", "security", "inject", "oracle", "flashloan"))
        chosen_mode = "hunt" if (mode == "hunt" or hunt_kw) else mode
        sc_action = "none"
        if is_sc:
            if "invariant" in low:
                sc_action = "invariant"
            elif "fuzz" in low:
                sc_action = "fuzz"
            elif hunt_kw or "audit" in low or "contract" in low:
                sc_action = "audit"
        return {
            "source": "heuristic",
            "model": "local-fallback",
            "mode": chosen_mode if chosen_mode in ("delegate", "hunt", "ask") else mode,
            "topology": "sparse_ring" if chosen_mode == "hunt" else "partial_pair",
            "sc_action": sc_action,
            "primary_agents": list(WORKERS),
            "dispatch": {
                "neon": f"Focus on concrete code mechanisms, root causes, and candidate fixes for: {text[:160]}",
                "claude": f"Focus on scope, security invariants, trust boundaries, and authority assumptions for: {text[:160]}",
                "grok": f"Stress-test hypotheses with counterexamples, blockers, and false-positive checks for: {text[:160]}",
                "gpt": f"Verify source-observed evidence vs leads, negative controls, and bounded impact for: {text[:160]}",
            },
            "rationale": f"Routed across all 4 crew with {'sparse_ring' if chosen_mode == 'hunt' else 'partial_pair'} topology.",
        }

    def decide(
        self,
        text: str,
        mode: str,
        names: dict[str, str],
        *,
        is_sc: bool = False,
        has_repo: bool = False,
        fake: bool = False,
    ) -> dict:
        """Ask Jev (via Vercel AI Gateway) how to route commands & messages across Zro's crew."""
        if fake or not self.enabled or not self.get_key():
            out = self._heuristic_decide(text, mode, names, is_sc=is_sc)
            if fake:
                out["source"] = "jev-fake"
                out["model"] = "fake-jev"
            return out

        system = (
            "You are Jev, the fast AI command & message router for the Zro multi-agent Anti Convergence swarm.\n"
            "Your job is to inspect the user's request and output ONLY a single valid JSON object (no markdown fences) "
            "deciding how commands and tailored directives are routed to the 4 crew agents:\n"
            f"- neon ({names.get('neon', 'Nyx')}): Stage 1 Scout — scouts target/codebase/contracts for concrete candidate bugs\n"
            f"- claude ({names.get('claude', 'Sol')}): Stage 2 Legitimacy Verifier — checks if scouted leads are real, reachable, and not false positives\n"
            f"- grok ({names.get('grok', 'Vex')}): Stage 3 Online Duplication Checker — checks public advisories, CVEs, GitHub issues & audit reports for duplicates\n"
            f"- gpt ({names.get('gpt', 'Ace')}): Stage 4 Obsidian Vault Checker — checks prior notes & Zro/Jobs in the user's Obsidian vault for duplicates\n\n"
            "JSON schema:\n"
            '{"mode": "delegate|hunt", "topology": "sparse_ring|partial_pair|full", '
            '"sc_action": "none|audit|fuzz|invariant|suite", '
            '"primary_agents": ["neon","claude","grok","gpt"], '
            '"dispatch": {"neon": "<tailored 1-sentence command>", "claude": "<...>", "grok": "<...>", "gpt": "<...>"}, '
            '"rationale": "<1 concise sentence explaining the routing decision>"}\n\n'
            "Rules:\n"
            "- Prefer mode='hunt' and topology='sparse_ring' for security audits, bug hunting, and smart contract reviews.\n"
            "- Only set sc_action != 'none' when is_smart_contract_repo=true.\n"
            "- Keep every dispatch directive concrete, specific to the user's task, and under 30 words."
        )
        user = (
            f"Requested mode: {mode}\n"
            f"Has local repo path: {has_repo}\n"
            f"Is smart contract repo: {is_sc}\n"
            f"User message:\n{text[:2200]}"
        )
        t0 = time.time()
        try:
            raw, mdl = self._call_gateway(system, user, max_tokens=420, timeout=20)
            i, j = raw.find("{"), raw.rfind("}")
            if i < 0 or j <= i:
                raise JevError("Jev did not return JSON")
            d = json.loads(raw[i : j + 1])
            chosen_mode = d.get("mode") if d.get("mode") in ("delegate", "hunt") else mode
            # Never downgrade an explicit Bug Hunt to delegate
            if mode == "hunt":
                chosen_mode = "hunt"
            topo = d.get("topology") if d.get("topology") in VALID_TOPOLOGIES else ("sparse_ring" if chosen_mode == "hunt" else "partial_pair")
            sc_act = d.get("sc_action") if (is_sc and d.get("sc_action") in VALID_SC_ACTIONS) else "none"
            raw_disp = d.get("dispatch") if isinstance(d.get("dispatch"), dict) else {}
            dispatch = {w: str(raw_disp.get(w, "")).strip()[:240] for w in WORKERS if str(raw_disp.get(w, "")).strip()}
            prim = [w for w in (d.get("primary_agents") or WORKERS) if w in WORKERS] or list(WORKERS)
            return {
                "source": "jev-vercel",
                "model": mdl,
                "secs": round(time.time() - t0, 2),
                "mode": chosen_mode,
                "topology": topo,
                "sc_action": sc_act,
                "primary_agents": prim,
                "dispatch": dispatch,
                "rationale": str(d.get("rationale") or "Jev routed tailored commands across the crew.")[:220],
            }
        except Exception as e:
            fb = self._heuristic_decide(text, mode, names, is_sc=is_sc)
            fb["fallback_reason"] = str(e)[:180]
            return fb

    def pick_interrupt_agent(self, ask: str, names: dict[str, str], fake: bool = False) -> tuple[str, str]:
        """When an interrupt targets Zro, Jev picks the best crew commander for the sub-agent."""
        if fake or not self.enabled or not self.get_key():
            low = ask.lower()
            if any(w in low for w in ("fuzz", "reentrancy", "counterexample", "break", "false positive")):
                return "grok", "Skeptic/Falsifier best fits adversarial verification"
            if any(w in low for w in ("invariant", "scope", "auth", "role", "trust")):
                return "claude", "Framer/Invariant Analyst best fits scope & authority check"
            if any(w in low for w in ("repro", "impact", "verify", "control", "evidence")):
                return "gpt", "Verifier/Impact Auditor best fits evidence & impact check"
            return "neon", "Builder/Mechanism Explorer best fits implementation/mechanism check"
        system = (
            "You are Jev, Zro's router. Pick the single best crew member (neon, claude, grok, or gpt) to handle "
            "this mid-job sub-agent interrupt. Reply ONLY with JSON: {\"agent\": \"neon|claude|grok|gpt\", \"reason\": \"<short>\"}"
        )
        try:
            raw, _ = self._call_gateway(system, f"Interrupt ask: {ask[:600]}", max_tokens=80, timeout=12)
            i, j = raw.find("{"), raw.rfind("}")
            d = json.loads(raw[i : j + 1])
            ag = d.get("agent")
            if ag in WORKERS:
                return ag, str(d.get("reason") or "Routed by Jev")[:140]
        except Exception:
            pass
        return "grok", "Fallback to Skeptic"
