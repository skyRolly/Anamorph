#!/usr/bin/env python3
"""Stage LRV2-G50 plugin bundles only; never stage an installer or standalone."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil

p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True)
p.add_argument('--output',type=Path,required=True);p.add_argument('--platform',choices=('linux','windows','macos'),required=True)
a=p.parse_args()
if a.output.exists(): raise SystemExit('refusing to overwrite existing research staging directory')
required=['Anamorph.vst3'] + (['Anamorph.component'] if a.platform=='macos' else [])
a.output.mkdir(parents=True)
for bundle in required:
    src=a.source / bundle
    if not src.is_dir(): raise SystemExit('missing plugin bundle: '+str(src))
    shutil.copytree(src,a.output/bundle,symlinks=True)
entries=list(a.output.rglob('*'))
for entry in entries:
    if entry.is_symlink(): raise SystemExit('symlink is not permitted in research artifact: '+str(entry))
files=sorted(p for p in entries if p.is_file())
for item in files:
    if item.suffix.lower() in ('.pkg','.exe','.msi','.zip','.dmg','.tar','.gz','.7z'):
        raise SystemExit('installer or executable found in plugin bundle: '+str(item))
(a.output/'EXPERIMENTAL-NONSHIPPING-UNSUPPORTED-DO-NOT-INSTALL.txt').write_text(
    'LRV2-G50 RESEARCH CANDIDATE: UNSUPPORTED AND NONSHIPPING.\n'
    'Do not install unless all owner-required pre-install gates have passed.\n'
    'The plugin identity is unchanged. Back up the prior plugin; use disposable\n'
    'projects and sequential isolated scanning. Restore and verify the original.\n'
    'No production compatibility, release, merge or Level 5 approval.\n'
    'Source commit: '+os.environ.get('GITHUB_SHA','local-unverified')+'\n'
    'Actions run: '+os.environ.get('GITHUB_RUN_ID','local-unverified')+'\n',encoding='utf-8')
(a.output/'INSTALL-EXPERIMENTAL.txt').write_text(
    'NONSHIPPING RESEARCH: DO NOT INSTALL UNTIL EVERY REQUIRED GATE PASSES.\n'
    'The AU and VST3 have the same identity as the production plugin. Close\n'
    'the DAW. Back up the existing bundles outside every plugin scan path and\n'
    'record SHA-256 for all their files. Verify this archive SHA256SUMS.txt.\n'
    'Use a disposable project copy. Install only one candidate per format,\n'
    'clear or rescan the host plugin cache, and confirm artifact provenance.\n'
    'On macOS, GitHub archive extraction may remove executable mode: restore\n'
    'it on each bundle Contents/MacOS/Anamorph, then verify codesign.\n'
    'After audition, quit the DAW, remove the experimental bundles, restore\n'
    'the backups, compare their file hashes to the saved original manifest,\n'
    'and rescan before opening ordinary sessions. Do not overwrite projects.\n',encoding='utf-8')
files=sorted(p for p in a.output.rglob('*') if p.is_file())
lines=[hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(a.output).as_posix() for p in files]
(a.output/'SHA256SUMS.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
