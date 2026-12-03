#!/usr/bin/env python3
"""Render the actual Linux VST3 through a third-party host at the OS Off setting."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import wave
import zipfile

import numpy as np
import pedalboard

from measure import OUTPUT_DTYPE, SR, inputs, vst3_cases


def add_audition(bundle, work):
    from models import Design, db, match, render, stimuli, write_csv

    clips = work / "audition"
    with (clips / "manifest.csv").open() as stream:
        manifest = [row for row in csv.DictReader(stream) if row["design"] != "production-vst3"]
    raw_dir = work / "vst3-audition"
    raw_dir.mkdir(exist_ok=True)
    records = {}
    for name, x in stimuli().items():
        if name == "noise":
            continue
        plugin = pedalboard.load_plugin(str(bundle))
        plugin.widen_algorithm = "Chorus"
        plugin.parameters["amount"].raw_value = .5
        source = x.astype(OUTPUT_DTYPE)
        y = plugin.process(np.ascontiguousarray(source.T), SR, 128, reset=True).T.copy()
        if y.shape != source.shape:
            raise ValueError("Independent VST3 audition changed bus shape")
        if not np.isfinite(y).all():
            raise ValueError("Independent VST3 audition produced non-finite samples")
        modeled = render(Design("baseline-14"), source)
        matched, _, scale = match(y, modeled, side=False)
        audio = .5 * matched
        if np.max(abs(audio)) >= 1:
            raise ValueError("Insufficient audition headroom")
        stem = f"{name}_A50_D50_R0.5_production-vst3_level.wav"
        with wave.open(str(clips / stem), "wb") as f:
            f.setparams((2, 2, SR, len(y), "NONE", "not compressed"))
            f.writeframes(np.rint(audio*32767).astype("<i2").tobytes())
        y.astype(OUTPUT_DTYPE).tofile(raw_dir / (name + ".f32"))
        manifest.append(dict(file=stem, stimulus=name, amount=.5, depth=.5, rate=.5,
                             design="production-vst3", match="level", side_scale_db=0.,
                             level_scale_db=db(scale*scale)-6.02059991328))
        records[name] = {
            "raw_sha256": hashlib.sha256(y.astype(OUTPUT_DTYPE).tobytes()).hexdigest(),
            "peak_delta_from_offline_baseline": float(np.max(np.abs(y-modeled))),
            "rms_residual_db_vs_offline_baseline": db(np.mean((y-modeled)**2)/np.mean(modeled**2)),
            "level_gain_before_common_headroom_db": db(scale*scale),
        }
    write_csv(clips / "manifest.csv", manifest)
    with zipfile.ZipFile(work / "audition.zip", "w", compression=zipfile.ZIP_DEFLATED, compresslevel=3) as z:
        for f in sorted(clips.iterdir()):
            z.write(f, f.name)
    return records


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("bundle", type=Path)
    cli.add_argument("work", type=Path)
    cli.add_argument("--audition", action="store_true", help="Add hosted reference WAVs to an existing model audition")
    args = cli.parse_args()
    bundle = args.bundle.resolve()
    destination = args.work / "vst3"
    destination.mkdir(parents=True, exist_ok=True)
    runs = {}
    for case in vst3_cases():
        # Fresh instance per setting. Dual mono uses the negotiated 2 -> 2 bus
        # because this host returns two channels for a two-channel input.
        plugin = pedalboard.load_plugin(str(bundle))
        plugin.widen_algorithm = "Chorus"
        for name, raw in {
            "advanced_mode": 1, "amount": case.amount, "chorus_depth": case.depth,
            "mix": case.mix, "multiband_enable": float(case.bands != 0),
            "width": case.width / 2, "m_s_mode": case.ms,
        }.items():
            plugin.parameters[name].raw_value = raw
        x = inputs(case)
        if case.channels == 1:
            x[:, 1] = x[:, 0]
        y = plugin.process(np.ascontiguousarray(x.T), case.sr, case.block, reset=True)
        if y.shape != x.T.shape:
            raise ValueError(f"VST3 changed the test layout for {case.name}: {y.shape}")
        y.T.astype(OUTPUT_DTYPE).tofile(destination / (case.name + ".f32"))
        runs[case.name] = {
            name: plugin.parameters[name].raw_value
            for name in ("widen_algorithm", "amount", "chorus_rate", "chorus_depth",
                         "advanced_mode", "mix", "multiband_enable", "width", "m_s_mode")
        }
    identity = {
        "host": f"Spotify Pedalboard {pedalboard.__version__}",
        "bundle_path": str(bundle),
        "files_sha256": {str(f.relative_to(bundle)): hashlib.sha256(f.read_bytes()).hexdigest()
                         for f in sorted(bundle.rglob("*")) if f.is_file()},
        "runs_with_normalized_params": runs,
    }
    if args.audition:
        identity["production_audition"] = add_audition(bundle, args.work)
    (args.work / "vst3-identity.json").write_text(json.dumps(identity, indent=2) + "\n")


if __name__ == "__main__":
    main()
