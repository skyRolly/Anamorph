#!/usr/bin/env bash
# Run from the isolated experiment directory after the fresh 14 ms build.
set -euo pipefail
work="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$work"
os_image=rolly-linux-dev:ubuntu24.04-clang22
docker_local() {
    env -u DOCKER_HOST -u DOCKER_CONTEXT -u DOCKER_TLS -u DOCKER_TLS_VERIFY -u DOCKER_CERT_PATH \
        docker --host=unix:///var/run/docker.sock "$@"
}
run_native() {
    docker_local run --rm --network none --cpus=2 --user "$(id -u):$(id -g)" \
        -v "$work:$work" -w "$work" "$os_image" "$@"
}
common=$(git -C common rev-parse HEAD)
control=$(git -C common rev-parse HEAD^)
juce=$(git -C juce rev-parse HEAD)
test "$juce" = 654bdbc7a9db0dae90849b44abe91f339e9f0768
git -C common diff --quiet "$control" "$common" -- CMakeLists.txt src tests
stage=native/build
product="$stage/Anamorph_artefacts/Release"

mkdir -p builds logs
{
    printf 'Runtime image %s %s\n' "$os_image" "$(docker_local image inspect --format '{{.Id}}' "$os_image")"
    printf 'JUCE %s\n' "$juce"
    run_native clang++-22 --version
    run_native bash -c 'ldd --version | head -n1'
} > logs/native-toolchain.txt

snapshot() {
    local voice="$1" source="$2"
    local dest="builds/$voice"
    mkdir "$dest"
    cp -a "$product/VST3/Anamorph.vst3" "$product/Standalone/Anamorph" "$dest/"
    for target in AnamorphDspDump AnamorphTests AnamorphStateTests; do
        cp -a "$stage/${target}_artefacts/Release/$target" "$dest"
    done
    printf 'Source commit %s\nCommon investigation commit %s\nJUCE %s\n' "$source" "$common" "$juce" > "$dest/BUILD.txt"
    (
        cd "$dest"
        find Anamorph.vst3 -type f -print0 | sort -z | xargs -0 sha256sum
        sha256sum Anamorph AnamorphTests AnamorphStateTests AnamorphDspDump
    ) > "$dest/SHA256SUMS.txt"
}

snapshot 14ms "$control"
for voice in 9ms 8ms; do
    source="$(git -C "$voice" rev-parse HEAD)"
    expected=$(printf '%s\n' src/dsp/ChorusEngine.cpp tests/chorus_centre_tests.h tests/dsp_tests.cpp)
    actual=$(git -C "$voice" diff --name-only "$control" "$source" -- CMakeLists.txt src tests)
    test "$actual" = "$expected"
    for path in src/dsp/ChorusEngine.cpp tests/dsp_tests.cpp tests/chorus_centre_tests.h; do
        git -C "$voice" show "$source:$path" > "native/src/$path"
    done
    run_native cmake --build "$stage" --parallel 2 --target \
        Anamorph_VST3 Anamorph_Standalone AnamorphTests AnamorphStateTests AnamorphDspDump \
        > "logs/build-$voice.log" 2>&1
    snapshot "$voice" "$source"
    printf 'Built and identified %s at %s\n' "$voice" "$source"
done
