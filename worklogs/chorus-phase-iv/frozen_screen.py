#!/usr/bin/env python3
"""Frozen sinusoidal-delay screening, NOT a plugin or a time-varying proof."""
from pathlib import Path
import csv
import json
import numpy as np
from scipy import signal

HERE = Path(__file__).resolve().parent
FREQUENCIES = np.arange(20., 501., 5.)
PHASES = np.arange(128) * 2 * np.pi / 128
AMOUNTS = (0., .25, .5, .75, 1.)
DEPTHS = (0., .25, .5, .75, 1.)
RATES = (.05, .5, 2., 5.)
FS = 48000
# delay: fixed means centre plus floor+span*Depth; dynamic means 3+6*Depth, ±6*Depth.
DESIGNS = [
    ('fixed14', 14., 1., 5., 0., 'blend'), ('fixed9', 9., 1., 5., 0., 'blend'),
    ('fixed8', 8., 1., 5., 0., 'blend'), ('fixed6', 6., .5, 2.5, 0., 'blend'),
    ('fixed5', 5., .4, 2.1, 0., 'blend'), ('fixed4', 4., .3, 1.7, 0., 'blend'),
    ('fixed3', 3., .2, 1.3, 0., 'blend'), ('dynamic3', -1., 0., 6., 0., 'blend'),
    ('hp8-80', 8., 1., 5., 80., 'blend'), ('hp8-100', 8., 1., 5., 100., 'blend'),
    ('hp8-120', 8., 1., 5., 120., 'blend'), ('hp8-200', 8., 1., 5., 200., 'blend'),
    ('hp8-o2-100', 8., 1., 5., 100., 'blend'),
    ('hp4-80', 4., .3, 1.7, 80., 'blend'), ('hp4-100', 4., .3, 1.7, 100., 'blend'),
    ('hp4-120', 4., .3, 1.7, 120., 'blend'), ('hp4-o2-100', 4., .3, 1.7, 100., 'blend'),
    ('side8', 8., 1., 5., 0., 'side'),
    ('side8-hp100', 8., 1., 5., 100., 'side'), ('side4-hp100', 4., .3, 1.7, 100., 'side'),
    ('side8-hp200', 8., 1., 5., 200., 'side'), ('side8-hp200-g05', 8., 1., 5., 200., 'side05'),
    ('side4-hp200', 4., .3, 1.7, 200., 'side'), ('side4-hp200-g05', 4., .3, 1.7, 200., 'side05'),
]

def delay_parameters(centre, floor, span, depth):
    excursion = floor + span * depth
    return (3. + excursion if centre < 0 else centre), excursion

def db(a):
    return 20*np.log10(np.maximum(a, 1.e-12))

