#!/usr/bin/env bash
# Run under the pinned Linux container in the experiment directory.
set -u
variant="$1"
target="$PWD/builds/$variant"
src="$PWD/native/src"
log="$PWD/logs"
summary="$log/validation-$variant.tsv"
failed=0
: > "$summary"

check() {
    local label="$1"
    shift
    local status=0
    "$@" > "$log/$label-$variant.log" 2>&1 || status=$?
    printf '%s\t%d\n' "$label" "$status" >> "$summary"
    if [ "$status" != 0 ]; then
        failed=1
    fi
}

check dsp env MALLOC_PERTURB_=1 "$target/AnamorphTests"
check state xvfb-run -a python3 "$src/tests/state_isolation_tests.py" --full-suite -- "$target/AnamorphStateTests"
check dsp-dump "$target/AnamorphDspDump"
check transitions "$target/AnamorphDspDump" --transitions
if [ "$variant" != 14ms ]; then
    check centre "$target/AnamorphTests" --chorus-centre
    check pluginval-deterministic env ANAMORPH_PLUGINVAL_BUNDLE="$target/Anamorph.vst3" \
        bash "$src/scripts/run-pluginval.sh" 10 deterministic vst3
    check pluginval-randomise env ANAMORPH_PLUGINVAL_BUNDLE="$target/Anamorph.vst3" \
        bash "$src/scripts/run-pluginval.sh" 10 randomise vst3
fi
cat "$summary"
exit "$failed"
