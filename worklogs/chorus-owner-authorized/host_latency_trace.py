#!/usr/bin/env python3
"""Trace unsynchronized Pedalboard VST3 state restore/report observations."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import numpy as np
import pedalboard
scope={'__file__': str(Path(__file__).with_name('host_latency.py'))}
exec(Path(scope['__file__']).read_text().split('rows = []')[0], scope)
def combo(p):
    inner=scope['decode'](ET.fromstring(p.raw_state[8:].rstrip(b'\0')).find('IComponent').text)
    m=re.search(rb'<ANAMORPH_INTERNAL[^>]*int_oversample="([0-9]+)"',inner)
    return int(m.group(1)) if m else -1
for candidate in ('ref8','short4','side8','side4'):
    for trial in range(4):
        p=pedalboard.load_plugin(str(scope['ROOT']/candidate/'Anamorph.vst3'))
        p.widen_algorithm='Chorus';p.parameters['amount'].raw_value=.5
        p.raw_state=scope['with_os'](p.raw_state,3)
        before=combo(p);l0=p.reported_latency_samples
        p.process(np.zeros((2,8192),dtype=np.float32),sample_rate=48000,buffer_size=128,reset=True)
        after=combo(p);l1=p.reported_latency_samples
        print(candidate,trial,'state-before/after',before,after,'latency-before/after',l0,l1,flush=True)
