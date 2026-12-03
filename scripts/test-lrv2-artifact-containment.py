#!/usr/bin/env python3
"""Nonshipping artifact quarantine; retains the existing receipt scheduling test."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parent.parent
workflow=(root/'.github/workflows/build.yml').read_text()

def step(name):
    found=re.findall(r'^      - name: '+re.escape(name)+r'\n(.*?)(?=^      - |\Z)',workflow,re.M|re.S)
    assert len(found)==1, name
    return found[0]

guards=re.findall(r'^      - name: Quarantine research installer artifact\n(.*?)(?=^      - |\Z)',workflow,re.M|re.S)
assert len(guards)==2
assert all('id: research_installer_upload' in guard and 'if: ${{ false }}' in guard for guard in guards)
for osname in ('Windows','macOS'):
    body=step('Upload '+osname+' installer')
    assert "steps.research_installer_upload.outcome == 'success'" in body
for platform,name in [('linux','Upload Linux artifacts'),('windows','Upload Windows artifacts'),('macos','Upload macOS plugins (VST3 + AU + Standalone)')]:
    body=step(name)
    assert "steps.research_bundle.outcome == 'success'" in body
    assert f'path: dist/LRV2-G50-{platform}' in body
    assert 'LRV2-G50-EXPERIMENTAL-NONSHIPPING-UNVALIDATED' in body
with tempfile.TemporaryDirectory(prefix='lrv2-artifact-test-') as td:
    tmp=Path(td);source=tmp/'source';(source/'Anamorph.vst3/Contents').mkdir(parents=True)
    (source/'Anamorph.vst3/Contents/plugin.vst3').write_bytes(b'fixture')
    (source/'Anamorph-Installer.exe').write_bytes(b'external installer, must not be copied')
    command=[sys.executable,str(root/'scripts/package-lrv2-research.py'),'--platform','windows','--source',str(source),'--output',str(tmp/'out')]
    subprocess.run(command,check=True)
    assert (tmp/'out/EXPERIMENTAL-NONSHIPPING-UNSUPPORTED-DO-NOT-INSTALL.txt').is_file()
    assert (tmp/'out/SHA256SUMS.txt').is_file()
    assert not list((tmp/'out').rglob('*.exe'))
    (source/'Anamorph.vst3/Contents/Installer.exe').write_bytes(b'bad nested installer')
    command[-1]=str(tmp/'bad-out')
    assert subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE).returncode != 0
print('LRV2 containment: loose plugin only; nested installer mutant rejected; installer uploads quarantined')
