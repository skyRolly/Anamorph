#!/usr/bin/env python3
"""Research verification and negative controls, not product validation."""
from pathlib import Path
from collections import Counter
import csv, json
import numpy as np

R=Path(__file__).resolve().parent
def read(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))

owner=read(R/'owner-listening-decoded.csv');assert len(owner)==12
for names,expected in (
    ('host-8ms vs hybrid-host-plus-offline-LF90',{'hybrid-host-plus-offline-LF90':2,'equivalent':2}),
    ('offline-model8 vs offline-DYN90',{'offline-model8':1,'offline-model8 or equivalent':2,'offline-DYN90 or equivalent':1}),
    ('offline-COMB90 vs offline-COMB180',{'offline-COMB90':1,'equivalent':1,'offline-COMB180 or equivalent':1,'offline-COMB90 or equivalent':1})):
    assert dict(Counter(x['preferred'] for x in owner if x['comparison']==names))==expected
assert sum(x['ambiguous']=='True' for x in owner)==8
wav=read(R/'diagnostic-note-windows.csv')
assert len(wav)==5, f'Expected exactly five diagnostic windows, got {len(wav)}'
for row,(f,st,mono) in zip(wav,[(30,1.89,1.93),(60,0.,.13),(100,-11.03,-15.25),(150,2.49,3.18),(200,-.37,-.07)]):
    assert int(row['frequency_hz'])==f and abs(float(row['stereo_rms_difference_db'])-st)<.02 and abs(float(row['mono_rms_difference_db'])-mono)<.02
frozen=read(R/'frozen-bass-grid.csv');cycles=read(R/'cycle-bass-grid.csv');impulses=read(R/'impulse-screen.csv');pitch=read(R/'pitch-slope-model.csv')
assert len(frozen)==116400 and len(cycles)==22400 and len(impulses)==2560 and len(pitch)==480
assert len({x['frequency_hz'] for x in frozen})==97 and {x['depth'] for x in frozen}=={'0.0','0.25','0.5','0.75','1.0'}
for row in cycles:
    if row['amount']=='0.0':
        assert abs(float(row['stereo_power_db']))<1e-9 and abs(float(row['mono_db']))<1e-9
    if row['design'].startswith('side'):
        assert abs(float(row['mono_db']))<1e-9
assert max(abs(float(r['mono_db'])) for r in frozen if r['design'].startswith('side'))<1e-9
m=json.loads((R/'mechanism-controls.json').read_text())
assert m['first_order_blend_identity_max_error']<1e-11 and m['first_order_lp_plus_hp_max_error']<1e-11
assert m['unsafe_half_blend_magnitude']<1e-10 and m['side_example']['output_side_abs']<1e-12
assert m['side_example']['original_side_mid_db'] > -5
lookup=lambda name,amount,depth,f:next(float(x['stereo_power_db']) for x in cycles if x['design']==name and x['input']=='mono' and x['amount']==amount and x['depth']==depth and x['rate_hz']=='0.5' and x['frequency_hz']==f)
# Witness-derived detector: original reference must pass; known-deficient HP100 must fail.
baseline=lookup('fixed8','1.0','0.0','100');negative=lookup('hp8-100','1.0','0.0','100')
assert abs(baseline)<.01 and negative-baseline < -8.5
print('Known-deficient HP100 detector:',round(negative-baseline,3),'dB; baseline',round(baseline,3),'dB')
host=read(R.parent/'chorus-phase-iii'/'host-stereo-bass.csv');maximum=0.;count=0
for row in host:
    if row['path'] not in ('host-8ms','host-8ms-wet-plus-offline-difference-hp100') or row['frequency_hz'] not in ('20','30','60','100','150','200','300'):continue
    name='fixed8' if row['path']=='host-8ms' else 'hp8-100'
    model=next(x for x in cycles if x['design']==name and x['input']==row['source'] and x['amount']=='0.5' and x['depth']=='0.5' and x['rate_hz']=='0.5' and x['frequency_hz']==row['frequency_hz'])
    for metric in ('stereo_power_db','mono_db'):
        maximum=max(maximum,abs(float(row[metric])-float(model[metric])));count+=1
assert count==56 and maximum<.02
print('Existing host/hybrid control: maximum error',round(maximum,6),'dB over',count,'matched metrics')
cross=json.loads((R/'cycle-crosscheck-summary.json').read_text());assert cross['cases']==384
assert max(x['abs_difference_db'] for x in cross['worst'].values())<.01
matched=read(R/'pitch-matched-comparison.csv');assert len(matched)==28
assert all((r['short']=='fixed4' and float(r['excursion_ms'])==1.15) or (r['short']=='fixed3' and float(r['excursion_ms'])==1.5) for r in matched)
high=read(R/'highband-width.csv');assert len(high)==112
width=read(R/'width-match-screen.csv');assert len(width)==36
assert all(float(r['used_amount'])<=1 and (r['matched']=='True')==(float(r['required_amount'])<=1) for r in width)
assert any(r['matched']=='False' and r['design']=='side8-hp200-g05' and r['frequency_hz']=='1000' for r in width)
dense=read(R/'dense-cycle-bass.csv');assert len(dense)==11640 and len({r['frequency_hz'] for r in dense})==97
assert {r['rate_hz'] for r in dense}=={'0.5','5.0'}
print('384 offline sample-rate cross-checks, 24 frozen designs, 14 full-cycle designs and 2560 impulse controls passed')
print('Actual new plugins, owner installation, production compatibility and Level 5 remain unverified.')
