#!/usr/bin/env bash
set -euo pipefail
umask 077
export LC_ALL=C
unset RTSAN_OPTIONS
work="$RUNNER_TEMP/phase11-rtsan"
evidence="$work/evidence"
binaries="$work/binaries"
production="$work/production"
diagnostic="$work/diagnostic"
export CCACHE_DIR="$work/ccache"
cxx=clang++-22
build_type=RelWithDebInfo
juce_pin=ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a
mkdir -p "$evidence" "$binaries" "$work/tools"
if command -v llvm-symbolizer-22 >/dev/null; then
    ln -s "$(command -v llvm-symbolizer-22)" "$work/tools/llvm-symbolizer"
    export PATH="$work/tools:$PATH"
fi
restore_source() {
    result=$?
    if [[ -f "$work/LR4Xover.original.h" ]]; then
        cp "$work/LR4Xover.original.h" src/dsp/LR4Xover.h
    fi
    printf '%s\n' "$result" > "$evidence/experiment.exit"
    exit "$result"
}
trap restore_source EXIT
test "$(git rev-parse HEAD)" = bd8f727632a395acf7ab17032fc3e0acfd142685
test "$(git rev-parse 'HEAD^{tree}')" = d65782c991690178e48cbdc2084ac379f034eaf7
test "$(git -C phase11-control rev-parse HEAD)" = "$GITHUB_SHA"
test -z "$(git -c core.filemode=false diff --name-only HEAD)"
test "$(awk '/^  ANAMORPH_CLANG_VERSION:/ {print $2}' .github/workflows/build.yml)" = 22

{
    date -u +%FT%TZ
    git log -1 --format='source=%H%ntree=%T'
    printf 'control=%s\nrun=%s\nattempt=%s\n' "$GITHUB_SHA" "$GITHUB_RUN_ID" "$GITHUB_RUN_ATTEMPT"
    printf 'image=%s\nimage_version=%s\nrunner_arch=%s\n' "${ImageOS:-}" "${ImageVersion:-}" "$RUNNER_ARCH"
    uname -a
    lscpu
    "$cxx" --version
    cmake --version
    ninja --version
    dpkg-query -W clang-22 libclang-rt-22-dev
    "$cxx" --print-resource-dir
    sha256sum "$(readlink -f "$(command -v "$cxx")")"
} > "$evidence/environment.txt" 2>&1

report_failure() {
    printf '%s failed, see encrypted job evidence\n' "$1" >&2
    return 1
}
run_recorded() {
    local label=$1 result=0
    shift
    printf '%q ' "$@" > "$evidence/$label.command"
    printf '\n' >> "$evidence/$label.command"
    "$@" > "$evidence/$label.log" 2>&1 || result=$?
    printf '%s\n' "$result" > "$evidence/$label.exit"
    if (( result == 0 )); then
        printf '%s completed\n' "$label"
    else
        printf '%s exited %d\n' "$label" "$result"
    fi
    return "$result"
}
verify_report() {
    test "$(cat "$evidence/$1.exit")" = 43 &&
        grep -q 'ERROR: RealtimeSanitizer' "$evidence/$1.log"
}
audit_checks() {
    grep -Eq '^[1-9][0-9]* checks, 0 failures$' "$evidence/$1.log" &&
        ! grep -q 'ERROR: RealtimeSanitizer' "$evidence/$1.log"
}

run_recorded runtime-canary-build "$cxx" -std=c++23 -O2 -g -fsanitize=realtime \
    tests/realtime_canary.cpp -o "$binaries/runtime-canary"
if run_recorded runtime-canary "$binaries/runtime-canary"; then report_failure runtime-canary; fi
verify_report runtime-canary || report_failure runtime-canary
run_recorded runtime-positive-build "$cxx" -std=c++23 -O2 -g -fsanitize=realtime \
    -I src/dsp phase11-control/realtime-positive.cpp -o "$binaries/runtime-positive"
run_recorded runtime-positive "$binaries/runtime-positive"
"$cxx" -E -dM -std=c++23 -fsanitize=realtime -I src/dsp phase11-control/realtime-positive.cpp \
    | sed -n '/^#define ANAMORPH_NONBLOCKING /p' > "$evidence/annotation.txt"
grep -Fq '[[clang::nonblocking]]' "$evidence/annotation.txt"

