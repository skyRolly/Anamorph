#!/usr/bin/env python3
"""Verify and label a *passed* nonshipping macOS CI archive.

This is packaging, not a validation gate. Invoke only after the exact candidate
run passes every required pre-install job, and supply GitHub's archive digest.
The original CI ZIP is nested unchanged; no plugin bundle is modified.
"""
import argparse, hashlib, io, json, plistlib, subprocess, zipfile
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--candidate',required=True)
p.add_argument('--commit',required=True)
p.add_argument('--run',required=True,type=int)
p.add_argument('--pr',required=True)
p.add_argument('--archive',required=True,type=Path)
p.add_argument('--digest',required=True)
p.add_argument('--reference',required=True,type=Path)
p.add_argument('--output',required=True,type=Path)
a=p.parse_args()
run=json.loads(subprocess.check_output(['gh','run','view',str(a.run),'--repo','skyRolly/Anamorph',
                                        '--json','status,conclusion,headSha,number,jobs'],text=True))
if run['status']!='completed' or run['conclusion']!='success': raise RuntimeError(('CI incomplete or failed',run))
if run['headSha']!=a.commit: raise RuntimeError(('CI head mismatch',run['headSha'],a.commit))
required=('linux','windows','macos','macos-intel','sanitizers','realtime','tsan','linux-lto-tests','fuzz','macos-crossslice')
jobs={job['name']:job for job in run['jobs']}
for name in required:
 if name not in jobs or jobs[name].get('conclusion')!='success': raise RuntimeError(('required CI job failed or absent',name))
 bad=[step for step in jobs[name]['steps'] if step.get('conclusion') in ('failure','cancelled','timed_out')]
 if bad: raise RuntimeError(('required CI job contains a failed or cancelled step',name,bad))
for name in ('macos','macos-intel'):
 steps=[step for step in jobs[name]['steps'] if 'pluginval ' in step['name'] and ('VST3' in step['name'] or 'AU' in step['name'])]
 if len(steps)!=4 or any(step['conclusion']!='success' for step in steps):
  raise RuntimeError(('macOS format validation incomplete',name,steps))
pr=json.loads(subprocess.check_output(['gh','pr','view',a.pr,'--repo','skyRolly/Anamorph',
                                       '--json','headRefOid,isDraft,autoMergeRequest,statusCheckRollup'],text=True))
if pr['headRefOid']!=a.commit or not pr['isDraft'] or pr['autoMergeRequest'] is not None:
 raise RuntimeError(('PR head, draft, or auto-merge state is wrong',pr['headRefOid']))
for check in pr['statusCheckRollup']:
 if check.get('__typename')=='CheckRun':
  if check.get('status')!='COMPLETED' or check.get('conclusion') not in ('SUCCESS','SKIPPED'):
   raise RuntimeError(('PR check not passing',check))
 elif check.get('__typename')=='StatusContext':
  if check.get('state')!='SUCCESS': raise RuntimeError(('PR status not passing',check))
 else: raise RuntimeError(('unknown PR status type',check))

def sha(b): return hashlib.sha256(b).hexdigest()
def inspect(path):
 with zipfile.ZipFile(path) as z:
  result={}
  for kind in ('component','vst3'):
   prefix=f'Anamorph.{kind}/Contents/'
   binary=[n for n in z.namelist() if n.endswith(prefix+'MacOS/Anamorph')]
   plists=[n for n in z.namelist() if n.endswith(prefix+'Info.plist')]
   if len(binary)!=1 or len(plists)!=1: raise RuntimeError(('ambiguous bundles',kind,binary,plists))
   info=plistlib.loads(z.read(plists[0]))
   identity={key:info.get(key) for key in ('CFBundleIdentifier','CFBundleExecutable','CFBundlePackageType','CFBundleVersion','AudioComponents')}
   result[kind]=dict(binary_sha256=sha(z.read(binary[0])),identity=identity)
  module=[n for n in z.namelist() if n.endswith('Anamorph.vst3/Contents/Resources/moduleinfo.json')]
  if len(module)!=1: raise RuntimeError(('ambiguous VST3 moduleinfo',module))
  result['vst3_moduleinfo_sha256']=sha(z.read(module[0]))
  result['warning_present']=any(n.endswith('EXPERIMENTAL-NONSHIPPING.txt') for n in z.namelist())
  return result

archive_bytes=a.archive.read_bytes()
archive_digest=sha(archive_bytes)
if archive_digest!=a.digest.removeprefix('sha256:'): raise RuntimeError(('archive digest mismatch',archive_digest,a.digest))
artifact_pages=json.loads(subprocess.check_output(
 ['gh','api','--paginate','--slurp',
  f'repos/skyRolly/Anamorph/actions/runs/{a.run}/artifacts?per_page=100'],text=True))
if not any(artifact.get('digest')==f'sha256:{archive_digest}'
           for page in artifact_pages for artifact in page['artifacts']):
 raise RuntimeError(f'Archive digest is not listed for CI run {a.run}')
ref,actual=inspect(a.reference),inspect(io.BytesIO(archive_bytes))
for kind in ('component','vst3'):
 if ref[kind]['identity']!=actual[kind]['identity']: raise RuntimeError(('plugin identity changed',kind))
if ref['vst3_moduleinfo_sha256']!=actual['vst3_moduleinfo_sha256']:
 raise RuntimeError('VST3 module metadata changed')
if not actual['warning_present']: raise RuntimeError('candidate CI archive lacks its nonshipping warning')
text=f'''ANAMORPH CHORUS {a.candidate} — EXPERIMENTAL, UNSUPPORTED, NONSHIPPING

This is a research artifact, not a production release or compatibility promise.
The enclosed original CI ZIP has not been modified. Its plugin identity is the
same as other Anamorph builds. Do not install multiple candidates at once.
Source commit: {a.commit}
CI run: https://github.com/skyRolly/Anamorph/actions/runs/{a.run}
CI build number: {run['number']}
Original CI ZIP SHA-256: {archive_digest}
AU executable SHA-256: {actual['component']['binary_sha256']}
VST3 executable SHA-256: {actual['vst3']['binary_sha256']}

Follow INSTALLATION-AND-RESTORATION.txt. Use disposable project copies and
verify the original bundle backup and restored binary hash. This artifact is
for owner research listening only. No production or Level 5 acceptance follows.
'''
a.output.parent.mkdir(parents=True,exist_ok=True)
if a.output.exists(): raise RuntimeError(('refusing to overwrite existing package',str(a.output)))
with zipfile.ZipFile(a.output,'x',zipfile.ZIP_STORED) as z:
 z.writestr('READ-ME-EXPERIMENTAL-NONSHIPPING.txt',text)
 z.write(Path(__file__).with_name('INSTALLATION-AND-RESTORATION.txt'),'INSTALLATION-AND-RESTORATION.txt')
 z.writestr('ORIGINAL-CI-ARTIFACT.zip',archive_bytes)
summary=dict(candidate=a.candidate,commit=a.commit,run=a.run,build_number=run['number'],ci_archive_sha256=archive_digest,
             wrapper_sha256=sha(a.output.read_bytes()),au_sha256=actual['component']['binary_sha256'],
             vst3_sha256=actual['vst3']['binary_sha256'],vst3_moduleinfo_sha256=actual['vst3_moduleinfo_sha256'],
             bundle_identity=actual['component']['identity'])
print(json.dumps(summary,indent=2))
