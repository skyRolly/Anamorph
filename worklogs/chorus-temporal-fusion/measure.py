#!/usr/bin/env python3
"""Generate stimuli and analyze real ChorusEngine, AnamorphEngine and processor captures."""
import argparse
import csv
from dataclasses import asdict, dataclass, replace
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import signal

SR = 48000
OUTPUT_DTYPE = "<f4"
AMOUNTS = (0, .1, .25, .5, .75, .9, 1)
DEPTHS = (0, .25, .5, .75, 1)
RATES = (.05, .15, .5, 1, 2, 5)
RANDOM_SEED = 20261201
PHASES = tuple(.27 + i * .125 for i in range(16))
IMPULSE = .25
FIELDS = ("name", "layer", "file", "sr", "block", "channels", "amount", "depth", "rate",
          "mix", "os", "ms", "bands", "width", "drive", "mono", "event", "event_at")


@dataclass
class Case:
    name: str
    layer: str = "leaf"
    stimulus: str = "impulse"
    sr: int = SR
    block: int = 128
    channels: int = 1
    amount: float = .5
    depth: float = .5
    rate: float = .5
    mix: float = 1
    os: int = 0
    ms: int = 0
    bands: int = 0
    width: float = 1
    drive: float = 0
    mono: int = 0
    event: str = "-"
    event_at: int = 0

    def row(self, file):
        data = dict(asdict(self), file=file)
        return "\t".join(str(data[f]) for f in FIELDS)


def inputs(c):
    fs = c.sr
    seconds = {
        "impulse": 2.25, "band_pulse": 2.25, "stereo": 2.25, "noise": 3.6,
        "tone": 3.6, "ramp": 2.6, "ramp_slow": 22, "sweep": .78, "arm": .78, "cold": .08,
    }[c.stimulus]
    n = np.arange(round(seconds * fs))
    t = n / fs
    x = np.zeros((len(t), 2))
    if c.stimulus in ("impulse", "band_pulse", "stereo"):
        for j, pos in enumerate(positions(c)):
            if c.stimulus == "band_pulse":
                radius = round(.001 * fs)
                nn = np.arange(-radius, radius + 1)
                x[pos + nn, :] = (IMPULSE * np.sinc(2 * 9000 * nn / fs)
                                    * np.hanning(len(nn)))[:, None]
            elif c.stimulus == "stereo":
                x[pos, 0] = IMPULSE
                x[pos + round(.0025 * fs), 1] = (-.5 if j % 2 else 1) * IMPULSE
            else:
                x[pos, :] = IMPULSE
    elif c.stimulus == "noise":
        rng = np.random.default_rng(RANDOM_SEED)
        white = rng.standard_normal(len(t))
        f = np.fft.rfftfreq(len(t), 1 / fs)
        pink = np.fft.irfft(np.fft.rfft(white) / np.sqrt(np.maximum(f, 25)), len(t))
        x[:, 0] = .045 * (pink / np.std(pink)) + .02 * white
        x[:, 1] = .7 * x[:, 0] + .04 * rng.standard_normal(len(t))
    elif c.stimulus == "tone":
        x[:] = (.20 * np.sin(2*np.pi*997*t))[:, None]
    elif c.stimulus in ("ramp", "ramp_slow"):
        x[:] = (.5 * (n % ramp_period(fs)) / ramp_period(fs))[:, None]
    elif c.stimulus == "arm":
        # Single pulse recorded seven ms before the re-engage, inside the delay history.
        x[c.event_at - round(.007 * fs), :] = IMPULSE
    elif c.stimulus == "cold":
        x[0, :] = IMPULSE
    else:
        x[:, 0] = .16 * np.sin(2*np.pi*437*t) + .05 * np.sin(2*np.pi*983*t)
        x[:, 1] = .12 * np.sin(2*np.pi*443*t + .2) + .05 * np.sin(2*np.pi*991*t)
    return x.astype(OUTPUT_DTYPE)


def positions(c):
    return [round(pos * c.sr) for pos in PHASES]


def ramp_period(sr):
    return 1 << int(np.ceil(np.log2(.085 * sr)))


