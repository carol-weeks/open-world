#!/usr/bin/env bash
# Primary owners: Carol Weeks and Joshua Hildebrand
# SPDX-License-Identifier: AGPL-3.0-or-later
# Open World for Linux: build and install it for your user. No root needed.
#
# From a copy of the source:   bash scripts/build-linux.sh
# Or download and install the newest version in one step:
#   curl -fsSL https://raw.githubusercontent.com/jhdrummer3/open-world/main/scripts/build-linux.sh | bash
#
# With Nix (Sona, NixOS) it builds with Nix and adds it to your Nix profile.
# Elsewhere it needs python3 with GTK 3, GStreamer and numpy, and copies the
# game into ~/.local/share/open-world-program. Your saved game is not touched.
set -euo pipefail

REPO=jhdrummer3/open-world
APP=open-world
DATA=${XDG_DATA_HOME:-$HOME/.local/share}
BIN=$HOME/.local/bin
say() { printf '%s\n' "$*"; }
die() { say "Error: $*" >&2; exit 1; }

case "$(uname -s)" in
  Linux) ;;
  *) die "this script is for Linux. Windows has OpenWorld-Setup.exe on the GitHub release page." ;;
esac

# Run from a copy of the source? Then build that copy; else download it.
HERE=$(dirname "${BASH_SOURCE[0]:-/nonexistent/x}")
WORK=""
if [ -f "$HERE/../open_world.py" ]; then
  SRC=$(cd "$HERE/.." && pwd)
else
  WORK=$(mktemp -d "${TMPDIR:-/tmp}/open-world-build.XXXXXX")
  trap 'rm -rf "$WORK"' EXIT
  say "Downloading Open World from GitHub (about 2 GB with its sounds)."
  curl -fsSL --retry 3 "https://github.com/$REPO/archive/refs/heads/main.tar.gz" | tar xz -C "$WORK"
  SRC=$(echo "$WORK"/*/); SRC=${SRC%/}
fi

if command -v nix-build >/dev/null; then
  say "Nix found. Building with Nix."
  OUT=$(nix-build -Q "$SRC" --no-out-link)
  NIX="nix --extra-experimental-features nix-command"
  if [ -f "$HOME/.nix-profile/manifest.json" ] && command -v nix >/dev/null; then
    $NIX profile remove "$APP" >/dev/null 2>&1 || true
    $NIX profile add "$OUT" 2>/dev/null || $NIX profile install "$OUT"
  else
    nix-env -i "$OUT" >/dev/null
  fi
  say "Installed. Open Open World from the Games menu, or run: $APP"
  exit 0
fi

say "Checking what the game needs."
# 2.39.0: on Arch, Debian, Ubuntu and Fedora, install what is missing with the system's own package manager
# (sudo only when something is missing).
needs_packages() {
  command -v python3 >/dev/null || return 0
  python3 -c 'import gi; gi.require_version("Gtk", "3.0"); gi.require_version("Gst", "1.0"); from gi.repository import Gtk, Gst; import numpy' 2>/dev/null && return 1
  return 0
}
if needs_packages; then
  family=$( [ -r /etc/os-release ] && . /etc/os-release; echo " ${ID:-} ${ID_LIKE:-} " )
  pm=""; extra=""
  case $family in
    *" arch "*) pm="pacman -Sy --needed --noconfirm"; pkgs="python python-gobject gtk3 gst-plugins-base gst-plugins-good python-numpy espeak-ng"; extra="gst-libav" ;;
    *" debian "*|*" ubuntu "*) pm="apt-get install -y"; pkgs="python3 python3-gi gir1.2-gtk-3.0 gir1.2-gstreamer-1.0 gstreamer1.0-plugins-base gstreamer1.0-plugins-good python3-numpy espeak-ng"; extra="gstreamer1.0-libav" ;;
    *" fedora "*|*" rhel "*) pm="dnf install -y"; pkgs="python3 python3-gobject gtk3 gstreamer1-plugins-base gstreamer1-plugins-good python3-numpy espeak-ng"; extra="gstreamer1-plugin-libav" ;;
  esac
  if [ -n "$pm" ]; then
    say "Open World needs some programs. Installing them with the system's package manager:"
    say "  $pkgs $extra"
    if [ "$(id -u)" = 0 ]; then SUDO=""
    elif { : </dev/tty; } 2>/dev/null; then SUDO="sudo"; say "It may ask for your password."
    else SUDO="sudo -n"; fi
    case $pm in apt-get*) $SUDO apt-get update -qq || true ;; esac
    # shellcheck disable=SC2086
    $SUDO $pm $pkgs || say "Some programs could not be installed."
    # shellcheck disable=SC2086
    [ -n "$extra" ] && { $SUDO $pm $extra >/dev/null 2>&1 || say "Note: $extra was not installed; a few sounds may not play."; }
  fi
fi
command -v python3 >/dev/null || die "python3 is missing."
missing=()
python3 -c 'import gi; gi.require_version("Gtk", "3.0"); from gi.repository import Gtk' 2>/dev/null || missing+=("GTK 3 for Python")
python3 -c 'import gi; gi.require_version("Gst", "1.0"); from gi.repository import Gst' 2>/dev/null || missing+=("GStreamer for Python")
python3 -c 'import numpy' 2>/dev/null || missing+=("numpy")
if [ ${#missing[@]} -gt 0 ]; then
  say "These are missing: ${missing[*]}"
  say "On Debian or Ubuntu: sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-gstreamer-1.0 gstreamer1.0-plugins-good gstreamer1.0-libav python3-numpy espeak-ng"
  say "On Fedora: sudo dnf install python3-gobject gtk3 gstreamer1-plugins-good gstreamer1-libav python3-numpy espeak-ng"
  say "On Arch: sudo pacman -S python-gobject gtk3 gst-plugins-good gst-libav python-numpy espeak-ng"
  die "install them, then run this script again."
fi

D=$DATA/open-world-program
say "Installing into $D."
rm -rf "$D.new"
mkdir -p "$D.new" "$BIN" "$DATA/applications"
cp "$SRC"/*.py "$D.new/"
cp -r "$SRC/sounds" "$D.new/sounds"
cp "$SRC/LICENSE" "$D.new/"
rm -rf "$D"; mv "$D.new" "$D"
cat > "$BIN/$APP" <<SH
#!/bin/sh
exec python3 "$D/open_world.py" "\$@"
SH
chmod +x "$BIN/$APP"
sed "s|^Exec=.*|Exec=$BIN/$APP|" "$SRC/open-world.desktop" > "$DATA/applications/open-world.desktop"
command -v update-desktop-database >/dev/null && update-desktop-database "$DATA/applications" 2>/dev/null || true
say "Installed. Open Open World from the Games menu, or run: $BIN/$APP"
case ":$PATH:" in *":$BIN:"*) ;; *) say "Note: $BIN is not on your PATH, so use the full path above or the menu." ;; esac
