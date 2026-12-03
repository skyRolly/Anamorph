#!/usr/bin/env python3
"""Measure and render the three real Anamorph VST3 bundles with a common host."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import random
from statistics import median
import time
import wave
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import pedalboard
import scipy

from measure import Case, SR, db, inputs, positions, ramp_period, sound_stats
from models import k_power, match, stimuli, write_csv

BLOCK = 128
CENTRES = (14, 9, 8)


def opened(bundle, amount, depth, rate, mix=1., ms=0.):
    plugin = pedalboard.load_plugin(str(bundle.resolve()))
    plugin.widen_algorithm = "Chorus"
    raw = {
        "advanced_mode": 1., "amount": amount, "chorus_depth": depth,
        "chorus_rate": ((rate - .05) / 4.95) ** .4, "mix": mix, "width": .5,
        "m_s_mode": ms, "multiband_enable": 0.,
    }
    for name, value in raw.items():
        plugin.parameters[name].raw_value = value
        got = plugin.parameters[name].raw_value
        if abs(got - value) > 1e-4:
            raise ValueError(f"{bundle}: {name} readback {got}, expected {value}")
    return plugin


def render(plugin, source, reset=True):
    x = np.ascontiguousarray(source.T, dtype=np.float32)
    y = plugin.process(x, sample_rate=SR, buffer_size=BLOCK, reset=reset)
    if y.shape != x.shape or not np.isfinite(y).all():
        raise ValueError(f"Bad render: expected {x.shape}, got {y.shape}")
    return np.array(y.T, dtype=np.float64)


def impulse_stats(witness, ms):
    direct = np.abs(ms) <= .8
    wet = (ms >= 1.25) & (ms <= 24)
    late = ms >= 12
    power = np.sum(witness**2, axis=1)
    direct_power, wet_power = power[direct].sum(), power[wet].sum()
    if direct_power <= 0 or wet_power <= 0 or power[~(direct | wet)].sum() > 1e-10:
        raise ValueError("Impulse does not separate cleanly into the direct and wet windows")

    direct_ms = ms[direct][np.argmax(witness[direct]**2, axis=0)]
    wet_ms = ms[wet][np.argmax(witness[wet]**2, axis=0)]
    mean_ms = power @ ms / power.sum()
    h = np.abs(np.fft.rfft(witness, n=16384, axis=0)) / .25
    in_band = (np.fft.rfftfreq(16384, 1 / SR) >= 125) & (np.fft.rfftfreq(16384, 1 / SR) <= 10000)
    ripple = np.diff(np.percentile(20 * np.log10(np.maximum(h[in_band], 1e-12)), [10, 90], axis=0), axis=0)[0]
    return dict(
        direct_l_ms=float(direct_ms[0]), direct_r_ms=float(direct_ms[1]),
        direct_l_peak=float(np.max(np.abs(witness[direct, 0]))),
        direct_r_peak=float(np.max(np.abs(witness[direct, 1]))),
        wet_l_ms=float(wet_ms[0]), wet_r_ms=float(wet_ms[1]),
        wet_lr_ms=float(abs(wet_ms[0] - wet_ms[1])),
        energy_spread_ms=float(np.sqrt(power @ (ms - mean_ms)**2 / power.sum())),
        secondary_energy_percent=float(100 * wet_power / power.sum()),
        energy_after_12_ms_percent=float(100 * power[late].sum() / power.sum()),
        spectral_p90_p10_l_db=float(ripple[0]), spectral_p90_p10_r_db=float(ripple[1]),
    )


def ramp_stats(c, x, y):
    n = np.arange(len(y))
    period = ramp_period(SR)
    step = round(.001 * SR)
    phase_in_ramp = n % period
    # Exclude the ramp resets and initial state change. Same 2 ms centered
    # slope measurement and phase sample positions for all three binaries.
    i = n[(n > round(.26 * SR)) & (n < len(y) - step) &
          (phase_in_ramp > .023 * SR) & (phase_in_ramp < period - step)]
    samples = (x[:, :1].astype(float) - y) * (2 * period)
    ratio = 1 - (samples[i + step] - samples[i - step]) / (2 * step)
    if np.min(ratio) <= 0:
        raise ValueError("Out-of-range read trajectory in full-wet control")
    cents = 1200 * np.log2(ratio)
    delay_ms = samples[i] * (1000 / SR)
    excursion = 1 + 5 * c.depth
    absolute = np.abs(delay_ms[:, 0] - delay_ms[:, 1])
    return dict(
        requested_rate_hz=c.rate, depth=c.depth,
        measured_min_delay_ms=float(delay_ms.min()), measured_max_delay_ms=float(delay_ms.max()),
        wet_lr_max_ms=float(absolute.max()), nominal_max_lr_ms=float(np.sqrt(2) * excursion),
        min_cents=float(cents.min()), max_cents=float(cents.max()),
        rms_cents=float(np.sqrt(np.mean(cents**2))),
        max_lr_cents=float(np.max(np.abs(cents[:, 0] - cents[:, 1]))),
    ), np.column_stack([i / SR, delay_ms, cents])[::24]


def write_wav(path, signal):
    path.parent.mkdir(parents=True, exist_ok=True)
    if np.max(np.abs(signal)) >= 1.0:
        raise ValueError(f"Clipping {path}")
    integers = np.rint(signal * 8388607).astype(np.int32).reshape(-1)
    packed = ((integers[:, None] >> [0, 8, 16]) & 255).astype(np.uint8)
    with wave.open(str(path), "wb") as wav:
        wav.setparams((2, 3, SR, len(signal), "NONE", "not compressed"))
        wav.writeframes(packed.tobytes())


def archive(tree, target):
    with ZipFile(target, "w", compression=ZIP_DEFLATED, compresslevel=3) as z:
        for path in sorted(tree.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(tree))


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def run(builds, evidence, audition):
    sources = stimuli()
    sources["stereo-ensemble"] = (sources["stereo-pad"] * .55 +
                                  sources["keys-pluck"] * [.8, .33] +
                                  sources["percussion"] * [.35, .78])
    core = ["percussion", "keys-pluck", "voice-like", "stereo-pad", "stereo-ensemble"]
    contexts = [(source, .5, .5) for source in core]
    contexts += [("percussion", .25, .5), ("percussion", .75, .5),
                 ("keys-pluck", .5, 1.), ("stereo-pad", .5, 1.)]

    pulses, trajectories, audio, manifests, blind_key, witness = [], [], [], [], [], {}
    metadata = dict(
        host=f"Spotify Pedalboard {pedalboard.__version__}", numpy=np.__version__,
        scipy=scipy.__version__, sample_rate_hz=SR, host_block_frames=BLOCK,
        bus="2->2 (dual-mono or stereo), primary LR, 0 dB Drive, Width 100%, OS Off, Multiband off",
        pulse_centres_s=[p / SR for p in positions(Case("impulses"))], builds={},
    )
    endpoint_controls = {}
    metadata["endpoint_controls"] = {}
    for centre, bundle in builds.items():
        metadata["builds"][centre] = {
            str(f.relative_to(bundle)): checksum(f)
            for f in sorted(bundle.rglob("*")) if f.is_file()
        }
        for depth in (0., .5, 1.):
            for amount in (.25, .5, .75):
                c = Case("impulse", depth=depth, amount=amount)
                x = inputs(c)
                y = render(opened(bundle, amount, depth, c.rate), x)
                frames = np.arange(-SR // 1000, 32 * SR // 1000)
                rows = y[np.asarray(positions(c))[:, None] + frames]
                witness[f"pulses_{centre}_{amount:g}_{depth:g}"] = rows.astype("<f4")
                for phase, row in enumerate(rows):
                    stats = impulse_stats(row, frames * (1000 / SR))
                    direct_gain = .25 * (1 - amount)
                    if any(abs(stats[f"direct_{ch}_peak"] - direct_gain) > 1e-6 for ch in ("l", "r")):
                        raise ValueError("Wrong direct impulse amplitude at intermediate Amount")
                    pulses.append(dict(
                        centre_ms=centre, amount=amount, depth=depth, phase_index=phase, **stats,
                    ))

        for depth, rate in ((0., .05), (.5, .5), (1., .5), (1., 5.)):
            c = Case("ramp", stimulus="ramp_slow" if rate == .05 else "ramp", depth=depth, rate=rate, amount=1.)
            x = inputs(c)
            y = render(opened(bundle, c.amount, depth, rate), x)
            stats, raw = ramp_stats(c, x, y)
            trajectories.append(dict(centre_ms=centre, **stats))
            witness[f"trajectory_{centre}_{depth:g}_{rate:g}"] = raw

        src = sources["stereo-ensemble"].astype(np.float32)
        controls = {
            "default": render(pedalboard.load_plugin(str(bundle.resolve())), src),
            "amount_zero": render(opened(bundle, 0., .5, .5), src),
            "mix_zero": render(opened(bundle, .75, .5, .5, mix=0.), src),
        }
        for name, y in controls.items():
            if centre == 14:
                endpoint_controls[name] = y
            elif not np.array_equal(y, endpoint_controls[name]):
                raise ValueError(f"{centre}: {name} waveform differs from the 14 ms build")
        metadata["endpoint_controls"][centre] = {
            name: dict(bit_exact_vs_14ms=True, max_abs_vs_input=float(np.max(np.abs(src - y))))
            for name, y in controls.items()
        }
        if not np.array_equal(controls["mix_zero"], src):
            raise ValueError(f"{centre}: neutral OS Off Mix=0 waveform differs from the input")


    rng = random.SystemRandom()
    for trial, (name, amount, depth) in enumerate(contexts, 1):
        x = sources[name]
        tag = f"{name}_A{int(amount * 100):02}_D{int(depth * 100):02}_R0.5"
        renders = {centre: render(opened(bundle, amount, depth, .5), x)
                   for centre, bundle in builds.items()}
        matched = {centre: match(y, renders[14], side=False) for centre, y in renders.items()}
        peak = max(np.max(np.abs(y)) for y in list(renders.values()) + [m[0] for m in matched.values()])
        headroom = min(1., .98 / peak)
        for centre, y in renders.items():
            matched_y, _, level_gain = matched[centre]
            powers = k_power(y)
            audio.append(dict(
                centre_ms=centre, source=name, amount=amount, depth=depth,
                k_side_mid_db=db(powers[1] / powers[0]), k_total_db=db(powers.sum()),
                level_matching_gain_db=db(level_gain**2), **sound_stats(y, x),
            ))
            for section, signal, trim in (
                ("original-level", y, 1.), ("level-matched", matched_y, level_gain),
            ):
                path = f"{section}/{tag}_{centre}ms.wav"
                write_wav(audition / "named" / path, headroom * signal)
                manifests.append(dict(
                    file=path, source=name, centre_ms=centre, amount=amount, depth=depth, rate_hz=.5,
                    matching_gain_db=db(trim**2), common_headroom_db=db(headroom**2),
                ))

        order = [9, 8]
        rng.shuffle(order)
        for blind_name, centre in zip(("A", "B"), order):
            path = f"trial-{trial:02}/{blind_name}.wav"
            write_wav(audition / "blind" / path, headroom * matched[centre][0])
            blind_key.append(dict(
                file=path, source=name, centre_ms=centre, amount=amount, depth=depth, rate_hz=.5,
            ))

    text = ["Both members of each trial use the same settings and source at matched K-weighted level.",
            "Blind key is a separate download. The filenames A and B are randomized per trial.",
            "Level 5 owner listening remains pending.", ""]
    text += [f"Trial {i:02}  {name}  Amount {a:.0%}  Depth {d:.0%}  Rate 0.5 Hz"
             for i, (name, a, d) in enumerate(contexts, 1)]
    (audition / "blind" / "LISTEN.txt").write_text("\n".join(text) + "\n")
    write_csv(audition / "named" / "settings-and-gains.csv", manifests)
    write_csv(audition / "Anamorph-Chorus-Blind-Key.csv", blind_key)
    archive(audition / "blind", audition / "Anamorph-Chorus-Blind-AB.zip")
    archive(audition / "named", audition / "Anamorph-Chorus-Labeled-WAVs.zip")

    # Repeated calls over the same noise fixture and interleaved order. This
    # includes host and Python copy overhead and is a local CPU smoke comparison.
    x = sources["noise"]
    plugins = {centre: opened(bundle, .5, .5, .5) for centre, bundle in builds.items()}
    for plugin in plugins.values():
        render(plugin, x)
    cpu = {centre: [] for centre in builds}
    for trial in range(18):
        for centre in CENTRES[trial % 3:] + CENTRES[:trial % 3]:
            start = time.process_time_ns()
            render(plugins[centre], x, reset=False)
            cpu[centre].append((time.process_time_ns() - start) / 1e6)
    metadata["cpu_process_ms_per_four_second_render"] = {
        centre: {"median": median(values), "raw": values} for centre, values in cpu.items()
    }
    metadata["chorus_leaf_delay_buffer_bytes"] = {
        str(rate): 8 * (1 << int(np.ceil(np.log2(np.ceil(.03 * 8 * rate) + 9))))
        for rate in (44100, 48000, 96000, 192000)
    }

    write_csv(evidence / "impulses.csv", pulses)
    write_csv(evidence / "trajectories.csv", trajectories)
    write_csv(evidence / "audio-metrics.csv", audio)
    np.savez_compressed(evidence / "witnesses.npz", **witness)
    (evidence / "host-provenance.json").write_text(json.dumps(metadata, indent=2) + "\n")
    for centre in CENTRES:
        default = [p for p in pulses if p["centre_ms"] == centre and p["amount"] == p["depth"] == .5]
        print(f"{centre} ms: median spread {median(p['energy_spread_ms'] for p in default):.4f} ms, "
              f"mean energy ≥12 ms {np.mean([p['energy_after_12_ms_percent'] for p in default]):.3f}%")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--builds", type=Path, required=True, help="Directory containing 14ms, 9ms and 8ms bundles")
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--audition", type=Path, required=True)
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    args.audition.mkdir(parents=True, exist_ok=True)
    builds = {centre: args.builds / f"{centre}ms/Anamorph.vst3" for centre in CENTRES}
    run(builds, args.evidence, args.audition)


if __name__ == "__main__":
    main()