def cases():
    leaf = [Case(f"a{round(a*100):03d}", amount=a) for a in AMOUNTS]
    leaf += [Case(f"depth-{round(d*100):03d}", depth=d) for d in DEPTHS]
    leaf += [Case("frozen", rate=0), Case("frozen-a25", rate=0, amount=.25),
             Case("frozen-full", rate=0, amount=1), Case("band", stimulus="band_pulse"),
             Case("lr-stereo", stimulus="stereo", channels=2),
             Case("cold", stimulus="cold"), Case("unsnapped", stimulus="cold", event="unsnapped"),
             Case("armed", stimulus="arm", amount=0, event="arm", event_at=24064)]
    for sr, block in ((44100, 32), (48000, 64), (96000, 256), (192000, 512)):
        for depth, rate in ((0, .05), (.5, .5), (1, 5)):
            leaf.append(Case(f"grid-{sr}-{block}-{rate}", sr=sr, block=block, depth=depth, rate=rate))
    for amount in AMOUNTS:
        leaf.append(Case(f"noise-{round(amount*100):03d}", stimulus="noise", amount=amount))
        leaf.append(Case(f"noise-st-{round(amount*100):03d}", stimulus="noise", channels=2,
                         amount=amount))
    for rate, depth in ((.5, .5), (2, .25), (5, 1)):
        leaf.append(Case(f"tone-{rate}", stimulus="tone", amount=1, depth=depth, rate=rate))
    for sr, block, rate, depth in ((48000, 32, .5, .5), (48000, 128, .5, .5),
                                    (48000, 512, .5, .5), (48000, 128, 2, .25),
                                    (48000, 128, 5, 1), (384000, 1024, .5, .5),
                                    (1536000, 4096, .5, .5)):
        leaf.append(Case(f"ramp-{sr}-{block}-{rate}", stimulus="ramp", sr=sr, block=block,
                         amount=1, depth=depth, rate=rate))
    leaf.append(Case("ramp-slow", stimulus="ramp_slow", amount=1, rate=.05, depth=0))
    for event in ("depth-step", "rate-step", "rate-ramp"):
        leaf.append(Case(f"auto-{event}", stimulus="ramp", amount=1, depth=0 if event == "depth-step" else 1,
                         event=event, event_at=24064))
    leaf += [Case("ramp-auto-depth-reference", stimulus="ramp", amount=1, depth=0),
             Case("ramp-auto-rate-reference", stimulus="ramp", amount=1, depth=1),
             Case("noise-depth-zero", stimulus="noise", depth=0),
             Case("dimensional", event="dimensional")]

    full = []
    for layer in ("engine", "processor"):
        for a, m in [(a, 1) for a in AMOUNTS] + [(1, m) for m in (0, .25, .5, .75)]:
            full.append(Case(f"{layer}-a{round(100*a):03d}-m{round(100*m):03d}", layer, amount=a, mix=m))
        full.append(Case(f"{layer}-equal-product", layer, amount=.75, mix=2/3))
        for os in (1, 2, 3):
            suffix = f"{layer}-os{os}"
            for a, m, route in ((.5, 1, "half"), (1, .5, "global-half"), (.5, 0, "dry"), (0, 1, "amount-zero")):
                full.append(Case(f"{suffix}-{route}", layer, amount=a, mix=m, os=os))
        for name, kw in (
            ("wide", dict(width=1.55)), ("mono-maker", dict(mono=1)), ("drive", dict(drive=12)),
            ("multiband", dict(bands=4)), ("multiband-mix", dict(bands=4, mix=.5)),
            ("multiband-dry", dict(bands=4, mix=0)), ("three-band-wide", dict(bands=3, mix=.5)),
            ("ms-mono", dict(ms=1)), ("stereo", dict(stimulus="stereo", channels=2)),
            ("ms-stereo", dict(stimulus="stereo", channels=2, ms=1)),
            ("default", dict(stimulus="stereo", channels=2, event="factory", amount=0)),
            ("dimensional", dict(event="dimensional")),
            ("short-block", dict(sr=44100, block=32)), ("hi-rate", dict(sr=96000, block=64, os=2)),
            ("hi-rate-8x", dict(sr=192000, block=512, os=3, rate=5, depth=1)),
        ):
            full.append(Case(f"{layer}-{name}", layer, **kw))
    for event in ("reset", "transport", "arm", "switch", "os-switch", "mix-down", "-"):
        full.append(Case(f"transition-{event}", "processor", stimulus="arm" if event == "arm" else "sweep",
                         channels=2, amount=0 if event == "arm" else .5,
                         os=1 if event == "os-switch" else 0, event=event, event_at=24064))

    full.append(Case("transition-os-reference", "processor", stimulus="sweep", channels=2, os=1,
                     event_at=24064))

    history = [replace(c) for c in leaf if c.name in ("a000", "a025", "a050", "a100",
                         "depth-000", "grid-192000-512-5", "band", "cold", "unsnapped", "noise-050",
                         "tone-0.5", "lr-stereo")]
    return {"head": leaf, "full": full, "history": history}


