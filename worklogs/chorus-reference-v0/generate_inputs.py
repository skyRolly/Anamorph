#!/usr/bin/env python3
"""Generate deterministic, native-rate external reference system-identification stimuli."""
import argparse
import csv
import hashlib
import json
import math
import shutil
import zipfile
from pathlib import Path
import numpy as np
from scipy.io import wavfile

SEED = 20261203
IMPULSE = np.float32(10**(-12/20))
RATES = (44100, 48000, 96000)
FREQUENCIES = (20, 25, 30, 40, 50, 60, 70, 80, 100, 125, 150, 200, 250, 300, 400, 500)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(path, fs, x):
    x = np.asarray(x, dtype=np.float32)
    if not np.isfinite(x).all() or np.max(np.abs(x)) >= 1:
        raise ValueError('input must be finite and below full scale')
    wavfile.write(path, fs, x)


def indices(fs, active_seconds, seed):
    rng = np.random.default_rng(seed)
    pos = 2*fs
    end = int((2+active_seconds)*fs)
    found = []
    while True:
        pos += int(rng.integers(math.ceil(.070*fs), math.floor(.130*fs)+1))
        if pos >= end:
            break
        found.append(pos)
    return np.asarray(found, dtype=np.int64)


def pulse_set(root, fs, active=20, slow=False):
    seed = SEED + fs + (1000000 if slow else 0)
    events = indices(fs, active, seed)
    n = int((active+4)*fs)
    stem = f'{fs}Hz'
    if slow:
        stem += '-slow'
    prefix = root/'impulses'/stem
    prefix.mkdir(parents=True, exist_ok=True)
    mono = np.zeros(n, np.float32)
    mono[events] = IMPULSE
    write(prefix/'mono.wav', fs, mono)
    write(prefix/'dual-mono.wav', fs, np.column_stack((mono,mono)))
    if not slow:
        zero = np.zeros_like(mono)
        write(prefix/'left-only.wav', fs, np.column_stack((mono,zero)))
        write(prefix/'right-only.wav', fs, np.column_stack((zero,mono)))
        write(prefix/'anti-phase.wav', fs, np.column_stack((mono,-mono)))
    with (prefix/'impulse-manifest.csv').open('w', newline='') as f:
        fields = ['sample_index_0_based','seconds','mono','dual_left','dual_right',
                  'left_only_L','left_only_R','right_only_L','right_only_R','anti_L','anti_R']
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for i in events:
            a = float(IMPULSE)
            w.writerow(dict(sample_index_0_based=int(i),seconds=f'{i/fs:.12f}',mono=a,
                dual_left=a,dual_right=a,left_only_L=a,left_only_R=0,
                right_only_L=0,right_only_R=a,anti_L=a,anti_R=-a))
    return dict(sample_rate=fs,seed=seed,active_seconds=active,total_seconds=active+4,
                impulses=len(events),amplitude=float(IMPULSE),first_sample=int(events[0]),
                last_sample=int(events[-1]),spacing_samples_min=int(np.diff(events).min()),
                spacing_samples_max=int(np.diff(events).max()),path=str(prefix.relative_to(root)))


