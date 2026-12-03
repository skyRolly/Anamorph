#!/usr/bin/env python3
"""Cross-check representative 12 kHz controls at 48 kHz; NOT plugin validation."""
from pathlib import Path
import csv,json,tempfile
import cycle_screen as c

HERE=Path(__file__).resolve().parent
def main():
    c.FS=48000
    c.SELECT=('fixed8','hp8-100','side8-hp100','fixed4','hp4-100','side4-hp100')
    c.DEPTHS=(0.,.5)
    c.RATES=(.5,5.)
    c.FREQS=(60,100,150,200)
    c.AMOUNTS=(.5,1.)
    with tempfile.TemporaryDirectory(prefix='chorus-phase4-48k-') as tmp:
        c.HERE=Path(tmp); c.main()
        result=(c.HERE/'cycle-bass-grid.csv').read_text()
        provenance=(c.HERE/'cycle-provenance.json').read_text()
    (HERE/'cycle-48k-crosscheck.csv').write_text(result)
    (HERE/'cycle-48k-provenance.json').write_text(provenance)
    with (HERE/'cycle-bass-grid.csv').open(newline='') as f: ref=list(csv.DictReader(f))
    with (HERE/'cycle-48k-crosscheck.csv').open(newline='') as f: check=list(csv.DictReader(f))
    keys=('design','input','amount','depth','rate_hz','frequency_hz')
    lookup={tuple(r[k] for k in keys):r for r in ref}
    metrics=('left_rms_db','right_rms_db','stereo_power_db','mono_db','side_mid_db')
    worst={k:dict(abs_difference_db=0.) for k in metrics}
    for row in check:
        a=lookup[tuple(row[k] for k in keys)]
        for metric in metrics:
            # Both near-exact zeros have an arbitrary dB floor; compare meaningful levels only.
            if float(row[metric]) < -100 or float(a[metric]) < -100:continue
            diff=abs(float(row[metric])-float(a[metric]))
            if diff>worst[metric]['abs_difference_db']:
                worst[metric]={'abs_difference_db':diff,**{k:row[k] for k in keys}}
    (HERE/'cycle-crosscheck-summary.json').write_text(json.dumps(dict(
        cases=len(check),worst=worst,
        scope='12 kHz vs 48 kHz offline continuous-tone models only; no plugin, interpolation, oversampling, or automation.'),indent=2)+'\n')
    print('Crosschecked',len(check),'cases; worst meaningful errors', {k:round(v['abs_difference_db'],4) for k,v in worst.items()})

if __name__=='__main__':main()