def prepare(work):
    source = work / "inputs"
    source.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for group, rows in cases().items():
        lines = []
        for c in rows:
            # Most cases share audio, so re-use exact stimulus bytes.
            fname = f"{c.stimulus}-{c.sr}-{c.event_at if c.stimulus == 'arm' else 0}.f32"
            target = source / fname
            if not target.exists():
                inputs(c).tofile(target)
            lines.append(c.row(target))
        (work / f"{group}.tsv").write_text("\n".join(lines) + "\n")
        manifest[group] = [asdict(c) for c in rows]
    (work / "scenarios.json").write_text(json.dumps(manifest, indent=2) + "\n")


def db(value):
    return 10 * np.log10(max(float(value), 1e-30))


def raw_capture(work, group, c):
    y = np.fromfile(work / group / (c.name + ".f32"), dtype=OUTPUT_DTYPE).reshape(-1, 2)
    if not len(y) or not np.isfinite(y).all():
        raise ValueError(f"Missing or invalid capture {group}/{c.name}")
    return y


def temporal_row(c, y, pos, latency):
    radius = round(.065 * c.sr)
    lead = round(.002*c.sr) if c.stimulus == "band_pulse" else 0
    after = y[pos-lead:pos + radius].astype(float)
    time = (np.arange(len(after)) - lead) / c.sr * 1000
    power = after ** 2
    channel_energy = power.sum(axis=0)
    direct = time < 6
    wet = (time > 7.5) & (time <= 24)
    mid = after.mean(axis=1)
    side = (after[:, 0] - after[:, 1]) / 2
    total = power.sum()
    centroid = float((time @ power.sum(axis=1)) / max(total, 1e-30))
    data = {
        "pos_s": pos / c.sr, "pdc_samples": latency,
        "direct_l": float(after[latency + lead, 0]), "direct_r": float(after[latency + lead, 1]),
        "early_energy": float(power[direct].sum()), "late_energy": float(power[wet].sum()),
        "late_over_early_db": db(power[wet].sum() / max(power[direct].sum(), 1e-30)),
        "time_centroid_ms": centroid,
        "time_std_ms": float(np.sqrt(((time - centroid)**2 @ power.sum(axis=1)) / max(total, 1e-30))),
        "side_over_mid_db": db((side @ side) / max(mid @ mid, 1e-30)),
    }
    for k, ch in enumerate("lr"):
        w = power[wet, k]
        data[f"wet_peak_{ch}_ms"] = float(time[wet][np.argmax(w)]) if w.max() > 1e-8 else None
        data[f"wet_centroid_{ch}_ms"] = float(time[wet] @ w / w.sum()) if w.max() > 1e-8 else None
        data[f"late_fraction_{ch}"] = float(w.sum() / max(channel_energy[k], 1e-30))
        data[f"wet_peak_{ch}"] = float(np.max(np.abs(after[wet, k])))
    return data


def sound_stats(y, x):
    l, r = y.T
    mid = (l + r) / 2
    side = (l - r) / 2
    xmid = x.mean(axis=1)
    return {
        "correlation": float(np.corrcoef(l, r)[0, 1]),
        "side_over_mid_db": db(np.mean(side**2) / max(np.mean(mid**2), 1e-30)),
        "mid_residual_db": db(np.mean((mid - xmid)**2) / np.mean(xmid**2)),
        "mid_gain_db": db(np.mean(mid**2) / np.mean(xmid**2)),
        "rms_dbfs": db(np.mean(y**2)), "peak_dbfs": db(np.max(y**2)),
    }