def main():
    assert len(FREQUENCIES) == 97 and len(PHASES) == 128
    phase = PHASES[:, None]; freq = FREQUENCIES[None, :]
    rows = 0
    path = HERE / 'frozen-bass-grid.csv'
    fields = ['design', 'input', 'amount', 'depth', 'frequency_hz', 'left_rms_db',
              'right_rms_db', 'stereo_power_db', 'stereo_worst_phase_db', 'stereo_peak_phase_db',
              'mono_db', 'mono_worst_phase_db', 'side_relative_input_db',
              'side_worst_phase_db', 'side_peak_phase_db', 'side_mid_db']
    with path.open('w', newline='') as g:
        writer = csv.writer(g); writer.writerow(fields)
        for name, centre, floor, span, cutoff, mode in DESIGNS:
            if cutoff:
                sos = signal.butter(2 if '-o2-' in name else 1, cutoff, 'highpass', fs=FS, output='sos')
                _, h = signal.sosfreqz(sos, worN=FREQUENCIES, fs=FS)
                h = h[None, :]
            else:
                h = 1.
            for depth in DEPTHS:
                c, d = delay_parameters(centre, floor, span, depth)
                assert c-d > 0
                l = np.exp(-2j*np.pi*freq*(c+d*np.sin(phase))/1000.)
                r = np.exp(-2j*np.pi*freq*(c+d*np.cos(phase))/1000.)
                for source, right in (('mono', 1.), ('stereo', .75j)):
                    original_mid, original_side = (1+right)/2, (1-right)/2
                    if mode == 'blend':
                        effect_l, effect_r = h*(l-1), right*h*(r-1)
                    else:
                        # Preserve input Mid exactly; add a wet-only spatial difference to input Side.
                        # Existing Side is a direct path, but correlated additions can cancel/boost it.
                        side_effect = (0.5 if mode == 'side05' else 1.)*h*original_mid*(l-r)/2
                        effect_l, effect_r = side_effect, -side_effect
                    for amount in AMOUNTS:
                        out_l, out_r = 1+amount*effect_l, right+amount*effect_r
                        mid, side = (out_l+out_r)/2, (out_l-out_r)/2
                        stereo = np.sqrt((np.abs(out_l)**2+np.abs(out_r)**2)/(1+abs(right)**2))
                        mean_l = db(np.sqrt(np.mean(abs(out_l)**2,axis=0)))
                        mean_r = db(np.sqrt(np.mean(abs(out_r)**2,axis=0))/abs(right))
                        mean_st = db(np.sqrt(np.mean(stereo**2,axis=0)))
                        lo_st, hi_st = db(np.min(stereo,axis=0)), db(np.max(stereo,axis=0))
                        mid_mag = np.abs(mid)/abs(original_mid)
                        mean_mid = db(np.sqrt(np.mean(mid_mag**2,axis=0)))
                        lo_mid = db(np.min(mid_mag,axis=0))
                        side_rms = np.sqrt(np.mean(abs(side)**2,axis=0))
                        mid_rms = np.sqrt(np.mean(abs(mid)**2,axis=0))
                        if abs(original_side)>1e-9:
                            side_rel = db(side_rms/abs(original_side))
                            side_worst = db(np.min(abs(side),axis=0)/abs(original_side))
                            side_peak = db(np.max(abs(side),axis=0)/abs(original_side))
                        else:
                            side_rel = side_worst = side_peak = np.full_like(freq[0],np.nan)
                        side_mid = db(side_rms/np.maximum(mid_rms,1e-12))
                        for i, f in enumerate(FREQUENCIES):
                            writer.writerow([name,source,amount,depth,int(f),mean_l[i],mean_r[i],mean_st[i],
                                             lo_st[i],hi_st[i],mean_mid[i],lo_mid[i],side_rel[i],side_worst[i],side_peak[i],side_mid[i]])
                            rows += 1
            print('completed',name,flush=True)
    with (HERE / 'pitch-slope-model.csv').open('w', newline='') as f:
        w=csv.writer(f);w.writerow(['design','depth','rate_hz','centre_ms','excursion_ms','min_delay_ms','max_delay_ms','max_abs_delay_slope','max_pitch_down_cents','max_pitch_up_cents'])
        for name,c,floor,span,cutoff,mode in DESIGNS:
            for depth in DEPTHS:
                centre,ex=delay_parameters(c,floor,span,depth)
                for rate in RATES:
                    slope=2*np.pi*rate*ex/1000
                    assert slope<1
                    w.writerow([name,depth,rate,centre,ex,centre-ex,centre+ex,slope,1200*np.log2(1-slope),1200*np.log2(1+slope)])
    (HERE / 'frozen-provenance.json').write_text(json.dumps(dict(
        sample_rate=FS, frequency_hz='20–500 inclusive, 5 Hz spacing', phases=128,
        amount=AMOUNTS,depth=DEPTHS,rates_hz=RATES,designs=DESIGNS,rows=rows,
        stereo_input='L=1, R=0.75j; complex sinusoid, nonzero original Mid and Side',
        scope='Static/frozen transfer per LFO phase. Rates enter only the analytical sine slope; not time-varying filter, sideband, automation, actual plugin or listening evidence.',
        shorter_depth_mapping='0.2–0.5 ms residual at Depth 0; research seeds, not existing parameter semantics'),indent=2)+'\n')
    print('wrote',rows,'frozen transfer rows')

if __name__ == '__main__':
    main()
