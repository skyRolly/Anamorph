#!/usr/bin/env python3
"""Static transfer identities and an adversarial Side input; offline research."""
from pathlib import Path
import json
import numpy as np
from scipy import signal

HERE=Path(__file__).resolve().parent
fs=48000;fc=100;freqs=np.linspace(20,500,481)
lp1=signal.butter(1,fc,'lowpass',fs=fs,output='sos');hp1=signal.butter(1,fc,'highpass',fs=fs,output='sos')
_,l=signal.sosfreqz(lp1,worN=freqs,fs=fs);_,h=signal.sosfreqz(hp1,worN=freqs,fs=fs)
complementary_error=float(np.max(np.abs(l+h-1)))
# At all frequencies LP+HP=1 for matching first-order bilinear sections.
# Thus (1-A)x + A*(LP*x + HP*w) == x + A*HP*(w-x).
rng=np.random.default_rng(711);x=rng.normal(size=4096);w=rng.normal(size=4096);a=.5
y1=x+a*signal.sosfilt(hp1,w-x)
y2=(1-a)*x+a*(signal.sosfilt(lp1,x)+signal.sosfilt(hp1,w))
time_identity=float(np.max(abs(y1-y2)))

lp2=signal.butter(2,fc,'lowpass',fs=fs,output='sos');hp2=signal.butter(2,fc,'highpass',fs=fs,output='sos')
_,lv=signal.sosfreqz(lp2,worN=[fc],fs=fs);_,hv=signal.sosfreqz(hp2,worN=[fc],fs=fs)
lr4=lv[0]**2+hv[0]**2
unsafe_halfmix=.5+.5*lr4

# Frozen Side-only addition: S_out=S_in+alpha*M_in. Choose S_in=-alpha*M_in.
_,H=signal.sosfreqz(hp1,worN=[fc],fs=fs)
dl=.008;dr=.0115
alpha=H[0]*(np.exp(-2j*np.pi*fc*dl)-np.exp(-2j*np.pi*fc*dr))/2
original_side=-alpha;output_side=original_side+alpha
assert complementary_error<1e-11 and time_identity<1e-11
assert abs(abs(lr4)-1)<1e-10 and abs(unsafe_halfmix)<1e-10
assert abs(alpha)>.1 and abs(output_side)<1e-12
result=dict(first_order_lp_plus_hp_max_error=complementary_error,first_order_blend_identity_max_error=time_identity,
            lr4_summed_crossover=[float(lr4.real),float(lr4.imag)],
            unsafe_half_blend_magnitude=float(abs(unsafe_halfmix)),
            side_example=dict(frequency_hz=fc,amount=1,depth=.5,phase_deg=0,
                input_mid=[1,0],input_side=[float(original_side.real),float(original_side.imag)],
                original_side_mid_db=float(20*np.log10(abs(original_side))),
                output_side_abs=float(abs(output_side))),
            scope='Frozen mathematical counterexamples only; LR4 half-blend is a deliberately naive topology, not Anamorph; Side input is deliberately constructed and valid.')
(HERE/'mechanism-controls.json').write_text(json.dumps(result,indent=2)+'\n')
print('First-order identity error',time_identity,'LR4 naive half-blend magnitude',abs(unsafe_halfmix),
      'constructed input Side/Mid dB',result['side_example']['original_side_mid_db'])
