#!/usr/bin/env python3
"""Byte-compare unaffected voices from the actual stereo VST3 audio path."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from measure_vst3 import CENTRES, opened, render, stimuli


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--builds", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    cases = [("Haas", None), ("Velvet Noise", None)] + [
        ("Dimensional", style) for style in ("Subtle", "Classic", "Wide", "Lush")
    ]
    source = stimuli()["noise"]
    source[:, 1] = .575 * source[:, 1] + .23 * np.roll(source[:, 0], 99)
    identity = {}
    for algorithm, style in cases:
        for ms in (0., 1.):
            for amount in (.25, .75):
                name = f"{algorithm}-{style or 'default'}-ms{ms:g}-amount{amount:g}"
                reference = None
                hashes = {}
                for centre in CENTRES:
                    bundle = args.builds / f"{centre}ms/Anamorph.vst3"
                    plugin = opened(bundle, amount, .5, .5, ms=ms)
                    plugin.widen_algorithm = algorithm
                    if style:
                        plugin.dimensional_style = style
                    output = render(plugin, source).astype("<f4").tobytes()
                    if centre == 14:
                        reference = output
                    elif output != reference:
                        raise ValueError(f"Hosted control {name} differs at {centre} ms")
                    hashes[centre] = sha256(output).hexdigest()
                identity[name] = hashes
    print(f"{len(identity)} stereo VST3 controls are byte-identical in both candidates.")
    args.out.write_text(json.dumps(identity, indent=2) + "\n")


if __name__ == "__main__":
    main()
