#!/usr/bin/env python3
"""Decode supplied owner answers without assigning ambiguous choices a win."""
import csv,collections
from pathlib import Path
R=Path(__file__).resolve().parent
answers={1:('A',False),2:('B',True),3:('A',False),4:('A',False),5:('B',False),6:('A',False),7:('A',False),8:('B',True),9:('A',True)}
key={r['file']:r for r in csv.DictReader((R/'original-blind-key.csv').open())};rows=[]
for trial,(choice,ambiguous) in answers.items():
    entry=key[f'trial-{trial:02}/{choice}.wav'];ms=int(entry['centre_ms']); category=f'{ms} ms'+(' or equal' if ambiguous else ' preferred'); rows.append(dict(trial=trial,answer=choice+(' or equal' if ambiguous else ''),centre_ms=ms,classification=category,source=entry['source'],amount=entry['amount'],depth=entry['depth'],rate_hz=entry['rate_hz']))
with (R/'owner-blind-decoded.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print(collections.Counter(r['classification'] for r in rows))
