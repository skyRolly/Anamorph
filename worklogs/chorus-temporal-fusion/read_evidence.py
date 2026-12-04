#!/usr/bin/env python3
"""Check the decisive waveform controls and draw a compact measurement figure."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

LAB = Path(__file__).resolve().parent


def rows(file):
    with (LAB / file).open() as stream:
        return list(csv.DictReader(stream))


def inspect_baseline(impulses):
    data = json.loads((LAB / "baseline-metrics.json").read_text())
    metrics = data["cases"]
    diff = data["max_abs_differences"]
    assert len(metrics) == 209, "incomplete capture manifest"
    assert metrics["full/processor-default"]["dry_exact"]
    assert metrics["full/processor-a000-m100"]["dry_exact"]
    assert metrics["full/processor-a100-m000"]["dry_exact"]
    assert diff["processor-a05m1-vs-a1m05-os0"] == 0
    for os, latency in ((1,4), (2,6), (3,6)):
        assert metrics[f"full/processor-os{os}-dry"]["latency_before_after_samples"] == [latency]*2
        assert metrics[f"full/processor-os{os}-dry"]["dry_exact"]
        assert not metrics[f"full/processor-os{os}-amount-zero"]["dry_exact"]
        assert diff[f"processor-vs-engine-os{os}-half"] == 0
        assert diff[f"processor-a05m1-vs-a1m05-os{os}"] > .05
        assert diff[f"processor-os{os}-extra-dry-vs-model"] < 1e-8
    vst = [v for k, v in diff.items() if k.startswith("vst3-vs-processor")]
    assert len(vst) == 11 and not any(vst)
    assert diff["processor-transport-vs-no-event-after"] == 0
    assert diff["processor-reset-vs-no-event-after"] > .1
    assert diff["processor-os-switch-vs-no-event-before"] == 0
    assert metrics["full/transition-os-switch"]["latency_before_after_samples"] == [4, 6]
    for era in ("head", "original", "v02", "pre-recurrence", "recurrence"):
        found = [r for r in impulses if r["case"] == era + "/a050"]
        assert len(found) == 16
        assert all(10.45 < float(r["wet_peak_l_ms"]) < 17.55 for r in found)
        assert all(.124 < float(r["direct_l"]) < .126 for r in found)
    direct, left_delay, right_delay = (.125, 14, 17.5)
    with np.load(LAB / "baseline-witnesses.npz") as data:
        original = data["head/frozen"][0]
        theoretical = np.zeros_like(original)
        theoretical[0, :] = direct
        theoretical[round(left_delay * 48), 0] = direct
        theoretical[round(right_delay * 48), 1] = direct
        assert np.array_equal(original, theoretical)
        leaf, engine = data["head/a050"], data["full/engine-a050-m100"]
        # Ring index magnitude changes one-half-ULP read rounding. The leaf
        # allocates for 1x while the engine always reserves the 8x ring.
        tolerance = .125 * (np.spacing(np.float32(16384)) + np.spacing(np.float32(2048))) / 2
        assert np.max(abs(leaf - engine)) <= tolerance
        assert np.array_equal(engine, data["vst3/vst3-a050-m100"])
        assert np.count_nonzero(data["head/a100"][:, 0, :]) == 0
        assert np.max(abs(data["head/a100"])) > .15
        assert np.max(abs(data["head/armed"][512:])) > .02
        y = data["vst3/vst3-a050-m100"][12]
    return y


def inspect_models(pulses):
    with np.load(LAB / "candidate-witnesses.npz") as data:
        baseline, short = data["baseline-14"], data["centre-9"]
        assert np.allclose(data["equal-power"], baseline * np.sqrt(2), rtol=0, atol=1e-15)
        assert np.array_equal(baseline[:, 0], short[:, 0])
        shift = 240  # 5 ms at 48 kHz; direct arrival excluded.
        assert not np.any(baseline[:, 1:1+shift])
        assert np.allclose(baseline[:, 1+shift:], short[:, 1:-shift], rtol=0, atol=1e-11)
        # Negative control for the mono result rehearses the proposed exact-null oracle.
        assert not np.array_equal(baseline.mean(axis=2), data["mid-difference"].mean(axis=2))
        expected = np.zeros(baseline.shape[:2])
        expected[:, 0] = 1
        assert np.allclose(data["mid-difference"].mean(axis=2), expected, atol=1e-15)
    def median(variant):
        values = [float(r["std_ms"]) for r in pulses if r["design"] == variant]
        assert len(values) == 16
        return np.median(values)
    assert .65 < median("centre-9") / median("baseline-14") < .68
    a = json.loads((LAB / "automation.json").read_text())
    assert a["dynamic-depth-one-pole"]["nonforward_channel_samples"] > 0
    assert a["rate-cap-independent-slew"]["nonforward_channel_samples"] == 0
    bounds = [float(r["max_slope"]) for r in rows("pitch-grid.csv") if r["mapping"] == "rate-cap"]
    assert max(bounds) < .035


def draw(y, pulse, pitch):
    colour = "#147b81"
    accent = "#ad542a"
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.1), layout="constrained")
    fig.suptitle("Anamorph Chorus timing and pitch", fontsize=17, weight="bold")
    a, b, c = axes
    for ch, name, series_colour in ((0, "Left", colour), (1, "Right", accent)):
        idx = np.flatnonzero(y[:, ch])
        if ch:
            idx = idx[idx != 0]  # the coincident direct arrival is shown once
        x_coord = idx / 48
        a.vlines(x_coord, 0, y[idx, ch], color=series_colour, lw=2, label=name)
        a.scatter(x_coord, y[idx, ch], s=16, color=series_colour, zorder=4)
    a.set_xlim(-.65, 21)
    a.set_ylim(0, .147)
    a.set_xticks([0, 5, 10, 15, 20])
    a.set(title="Hosted VST3 · Amount 50%", xlabel="Time from input impulse (ms)", ylabel="Amplitude")
    a.annotate("Direct, both channels", (0, .125), xytext=(2, .133), fontsize=9)
    a.legend(frameon=False, loc="upper right")

    centres = [5, 6, 7, 8, 9, 10, 12, 14]
    data = [[float(r["std_ms"]) for r in pulse if r["design"] == (
        "baseline-14" if d == 14 else f"centre-{d}")] for d in centres]
    med, low, high = (np.percentile(data, q, axis=1) for q in (50, 10, 90))
    b.fill_between(centres, low, high, color=colour, alpha=.15, label="10th–90th percentiles")
    b.plot(centres, med, ".-", color=colour, label="Median")
    b.scatter([9, 14], [med[4], med[-1]], s=40, color=accent, zorder=3)
    b.set(title="Fixed centre sweep · offline",
          xlabel="Centre delay (ms)", ylabel="Impulse energy spread (ms)")
    b.set_xticks(centres)
    b.legend(frameon=False, loc="upper left", fontsize=8)

    for name, label, ink in (("fixed", "Current mapping", accent), ("rate-cap", "Example cap", colour)):
        data = [r for r in pitch if r["mapping"] == name and float(r["depth"]) == 1]
        c.plot([float(r["rate"]) for r in data], [-float(r["min_cents"]) for r in data],
               ".-", color=ink, label=label)
    c.set(title="Full Depth · analytical", xlabel="Rate (Hz)",
          ylabel="Maximum downward pitch (cents)")
    c.set_xscale("log")
    c.set_xticks([.05, .15, .5, 1, 2, 5], labels=["0.05", "0.15", "0.5", "1", "2", "5"])
    c.legend(frameon=False, loc="upper left", fontsize=8)
    for ax in axes:
        ax.grid(axis="y", alpha=.22)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    fig.savefig(LAB / "timing-and-pitch.png", dpi=160)
    plt.close(fig)


def main():
    impulse = rows("baseline-impulses.csv")
    pulse = rows("candidate-pulses.csv")
    y = inspect_baseline(impulse)
    inspect_models(pulse)
    draw(y, pulse, rows("pitch-grid.csv"))
    print("Independent arrival, endpoint, route, and model controls matched.")


if __name__ == "__main__":
    main()
