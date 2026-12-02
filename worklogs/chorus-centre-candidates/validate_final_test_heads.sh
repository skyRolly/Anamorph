#!/usr/bin/env bash
set -euo pipefail
work="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$work"
run_native() {
  env -u DOCKER_HOST -u DOCKER_CONTEXT -u DOCKER_TLS -u DOCKER_TLS_VERIFY -u DOCKER_CERT_PATH \
    docker --host=unix:///var/run/docker.sock run --rm --network none --cpus=2 \
    --user "$(id -u):$(id -g)" -v "$work:$work" -w "$work" rolly-linux-dev:ubuntu24.04-clang22 "$@"
}
mkdir -p tests-final
for voice in 8ms 9ms; do
    commit="$(git -C "$voice" rev-parse HEAD)"
    audio_sha="$(awk '/^Source commit / {print $3}' "builds/$voice/BUILD.txt")"
    git -C "$voice" diff --quiet "$audio_sha" "$commit" -- CMakeLists.txt src
    dir="tests-final/$voice"
    mkdir "$dir"
    for file in src/dsp/ChorusEngine.cpp tests/dsp_tests.cpp tests/chorus_centre_tests.h; do
        git -C "$voice" show "$commit:$file" > "native/src/$file"
    done
    run_native cmake --build native/build --parallel 2 --target AnamorphTests > "logs/final-test-build-$voice.log" 2>&1
    cp -a native/build/AnamorphTests_artefacts/Release/AnamorphTests "$dir/"
    printf 'Tests source commit %s\nAudio evidence source commit %s\n' "$commit" "$audio_sha" > "$dir/BUILD.txt"
    run_native env MALLOC_PERTURB_=1 "$dir/AnamorphTests" > "logs/dsp-final-$voice.log" 2>&1
    rg '\(1i\) Chorus Depth|checks, [0-9]+ failures|ALL TESTS PASSED' "logs/dsp-final-$voice.log"
done
