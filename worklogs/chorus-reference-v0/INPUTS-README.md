# external reference Chorus measurement inputs — read before recording

These are deterministic research stimuli, not plugin installers. WAVs are
32-bit floating point; no post-generation normalization or resampling was
applied. Filenames, seeds, exact zero-based input sample indices and channel
amplitudes are in the supplied JSON/CSV manifests. Verify `SHA256SUMS.txt` after
extraction. Import the file matching the **project** rate. Impulses are at
−12 dBFS peak (0.2511886358), are separated by 70–130 ms, and have ≥2 seconds
of silence on both ends; no impulse is created by sample-rate conversion.

Use conservative monitoring levels: the files contain abrupt transients. The
44.1 kHz slow train has 82 seconds of excitation, spanning more than four cycles
at 0.05 Hz. If that rate is unavailable in your version, use the nearest actual
supported nonzero rate and record it. The regular trains have 20 seconds of
excitation. Continuous files (44.1 kHz) contain a 997 Hz sine, fixed-seed noise,
multitone, 20–500 Hz bass notes, a synthetic stereo musical phrase, and a
single impulse with a long tail. The bass notes are four seconds each; their
sample boundaries are in `bass-tone-manifest.csv`. The musical phrase is
synthetic, not a human or commercial recording.

## Setup for all recordings

1. Start a **new disposable project**, confirm its native sample rate, and
   import the corresponding file without time-stretching, sample-rate
   conversion, fades, region gain changes, or tempo-follow. Place sample 0 at a
   known project sample. Verify the waveform is not trimmed. Keep a copy of
   the untouched input manifest.
2. Use one stereo audio track, stereo output and a single **native macOS reference host native
   Chorus** instance with **D-Mode Off**; choose its stereo-to-stereo form for
   the main tests. No other channel, bus, master, EQ, limiter, spatial or
   dynamics effects; no sends, automation, metronome or gain compensation.
   Use unity track/bus/master gain and document pan/balance and pan law. Do not
   alter routing or gain between recordings. For mono-to-stereo probes, switch
   the instance/track format deliberately and record that fact separately.
3. Bounce identical, sample-aligned start and end boundaries, exactly the
   imported file length, at the project rate. Disable cycle-repeat/second-pass,
   automatic tail extension, Normalize and Dither; choose a stereo WAV with
   32-bit float if available, otherwise 24-bit PCM. Use the same offline or
   real-time bounce mode for every file, and record which. Do not resample or
   normalize afterward. If the host requires different bounce boundaries, use
   the same ones consistently and record both sample positions.
4. Confirm the dry bounce reproduces the source timing, channel layout and
   amplitude; preserve it even if it differs. For repeatability, use the same
   project, bounce mode, position, play/stop sequence and instance state for
   each primary setting. **Do not force-align, trim, invert or normalize the
   output.** Record any plugin recreation, reset or changed transport sequence.
5. Fill `recording-manifest.csv` with the external reference and macOS versions, sample
   rate, buffer size, instance format/routing, exact displayed parameter
   values, D-Mode, mode, panning and sample bounds. If a requested setting is
   unavailable, use the nearest supported value and record the displayed value;
   never silently substitute. Apple documents the controls but does not state
   every numerical range on the cited guide page. Previously supplied recordings
   establish 0, 0.5, 1, 5 Hz and 0/25/50/100% in that owner's setup; 10%, 75%
   and 0.05 Hz still require verification in the present version.

Apple references: [Chorus](https://support.apple.com/en-bh/guide/logicpro/lgcef266d395/mac)
and [bounce options](https://support.apple.com/guide/logicpro/lgcp785a41c3/mac).

## Primary matrix — 44.1 kHz stereo-to-stereo

Input: `impulses/44100Hz/dual-mono.wav`; 24 seconds total. Bounce as named:

| File | Rate (Hz) | Intensity | Mix | Purpose |
|---|---:|---:|---:|---|
| M01.wav | 0 | 0% | 0% | dry reference |
| M02.wav | 0 | 0% | 100% | static wet |
| M03.wav | 0.5 | 10% | 100% | near-zero intensity |
| M04.wav | 0.5 | 25% | 100% | trajectory |
| M05.wav | 0.5 | 50% | 100% | primary trajectory |
| M06.wav | 0.5 | 75% | 100% | held-out intensity |
| M07.wav | 0.5 | 100% | 100% | full intensity |
| M08.wav | 1 | 50% | 100% | rate comparison |
| M09.wav | 5 | 50% | 100% | unresolved high rate |
| M10.wav | 5 | 100% | 100% | high-rate/high-intensity |
| M11.wav | 0.5 | 50% | 50% | half mix |
| M12.wav | 0.5 | 50% | 100% | repeat M05 and record reset behavior |

M05/M12 are a repeat pair, not independent phase coverage. A mismatch may be
due to initialization, host timing, routing or nonlinear/time-varying behavior.

## Native sample-rate matrix

Use `impulses/48000Hz/dual-mono.wav` in a 48 kHz project, then
`impulses/96000Hz/dual-mono.wav` in a 96 kHz project. Each is independently
generated and has its own impulse manifest; do not resample the 44.1 kHz file.

| File | Project rate | Rate | Intensity | Mix |
|---|---:|---:|---:|---:|
| S01.wav | 48000 | 0 Hz | 0% | 0% |
| S02.wav | 48000 | 0 Hz | 0% | 100% |
| S03.wav | 48000 | 0.5 Hz | 50% | 100% |
| S04.wav | 96000 | 0 Hz | 0% | 0% |
| S05.wav | 96000 | 0 Hz | 0% | 100% |
| S06.wav | 96000 | 0.5 Hz | 50% | 100% |

## Stereo transfer and additional probes

At 44.1 kHz use the `left-only.wav`, `right-only.wav`, `anti-phase.wav`, and
`dual-mono.wav` files in the same folder. Preserve them as true stereo files;
do not downmix the anti-phase probe. For each input, bounce a stereo-to-stereo
Mix 0 dry control and a 0.5 Hz / 50% / Mix 100 wet recording, e.g.
`T-left-dry.wav`, `T-left-wet.wav` and analogously `right`, `anti`, `dual`.
Left-only and right-only excite the two transfer-matrix columns. If external reference
offers a distinct mono-to-stereo instance, additionally bounce the 44.1 kHz
`mono.wav` with Mix 0 and the same wet settings, identify its exact instance
format and pan routing, and name them `T-mono-stereo-dry/wet.wav`. Do not infer
crossfeed from dual-mono measurements alone.

For a slow-rate recording, use `impulses/44100Hz-slow/dual-mono.wav` and a
supported nonzero rate near 0.05 Hz at Intensity 50%, Mix 100%; bounce the
entire 86 seconds including both silent margins and include a Mix 0 dry
control with identical boundaries. Run the 997 Hz, bass, multitone, noise,
synthetic music and long-tail probes separately at selected parameter values,
each with matching dry bounce; document settings and instance state. Avoid
cycling the input as a shortcut unless every bounce uses the same procedure.

Send the resulting WAVs and completed manifest together. Preserve all original
outputs; no D-Mode tests are needed for this first ordinary-Chorus capture.