def pitch(c, y, x):
    n = np.arange(len(y))
    period = ramp_period(c.sr)
    # For a mathematical ramp, linear interpolation is exact. Omit its reset
    # discontinuities and use a 1 ms secant to suppress float-coordinate noise.
    delay = (x[:, :1].astype(float) - y) * (2 * period)
    step = round(.001 * c.sr)
    i = np.arange(step, len(y) - step)
    keep = ((n[i] % period > .022*c.sr + step) &
            (n[i] % period < period - step) & (n[i] > .030*c.sr))
    i = i[keep]
    slope = (delay[i + step] - delay[i - step]) / (2 * step)
    cents = 1200 * np.log2(1 - slope)
    phase = np.unwrap(np.arctan2(delay[i, 0] - .014*c.sr, delay[i, 1] - .014*c.sr))
    duration = (i[-1] - i[0]) / c.sr
    dms = delay[i] * (1000 / c.sr)
    out = {
        "delay_min_ms": dms.min(axis=0).tolist(), "delay_max_ms": dms.max(axis=0).tolist(),
        "wet_lr_max_separation_ms": float(np.max(abs(dms[:, 0] - dms[:, 1]))),
        "slope_min": slope.min(axis=0).tolist(), "slope_max": slope.max(axis=0).tolist(),
        "min_cents": cents.min(axis=0).tolist(), "max_cents": cents.max(axis=0).tolist(),
        "rms_cents": np.sqrt(np.mean(cents*cents, axis=0)).tolist(),
        "lr_max_divergence_cents": float(np.max(abs(cents[:, 0] - cents[:, 1]))),
        "lr_rms_divergence_cents": float(np.sqrt(np.mean((cents[:, 0] - cents[:, 1]) ** 2))),
        "mean_lfo_rate_hz": float((phase[-1] - phase[0]) / (2*np.pi*duration)),
    }
    if c.event in ("depth-step", "rate-step", "rate-ramp"):
        for duration_s in (.005, .015, .050, .200):
            active = (i >= c.event_at) & (i < c.event_at + duration_s*c.sr)
            out[f"{1000*duration_s:g}ms_max_abs_cents"] = float(np.max(np.abs(cents[active])))
    # Keep a <=1 ms raw witness and the local slope in each retained frame.
    every = max(1, c.sr // 2000)
    raw = np.column_stack((i[::every] / c.sr, dms[::every], cents[::every]))
    return out, raw


def spectrum(c, y):
    seg = y[round(1*c.sr):round(3*c.sr), 0]
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) / (.20 * len(seg) / 4)
    peak_ids = signal.find_peaks(spec)[0]
    largest = peak_ids[np.argsort(spec[peak_ids])[-12:][::-1]]
    return [[float(k / 2), db(spec[k]**2)] for k in largest]


