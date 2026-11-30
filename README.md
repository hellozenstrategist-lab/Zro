# Zro — local agent swarm on your own AI subscriptions

**Version 0.4.0**

Zro is a free, local "agent swarm" app. Your own AI subscriptions become a crew: **Zro** leads, **Nyx** (Gemini) drafts, and **Sol** (Claude), **Vex** (Grok) and **Ace** (ChatGPT) review. It runs on your machine through each vendor's official CLI, so you need no API keys and no Zro account.

![The crew](docs/screens/crew-poster.png)

## Install on Linux (desktop app)

You need Python 3.10+, Google Chrome (or Chromium/Brave/Edge), and the CLIs you want to use, signed in:
`claude` (Claude Code), `agy` (Antigravity, for Gemini), `grok`, `codex`.

```bash
git clone https://github.com/hellozenstrategist-lab/Zro.git
cd Zro
bash tools/install-linux.sh        # re-run any time to update
```

Then open **Zro** from your app launcher, or run `zro`. The installer sets up:

- `~/.local/share/zro/app` (program) and `~/.local/share/zro/data` (maps, settings and the API token; kept across updates)
- `~/.local/bin/zro`, the launcher: `zro`, `zro --stop`, `zro --status`, `zro --logs`, `zro --restart`
- a systemd user service, `zro.service`, on `127.0.0.1:18790`
- a launcher entry plus icons; the app opens in its own window

To uninstall: `bash tools/uninstall-linux.sh` (add `--purge` to also delete your data).

## Run without installing

```bash
python3 zro_server.py            # http://127.0.0.1:18790/
ZRO_LEAD=grok python3 zro_server.py   # pick Zro's lead brain: claude (default) | grok | neon | gpt
python3 zro_server.py --fake     # UI testing, no CLI calls
```

Opening `zro.html` straight from disk runs the offline preview (sample data, nothing sent).

## Which subscription does what

| Agent | Role | CLI (must be signed in) |
|---|---|---|
| Zro | Lead: briefs the crew, writes the final answer | `claude` by default (`ZRO_LEAD`) |
| Nyx | Drafts | `agy` (Gemini via Antigravity) |
| Sol | Review 1 | `claude` (Claude Code) |
| Vex | Review 2 | `grok` |
| Ace | Final review | `codex` (OpenAI Codex CLI) |

Each crew member has its own character (Nyx: cyan visor, moon antenna, scarf · Sol: sun-ray hair, round glasses, bow tie · Vex: mohawk, angular shades, spiked collar · Ace: backward cap, aviators, headphones). They're skins on Zro's rig (`ZRO.skins` in `zro-engine.js`, `ZRO.player('grok')`), so all 105 moods work for every bot.

Crew names are display names: tap ✎ next to an agent's name to rename it (saved in the browser,
sent with each job so prompts use it). Internal keys `neon/claude/grok/gpt` pick the CLI.

The old standalone `gemini` CLI no longer works for individual accounts (Google moved it to
Antigravity), so Gemini goes through `agy`.

- **Delegate** to Zro: Zro → Nyx → Sol → Vex → Ace → Zro. Every hop shows as "Zro messaged Nyx" in the chats, as a pop-up, and on the Activity page. Six CLI calls, about 1–2 minutes.
- **Ask** Zro: one call to the lead.
- Clicking another agent opens a direct line to that agent: one call to its CLI.

## Safety

- The server listens on `127.0.0.1` only.
- Every API call needs the per-launch token embedded in the page and a same-origin `Host`/`Origin`.
- Prompts go over stdin.
- CLIs run with tools off where the CLI allows it (`claude --tools ""`, `grok --tools ""`); `agy --sandbox`; `codex --sandbox read-only`. They run in an empty temp dir with a 240 s timeout.
- `agy` and `codex` can still read files by absolute path in their sandboxes. Don't expose this server beyond your machine.

