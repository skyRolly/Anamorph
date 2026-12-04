#!/usr/bin/env python3
"""Create the portable, nonshipping evidence bundle (Rec_D kept separately)."""
import argparse
import hashlib
import zipfile
from pathlib import Path


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def is_previous_bundle(path):
    # A ZIP alone is not enough: the evidence also includes ZIP inputs and captures.
    try:
        with zipfile.ZipFile(path) as z:
            return {'worklogs/chorus-reference-v2/package_research.py',
                    'worklogs/chorus-reference-v2/SHA256SUMS.txt',
                    'Chorus-Reference-Measurement-Inputs.zip'} <= set(z.namelist())
    except zipfile.BadZipFile:
        return False


def main():
    ap=argparse.ArgumentParser();ap.add_argument('archive',type=Path)
    ap.add_argument('--inputs-zip',required=True,type=Path);a=ap.parse_args()
    here=Path(__file__).resolve().parent;repo=here.parent.parent;v0=here.parent/'chorus-reference-v0'
    archive=a.archive.resolve();inputs_zip=a.inputs_zip.resolve()
    archive_exists=archive.exists()

    def is_destination(path):
        return path.resolve()==archive or (archive_exists and path.exists() and path.samefile(archive))

    if is_destination(inputs_zip):
        ap.error('archive destination must differ from --inputs-zip')
    current=sorted(p for p in here.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    previous=[p for p in v0.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    manifest=here/'SHA256SUMS.txt'
    files=[manifest]
    files += [repo/'worklogs'/'CHORUS_REFERENCE_SYSTEM_IDENTIFICATION.md',
              repo/'worklogs'/'CHORUS_REFERENCE_V1_V2_INVESTIGATION.md']
    files += [repo/'docs'/'architecture'/'design-decisions'/x for x in
              ('ADR-0003-oversampling-strategy.md','ADR-0077-chorus-temporal-fusion-voicing.md',
               'ADR-0078-nonshipping-dsp-experiment-governance.md','ADR-0079-reference-inspired-chorus-research.md')]
    files += [repo/'docs'/'policies'/x for x in ('AI_AGENT_POLICY.md','DSP_POLICY.md','REALTIME_AUDIO_POLICY.md',
              'THREADING_POLICY.md','ARCHITECTURE_REVIEW_GATE.md','COMPATIBILITY_POLICY.md',
              'ADR_POLICY.md','TESTING_POLICY.md')]
    if any(is_destination(p) for p in files):
        ap.error('archive destination would overwrite a required bundle file')
    if any(is_destination(p) for p in current+previous) and not is_previous_bundle(archive):
        ap.error('archive destination would overwrite a research source file')
    current=[p for p in current if p.name not in ('SHA256SUMS.txt','Rec_D.zip') and not is_destination(p)]
    files+=current+[p for p in previous if not is_destination(p)]
    # The split evidence checkout may not contain the original research ADRs.
    missing=[p for p in files+[inputs_zip] if p!=manifest and not p.is_file()]
    if missing:
        ap.error('missing bundle inputs (use a checkout with the listed research ADRs): '
                 + ', '.join(str(p) for p in missing))
    manifest.write_text(''.join(f'{digest(p)}  {p.relative_to(here).as_posix()}\n' for p in current))
    archive.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(set(files)):z.write(p,p.relative_to(repo))
        z.write(inputs_zip,'Chorus-Reference-Measurement-Inputs.zip',compress_type=zipfile.ZIP_STORED)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:raise RuntimeError('ZIP integrity failed')
    print('files',len(set(files))+1,'sha256',digest(archive))


if __name__=='__main__':main()
