#!/bin/sh
# Install all runtime components before launching Moss. Run as your normal Pi user.
set -eu
cd "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
if [ "$(id -u)" -eq 0 ]; then
    echo "Run ./setup.sh as your normal user; it invokes sudo only for apt." >&2
    exit 1
fi
launch=yes
case "${1:-}" in
    "") ;;
    --no-launch) launch=no ;;
    *) echo "Usage: ./setup.sh [--no-launch]" >&2; exit 2 ;;
esac
if [ "$#" -gt 1 ]; then exit 2; fi
state=${MOSS_STATE:-"$HOME/.local/share/moss-mayhem"}
umask 077
mkdir -p "$state"
installed() {
    [ "$(dpkg-query -W -f='${Status}' "$1" 2>/dev/null || true)" = "install ok installed" ]
}
candidate() {
    apt-cache policy "$1" | awk '/Candidate:/ {if ($2 != "(none)") found=1} END {exit !found}'
}
# The manifest contains only fixed package names, one per line.
packages=$(grep -vE '^[[:space:]]*(#|$)' tools/runtime-packages.txt)
browser=""
for package in chromium-browser chromium; do
    if installed "$package"; then browser=$package; break; fi
done
missing=""
for package in $packages; do
    if ! installed "$package"; then missing="$missing $package"; fi
done
if [ -z "$browser" ] || [ -n "$missing" ]; then
    echo "Installing missing Moss components. Existing files and accounts are kept."
    sudo apt-get -o Acquire::Retries=3 update
    if [ -z "$browser" ]; then
        for package in chromium-browser chromium; do
            if candidate "$package"; then browser=$package; break; fi
        done
        if [ -z "$browser" ]; then
            echo "No Chromium package is available in this OS release's repositories." >&2
            exit 1
        fi
        missing="$missing $browser"
    fi
    # Only install what is missing. Do not upgrade the OS or replace network profiles.
    if [ -n "$missing" ]; then
        sudo apt-get -o Acquire::Retries=3 install -y --no-install-recommends $missing
    fi
fi
# Widevine is supplied only where the OS repository supports it.
if ! installed libwidevinecdm0; then
    if candidate libwidevinecdm0; then
        if ! sudo apt-get -o Acquire::Retries=3 install -y libwidevinecdm0; then
            echo "Widevine could not be installed. Spotify protected playback may be unavailable." >&2
        fi
    else
        echo "Widevine package unavailable on this OS. Spotify protected playback may be unavailable." >&2
    fi
fi
git submodule update --init --recursive
sh tools/install_lgpio.sh
sh tools/install_math.sh --prepared
make -j2
# Stop the old authenticated bridge and select Chromium, which retains the user session.
python3 services/main.py browser-setup engine chromium
# Check normal Chromium with the actual X desktop and noVNC stack.
if ! python3 tests/desktop_live.py; then
    echo "Graphical browser test failed. Moss can still start; inspect the browser error above." >&2
fi
python3 services/main.py setup-status
if [ "$launch" = yes ]; then
    echo "Starting Moss Mayhem."
    echo "Initial setup (connect your PC to the same Wi-Fi/Ethernet network):"
    if ! python3 services/main.py setup-web first-run; then
        echo "LAN setup is unavailable. Connect Wi-Fi in Moss and retry PC setup."
    fi
    exec ./moss_mayhem
fi