def envelope(n, fs, fade=.03):
    edge = min(int(fade*fs), n//2)
    env = np.ones(n)
    if edge:
        a = np.sin(np.linspace(0, math.pi/2, edge, endpoint=True))**2
        env[:edge], env[-edge:] = a, a[::-1]
    return env


def padded(fs, active):
    x = np.zeros((len(active)+4*fs,2), dtype=np.float32)
    x[2*fs:2*fs+len(active)] = active
    return x


def continuous(root):
    fs = 44100
    d = root/'continuous'/'44100Hz'
    d.mkdir(parents=True,exist_ok=True)
    n = 20*fs
    t = np.arange(n)/fs
    env = envelope(n,fs)
    sine = .125*np.sin(2*np.pi*997*t)*env
    write(d/'sine-997Hz.wav',fs,padded(fs,np.column_stack((sine,sine))))
    rng = np.random.default_rng(SEED+997)
    noise = rng.uniform(-.1,.1,size=(n,1))*env[:,None]
    write(d/'noise-dual-mono.wav',fs,padded(fs,np.repeat(noise,2,axis=1)))
    freqs = (73,151,313,613,997,2017,4013,7993)
    multi = sum(.015*np.sin(2*np.pi*f*t+i*.37) for i,f in enumerate(freqs))*env
    write(d/'multitone.wav',fs,padded(fs,np.column_stack((multi,multi))))
    notes = []
    for f in FREQUENCIES:
        tt=np.arange(4*fs)/fs
        a=.125*np.sin(2*np.pi*f*tt)*envelope(len(tt),fs,.04)
        notes.append(np.column_stack((a,a)))
    write(d/'bass-20-to-500Hz.wav',fs,padded(fs,np.concatenate(notes)))
    with (d/'bass-tone-manifest.csv').open('w', newline='') as f:
        w=csv.writer(f);w.writerow(['frequency_hz','start_sample_including_silence','end_sample_exclusive','nominal_amplitude'])
        for i,hz in enumerate(FREQUENCIES):w.writerow([hz,(2+4*i)*fs,(6+4*i)*fs,.125])
    # Deterministic, independently synthesized stereo plucks and sustained tones.
    stereo = np.zeros((n,2),np.float64)
    for idx,f in enumerate((220.,277.1826,329.6276,440.,369.9944,293.6648,246.9417,329.6276)):
        start=int((.5+2.2*idx)*fs); count=min(int(1.9*fs),n-start)
        tt=np.arange(count)/fs
        note=(.055*np.sin(2*np.pi*f*tt)+.025*np.sin(2*np.pi*2*f*tt+.3)+.012*np.sin(2*np.pi*3*f*tt))
        note*=np.exp(-2.3*tt)*envelope(count,fs,.008)
        stereo[start:start+count,0]+=note
        stereo[start:start+count,1]+=.8*note
    stereo[:,0]+=.012*np.sin(2*np.pi*110*t)*env
    stereo[:,1]+=.012*np.sin(2*np.pi*110*t+.45)*env
    write(d/'synthetic-stereo-musical.wav',fs,padded(fs,stereo))
    one=np.zeros((12*fs,2),np.float32);one[2*fs,:]=IMPULSE
    write(d/'isolated-impulse-long-tail.wav',fs,one)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--output',required=True,type=Path)
    ap.add_argument('--zip',required=True,type=Path)
    args=ap.parse_args()
    root=args.output.resolve()
    if args.zip.resolve().is_relative_to(root):
        ap.error("--zip must be outside --output")
    if root.exists() and any(root.iterdir()):
        raise SystemExit('output exists and is not empty; use a new directory')
    root.mkdir(parents=True,exist_ok=True)
    runs=[pulse_set(root,fs) for fs in RATES]
    runs.append(pulse_set(root,44100,active=82,slow=True))
    continuous(root)
    (root/'stimulus-config.json').write_text(json.dumps(dict(seed=SEED,
       algorithm='numpy default_rng / PCG64; generated at native rate, no resampling',
       dtype='32-bit IEEE floating-point WAV',trains=runs,
       bass_frequencies_hz=FREQUENCIES,continuous_rate_hz=44100),indent=2)+'\n')
    template=Path(__file__).resolve().parent/'INPUTS-README.md'
    shutil.copyfile(template,root/'README.md')
    shutil.copyfile(template.with_name('recording-manifest.csv'),root/'recording-manifest.csv')
    files=sorted(p for p in root.rglob('*') if p.is_file())
    with (root/'SHA256SUMS.txt').open('w') as f:
        for p in files:f.write(f'{digest(p)}  {p.relative_to(root).as_posix()}\n')
    args.zip.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.zip,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in files+[root/'SHA256SUMS.txt']:
            z.write(p,p.relative_to(root).as_posix())
    print(json.dumps(dict(output=str(root),archive=str(args.zip),archive_sha256=digest(args.zip),
       files=len(files)+1,trains=runs),indent=2))


if __name__=='__main__':main()
