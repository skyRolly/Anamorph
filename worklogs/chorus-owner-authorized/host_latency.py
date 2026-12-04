#!/usr/bin/env python3
"""Nonshipping VST3 host latency comparison, including selected OS states.

Pedalboard 0.9.22 serializes a JUCE VST3 state wrapper. Only the existing
one-digit int_oversample attribute is edited; both JUCE binary/XML length words
and all other bytes remain unchanged. No production or persisted user state is
read or modified. This is a comparison, not a proof of every host transition.
"""
import csv
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import pedalboard

TABLE = '.ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+'
ROOT = Path('/workspace/scratch/anamorph-chorus-owner-build/builds')
OUT = Path(__file__).resolve().parent / 'host-latency.csv'

def decode(s):
    count, text = s.split('.', 1)
    out = bytearray(int(count))
    for i, char in enumerate(text):
        value = TABLE.index(char)
        index, shift = divmod(i * 6, 8)
        if index < len(out): out[index] |= (value << shift) & 255
        if index + 1 < len(out) and shift > 2: out[index + 1] |= value >> (8 - shift)
    return bytes(out)

def encode(data):
    chars = []
    for bit in range(0, len(data) * 8, 6):
        index, shift = divmod(bit, 8)
        value = data[index] >> shift
        if shift > 2 and index + 1 < len(data): value |= data[index + 1] << (8 - shift)
        chars.append(TABLE[value & 63])
    return str(len(data)) + '.' + ''.join(chars)

def with_os(state, combo):
    root = ET.fromstring(state[8:].rstrip(b'\x00'))
    text = root.find('IComponent').text
    inner = decode(text)
    assert encode(inner) == text
    assert inner.count(b'int_oversample="1"') == 1
    changed = inner.replace(b'int_oversample="1"', f'int_oversample="{combo}"'.encode(), 1)
    newer = encode(changed)
    assert len(newer) == len(text) and len(changed) == len(inner)
    result = state.replace(text.encode(), newer.encode(), 1)
    assert len(result) == len(state)
    return result

rows = []
for rate in (44100, 48000, 96000, 192000):
    for combo in (1, 2, 3, 4):
        for candidate in ('ref8', 'short4', 'side8', 'side4'):
            p = pedalboard.load_plugin(str(ROOT / candidate / 'Anamorph.vst3'))
            p.widen_algorithm = 'Chorus'
            p.parameters['amount'].raw_value = .5
            p.parameters['multiband_enable'].raw_value = 0.
            p.raw_state = with_os(p.raw_state, combo)
            # An immediate state-set/prepare produced inconsistent host latency
            # reports; wait before preparing. This is an empirical harness
            # control, not proof of the underlying cause.
            time.sleep(0.5)
            state = p.raw_state
            inner = decode(ET.fromstring(state[8:].rstrip(b'\0')).find('IComponent').text)
            match = re.search(rb'<ANAMORPH_INTERNAL[^>]*int_oversample="([0-9]+)"', inner)
            assert match and int(match.group(1)) == combo, (candidate, rate, combo)
            n = np.arange(8192, dtype=np.float64)
            x = np.tile((.1 * np.sin(2 * np.pi * 300 * n / rate)).astype(np.float32), (2, 1))
            y = p.process(x, sample_rate=rate, buffer_size=128, reset=True)
            assert np.isfinite(y).all()
            latency = int(p.reported_latency_samples)
            assert (latency == 0) == (combo == 1), (candidate, rate, combo, latency)
            rows.append(dict(candidate=candidate, sample_rate=rate, os_combo=combo,
                             reported_latency_samples=latency))
        vals = [r['reported_latency_samples'] for r in rows[-4:]]
        assert len(set(vals)) == 1, (rate, combo, vals)
with OUT.open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader(); w.writerows(rows)
print('all candidates agree across', len(rows), 'hosted rate/OS cases')
for row in rows:
    if row['candidate'] == 'ref8': print(row)
