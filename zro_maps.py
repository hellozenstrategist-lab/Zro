"""Codebase maps for Zro: scan a local repo (read-only), have a crew member label what's done, and export.

The scan never runs code from the repo and only reads file sizes, line counts, TODO/FIXME markers,
test-file names and git metadata (log/status with --no-optional-locks). Only the structure, counts,
README head and recent commit subjects go to the model; file contents do not.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "env", "dist", "build", "target", "vendor", ".next",
        ".cache", "coverage", ".mypy_cache", ".pytest_cache", ".tox", ".idea", ".vscode", "site-packages", ".gradle", "Pods"}
LANG = {".py": "Python", ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript", ".jsx": "JavaScript", ".ts": "TypeScript",
        ".tsx": "TypeScript", ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin", ".swift": "Swift", ".rb": "Ruby",
        ".php": "PHP", ".c": "C", ".h": "C", ".cc": "C++", ".cpp": "C++", ".hpp": "C++", ".cs": "C#", ".sh": "Shell",
        ".html": "HTML", ".css": "CSS", ".scss": "CSS", ".vue": "Vue", ".svelte": "Svelte", ".sql": "SQL", ".md": "Markdown",
        ".json": "JSON", ".yaml": "YAML", ".yml": "YAML", ".toml": "TOML", ".lua": "Lua", ".dart": "Dart", ".ex": "Elixir",
        ".sol": "Solidity", ".vy": "Vyper", ".move": "Move", ".cairo": "Cairo", ".yul": "Yul"}
CODEISH = set(LANG) - {".json", ".md"}
TEST_RE = re.compile(r"(^test_.*\.py$|.*_test\.(py|go)$|.*\.(test|spec)\.[cm]?[jt]sx?$|^test.*\.(js|ts)$|.*\.t\.sol$|^test_.*\.sol$)", re.I)
TODO_RE = re.compile(rb"\b(TODO|FIXME|XXX|HACK)\b")
STATUSES = ("done", "wip", "todo", "risk")
SCORE = {"done": 100, "wip": 55, "risk": 35, "todo": 5}
MAX_FILES, MAX_READ = 6000, 400_000


class MapError(Exception):
    pass


def check_repo(raw: str) -> Path:
    if not isinstance(raw, str) or not raw.strip():
        raise MapError("Give me a folder to map")
    p = Path(os.path.expanduser(raw.strip()))
    if not p.is_absolute():
        raise MapError("Use a full path, like ~/Projects/my-app")
    p = p.resolve()
    if not p.is_dir():
        raise MapError("That folder doesn't exist")
    if p in (Path("/"), Path.home()) or len(p.parts) < 3:
        raise MapError("That's too broad. Pick a project folder")
    return p


def _git(repo: Path, *args, timeout=15) -> str:
    try:
        r = subprocess.run(["git", "--no-optional-locks", "-c", "core.quotepath=off", "-C", str(repo), *args],
                           capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def git_info(repo: Path) -> dict:
    prefix = _git(repo, "rev-parse", "--show-prefix").strip()
    if not _git(repo, "rev-parse", "--git-dir"):
        return {"git": False, "recent": {}, "dirty": set(), "log": []}

    def rel(p):
        p = p.strip()
        return p[len(prefix):] if prefix and p.startswith(prefix) else (p if not prefix else None)
    recent: dict[str, int] = {}
    for ln in _git(repo, "log", "--since=30.days", "--name-only", "--pretty=format:", "--", ".").splitlines():
        r = rel(ln)
        if r:
            recent[r] = recent.get(r, 0) + 1
    dirty = set()
    for ln in _git(repo, "status", "--porcelain", "--untracked-files=normal", "--", ".").splitlines():
        r = rel(ln[3:].split(" -> ")[-1].strip('"'))
        if r:
            dirty.add(r)
    log = [l for l in _git(repo, "log", "-n", "25", "--pretty=%ar · %s", "--", ".").splitlines() if l][:25]
    return {"git": True, "recent": recent, "dirty": dirty, "log": log}


def _node(rel: str, name: str, kind: str) -> dict:
    return {"id": rel, "name": name, "kind": kind, "files": 0, "loc": 0, "todo": 0, "tests": 0, "recent": 0, "dirty": 0, "langs": {}, "children": []}


def scan(repo: Path, progress=None) -> tuple[dict, dict]:
    gi = git_info(repo)
    root = _node(".", repo.name, "dir")
    index = {".": root}
    count = 0
    for cur, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith("."))
        rcur = os.path.relpath(cur, repo)
        parent = index.get(rcur)
        if parent is None:
            continue
        for d in dirs:
            r = d if rcur == "." else f"{rcur}/{d}"
            n = _node(r, d, "dir")
            parent["children"].append(n)
            index[r] = n
        for f in sorted(files):
            if count >= MAX_FILES or f.startswith("."):
                continue
            ext = os.path.splitext(f)[1].lower()
            if ext not in LANG:
                continue
            count += 1
            r = f if rcur == "." else f"{rcur}/{f}"
            fp = Path(cur) / f
            n = _node(r, f, "file")
            n["files"] = 1
            try:
                if fp.stat().st_size <= MAX_READ:
                    b = fp.read_bytes()
                    n["loc"] = b.count(b"\n") + (1 if b and not b.endswith(b"\n") else 0)
                    if ext in CODEISH:
                        n["todo"] = len(TODO_RE.findall(b))
            except OSError:
                pass
            n["tests"] = 1 if TEST_RE.match(f) or "/tests/" in f"/{r}" or r.startswith("tests/") else 0
            n["recent"] = gi["recent"].get(r, 0)
            n["dirty"] = 1 if r in gi["dirty"] else 0
            n["langs"] = {LANG[ext]: n["loc"]}
            parent["children"].append(n)
            if progress and count % 400 == 0:
                progress(count)

    def roll(n):  # aggregate bottom-up, drop empty dirs
        if n["kind"] == "dir":
            n["children"] = [c for c in (roll(c) for c in n["children"]) if c]
            if not n["children"]:
                return None
            for k in ("files", "loc", "todo", "tests", "recent", "dirty"):
                n[k] = sum(c[k] for c in n["children"])
            langs = {}
            for c in n["children"]:
                for l, v in c["langs"].items():
                    langs[l] = langs.get(l, 0) + v
            n["langs"] = dict(sorted(langs.items(), key=lambda x: -x[1])[:4])
            n["children"].sort(key=lambda c: -max(c["loc"], 1))
        return n
    roll(root)
    readme = ""
    for nm in ("README.md", "readme.md", "README.rst", "README.txt", "README"):
        if (repo / nm).is_file():
            readme = (repo / nm).read_text(errors="ignore")[:1500]
            break
    meta = {"git": gi["git"], "log": gi["log"], "readme": readme, "capped": count >= MAX_FILES}
    return root, meta


def heuristic(n: dict) -> tuple[str, int]:
    if n["kind"] == "file":
        code = any(l not in ("Markdown", "JSON", "YAML", "TOML") for l in n["langs"])
        if code and n["loc"] < 4:
            return "todo", 10
        if n["todo"] >= 3 and n["todo"] / max(n["loc"], 1) > 0.02 and not n["tests"]:
            return "risk", 40
        if n["dirty"] or n["recent"] >= 2 or n["todo"]:
            return "wip", 60
        return "done", 100
    tot = sum(max(c["loc"], 1) for c in n["children"]) or 1
    prog = round(sum(c["progress"] * max(c["loc"], 1) for c in n["children"]) / tot)
    risk_loc = sum(c["loc"] for c in n["children"] if c.get("status") == "risk")
    st = "risk" if risk_loc > 0.4 * tot else "done" if prog >= 85 else "todo" if prog < 25 else "wip"
    return st, prog


def label_heuristic(n: dict):
    for c in n["children"]:
        label_heuristic(c)
    n["status"], n["progress"] = heuristic(n)
    n.setdefault("note", "")
    n["by"] = "scan"


def areas_for_model(root: dict, cap: int = 45) -> list[dict]:
    out = []
    for c in root["children"]:
        out.append(c)
    for c in list(root["children"]):
        if c["kind"] == "dir":
            out += [g for g in c["children"] if g["kind"] == "dir" or g["loc"] > 150][:6]
    if len(out) <= 1 and root["children"] and root["children"][0]["kind"] == "dir":
        out += root["children"][0]["children"][:12]
    out.sort(key=lambda n: -n["loc"])
    return out[:cap]


def prompt(repo: Path, root: dict, meta: dict, mapper_name: str) -> str:
    rows = [f"{a['id']} | {a['kind']} | files {a['files']} | loc {a['loc']} | todo {a['todo']} | test files {a['tests']} | "
            f"changed in 30d {a['recent']} | uncommitted {a['dirty']} | {', '.join(a['langs'])}" for a in areas_for_model(root)]
    return (f"You are {mapper_name}, the crew's cartographer. Map how complete this codebase is so the user sees what's done.\n\n"
            f"Repo: {repo.name} · {root['files']} files · {root['loc']} lines · git: {'yes' if meta['git'] else 'no'}\n\n"
            f"README (start):\n{meta['readme'][:1200] or '(none)'}\n\nRecent commits:\n" + ("\n".join(meta["log"]) or "(none)") +
            "\n\nAreas (id | kind | stats):\n" + "\n".join(rows) +
            "\n\nFor EVERY area id above, judge status: done (finished and stable), wip (actively changing or partly built), "
            "todo (stub or missing), risk (big, untested or full of TODO/FIXME). Give progress 0-100 and a short note (max 120 chars) "
            "that says what's there or missing. Reply with ONLY this JSON, no markdown fences:\n"
            '{"summary": "<2 sentences on overall state>", "areas": {"<id>": {"status": "done|wip|todo|risk", "progress": 0, "note": "..."}}, '
            '"next": ["<up to 4 concrete next steps>"]}')


def parse_labels(text: str, ids: set) -> dict:
    i, j = text.find("{"), text.rfind("}")
    if i < 0 or j <= i:
        raise MapError("the mapper didn't return JSON")
    try:
        d = json.loads(text[i:j + 1])
    except ValueError as e:
        raise MapError("the mapper's JSON didn't parse") from e
    areas = {}
    for k, v in (d.get("areas") or {}).items():
        if k in ids and isinstance(v, dict) and v.get("status") in STATUSES:
            try:
                prog = max(0, min(100, int(v.get("progress", SCORE[v["status"]]))))
            except (TypeError, ValueError):
                prog = SCORE[v["status"]]
            areas[k] = {"status": v["status"], "progress": prog, "note": str(v.get("note", ""))[:160]}
    nxt = [str(x)[:160] for x in (d.get("next") or []) if isinstance(x, (str, int, float))][:4]
    return {"summary": str(d.get("summary", ""))[:400], "areas": areas, "next": nxt}


def apply_labels(root: dict, labels: dict, by: str):
    def walk(n):
        for c in n["children"]:
            walk(c)
        lab = labels["areas"].get(n["id"])
        if lab:
            n.update(lab)
            n["by"] = by
    walk(root)
    # roll the root up from its labelled children
    tot = sum(max(c["loc"], 1) for c in root["children"]) or 1
    root["progress"] = round(sum(c["progress"] * max(c["loc"], 1) for c in root["children"]) / tot)
    root["status"] = "done" if root["progress"] >= 85 else "wip" if root["progress"] >= 25 else "todo"


def trim(n: dict, depth=0, max_depth=5, max_kids=36) -> dict:
    kids = n["children"]
    if depth >= max_depth:
        kids = []
    elif len(kids) > max_kids:
        rest = kids[max_kids - 1:]
        more = _node(n["id"] + "/…", f"+{len(rest)} more", "more")
        for k in ("files", "loc", "todo", "tests", "recent", "dirty"):
            more[k] = sum(c[k] for c in rest)
        more.update(status="done", progress=round(sum(c["progress"] for c in rest) / len(rest)), note="Smaller files, grouped", by="scan")
        kids = kids[:max_kids - 1] + [more]
    out = {k: v for k, v in n.items() if k != "children"}
    out["children"] = [trim(c, depth + 1, max_depth, max_kids) for c in kids]
    return out


def map_id(repo: Path) -> str:
    return re.sub(r"[^a-z0-9-]+", "-", repo.name.lower()).strip("-")[:40] + "-" + hashlib.sha1(str(repo).encode()).hexdigest()[:6]


# ---------------------------------------------------------------- Obsidian export
COLORS = {"done": "4", "wip": "3", "risk": "1", "todo": "0"}
BADGE = {"done": "✅ done", "wip": "🟡 in progress", "risk": "🔴 risky", "todo": "⚪ to do"}


def canvas(m: dict) -> str:
    nodes, x0, col_w, gap = [], 0, 520, 60
    root = m["tree"]
    nodes.append({"id": "title", "type": "text", "x": 0, "y": -260, "width": 3 * col_w + 2 * gap, "height": 200, "color": "5",
                  "text": f"# {m['name']} · {root['progress']}% complete\n{m.get('summary') or ''}\n\n*Mapped by {m['mapper']} on {m['when']}*"})
    cols = [0, 0, 0]
    for i, a in enumerate(root["children"][:24]):
        c = cols.index(min(cols))
        kids = a["children"][:12]
        rows = (len(kids) + 1) // 2
        h = 150 + max(rows, 1) * 130
        gx, gy = c * (col_w + gap), cols[c]
        nodes.append({"id": f"g{i}", "type": "group", "x": gx, "y": gy, "width": col_w, "height": h,
                      "label": f"{a['name']} · {a['progress']}%", "color": COLORS[a["status"]]})
        nodes.append({"id": f"a{i}", "type": "text", "x": gx + 20, "y": gy + 20, "width": col_w - 40, "height": 100, "color": COLORS[a["status"]],
                      "text": f"**{BADGE[a['status']]}** · {a['files']} files · {a['loc']} lines\n{a.get('note') or ''}"})
        for j, k in enumerate(kids):
            nodes.append({"id": f"a{i}k{j}", "type": "text", "x": gx + 20 + (j % 2) * ((col_w - 60) // 2 + 20), "y": gy + 140 + (j // 2) * 130,
                          "width": (col_w - 60) // 2, "height": 110, "color": COLORS[k["status"]],
                          "text": f"**{k['name']}** {k['progress']}%\n{BADGE[k['status']]}" + (f"\n{k['note']}" if k.get("note") else "")})
        cols[c] += h + gap
    return json.dumps({"nodes": nodes, "edges": []}, indent=1, ensure_ascii=False)


def markdown(m: dict, canvas_rel: str) -> str:
    root = m["tree"]
    esc = lambda s: re.sub(r'["\[\]|<>]', " ", s)
    fm = "\n".join(["---", "zro: map", f"repo: {json.dumps(m['path'])}", f"progress: {root['progress']}", f"mapped: {json.dumps(m['when'])}",
                    f"mapper: {json.dumps(m['mapper'])}", "tags:", "  - zro", "  - zro/map", "---", ""])
    mer = ["```mermaid", "flowchart LR", f'  R["{esc(m["name"])} · {root["progress"]}%"]']
    for i, a in enumerate(root["children"][:20]):
        mer.append(f'  R --> A{i}["{esc(a["name"])} · {a["progress"]}%"]:::{a["status"]}')
    mer += ["  classDef done fill:#2fbf71,color:#fff,stroke:#111", "  classDef wip fill:#f2c14e,color:#111,stroke:#111",
            "  classDef risk fill:#e5484d,color:#fff,stroke:#111", "  classDef todo fill:#ddd,color:#111,stroke:#111", "```"]
    rows = ["| Area | Status | Progress | Files | Lines | Notes |", "|---|---|---|---|---|---|"]
    for a in root["children"]:
        rows.append(f"| `{a['id']}` | {BADGE[a['status']]} | {a['progress']}% | {a['files']} | {a['loc']} | {(a.get('note') or '').replace('|', '/')} |")
    nxt = [f"- [ ] {s}" for s in m.get("next", [])]
    return (fm + f"# Map · {m['name']}\n\n> [!summary] {root['progress']}% complete · mapped by {m['mapper']}\n> {m.get('summary') or ''}\n\n"
            f"`{m['path']}` · {root['files']} files · {root['loc']} lines\n\n" + "\n".join(mer) + "\n\n## Areas\n\n" + "\n".join(rows) +
            ("\n\n## Next\n\n" + "\n".join(nxt) if nxt else "") + f"\n\n## Canvas\n\n![[{canvas_rel}]]\n")


def save(data_dir: Path, m: dict):
    d = data_dir / "maps"
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / f"{m['id']}.json.tmp"
    tmp.write_text(json.dumps(m))
    os.replace(tmp, d / f"{m['id']}.json")


def load(data_dir: Path, mid: str) -> dict | None:
    if not re.fullmatch(r"[a-z0-9-]{1,60}", mid or ""):
        return None
    p = data_dir / "maps" / f"{mid}.json"
    return json.loads(p.read_text()) if p.is_file() else None


def listing(data_dir: Path) -> list[dict]:
    out = []
    for p in sorted((data_dir / "maps").glob("*.json"), key=lambda p: -p.stat().st_mtime) if (data_dir / "maps").is_dir() else []:
        try:
            m = json.loads(p.read_text())
            out.append({"id": m["id"], "name": m["name"], "path": m["path"], "when": m["when"], "progress": m["tree"]["progress"],
                        "mapper": m["mapper"], "files": m["tree"]["files"]})
        except (OSError, ValueError, KeyError):
            continue
    return out[:30]


def now_str() -> str:
    return dt.datetime.now().strftime("%b %d, %H:%M")


# ---------------------------------------------------------------- read-only security surface scanner (bug hunting)
SEC_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("auth", re.compile(r"\b(jwt|token|auth|session|cookie|oauth|password|secret|bearer|verify_signature|login|admin|role|permission)\b", re.I)),
    ("exec", re.compile(r"\b(subprocess|os\.system|eval|exec|popen|shell\s*=\s*True|child_process|spawn|dangerouslySetInnerHTML)\b")),
    ("sql", re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE)\b.*(\+|%s|\{|\$\{)|\.raw\(|execute\(", re.I)),
    ("payment", re.compile(r"\b(stripe|webhook|refund|charge|payment|payout|balance|transfer|idempoten|signature|hmac)\b", re.I)),
    ("deser", re.compile(r"\b(pickle\.loads?|yaml\.load|marshal\.loads|unserialize|ObjectInputStream|innerHTML)\b")),
    ("path_ssrf", re.compile(r"\b(open\(|readFile|sendFile|redirect|urlopen|requests\.(get|post)|fetch\(|path\.join)\b")),
    ("concurrency", re.compile(r"\b(lock|mutex|atomic|race|transaction|commit|rollback|nonce|replay)\b", re.I)),
    ("sc_reentrancy", re.compile(r"\.call\s*(\{[^}]*value\s*:|\()|\.delegatecall\s*\(|\b(selfdestruct|suicide)\s*\(")),
    ("sc_defi_oracle", re.compile(r"\b(getReserves|slot0|latestAnswer|flashLoan|onFlashLoan|uniswapV2Call|uniswapV3FlashCallback|ecrecover|tx\.origin)\b")),
    ("sc_lowlevel", re.compile(r"\b(unchecked\s*\{|assembly\s*(\(\"memory-safe\"\))?\s*\{|function\s+initialize|onlyOwner|nonReentrant)\b")),
]


def security_surface(repo: Path, max_bytes: int = 3600, max_hits: int = 12) -> dict:
    """Read-only security hotspot scan: extracts pinned file:line excerpts for bug hunting.

    Never executes repo code, skips vendor/test/binary/oversized files, and strictly caps output bytes.
    """
    hits: list[dict] = []
    scanned = 0
    for cur, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith("."))
        rcur = os.path.relpath(cur, repo)
        for f in sorted(files):
            if scanned >= MAX_FILES or f.startswith("."):
                continue
            ext = os.path.splitext(f)[1].lower()
            if ext not in CODEISH:
                continue
            r = f if rcur == "." else f"{rcur}/{f}"
            if TEST_RE.match(f) or "/tests/" in f"/{r}" or r.startswith("tests/"):
                continue
            fp = Path(cur) / f
            scanned += 1
            try:
                if fp.stat().st_size > 200_000:
                    continue
                lines = fp.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue
            file_cats: set[str] = set()
            matched_lines: list[tuple[int, str, list[str]]] = []
            for idx, ln in enumerate(lines, start=1):
                cats = [name for name, pat in SEC_PATTERNS if pat.search(ln)]
                if cats:
                    file_cats.update(cats)
                    if len(matched_lines) < 4:
                        matched_lines.append((idx, ln.strip()[:160], cats))
            if matched_lines:
                score = len(file_cats) * 3 + len(matched_lines)
                hits.append({
                    "file": r,
                    "score": score,
                    "categories": sorted(file_cats),
                    "lines": matched_lines,
                })

    hits.sort(key=lambda h: (-h["score"], h["file"]))
    selected = hits[:max_hits]
    blocks = []
    used = 0
    for h in selected:
        head = f"### {h['file']} [{', '.join(h['categories'])}]"
        body = "\n".join(f"  L{ln}: {code}" for ln, code, _ in h["lines"])
        chunk = f"{head}\n{body}\n"
        if used + len(chunk.encode("utf-8")) > max_bytes:
            break
        blocks.append(chunk)
        used += len(chunk.encode("utf-8"))

    cats_all = sorted({c for h in selected for c in h["categories"]})
    summary = (
        f"Scanned {scanned} code files; {len(hits)} security hotspot file(s) "
        f"({', '.join(cats_all) or 'none'})."
    )
    excerpt = (
        f"Pinned read-only security surface excerpts from {repo.name} ({summary}):\n"
        + "\n".join(blocks) + "\n"
    ) if blocks else ""
    return {
        "scanned": scanned,
        "hotspot_files": len(hits),
        "categories": cats_all,
        "summary": summary,
        "excerpt": excerpt,
        "hotspots": [{"file": h["file"], "categories": h["categories"], "lines": [ln for ln, _, _ in h["lines"]]} for h in selected],
    }


_MENTION_FILE_RE = re.compile(r"\b([A-Za-z0-9_.-]+\.(?:sol|vy|py|ts|tsx|js|go|rs|move|cairo|c|cpp|java))\b")


def extract_mentioned_files(repo: Path, text: str, max_bytes: int = 4200) -> str:
    """Find source files explicitly named in prior round feedback and return pinned file:line excerpts."""
    wanted = []
    seen = set()
    for nm in _MENTION_FILE_RE.findall(text or ""):
        low = nm.lower()
        if low not in seen:
            seen.add(low)
            wanted.append(nm)
    if not wanted:
        return ""
    found: list[tuple[str, Path]] = []
    for cur, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith("."))
        rcur = os.path.relpath(cur, repo)
        for f in sorted(files):
            if f.lower() in seen:
                rel = f if rcur == "." else f"{rcur}/{f}"
                found.append((rel, Path(cur) / f))
                if len(found) >= 5:
                    break
        if len(found) >= 5:
            break
    if not found:
        return ""
    blocks, used = [], 0
    for rel, fp in found:
        try:
            if fp.stat().st_size > 250_000:
                continue
            lines = fp.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        numbered = "\n".join(f"  L{i}: {ln[:140]}" for i, ln in enumerate(lines[:75], start=1))
        chunk = f"### Pinned file excerpt: {rel} (lines 1-{min(75, len(lines))} of {len(lines)})\n{numbered}\n"
        if used + len(chunk.encode("utf-8")) > max_bytes:
            rem = max_bytes - used
            if rem > 300:
                blocks.append(chunk[:rem] + "\n  [truncated]\n")
            break
        blocks.append(chunk)
        used += len(chunk.encode("utf-8"))
    return ("Deep-dive source files requested by prior round:\n" + "\n".join(blocks) + "\n") if blocks else ""
