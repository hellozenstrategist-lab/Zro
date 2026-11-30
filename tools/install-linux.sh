#!/usr/bin/env bash
# Install (or update) Zro as a desktop app for this Linux user. Re-run any time to update.
#   ~/.local/share/zro/app       program files (copied from this folder)
#   ~/.local/share/zro/data      maps, settings, API token (kept across updates)
#   ~/.local/share/zro/browser   the app window's own Chrome profile
#   ~/.local/bin/zro             launcher:  zro | zro --stop | zro --status | zro --logs
#   ~/.config/systemd/user/zro.service, ~/.local/share/applications/zro.desktop, icons
set -euo pipefail
SRC="$(cd "$(dirname "$0")/.." && pwd)"
SHARE="$HOME/.local/share/zro"; APP="$SHARE/app"; BIN="$HOME/.local/bin"
UNIT="$HOME/.config/systemd/user/zro.service"; DESK="$HOME/.local/share/applications/zro.desktop"
PY=/usr/bin/python3
[ -x "$PY" ] || PY="$(command -v python3)"
"$PY" -c 'import sys; sys.exit(sys.version_info < (3, 10))' || { echo "Zro needs Python 3.10+"; exit 1; }

echo "Building zro.html…"; "$PY" "$SRC/tools/build.py" >/dev/null
mkdir -p "$APP" "$SHARE/data" "$BIN" "$(dirname "$UNIT")" "$(dirname "$DESK")"
for f in zro_server.py zro_jev.py zro_swarm.py zro_sc.py zro_tools.py zro_maps.py zro_vault.py zro.html zro-gallery.html zro-engine.js zro-pack-core.js \
         zro-pack-a.js zro-pack-b.js zro-pack-c.js zro-pack-d.js README.md zro-icon-512.png; do
  install -m 0644 "$SRC/$f" "$APP/$f"
done
chmod 0700 "$SHARE/data"

# icons (pre-rendered sizes in icons/)
for s in 16 24 32 48 64 128 256 512; do
  d="$HOME/.local/share/icons/hicolor/${s}x${s}/apps"; mkdir -p "$d"
  install -m 0644 "$SRC/icons/zro-$s.png" "$d/zro.png"
done

# background server (user service; the CLIs and their logins are this user's)
NVM_BIN="$(ls -d "$HOME"/.nvm/versions/node/v2*/bin 2>/dev/null | sort -V | tail -1 || true)"
cat > "$UNIT" <<EOF
[Unit]
Description=Zro agent swarm (local server for the Zro app)
After=network.target

[Service]
Type=simple
ExecStart=$PY $APP/zro_server.py --port 18790
WorkingDirectory=$APP
Environment=ZRO_DATA=$SHARE/data
Environment=PATH=$HOME/.local/bin${NVM_BIN:+:$NVM_BIN}:/usr/local/bin:/usr/bin:/bin:/snap/bin
Environment=PYTHONUNBUFFERED=1
Restart=on-failure
RestartSec=2

[Install]
WantedBy=default.target
EOF

# launcher
cat > "$BIN/zro" <<'EOF'
#!/usr/bin/env bash
# Zro launcher: starts the local server if needed, then opens the app window.
set -u
URL="http://127.0.0.1:18790/"; SHARE="$HOME/.local/share/zro"
case "${1:-}" in
  --stop)   systemctl --user stop zro; echo "Zro stopped"; exit ;;
  --status) systemctl --user --no-pager status zro | head -5; exit ;;
  --logs)   journalctl --user -u zro -n 80 --no-pager; exit ;;
  --restart) systemctl --user restart zro; echo "Zro restarted"; exit ;;
esac
up() { curl -fsS -m 1 "${URL}healthz" >/dev/null 2>&1; }
if ! up; then
  systemctl --user start zro 2>/dev/null || (cd "$SHARE/app" && ZRO_DATA="$SHARE/data" nohup /usr/bin/python3 zro_server.py --port 18790 >"$SHARE/server.log" 2>&1 &)
  for _ in $(seq 1 50); do up && break; sleep 0.1; done
fi
up || { notify-send -i zro "Zro" "The Zro server didn't start. Run: zro --logs" 2>/dev/null; echo "Zro server didn't start (zro --logs)"; exit 1; }
for b in google-chrome google-chrome-stable chromium chromium-browser brave-browser microsoft-edge; do
  if command -v "$b" >/dev/null 2>&1; then
    exec "$b" --user-data-dir="$SHARE/browser" --class=Zro --name=zro --app="$URL" \
      --no-first-run --no-default-browser-check --disable-features=TranslateUI "$@" >/dev/null 2>&1
  fi
done
exec xdg-open "$URL"
EOF
chmod 0755 "$BIN/zro"

cat > "$DESK" <<EOF
[Desktop Entry]
Type=Application
Name=Zro
GenericName=AI agent swarm
Comment=Your AI subscriptions as a crew: Zro, Nyx, Sol, Vex and Ace
Exec=$BIN/zro
Icon=zro
Terminal=false
Categories=Development;
Keywords=ai;agents;claude;gemini;grok;gpt;swarm;
StartupNotify=true
StartupWMClass=Zro
Actions=Stop;Restart;

[Desktop Action Stop]
Name=Stop Zro server
Exec=$BIN/zro --stop

[Desktop Action Restart]
Name=Restart Zro server
Exec=$BIN/zro --restart
EOF

systemctl --user daemon-reload
systemctl --user restart zro 2>/dev/null || true
command -v update-desktop-database >/dev/null && update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" >/dev/null 2>&1 || true
echo "Zro installed. Open it from your app launcher, or run: zro"
