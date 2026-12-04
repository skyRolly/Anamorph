#!/usr/bin/env python3
"""Compare numeric observations with immutable Git blobs, independently of labels."""
import csv
import gzip
import hashlib
import io
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROVENANCE = Path(__file__).with_name('DATA_BLOB_PROVENANCE.json')
NUMBER = re.compile(r'^[+-]?(?:(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?|inf(?:inity)?|nan)$', re.I)


def numbers_in_json(value):
    if isinstance(value, dict):
        return [x for child in value.values() for x in numbers_in_json(child)]
    if isinstance(value, list):
        return [x for child in value for x in numbers_in_json(child)]
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return [repr(value)]
    return []


def numeric_csv(data):
    rows = csv.reader(io.StringIO(data.decode('utf-8'), newline=''))
    return [[(i, cell) for i, cell in enumerate(row) if NUMBER.fullmatch(cell.strip())]
            for row in rows]


def main():
    manifest = json.loads(PROVENANCE.read_text())
    failures = []
    for record in manifest['files']:
        old = subprocess.check_output(['git', 'cat-file', 'blob', record['original_git_blob']], cwd=ROOT)
        current = (ROOT / record['path']).read_bytes()
        assert hashlib.sha256(old).hexdigest() == record['original_sha256']
        kind = record['kind']
        if kind == 'archive':
            equal = old == current
        elif kind == 'json':
            equal = numbers_in_json(json.loads(old)) == numbers_in_json(json.loads(current))
        else:
            if kind == 'csv.gz':
                old, current = gzip.decompress(old), gzip.decompress(current)
            equal = numeric_csv(old) == numeric_csv(current)
        if not equal:
            failures.append(record['path'])
    if failures:
        raise SystemExit('Numeric or archive differences: ' + ', '.join(failures))
    print(f"PASS: {len(manifest['files'])} numerical datasets and source archives against retained Git blobs")


if __name__ == '__main__':
    main()
