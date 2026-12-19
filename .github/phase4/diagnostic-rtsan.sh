#!/usr/bin/env bash
set -euo pipefail

evidence="$PWD/phase4-rtsan-evidence"
mkdir "$evidence"
stage=identity
finish() {
    status=$?
    trap - EXIT
    printf 'stage=%s\nexit=%s\nfinished_utc=%s\n' "$stage" "$status" "$(date -u +%FT%TZ)" > "$evidence/result.txt"
    if ! (cd "$evidence" && find . -type f ! -name SHA256SUMS -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS); then
        exit 1
    fi
    exit "$status"
}
trap finish EXIT

cd candidate
{
    printf 'workflow_sha=%s\nrun=%s\nattempt=%s\nimage=%s %s\nstarted_utc=%s\n' \
        "$GITHUB_SHA" "$GITHUB_RUN_ID" "$GITHUB_RUN_ATTEMPT" "${ImageOS:-unknown}" \
        "${ImageVersion:-unknown}" "$(date -u +%FT%TZ)"
    git rev-parse HEAD HEAD^{tree}
    uname -a
    lscpu
    cat /etc/os-release
} > "$evidence/identity.txt"
test "$(git rev-parse HEAD)" = b44cc32f756e47fdd008c7d2b3e05d0a4d7b8eb9
test "$(git rev-parse HEAD^{tree})" = 29a487b843a6fce38d86fd014112cb50fdc58a5f
test -z "$(git status --porcelain=v1)"
test -z "${RTSAN_OPTIONS+x}"

stage=setup
{
    bash scripts/configure-ci-apt-mirrors.sh --self-test
    sudo bash scripts/configure-ci-apt-mirrors.sh
    bash scripts/setup-linux.sh full
    bash scripts/setup-llvm-apt.sh 22
    clang++-22 --version
} 2>&1 | tee "$evidence/setup.log"

stage=canary
clang++-22 -std=c++23 -O2 -g -fsanitize=realtime tests/realtime_canary.cpp \
    -o "$RUNNER_TEMP/phase4-rtsan-canary" 2>&1 | tee "$evidence/canary-build.log"
sha256sum "$RUNNER_TEMP/phase4-rtsan-canary" > "$evidence/canary.sha256"
canary_status=0
"$RUNNER_TEMP/phase4-rtsan-canary" > "$evidence/canary-run.log" 2>&1 || canary_status=$?
printf '%s\n' "$canary_status" > "$evidence/canary-exit.txt"
test "$canary_status" = 43
grep -m 1 'ERROR: RealtimeSanitizer' "$evidence/canary-run.log"

stage=configure
build="$RUNNER_TEMP/phase4-rtsan-build"
cmake -B "$build" -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo \
    -DCMAKE_C_COMPILER=clang-22 -DCMAKE_CXX_COMPILER=clang++-22 \
    -DCMAKE_C_FLAGS="-fsanitize=realtime -fno-omit-frame-pointer" \
    -DCMAKE_CXX_FLAGS="-fsanitize=realtime -fno-omit-frame-pointer -DANAMORPH_RTSAN_LANE=1" \
    -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=realtime" \
    -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DANAMORPH_BUILD_STANDALONE=OFF \
    -DANAMORPH_LR4_DIAGNOSTIC_TESTS=ON 2>&1 | tee "$evidence/configure.log"
cp "$build/CMakeCache.txt" "$evidence/"
python3 - "$build/compile_commands.json" "$evidence/diagnostic-compile.json" <<'PY'
import json
from pathlib import Path
import sys

commands = json.loads(Path(sys.argv[1]).read_text())
rows = [entry for entry in commands if "CMakeFiles/AnamorphTests.dir/" in entry["command"]
        and entry["file"].endswith("/MultibandWidth.cpp")]
Path(sys.argv[2]).write_text(json.dumps(rows, indent=2) + "\n")
if len(rows) != 1 or not rows[0]["file"].endswith("/src/dsp/MultibandWidth.cpp") or not all(
    flag in rows[0]["command"] for flag in ("-DANAMORPH_LR4_DIAGNOSTIC=1", "-fsanitize=realtime")
):
    sys.exit("Missing diagnostic DSP source/RTSan compile flags")
PY
python3 worklogs/save-preset-return/verify-effective-juce.py --configured-build-only "$build" \
    2>&1 | tee "$evidence/verify-juce.log"
cp "$(find "$build" -path '*/juce-src/anamorph-effective-juce.txt' -print -quit)" "$evidence/"

stage=build
cmake --build "$build" --target AnamorphTests 2>&1 | tee "$evidence/build.log"
binary="$build/AnamorphTests_artefacts/RelWithDebInfo/AnamorphTests"
sha256sum "$binary" > "$evidence/dsp-binary.sha256"
stage=execution
test_status=0
timeout 600 "$binary" > "$evidence/dsp.txt" 2>&1 || test_status=$?
printf '%s\n' "$test_status" > "$evidence/dsp-exit.txt"
if [ "$test_status" != 0 ]; then
    cp -p "$binary" "$evidence/"
    tail -n 35 "$evidence/dsp.txt"
    exit "$test_status"
fi
grep -Ex '[1-9][0-9]* checks, 0 failures' "$evidence/dsp.txt"
test -z "$(git status --porcelain=v1)"
stage=completed