def analyze(work, out):
    out.mkdir(parents=True, exist_ok=True)
    manifests = cases()
    captures = [("head", manifests["head"])]
    captures += [(history, manifests["history"]) for history in ("original", "v02", "pre-recurrence", "recurrence")]
    captures += [("full", manifests["full"])]
    if (work / "vst3").is_dir():
        captures += [("vst3", vst3_cases())]
    pdc = {}
    for group in ("full", "vst3"):
        path = work / f"{group}-latency.tsv"
        if path.exists():
            for line in path.read_text().splitlines():
                fields = line.split("\t")
                if len(fields) == 3:
                    pdc[fields[0]] = [int(fields[1]), int(fields[2])]
    raw, stats, impulse_rows, hashes = {}, {}, [], {}
    for group, rows in captures:
        for c in rows:
            name = group + "/" + c.name
            y = raw_capture(work, group, c)
            x = inputs(c)
            assert x.shape == y.shape
            if c.channels == 1:
                x[:, 1] = x[:, 0]
            hashes[name] = hashlib.sha256(y.tobytes()).hexdigest()
            delays = pdc.get(c.name, [0, 0])
            if c.stimulus in ("impulse", "stereo", "band_pulse"):
                radius = round(.065 * c.sr)
                for j, pos in enumerate(positions(c)):
                    impulse_rows.append(dict(case=name, pulse=j, sr=c.sr, **temporal_row(c, y, pos, delays[0])))
                lead = round(.002*c.sr) if c.stimulus == "band_pulse" else 0
                raw[name] = np.stack([y[pos-lead:pos + radius] for pos in positions(c)])
                oracle = np.zeros_like(x)
                if delays[0] == 0:
                    oracle[:] = x
                else:
                    oracle[delays[0]:] = x[:-delays[0]]
                stats[name] = {"max_abs_vs_delayed_dry": float(np.max(np.abs(y-oracle))),
                               "dry_exact": bool(np.array_equal(y, oracle)),
                               "latency_before_after_samples": delays}
            elif c.stimulus in ("ramp", "ramp_slow"):
                stats[name], raw[name] = pitch(c, y, x)
            elif c.stimulus == "tone":
                stats[name] = {"spectral_peaks_left_hz_db_vs_input": spectrum(c, y)}
                raw[name] = y[c.sr:c.sr + 8192]
            elif c.stimulus == "noise":
                slice_ = slice(c.sr // 3, 3*c.sr)
                stats[name] = sound_stats(y[slice_], x[slice_])
                raw[name] = y[c.sr:c.sr + 4096]
            else:
                segment = y if c.stimulus == "cold" else y[c.event_at-512:c.event_at + round(.12*c.sr)]
                raw[name] = segment
                stats[name] = {"peak": float(np.max(np.abs(segment))),
                               "worst_step": float(np.max(np.abs(np.diff(segment, axis=0)))),
                               "onset": segment[0].tolist(), "latency_before_after_samples": delays}

    # Exact path comparisons are scoped per setting, after aligning channel count
    # and using equivalent processor parameter values. Both sides saw identical input.
    by_name = {c.name: c for c in manifests["full"]}
    def maxdiff(left, right):
        return float(np.max(np.abs(left - right)))

    comparisons = {}
    for layer in ("engine", "processor"):
        for os in range(4):
            half = f"{layer}-a050-m100" if not os else f"{layer}-os{os}-half"
            other = f"{layer}-a100-m050" if not os else f"{layer}-os{os}-global-half"
            comparisons[f"{layer}-a05m1-vs-a1m05-os{os}"] = maxdiff(
                raw_capture(work, "full", by_name[half]), raw_capture(work, "full", by_name[other]))
        for os in (1, 2, 3):
            suffix = f"{layer}-os{os}-"
            a = raw_capture(work, "full", by_name[suffix + "half"]).astype(float)
            b = raw_capture(work, "full", by_name[suffix + "global-half"]).astype(float)
            u = raw_capture(work, "full", by_name[suffix + "amount-zero"]).astype(float)
            x = raw_capture(work, "full", by_name[suffix + "dry"]).astype(float)
            comparisons[f"{layer}-os{os}-extra-dry-vs-model"] = maxdiff(a - b, .5*(u - x))
        for suffix in ("a000-m100", "a050-m100", "a100-m100", "a100-m000",
                       "os1-half", "os2-half", "os3-half", "os3-dry", "ms-stereo", "multiband",
                       "default", "dimensional"):
            comparisons[f"processor-vs-engine-{suffix}"] = maxdiff(
                raw_capture(work, "full", by_name["engine-" + suffix]),
                raw_capture(work, "full", by_name["processor-" + suffix]))
    for revision in ("original", "v02", "pre-recurrence", "recurrence"):
        for c in manifests["history"]:
            first = c.sr // 4 if c.stimulus != "cold" else 0
            comparisons[f"{revision}-vs-head-{c.name}"] = maxdiff(
                raw_capture(work, revision, c)[first:], raw_capture(work, "head", c)[first:])
    for event in ("reset", "transport", "switch", "os-switch", "mix-down"):
        active = raw_capture(work, "full", by_name["transition-" + event])
        control = "transition-os-reference" if event == "os-switch" else "transition--"
        reference = raw_capture(work, "full", by_name[control])
        comparisons[f"processor-{event}-vs-no-event-before"] = maxdiff(active[:24064], reference[:24064])
        comparisons[f"processor-{event}-vs-no-event-after"] = maxdiff(active[24064:], reference[24064:])
    if (work / "vst3").is_dir():
        for c in vst3_cases():
            other = c.name.replace("vst3", "processor")
            if other in by_name:
                comparisons[f"vst3-vs-{other}"] = maxdiff(
                    raw_capture(work, "vst3", c), raw_capture(work, "full", by_name[other]))
    with (out / "baseline-impulses.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(impulse_rows[0]))
        writer.writeheader()
        writer.writerows(impulse_rows)
    info = {"numpy": np.__version__, "pre_roll_first_impulse_s": PHASES[0],
            "full_capture_sha256": hashes, "cases": stats, "max_abs_differences": comparisons}
    (out / "baseline-metrics.json").write_text(json.dumps(info, indent=2, allow_nan=False) + "\n")
    np.savez_compressed(out / "baseline-witnesses.npz", **raw)
    (out / "scenarios.json").write_bytes((work / "scenarios.json").read_bytes())


def vst3_cases():
    return [replace(c, name=c.name.replace("processor", "vst3"), layer="vst3")
            for c in cases()["full"] if c.layer == "processor"
            and c.name in ("processor-a000-m100", "processor-a025-m100", "processor-a050-m100",
                           "processor-a075-m100", "processor-a100-m100", "processor-a100-m000",
                           "processor-a100-m050", "processor-stereo", "processor-ms-stereo",
                           "processor-multiband-mix", "processor-wide")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("action", choices=("prepare", "analyze"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.work.resolve())
    else:
        if args.out is None:
            parser.error("analyze needs --out")
        analyze(args.work.resolve(), args.out)


if __name__ == "__main__":
    main()
