#!/usr/bin/env python3
"""Verify retained Phase II research controls. These are not production gates."""
from io import BytesIO
from pathlib import Path
import csv,hashlib,json,zipfile
import numpy as np
from scipy.io import wavfile
from prototypes import D,SR,trajectory,render
from models import k_power
from analyze_reference import pcm24
R=Path(__file__).resolve().parent
meta=json.loads((R/'reference-summary.json').read_text())
assert meta['archive_sha256']=='912837eacf0ea011a58bd8b2a985d2221c7e81cbbe8db9a46d32e906553f06b6'
assert meta['static_equal_pcm'] and meta['mix_max_abs_residual']==2**-24
assert len(meta['events'])==21 and meta['events'][0]==1222
assert all(v['frames']==882000 and v['bits']==24 and v['rate']==44100 for v in meta['files'].values())
with zipfile.ZipFile(R/'Rec_B.zip') as z:
 original,_=pcm24(z.read('L01.wav')); static,_=pcm24(z.read('L02.wav'));wet,_=pcm24(z.read('L06.wav'));mix,_=pcm24(z.read('L10.wav'))
 assert np.array_equal(static[43053+np.array([101,102,103]),0],np.array([1048576,6291456,1048576]))
 delta=mix.astype(np.float64)-.5*(original.astype(np.float64)+wet.astype(np.float64))
 assert np.max(abs(delta))==.5
 delta[0,0]+=2
 assert np.max(abs(delta))>.5  # seeded alteration proves the mix oracle can fail
assert hashlib.sha256((R/'original-blind-key.csv').read_bytes()).hexdigest()=='5ccbc57481b76049d2f6f82726691e010df6a9401f32f161f8a8162997221a44'
assert all(meta['summaries'][n]['model_max_abs_samples']<.03 for n in ('L05','L06','L07','L08'))
assert meta['summaries']['L09']['model_rms_samples']>5
key=list(csv.DictReader((R/'owner-blind-decoded.csv').open()))
assert sum(x['classification']=='8 ms preferred' for x in key)==6
assert sum(x['classification']=='8 ms or equal' for x in key)==1
assert sum(x['classification']=='9 ms or equal' for x in key)==2
for d in D:
 for depth in (0,.25,.5,.75,1):
  for rate in (.05,.5,1,5):
   a,b,c,e=trajectory(d,np.arange(SR//2),depth,rate)
   # All tested oscillators are normalized to [-1,1], so these bounds
   # cover the full trajectory, not just the sampled half-second.
   assert c-e>=1.,(d['name'],depth,rate,c,e)
   assert c+e<30.,(d['name'],depth,rate,c,e)
 rng=np.random.default_rng(771);x=rng.normal(0,.01,(1024,2));y=render(d,x,amount=0)
 assert np.array_equal(x,y),(d['name'],'zero amount')
host=list(csv.DictReader((R/'host-bass.csv').open()));model=list(csv.DictReader((R/'prototype-bass.csv').open()));diff=[]
for a in host:
 if (a['centre_ms'],a['amount'],a['depth'])!=('8','0.5','0.5'):continue
 b=next(x for x in model if (x['design'],x['amount'],x['depth'],x['frequency_hz'])==('phase-90','0.5','0.5',a['frequency_hz']))
 diff.append(abs(float(a['mid_mono_rms_db'])-float(b['mid_mono_rms_db'])))
assert len(diff)==17 and max(diff)<.02,(len(diff),max(diff))
print('offline baseline vs hosted: maximum mono LF RMS delta %.5f dB'%max(diff))
for archive in ('Anamorph-Chorus-Phase-II-Audition.zip','Anamorph-Chorus-Phase-II-Width-Matched.zip'):
 with zipfile.ZipFile(R/archive) as z:
  assert z.testzip() is None
  print(archive,'CRC verified',len(z.namelist()),'entries')
with zipfile.ZipFile(R/'Anamorph-Chorus-Phase-II-Audition.zip') as z:
 manifest=list(csv.DictReader(BytesIO(z.read('manifest.csv')).read().decode().splitlines()))
 for source in sorted({x['source'] for x in manifest}):
  powers={}
  for keyname in ('host-8ms','host-8ms-plus-offline-difference-hp100','model-phase-90','model-phase-180','model-dynamic-min3-max6','model-difference-hp100','model-combined-dyn3-6-p180-hp100'):
   sr,y=wavfile.read(BytesIO(z.read(f'level-matched/{source}/{keyname}.wav')));assert sr==SR and y.shape[1]==2
   powers[keyname]=sum(k_power(y.astype(np.float64)/2**31))
  for k,v in powers.items():
   reference=powers['host-8ms' if k.startswith('host') else 'model-phase-90']
   assert abs(10*np.log10(v/reference))<.02,(source,k)
 print('audition level matches verified for all sources and seven designs (<0.02 dB)')
phase=json.loads((R/'phase-plugin-results.json').read_text())
assert len(phase['unaffected_controls'])==27
assert all(len(set(v.values()))==1 for v in phase['unaffected_controls'].values())
assert set(phase['latency_os_off_samples'].values())=={0}
assert phase['phase']['max_180_right_change_ms']>1 and phase['phase']['max_180_sum_error_ms']<.04
for archive in ('Anamorph-Chorus-Phase-Controls-Linux-Experimental.zip','Anamorph-Chorus-Phase-Plugin-WAVs.zip','Anamorph-Chorus-Phase-Plugin-Blind.zip'):
 with zipfile.ZipFile(R/archive) as z:
  assert z.testzip() is None
  print(archive,'CRC verified',len(z.namelist()),'entries')
with zipfile.ZipFile(R/'Anamorph-Chorus-Phase-Controls-Linux-Experimental.zip') as z:
 provenance=json.loads(z.read('phase-plugin-build-provenance.json'))
 for v,meta in provenance['variants'].items():
  assert hashlib.sha256(z.read(f'{v}/ChorusEngine.cpp')).hexdigest()==meta['source_sha256']
  assert hashlib.sha256(z.read(f'{v}/Anamorph.vst3/Contents/x86_64-linux/Anamorph.so')).hexdigest()==meta['binary_sha256']
with zipfile.ZipFile(R/'Anamorph-Chorus-Phase-Plugin-Blind.zip') as blind, zipfile.ZipFile(R/'Anamorph-Chorus-Phase-Plugin-WAVs.zip') as labelled:
 key=list(csv.DictReader((R/'phase-plugin-blind-key.csv').open()));assert len(key)==24
 for row in key:
  assert blind.read(row['file'])==labelled.read(f"level-matched/{row['source']}/{row['variant']}.wav")
 for source in {r['source'] for r in key}:
  powers=[]
  for variant in ('control-90','phase-45','phase-180'):
   sr,y=wavfile.read(BytesIO(labelled.read(f'level-matched/{source}/{variant}.wav')));assert sr==SR
   powers.append(sum(k_power(y.astype(float)/2**31)))
  assert max(abs(10*np.log10(p/powers[0])) for p in powers)<.02
 print('blind phase trials match key; all phase variants level matched (<0.02 dB)')
print('All research controls passed; no product validation or listening acceptance implied.')
