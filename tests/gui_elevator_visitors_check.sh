#!/usr/bin/env bash
# Runs tests/gui_elevator_visitors_check.py on a hidden screen with a private home folder.
# Safe while a screen reader is running: no real DISPLAY, no accessibility bus.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d /tmp/ow-gui.XXXX)
chmod 700 "$work"
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/home" "$work/run"
xvfb=$(nix-build '<nixpkgs>' -A xvfb-run --no-out-link 2>/dev/null | tail -1)
cd "$here"
env -u DISPLAY -u WAYLAND_DISPLAY -u DBUS_SESSION_BUS_ADDRESS -u AT_SPI_BUS_ADDRESS \
  HOME="$work/home" XDG_DATA_HOME="$work/home/data" XDG_CONFIG_HOME="$work/home/config" XDG_CACHE_HOME="$work/home/cache" \
  XDG_RUNTIME_DIR="$work/run" NO_AT_BRIDGE=1 PATH="$xvfb/bin:$PATH" \
  nix-shell --run "dbus-run-session -- xvfb-run -a python3 tests/gui_elevator_visitors_check.py"
