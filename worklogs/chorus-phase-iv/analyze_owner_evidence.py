#!/usr/bin/env python3
"""Independently decode Phase III key and measure the diagnostic original WAVs."""
from pathlib import Path
from io import BytesIO
import csv
import hashlib
import json
import zipfile
import numpy as np
from scipy.io import wavfile

HERE = Path(__file__).resolve().parent
PHASE3 = HERE.parent / 'chorus-phase-iii'
KEY_HASH = '61de3d8d9577cc7e2e6ba3d2c808a9f9dbbfb36c9ccda0107c12be3291c0a626'
ZIP_HASH = 'bf0b0174960c9b137c42124eb2adfadbce9f3e358335aa9a7d0297b9f063caec'
RESPONSES = ['A', 'B', 'B', 'Both', 'Both or A', 'Both', 'A', 'Both or B',
             'Both or A', 'Both', 'Both or A', 'Both or A']

def digest(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def main():
    key, archive = PHASE3 / 'review-blind-key.csv', PHASE3 / 'PhaseIII-Full-Amount-Bass-Diagnostic.zip'
    assert digest(key) == KEY_HASH and digest(archive) == ZIP_HASH
    with key.open(newline='') as f:
        items = list(csv.DictReader(f))
    decoded = []
    for trial, response in enumerate(RESPONSES, 1):
        rows = [r for r in items if r['file'].startswith(f'trial-{trial:02}/')]
        assert len(rows) == 2
        letters = {r['file'].rsplit('/', 1)[-1][0]: r['variant'] for r in rows}
        assert set(letters) == {'A', 'B'}
        choice = 'equivalent' if response == 'Both' else letters[response[-1]] + (' or equivalent' if response.startswith('Both') else '')
        decoded.append(dict(trial=trial, source=rows[0]['source'], comparison=rows[0]['comparison'],
                            response=response, preferred=choice, ambiguous=response.startswith('Both')))
    with (HERE / 'owner-listening-decoded.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=decoded[0]); w.writeheader(); w.writerows(decoded)
    with zipfile.ZipFile(archive) as z:
        sr, x = wavfile.read(BytesIO(z.read('original/unmodified-host8-fullwet.wav')))
        sr2, y = wavfile.read(BytesIO(z.read('original/host8-wet-plus-offline-hp100.wav')))
    assert sr == sr2 == 48000 and x.shape == y.shape == (5 * sr, 2)
    x, y = x.astype(np.float64), y.astype(np.float64)
    values = []
    for i, hz in enumerate((30, 60, 100, 150, 200)):
        a, b = (v[int((i+.2)*sr):int((i+.9)*sr)] for v in (x, y))
        rms = lambda v: float(np.sqrt(np.mean(np.square(v))))
        db = lambda v, u: float(20 * np.log10(rms(v) / rms(u)))
        values.append(dict(frequency_hz=hz, start_seconds=i+.2, end_seconds=i+.9,
                           stereo_rms_difference_db=db(b, a),
                           mono_rms_difference_db=db(b.mean(axis=1), a.mean(axis=1))))
    with (HERE / 'diagnostic-note-windows.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=values[0]); w.writeheader(); w.writerows(values)
    (HERE / 'owner-evidence-provenance.json').write_text(json.dumps(dict(
        key_sha256=KEY_HASH, diagnostic_zip_sha256=ZIP_HASH, sample_rate=sr,
        source='original-level WAVs; hybrid actual full-wet 8 ms VST3 plus external filter',
        window='0.2–0.9 seconds within each note, end exclusive',
        note='one listener; ambiguous responses not converted to wins; not Level 5'), indent=2)+'\n')
    print('Decoded', len(decoded), 'owner responses and', len(values), 'diagnostic windows.')
    for r in values:
        print(r['frequency_hz'], round(r['stereo_rms_difference_db'], 3), round(r['mono_rms_difference_db'], 3))

if __name__ == '__main__':
    main()
