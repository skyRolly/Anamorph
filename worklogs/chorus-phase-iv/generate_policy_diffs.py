#!/usr/bin/env python3
"""Generate review-only unified diffs in evidence dir; never edits policy files."""
from pathlib import Path
import difflib,hashlib,json,re

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
proposal=(HERE/'PROPOSED_POLICY_TEXT.md').read_text()
blocks=re.findall(r'```(?:text|markdown)\n(.*?)\n```',proposal,re.S)
assert len(blocks)==7, len(blocks)
old,new,compat_research,gate,agent,adr_note,dsp_note=blocks

def load(rel):return (ROOT/rel).read_text()
def replace_once(text,old,new):
    assert text.count(old)==1,repr(old[:100]);return text.replace(old,new,1)
def diff(rel,a,b):
    return ''.join(difflib.unified_diff(a.splitlines(keepends=True),b.splitlines(keepends=True),
                                        fromfile='a/'+rel,tofile='b/'+rel))
compat_path='docs/policies/COMPATIBILITY_POLICY.md';cp=load(compat_path)
newcp=replace_once(cp,old,new)
newcp=replace_once(newcp,'## The only exception\n',compat_research+'\n\n## The only exception\n')
gate_path='docs/policies/ARCHITECTURE_REVIEW_GATE.md';gp=load(gate_path)
newgp=replace_once(gp,'## Relationship to the AI Agent\n',gate+'\n\n## Relationship to the AI Agent\n')
agent_path='docs/policies/AI_AGENT_POLICY.md';ap=load(agent_path)
newap=replace_once(ap,'## Inherited operational constraints (from `AGENTS.md`)\n',agent+'\n\n## Inherited operational constraints (from `AGENTS.md`)\n')
dsp_path='docs/policies/DSP_POLICY.md';dp=load(dsp_path)
newdp=replace_once(dp,'\n6. **Mono compatibility by construction.**','\n'+dsp_note+'\n\n6. **Mono compatibility by construction.**')
adr_path='docs/architecture/design-decisions/ADR-0003-oversampling-strategy.md';adr=load(adr_path)
newadr=adr.rstrip()+'\n\n'+adr_note+'\n'
mandatory=diff(compat_path,cp,newcp)+diff(gate_path,gp,newgp)+diff(agent_path,ap,newap)
optional=diff(adr_path,adr,newadr)+diff(dsp_path,dp,newdp)
assert all(v in newcp for v in ('migration plan','Release Compatibility Checklist','clears the **Architecture Review Gate**'))
assert 'Detecting any gated change is an **AI Agent Hard Stop**' in newgp
assert 'does **not** clear a Hard Stop' in newap
(HERE/'proposed-governance-review.patch').write_text(mandatory)
(HERE/'proposed-optional-adr0003-review.patch').write_text(optional)
files=(compat_path,gate_path,agent_path,dsp_path,adr_path)
hashes={rel:hashlib.sha256((ROOT/rel).read_bytes()).hexdigest() for rel in files}
(HERE/'policy-diff-provenance.json').write_text(json.dumps(dict(
    current_files_sha256=hashes,scope='Review-only patch generation; no live policy or Accepted ADR was modified.',
    optional='ADR-0003/DSP Policy patch is relevant only if a reviewer finds and approves a bounded nonshipping deviation.'),indent=2)+'\n')
print('Generated proposed governance and optional ADR-0003 review diffs; source policies untouched.')
