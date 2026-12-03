#!/usr/bin/env python3
"""Staged dense-frequency full-cycle offline controls; not plugin processing."""
from pathlib import Path
import tempfile
import cycle_screen as c

HERE=Path(__file__).resolve().parent
def main():
    c.FS=12000
    c.SELECT=('fixed8','fixed4','hp8-100','side8-hp200','side4-hp200')
    c.DEPTHS=(0.,.5,1.);c.RATES=(.5,5.);c.FREQS=tuple(range(20,501,5));c.AMOUNTS=(.5,1.)
    with tempfile.TemporaryDirectory(prefix='chorus-p4-dense-cycle-') as tmp:
        c.HERE=Path(tmp);c.main()
        (HERE/'dense-cycle-bass.csv').write_text((c.HERE/'cycle-bass-grid.csv').read_text())
        (HERE/'dense-cycle-provenance.json').write_text((c.HERE/'cycle-provenance.json').read_text())
    print('Dense full-cycle screening completed for default and maximum Rate.')
if __name__=='__main__':main()
