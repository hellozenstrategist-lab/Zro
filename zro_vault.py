"""Obsidian vault integration for Zro.

An Obsidian vault is just a folder of Markdown files, so the integration is file based:
- detect: read Obsidian's own vault list (obsidian.json; native, flatpak and snap installs)
- write: jobs, maps and crew profiles go to <vault>/Zro/... as Markdown with frontmatter, callouts,
  [[wikilinks]] and mermaid, plus a JSON Canvas (.canvas) file for each map
- read: keyword search over the vault's .md files, used as optional context for Zro
- open: obsidian://open?path=... deep links

All writes are confined to <vault>/Zro/. Nothing outside that folder is ever modified.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import threading
from pathlib import Path

HOME = Path.home()
OBSIDIAN_CONFIGS = [
    HOME / ".config/obsidian/obsidian.json",
    HOME / ".var/app/md.obsidian.Obsidian/config/obsidian/obsidian.json",
    HOME / "snap/obsidian/current/.config/obsidian/obsidian.json",
    HOME / "Library/Application Support/obsidian/obsidian.json",
]
SUB = "Zro"
_lock = threading.Lock()


class VaultError(Exception):
    pass


# ---------------------------------------------------------------- settings
class Settings:
    def __init__(self, path: Path):
        self.path = path
        self.data = {"vault": None, "autosave": True, "context": True}
        try:
            self.data.update(json.loads(path.read_text()))
        except (OSError, ValueError):
            pass

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=1))
        os.replace(tmp, self.path)

    @property
    def vault(self) -> Path | None:
        v = self.data.get("vault")
        return Path(v) if v and Path(v).is_dir() else None


def detect_vaults() -> list[dict]:
    """Vaults Obsidian itself knows about."""
    out, seen = [], set()
    for cfg in OBSIDIAN_CONFIGS:
        try:
            d = json.loads(cfg.read_text())
        except (OSError, ValueError):
            continue
        for v in (d.get("vaults") or {}).values():
            p = v.get("path")
            if p and p not in seen and Path(p).is_dir():
                seen.add(p)
                out.append({"path": p, "name": Path(p).name, "open": bool(v.get("open")), "source": str(cfg)})
    return out


def check_vault_path(raw: str, create: bool = False) -> Path:
    if not isinstance(raw, str) or not raw.strip():
        raise VaultError("Pick a folder for the vault")
    p = Path(os.path.expanduser(raw.strip()))
    if not p.is_absolute():
        raise VaultError("Use a full path, like ~/Documents/My Vault")
    p = p.resolve()
    if p in (Path("/"), HOME) or len(p.parts) < 3:
        raise VaultError("That folder is too broad for a vault")
    if not p.exists():
        if not create:
            raise VaultError("That folder doesn't exist yet. Use “Create vault” to make it")
        (p / ".obsidian").mkdir(parents=True)
    if not p.is_dir():
        raise VaultError("That path is a file, not a folder")
    return p


def status(st: Settings) -> dict:
    v = st.vault
    info = {"vault": str(v) if v else None, "autosave": st.data["autosave"], "context": st.data["context"],
            "detected": detect_vaults(), "is_obsidian": bool(v and (v / ".obsidian").is_dir())}
    if v:
        info["name"] = v.name
        info["notes"] = sum(1 for _ in _md_files(v, limit=20000))
        info["recent"] = recent(v)
    return info


# ---------------------------------------------------------------- writing (confined to <vault>/Zro)
_bad = re.compile(r'[\\/:*?"<>|#^\[\]\x00-\x1f]+')


def safe_name(s: str, n: int = 60) -> str:
    s = _bad.sub(" ", s).strip().strip(".")
    s = re.sub(r"\s+", " ", s)[:n].strip()
    return s or "untitled"


def _target(vault: Path, rel: str) -> Path:
    base = (vault / SUB).resolve()
    t = (base / rel).resolve()
    if base != t and base not in t.parents:
        raise VaultError("refusing to write outside the vault's Zro folder")
    return t


def write(vault: Path, rel: str, content: str, unique: bool = True) -> Path:
    with _lock:
        t = _target(vault, rel)
        t.parent.mkdir(parents=True, exist_ok=True)
        if unique and t.exists():
            stem, suf, i = t.stem, t.suffix, 2
            while (t.parent / f"{stem} {i}{suf}").exists():
                i += 1
            t = t.parent / f"{stem} {i}{suf}"
        tmp = t.with_name(t.name + ".zro-tmp")
        tmp.write_text(content, encoding="utf-8")
        os.replace(tmp, t)
        return t


def uri(path: Path) -> str:
    from urllib.parse import quote
    return "obsidian://open?path=" + quote(str(path))


def _fm(d: dict) -> str:
    lines = ["---"]
    for k, v in d.items():
        if isinstance(v, list):
            lines.append(f"{k}:")
            lines += [f"  - {json.dumps(x, ensure_ascii=False)}" for x in v]
        else:
            lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
    return "\n".join(lines + ["---", ""])


def _quote(text: str) -> str:
    return "\n".join("> " + ln for ln in (text.strip() or "(empty)").splitlines())


CREW_ROLE = {"zro": "Lead · runs the crew", "neon": "Drafter", "claude": "Review 1", "grok": "Review 2", "gpt": "Final call"}


def ensure_crew(vault: Path, names: dict, vias: dict):
    for k, nm in names.items():
        t = _target(vault, f"Crew/{safe_name(nm)}.md")
        if t.exists():
            continue
        write(vault, f"Crew/{safe_name(nm)}.md", _fm({"zro": "crew", "role": CREW_ROLE.get(k, ""), "runs_on": vias.get(k, ""),
                                                      "tags": ["zro", "zro/crew"]}) +
              f"# {nm}\n\n{CREW_ROLE.get(k, '')} in your Zro crew. Runs on {vias.get(k, 'your subscription')}.\n\n"
              f"Jobs that {nm} worked on link here, so the backlinks pane shows {nm}'s history.\n", unique=False)


def save_job(vault: Path, job: dict, names: dict, vias: dict) -> Path:
    """job: {text, mode, agent, steps:[{agent, kind, text, verdict?}], final, model, secs, subs:[...]}"""
    ensure_crew(vault, names, vias)
    now = dt.datetime.now()
    link = lambda k: f"[[{SUB}/Crew/{safe_name(names.get(k, k))}|{names.get(k, k)}]]"
    who = sorted({s["agent"] for s in job["steps"]} | {job["agent"]})
    verdicts = {names[s["agent"]]: s["verdict"].upper() for s in job["steps"] if s.get("verdict")}
    fm = {"zro": "job", "date": now.strftime("%Y-%m-%d %H:%M"), "mode": job["mode"], "crew": [names.get(k, k) for k in who],
          "model": job.get("model", ""), "seconds": job.get("secs", 0), "tags": ["zro", f"zro/{job['mode']}"]}
    if verdicts:
        fm["verdicts"] = [f"{k}: {v}" for k, v in verdicts.items()]
    if job.get("outcome"):
        fm["outcome"] = job["outcome"]
    if job.get("receipt_digest"):
        fm["receipt"] = job["receipt_digest"][:16]
    if job.get("proof_level"):
        fm["proof_level"] = job["proof_level"]
    if job.get("gates_passed") is not None:
        fm["gates_passed"] = f"{job['gates_passed']}/12"
    title = re.sub(r"~?/[^\s'\"`]+", lambda mm: Path(mm.group(0).rstrip("/")).name, job["text"].strip().splitlines()[0])[:90]
    body = [f"# {title}", "",
            f"**You → {link(job['agent'])}** · {job['mode']} · {now:%b %d, %H:%M}", "", _quote(job["text"]), ""]
    if job.get("receipt_digest"):
        body += [f"> [!info] Receipt `sha256:{job['receipt_digest'][:16]}` · Outcome: **{job.get('outcome', '')}** · Proof: **{job.get('proof_level', 'RED')}** · Gates: **{job.get('gates_passed', 0)}/12**", ""]
    if job.get("vault_notes"):
        body += ["Context Zro read from this vault: " + ", ".join(f"[[{n}]]" for n in job["vault_notes"]), ""]
    if job.get("map"):
        body += [f"Codebase map: [[{SUB}/Maps/{job['map']}]]", ""]
    if job.get("claims"):
        body += ["## Candidate Claims", "", "| ID | Claim | Location | Observation | Impact |", "|---|---|---|---|---|"]
        for c in job["claims"][:16]:
            body.append(f"| `{c['id']}` | {c['title'].replace('|', '/')} | `{c['location'].replace('|', '/')}` | {c['observation']} | {c['impact']} |")
        body.append("")
    if job.get("objections"):
        body += ["> [!warning] Preserved Objections"]
        for who_obj, reason in job["objections"].items():
            body.append(f"> - **{who_obj}**: {reason}")
        body.append("")
    kinds = {"brief": ("note", "brief"), "proposal": ("abstract", "isolated proposal"), "compare": ("info", "bounded comparison"),
             "draft": ("example", "draft D_1"), "revision": ("example", "revision D_2"), "review": ("check", "review"), "sub": ("tip", "sub-agent"),
             "scout": ("abstract", "1. Scout"), "legit_check": ("check", "2. Legitimacy check"), "online_dup": ("info", "3. Online dup check"),
             "vault_dup": ("note", "4. Obsidian vault check"), "final_qc": ("success", "5. Final QC & report")}
    for s in job["steps"]:
        c, label = kinds.get(s["kind"], ("note", s["kind"]))
        if s.get("verdict") == "revise":
            c = "warning"
        extra = f" · **{s['verdict'].upper()}**" if s.get("verdict") else ""
        body += [f"> [!{c}]- {names.get(s['agent'], s['agent'])} · {label}{extra}", _quote(s["text"]), ""]
    if job.get("final"):
        body += ["## Result", "", job["final"].strip(), ""]
    body += ["---", f"Crew: {' · '.join(link(k) for k in who)}", ""]
    slug = safe_name(re.sub(r"~?/[^\s'\"`]+", lambda mm: Path(mm.group(0).rstrip("/")).name, job["text"].strip().splitlines()[0]), 50)
    return write(vault, f"Jobs/{now:%Y-%m-%d %H%M} {slug}.md", _fm(fm) + "\n".join(body))


# ---------------------------------------------------------------- reading
SKIP_DIRS = {".obsidian", ".trash", ".git", "node_modules"}


def _md_files(vault: Path, limit: int = 4000):
    n = 0
    for root, dirs, files in os.walk(vault):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for f in files:
            if f.endswith(".md"):
                yield Path(root) / f
                n += 1
                if n >= limit:
                    return


def recent(vault: Path, n: int = 8) -> list[dict]:
    base = vault / SUB
    if not base.is_dir():
        return []
    items = sorted((p for p in base.rglob("*") if p.suffix in (".md", ".canvas")), key=lambda p: p.stat().st_mtime, reverse=True)[:n]
    return [{"name": p.stem + (" · canvas" if p.suffix == ".canvas" else ""), "kind": p.parent.name, "rel": str(p.relative_to(vault)), "uri": uri(p),
             "when": dt.datetime.fromtimestamp(p.stat().st_mtime).strftime("%b %d %H:%M")} for p in items]


STOP = set("the a an and or of to in on for with is are be this that it its as at by from my your our we you i me "
           "please can could would should will just make do does how what why when which who about into over".split())


def search(vault: Path, query: str, k: int = 4, skip_zro_jobs: bool = False) -> list[dict]:
    terms = [t for t in re.findall(r"[a-z0-9][a-z0-9_-]{2,}", query.lower()) if t not in STOP][:12]
    if not terms:
        return []
    scored = []
    for p in _md_files(vault):
        rel = p.relative_to(vault)
        if skip_zro_jobs and rel.parts[:2] == (SUB, "Jobs"):
            continue
        try:
            if p.stat().st_size > 400_000:
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        low, title = txt.lower(), p.stem.lower()
        score = sum(low.count(t) + 6 * title.count(t) for t in terms)
        if score:
            i = min((low.find(t) for t in terms if t in low), default=0)
            snip = re.sub(r"\s+", " ", txt[max(0, i - 160): i + 340]).strip()
            scored.append((score, {"note": str(rel.with_suffix("")), "title": p.stem, "snippet": snip, "uri": uri(p)}))
    scored.sort(key=lambda x: -x[0])
    return [d for _, d in scored[:k]]


def context_block(hits: list[dict]) -> str:
    if not hits:
        return ""
    parts = [f"[[{h['note']}]]: …{h['snippet']}…" for h in hits]
    return ("Notes from the user's Obsidian vault that may be relevant (cite them as [[note]] if you use them):\n" +
            "\n".join(parts)[:2200] + "\n\n")
