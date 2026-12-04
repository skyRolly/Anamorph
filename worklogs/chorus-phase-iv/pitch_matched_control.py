#!/usr/bin/env python3
"""Isolate centre delay while matching physical sinusoidal excursion and Rate."""
from pathlib import Path
import csv,json,tempfile
import cycle_screen as c

HERE=Path(__file__).resolve().parent
def main():
    c.FS=48000;c.SELECT=('fixed8','fixed4','fixed3');c.DEPTHS=(.03,.1,.5,1.)
    c.RATES=(.5,);c.FREQS=(30,60,100,150,200,300,500);c.AMOUNTS=(.5,)
    with tempfile.TemporaryDirectory(prefix='chorus-p4-match-') as tmp:
        c.HERE=Path(tmp);c.main();raw=(c.HERE/'cycle-bass-grid.csv').read_text()
    (HERE/'pitch-matched-raw.csv').write_text(raw)
    with (HERE/'pitch-matched-raw.csv').open(newline='') as f:rows=list(csv.DictReader(f))
    pairs=[]
    for short,shortdepth,refdepth,excursion in [('fixed4','.5','.03',1.15),('fixed3','1.0','.1',1.5)]:
        for source in ('mono','stereo'):
            for freq in c.FREQS:
                def get(name,depth):
                    return next(x for x in rows if x['design']==name and float(x['depth'])==float(depth) and x['input']==source and x['frequency_hz']==str(freq))
                a,b=get('fixed8',refdepth),get(short,shortdepth)
                pairs.append(dict(short=short,source=source,frequency_hz=freq,ref_depth=float(refdepth),short_depth=float(shortdepth),excursion_ms=excursion,
                                  ref_stereo_db=float(a['stereo_power_db']),short_stereo_db=float(b['stereo_power_db']),
                                  ref_mono_db=float(a['mono_db']),short_mono_db=float(b['mono_db']),
                                  ref_side_mid_db=float(a['side_mid_db']),short_side_mid_db=float(b['side_mid_db'])))
    with (HERE/'pitch-matched-comparison.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=pairs[0]);w.writeheader();w.writerows(pairs)
    (HERE/'pitch-matched-provenance.json').write_text(json.dumps(dict(
        fs=c.FS,rate_hz=.5,amount=.5,pairs='8ms depth .03 vs 4ms depth .5, 8ms depth .1 vs 3ms depth 1',
        note='Equal physical delay excursion and Rate imply equal nominal sinusoidal pitch trajectory; Side/Mid, perceived modulation and width are not guaranteed matched. Offline model only.'),indent=2)+'\n')
    print('Saved',len(pairs),'pitch-matched comparisons; not a perceptual width match.')
if __name__=='__main__':main()
