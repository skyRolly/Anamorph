#!/usr/bin/env python3
"""Record only artifacts from exact candidate runs that have completed green."""
import json,subprocess
from pathlib import Path
repo='skyRolly/Anamorph'
candidates={
 'SHORT4':('46985078189','d35582a892f478d7558d71de07d3fb775b444492'),
 'SIDE8-200':('46985078606','076c4a248ded0cf37ea6987cf89a67454f02860b'),
 'SIDE4-200':('46985542015','70571bd44aff6103c55c28d223cddb0eb7692ce9')}
rows=[]
for candidate,(run,commit) in candidates.items():
 meta=json.loads(subprocess.check_output(['gh','run','view',run,'--repo',repo,'--json','status,conclusion,headSha,number'],text=True))
 if meta['status']!='completed' or meta['conclusion']!='success':
  print(candidate,'not collected:',meta['status'],meta['conclusion']);continue
 if meta['headSha']!=commit:raise RuntimeError((candidate,'head mismatch',meta['headSha']))
 response=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/actions/runs/{run}/artifacts'],text=True))
 for a in response['artifacts']:
  if not a['name'].startswith('EXPERIMENTAL-NONSHIPPING-UNVALIDATED-') or a['expired']:continue
  rows.append(dict(candidate=candidate,source_commit=commit,run=run,build_number=meta['number'],name=a['name'],artifact_id=a['id'],
                   archive_digest=a['digest'],size_bytes=a['size_in_bytes'],
                   url=f'https://github.com/{repo}/actions/runs/{run}/artifacts/{a["id"]}'))
 print(candidate,'collected',sum(x['candidate']==candidate for x in rows),'artifacts')
out=Path(__file__).with_name('ci-artifacts.json');out.write_text(json.dumps(rows,indent=2)+'\n')
