#!/usr/bin/env bash
# Remove the Zro desktop app. Keeps your data (maps, settings) unless you pass --purge.
set -u
systemctl --user disable --now zro 2>/dev/null
rm -f "$HOME/.config/systemd/user/zro.service" "$HOME/.local/bin/zro" "$HOME/.local/share/applications/zro.desktop"
rm -f "$HOME"/.local/share/icons/hicolor/*/apps/zro.png
rm -rf "$HOME/.local/share/zro/app"
[ "${1:-}" = "--purge" ] && rm -rf "$HOME/.local/share/zro"
systemctl --user daemon-reload
echo "Zro removed${1:+ (data purged)}."
