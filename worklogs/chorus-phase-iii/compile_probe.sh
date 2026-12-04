#!/usr/bin/env bash
# Standalone, nonshipping experiment; emits only into a user-specified scratch directory.
set -euo pipefail
source_dir="$(cd "$(dirname "$0")" && pwd)"
out="${1:?supply an existing scratch output directory}"
test -d "$out"
g++ -std=c++23 -O3 -fPIC -shared -ffp-contract=off -fno-fast-math \
  "$source_dir/slew_reference.cpp" -o "$out/phase3_slew.so"
g++ -std=c++23 -O3 -fPIC -shared -ffp-contract=off -fno-fast-math \
  "$source_dir/clock_reference.cpp" -o "$out/phase3_clock.so"