- **AntiGravity (turbo) mode is different.** It runs each CLI with its own skip-permissions flag (`claude --dangerously-skip-permissions`, `agy --dangerously-skip-permissions --mode auto`, `codex --dangerously-bypass-approvals-and-sandbox`) inside the repo you name. The agents can then edit files and run commands there without asking. Only use it on code you've committed or backed up, never on a repo you don't trust.

- **Hunt mode's online duplicate check** sends a short summary of each finding (up to 140 characters) to GitHub's public advisory and issue search, unauthenticated, to see whether it's already known. Don't use hunt mode on code whose findings must stay private.
- **Jev** sends your commands to the Vercel AI Gateway to decide how to route them. Leave Jev's key unset to keep routing local.

- **Agent tools (0.4.0).** During a job the agents can ask Zro to fetch web pages (public internet only; localhost and LAN addresses are blocked), shallow-clone public GitHub repos into `data/repos/` with git hooks disabled, pull verified contract source from Sourcify, read and search files inside the target repo, and install a few audit tools (`slither`, `halmos`, `solc-select` via pipx; `aderyn` via cargo). Pages and repos the agents read can contain prompt injection, so review findings before acting on them.
- **Scroll feeds** pull public items from YouTube RSS, Hacker News, Lobsters and meme-api.com.

## Files

- `zro_server.py`: local server (CLI adapters, SSE, API, per-bot backend and `--model` routing, AntiGravity turbo mode; reads the live ChatGPT model list from `~/.codex/models_cache.json` if it exists). `zro_jev.py`: Jev, the command router (Vercel AI Gateway; key kept in `data/jev.key` or env, never in the repo). `zro_swarm.py`: async swarm engine, evidence ledger, Anti Convergence protocol. `zro_sc.py`: smart contract audit/fuzz and GPU detection. `zro_maps.py` / `zro_vault.py`: codebase maps / Obsidian. `zro_tools.py`: in-harness agent tools (fetch, clone, read/search, audit, tool install).
- `tools/test_swarm.py`: test suite (`python3 tools/test_swarm.py`).
- `docs/screens/`: screenshots.

- `zro.src.html`: the UI source.
- `zro-engine.js`: the animation engine.
- `zro-pack-*.js`: the mood packs.
- `tools/build.py`: inlines everything into `zro.html`.
- `zro-gallery.html`: browse every mood.
- `tools/check.mjs` and `tools/sheet.sh`: validate a pack and render its contact sheet.

## Maps, interrupts, Obsidian, scroll break

- **Maps:** a Delegate job that mentions a project path (or the Maps page) makes Nyx map it first.
  - `zro_maps.py` scans read-only: line counts, TODO/FIXME, test files, and git log/status with `--no-optional-locks`.
  - Only structure, counts, the README head and commit subjects go to the model.
  - The mapper labels areas done / wip / todo / risk, and you can click regions to zoom.
  - Maps are saved in `data/maps/`. `ZRO_MAPPER` picks the cartographer.
  - The crew sees the map, not file contents.
- **Interrupt:** ⚡ on any commander, even mid-job.
  - The commander briefs a sub-agent on its own CLI.
  - The result is folded into that commander's next step, or into Zro's final answer.
  - At most 2 sub-agents run at once.
- **Obsidian:** `zro_vault.py` detects vaults from Obsidian's `obsidian.json`, or uses any folder.
  - Writes only under `<vault>/Zro/`: Jobs (frontmatter + callouts), Maps (mermaid + `.canvas`) and Crew.
  - Can search the vault and give Zro the matching notes as context.
  - Links use `obsidian://open?path=…`. Settings are stored in `data/settings.json`.
- **Scroll break:** official embed players only, for single X posts, TikToks, Reels and Shorts.
  - Embeds are built from fixed templates plus a strictly parsed id. The CSP `frame-src` allows only those 4 origins.
  - Full feeds open in a pop-up window, because the sites refuse to be framed.
  - Pull me back: when a job finishes, Zro brings you back to the answer.
- Tests: `tools/api_smoke.py` (fake server + fixtures) and `tools/real_e2e.py` (real CLIs, fixture repo + vault).

## License

MIT. See [LICENSE](LICENSE).
