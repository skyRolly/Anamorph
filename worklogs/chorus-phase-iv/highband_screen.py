#!/usr/bin/env python3
"""Extra upper-frequency width indicators; independent offline cycle model."""
from pathlib import Path
import tempfile
import cycle_screen as c

HERE=Path(__file__).resolve().parent
def main():
    c.FS=48000;c.SELECT=('fixed8','fixed4','side8-hp100','side8-hp200','side8-hp200-g05','side4-hp200','side4-hp200-g05')
    c.DEPTHS=(.5,);c.RATES=(.5,);c.FREQS=(500,1000,1500,2000);c.AMOUNTS=(.5,1.)
    with tempfile.TemporaryDirectory(prefix='chorus-p4-high-') as tmp:
        c.HERE=Path(tmp);c.main()
        (HERE/'highband-width.csv').write_text((c.HERE/'cycle-bass-grid.csv').read_text())
        (HERE/'highband-provenance.json').write_text((c.HERE/'cycle-provenance.json').read_text())
    print('Highband model complete; Side/Mid remains a width proxy, not a listening result.')
if __name__=='__main__':main()
