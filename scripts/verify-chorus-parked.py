#!/usr/bin/env python3
"""Compare parked-path output/state with the immutable approved source.

The temporary mutations and counters are test-only; no production file is
rewritten. A nonzero exit means an oracle, liveness control or comparison failed.
"""
import argparse
import hashlib
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
BASE = 'df4bcb869ae0e920fdd64f1628eb794e7634b74a'


def replace_once(text, before, after, label):
    if text.count(before) != 1:
        raise RuntimeError(f'{label}: expected exactly one source anchor, found {text.count(before)}')
    return text.replace(before, after, 1)


def instrument(text):
    text = replace_once(text, 'namespace anamorph\n{',
        'namespace anamorph\n{\nextern int chorusWitnessCubicReads;\nextern int chorusWitnessTickCalls;', 'namespace')
    text = replace_once(text, 'int ahead, double delaySamps) const noexcept\n{',
        'int ahead, double delaySamps) const noexcept\n{\n    ++chorusWitnessCubicReads;', 'cubic counter')
    return replace_once(text,
        'const auto tick = [this, extent, phaseStep, safeRate] (ChorusControl& ctl) noexcept\n    {',
        'const auto tick = [this, extent, phaseStep, safeRate] (ChorusControl& ctl) noexcept\n    {\n        ++chorusWitnessTickCalls;',
        'tick counter')


def compile_one(source, header_dir, witness, output):
    compiler = shlex.split(os.environ.get('CXX', 'c++'))
    subprocess.run(compiler + ['-std=c++17', '-O2', '-ffp-contract=off', '-I', str(header_dir),
                               str(witness), str(source), '-o', str(output)], check=True)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def same_bytes(a, b):
    if a.stat().st_size != b.stat().st_size:
        return False
    with a.open('rb') as left, b.open('rb') as right:
        while True:
            x, y = left.read(1024 * 1024), right.read(1024 * 1024)
            if x != y:
                return False
            if not x:
                return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quick', action='store_true', help='run the small matrix plus all liveness controls')
    args = parser.parse_args()
    old = subprocess.check_output(['git', 'show', f'{BASE}:src/dsp/ChorusEngine.cpp'], cwd=ROOT, text=True)
    header = subprocess.check_output(['git', 'show', f'{BASE}:src/dsp/ChorusEngine.h'], cwd=ROOT, text=True)
    current = (ROOT / 'src/dsp/ChorusEngine.cpp').read_text()
    witness = ROOT / 'tests/chorus_parked_witness.cpp'
    work_witness = ROOT / 'tests/chorus_parked_work_witness.cpp'
    mutations = {
        'frozen live control': lambda s: replace_once(s, 'tick (chorusControl); // the authoritative timeline advances exactly once',
            'if (! parked) tick (chorusControl); // intentional test mutation', 'live control'),
        'cold wet history': lambda s: replace_once(s,
            'chorusWetL[(size_t) chorusWetIndex] = nowL;\n        chorusWetR[(size_t) chorusWetIndex] = nowR;',
            'if (! parked) { chorusWetL[(size_t) chorusWetIndex] = nowL; chorusWetR[(size_t) chorusWetIndex] = nowR; }',
            'wet history'),
        'cold delay history': lambda s: replace_once(s,
            'bufL[(size_t) writeL] = left[n];\n        bufR[(size_t) writeR] = right[n];\n        const float nowL = readCubic',
            'if (! parked) { bufL[(size_t) writeL] = left[n]; bufR[(size_t) writeR] = right[n]; }\n        const float nowL = readCubic',
            'delay history'),
        'frozen shared depth': lambda s: replace_once(s,
            'currentDepth += smooth * (oldDepthTarget - currentDepth);',
            'if (! parked) currentDepth += smooth * (oldDepthTarget - currentDepth);', 'shared depth'),
        'early wet parking': lambda s: replace_once(s,
            'const bool parked = ! (std::abs (amount) > 0.0f)\n                     && (std::equal_to<float>{} (nextWet, currentWet) || ! (std::abs (currentWet) > 0.0f));',
            'const bool parked = ! (std::abs (amount) > 0.0f);', 'fixpoint guard'),
        'missing active forecast': lambda s: replace_once(s,
            'if (! parked)\n        {\n            auto forecast = chorusControl;',
            'if (false && ! parked)\n        {\n            auto forecast = chorusControl;', 'active forecast'),
    }
    with tempfile.TemporaryDirectory(prefix='anamorph-chorus-parked-') as directory:
        tmp = Path(directory)
        old_dir = tmp / 'approved'; old_dir.mkdir()
        (old_dir / 'ChorusEngine.h').write_text(header)
        (old_dir / 'ChorusEngine.cpp').write_text(old)
        old_exe, new_exe = tmp / 'approved-test', tmp / 'current-test'
        compile_one(old_dir / 'ChorusEngine.cpp', old_dir, witness, old_exe)
        compile_one(ROOT / 'src/dsp/ChorusEngine.cpp', ROOT / 'src/dsp', witness, new_exe)
        old_fast, new_fast = tmp / 'approved-fast.bin', tmp / 'current-fast.bin'
        subprocess.run([str(old_exe), str(old_fast), '--fast'], check=True)
        subprocess.run([str(new_exe), str(new_fast), '--fast'], check=True)
        if not same_bytes(old_fast, new_fast):
            raise RuntimeError('approved and current fast output/state differ')

        for name, mutate in mutations.items():
            source = tmp / 'mutant.cpp'; source.write_text(mutate(current))
            binary = tmp / 'mutant-test'; data = tmp / 'mutant.bin'
            compile_one(source, ROOT / 'src/dsp', witness, binary)
            result = subprocess.run([str(binary), str(data), '--fast'])
            if result.returncode != 0:
                raise RuntimeError(f'mutation did not finish its comparison trace: {name} ({result.returncode})')
            if same_bytes(old_fast, data):
                raise RuntimeError(f'mutation not detected: {name}')
            print(f'mutation detected: {name}', flush=True)

        old_instrumented = tmp / 'approved-instrumented.cpp'
        new_instrumented = tmp / 'current-instrumented.cpp'
        old_instrumented.write_text(instrument(old)); new_instrumented.write_text(instrument(current))
        old_work, new_work = tmp / 'approved-work', tmp / 'current-work'
        compile_one(old_instrumented, old_dir, work_witness, old_work)
        compile_one(new_instrumented, ROOT / 'src/dsp', work_witness, new_work)
        if subprocess.run([str(old_work)]).returncode == 0:
            raise RuntimeError('work counter did not reject the unoptimized control')
        subprocess.run([str(new_work)], check=True)
        print('work counter rejects the unoptimized control and accepts the parked optimization', flush=True)

        if not args.quick:
            approved, candidate = tmp / 'approved.bin', tmp / 'current.bin'
            subprocess.run([str(old_exe), str(approved)], check=True)
            subprocess.run([str(new_exe), str(candidate)], check=True)
            if not same_bytes(approved, candidate):
                raise RuntimeError('approved and current full output/state differ')
            print(f'full output/state: {approved.stat().st_size} bytes; SHA-256 {digest(approved)}', flush=True)
        print(f'parked equivalence and controls PASS against {BASE}', flush=True)


if __name__ == '__main__':
    main()
