"""Zro harness tooling & target acquisition layer.

Enables Zro's bug-hunting harness and /goal loop to:
- Fetch public bug-bounty scope pages (Immunefi, Sherlock, Code4rena, Cantina, docs) and extract
  in-scope GitHub repositories and 0x contract addresses automatically.
- Shallow-clone public GitHub repositories into `<data_dir>/repos/` (hooks disabled).
- Fetch verified Solidity/Vyper contract sources via Sourcify into `<data_dir>/contracts/`.
- Execute structured in-harness agent `TOOL:` requests (`FETCH_URL`, `CLONE_REPO`, `FETCH_CONTRACT`,
  `READ_FILE`, `SEARCH_CODE`, `RUN_AUDIT`, `RUN_FUZZ`, `INSTALL_TOOL`) with strict path/allowlist bounds.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable

import zro_maps as maps
import zro_sc as sc

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/125.0 Safari/537.36"
URL_RE = re.compile(r"https?://[^\s'\"<>)\]]+")
GH_URL_RE = re.compile(r"https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:[/\s,)\"'<>#?]|$)")
ETH_ADDR_RE = re.compile(r"\b(0x[a-fA-F0-9]{40})\b")
TOOL_LINE_RE = re.compile(r"^\s*(?:[-*]\s*)?TOOL\s*:\s*([A-Z_]+)(?:[ \t]+([^\r\n]*))?$", re.MULTILINE)

# Strict allowlist for automated open-source auditing tool installation
INSTALLABLE_TOOLS: dict[str, list[str]] = {
    "slither": ["pipx", "install", "slither-analyzer"],
    "halmos":  ["pipx", "install", "halmos"],
    "solc":    ["pipx", "install", "solc-select"],
    "aderyn":  ["cargo", "install", "aderyn"],
}

# Non-target GitHub URLs commonly present in page footers/headers
GH_IGNORE_OWNERS = {"immunefi-team", "vercel", "facebook", "twitter", "discord", "telegram"}

HARNESS_TOOL_SPEC = (
    "In-harness tools available (emit on their own line if you need source code, downloads, or tools):\n"
    "  TOOL: FETCH_URL <https://...>\n"
    "  TOOL: CLONE_REPO <https://github.com/owner/repo>\n"
    "  TOOL: FETCH_CONTRACT <0xAddress> [chain_id]\n"
    "  TOOL: READ_FILE <relative/path.sol> [startLine-endLine]\n"
    "  TOOL: SEARCH_CODE <symbol_or_pattern>\n"
    "  TOOL: RUN_AUDIT\n"
    "  TOOL: RUN_FUZZ [match_test]\n"
    "  TOOL: INSTALL_TOOL <slither|aderyn|halmos|solc>\n"
)


def _strip_html(html: str, max_chars: int = 2600) -> str:
    txt = re.sub(r"<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"&nbsp;|&#160;", " ", txt)
    txt = re.sub(r"&amp;", "&", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt[:max_chars]


def _extract_gh_repos(blob: str) -> list[str]:
    seen, out = set(), []
    for m in GH_URL_RE.finditer(blob or ""):
        owner, repo = m.group(1), m.group(2)
        if owner.lower() in GH_IGNORE_OWNERS:
            continue
        if repo.lower() in ("issues", "pulls", "wiki", "sponsors", "orgs", "topics", "features"):
            continue
        key = f"{owner}/{repo}".lower()
        if key not in seen:
            seen.add(key)
            out.append(f"https://github.com/{owner}/{repo}")
    return out


def _public_url(url: str) -> bool:
    """True only for http(s) URLs whose host resolves solely to public internet addresses (blocks LAN/localhost SSRF)."""
    import ipaddress, socket
    try:
        u = urllib.parse.urlsplit(url)
        if u.scheme not in ("http", "https") or not u.hostname:
            return False
        infos = socket.getaddrinfo(u.hostname, u.port or (443 if u.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
        return bool(infos) and all(ipaddress.ip_address(i[4][0].split("%")[0]).is_global for i in infos)
    except (OSError, ValueError):
        return False


class _PublicOnlyRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _public_url(newurl):
            raise urllib.error.URLError("redirect to a non-public address blocked")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_PUBLIC_OPENER = urllib.request.build_opener(_PublicOnlyRedirect)


def fetch_scope_page(url: str, data_dir: Path, emit: Callable[[dict], None] | None = None) -> dict:
    """Fetch a public bounty/scope/docs URL and extract readable text, GitHub repos, and 0x addresses."""
    if not url.startswith(("https://", "http://")):
        return {"ok": False, "error": "only http(s) URLs allowed"}
    if not _public_url(url):
        return {"ok": False, "url": url, "error": "only public internet addresses allowed (localhost/LAN blocked)"}
    if emit:
        emit({"type": "status", "agent": "zro", "anim": "scanning", "fallback": "work",
              "label": "Fetching scope page", "sub": url[:80]})
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/json,*/*"})
        with _PUBLIC_OPENER.open(req, timeout=15) as r:
            raw = r.read(1_500_000).decode("utf-8", errors="ignore")
    except Exception as e:
        return {"ok": False, "url": url, "error": str(e)[:180]}

    gh_urls = _extract_gh_repos(raw)
    addrs = sorted(set(ETH_ADDR_RE.findall(raw)))[:25]
    summary_text = _strip_html(raw, max_chars=2400)

    slug = hashlib.sha1(url.encode()).hexdigest()[:12]
    scope_dir = data_dir / "scopes"
    scope_dir.mkdir(parents=True, exist_ok=True)
    rec = {
        "ok": True,
        "url": url,
        "github_urls": gh_urls[:10],
        "addresses": addrs,
        "text": summary_text,
    }
    try:
        (scope_dir / f"{slug}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    except OSError:
        pass
    if emit:
        emit({"type": "note", "text": f"Fetched scope ({url[:60]}): {len(gh_urls)} GitHub repo(s), {len(addrs)} contract address(es)"})
    return rec


def clone_github_repo(url: str, data_dir: Path, emit: Callable[[dict], None] | None = None) -> Path | None:
    """Shallow-clone a public GitHub repository into <data_dir>/repos/<owner>-<repo> with hooks disabled."""
    m = GH_URL_RE.search(url or "")
    if not m:
        return None
    owner, name = m.group(1), m.group(2)
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", owner) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", name):
        return None
    dest = data_dir / "repos" / f"{owner}-{name}"
    if (dest / ".git").is_dir():
        if emit:
            emit({"type": "note", "text": f"Using local clone of {owner}/{name} at {dest}"})
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    git_url = f"https://github.com/{owner}/{name}.git"
    if emit:
        emit({"type": "status", "agent": "zro", "anim": "scanning", "fallback": "work",
              "label": f"Cloning {owner}/{name}", "sub": "Shallow read-only clone for real source inspection"})
    try:
        r = subprocess.run(
            ["git", "-c", "core.hooksPath=/dev/null", "clone", "--depth", "1", "--single-branch", git_url, str(dest)],
            capture_output=True, text=True, timeout=90, stdin=subprocess.DEVNULL,
        )
        if r.returncode == 0 and dest.is_dir():
            if emit:
                emit({"type": "note", "text": f"Cloned {owner}/{name} → {dest}"})
            return dest
        if emit:
            emit({"type": "note", "text": f"Clone failed for {owner}/{name}: {r.stderr.strip()[:140]}"})
    except (OSError, subprocess.TimeoutExpired) as e:
        if emit:
            emit({"type": "note", "text": f"Clone skipped for {owner}/{name}: {e}"})
    return None


def fetch_contract_source(addr: str, chain_id: str, data_dir: Path, emit: Callable[[dict], None] | None = None) -> Path | None:
    """Fetch verified Solidity/Vyper source from Sourcify into <data_dir>/contracts/."""
    if not re.fullmatch(r"0x[a-fA-F0-9]{40}", addr or ""):
        return None
    cid = chain_id if re.fullmatch(r"\d{1,8}", str(chain_id or "")) else "1"
    dest = data_dir / "contracts" / f"{cid}-{addr.lower()}"
    if dest.is_dir() and any(dest.rglob("*.sol")):
        if emit:
            emit({"type": "note", "text": f"Using cached verified source for {addr[:10]}… at {dest}"})
        return dest
    if emit:
        emit({"type": "status", "agent": "zro", "anim": "scanning", "fallback": "work",
              "label": f"Fetching verified source {addr[:10]}…", "sub": f"Sourcify (chain {cid})"})
    try:
        url = f"https://sourcify.dev/server/files/any/{cid}/{addr}"
        req = urllib.request.Request(url, headers={"User-Agent": UA})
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
            if emit:
                emit({"type": "note", "text": f"Fetched {wrote} verified contract file(s) for {addr[:10]}… → {dest}"})
            return dest
    except Exception:
        pass
    return None


def acquire_target_sources(
    text: str,
    data_dir: Path,
    emit: Callable[[dict], None] | None = None,
    fake: bool = False,
) -> dict:
    """Resolve local paths, bounty/scope URLs (Immunefi, etc.), GitHub repos, and 0x addresses."""
    result = {"repo": None, "scope_context": "", "github_urls": [], "addresses": []}
    # 1. Local path check first
    for cand in re.findall(r"(~?/[^\s'\"`,;]+)", text):
        try:
            repo = maps.check_repo(cand.rstrip(".)"))
            result["repo"] = repo
            return result
        except maps.MapError:
            continue

    if fake:
        return result

    # 2. Direct GitHub URL in prompt
    direct_gh = _extract_gh_repos(text)
    if direct_gh:
        result["github_urls"] = direct_gh
        result["repo"] = clone_github_repo(direct_gh[0], data_dir, emit)
        if result["repo"]:
            return result

    # 3. Any non-GitHub http(s) URL (Immunefi, Sherlock, Code4rena, protocol docs, Etherscan)
    urls = [u.rstrip(".,);") for u in URL_RE.findall(text)]
    for u in urls:
        if "github.com/" in u.lower():
            continue
        if any(ex in u.lower() for ex in ("etherscan.io", "arbiscan.io", "basescan.org", "polygonscan.com", "bscscan.com")):
            continue
        sc_res = fetch_scope_page(u, data_dir, emit)
        if sc_res.get("ok"):
            result["github_urls"].extend(sc_res["github_urls"])
            result["addresses"].extend(sc_res["addresses"])
            gh_list = ", ".join(sc_res["github_urls"][:5]) or "(none)"
            addr_list = ", ".join(sc_res["addresses"][:6]) or "(none)"
            result["scope_context"] += (
                f"Fetched scope page ({u}):\n"
                f"In-scope GitHub repos: {gh_list}\n"
                f"In-scope contract addresses: {addr_list}\n"
                f"Scope summary:\n{sc_res['text'][:1600]}\n\n"
            )
            if sc_res["github_urls"] and not result["repo"]:
                result["repo"] = clone_github_repo(sc_res["github_urls"][0], data_dir, emit)
        break

    # 4. Contract address fallback (from prompt or from fetched scope page)
    if not result["repo"]:
        addrs = list(dict.fromkeys(ETH_ADDR_RE.findall(text) + result["addresses"]))
        low = text.lower()
        chain_id = (
            "42161" if "arbiscan" in low or "arbitrum" in low else
            "10" if "optimistic.etherscan" in low or "optimism" in low else
            "8453" if "basescan" in low or " base " in low else
            "137" if "polygonscan" in low or "polygon" in low else
            "56" if "bscscan" in low else "1"
        )
        for addr in addrs[:3]:
            fetched = fetch_contract_source(addr, chain_id, data_dir, emit)
            if fetched:
                result["repo"] = fetched
                break

    return result


# ---------------------------------------------------------------- In-Harness Agent Tool Executor
def _safe_read_file(repo: Path, arg: str) -> str:
    parts = arg.strip().split()
    if not parts:
        return "READ_FILE requires a relative path"
    rel = parts[0].lstrip("/")
    start_ln, end_ln = 1, 120
    if len(parts) > 1 and re.fullmatch(r"\d+-\d+", parts[1]):
        a, b = parts[1].split("-")
        start_ln, end_ln = max(1, int(a)), min(int(b), int(a) + 160)
    target = (repo / rel).resolve()
    if repo.resolve() not in target.parents and target != repo.resolve():
        return f"READ_FILE refused path outside repo: {rel}"
    if not target.is_file():
        # Try basename lookup inside repo
        hits = [p for p in repo.rglob(Path(rel).name) if p.is_file() and ".git" not in p.parts]
        if not hits:
            return f"READ_FILE not found: {rel}"
        target = hits[0]
        rel = str(target.relative_to(repo))
    try:
        lines = target.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError as e:
        return f"READ_FILE error: {e}"
    sl = lines[start_ln - 1 : end_ln]
    body = "\n".join(f"  L{i}: {ln[:150]}" for i, ln in enumerate(sl, start=start_ln))
    return f"### File {rel} (lines {start_ln}-{start_ln + len(sl) - 1} of {len(lines)})\n{body}\n"


def _safe_search_code(repo: Path, pattern: str, max_hits: int = 20) -> str:
    pat_s = pattern.strip().strip("'\"")[:80]
    if not pat_s:
        return "SEARCH_CODE requires a search pattern"
    try:
        rx = re.compile(pat_s, re.I)
    except re.error:
        rx = re.compile(re.escape(pat_s), re.I)
    matches = []
    for cur, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in maps.SKIP and not d.startswith("."))
        rcur = os.path.relpath(cur, repo)
        for f in sorted(files):
            if os.path.splitext(f)[1].lower() not in maps.CODEISH:
                continue
            fp = Path(cur) / f
            try:
                if fp.stat().st_size > 250_000:
                    continue
                for idx, ln in enumerate(fp.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
                    if rx.search(ln):
                        rel = f if rcur == "." else f"{rcur}/{f}"
                        matches.append(f"  {rel}:{idx}: {ln.strip()[:140]}")
                        if len(matches) >= max_hits:
                            break
            except OSError:
                continue
            if len(matches) >= max_hits:
                break
        if len(matches) >= max_hits:
            break
    if not matches:
        return f"SEARCH_CODE '{pat_s}': 0 matches in {repo.name}"
    return f"### SEARCH_CODE '{pat_s}' ({len(matches)} match(es)):\n" + "\n".join(matches) + "\n"


def _safe_install_tool(tool_name: str, emit: Callable[[dict], None] | None = None) -> str:
    key = tool_name.strip().lower()
    if key not in INSTALLABLE_TOOLS:
        return f"INSTALL_TOOL refused '{key}' (allowed: {', '.join(sorted(INSTALLABLE_TOOLS))})"
    if shutil.which(key):
        return f"INSTALL_TOOL: {key} is already installed at {shutil.which(key)}"
    cmd = INSTALLABLE_TOOLS[key]
    if not shutil.which(cmd[0]):
        return f"INSTALL_TOOL: cannot install {key} because '{cmd[0]}' is not installed on this machine"
    if emit:
        emit({"type": "note", "text": f"🔧 Installing auditing tool '{key}' ({' '.join(cmd)})…"})
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL)
        if r.returncode == 0:
            return f"INSTALL_TOOL: successfully installed {key}"
        return f"INSTALL_TOOL {key} failed (exit {r.returncode}): {(r.stderr or r.stdout)[-200:]}"
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"INSTALL_TOOL {key} error: {e}"


def execute_harness_actions(
    agent_text: str,
    data_dir: Path,
    repo: Path | None,
    emit: Callable[[dict], None] | None = None,
    fake: bool = False,
    max_actions: int = 4,
) -> tuple[str, Path | None, list[str]]:
    """Parse and execute structured `TOOL:` directives emitted by an agent.

    Returns (tool_output_block, possibly_updated_repo, action_summaries).
    """
    outputs: list[str] = []
    summaries: list[str] = []
    cur_repo = repo
    count = 0

    for m in TOOL_LINE_RE.finditer(agent_text or ""):
        if count >= max_actions:
            break
        verb = m.group(1).upper()
        arg = (m.group(2) or "").strip()
        count += 1

        if verb == "FETCH_URL" and arg and not fake:
            res = fetch_scope_page(arg.split()[0], data_dir, emit)
            if res.get("ok"):
                outputs.append(f"### TOOL FETCH_URL {res['url']}\nGitHub: {', '.join(res['github_urls'])}\nAddresses: {', '.join(res['addresses'])}\n{res['text'][:1200]}\n")
                summaries.append(f"FETCH_URL {res['url'][:50]}")
                if res["github_urls"] and not cur_repo:
                    cur_repo = clone_github_repo(res["github_urls"][0], data_dir, emit)
            else:
                outputs.append(f"TOOL FETCH_URL failed: {res.get('error')}")
        elif verb == "CLONE_REPO" and arg and not fake:
            cloned = clone_github_repo(arg, data_dir, emit)
            if cloned:
                cur_repo = cloned
                surf = maps.security_surface(cloned, max_bytes=2400)
                aud = sc.builtin_sc_audit(cloned, max_findings=12)
                outputs.append(f"### TOOL CLONE_REPO {cloned.name}\n{surf['excerpt']}\nAudit: {aud['summary']}\n")
                summaries.append(f"CLONE_REPO {cloned.name}")
        elif verb == "FETCH_CONTRACT" and arg and not fake:
            parts = arg.split()
            fetched = fetch_contract_source(parts[0], parts[1] if len(parts) > 1 else "1", data_dir, emit)
            if fetched:
                cur_repo = fetched
                aud = sc.builtin_sc_audit(fetched, max_findings=12)
                outputs.append(f"### TOOL FETCH_CONTRACT {parts[0]}\nAudit: {aud['summary']}\n")
                summaries.append(f"FETCH_CONTRACT {parts[0][:10]}")
        elif verb == "READ_FILE" and cur_repo:
            outputs.append(_safe_read_file(cur_repo, arg))
            summaries.append(f"READ_FILE {arg[:40]}")
        elif verb == "SEARCH_CODE" and cur_repo:
            outputs.append(_safe_search_code(cur_repo, arg))
            summaries.append(f"SEARCH_CODE {arg[:40]}")
        elif verb == "RUN_AUDIT" and cur_repo:
            aud = sc.builtin_sc_audit(cur_repo, max_findings=20)
            lines = "\n".join(f"  [{f['severity']}] {f['rule']} @ {f['file']}:{f['line']} — {f['snippet']}" for f in aud["findings"][:12])
            outputs.append(f"### TOOL RUN_AUDIT ({aud['summary']})\n{lines}\n")
            summaries.append(f"RUN_AUDIT ({aud['summary'][:40]})")
        elif verb == "RUN_FUZZ" and cur_repo and not fake:
            fz = sc.run_forge_fuzz(cur_repo, fuzz_runs=512, match_test=arg[:80])
            outputs.append(f"### TOOL RUN_FUZZ: {fz['summary']}\n{json.dumps(fz.get('cases', [])[:8], default=str)[:1000]}\n")
            summaries.append(f"RUN_FUZZ ({fz['summary'][:40]})")
        elif verb == "INSTALL_TOOL" and arg and not fake:
            res_txt = _safe_install_tool(arg.split()[0], emit)
            outputs.append(res_txt + "\n")
            summaries.append(f"INSTALL_TOOL {arg.split()[0]}")

    if summaries and emit:
        emit({"type": "note", "text": f"🔧 Harness executed {len(summaries)} tool(s): {', '.join(summaries)}"})
    return ("\n".join(outputs), cur_repo, summaries)
