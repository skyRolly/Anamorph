#!/usr/bin/env python3
"""Offline clock probe of the existing block-seeded float phase; no product change."""
import ctypes,os
from pathlib import Path
import numpy as np
LIB=Path(os.environ.get('ANAMORPH_PHASE3_CLOCK','/workspace/scratch/anamorph-chorus-phase-iii-probe/phase3_clock.so'))
a=np.ctypeslib.ndpointer(dtype=np.float64,ndim=1,flags='C_CONTIGUOUS')
f=ctypes.CDLL(str(LIB)).phase3_clock
f.argtypes=[ctypes.c_size_t,ctypes.c_double,ctypes.c_float,ctypes.c_int,a,a];f.restype=ctypes.c_int
def clock(n,fs=48000,rate=.5,block=128):
 l=np.empty(n);r=np.empty(n)
 if not f(n,fs,rate,block,l,r):raise ValueError('clock input')
 return l,r
