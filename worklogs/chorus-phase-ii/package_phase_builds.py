#!/usr/bin/env python3
"""Package local nonshipping VST3 controls with explicit source/build provenance."""
from pathlib import Path
import gzip,hashlib,json,os,zipfile
R=Path(__file__).resolve().parent;LAB=Path(os.environ.get('ANAMORPH_PHASE2_PHASE_LAB','/workspace/scratch/anamorph-chorus-phase2-build'));BUILD=LAB/'builds';root=R/'phase-plugin-builds';root.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
metadata=dict(kind='Experimental nonshipping Linux VST3 phase-only controls',source_reference='4f1b15cd683561e8a76e58191abe8a46c080441e',control_build_source=os.environ.get('ANAMORPH_PHASE2_CONTROL_SOURCE','17ca090ef84e8a8fa7631fd4c306fd1d9d2441b9 (source and CMake match final 8 ms head)'),juce='654bdbc7a9db0dae90849b44abe91f339e9f0768',compiler='Ubuntu clang 22.1.8',image='rolly-linux-dev:ubuntu24.04-clang22, sha256:a160ef99fd80eb50a0ea0ac01ae54f92abf3b83ea98d040da610b366acb36932',configuration='Release, ISA baseline, JUCE pinned; 48k/OS-off hosted control tests only',variants={})
for v in ('control-90','phase-45','phase-180'):
 src=BUILD/v/'ChorusEngine.cpp';binary=BUILD/v/'Anamorph.vst3/Contents/x86_64-linux/Anamorph.so'
 metadata['variants'][v]=dict(source_sha256=sha(src),binary_sha256=sha(binary))
for name in ('configure.log','build-180.log','build-45.log'):
 with (LAB/name).open('rb') as f,gzip.GzipFile(filename=str(R/(name+'.gz')),mode='wb',mtime=0) as g:g.write(f.read())
(R/'phase-plugin-build-provenance.json').write_text(json.dumps(metadata,indent=2)+'\n')
(root/'README.txt').write_text('''NONSHIPPING LINUX VST3 RESEARCH BUILDS\n\ncontrol-90 is the original 8 ms candidate (90 degree LFO). phase-45 and phase-180 alter only conventional Chorus's right-channel delay trajectory. These builds retain exactly the same internal plugin identity and cannot safely be installed side by side. They are NOT production releases, and have not passed the full platform, sanitizer, pluginval, compatibility, or human Architecture Review gates. Do not resave important sessions with them.\n\nTo audition on a compatible Linux x86-64 host, close the DAW; copy ONE complete Anamorph.vst3 at a time to an isolated plugin scan directory, verify the checksum recorded in phase-plugin-build-provenance.json, and use disposable project copies. Remove it before testing another candidate. Restore the prior plugin after listening. Haswell/AVX2 or newer is required. These are not macOS AU or VST3 builds; use the supplied rendered WAVs on other platforms.\n\nThe 180-degree scratch source retains the baseline inline comment saying 90 degrees. The executed expression and retained patch show the actual 180-degree trajectory; this is a documentation inconsistency confined to the nonshipping source snapshot. Dimensional still uses the original quadrature.\n''')
archive=R/'Anamorph-Chorus-Phase-Controls-Linux-Experimental.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 z.write(root/'README.txt','README.txt');z.write(R/'phase-plugin-build-provenance.json','phase-plugin-build-provenance.json')
 for v in metadata['variants']:
  for f in sorted((BUILD/v).rglob('*')):
   if f.is_file():z.write(f,str(Path(v)/f.relative_to(BUILD/v)))
 for path in ('NOTICE','THIRD_PARTY_LICENSES.md'):
  p=R.parent.parent/path
  if p.exists():z.write(p,path)
 for name in ('phase45-source.patch','phase180-source.patch'):z.write(R/name,name)
print('archive',archive,'sha256',sha(archive))
