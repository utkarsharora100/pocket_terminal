#!/bin/sh
# Run as the normal Pi user. Only package installation requires sudo.
set -eu
cd "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
if [ "$(id -u)" -eq 0 ]; then
    echo "Run setup as your normal user." >&2
    exit 1
fi
case "${1:-}" in
    ""|--no-launch) ;;
    *) echo "Usage: ./setup.sh [--no-launch]" >&2; exit 2 ;;
esac
umask 077
missing=""
for package in $(grep -vE '^[[:space:]]*(#|$)' tools/runtime-packages.txt); do
    if [ "$(dpkg-query -W -f='${Status}' "$package" 2>/dev/null || true)" != "install ok installed" ]; then
        missing="$missing $package"
    fi
done
if [ -n "$missing" ]; then
    sudo apt-get -o Acquire::Retries=3 update
    sudo env DEBIAN_FRONTEND=noninteractive apt-get -o Acquire::Retries=3 install -y --no-install-recommends $missing
fi
git submodule update --init --recursive
sh tools/install_lgpio.sh
make -j2
python3 services/main.py setup-status
if [ "${1:-}" != "--no-launch" ]; then
    exec ./thornroot
fi
