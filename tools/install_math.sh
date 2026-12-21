#!/bin/sh
# Run once on the Pi. Seshat remains a separately installed GPLv3 program.
set -eu
state=${MOSS_STATE:-"$HOME/.local/share/moss-mayhem"}
directory=${MOSS_SESHAT:-"$state/seshat"}
sudo apt-get update
sudo apt-get install -y git g++ make libboost-dev libxerces-c-dev python3-sympy
mkdir -p "$(dirname "$directory")"
if [ ! -d "$directory/.git" ]; then
    git init "$directory"
    git -C "$directory" remote add origin https://github.com/falvaro/seshat.git
    git -C "$directory" fetch --depth 1 origin 84c677cf3b916646ea122003236b5ca96039ff2a
    git -C "$directory" checkout --detach FETCH_HEAD
fi
cd "$directory"
# Use the original C++ dialect; keep parallelism at one on the Pi Zero.
make -j1 FLAGS="-O2 -std=c++11 -Wno-unused-result"
./seshat -c Config/CONFIG -i SampleMathExps/exp.scgink
