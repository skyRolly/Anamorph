# Anamorph Chorus temporal fusion investigation

**2026-12-01 UTC · Owner decision package · Level 5 listening pending**

The owner has authorized parallel nonshipping 9 ms and 8 ms auditions,
using 14 ms as the immutable control. The earlier [9 ms selection and
production hard stop](#owner-selection-and-implementation-checkpoint--2026-12-01-utc)
remain part of the historical record. Final selection, production compatibility,
Architecture Review and Level 5 listening are pending.
[Proposed ADR-0077](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0077-chorus-temporal-fusion-voicing.md)

The 8 ms experimental branch contains a one-line voicing retune and
tap-trajectory regression coverage. The draft compares hosted captures against
the same 14 ms implementation. Historical measurements below
retain their original baseline and methodology.
[This branch's Draft PR #252](https://github.com/skyRolly/Anamorph/pull/252) · [Sibling Draft PR #251](https://github.com/skyRolly/Anamorph/pull/251)

## Parallel candidate measurement checkpoint — 2026-12-02 UTC

**Verified** on actual hosted Linux VST3 builds at Amount 50%, Depth 50%,
Rate 0.5 Hz, 48 kHz and OS Off, the median 16-phase impulse spread was
7.05 ms for 14 ms, 4.47 ms for 9 ms and 4.15 ms for 8 ms. Mean energy at
or after 12 ms was 27.62%, 8.55% and 0.00% in the same fixture. The latter
window is a fixed timing proxy whose interpretation depends on the selected
delay. The simultaneous wet-channel maximum was 4.95 ms for all three.
The actual-plugin captures, validation, reproducible scripts and audition
archive are [retained here](chorus-centre-candidates/README.md). The historical
model results below retain their original labels and measurements.
Level 5 listening and the final owner selection are **Unverified**.

## Executive summary

Conventional Chorus in Anamorph is a technically legitimate stereo feedforward chorus. The reported intermediate-Amount doubling has a directly reproducible electrical cause. At 50% Amount both the immediate signal and a modulated broadband replica have a gain of 0.5 per channel. The replicas arrive nominally 8–20 ms later, with up to 8.49 ms between the wet channels. This is sufficient to produce separate attack groups before oversampling, Multiband, global Mix or host processing participate. The earliest available source already produced the same groups. Whether a listener hears them as separate objects depends on the material, playback and wet/direct balance.

**In the first audition, shift only the conventional nominal centre** from 14 ms to a short fixed voicing, with **9 ms as the first reference and 8 ms as the adjacent challenger**. Keep the existing Amount law, Depth excursion, Rate and quadrature for the comparison. This moves the replicas roughly 5–6 ms toward the direct sound while preserving their gain, nominal inter-channel delay difference and steady-state pitch trajectories. It changes comb locations and the sound of recalled sessions. The evidence warrants an owner-reviewed comparison. It leaves the final delay and any compatibility mechanism open.

For the second comparison, audition wet-only spectral shaping if shortening leaves objectionable attack edges. Separately evaluate a bounded Rate-dependent excursion and automation treatment if high-Rate pitch instability is part of the product goal. Dynamic centre can help at shallow Depth, but naive 10 ms centre automation can stall or reverse the read head. Multi-voice, White Chorus, Mid-preserving routing and relative-time alignment carry larger trade-offs. [Evidence and replay](chorus-temporal-fusion/README.md) · [Proposed ADR-0077](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0077-chorus-temporal-fusion-voicing.md)

## Reported problem, scope and baseline

The owner reports audible copies of the same source with small offsets at partial Amount. The intended effect adds thickness, movement and stereo expansion while keeping the source recognizable as one musical sound. This work separates temporal attack duplication, spectral combing, pitch motion, spatial localization, decorrelation, mono fold-down, and the listening judgment of one versus multiple auditory objects.

Initial checkout `/workspace/Anamorph`, branch `work`, clean index and working tree, complete git history, HEAD `07169286357dee133e6e313cc4af9278047341fd`. This matches the supplied investigation revision. The baseline build used a separate `git archive` of that commit, with a clean JUCE 9.0.5 checkout at `d60b7a78030661574a615b586d9325ba7a7fa7dd`. Historical leaf probes compile the exact files from the named commits. Source and build fingerprints, raw witnesses, parameters and commands are retained. Production, state, registry, graph, realtime ownership and host timing are outside implementation scope. [Reproduction and evidence inventory](chorus-temporal-fusion/README.md)

Governance reviewed against `AGENTS.md`, the source-of-truth hierarchy, repository map and handover, AI Agent, DSP, Realtime, Threading, Architecture Review, ADR, Testing, Documentation Lifecycle, Changelog and all three Compatibility policies. The applicable accepted design records include ADR-0001/0002, 0003–0007, 0009, 0024, 0029, 0031/0032, 0034/0035, 0036, 0056/0057, 0067/0068 and 0071. Existing H4 and N2-05 Proposed ADRs are separate open decisions. Historical evidence reviewed includes Wave 1/2, A7-9, ER-DSP-09, R4/R6/R7, NR-011/012, the 0.10.2 numerical audit and postmortem INC-019. [Authority](../docs/SOURCE_OF_TRUTH.md) · [Design decision index](../docs/architecture/design-decisions/ADR_INDEX.md) · [Existing issues](../docs/KNOWN_ISSUES.md) · [Future risks](../docs/FUTURE_RISKS.md) · [Postmortems](../docs/POSTMORTEMS.md)

## Current implementation and signal path

| Finding | Exact source at baseline |
|---|---|
| Two power-of-two, zero-initialized float delay rings. Prepare capacity for ~30 ms at maximum working rate plus guard. Reset clears rings, positions, phase and two glides. | `src/dsp/ChorusEngine.cpp:11–31`; `src/dsp/AnamorphEngine.cpp:67–74` |
| Each incoming channel writes its own waveform. One linearly interpolated read from each channel at $C+D\sin\theta$ and $C+D\cos\theta$. No regeneration, wet EQ, panning network or crossfeed in conventional Chorus. | `ChorusEngine.cpp:45–65,166–192,210–232` |
| $C=14$ ms and $D=1+5d$ ms. Amount sets linear interpolation between direct and delayed waveform. Amount and excursion use one-poles with coefficient `1/(.01 × workingRate)`. Rate is read per call and changes the increment directly. At settled zero, the fast path keeps history, phase and depth moving. | `ChorusEngine.cpp:57–80,129–163,176–218`; `ChorusEngine.h:35–49` |
| Dimensional has independent Mode-derived centre/excursion/rate presets and two symmetric taps per channel. The arithmetic average cancels first-order delay displacement around the centre for smooth input, while retaining higher-order time/pitch and spectral effects. Shared rings, interpolation, oscillator, wet/depth glides and reset/prepare are load-bearing. | `ChorusEngine.cpp:33–42,57–65,196–209` |
| Host Amount `amount` 0–1 (default 0), Rate `chorusRate` .05–5 Hz (.001 step, skew .4, default .5), Depth `chorusDepth` 0–1 (.001 step, default .5), Width 0–2 (default 1), global Mix 0–1 (default 1). Default algorithm is Velvet Noise. Parameter snapshot reads finite atomics or declared defaults. All core widening controls are active in Simple and Advanced. Simple uses neutral Mix, Multiband and other Advanced-only fields even if stored values differ. | `src/PluginParameters.h:27–62`; `src/PluginParameters.cpp:261–285,305,391–461`; `src/dsp/EngineParameters.h:39–72,87–100`; [Parameter Registry](../docs/architecture/PARAMETER_REGISTRY.md) |
| Plugin accepts mono→stereo and stereo→stereo. Processor copies mono input to both channels, consumes APVTS/InternalState snapshot, and calls the engine. It brackets processing with FTZ. M/S decodes already-matrixed input to L/R during input conditioning. | `src/PluginProcessor.cpp:213–249,410–424,489–504`; `AnamorphEngine.cpp:1202–1263,1695–1713` |
| Conditioned input supplies global dry. Drive precedes Chorus. With selected OS, the modulation algorithm itself engages the wrap even at Amount 0. Chorus runs at the supplied rate. JUCE polyphase IIR oversamplers use integer compensation. The alternate skipped-wrap path carries the same reported latency by an integer delay. Haas and Velvet run at base rate after the region. Width applies to the resulting Side, then Multiband processes wet and, when needed, reconstructs unit-width $A(dry)$. | `AnamorphEngine.cpp:31–39,81–94,1293–1380,1706–1744,1782–1897,1908–2013` |
| Global Mix uses a latency-aligned clean dry or phase-reconstructed $A(dry)$. With an active dry bank the first 5% uses a smoothstep between them. Mix=1 selects finite wet directly or uses the existing full-wet idle path. Mono Maker then operates post-Mix, followed by output/Match, Band Solo, Bypass and analysis. | `AnamorphEngine.cpp:2015–2133,2135–2358`; [ADR-0005](../docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md) · [Signal flow](../docs/architecture/SIGNAL_FLOW.md) |
| Factor-only reported latency. Prepare reseeds the configured wet and defers the Depth snap to the first known working rate. Scoped host reset also reseeds the active modulation voice. Algorithm/OS switch routes may clear the shared rings and glide at the existing silent bottom. Stereo transport metadata edge alone has different behavior from a host `reset()`. | `AnamorphEngine.cpp:197–211,245–249,365–388,1104–1139,1472–1557,1758–1768`; `ChorusEngine.h:35–42`; `PluginProcessor.cpp:429–504`; `PluginProcessor.h:40–114` |

### Documentation discrepancies surfaced before design selection

1. **Mid-preservation scope.** DSP Policy invariant 6 describes Width/decorrelation as Side-only and says the Mid is always retained. The cited primitives cover Width, Velvet and a phase-matched Multiband sum. In the neutral conventional Chorus path the dry-reference Mid changes even with mono input. At Amount .5, $Mid=0.5x+0.25(w_L+w_R)$. This is directly observable in the fold-down and residual data. $L+R=2Mid_{out}$ is definitional. Claiming equivalence to conditioned $Mid_{in}$ across Chorus would conflict with the current code. The report preserves the discrepancy and requests owner interpretation of the binding scope. An alternative that changes the stage to enforce exact Mid requires review of the policy and architecture. Evidence [Verified] [DSP Policy invariant 6](../docs/policies/DSP_POLICY.md) · `ChorusEngine.cpp:210–218` · [Mono residuals](chorus-temporal-fusion/baseline-metrics.json).
2. **M/S shorthand.** `EngineParameters.h:38–39` says the effect chain processes in M/S. The input-routing implementation decodes (M,S) to L/R before any Chorus stage. Sending a two-channel (x,x) pair in M/S supplies both Mid and Side, which decodes to left-only at neutral balance. Treat the switch as input-format conditioning. Evidence [Verified] `AnamorphEngine.cpp:1239–1251,1695–1713`.
3. **Audit wording and phase scope.** The realtime audit row says per-sample `sin`. The current implementation uses two seed/rotation trig pairs per block and a double recurrence in the inner loop. The algorithm document's historical sub-sample difference statement applies to its tested conditions. At 1.536 MHz the float reseed witness reaches multiple working samples at particular block boundaries. It preserves the stored float wrap sequence, so float clock error itself remains. Evidence [Verified] `ChorusEngine.cpp:166–179,227–232` · [Realtime audit](../docs/architecture/REALTIME_SAFETY_AUDIT.md) · [Clock projection](chorus-temporal-fusion/clock-projection.csv).
4. **Dry phase matching.** Comments and prose that generalize “never combs” at partial Mix address crossover dry-band reconstruction. Even at settled $A(dry)$, intentional Chorus interference survives and integer latency alignment does not apply a copy of the oversampling transfer to the outer dry. On H4 re-entry, cold dry-crossover state adds a separate, already recorded transient. Mix=0 null is to latency-aligned conditioned dry at that boundary under the appropriate neutral downstream controls. With selected OS, local Amount 0 passes through the Chorus leaf unchanged while the full Mix=1 signal can still traverse the OS filters. Evidence [Verified] `AnamorphEngine.cpp:31–39,1908–2133` · [ADR-0005](../docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md) · [Proposed H4](../docs/architecture/design-decisions/ADR-0074-h4-dry-state-reentry.md).

These findings use the original source. The unrelated lower “Operational status — current” handover paragraph identifies 0.10.0, while the current CMake source declares 0.10.1 and the handover opening already records the later draft. That historical status drift is outside this correction. In particular, no claim about permitted changes follows from interpreting invariant 6 more narrowly.

## History and regression analysis

| Revision / evidence | Finding |
|---|---|
| `011f6089`, 2026-06-05, first available repo implementation | Source has 14 ms, (1+5d) ms, one fractional read per channel and linear Amount for Chorus. Phase is `p+0.25f` in R, despite the old branch comment calling it anti-phase. Root snapshot already distinguishes Chorus from the two-tap Dimension D. The exact 14 ms rationale remains **Unverified**. |
| `6d36ae1e` v0.2, same day | Feedback #3 introduced the explicit universal zero-Amount transparency design and v0.2 added amount/depth smoothing and reset reseeding to zero. Earliest steady conventional crossfade already used Amount. Blame for the centre line lands here because the whitespace changed. Comparing parent and child establishes the earlier constant. The commit supplies product intent for zero identity, with no 14 ms justification. |
| `c94107e1` and `7d0ccdf2` / `018dcdd5` | OS switching acquired a buffer flush, dry phase reconstruction was added in the 0.7.x series and the strict serial chain followed. These modify transition history and Mix integration. They postdate the single-tap sound. |
| `e1020f1b` / `7ec381b0` (Wave 1/2), `23ea31b4` / `c04096da` and `d01aa447` (A7-9) | Amount-zero work was skipped while keeping phase, Depth and delay history advancing. Two float-phase sine evaluations became an in-block double rotation with the same carried float phase. The eventual amount-zero fixpoint gate repaired an unreachable idle fast path, with documented near-silence differences. None changed the settled 14 ms, wet gain law or phase offset. |
| `1ee391bb`, `e7883c09`, `4e0ff84b`, `b1956bc5` | Restore/prepare and scoped host reset were corrected so a configured engaged sound starts at target wet/depth. Delay history still starts empty. Reset during a forced swap lands the complete intended sound. |
| `9e249525` / `1b970b80` / `84ee8ab6`; `35d765f9` / `5f818da3` | Latency became factor-only and the OS paths crossfade per ADR-0034/0035. Incoming voice reset is guarded through fade retarget, and A/B or preset transitions adopt a completed parameter snapshot. |
| `1f0bc7c0` / `dd434cb6`; `552c6fe5` | Dimensional rename and quadrature description corrections left Chorus samples unchanged in those edits. N2-06 selected valid wet directly at global Mix=1 and kept interior arithmetic. Global Mix reconstruction has its own known H4 and N2-05 review tracks. |

Commands included `git log --follow` for both Chorus files, `git log --all -G` for the centre and excursion expressions, `git blame` on both delay construction and output blend, `git show` of each affected original and parent, and searches across architecture, ADRs, version history, worklogs and known issues. No accessible source cites a paper, measured audition or accepted design decision that selected 14 ms. The constant itself is **Verified**. Provenance for its rationale is **Unverified**. The worklog avoids attributing intent to the author. Evidence includes the [first implementation](https://github.com/skyRolly/Anamorph/blob/011f6089/src/dsp/ChorusEngine.cpp), [v0.2 transition](https://github.com/skyRolly/Anamorph/commit/6d36ae1e), [recurrence change](https://github.com/skyRolly/Anamorph/commit/7ec381b0) and [A7-9 scope measurement](performance/PERF_AUDIT_A7-9_NEARSILENT_SCOPE.md).

Equivalent leaf stimuli at 48 kHz / 128, Rate .5, Depth .5, Amount .5 give median energy-weighted spread **7.047 ms in the original vs 7.046 ms at HEAD**, with the same first-pulse output peak locations in both. The original, v0.2, pre-recurrence, recurrence and HEAD each have electrically separate dry and delayed arrivals in the steady case. Cold unsnapped v0.2-style rendering begins with a .249740 direct sample for a .25 input, compared with .125 for HEAD prepare-style snap. This startup difference has a documented reason and does not cause the settled effect. Historical sessions were compared at the module with equivalent physical settings. Historical full-host binaries and repeated human listening are **Unverified**. [Raw historical witnesses and comparison](chorus-temporal-fusion/README.md)

## Reproduction and measurement

The leaf probe compiles immutable `ChorusEngine.cpp/.h` directly. The engine probe runs the actual `AnamorphEngine` using the fresh Release State test target's engine/JUCE objects. The processor probe invokes the actual `AnamorphAudioProcessor` from the same target, negotiates mono/stereo buses, applies real APVTS parameters and receives actual processor timing. A separately built Linux VST3 is usable from an independent offline host at OS Off. Captures begin from fresh instances. Neutral tests explicitly use Drive 0, Width 1, Mix 1, no Multiband, no Mono Maker/auto Match/solo/bypass, output trim 0. An os=0 run at Amount 0 and a distinct Mix=0 dry oracle detect vacuous comparisons.

Staged coverage includes the full requested Amount and Depth grid on the leaf, Rate .05–5 Hz across targeted points and analytic grid, four base rates, blocks 32–512, Off/2×/4×/8×, mono→stereo and stereo→stereo, M/S input-format decoder, selected Width/Drive/Mono Maker/Multiband controls, global Mix endpoints and interiors, transport metadata versus processor reset, algorithm and OS switches, Amount-zero warm re-entry, a Depth step, a Rate step and a 150 ms block-rate automation ramp. Full parameter Cartesian coverage is unnecessary for establishing the steady mechanism. Seven Amount points and 16 phases separate effect dose from LFO phase. Production frozen-LFO controls set leaf Rate to zero outside the host parameter range. Candidate frozen snapshots sweep 16 equally spaced phases. [Case manifest](chorus-temporal-fusion/scenarios.json) · [Capture source](chorus-temporal-fusion/probe.cpp)

Stimuli use unit-scaled impulses, short windowed sinc pulses, repeatable stereo pulses, a 997 Hz carrier, multitone transition input, deterministic white/pink noise and a periodic exact linear ramp for reading actual delay. Its period boundaries and history fill are excluded. Candidate trials also render original synthesized percussion, resonant keys/plucks, voice-like and stereo pads. Human vocals, acoustic piano and recorded instruments remain missing until owner audition. There is no third-party music redistribution. Measurement definitions, analysis horizons, FFT resolution, test commands and exact data retention are in the evidence readme.

Temporal energy spread measures arrival distribution. An impulse's linearly split peak can be smaller with unchanged tap gain. The wider-band pulse reduces that bias. Frequency measures use frozen transfer snapshots and moving-tone spectra. Max pitch and RMS track derivative independently from amplitude, width or fold-down. Broadband K-weighted level and Side/Mid energy match are used together for certain audition comparisons and checked by frequency-band Side energy and output peaks. These are electrical proxies. Listening must verify useful width and equivalent perceived Chorus strength.

## Baseline temporal and spectral measurements

| Depth | Centre | Excursion | Delay range | Max wet L/R difference |
|---:|---:|---:|---:|---:|
| 0% | 14 ms | ±1 ms | 13–15 ms | 1.414 ms |
| 25% | 14 ms | ±2.25 ms | 11.75–16.25 ms | 3.182 ms |
| 50% | 14 ms | ±3.5 ms | 10.5–17.5 ms | 4.950 ms |
| 75% | 14 ms | ±4.75 ms | 9.25–18.75 ms | 6.718 ms |
| 100% | 14 ms | ±6 ms | 8–20 ms | 8.485 ms |

At Amount .5, a .25 impulse with the LFO frozen produces 0.125 direct in both channels, followed by 0.125 at 14.0 ms in L and 17.5 ms in R when the left LFO starts at zero and the right sits at cosine maximum. Direct and delayed stereo energies are equal. With Rate .5 Hz active, a 16-pulse sweep at Depth .5 leaves L arrival peaks at 10.52–17.48 ms and median secondary/direct energy −1.58 dB for unit impulses, or **−0.27 dB** for band-limited pulses with the complete leading window. Full-Amount snap removes the direct arrival. At Amount 0 the neutral leaf passes exact input in the test. The timing exists even at a fixed LFO phase, so pitch movement is unnecessary to produce the attack pattern. [Pulse results](chorus-temporal-fusion/baseline-impulses.csv) · [Raw baselines](chorus-temporal-fusion/baseline-witnesses.npz)

A moving tap reads $x(t-\tau(t))$. For a sharp attack at $t_i$, the output time approximately solves $t_o-\tau(t_o)=t_i$. The programmed delay sampled at the input instant is an approximation. For a frozen per-channel delay at ideal unity wet interpolation magnitude, the observed blend follows:

```text
H(f)       = (1−A) + A e^(−j 2π f τ)
|H(f)|²    = 1 − 4 A (1−A) sin²(π f τ)
f_notch    = (2k+1)/(2τ)
spacing    = 1/τ
min |H|    = |1−2A|
```

At 14 ms first notch ≈35.7 Hz, spacing ≈71.4 Hz. The 8–20 ms range gives first notch 25–62.5 Hz and spacing 50–125 Hz. At Amount 10/25/50/75/90% the ideal deepest relative cuts are −1.94/−6.02/unbounded/−6.02/−1.94 dB. Time variation, fractional linear loss and source spectrum change measured depth, so the infinite ideal null is a phase-specific prediction. In frozen tests the two channels have first notches near 35.71 and 28.57 Hz. Mean delay changes spacing. Gain balance sets ideal depth. The wet interpolator's two samples are not extra voices separated by milliseconds. A flat magnitude response or higher stereo correlation can coexist with delayed attack energy.

For equal-amplitude mono input, use $M=(L+R)/2$ and $S=(L-R)/2$. For mean delay $\bar{\tau}=(\tau_L+\tau_R)/2$ and $\delta=\tau_L-\tau_R$, $H_M=(1-A)+A e^{-j2\pi f\bar\tau}\cos(\pi f\delta)$ and $H_S=-jA e^{-j2\pi f\bar\tau}\sin(\pi f\delta)$. This explains broadband width, phase-dependent fold-down cancellations and the persistence of delayed energy in Mid. In captured duplicated-mono noise, at A=.25/.50/.75/1 the correlation is .923/.594/.219/.113 and Side/Mid is −14.00/−5.94/−1.93/−0.99 dB. Mid at .50 differs from dry at **−4.37 dB residual**. At .50 total noise RMS is 3.30 dB below dry and recovers to within 0.68 dB at A=1. These numbers reflect the source and gain law. Unnormalized Side rises linearly with A for mono input, but normalized Side/Mid, localized width, tonal coloration and perceptual intensity have separate curves. For stereo input $S=(1-A)S_x+A S_w$, even absolute Side can fall where the two terms oppose. [Noise and stereo statistics](chorus-temporal-fusion/baseline-metrics.json)

The signed wet delay difference at phase offset $\phi$ has maximum $2D\lvert\sin(\phi/2)\rvert$. Quadrature alternates the earlier wet side and provides stable statistical symmetry across a cycle, but its instantaneous localization cues move. Distinguish the channel delay difference from acoustic ITD after headphone/speaker presentation. At A=.50 the weighted wet and direct contributions are comparable. At A=1 on a settled snapped leaf, each channel is a vibrato-like single voice with a different trajectory. The independently moving voices still provide width in stereo. In mono, the two wet taps can interfere and beat. Its musical suitability is **Unverified** pending listening, especially at high Rate/Depth. In live automation the 10 ms one-pole can asymptotically park a little short of one and temporarily retain direct energy. Global Mix below 1 restores an independent direct path even at Amount 1.

At a moving phase in the neutral hosted Linux VST3 case (48 kHz / 128, Amount .50), one .25 pulse at t=1.77 s produces the .125 direct sample in both channels and wet peaks at +11.79 ms (L) and +16.75 ms (R). The original source and current leaf show the same close spacing of the two late peaks. The independent VST3 matches the processor samples bit for bit in 11 OS-Off cases, including L/R stereo, M/S stereo, Width, partial Mix and Multiband. True mono-bus negotiation was verified separately at the processor boundary. The graph below shows that hosted VST3 pulse, the controlled centre sweep and the independent Rate/Depth question. [Per-case verification](chorus-temporal-fusion/baseline-metrics.json)

![Hosted VST3 impulse, modelled delay sweep and steady pitch deviation](chorus-temporal-fusion/timing-and-pitch.png)

## Amount versus global Mix

Under neutral, linear, steady OS-Off conditions, $y=(1-MA)x+MAw$ from the two linear blends. Amount=50% with Mix=100% and Amount=100% with Mix=50% produce the same separate components to single-precision arithmetic. At intermediate Amount and Mix=100%, a centered dry arrival can remain prominent alongside spatially offset wet components. At full Amount the extra dry onset disappears locally. The equal dry/wet ratio and strongest ideal comb occur around $MA=0.5$ in the simplified model. Noise RMS and response depth demonstrate that “more Amount” has multiple audible dimensions.

In production, let $x_c$ be conditioned input, and $U,D_s$ the selected up/downsampling operators. Ignoring transition state, the wet branch contains $D_s[(1-A)g(Ux_c)+Aw(g(Ux_c))]$ if wrapped, with $g$ representing Drive. Then it passes Width and the Multiband wet bank. The global dry is $x_c$ after factor latency and, as applicable, its unit-width Multiband phase bank. Mono Maker, Match/output, Solo and Bypass have separate downstream semantics. The OS-Off product equivalence can still hold for certain unity-width settled Multiband cases with equivalent reconstruction. Non-unity Width, gain, OS phase, $A(dry)$ startup/re-entry, post processing and ongoing parameter glides limit the reduction.

At 48 kHz the static processor and engine both report 0/4/6/6 samples for Off/2×/4×/8×. In the neutral 0.25-pulse sweep, A=.5/M=1 and A=1/M=.5 are bit-equal at OS Off. Their max sample difference at 2×/4×/8× is .0746/.0577/.0740. The separately rendered OS Amount-zero output and the Mix-zero integer dry explain the entire difference within $6.6\times10^{-9}$. The inner dry has the OS transfer and the outer dry uses a ring delay. These are impulse differences, with most energy near the main onset, and do not estimate a musical level difference. Mix=0 reaches the exact delayed dry for all four factors in the neutral tests. Amount=0 with full outer Mix still carries IIR phase at nonzero factor. The direct plus millisecond-lag groups remain present when selected OS, non-unity Width, Drive, global Mix, Mono Maker and Multiband are reintroduced in separate cases. Multiband redistributes energy and adds filter phase/tail; it is unnecessary for reproduction.

Both configured processor and engine gave identical half-Amount pulses for the static factor cases. The steady control and a transport stop/start metadata event had bitwise-identical audio. Scoped host reset, an algorithm switch and a 2×→8× switch had distinct output after the event as expected. The factor switch reported 4→6 samples. The armed-Amount pulse confirmed a wet output from history acquired while parked. These traces establish path engagement and state differences within the tested boundaries. The existing transition tests govern click acceptance. [Baseline case results](chorus-temporal-fusion/baseline-metrics.json)

The repository documents the unified Amount interface and zero identity deliberately. Its original conventional algorithm supplied the linear blend. The reviewed design records do not expressly choose the degeneracy between Amount and global Mix as a product objective. Current semantics deliver adjustable added modulation at partial Amount and are meaningful in Simple Mode, where Mix is inactive. An explicitly internally balanced full-effect endpoint could be easier to control, but would change host automation meaning and recalled sound. Reconsider the semantic overlap if audition shows that the full endpoint or curve still prevents usable Chorus. Start with local voicing so that question can be evaluated independently. [Parameter Reference](../docs/architecture/PARAMETER_REFERENCE.md) · [Compatibility policy](../docs/policies/COMPATIBILITY_POLICY.md)

## Pitch, continuity and automation

A sinusoidal tap has $\dot\tau=2\pi f_{\mathrm{LFO}}D\cos(2\pi f_{\mathrm{LFO}}t)$, with D in seconds. The wet pitch ratio is $1-\dot\tau$, and cents are $1200\log_2(1-\dot\tau)$ for forward motion. Sign follows the source-time step. A fixed centre contributes zero steady pitch slope. A dynamic centre and an automated excursion add $C'(t)+D'(t)\sin\theta$ to $D\theta'\cos\theta$. A cap on the steady modulation term alone leaves automation unbounded by that cap.

| Physical setting | Nominal max slope | Nominal worst cents down / up | Actual leaf check at 48 kHz |
|---|---:|---:|---|
| .05 Hz, D=1 ms | .000314 | −0.54 / +0.54 | −0.546 / +0.546, 0.392/0.367 cents RMS, max L/R divergence 0.779 cents. |
| .5 Hz, D=1 ms (Depth 0%) | .003142 | −5.45 / +5.43 | −5.46 / +5.44 |
| .5 Hz, D=3.5 ms (Chorus parameter defaults) | .010996 | −19.14 / +18.93 | −19.18 / +18.97, 13.19/13.74 RMS L/R and max L/R divergence 26.98 cents |
| 2 Hz, D=2.25 ms | .028274 | −49.66 / +48.27 | −49.66 / +48.27, ~34.6 RMS, max divergence 69.25 cents |
| 5 Hz, D=6 ms | .188496 | −361.6 / +299.0 | −361.65 / +298.94, ~231–236 RMS and max divergence 468.55 cents |

The product defaults are inaudible by Amount=0 and default Velvet selection. These numbers describe the engaged Chorus voice at the separately stored Chorus defaults. Depth zero retains first-release behavior and audible potential, reaching ±1 ms and ~1.41 ms L/R spread. Its numeric meaning is minimum excursion under the current contract. Removing residual movement would be a voicing/semantic change. Full wet 997 Hz at 5 Hz and maximum Depth puts strong lines at 822/1172 Hz (~−13.86 dB relative to the input sine level), among many 5 Hz-spaced sidebands. Modulation index is $2\pi f_{\mathrm{audio}}D$. For sustained tones, high Depth and Rate can be extreme while slow Rate gives a similarly long envelope lag with much less pitch motion.

In the actual wet-only ramp probe a live block-edge Depth 0→100% step at .5 Hz near a delay extremum yields about **−1046 cents** over a 2 ms slope estimate in the first 5 ms. A constant initial/final Depth control gives no such extra pitch. A Rate .5→5 Hz step changes derivative immediately, with continuous intended phase, and stays in its new nominal slope envelope for this case. A 150 ms ramp reduces the early maximum to ~39 cents, then reaches the same high-rate endpoint. These figures quantify a brief source-time warp. They are separate from the static delay/Amount mechanism and do not by themselves establish a click or manual audibility. [Ramp/sideband metrics](chorus-temporal-fusion/baseline-metrics.json) · [Analytic pitch grid](chorus-temporal-fusion/pitch-grid.csv)

The stored float phase is incremented each working sample and seeded into a double rotation at each block edge. At high working rates, float ULP rounding biases cycle length as phase grows. A numerical projection for 1.536 MHz with 4096-sample working blocks gives a first-cycle rate of **0.47931 Hz** at .5 Hz and **0.06150 Hz** at .05 Hz, with worst reseed-induced delay changes of 2.48 and 2.44 µs for D=3.5 ms. The actual leaf ramp gives ~0.48369 Hz over its 2.6 s observation (a different averaging window) at .5 Hz and nominal 10.5–17.5 ms distance. At 48 kHz the measured ~0.50041 Hz agrees with the smaller first-cycle bias. Thus the rate error is real at a supported elevated working clock, and the recurrence adds a small block-boundary mismatch relative to an uninterrupted double rotation. Sustained-pitch and automation audibility remain **Unverified**. The original float phase accumulator already had cycle bias. Earlier per-sample trig and current recurrence differ in how the quantized step becomes a delay. This issue cannot explain the 14 ms folded duplicate at OS Off. Preserve the shared clock in the small A comparison and review any separate clock correction for both voices. [Clock projection and actual-ramp witness](chorus-temporal-fusion/README.md)

## Research interpretation

The precedence literature distinguishes hearing one event, localization dominance and suppression of lag discrimination. Evidence from isolated, impulsive lead–lag studies makes 8–20 ms a plausible range for exposed attacks at comparable levels. Reported thresholds vary with stimulus, task, spectrum/level, presentation, relative spatial cues and conditioning. Sustained or repeated material can fuse at much longer offsets and can still have pitch wobble or coloration. The separation can also be audible on mono fold-down. The literature motivates controlled stimuli and human comparisons rather than a universal numerical fusion threshold.

JUCE and Dattorro give useful shorter-centre references. The JUCE pin uses a shared LFO and would lose the current mono-to-stereo widening as a replacement. Dattorro's nominal ranges overlap, with single-tap doubling described around 20 ms and a separate White Chorus design. The Martens/Marui Figure 2 trend supports studying smaller excursion at faster Rate within the tested context, with insufficient evidence to extrapolate a fit to Anamorph's low rates or wide excursions. Ableton documents fixed and modulation-dependent delay, wet high-pass/width and separate blend. external reference documents modulation versus blend, and its separate Modulation Delay documents controls relevant to pitch and filtering. BBD paths and Valhalla tuning provide wet-spectrum and multi-tap references. external reference black-box tests were unavailable on this Linux task. The [literature register](chorus-temporal-fusion/LITERATURE.md) records authors, publications, applicable sections, access dates, evidence quality and limits.

## Root-cause determination

- **Verified** for the measured signal: fixed centre delay plus gain balance creates strong delayed attacks at partial Amount, historically and now. Quadrature splits the wet attack across channels and enhances separation for certain phases. The earliest conventional implementation already has this feature. It is an original voicing limitation for the reported use case.
- **Verified** separately: comb filtering is present at partial Amount. Dry/wet timing exists with frozen LFO and any reasonable fractional interpolation. This refutes interpolation error, JUCE version, global Mix, OS and later switch fixes as necessary causes of the steady signature.
- **Verified** separately are the delayed broadband attack, high steady Rate/Depth pitch movement and additional automation-induced time warp. Their relationship to subjective coherence remains a listening question. The relative importance of these effects depends on source, phase and settings. Neither high Rate nor high Depth is required to expose the delays.
- **Partially Verified** as a perceptual account: physiological and listening literature supports the mechanism, and the owner reports the symptom. The actual count of audible separate objects, amount-dependent musical preference and candidate improvement are **Unverified** until Level 5.
- **Verified** secondary factors: global Mix, OS phase and Multiband/discrete state alter the mix result. The high-working-rate LFO bias and existing H4 cold-bank recovery are separate findings. The baseline does not identify a new regression as the cause of the steady complaint.

## Candidate experiments and decision matrix

### A · Shorter fixed centre, first audition

The controlled sweep held the gain law, phase, interpolation and excursion fixed at the default engaged setting. A 1 ms experimental lower bound limits excursion only when needed to keep a short-centre trajectory valid at the extremes. At 5 ms maximum (D) is capped at 4 ms and at 6 ms at 5 ms. At 7 ms the lower endpoint can approach 1 ms. At 8/9 ms the full existing 6 ms excursion still fits with 2/3 ms minimum. The comparison holds source and settings constant except the centre. It records frozen energy across 16 phases and measures level and width on the same synth snippets.

| Centre | Median energy spread at A=.50, default D/f | Mean energy after 12 ms | First nominal notch / spacing | Lower bound at full Depth |
|---:|---:|---:|---:|---:|
| 5 ms | 2.91 ms | 0% | 100 / 200 Hz | 1 ms after cap |
| 6 ms | 3.34 ms | 0% | 83.3 / 166.7 Hz | 1 ms after cap |
| 7 ms | 3.78 ms | 0% | 71.4 / 142.9 Hz | 1 ms |
| 8 ms | 4.23 ms | 0% | 62.5 / 125 Hz | 2 ms |
| **9 ms** | **4.68 ms** | **8.24%** | **55.6 / 111.1 Hz** | **3 ms** |
| 10 ms | 5.15 ms | 13.27% | 50 / 100 Hz | 4 ms |
| 12 ms | 6.09 ms | 24.04% | 41.7 / 83.3 Hz | 6 ms |
| **14 ms** | **7.04 ms** | **28.55%** | **35.7 / 71.4 Hz** | **8 ms** |

9 ms changes each frozen wet arrival by 5 ms while keeping D and direct/wet coefficients unchanged. This cuts median spread by ~33.5%. Across the default-setting percussion, keys/pluck, voice-like, stereo pad and noise stimuli, K-weighted Side/Mid change is less than 1 dB in magnitude for 9 ms. Keys/pluck was ~0.75 dB wider and percussion ~0.09 dB narrower; needed level trims and per-band differences are retained. Absolute spectral ripple remains ~15.8 dB per channel on the frozen proxy. Larger notch spacing and high-Depth proximity to flanging make 5–7 ms less conservative. The 9 ms first pick retains a 3 ms lower limit and the original feel of Rate and Depth. 8 ms gets closer still, with lower delay headroom and more spectral redistribution. Listening must decide flanger-like coloration, fusion and Chorus character. [Candidate pulses](chorus-temporal-fusion/candidate-pulses.csv) · [Candidate level and width](chorus-temporal-fusion/candidate-audio.csv)

### A/B · Dynamic centre and Rate/Depth

Dynamic experiment $C=4+1.25D$, ms, yields centres 5.25–11.5 ms and minimum $4+0.25D$, with the same unbounded-Rate Depth setting as the baseline. At Depth=0 the wet range becomes 4.25–6.25 ms instead of 13–15 ms. At Depth=.5 it is 4.875–11.875 ms, with ~4.40 ms median temporal spread and close-to-baseline Side energy on the comparison sources. At Depth=1 the maximum 17.5 ms gives back some separation. An Amount-dependent centre $7+3A$ ms and a joint Amount/Depth/centre map also shorten the lag, with additional automation sensitivity. All endpoints were constructed inside the existing ring bound. Smoothing only Depth or both targets with the current time constant is insufficient. The dynamic-depth step model gives $C'=0.625$, total peak slope 1.125, and **57 non-forward channel samples** in the witness. A 50 ms centre/Depth glide avoids reversal on that case but still reaches approximately −441 cents. Adding a rate cap that shrinks the moving centre at a Rate step can instead yield over +1200 cents. These are model-specific failure controls, not reports from the current plugin. A viable dynamic candidate needs separate, rate-normalized centre/depth velocities or a phase-continuous bounded read trajectory and a settling/width trade-off audition.

Nonlinear Depth $D=1+5d^{1.6}$ ms lowers default excursion to 2.65 ms and nominal RMS pitch from 13.46 to 10.19 cents, retains the ±1 ms floor, and leaves the same large high/high peak slope. Rate-dependent candidate uses $q=2\pi fD$, $s=.035$, and $D_{\mathrm{eff}}=D/[1+(q/s)^4]^{1/4}$. For slow Rate it approaches original D rather than diverging like $1/f$. At .5 Hz, d=.5 it gives 3.492 ms with essentially unchanged energy/width for the modeled sources. At 5 Hz, d=1 it gives 1.114 ms, −61.7/+59.5 cents, 42.85 cents RMS, and ~85.7 cents max / 60.6 cents RMS L/R divergence. At that extreme wet channel separation drops to ~1.58 ms. High-rate width and spectral movement can decrease, especially on low/mid sustained content, so compare at matched side width and strength, and judge whether extreme pitch motion should remain deliberately available. The $s$ value is a lab example, independent of the DAFx fit. Use seconds for D when calculating the dimensionless slope q.

An isolated bounded derivative experiment followed the desired delay with a continuous `tanh`-shaped final increment and $\lvert\dot\tau\rvert\le .055$. It bounded the examined transition, with −21/+92.7 cents across forward read samples, versus ~+144 cents on the ordinary capped-Rate block ramp. These are distinct transition stimuli. A steady cap does not guarantee instantaneous limit when automation moves targets. A production proposal would separate desired modulation from per-sample velocity constraints and account for latency ownership, steady settling, possible lag, smoothing initial conditions, worst-case simultaneous automation and bounded arithmetic. Evaluate a continuous knee or precomputed coefficients before considering a per-sample transcendental. Keep this follow-up separate from A. [Pitch grid](chorus-temporal-fusion/pitch-grid.csv) · [Automation trace and controls](chorus-temporal-fusion/automation.json)

### C · Amount mapping

| Mapping isolated at fixed 14 ms unless stated | Result and relevance |
|---|---|
| Current linear gain law | Endpoint identity and predictable coefficients. Partial Amount recreates near-equal arrivals. Full Amount removes dry locally. Level, mono coloration and perceived intensity vary differently. |
| $A^{1.6}$ wet curve | At A=.5 about .330 wet. Delayed energy and ripple drop, but the same equal-weight point moves to A≈.648. Keys/pluck and percussion require about +4.8 and +5.2 dB Side gain to match the baseline measurement. Reject as a stand-alone fusion explanation. |
| Equal-power $\cos(\pi A/2),\sin(\pi A/2)$ | At A=.5 it is the exact same normalized attack/comb shape as linear. Audio RMS rises 3.01 dB in the tested cohort before level match. Coherent peaks can rise beyond unity inside the crossfade. This does not solve duplication. |
| Amount-dependent depth | $D=A(1+5d)$ keeps a long lag and changes pitch excursion. Model median energy spread still 6.73 ms. At A=.5 it measurably changes stereo balance on pitched and transient material in different directions. |
| Amount-dependent centre | $C=7+3A$ shortens the lag at intermediate Amount. It adds $C'$ and moves the comb in response to Amount automation. A standalone shorter fixed centre already tests the beneficial variable. |
| Combined excursion, centre and wet law | Tested short centre with $D=D_0(.4+.6A)$ and .4A wet. Low delayed-energy metric coincides with ~10–12 dB Side compensation on mono attacks. A misleading improvement if auditioned at unmatched width. |
| Blend into an internally balanced voice | $y=(1-A)x+A(.6x+.4w)$ implements a deliberate always-present local anchor and keeps gain sum 1. Full Amount is a different endpoint. A .5 blend gives .2 wet and ~11 dB Side compensation on monophonic tests. Viable only with appropriately designed routing/gains and a semantic review. |

The measured synthetic stereo pad demonstrates non-monotonic normalized width even with the existing linear blend (K-weighted Side/Mid +0.82 dB dry, +0.86 at .25, +0.71 at .50, +0.30 at 1). Other sources move differently. Listener judgments for amount progression remain open. Keep Depth for excursion, Rate for motion speed, Width for mix-stage Side, Amount for how much of the algorithm the user gets, and global Mix for the full chain in the first comparison. Clarify whether the desired full Chorus voicing must retain an unmodulated anchor before changing Amount. [Amount curves and normalization](chorus-temporal-fusion/candidate-audio.csv)

### D · Fractional-delay quality

For fractional delay residual `α` the linear interpolator contributes $1-\alpha+\alpha e^{-j\omega}$. Its worst half-sample gain is $\lvert\cos(\omega/2)\rvert$. A phase-aware comparison used input frequencies 1, 8, 15 and 20 kHz at 48, 96, 192 and 384 kHz working rates. At 15 kHz/48 kHz and half a sample, linear is −5.11 dB, Catmull–Rom and cubic Lagrange are −2.53 dB, and the first-order allpass is 0 dB with +36.8° phase error for the chosen 1.5-sample residual. Sweeping the tap, the corresponding relative RMS errors are −9.97, −14.84, −15.01 and −10.91 dB; allpass trades magnitude loss for phase/state error. At 384 kHz the linear midpoint loss is −0.066 dB (excluding resampling), and all of these tap interpolators have different measured residuals. At 48 kHz the cubic candidates slightly **raise** broadband delayed pulse energy. They retain the attack timing.

Cubic and third-order Lagrange add two neighboring reads per tap and bounded arithmetic, with potential overshoot; 4-point Lagrange is maximally flat near DC, while Catmull–Rom prioritizes derivative continuity for interpolating a sampled curve. A fixed first-order allpass has unity magnitude and frequency-dependent phase delay. Varying coefficients lack the frozen unity guarantee. Fractional residual must stay away from zero, coefficient changes and integer-tap state handoffs need explicit continuity, and two/four taps need independent state if used. A bounded polyphase or Farrow implementation can improve wideband accuracy at further CPU/table/guard cost. Band-limited sinc is a useful offline accuracy reference and can be impractical as a first production choice. Defer this separate quality question, especially where OS is already selected. **Never edit the shared read for a Chorus-only experiment**. Use a voice-specific tap routine to protect Dimensional if a separate proposal is accepted. [Interpolation data](chorus-temporal-fusion/interpolation.csv)

### E · Phase, trajectory and shorter multiple taps

At D=3.5 ms, 0/45/90/120/180° give maximum L/R wet delay differences 0/2.68/4.95/6.06/7.00 ms. With 0° the phase-linked conventional route provides no added stereo Side for dual mono. At 45° the synthetic percussion loses ~1.77 dB of measured useful width while the pluck widens. More phase separation does not remove the common dry/late gap. Relative-rate drift reaches 6.16 ms inter-channel difference in the four-second model. Bounded smooth phase warp gives ~4.95 ms max L/R delay and 14.99 cents RMS L/R divergence vs 19.04 for sinusoidal quadrature, with a slightly higher peak slope. A smooth triangle approximation raises peak slope to .01482 from .01100 and max delay divergence to 5.81 ms in this setting. A raw triangle would flip its derivative at corners and impose abrupt pitch shifts, so the tested approximation uses a sine plus limited third harmonic. These experiments favor retaining quadrature for A and reopening trajectories only with a demonstrated placement benefit.

The two/three-tap prototypes use staggered 6–8.5 ms centres, separate phases, controlled crossfeed and wet taps of weights .64/.36 and .53/.30/.17, respectively. Unity sum normalizes coincident same-polarity taps. It cannot predict the energy of partially correlated taps at all frequencies. Median spread is 3.72/3.38 ms, with frozen left ripple 11.1/9.6 dB versus 15.8 dB for baseline. At the same Amount, the original percussion loses ~1.93/3.57 dB Side/Mid and three voices can introduce more small attack cues. Use 8/9 ms single-tap controls to account for shortening before interpreting topology. Frequency-dependent panning, zero or opposite phases and independent slow motion are meaningful E suboptions. A two-tap variant is the higher priority within E if the simpler tests fail. Preserve an audible distinction from Dimensional's same-centre anti-phase average. [Trajectory data](chorus-temporal-fusion/candidate-trajectories.csv) · [Candidate pulses and width](chorus-temporal-fusion/README.md)

### F · White Chorus

Offline model $u[n]=x[n]-g u[n-N]$, $y=g u[n]+\mathrm{tap}_\tau(u)[n]$, $g=1/\sqrt{2}$, $N$ at a 9 ms fixed centre. When the read coincides with the feedback tap, the frozen transfer is $(g+z^{-N})/(1+g z^{-N})$, magnitude unity for $\lvert g\rvert<1$. With the two delays unequal and a moving interpolation read this is approximate. The feedback uses the fixed tap, avoiding repeatedly shifting pitch on successive circulations. Algebraically stable fixed recursion still has an audible tail and feedback history; finite inputs, double/float headroom, decay, denormals and self-heal at extreme values need dedicated tests.

At A=.5 with linear external blend in the model, White with allpass interpolation shows median ~12 ms spread and ~14.1% pulse energy after 20 ms. The production-style feedforward has ~7.04 ms spread with none after 20 ms in the default frozen sweep. The coincident full-White control gives only ~0.42 dB ripple in a truncated 90 ms window while energy still persists beyond 20 ms. Off-centre allpass read and linear-interpolated version both lose spectral flatness. Mixing the allpass itself with an outer dry can reintroduce combing. These are useful counterexamples to equating spectral transparency with fusion. Low priority for this complaint.

### G · Mid-preserving Chorus

Two model variants inject a single modulated copy or a difference of two modulated copies of $Mid_{in}$ into original Side with opposite polarities:
`L'=L+g w, R'=R−g w`. The equations yield $Mid_{out}=Mid_{in}$, modulo operation rounding. A band-limited sister variant retains Mid while restricting Side frequency. The full neutral-path Mid nulls in the double models (below the −300 dB reporting floor). In the unnormalized A=.5 percussion trial the two-copy difference requires +4.78 dB Side gain to match baseline width. Complementary single-copy polarity needs +2.19 dB and can produce unusually focused negative phase in the delayed stereo component. After restoring width, a recognizable delayed Side attack can remain on headphones. On mono fold the new musical modulation disappears by design. This is promising where centre and mono are paramount, with the effect tending toward decorrelation or blending into Velvet's role. It is a gated potential module replacement, tied to the policy discrepancy. If considered, inject to existing Side without dropping it, and test true stereo, hard pan, anti-correlated source, both listening devices, full Amount and mono. [Candidate level and Mid null](chorus-temporal-fusion/candidate-audio.csv)

### H · Relative timing and PDC

Moving the dry reference to 14 ms in an offline control changes the relative wet range at default Depth to ±3.5 ms. Nominal inter-channel and pitch movement stay the same. The typical frozen impulse spread about its energy centroid falls to ~1.30 ms, even though there is a 14 ms fixed dry delay against the actual input. Absolute post-input late-energy windows in the CSV therefore cannot rank this control, while spread is invariant to a common time shift. Crossing zero relative delay can increase near-flange coloration and localization may change. The 14 ms in production is an artistic delay; it has no PDC ownership. Current OS group delay, integer dry compensation, Multiband phase alignment and bypass history are distinct contracts. A realizable through-zero layout may need newly reported fixed delay, lookahead, parameter-dependent alignment or a parallel monitoring arrangement. Review according to ADR-0005/0034/0035 and make no changes here.

### I · Frequency-selective wet shaping

Independent one-pole HP candidates 80/150/250/400 Hz have limited effect on broadband impulse spread (~7.02–7.04 ms) at fixed centre and reduce low wet contribution. LP at 3/5/7/10/15 kHz progressively attenuates the wet attack. At 7 kHz the spread is ~5.99 ms, and at 3 kHz it is ~4.89 ms. The combined 150 Hz/7 kHz case gives 5.95 ms spread and mean 15.54% energy after 12 ms at the still unchanged 14 ms centre. It reduces noise K-weighted Side/Mid by ~1.47 dB and percussion by ~3.58 dB. Study the level-and-Side matched files before inferring less doubling. Per-band Side reveals where the width moved. The prototype filter cascade is near −5.12 dB at 100 Hz, −0.17 dB at 1 kHz and −10.09 dB at 15 kHz, with group delay ~.76/.044/.007 ms at those frequencies and different phase in two branches. It changes phase/cancellation as well as tone. Its delay tails survive beyond the original taps, but remain small above 20 ms in the frozen measurements.

At A=1 simple wet-only EQ removes substantial out-of-band source energy. An additive complement $x+A[H(w)-H(x)]$ retains dry outside the passband and has no additional dry path latency. It reduces the 14 ms median spread to ~4.01 ms, while needing ~8.07 dB Side gain on percussion and ~4.44 dB on noise to match the baseline proxy. Opposite-polarity band-limited Side injection in G gives exact modeled mono and still variable width, adding a topology decision. The first I audition should hold A and delay fixed, compare LP alone against a modest HP/LP, then repeat with a selected shorter centre only after isolating both variables. IIR coefficient/sample-rate choices, pole memory and the Amount-zero branch must be transparent and prepared or reset along the existing lifecycle. Transient detection/envelope ducking is low priority. It risks pumping, envelope distortion, nonlinear recall, lower width during attacks and added state/CPU. Establish that static timing and static filtering cannot meet the goal before considering a detector. [Filter transfer](chorus-temporal-fusion/filters.csv) · [Candidate audio](chorus-temporal-fusion/candidate-audio.csv)

### Comparative evaluation

Values describe electrical evidence unless marked prospective. **Fusion and natural Chorus character require Level 5 for every row.** Grouping variants in the table preserves individual measurements in the sections above.

| Proposal | Unwanted doubling and transient preservation | Perceptual fusion and Chorus character | Width / mono | Spectral transparency | Pitch, Amount and Depth/Rate | Automation |
|---|---|---|---|---|---|---|
| A fixed short | Shorter gap with equal feedforward gain; direct first maintained | Strong first audition; very short highs can sound flanger-like | L/R shear unchanged; similar measured broadband width, changed mono comb locations | Similar depth, wider notch spacing | Same wet pitch, Amount and Rate/Depth law | Same target clocks, outputs shifted in time |
| A/B dynamic centre | Helps shallow settings; highest Depth gives some lag back | Plausible across slow/shallow cases | Retains quadrature, different mono/attack phase | Moving centre relocates notches | Static pitch same for same D; gains newly coupled if Amount also drives centre | Naive glide can stall/reverse source; needs new follower |
| B depth/rate cap | At 14 ms steady delayed attack persists | Pitch benefit likely on sustained/high Rate; cap alone insufficient | Can reduce fast-rate useful width, mono still colored | Changes notch travel rather than nominal spacing | Bounded steady slope, proposed semantic change, Depth still effective at slow Rate | Final slope and lag need separate limits |
| C blend remap | Can hide late energy by attenuation; equal-power leaves normalized duplicate | Full anchored voicing useful if requested; attenuation alone weak case | Wet gains reduce width and shift mono response | Unequal gains reduce troughs where they are unequal | Amount endpoint/progression change; D/f coupling in some variants | More lane dependencies; replay materially different |
| D interpolation | No millisecond timing change | Separate bright/clean option, possible increase in replica salience | Changes edge spectrum and mono null details | Improves some high-frequency errors, allpass phase caveat | Steady motion unchanged, integer handoffs can add error | FIR modular, recursive candidate state-sensitive |
| E multi-voice/phase | Shorter taps improve spread, added taps can expose more arrivals | More ensemble-like; maintain separation from Dimensional | Phase and panning tune width and fold; 0° fails mono widening | Shorter/coordinated taps smooth moving notches in model | More independent pitch paths, Amount voicing may differ | More phase/state transitions |
| F White | Delay tail increases time spread in trial | Spectral aim partly independent of fusion; low priority | Useful stereo possible; partial outer dry may comb | Coincident full model is allpass; modulation reduces transparency | More tail, no repeated modulated feedback shift | Feedback state and wet changes require safe re-entry |
| G Mid preserving | Mono attack maintained exactly; stereo has delayed opposing cues | Promising for centre; may become a decorrelator | Exact Mid, phase-sensitive stereo and gain match | Mono flat by construction, individual channels vary | Wet pitch moves in Side; depth width and Amount role change | Needs routing and filter/voice isolation |
| H relative alignment | Attacks closer in relative time, added reference delay | Could integrate motion at the cost of through-zero character | Wet timing difference retained; different centre localization | Near-zero relative delays strongly change comb | Same steady pitch, different timing contract | New PDC/transition problem if realized |
| I wet filter | Softens delayed edge. Energy moves across bands and may need width gain | High-priority complementary audition, full wet color trade | Reduced some bands of Side, altered fold. Complement retains out-of-band dry | Tunable phase/group delay and wet tone | Pitch slope unchanged; full Amount timbre changes | Additional state, coefficient and warm-history rules |

| Proposal | CPU/memory | Complexity | Audible backward compatibility | Architecture impact | Regression risk | Evidence confidence |
|---|---|---|---|---|---|---|
| A fixed | Same taps/rings/glides | Low | Recalled nonzero Chorus changes | Local constant, gated for compatibility/decision review | Low code risk, material sound risk | **Verified** mechanism and **Partially Verified** model-to-production inference |
| A/B dynamic | One or more new bounded followers | Medium | New delay clock under automation | Module maths, Depth/Amount mapping | Medium-high | **Partially Verified**, naive control failure reproduced |
| B cap | Per-block mapping, optional per-sample follower | Medium | Fast Rate/Depth and lane playback change | Semantic change and module maths | Medium-high | **Partially Verified** mathematically and offline |
| C gain | Static curve cheap, extra voice depends on design | Low to high | Changes Amount even with same serialized numbers | Parameter-semantic gate | High | **Partially Verified**; listening preference **Unverified** |
| D interp | Extra reads/FIR ops or IIR state | Low FIR, medium allpass | Tone may change, especially OS off | Local algorithm maths; shared path isolation | Medium, high if shared | **Partially Verified** numerics; audible benefit **Unverified** |
| E voice/phase | ~2–3× tap reads, can reuse rings | Medium-high | Image/comb changes | Core algorithm or subgraph | Medium-high | **Partially Verified** objective model; subjectively **Unverified** |
| F White | Fixed feedback-tap read, recursive interp/state | High | Changes tail, gain, stereo and restart | Feedback topology and algorithm ADR | High | **Partially Verified** equations and model |
| G Mid | Mid extraction, one/two taps, optional filters | Medium-high | Mono and Amount character change materially | Policy scope and DSP graph review | High | **Partially Verified** objective Mid null; fusion **Unverified** |
| H alignment | Dry delay memory/compensation and transitions | High | Fixed timing risk | Signal/latency gate | Very high | **Partially Verified** offline relative-time control |
| I filter | One/two IIR sections per wet channel; complement adds parallel state | Low static, high dynamic | Voicing and endpoint timbre change | Local or new graph/semantic review by design | Medium static, high adaptive | **Partially Verified** measurements; adequacy after matching **Unverified** |

## Compatibility, real-time cost and Architecture Review Gate

All options must preserve Amount=0 leaf identity and warm re-entry, Mix=0 at its applicable latency-aligned conditioned-dry boundary, transparent defaults, APVTS raw values, the oversampling scope, factor-only PDC, reset and snap semantics, click-free switch behavior, finite data recovery and denormal handling. Haas, Velvet and Dimensional remain control voices. Existing session/preset automation and A/B behavior are substantive sound contracts. A 9 ms constant changes the result of already-recalled **Vocal Air** and **Tape Chorus**, despite identical parameter IDs and bytes. User presets, host automation and both A/B slots can be affected wherever Chorus Amount is nonzero. Neither asset nor factory defaults require new metadata just for this investigation. [Factory definitions](../src/PresetManager.cpp) · [Compatibility policy](../docs/policies/COMPATIBILITY_POLICY.md) · [Parameter policy](../docs/policies/PARAMETER_COMPATIBILITY_POLICY.md) · [Session policy](../docs/policies/SESSION_COMPATIBILITY_POLICY.md)

Keep any new arithmetic inside a conventional-only branch of the module with explicit lifetime and reset coverage. A fixed centre would branch only in the already existing voice-dependent centre selection. A dynamic map, filter, multi-tap, routing or feedback path needs its own conventional state and coefficient ownership. Leave the Dimensional presets, legacy shared interpolation and oscillator, ring sizing, stored phase, wet/depth initialization and existing module transitions as controls. Additional state, if selected, should be allocated entirely in prepare, flushed by applicable reset and self-heal scopes, parameterized in physical time at the active working rate, and maintain correct history across parked blocks and voice/factor changes. Dry-copy filters in a complementary design need their own independent state. Reusing a shared `readFrac`/clock would couple scope. Any change to Dimensional's output requires its own decision and acceptance.

The ring-only memory per engine is 128 KiB at a 48 kHz host rate (8× capacity 16384 floats per channel) and 512 KiB at 192 kHz (65536 per channel). A keeps the footprint and adds no operations. Single static IIR wet filters are bounded, with at most a few scalar states per channel. A 2–3-tap topology with an unchanged max delay can reuse the two rings while multiplying tap reads. An allpass has a dependency chain, potentially independent per tap. A separate fixed feedback read and write changes cost and numeric conditions. A through-zero layout needs extra dry state or lookahead and has system-level latency implications. The leaf microbench records all seven cloud-run repetitions for parked/engaged Chorus and engaged Dimensional at 128-frame host blocks, factors 1 and 8. It illustrates a larger cost when processing active taps; the cloud timer and shared CPU variability prevent setting a performance budget from these numbers. No production cost was measured for a reimplementation of any candidate. Require the native Release bench, representative rate/OS/block sweeps, allocator liveness and realtime verification on approved code. [Leaf timings](chorus-temporal-fusion/leaf-cost.csv) · [Performance budget](../docs/architecture/PERFORMANCE_BUDGET.md) · [Realtime policy](../docs/policies/REALTIME_AUDIO_POLICY.md)

| Design class | Gate and owner review | Evidence required after approval |
|---|---|---|
| A fixed voicing | Local DSP retune with original stage order and control math. Owner review, Proposed ADR-0077 and Architecture Review with audible compatibility assessment. If applying to existing sessions would change their sound, resolve the compatibility exception or preserve their old result through an approved route. | Arrival and gain regression, complete unchanged state/latency checks, sample-rate/OS, synthetic and factory preset comparisons, Level 5. |
| A dynamic, B Rate/Depth and C Amount | DSP maths and changed host-control/automation meaning. Owner, Architecture Review and Proposed ADR required before production. Changing selected ranges/defaults/versioned IDs is a separate Registry gate. | Agreed semantics, bounded automation and settling, migration/legacy playbacks if adopted, tests of exact Amount/Mix endpoints, native Level 5. |
| D interpolation | A voice-specific primitive is local DSP maths. Document with an ADR under the DSP change lifecycle and obtain owner compatibility/voicing review. Changes to a shared path, contract or dependency are gated. A JUCE component substitution would need its own topology and dependency assessment. | Interp accuracy, valid ring/voice boundary, allpass stability if chosen, bit-exact Dimensional and host validation. |
| E multi-voice, F White, G Mid | Replacing core maths or routing requires a Proposed ADR. Additional state/graph edges, feedback and the DSP Policy conflict warrant Architecture Review. A phase constant alone is a local, audible spatial retune with compatibility review. | Allowed channel and state routing, tails or phase/stability, authored mono/stereo contract, Algo/OS transitions, known legacy renders and manual acceptance. |
| H alignment | Dry timing, graph, compensation or latency gate. Owner review and new/amended Proposed ADR before any realization, plus validation against Accepted ADR-0005/0034/0035. | Exact null/PDC across hosts, reset/transition continuity, compatibility migration and explicit round-trip audition. |
| I filter | A fixed wet-only subroutine is local voicing maths. A parallel dry/Side branch or new graph stage, dynamic behavior/meaning, altered latency or API is gated. Owner and DSP ADR review accompany any selected change, plus compatibility if sound or automation varies. | Independent high/low response and state tests, near-silence and poisoned history recovery, width/level matching and manual acceptance. |

A separate clock precision fix would alter rendered LFO timing, possibly in both voices. Select its scope and compatibility strategy separately. Rate error and perceptual importance are different questions. Selection cannot be inferred from baseline test success. Architecture Gate hard stops apply before implementing gated paths. [Gate](../docs/policies/ARCHITECTURE_REVIEW_GATE.md) · [Decision rules](../docs/policies/ADR_POLICY.md)

Compatibility options for owner review are keeping the current voice for existing sessions and evaluating a separately addressable optional voicing, or an approved versioned/explicit migration that demonstrably preserves legacy playback in applicable hosts. Both require design review and a normal checklist, with the model of presets, automation, sessions and A/B defined together. If a compatible route is unavailable, retain the current production behavior. An undocumented global retune would make prior saved material render differently. No migration, legacy mode, control, wording or sound revision is selected here. [Release compatibility checklist](../docs/procedures/RELEASE_COMPATIBILITY_CHECKLIST.md)

## Recommended sequence

1. Establish the owner's manual reproduction using the retained control and their actual problem material. Audition 14/9/8 ms at unchanged Amount/Depth/Rate and the matched cohort. Include a no-modulation and lower-wet control so that reduced width or motion cannot determine the preference. Decide the acceptable degree of flange-like coloration, transient definition and original Chorus intent.
2. If a shorter fixed centre consistently helps, review A first as the sole voicing change. Preserve the current nominal delay slope, phase, number of reads, crossfade, state, and latency design. Explicitly resolve compatibility and the Mid-policy scope before an implementation decision. The smallest A source footprint is a conventional constant, but the protection for existing users may have a larger agreed footprint.
3. If delayed attack edges persist at retained width, audition I first as LP alone, then a mild band-limited or complementary wet version. Track full-wet tonal balance and per-band width. If Rate/Depth instability persists, compare B separately with a smooth automation-safe target. Only then form a combined pair and recheck independent contributions.
4. If sustained and transient-rich material require different behaviour after those comparisons, evaluate a bounded dynamic centre with a separate velocity budget and a static frequency-selective wet voice. This is the strongest longer-term conventional direction. A short two-voice alternative is viable if a one-tap voice cannot retain thickness. If exact Mid preservation becomes a product requirement, evaluate G as a different design choice and verify its relationship to the existing widener identities.
5. Defer equal-power as a fix, interpolation-only as a timing solution, White Chorus for the reported attack problem, through-zero alignment requiring new PDC and transient detection without a demonstrated static limitation.

## Regression and acceptance plan for approved work

The entries below are prospective acceptance criteria and liveness controls. Where an audition must establish a musical threshold, the test explicitly uses a measurable baseline-derived differential or later owner-approved bound.

| Test and invariant | Stimulus, quantity and calibration | Would current fail a 9 ms target? Detects |
|---|---|---|
| Direct and secondary origins | Neutral leaf/engine/wrapper, frozen LFO at four cardinal phases incl. 0/90°, 16 moving phases, impulses and 9 kHz-windowed pulses at four base rates. On a 9 ms A target, direct gain must equal existing $1-A$, each wet time moves by ~5 ms (frozen within one working sample of requested fractional support), and wet timing bounds are 3–15 ms over full Depth plus one interpolation-support sample at each end. | Yes for wet timing. A unity/dry-only fake also fails the positive late-gain and Side witnesses. Run immutable 14 ms and one-working-sample delay mutants. |
| Transient spread, independent of reduction in gain | Neutral phase sweep A=.5, default D/f, record exact windows and divide by total impulse energy. Current model mean after 12 ms is 28.55%, 9 ms 8.24%. Initial 9 ms regression target ≤10% mean under the same frozen fixture and retain early/direct amplitudes and nonzero delayed energy. Validate those figures on the eventual float path before making the proxy blocking. 10% allows the observed 9 ms value plus a small measurement margin. | Yes. Wrong centre fails late energy. Quieter wet and dry-only controls fail paired gain/width guards. This threshold is a model regression discriminator. |
| Widening and useful modulation | Require wet L/R distance $2D\lvert\sin(\phi/2)\rvert$ within one-sample interpolation support per channel on frozen extremes. At default Amount/Depth/Rate report raw and matched K-weighted Side/Mid and three band energies for five saved synth fixtures. Initial A target ±1 dB broadband relative to baseline at that one setting, based on observed 9 ms differences under 1 dB. At extremes measure and audition instead of assuming the same match margin. | Legacy delay passes the width-only guard, and must fail timing. Phase-0 mono, muted wet and an excursion-suppressed clone must fail the positive controls. |
| Amount progression and pitch | Quantify coefficient gains at the seven Amounts, spectral ripple near .5, absolute Side for mono, true stereo and a single tonal counterexample. A must preserve the coefficient law, including full Amount prepared dry=0. Retain existing transparencies and prove useful change by output plus stereo witnesses. Use a level- and width-matched listening progression to set the subjective preference. | Current passes the law, and shares prior non-monotonic perception risk. Equal-power mutant changes absolute gains, wet-curve mutant shifts the equal-weight point, dry-only at full has wrong direct energy. |
| Depth, Rate and sample-rate independence | Use ramp resampling and analytic pitch at .05/.5/2/5 Hz, low/default/max Depth with production oversampling path and working-rate control. A must preserve nominal excursion, pitch slope and phase timing vs its same-clock twin. If B is selected, a .035 steady proof bound yields theoretical forward ratio $[.965,1.035]$ and −61.68/+59.56 cents. Adopt an automation-specific bound after owner qualification, with one scope independent from float-clock diagnostics. | Legacy passes A law, fails a .035 high-high slope gate. An always-zero modulation mutant passes a maximum-only bound and fails minimum slope/width witnesses at slow and engaging settings. |
| Automation and transport | Real processor snapshots on block boundaries with resets, .5→5 Hz steps/ramps, Depth steps, interrupted A/B/preset changes, Algo and factor swaps. Compare stable endpoints, actual onset, maximum source-time step and reference continuity. A retains existing glides and warm-tail behaviour. For dynamic/B require strictly positive source-time steps and a justified extra pitch cap while meeting a specified settling window from the audition. | Current passes scoped prepare/reset/switch controls. It fails any proposed modest full-depth step pitch cap on the measured near-extremum stimulus. Naive dynamic model fails forward-read. Missing snap/reset and stale-history mutants must distinguish these failures. |
| Mono compatibility | Fold mono input and true stereo before and after each stage. Check A retains predicted modeled mono phase/energy and record null residual for comparison. If G is selected, require the neutral input-Mid null to a bound derived from the rounded gain and channel sums for normalized finite test signals, before OS/filters whose phase is separately accounted for. | Legacy fails an exact dry Mid target, passes its own mix theorem. Route with same wet polarity both channels or a deleted input Side is a failing control. |
| Amount zero, Mix zero, defaults and PDC | Fresh and parked-zero Chorus after fed loud history, near-silent/FTZ, mono and stereo, tests at 44.1/48/96/192 and 32/64/128/256/512. Exact leaf/neutral OS-Off Amount-zero bits, exact neutral full-chain Mix-zero conditioned-dry ring null at selected-factor delay (including valid N2 histories) and unchanged A=0 OS filtering relative to immutable twin. Settled default bit identity and unchanged factor-only engine/host latency across Amount transitions. | Baseline passes scoped tests. Force one-sample latency error, stale history or stop advancing the parked ring and prove detection on re-engage. Reuse DSP 41/42/44/52/59/62 and State 126 as appropriate. |
| Non-finite data and RT | Existing poison/finite control matrix including Mod voices and OS state, Finite-default snapshots, recovery, near-silent data, max owned buffers, literal zero allocations in armed scope. Allocation/RTSan and TSan liveness and sanitizer lanes retain their existing gates. | Baseline matched covered scope of its suite. Deliberate unsafe test-only guarded path and missing self-heal controls prove the appropriate gates execute. |
| Dimensional, Haas, Velvet and saved-state isolation | Compare all three voices, four Dim modes, OS factors and realistic transition directions with immutable same-toolchain baseline twins. Require bit equality in unaffected paths that the approved design promises to preserve. Recall bit/registry fixtures, legacy sessions, presets including Vocal Air/Tape Chorus, A/B snapshots and automation. Exact IDs/ranges/defaults/serialization unless separately approved. Legacy audio target follows the approved compatibility plan. | Current self-twin passes. Change shared phase/init/interp in one negative control and verify it breaks affected twins. State controls distinguish byte equality from a changed session render. |

Run existing DSP and state matrices plus focused additions through the normal Release test runner. Required validation includes source/documentation/portability/realtime/citation and warning gates, ASan/UBSan, Valgrind, active-canary RTSan and applicable TSan/fuzz checks, pluginval deterministic plus randomized at the workflow's required strictness across VST3 and macOS AU, and the applicable native/manual checks. Consult [Testing Policy](../docs/policies/TESTING_POLICY.md), [Test inventory](../docs/procedures/TESTING.md) and [Level 5 procedure](../docs/procedures/LEVEL5_AUDITION.md).

### Manual listening acceptance, pending

Use the independent 14 ms reference, randomized same-parameter and matched-level/width pairs, a dry anchor and a deliberately reduced-wet or narrowed control. Include 8 and 9 ms, isolation of the shortlisted filter, and any later approved combined variant. The audition archive provides repeatable 48 kHz synthetic material, including four independently hosted production VST3 references alongside the 14/9/8 ms lab comparisons. Keep the modeled 14 ms comparator for same-implementation A/B. The real VST3 references calibrate that comparator. K-weighted level trim was under 0.014 dB, but waveform residual varies from −33.6 dB (keys/pluck) to −10.8 dB (percussion), relative to the modeled output RMS. Timing and fractional tap details matter on broadband inputs, so compare the production reference separately and repeat manual tests on actual approved plugin builds. Add owner-authorized acoustic percussion, piano, pluck, vocals, pads and representative stereo, including the report source. For each cohort, keep approximately matched perceived loudness, usable stereo width and effect strength. Adjust matching in a separate run, log the gains and assess unadjusted user-facing presets too. K-weighted and Side RMS matching are controls subject to critical listening, particularly for differences in transient bands.

Score single versus multiple attacks, onset clarity, whole-source image, bright/dark coloration, sustained pitch drift, rhythmic feel, spatial spread, centre wander, mono fold-down, and whether it still sounds like Anamorph Chorus. Score temporal fusion independently from localization and lag detectability. Compare isolated attacks and continuous material, mono→stereo and native stereo, headphones, matched loudspeakers and average mono. Include low/mid/full Amount, equal and unequal direct/late levels, and both aligned and unaligned references where applicable. In the DAW, also check preset/A-B restore, automation, hold/stop/start/seek, real-world block transitions, OS options and PDC. Retain blind trial ordering, dry/wet settings, plugin hash, OS/rate/host, bus topology, monitor setup and written judgments. An acceptable outcome must consistently improve the reported material without objectionable flare, centre motion, reduced width or erased modulation. There is no automated substitute or pre-set percentage preference threshold for this stage.

## Decision answers and evidence limits

1. **Legitimate conventional Chorus?** Yes. It is stereo delay modulation with independent quadrature reads, conventional parallel feedforward gains, and optional outer stages.
2. **Origin?** Original 14 ms voicing plus its use with near-equal direct/late gains. Quadrature and broadband delayed attacks add exposure. A later defect is not needed to produce the steady effect. Separate clock and automation limitations are measured.
3. **Is 14 ms significant?** Yes. It leaves a prominent broadband secondary arrival even at shallow Depth, and controlled centre reduction changes arrival timing without weakening the tap gains.
4. **Is Amount significant?** Yes. Near the midpoint the original and delayed components have comparable amplitude. Full Amount removes local dry when snapped, changing the per-channel result toward vibrato.
5. **Do control roles need reconsideration?** The overlap with global Mix is real under neutral conditions. Keep their roles for the first trial. Revisit host semantics only when a deliberately anchored full Chorus or differently shaped intensity control is selected.
6. **Is the modulation range excessive?** Default phase gives up to 4.95 ms stereo wet separation alongside a larger dry/wet gap. At maximum settings 8.49 ms and roughly −362/+299 cents are available. Those are large motions for transparent thickening. Audibility criteria and intentional extreme voicings remain owner decisions.
7. **Would shorter delay and improved mapping suffice?** The fixed shift directly improves the measured timing without sacrificing meaningful width in the default cohort. Rate mapping addresses a different pitch problem and should stay independent until audition. Audible sufficiency remains **Unverified**.
8. **Is a different topology materially better?** No such result is established. Mid injection delivers exact modeled mono and multi-tap can reduce frozen ripple, but both change the listening objective, and White adds late energy. Data support auditions for targeted needs.
9. **What is experimentally verified?** Actual path arrivals, A×M equality in the neutral case, phase/pitch clock effects, nonzero Depth floor, OS and conditional reconstruction differences, and historical invariance of the key topology. Candidate ranking uses offline proxies. Physical product preference remains **Unverified**.
10. **Which are gated?** Any material approved sound change goes through owner compatibility assessment and DSP review. Changed controls/automation (A dynamic/B/C), core routing/feedback (E/F/G), graph/latency (H), additional graph or state behavior (some D/I paths) require the applicable formal review. Fixed A is a small module change that still merits the recorded compatibility gate. See the per-option table.
11. **Smallest justified improvement?** Compare a fixed 9 ms conventional centre against 14 and 8 ms with everything else held constant. It is a proposed local voicing decision pending human selection, with no source edit in production.
12. **Long-term direction?** A bounded centre/excursion design with a separate velocity limit and statically shaped wet band, evaluated component by component. Use G if exact Mid emerges as a binding product requirement and audition supports the different Chorus character.
13. **Required acceptance?** Replay the temporal, pitch, stereo/mono, endpoint, state, transition, latency, RT and unchanged-voice oracles above and the existing release validation. Level 5 must decide musical sufficiency on real material and listening environments.

Unresolved decisions for the owner include the neutral-reference audition material, desired strong Rate/Depth character and full-Amount endpoint, the binding scope of exact Mid preservation, whether to scope clock precision independently, and the compatibility strategy for existing Chorus uses. No forced rewrite follows from these findings.

The retained evidence distinguishes source behaviour (**Verified**), bounded historical and lab-to-production inferences (**Partially Verified**), and prospective perceptual or cross-platform estimates (**Unverified**). Mono→mono is **Not Supported** by the product bus contract. A real native macOS reference host run, acoustic-room testing, native non-Linux host runs, protected cross-platform cost, and human Level 5 acceptance were outside measured evidence. The fresh baseline Linux Release DSP suite measured 5,778 checks and the state suite 16,556 checks, each with zero failures, including filesystem isolation controls. The investigation does not certify new shipping binaries. Full cross-platform CI, pluginval and Level 5 are eventual implementation acceptance requirements. [Build and validation record](chorus-temporal-fusion/validation.txt)

The formal decision stops at [Proposed ADR-0077](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0077-chorus-temporal-fusion-voicing.md), pending owner review.

## Owner selection and implementation checkpoint — 2026-12-01 UTC

The owner selected 9 ms and authorized the minimal conventional Chorus
retune subject to compatibility and Architecture Review. This closes the
centre-delay comparison. The intended one-line change is in
`ChorusEngine::processBlock`, from `isDim ? dimBaseMs : 14.0f` to
`isDim ? dimBaseMs : 9.0f`. The current branch is `work` at
`07169286357dee133e6e313cc4af9278047341fd`, with the investigation's
documentation and evidence already present. The production source still uses
14 ms. The separate Dimensional arm uses its own Mode constant, including
14 ms in Mode 3. The intended edit would preserve that arm and the shared DSP
implementation. [Current delay expression](../src/dsp/ChorusEngine.cpp) · [Owner decision](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0077-chorus-temporal-fusion-voicing.md)

| Depth | Existing 14 ms nominal tap range | Selected 9 ms nominal tap range |
|---:|---:|---:|
| 0% | 13–15 ms | 8–10 ms |
| 25% | 11.75–16.25 ms | 6.75–11.25 ms |
| 50% | 10.5–17.5 ms | 5.5–12.5 ms |
| 75% | 9.25–18.75 ms | 4.25–13.75 ms |
| 100% | 8–20 ms | 3–15 ms |

The existing excursion, quadrature and rate mathematically determine the
slope and wet inter-channel difference. Changing the constant alone would
shift the nominal trajectory without changing either quantity. The retained
offline results are 7.04→4.68 ms median impulse energy spread and
28.55→8.24% mean energy after 12 ms. These are model results. The actual
14 ms traces, source hashes and preselection audition archive remain the
evidence for the baseline. [Candidate measurements](chorus-temporal-fusion/candidate-pulses.csv) · [Baseline validation](chorus-temporal-fusion/validation.txt)

### Audible compatibility assessment

The retained annotated sources for `0.9.9` (`c4f390f9`), `0.10.0`
(`4c136881`) and `0.10.1` (`8a0bdbc0`) each contain the 14 ms
conventional arm. Existing sessions and user presets restore Algorithm,
Amount, Rate and Depth from parameter data. A/B slots restore their own APVTS
values. The centre is a module constant outside those values. A global
substitution would therefore apply to fresh and recalled Chorus alike.
With nonzero wet contribution, the same automation values would move the
wet signal through a differently timed tap. At a frozen phase, the 5 ms
difference is 240 frames at 48 kHz before interpolation or surrounding
processing. Changing Depth shifts range endpoints around the new centre.
Changing Rate sets the trajectory speed. Neither can recover the older
trajectory centre using the existing controls. Evidence **Verified** for
the source and prior tagged constants, **Partially Verified** for the
prospective render, and **Unverified** for subjective acceptance.
[Parameter registry](../docs/architecture/PARAMETER_REGISTRY.md) · [A/B and state registry](../docs/architecture/SERIALIZATION_REGISTRY.md#ab-child)

| Factory preset | Stored Chorus settings | Nominal tap range with the same values |
|---|---|---|
| Vocal Air | Amount 40%, Rate 0.35 Hz, Depth 28%. Width 105% and global Mix 90% where active. | 11.6–16.4 ms → 6.6–11.4 ms |
| Tape Chorus | Amount 60%, Rate 0.8 Hz, Depth 50%, Drive 2.5 dB. | 10.5–17.5 ms → 5.5–12.5 ms |

These are the wet tap ranges inside Chorus. The full preset outputs also
include their other processing. Loading the same values and preserving the
factory or user preset identity does not guarantee the same sound.
[Factory values](../src/PresetManager.cpp)

### Compatibility checklist disposition

| Release checklist item | Disposition at the hard stop |
|---|---|
| 1. Parameter IDs and ranges | **Source check only.** Current registry matches the baseline. The intended constant is outside the registry. Candidate verification pending. |
| 2. Serialization schema | **Source check only.** Current reader/writer and legacy formats match the baseline. No approved format or migration change. Candidate verification pending. |
| 3. Presets | **Blocked.** Structurally loadable values would drive the new tap. Preserving prior user and factory sounds requires a reviewed compatibility plan. |
| 4. Pluginval | **Pending.** There is no 9 ms production build to validate. |
| 5. Host matrix | **Pending.** Needs the actual candidate and applicable native hosts. |
| 6. Latency reporting | **Source check only.** The intended change is to the artistic wet delay. Factor-only PDC is separate. Candidate engine/host verification pending. |
| 7. Automation playback | **Blocked.** Unchanged lanes would retain their values and change the wet timing during engaged Chorus. Legacy playback needs an explicit plan. |
| 8. Session reload | **Blocked.** The same stored state, including A/B slots, would select the global retune. An approved path to the prior sound is required. |

The [Compatibility Policy](../docs/policies/COMPATIBILITY_POLICY.md#the-contract)
requires previously shipped sessions to reload to the same sound with
automation and presets intact. Its exception requires an ADR, a migration
plan preserving old sessions, a passing [Release Compatibility Checklist](../docs/procedures/RELEASE_COMPATIBILITY_CHECKLIST.md)
and human Architecture Review. [Session Compatibility Policy](../docs/policies/SESSION_COMPATIBILITY_POLICY.md)
also requires sound to reproduce on recall. A migration or legacy playback
mechanism was expressly reserved by the owner. The implementation boundary is
the edit to production DSP. To proceed, the owner must authorize a specific
legacy-playback plan for human Architecture Review or explicitly amend the
binding compatibility requirement through ADR governance. Selection of 9 ms
settles the voicing.

At this checkpoint, the work consists of the decision record and
compatibility assessment. Candidate builds, production measurements,
regressions, same-toolchain checks of unaffected algorithms, and actual-plugin
14/9 ms audition materials are pending. The existing archive contains actual
14 ms renders and offline models. Level 5 is Pending. KI-038, KI-039 and the
other independent findings remain open under their investigation records,
including the [Mid-preservation discrepancy](#documentation-discrepancies-surfaced-before-design-selection).

## Independent clock recheck 2026-12-05 UTC

Reviewed production commit `e1607daff23bdd2bb9840cd1c63a4dd5655d9d15`.
PR #256 superseded the 14 ms conventional-Chorus implementation implicated
in KI-038. The replacement has a direct and delayed path, and the approval in
ADR-0080 applies to the tested native audio. The historical recordings and
conclusions above retain their original scope.

For KI-039, the current Dimensional voice carries a float phase and adds a
float increment once per working sample. It seeds a double-precision in-block
oscillator from that phase at each block start. The probe observes the carried
state in the production leaf on both sides of the first wrap. The measured
phase after eight complete periods is checked against an independent float
recurrence, with a double-precision clock as the reference. It also compares
actual samples across fixed and variable processing partitions. Equal sample
counts leave the carried float phase bit-identical. The changed timing of
double-oscillator reseeds explains the partition-dependent rendered samples.

| Mode at 192 kHz and 8x OS | Nominal Hz | First period, working samples | Eight-period average Hz | Relative error |
|---|---:|---:|---:|---:|
| Subtle | 0.40 | 4,002,067 | 0.383802 | -4.050% |
| Classic | 0.50 | 3,204,598 | 0.479311 | -4.138% |
| Wide | 0.62 | 2,418,648 | 0.635066 | +2.430% |
| Lush | 0.75 | 2,082,223 | 0.737673 | -1.644% |

The clock error depends on rate, factor and preset. The largest
observed fixed-versus-variable peak sample difference was 0.0012421 on the
probe's Lush signal at 48 kHz and 4x OS. The separate conventional-Chorus
phase agreed with its double reference within 5.4e-11 cycles in this matrix.
This test makes no claim about native audibility or a replacement's compatibility.

The same probe measures ordinary Amount automation without snapping it to
the target. In both voices, the 0-to-100% ramp settled at 0.999542236 after
116,321 working samples (75.73 ms) at 1.536 MHz, while a separate administrative
snap reached exactly 1.0. Upward and downward interior targets had smaller
rounding residue; the zero-Amount output identity and warm-history route were
exercised separately. The snap witness copies the ordinary plateau and proves
the positive full-Amount plateau differs from the target before snapping.
The output reference still uses a separate exact-coefficient copy. The
positive fixed point is a measured limitation of
float exponential smoothing. This probe establishes no audible defect or
positive-Amount exact-endpoint requirement.

The [source](chorus-temporal-fusion/current-clock/ChorusTiming.cpp),
[raw results](chorus-temporal-fusion/current-clock/chorus-timing.csv) and
[checksums](chorus-temporal-fusion/current-clock/SHA256SUMS) are a new leaf
diagnostic. Run from the repository root on x86-64 with GCC 14.2 and the same
Release arithmetic flags. The probe sets FTZ and DAZ on the test thread.

```sh
c++ -std=c++23 -O3 -DNDEBUG -march=haswell -ffp-contract=off -Isrc \
  worklogs/chorus-temporal-fusion/current-clock/ChorusTiming.cpp \
  src/dsp/ChorusEngine.cpp -o /tmp/anamorph-chorus-timing
/tmp/anamorph-chorus-timing > /tmp/anamorph-chorus-timing.csv
cd worklogs/chorus-temporal-fusion/current-clock
sha256sum -c SHA256SUMS
cmp /tmp/anamorph-chorus-timing.csv chorus-timing.csv
```

The 804 CSV lines match the [original probe and measurements at the first review head](https://github.com/skyRolly/Anamorph/tree/4cceb5eb2c8454dfcc8299a907ee52d2ec9a1e5c/worklogs/chorus-temporal-fusion/current-clock)
byte for byte. To test snap sensitivity, copy `ChorusEngine.cpp` and
`ChorusEngine.h` to a temporary `dsp/` directory. Remove only
`currentWet = amount;` from `snapToTargets()` in the copied header.
Build the diagnostic against that copy, placing the temporary parent before
the repository include paths, as in this command from the repository root.

```sh
c++ -std=c++23 -O3 -DNDEBUG -march=haswell -ffp-contract=off \
  -I"$scratch" -Isrc/dsp worklogs/chorus-temporal-fusion/current-clock/ChorusTiming.cpp \
  "$scratch/dsp/ChorusEngine.cpp" -o "$scratch/chorus-no-snap"
"$scratch/chorus-no-snap" chorus
"$scratch/chorus-no-snap" dimensional
```

Both focused negative controls exit 1 at the public snap check. With the
unchanged header both exit 0. The earlier probe ran to completion without the
assignment because its snap test started at the exact target.

A unified double-precision Dimensional phase and increment is a candidate
for separate compatibility and human Architecture Review. Validation should
retain the original output as a negative control, exercise resets and
Chorus-to-Dimensional transitions, and check native long-tone behavior.
