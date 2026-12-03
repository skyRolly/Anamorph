#!/usr/bin/env python3
"""Measure whole-plugin Amount-zero behavior; run each bundle in a fresh process."""
import argparse
import hashlib
from pathlib import Path
import sys
import json
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'chorus-lrv2-g50'))
from hosted_validation import plugin


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('bundle', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    p = plugin(args.bundle, .5, .5, 0.)
    fs, block = 48000, 128
    silence = np.zeros((2, fs), dtype=np.float32)
    p.process(silence, sample_rate=fs, buffer_size=block, reset=True)
    source = np.random.default_rng(527).uniform(-.5, .5, (2, fs)).astype(np.float32)
    result = p.process(source, sample_rate=fs, buffer_size=block, reset=False)
    np.savez(args.output, source=source, result=result)
    so = args.bundle / 'Contents' / 'x86_64-linux' / 'Anamorph.so'
    err = result - source
    print(json.dumps({'sample_rate': fs, 'block': block, 'latency': p.reported_latency_samples,
        'binary_sha256': hashlib.sha256(so.read_bytes()).hexdigest(),
        'different_samples': int(np.count_nonzero(err)), 'max_absolute_difference': float(np.max(np.abs(err)))}, indent=2))


if __name__ == '__main__':
    main()
