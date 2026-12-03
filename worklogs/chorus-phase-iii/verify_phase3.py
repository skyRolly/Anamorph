#!/usr/bin/env python3
"""Research checks and negative controls; none is a product acceptance gate."""
from pathlib import Path
from io import BytesIO
from collections import Counter
import csv,hashlib,json,sys,zipfile
import numpy as np
from scipy.io import wavfile
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R.parent/'chorus-temporal-fusion'))
from models import k_power
from slew_matrix import trajectory
from split_review_audio import GROUPS
key=(R.parent/'chorus-phase-ii/phase-plugin-blind-key.csv').read_bytes()
assert hashlib.sha256(key).hexdigest()=='6b3bb139552eca96f35b8f05a8b6081b7ec9c5388846e4ff66ce6addf5ebbd2e'
owner=list(csv.DictReader((R/'owner-phase-blind-decoded.csv').open()));assert len(owner)==12
for alt,expect in (('phase-45',{'control-90':3,'phase-45':2,'control-90 or equal':1}),('phase-180',{'control-90':2,'phase-180':3,'control-90 or equal':1})):
 assert dict(Counter(x['preferred'] for x in owner if x['comparison']==alt+' vs 90'))==expect
m=list(csv.DictReader((R/'slew-matrix.csv').open()));summary=json.loads((R/'slew-summary.json').read_text());assert len(m)==960
assert all(int(r['bound_violations'])==0 and int(r['reversed_steps'])==0 and float(r['min_source_rate'])>=1-float(r['cap'])-1e-9 for r in m)
assert summary['unbounded_control']['reversed_steps']>0 and summary['unbounded_control']['min_source_rate']<0
trans=json.loads((R/'slew-rate-transition.json').read_text());assert trans['minimum_source_derivative']>.9599999 and trans['python_cpp_max_difference_ms']<1e-9
# The combined pair changes only the desired right modulation; the left delay must be identical.
d=np.full(48000,.5);f=np.full(48000,.5);a,ta=trajectory(d,f,48000,.04,0,False,True);b,tb=trajectory(d,f,48000,.04,0,True,True)
assert np.array_equal(a[:,0],b[:,0]) and np.array_equal(ta[:,0],tb[:,0]) and np.max(abs(a[:,1]-b[:,1]))>1
rate=list(csv.DictReader((R/'filter-rate-response.csv').open()))
assert max(abs(float(x['hp_gain_db'])+3.0102999566) for x in rate if x['frequency_hz']=='100' and x['cutoff_hz']=='100')<1e-6
assert json.loads((R/'filter-math.json').read_text())['complementary_linear_identity_max_abs']<1e-12
fa=json.loads((R/'filter-automation.json').read_text());assert fa['zero_identity_bit_exact'] and fa['internal_vs_external_first100ms_rms']>1e-5 and fa['warm_vs_cold_reengage_first100ms_rms']>1e-5
host=list(csv.DictReader((R/'host-stereo-bass.csv').open()));grid=list(csv.DictReader((R/'filter-grid.csv').open()));assert len(host)==136 and len(grid)==1204
endpoints=list(csv.DictReader((R/'host-filter-endpoints.csv').open()));assert len(endpoints)==252
hit=lambda path:next(float(x['stereo_power_db']) for x in endpoints if x['path']==path and x['source']=='mono' and x['depth']=='0.0' and x['amount']=='1.0' and x['frequency_hz']=='100')
assert hit('unmodified-host8-fullwet')>-.1 and hit('unmodified-host8-wet-plus-offline-hp100')<-8
assert max(abs(float(x['stereo_power_db'])) for x in endpoints if x['amount']=='0.0')<1e-9

maxerr=0.
for row in host:
 if row['path'] not in ('host-8ms','host-8ms-wet-plus-offline-difference-hp100'):continue
 design='control-8' if row['path']=='host-8ms' else 'lf-o1-100'
 ref=next(x for x in grid if (x['design'],x['source'],x['amount'],x['depth'],x['frequency_hz'])==(design,row['source'],'0.5','0.5',row['frequency_hz']))
 for metric in ('stereo_power_db','mono_db','side_mid_db'):maxerr=max(maxerr,abs(float(ref[metric])-float(row[metric])))
