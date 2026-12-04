#!/usr/bin/env python3
"""Package only the offline research record and its non-proprietary evidence."""
import argparse
import hashlib
import zipfile
from pathlib import Path


def is_previous_bundle(path):
    # A ZIP may itself be an input; recognize only this packager's output.
    try:
        with zipfile.ZipFile(path) as z:
            return {'worklogs/chorus-reference-v0/package_research.py',
                    'worklogs/chorus-reference-v0/SHA256SUMS.txt',
                    'worklogs/CHORUS_REFERENCE_SYSTEM_IDENTIFICATION.md'} <= set(z.namelist())
    except (OSError, zipfile.BadZipFile):
        return False


def main():
    ap=argparse.ArgumentParser();ap.add_argument('archive',type=Path);args=ap.parse_args()
    root=Path(__file__).resolve().parent
    top=root.parent.parent
    archive=args.archive.resolve()
    manifest=root/'SHA256SUMS.txt'
    report=top/'worklogs'/'CHORUS_REFERENCE_SYSTEM_IDENTIFICATION.md'
    def is_destination(path):
        return path.resolve() == archive or (archive.exists() and path.exists() and path.samefile(archive))

    if any(is_destination(p) for p in (manifest, report)):
        ap.error('archive destination would overwrite a required input')
    files=sorted(p for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts
                 and p.name!='SHA256SUMS.txt')
    if any(is_destination(p) for p in files) and not is_previous_bundle(archive):
        ap.error('archive destination would overwrite a research source file')
    if not report.is_file():
        ap.error('missing required report: ' + str(report))
    files=[p for p in files if not is_destination(p)]
    with (root/'SHA256SUMS.txt').open('w') as f:
        for p in files:
            f.write(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(root))+'\n')
    files.extend((manifest,report))
    args.archive.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(files):z.write(p,p.relative_to(top))
    with zipfile.ZipFile(args.archive) as z:
        if z.testzip() is not None:raise ValueError('archive failed integrity check')
    print('files',len(files),'sha256',hashlib.sha256(args.archive.read_bytes()).hexdigest())


if __name__=='__main__':main()
