#!/usr/bin/env python3
"""Measure factory-table parameter settings through independent VST3 instances.

This applies the factory table's overrides to fresh default parameter sets.
It does not drive the factory-menu selection or test preset metadata.
"""
from hashlib import sha256
import csv
import json
from pathlib import Path

import numpy as np
import pedalboard

from measure_vst3 import SR, render, stimuli

builds = Path("builds")
output = Path("evidence")
presets = {
    "Vocal Air": {
        "source": "voice-like",
        "amount": .40, "chorus_rate_hz": .35, "chorus_depth": .28,
        "width": 1.05, "mix": .90, "drive_db": 0.,
    },
    "Tape Chorus": {
        "source": "keys-pluck",
        "amount": .60, "chorus_rate_hz": .80, "chorus_depth": .50,
        "width": 1., "mix": 1., "drive_db": 2.5,
    },
}
sources = stimuli()
rows = []
readback = {}
for name, settings in presets.items():
    for advanced in (False, True):
        prior = None
        for delay in (14, 9, 8):
            p = pedalboard.load_plugin(str((builds / f"{delay}ms/Anamorph.vst3").resolve()))
            p.widen_algorithm = "Chorus"
            vals = {
                "advanced_mode": float(advanced),
                "amount": settings["amount"],
                "chorus_rate": ((settings["chorus_rate_hz"] - .05) / 4.95) ** .4,
                "chorus_depth": settings["chorus_depth"],
                "width": settings["width"] / 2,
                "mix": settings["mix"],
                "drive": settings["drive_db"] / 24,
            }
            for key, target in vals.items():
                p.parameters[key].raw_value = target
                if abs(p.parameters[key].raw_value - target) > .0001:
                    raise ValueError(f"Wrong {key} readback in {name}")
            keys = ("widen_algorithm", "amount", "chorus_rate", "chorus_depth", "width",
                    "mix", "drive", "advanced_mode", "multiband_enable")
            readback[f"{name} / {'Advanced' if advanced else 'Simple'} / {delay} ms"] = {
                key: {"raw": p.parameters[key].raw_value, "display": p.parameters[key].string_value}
                for key in keys
            }
            y = render(p, sources[settings["source"]])
            if delay == 14:
                prior = y
            assert prior is not None
            error = np.sqrt(np.mean((y - prior)**2))
            reference = np.sqrt(np.mean(prior**2))
            diff_db = 20 * np.log10(error / reference) if error else None
            rows.append({
                "preset_table": name, "mode": "Advanced" if advanced else "Simple",
                "source": settings["source"], "centre_ms": delay, "sample_rate_hz": SR,
                "sample_sha256": sha256(y.astype("<f4").tobytes()).hexdigest(),
                "rms_residual_vs_14_db": diff_db,
                "changed_samples": int(np.count_nonzero(y != prior)),
            })
with (output / "factory-presets.csv").open("w", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
(output / "factory-parameter-readback.json").write_text(json.dumps(readback, indent=2) + "\n")
for row in rows:
    print(row)
