#!/bin/sh
# Keep the fallback C library private to Moss. No root install or daemon.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
directory="$root/.deps/lgpio"
revision=bcccd782eceedc5b278b3056ea81d5fbbb89c489

# Prefer a previously installed working system C library (including source installs).
# Compile and link only: do not open any GPIO device during this check.
if [ ! -e "$directory" ]; then
    scratch=$(mktemp -d)
    trap 'rm -rf "$scratch"' EXIT HUP INT TERM
    if printf '#include <lgpio.h>\nint main(void){return lgGpiochipOpen(0);}\n' |
        cc -x c - -o "$scratch/probe" -llgpio -pthread -lrt >/dev/null 2>&1; then
        echo "System lgpio C library is ready."
        exit 0
    fi
    mkdir -p "$(dirname "$directory")"
    git init "$directory"
    git -C "$directory" remote add origin https://github.com/joan2937/lg.git
fi

if [ ! -d "$directory/.git" ]; then
    echo "Moss lgpio dependency path is not a Git checkout: $directory" >&2
    exit 1
fi
if ! git -C "$directory" rev-parse --verify HEAD >/dev/null 2>&1; then
    git -C "$directory" fetch --depth 1 origin "$revision"
    git -C "$directory" checkout --detach FETCH_HEAD
fi
if [ "$(git -C "$directory" rev-parse HEAD)" != "$revision" ]; then
    echo "Unexpected lgpio revision. Expected $revision in $directory; existing files kept." >&2
    exit 1
fi
if ! git -C "$directory" diff --quiet HEAD --; then
    echo "The pinned lgpio source was modified. Refusing to build changed dependency files." >&2
    exit 1
fi

echo "Building the local lgpio C library (no system install)."
make -C "$directory" -f Makefile -f "$root/tools/lgpio-local.mk" -j2 liblgpio.a
echo "Local lgpio is ready."
