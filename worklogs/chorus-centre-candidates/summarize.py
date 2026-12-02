#!/usr/bin/env python3
"""Summarize the default hosted cohort and check the matched trajectories."""
import argparse
import csv
import json
from pathlib import Path
from statistics import median, mean

import numpy as np

CENTRES = (14, 9, 8)


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def bounds(values, digits=2, signed=False):
    template = "{:+." + str(digits) + "f}" if signed else "{:." + str(digits) + "f}"
    return " to ".join(template.format(x) for x in (min(values), max(values)))


def default_rows(path, kind):
    return [row for row in read(path)
            if float(row["depth"]) == .5 and
            float(row["requested_rate_hz" if kind == "ramp" else "amount"]) == .5]


def summarize(evidence, toc):
    impulses = default_rows(evidence / "impulses.csv", "impulse")
    sounds = default_rows(evidence / "audio-metrics.csv", "audio")
    trajectories = read(evidence / "trajectories.csv")
    ids = json.loads((evidence / "host-provenance.json").read_text())
    cases = np.load(evidence / "witnesses.npz")
    summary = {}
    for centre in CENTRES:
        cohort = [r for r in impulses if int(r["centre_ms"]) == centre]
        clips = [r for r in sounds if int(r["centre_ms"]) == centre]
        reference = {r["source"]: r for r in sounds if int(r["centre_ms"]) == 14}
        assert len(cohort) == 16 and len(clips) == len(reference) == 5
        deltas = {col: [float(r[col]) - float(reference[r["source"]][col]) for r in clips]
                  for col in ("k_side_mid_db", "correlation", "mid_gain_db")}
        max_delay_delta = 0.0
        max_cents_delta = 0.0
        for key in cases.files:
            if not key.startswith("trajectory_14_"):
                continue
            target = cases[key.replace("trajectory_14_", f"trajectory_{centre}_")]
            base = cases[key]
            np.testing.assert_array_equal(base[:, 0], target[:, 0])
            max_delay_delta = max(max_delay_delta, float(np.max(abs((target[:, 1:3] - centre) -
                                                                     (base[:, 1:3] - 14)))))
            max_cents_delta = max(max_cents_delta, float(np.max(abs(target[:, 3:] - base[:, 3:]))))
        current = [r for r in trajectories if int(r["centre_ms"]) == centre]
        default = next(r for r in current if float(r["depth"]) == float(r["requested_rate_hz"]) == .5)
        extremes = next(r for r in current if float(r["depth"]) == 1. and float(r["requested_rate_hz"]) == 5.)
        wet_ms = [float(r[p]) for r in cohort for p in ("wet_l_ms", "wet_r_ms")]
        ripple = [float(r[p]) for r in cohort for p in ("spectral_p90_p10_l_db", "spectral_p90_p10_r_db")]
        summary[centre] = dict(
            energy_spread_ms=median(float(r["energy_spread_ms"]) for r in cohort),
            late_energy_percent=mean(float(r["energy_after_12_ms_percent"]) for r in cohort),
            wet_energy_percent=mean(float(r["secondary_energy_percent"]) for r in cohort),
            observed_tap_ms=[min(wet_ms), max(wet_ms)],
            wet_lr_max_ms=float(default["wet_lr_max_ms"]),
            default_pitch_cents=[float(default[key]) for key in ("min_cents", "max_cents")],
            extreme_pitch_cents=[float(extremes[key]) for key in ("min_cents", "max_cents")],
            pitch_max_difference_from_14_cents=max_cents_delta,
            centred_delay_max_difference_from_14_ms=max_delay_delta,
            median_spectral_ripple_db=median(ripple),
            side_mid_delta_range_db=[min(deltas["k_side_mid_db"]), max(deltas["k_side_mid_db"])],
            correlation_delta_range=[min(deltas["correlation"]), max(deltas["correlation"])],
            fold_down_level_delta_range_db=[min(deltas["mid_gain_db"]), max(deltas["mid_gain_db"])],
            cpu_ms=ids["cpu_process_ms_per_four_second_render"][str(centre)]["median"],
        )
    (evidence / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    lines = [
        "| Hosted VST3 metric | 14 ms | 9 ms | 8 ms |",
        "|---|---:|---:|---:|",
    ]
    for title, key, digits in (
        ("Median impulse spread (ms)", "energy_spread_ms", 2),
        ("Observed wet peak times (ms)", "observed_tap_ms", 2),
        ("Mean energy in wet arrivals (%)", "wet_energy_percent", 2),
        ("Mean energy at or after 12 ms (%)", "late_energy_percent", 2),
        ("Maximum simultaneous wet L/R tap difference (ms)", "wet_lr_max_ms", 3),
        ("Default pitch range (cents)", "default_pitch_cents", 2),
        ("Pitch range at Rate 5 Hz, Depth 100% (cents)", "extreme_pitch_cents", 2),
        ("Maximum sampled pitch difference vs 14 ms (cents)", "pitch_max_difference_from_14_cents", 3),
        ("Median impulse-spectrum 90th–10th percentile (dB)", "median_spectral_ripple_db", 2),
        ("K-weighted Side/Mid difference vs 14 ms across five clips (dB)", "side_mid_delta_range_db", 2),
        ("Stereo correlation difference vs 14 ms across five clips", "correlation_delta_range", 3),
        ("Mono fold-down RMS difference vs 14 ms across five clips (dB)", "fold_down_level_delta_range_db", 2),
        ("Median local process CPU time per 4 s clip (ms)", "cpu_ms", 2),
    ):
        values = []
        for centre in CENTRES:
            value = summary[centre][key]
            values.append(bounds(value, digits) if isinstance(value, list) else f"{value:.{digits}f}")
        lines.append(f"| {title} | {' | '.join(values)} |")
    toc.write_text("\n".join(lines) + "\n")
    print(toc.read_text(), end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--table", type=Path, required=True)
    args = parser.parse_args()
    summarize(args.evidence, args.table)
