#!/usr/bin/env python3
"""Decode the owner's 12 phase-only blind answers without resolving ties."""
from pathlib import Path
from collections import Counter
import csv,hashlib,json
R=Path(__file__).resolve().parent
keypath=R.parent/'chorus-phase-ii/phase-plugin-blind-key.csv'
keybytes=keypath.read_bytes()
assert hashlib.sha256(keybytes).hexdigest()=='6b3bb139552eca96f35b8f05a8b6081b7ec9c5388846e4ff66ce6addf5ebbd2e'
key={r['file']:r for r in csv.DictReader(keybytes.decode().splitlines())}
answers={1:('B',False),2:('B',False),3:('A',False),4:('B',True),5:('A',False),6:('A',False),7:('B',False),8:('A',False),9:('A',True),10:('B',False),11:('A',False),12:('A',False)}
rows=[]
for trial,(answer,ambiguous) in answers.items():
 a=key[f'trial-{trial:02}/A.wav'];b=key[f'trial-{trial:02}/B.wav'];assert a['source']==b['source']
 alt=next(r['variant'] for r in (a,b) if r['variant']!='control-90');pick=key[f'trial-{trial:02}/{answer}.wav']['variant']
 rows.append(dict(trial=trial,source=a['source'],comparison=f'{alt} vs 90',answer=answer+(' or equal' if ambiguous else ''),preferred=pick+(' or equal' if ambiguous else ''),ambiguous=ambiguous))
with (R/'owner-phase-blind-decoded.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
summary={alt:dict(Counter(r['preferred'] for r in rows if r['comparison']==f'{alt} vs 90')) for alt in ('phase-45','phase-180')}
assert summary=={'phase-45':{'control-90':3,'phase-45':2,'control-90 or equal':1},'phase-180':{'phase-180':3,'control-90 or equal':1,'control-90':2}}
(R/'owner-phase-blind-summary.json').write_text(json.dumps(dict(key_sha256=hashlib.sha256(keybytes).hexdigest(),summary=summary,disclaimer='One listener; no 45 versus 180 direct trials; ambiguous answers are not wins.'),indent=2)+'\n')
print(json.dumps(summary,indent=2))
