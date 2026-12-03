#!/usr/bin/env python3
"""Package only the offline research record and its non-proprietary evidence."""
import argparse
import hashlib
import zipfile
from pathlib import Path


def main():
    ap=argparse.ArgumentParser();ap.add_argument('archive',type=Path);args=ap.parse_args()
    root=Path(__file__).resolve().parent
    top=root.parent.parent
    archive=args.archive.resolve()
    manifest=root/'SHA256SUMS.txt'
    report=top/'worklogs'/'LOGIC_CHORUS_SYSTEM_IDENTIFICATION.md'
    if archive in (manifest.resolve(),report.resolve()):
        ap.error('archive destination would overwrite a required input')
    files=sorted(p for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts
                 and p.name!='SHA256SUMS.txt' and p.resolve()!=archive)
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
