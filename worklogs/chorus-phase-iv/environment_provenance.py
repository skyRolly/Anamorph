#!/usr/bin/env python3
"""Record local research environment and immutable reference fingerprints."""
from pathlib import Path
import hashlib,json,platform,subprocess,sys
import matplotlib,numpy,scipy

R=Path(__file__).resolve().parent;repo=R.parent.parent
builds=Path('/workspace/scratch/anamorph-chorus-candidates/builds')
def sha(path):
    if not path.is_file():return None
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def git(*args):return subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
modules={}
for name,sub in [('14ms','14ms'),('9ms','final-head-9ms'),('8ms','final-head-8ms')]:
    p=builds/sub/'Anamorph.vst3/Contents/x86_64-linux/Anamorph.so'
    modules[name]={'path':str(p),'sha256':sha(p)}
p3=R.parent/'chorus-phase-iii'
data=dict(scope='Offline research; no new plugin built. Existing modules are prior Phase III controls.',
          branch=git('branch','--show-current'),head=git('rev-parse','HEAD'),
          original_production_commit='07169286357dee133e6e313cc4af9278047341fd',
          candidate_commits={'8ms':'4f1b15cd683561e8a76e58191abe8a46c080441e','9ms':'7a7780110d6277b1aee24b7105ce6a81ca4d215b'},
          platform=platform.platform(),python=platform.python_version(),numpy=numpy.__version__,scipy=scipy.__version__,matplotlib=matplotlib.__version__,
          prior_vst3_modules=modules,phase3_key_sha256=sha(p3/'review-blind-key.csv'),
          phase3_diagnostic_zip_sha256=sha(p3/'PhaseIII-Full-Amount-Bass-Diagnostic.zip'))
(R/'environment-provenance.json').write_text(json.dumps(data,indent=2)+'\n')
print('Recorded research environment and existing reference module hashes.')
