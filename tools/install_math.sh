#!/bin/sh
# Run once on the Pi. Seshat remains a separately installed GPLv3 program.
set -eu
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
patch="$script_dir/patches/seshat-cxx11.patch"
migration="$script_dir/patches/seshat-distance.patch"
revision=84c677cf3b916646ea122003236b5ca96039ff2a
state=${MOSS_STATE:-"$HOME/.local/share/moss-mayhem"}
directory=${MOSS_SESHAT:-"$state/seshat"}
case "${1:-}" in
    "") sudo apt-get -o Acquire::Retries=3 update; sudo apt-get -o Acquire::Retries=3 install -y git g++ make libboost-dev libxerces-c-dev python3-sympy ;;
    --prepared) ;;
    *) echo "Usage: install_math.sh [--prepared]" >&2; exit 2 ;;
esac
mkdir -p "$(dirname "$directory")"
if [ ! -d "$directory/.git" ]; then
    git init "$directory"
    git -C "$directory" remote add origin https://github.com/falvaro/seshat.git
fi
if ! git -C "$directory" rev-parse --verify HEAD >/dev/null 2>&1; then
    git -C "$directory" fetch --depth 1 origin "$revision"
    git -C "$directory" checkout --detach FETCH_HEAD
fi
cd "$directory"
if [ "$(git rev-parse HEAD)" != "$revision" ]; then
    echo "Seshat checkout is not the supported revision: $revision" >&2
    echo "Use a separate MOSS_SESHAT directory rather than overwriting your checkout." >&2
    exit 1
fi
# Backport danipozo's upstream C++11 compatibility changes (PR #20, GPLv3).
# The Makefile hunk is omitted because we choose compiler flags below.
if git apply --reverse --check "$patch" 2>/dev/null; then
    echo "Seshat C++11 compatibility patch already applied."
    if [ -x ./seshat ] && ./seshat -c Config/CONFIG -i SampleMathExps/exp.scgink; then
        echo "Existing recognizer passed its sample."; exit 0
    fi
elif git apply --check "$patch" 2>/dev/null; then
    git apply --whitespace=nowarn "$patch"
elif git apply --check "$migration" 2>/dev/null; then
    # Upgrade the previous patch without resetting any upstream files.
    git apply "$migration"
    if ! git apply --reverse --check "$patch" 2>/dev/null; then
        git apply --reverse "$migration"
        echo "Seshat headers differ from the supported patch; migration reverted." >&2
        exit 1
    fi
    echo "Updated Seshat iterator compatibility."
else
    echo "Seshat headers differ from the supported patch; no files overwritten." >&2
    exit 1
fi
# The old Makefile does not declare every header dependency. Rebuild cleanly.
# Limit compilation to one process to respect Pi Zero memory.
make clean
make -j1 FLAGS="-O2 -std=c++11 -Wno-unused-result"
./seshat -c Config/CONFIG -i SampleMathExps/exp.scgink
