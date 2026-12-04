#!/usr/bin/env python3
"""Counterbalanced compiled ChorusEngine leaf timings; not DAW deadlines."""
import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import itertools
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import statistics
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
REF8 = '4f1b15cd683561e8a76e58191abe8a46c080441e'
APPROVED = 'df4bcb869ae0e920fdd64f1628eb794e7634b74a'
SEED = 483011


def git_source(revision, path):
    return subprocess.check_output(['git', 'show', f'{revision}:{path}'], cwd=ROOT)


def percent(values, q):
    values = sorted(values)
    index = (len(values) - 1) * q
    low = int(index); high = min(low + 1, len(values) - 1)
    return values[low] + (values[high] - values[low]) * (index - low)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True, help='new output directory')
    ap.add_argument('--rounds', type=int, default=6)
    ap.add_argument('--iterations', type=int, default=256)
    args = ap.parse_args()
    if args.rounds < 6 or args.rounds % 6 or args.iterations < 1:
        raise SystemExit('rounds must be a positive multiple of six; iterations must be positive')
    args.output.mkdir(parents=True, exist_ok=False)
    compiler = shlex.split(os.environ.get('CXX', 'c++'))
    flags = ['-std=c++17', '-O3', '-ffp-contract=off']
    if platform.machine() in ('x86_64', 'AMD64'):
        flags += ['-march=haswell']
    source_hashes = {}
    with tempfile.TemporaryDirectory(prefix='anamorph-chorus-bench-') as td:
        temp = Path(td)
        binaries = {}
        for label, revision in [('REF8', REF8), ('APPROVED', APPROVED), ('OPTIMIZED', None)]:
            folder = temp / label; folder.mkdir()
            if revision:
                src = git_source(revision, 'src/dsp/ChorusEngine.cpp')
                hdr = git_source(revision, 'src/dsp/ChorusEngine.h')
            else:
                src = (ROOT / 'src/dsp/ChorusEngine.cpp').read_bytes()
                hdr = (ROOT / 'src/dsp/ChorusEngine.h').read_bytes()
            source_hashes[label] = {'source': hashlib.sha256(src).hexdigest(), 'header': hashlib.sha256(hdr).hexdigest()}
            (folder / 'ChorusEngine.cpp').write_bytes(src)
            (folder / 'ChorusEngine.h').write_bytes(hdr)
            binary = folder / 'bench'
            cmd = compiler + flags + (['-DCHORUS_REF8'] if label == 'REF8' else [])
            cmd += ['-I', str(folder), str(ROOT / 'tests/chorus_parked_benchmark.cpp'), str(folder / 'ChorusEngine.cpp'), '-o', str(binary)]
            subprocess.run(cmd, check=True)
            binaries[label] = binary

        raw = args.output / 'timing.csv'
        orders = list(itertools.permutations(('REF8', 'APPROVED', 'OPTIMIZED')))
        with raw.open('w') as f:
            f.write('round,candidate,sample_rate,factor,block,instances,amount,iteration,elapsed_ns\n')
            f.flush()  # Child processes share this file descriptor and its offset.
            for round_number in range(args.rounds):
                for label in orders[round_number % len(orders)]:
                    subprocess.run([str(binaries[label]), str(round_number), str(args.iterations), str(SEED), label], stdout=f, check=True)
                    f.flush()
                print(f'completed counterbalanced round {round_number + 1}/{args.rounds}', flush=True)

    groups = {}
    with raw.open(newline='') as f:
        for row in csv.DictReader(f):
            key = tuple(row[k] for k in ('candidate', 'sample_rate', 'factor', 'block', 'instances', 'amount'))
            groups.setdefault(key, []).append(int(row['elapsed_ns']))
    summary = args.output / 'summary.csv'
    with summary.open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['candidate', 'sample_rate', 'factor', 'block', 'instances', 'amount', 'samples',
                         'median_ns', 'p95_ns', 'p99_ns', 'max_ns'])
        for key, values in sorted(groups.items()):
            writer.writerow([*key, len(values), statistics.median(values), percent(values, .95),
                             percent(values, .99), max(values)])
    with raw.open('rb') as source, (args.output / 'timing.csv.gz').open('wb') as target:
        with gzip.GzipFile(filename='', mode='wb', fileobj=target, mtime=0) as dest:
            shutil.copyfileobj(source, dest)
    raw.unlink()
    try:
        cpu = subprocess.run(['lscpu'], capture_output=True, text=True, check=False).stdout
    except OSError:
        cpu = 'unavailable (could not start lscpu)'
    metadata = {
        'scope': 'Serial compiled ChorusEngine leaf calls on a shared machine; excludes plugin wrapper, host, oversampling filters and audio scheduling. Not a real-time callback or DAW deadline proof.',
        'reference_sources': {'REF8': REF8, 'APPROVED': APPROVED, 'OPTIMIZED': 'working-tree source hash below'},
        'source_sha256': source_hashes,
        'compiler': subprocess.check_output(compiler + ['--version'], text=True).splitlines()[0],
        'flags': flags, 'platform': platform.platform(), 'cpu': cpu,
        'recorded_utc': datetime.now(timezone.utc).isoformat(),
        'cpu_affinity': sorted(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else None,
        'load_average_at_end': os.getloadavg() if hasattr(os, 'getloadavg') else None,
        'git_head_at_measurement': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'rounds': args.rounds, 'iterations_per_case_per_round': args.iterations,
        'orders': [list(x) for x in orders], 'case_shuffle_seed': SEED,
        'sample_rates_and_factors': [[48000, 1], [192000, 8]],
        'block_sizes': [64, 128], 'instance_counts': [1, 2, 4, 8], 'amount_percent': [0, 50, 100],
    }
    (args.output / 'metadata.json').write_text(json.dumps(metadata, indent=2) + '\n')
    print(f'results: {args.output}', flush=True)


if __name__ == '__main__':
    main()
