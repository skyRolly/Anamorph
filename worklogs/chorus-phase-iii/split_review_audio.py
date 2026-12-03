#!/usr/bin/env python3
"""Package labeled review WAVs in three bounded archives; no audio is changed."""
from pathlib import Path
import csv,io,zipfile
R=Path(__file__).resolve().parent
GROUPS={'Transient-Keys':('percussion','keys-pluck','piano-like'),'Voice-Stereo':('voice-like','stereo-pad','stereo-ensemble'),'Bass':('bass-transients','sustained-subbass','kick-and-bass')}
def split_labelled_tree(tree):
 rows=list(csv.DictReader((tree/'manifest.csv').open()))
 for title,sources in GROUPS.items():
  target=R/f'PhaseIII-Labeled-{title}-Review-Proxies.zip'
  with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
   z.write(tree/'README.txt','README.txt')
   buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=rows[0]);w.writeheader();w.writerows([r for r in rows if r['source'] in sources]);z.writestr('manifest.csv',buf.getvalue())
   for p in sorted(tree.rglob('*.wav')):
    if p.relative_to(tree).parts[1] in sources:z.write(p,p.relative_to(tree))
  print('created',target.name,flush=True)
if __name__=='__main__':split_labelled_tree(R/'review-labelled')
