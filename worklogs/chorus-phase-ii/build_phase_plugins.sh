#!/usr/bin/env bash
# Isolated, nonshipping Linux VST3 phase-only prototypes.
# Usage: build_phase_plugins.sh REPO JUCE LAB. LAB must not already exist.
set -euo pipefail
repo=$(realpath "$1")
juce=$(realpath "$2")
lab="$3"
test ! -e "$lab"
mkdir -p "$lab/source"
lab=$(realpath "$lab")
test "$(git -C "$juce" rev-parse HEAD)" = 654bdbc7a9db0dae90849b44abe91f339e9f0768
test "$(docker --host=unix:///var/run/docker.sock image inspect rolly-linux-dev:ubuntu24.04-clang22 --format '{{.Id}}')" = sha256:a160ef99fd80eb50a0ea0ac01ae54f92abf3b83ea98d040da610b366acb36932
git -C "$repo" archive 4f1b15cd683561e8a76e58191abe8a46c080441e | tar -x -C "$lab/source"
cp "$lab/source/src/dsp/ChorusEngine.cpp" "$lab/ChorusEngine-original.cpp"
cat > "$lab/inside.sh" <<'INNER'
#!/usr/bin/env bash
set -euo pipefail
cmake -S "$LAB/source" -B "$LAB/build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_C_COMPILER=clang-22 -DCMAKE_CXX_COMPILER=clang++-22 \
  -DFETCHCONTENT_SOURCE_DIR_JUCE="$JUCE" -DANAMORPH_BUILD_TESTS=ON -DANAMORPH_BUILD_DSPDUMP=ON > "$LAB/configure.log" 2>&1
for variant in control-90 phase-45 phase-180; do
  python3 - "$LAB" "$variant" <<'PY'
from pathlib import Path
import sys
lab=Path(sys.argv[1]);variant=sys.argv[2];s=(lab/'ChorusEngine-original.cpp').read_text()
old='const float dR = baseSamps + depthSamps * sinR;'
comment='// Chorus: single modulated tap, L/R LFOs 90 degrees apart for width.'
assert s.count(old)==1 and s.count(comment)==1
if variant=='phase-45':
 s=s.replace(old,'const float dR = baseSamps + depthSamps * ((sinL + sinR) * 0.7071067811865475244f);').replace(comment,'// Experimental Chorus: L/R LFOs 45 degrees apart; Dimensional unchanged.')
elif variant=='phase-180':
 s=s.replace(old,'const float dR = baseSamps - depthSamps * sinL;')  # Retained baseline comment is stale in this scratch-only variant.
(lab/'source/src/dsp/ChorusEngine.cpp').write_text(s)
PY
  suffix="${variant#phase-}"
  cmake --build "$LAB/build" --parallel 2 --target Anamorph_VST3 > "$LAB/build-$suffix.log" 2>&1
  mkdir -p "$LAB/builds/$variant"
  cp -a "$LAB/build/Anamorph_artefacts/Release/VST3/Anamorph.vst3" "$LAB/builds/$variant/"
  cp "$LAB/source/src/dsp/ChorusEngine.cpp" "$LAB/builds/$variant/ChorusEngine.cpp"
  sha256sum "$LAB/builds/$variant/ChorusEngine.cpp" "$LAB/builds/$variant/Anamorph.vst3/Contents/x86_64-linux/Anamorph.so" > "$LAB/builds/$variant/SHA256SUMS.txt"
done
INNER
chmod +x "$lab/inside.sh"
docker --host=unix:///var/run/docker.sock run --rm --network none --cpus=2 \
  --user "$(id -u):$(id -g)" -e LAB="$lab" -e JUCE="$juce" \
  -v "$lab:$lab" -v "$juce:$juce:ro" -w "$lab" \
  rolly-linux-dev:ubuntu24.04-clang22 bash "$lab/inside.sh"