assert maxerr<.02,maxerr
print('host/reference static-tone maximum mismatch %.6f dB'%maxerr)
clock=list(csv.DictReader((R/'audio-clock-control.csv').open()));assert len(clock)==9
assert max(float(x['float_clock_error_db']) for x in clock)<-65
percussion=next(x for x in clock if x['source']=='percussion')
assert float(percussion['double_clock_error_db'])>-15 and float(percussion['float_clock_error_db'])<-65
with np.load(R/'clock-negative-control.npz') as witness:
 host0=witness['host'].astype(float);old=witness['double_clock'].astype(float);new=witness['float_clock'].astype(float)
 ratio=lambda x:20*np.log10(np.sqrt(np.mean((x-host0)**2))/np.sqrt(np.mean(host0**2)))
 assert ratio(old)>-15 and ratio(new)<-65
print('clock-matched model beats the retained double-clock negative control')
files=[R/f'PhaseIII-Labeled-{name}-Review-Proxies.zip' for name in GROUPS]+[R/'PhaseIII-Width-Matched-Review-Proxies.zip',R/'PhaseIII-Blind-Review-Proxies.zip',R/'PhaseIII-Full-Amount-Bass-Diagnostic.zip']
for p in files:
 with zipfile.ZipFile(p) as z:assert z.testzip() is None;print('CRC OK',p.name,len(z.namelist()))
with zipfile.ZipFile(R/'PhaseIII-Full-Amount-Bass-Diagnostic.zip') as z:
 assert {'original/unmodified-host8-fullwet.wav','original/host8-wet-plus-offline-hp100.wav','fullband-rms-matched/unmodified-host8-fullwet.wav','fullband-rms-matched/host8-wet-plus-offline-hp100.wav','manifest.csv'} <= set(z.namelist())
lookup={source:R/f'PhaseIII-Labeled-{name}-Review-Proxies.zip' for name,sources in GROUPS.items() for source in sources}
blindkey=list(csv.DictReader((R/'review-blind-key.csv').open()));assert len(blindkey)==24
with zipfile.ZipFile(R/'PhaseIII-Blind-Review-Proxies.zip') as blind:
 for row in blindkey:
  with zipfile.ZipFile(lookup[row['source']]) as lab:
   assert blind.read(row['file'])==lab.read(f"k-level-matched/{row['source']}/{row['variant']}.wav")
print('12 blind proxy pairs match separate key')
for source,path in lookup.items():
 with zipfile.ZipFile(path) as z:
  powers={}
  for variant in ('host-14ms','host-9ms','host-8ms','hybrid-host-plus-offline-LF90','offline-model8','offline-DYN90','offline-COMB90','offline-COMB180'):
   sr,x=wavfile.read(BytesIO(z.read(f'k-level-matched/{source}/{variant}.wav')));assert sr==48000
   powers[variant]=float(sum(k_power(x.astype(float)/2**31)))
  for v,power in powers.items():
   ref=powers['host-8ms' if v.startswith(('host-','hybrid-')) else 'offline-model8']
   assert abs(10*np.log10(power/ref))<.02,(source,v)
print('K-level-matched proxies verified within 0.02 dB for 9 sources')
width=list(csv.DictReader((R/'review-width-match.csv').open()));assert len(width)==36
with zipfile.ZipFile(R/'PhaseIII-Width-Matched-Review-Proxies.zip') as z:
 names=set(z.namelist())
 for row in width:
  base='baseline-host8' if row['baseline']=='host-8ms' else 'baseline-model8';assert f"{row['source']}/{base}.wav" in names
  marker='matched-' if row['matched']=='True' else 'UNMATCHED-';assert f"{row['source']}/{marker}{row['variant']}.wav" in names
  if row['matched']=='True':assert abs(float(row['side_mid_residual_db']))<.001
print('all matched and unmatched width cases, including bass references, retained')
print('Research controls pass; actual plugin candidates, production acceptance and Level 5 remain unverified.')