configure() {
    local label=$1 build=$2 diagnostic_choice=$3
    shift 3
    local launcher=${ANAMORPH_COMPILER_LAUNCHER:-}
    run_recorded "$label-configure" cmake -S . -B "$build" -G Ninja \
        -DCMAKE_BUILD_TYPE="$build_type" \
        -DCMAKE_C_COMPILER=clang-22 -DCMAKE_CXX_COMPILER="$cxx" \
        '-DCMAKE_C_FLAGS=-fsanitize=realtime -fno-omit-frame-pointer' \
        '-DCMAKE_CXX_FLAGS=-fsanitize=realtime -fno-omit-frame-pointer -DANAMORPH_RTSAN_LANE=1' \
        -DCMAKE_EXE_LINKER_FLAGS=-fsanitize=realtime \
        -DCMAKE_C_COMPILER_LAUNCHER="$launcher" -DCMAKE_CXX_COMPILER_LAUNCHER="$launcher" \
        -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DANAMORPH_BUILD_TESTS=ON \
        -DANAMORPH_BUILD_STANDALONE=OFF -DANAMORPH_LR4_DIAGNOSTIC_TOOLS=OFF \
        -DANAMORPH_LR4_DIAGNOSTIC_TESTS="$diagnostic_choice" \
        -DANAMORPH_BUILD_NUMBER="$GITHUB_RUN_NUMBER" "$@"
    cp "$build/CMakeCache.txt" "$evidence/$label-cache.txt"
}
audit_build() {
    local label=$1 build=$2 profile=$3
    ninja -C "$build" -t commands AnamorphTests | tail -1 > "$evidence/$label-link.txt"
    ninja -C "$build" -t deps > "$work/$label-deps.txt"
    python3 -B phase11-control/read-build.py "$build" "$profile" "$juce_pin" \
        "$work/$label-deps.txt" "$evidence/$label-link.txt" > "$evidence/$label-command-receipt.json"
}
retain_executable() {
    local label=$1 exe=$2
    test -x "$exe"
    realpath "$exe" > "$evidence/$label-executed-path.txt"
    sha256sum "$exe" > "$evidence/$label-executable.sha256"
    readelf -n "$exe" > "$evidence/$label-build-id.txt"
    nm "$exe" | awk '$NF ~ /^__rtsan_(realtime_enter|realtime_exit|initialize)$/ {print}' \
        > "$evidence/$label-rtsan-symbols.txt"
    grep -q '__rtsan_realtime_enter' "$evidence/$label-rtsan-symbols.txt"
    cp "$exe" "$binaries/$label-AnamorphTests"
    cmp -s "$exe" "$binaries/$label-AnamorphTests"
}

configure production "$production" OFF
juce="$production/_deps/juce-src"
test "$(git -C "$juce" rev-parse HEAD)" = "$juce_pin"
effects=(-std=c++23 -O2 -I src -I src/dsp -I "$juce/modules"
         -DJUCE_GLOBAL_MODULE_SETTINGS_INCLUDED=1 -DJUCE_STANDALONE_APPLICATION=1
         -Werror=unknown-warning-option -Werror=function-effects -fsyntax-only)
run_recorded effects-positive "$cxx" "${effects[@]}" tests/realtime_effects.cpp
if run_recorded effects-negative "$cxx" "${effects[@]}" -DANAMORPH_EFFECTS_CANARY tests/realtime_effects.cpp; then
    report_failure effects-negative
fi
grep -q -- '-Wfunction-effects' "$evidence/effects-negative.log"

run_recorded production-build cmake --build "$production" --target AnamorphTests --parallel 2
prod_exe="$production/AnamorphTests_artefacts/$build_type/AnamorphTests"
retain_executable production "$prod_exe"
audit_build production "$production" production
run_recorded production-dsp "$prod_exe"
audit_checks production-dsp

configure diagnostic "$diagnostic" ON "-DANAMORPH_JUCE_PATH=$juce"
run_recorded diagnostic-build cmake --build "$diagnostic" --target AnamorphTests --parallel 2
diag_exe="$diagnostic/AnamorphTests_artefacts/$build_type/AnamorphTests"
retain_executable diagnostic "$diag_exe"
audit_build diagnostic "$diagnostic" diagnostic
test "$(cut -d' ' -f1 "$evidence/production-executable.sha256")" != "$(cut -d' ' -f1 "$evidence/diagnostic-executable.sha256")"
run_recorded diagnostic-dsp "$diag_exe"
audit_checks diagnostic-dsp
run_recorded diagnostic-h4 "$diag_exe" --h4-warm-dry
audit_checks diagnostic-h4

header=src/dsp/LR4Xover.h
cp "$header" "$work/LR4Xover.original.h"
python3 -B phase11-control/seed-detector-canary.py "$header"
git diff -- "$header" > "$evidence/recovery-control.diff"
test -s "$evidence/recovery-control.diff"
sha256sum "$work/LR4Xover.original.h" "$header" > "$evidence/recovery-source-identities.txt"
run_recorded recovery-control-build cmake --build "$diagnostic" --target AnamorphTests --parallel 2
retain_executable recovery-control "$diag_exe"
audit_build recovery-control "$diagnostic" diagnostic
test "$(cut -d' ' -f1 "$evidence/recovery-control-executable.sha256")" != "$(cut -d' ' -f1 "$evidence/diagnostic-executable.sha256")"
if run_recorded recovery-control "$diag_exe" --h4-warm-dry; then report_failure recovery-control; fi
verify_report recovery-control || report_failure recovery-control
grep -qi 'malloc' "$evidence/recovery-control.log"
python3 -B phase11-control/recovery-stack.py "$diag_exe" "$evidence/recovery-control.log" \
    > "$evidence/recovery-control-stack.txt"
cp "$work/LR4Xover.original.h" "$header"
test -z "$(git -c core.filemode=false diff --name-only HEAD)"
if command -v ccache >/dev/null; then ccache --show-stats > "$evidence/ccache.txt"; fi
printf 'pass\n' > "$evidence/summary.txt"
printf 'Both DSP suites completed and the diagnostic recovery canary reported its intended violation.\n'
