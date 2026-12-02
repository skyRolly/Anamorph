#!/usr/bin/env python3
"""Compare CI and measured VST3 outputs under identical controlled inputs."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pedalboard

from measure_vst3 import Case, SR, inputs, opened, render, stimuli


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


fixtures = stimuli()
cases = (
    ("impulses", inputs(Case("impulse", amount=.5, depth=.5, rate=.5)), .5, .5, .5),
    ("percussion", fixtures["percussion"], .5, .5, .5),
    ("voice", fixtures["voice-like"], .25, 1., 5.),
)
commits = {
    "9ms": {"measured": "b0c34a0a147b5cb788d5ead4d591a452a97d776f",
            "ci": "7a7780110d6277b1aee24b7105ce6a81ca4d215b"},
    "8ms": {"measured": "17ca090ef84e8a8fa7631fd4c306fd1d9d2441b9",
            "ci": "4f1b15cd683561e8a76e58191abe8a46c080441e"},
}
results = {
    "sample_rate_hz": SR,
    "block_size": 128,
    "oversampling": "Off",
    "host": f"Spotify Pedalboard {pedalboard.__version__}",
    "branches": {},
}
for candidate, source in commits.items():
    measured = Path(f"builds/{candidate}/Anamorph.vst3")
    ci = Path(f"builds/final-head-{candidate}/Anamorph.vst3")
    binaries = "Contents/x86_64-linux/Anamorph.so"
    data = {
        **source,
        "measured_binary_sha256": digest(measured / binaries),
        "ci_binary_sha256": digest(ci / binaries),
        "cases": {},
    }
    for label, x, amount, depth, rate in cases:
        original = render(opened(measured, amount, depth, rate), x)
        ci_output = render(opened(ci, amount, depth, rate), x)
        equal = np.array_equal(original, ci_output)
        data["cases"][label] = {
            "amount": amount, "depth": depth, "rate_hz": rate,
            "bit_identical": bool(equal),
            "max_absolute_sample_difference": float(np.max(np.abs(original-ci_output))),
            "render_f32_sha256": hashlib.sha256(ci_output.astype("<f4").tobytes()).hexdigest(),
        }
        if not equal:
            raise ValueError(f"{candidate} / {label} differs from the audition source")
    results["branches"][candidate] = data
    print(f"{candidate}: {len(cases)} final-head VST3 captures match the measured build bit for bit.")
Path("evidence/ci-render-comparison.json").write_text(json.dumps(results, indent=2) + "\n")
