# ADR-0009 — Crossover Nyquist clamp + engine-wide NaN/Inf self-heal; no output clipper

**0.10.0 processor-boundary clarification (Accepted ADR-0067, 2026-10-30):**
a non-finite APVTS raw value is now mapped to its declared finite default before the engine
sees it. Processor Density therefore targets 0.5, with the corresponding Level-Match
invalidation, rather than inheriting the engine's prior held Density. Direct engine/module
NaN protections and DSP tests 64/74 remain unchanged. Historical measurements below retain
their original scope; State tests 128/138 and 146/147 cover the approved processor behavior.

**Status:** Accepted

## Context
Automating a Multiband split toward Nyquist (4 bands crowded high) pushed the ordered separation
above Nyquist, where Linkwitz-Riley coefficients blow up — a "+600 dB" burst that stuck one
channel and killed the other. A single NaN could also latch a meter envelope at NaN forever.

## Problem
The instability must be fixed at the source (not masked by limiting), and a stray non-finite
sample must not poison the output or meters. Adding a 0 dBFS clipper would harm dynamics/headroom.

## Options
- **A. Add an output limiter/clipper.** Rejected — destroys headroom; masks the real cause.
- **B. Clamp crossover frequencies Nyquist-safe + per-sample NaN/Inf self-heal.** Chosen.

## Decision
- Every crossover (Multiband, dry-align bank, Solo monitor, Mono Maker) clamps cutoffs to
  `[20, 0.45·sr]` with the 1.1× ordering enforced **top-down**, so separation can never lift a
  cutoff past Nyquist (the source fix).
- An engine-wide **per-sample** NaN/Inf guard replaces only non-finite samples with 0 and resets
  the stateful nodes (self-heal) — it is **not** a level limiter and never alters valid audio.
- Meters clamp every sample finite and flush any non-finite envelope back to its floor.
- **Confirmed: there is no 0 dBFS clipper anywhere** — dynamics and headroom are fully preserved.

## Consequences
- Extreme crossover automation stays bounded and NaN-free (test).
- Meters always recover after a non-finite burst (test).
- The plugin self-heals instead of needing a Multiband off/on.

## Implementation note — 2026-09-22 (PR #155, road-map R7)
The decision above was not fully implemented until this date; the gap is recorded rather than
closed silently. The guard reset every stateful node **except the wet-amount glides of
`HaasProcessor` and `VelvetNoise`**: `currentAmount += k·(target − currentAmount)` cannot leave
NaN, and neither module's `reset()` touched it. One non-finite `amount` from the host — JUCE's
parameter path passes NaN through — made every later block non-finite, and the guard zeroed
every block. Measured through the processor: **−180 dB** for Haas and Velvet after the host was
finite again, through a stop and play and through a host reset, until a re-prepare. Both
`reset()`s now reseed a non-finite glide to 0, parked identity (`src/dsp/HaasProcessor.cpp:49-50`,
`src/dsp/VelvetNoise.cpp:79-80`), and leave finite state untouched, so every other caller is
bit-identical. The decision is unchanged; the code now matches it. Regression coverage: State
test 123 (the parameter path) and Test 59 (a non-finite audio burst — under gcov the guard's
scrub-and-reset block had run zero times in either suite). Not this ADR's: an extreme but
*finite* burst passes untouched, as decided, and leaves Level Match displaced for seconds — an
ADR-0007 question (worklog `R7_PRODUCTION_PATH_COVERAGE.md`, §F14).

## Implementation note — 2026-09-24 (non-finite parameter state)
R7's note above said the code now matches the decision. A census of every continuous parameter
(worklog `NONFINITE_PARAMETERS_AND_F13.md`) found **two more glides of R7's shape** —
`current += k·(target − current)`, with a `reset()` that never reseeds it — and they now **ignore a
non-finite target**, the rule `MonoMaker::process()`'s own glide already followed
(`abs (current − NaN) > 0.05` is false):
- **Velvet density — production-reachable.** A host's NaN, and the text "nan" typed into the value
  box (the parameter's own text parser returns NaN), reach the raw parameter. The glide absorbed
  it, `updateWeights` never ran again, and the output stayed finite, so the self-heal never fired:
  the density froze through a host reset and every later knob move until a re-prepare that saw a
  finite value, and a re-prepare while NaN built zero taps (Velvet silent at any Amount).
  `VelvetNoise::setDensity` now keeps the last finite target (`src/dsp/VelvetNoise.h:38-40`).
- **Mono Maker cutoff — engine API only.** The parameter's range maps a host NaN to 500 Hz before
  the engine sees it (and −Inf to 20 Hz), so no production path delivers one. Through the engine
  API, `snapToTargets()` — run by every `prepare()` — copied a NaN target and the output was muted
  through a finite value, a host reset and a forced swap until a finite re-prepare. It now keeps
  the current cutoff, re-clamped to `[20, max(1000, 0.45·sr)]` for the rate being prepared
  (`src/dsp/MonoMaker.cpp:23-24`). Across a 96 to 44.1 kHz re-prepare, a 30 kHz
  cutoff sat above Nyquist and the output went unstable while finite (INC-003's class, measured
  on the first version of the guard). The ±Inf clamp is unchanged.

Finite values are bit-identical (186 finite legs hashed before and after here; an independent
check found 945 more identical). What a non-finite value produces depends on history: Velvet keeps
its last finite density target, and Mono Maker keeps its current cutoff (a live NaN already froze a
cutoff glide in flight); a fresh engine keeps the module's initial value (density 0.5, 120 Hz).
Regression coverage: Test 64 (the engine) and State test 128 (the parameter path, including the
value-box text).

- **Level Match — a node the guard did not reach.** `LoudnessMatch` publishes NaN from a non-finite
  input sample until the guard's `loudness.reset()` later in the same `process()` call, and in
  between the engine made that reading its match target: `decibelsToGain (NaN)` is 0, finite, so the
  guard never saw it, and it does not reset `matchGainSmooth`. A burst (a NaN in every 97th sample
  for 1 s) therefore ramped the applied gain to silence with Level Match on — 164–165 of 187 blocks
  exact zeros against 0–2 with it off. A NaN reading now keeps the current target
  (`src/dsp/AnamorphEngine.cpp:2435-2454`); every finite reading is unchanged. Test 65. The gain the
  full `loudness.reset()` discards after the burst is the owner question below, not changed.

**Recorded, not changed:**
- **Decision bullet 1 holds for finite values only.** `jlimit` passes NaN, so the crossover clamp
  does not bound a NaN split. A NaN crossover (Multiband, Band Solo) is inert while live, mutes
  after a reset, a prepare or a structural move, is caught by the self-heal, and recovers one block
  after a finite value — it latches nothing, which is this ADR's self-heal working as decided.
- **What a non-finite parameter value should mean is an owner decision** (ADR_POLICY: parameter
  semantics). Today, while a value is non-finite, several controls mute or change the sound
  (Width, Haas Delay, Chorus Rate / Depth, Output Gain, the multiband widths and crossovers mute;
  Mix plays fully wet), and the self-heal's full `loudness.reset()` discards the Level-Match
  gain; Mono Maker Freq's range already turns NaN into 500 Hz. The measured candidate — a
  stateless guard in `ParamPointers::toEngine`, non-finite → the parameter default, covering all
  three callers — removes every mute, but chooses a meaning (an Output Gain NaN would play at
  0 dB), so it is not applied here. The worklog states the options.

## Structural Level Match recovery (HD-44 refinement)

The 2026-09-22 finite-reading comparison above describes the original
NaN-target guard. On the Mix-zero candidate, Match recovery resets the
matcher and clears its evidence on `monoMakerFault` or on
`nonFinite && (invalidMeasureInput || !std::isfinite(publishedMatch))`.
A diagnostic Mono Maker can report lost pre-Measure state while the final
output is finite. A downstream output fault with a valid Measure
observation preserves the matcher's analysis and publication. See
src/dsp/AnamorphEngine.cpp:2666-2680.

The reset leaves the current finite gain held through rejected and silent
intervals. A valid non-silent Measure update with a finite result releases
the hold through the existing smoother. An actual A/B remembered-result
restore also clears the presentation hold and lands the destination gain,
including during silence. The destination recovery restriction still
controls later audible-edge landing and Apply. See
src/dsp/AnamorphEngine.cpp:994-1010.
See [ADR-0075](ADR-0075-mix-zero-recovery-ownership.md).

The Mix-zero candidate also repairs an invalid live Multiband split
left by a malformed direct engine request. Its next finite, clamped
target must fit the bank's live order. The affected split and its Dry
and Wet companions then share the repaired coefficients. This direct
API witness does not establish reachability through the registered
parameter reader.

## Related code
- `src/dsp/lr4_production/MultibandWidth.cpp:122-141` and `src/dsp/lr4_production/SoloMonitor.cpp:65-83` (clamp and order); `src/dsp/lr4_production/MonoMaker.h:41-44` (setFrequency clamp). The diagnostic target setter is at `src/dsp/MultibandWidth.cpp:160-182`.
- `src/dsp/AnamorphEngine.cpp:2603-2680` (NaN/Inf self-heal)
- `src/dsp/LevelMeters.h:98-102, 167` (`sanitize`)

The direct Multiband Width and Solo Monitor `prepare` calls clamp an
out-of-range retained cutoff vector at the new owning sample rate before
reset installs either bank. Both use the existing cutoff setter. Engine
prepare already applies the current parameter vector through `updateDerived`
and resets before the first process call. The `--crossover-reprepare` DSP
check covers both direct calls and the engine route for 96 to 32 kHz.
The retained 17 kHz split becomes 14.4 kHz and an in-range split stays exact.

Evidence [Verified]:
- Source: src/dsp/lr4_production/MultibandWidth.cpp:122-141; src/dsp/AnamorphEngine.cpp:2603-2680; src/dsp/LevelMeters.h
- Tests: testCrossoverAutomationSafe, testMeterRecoversFromNaN, testNoBadSamples,
  testNonFiniteBurstSelfHeals (Test 59), testAHostNanParameterDoesNotLatchTheChain (State test 123),
  testNonFiniteGlideTargetsDoNotLatch (Test 64), testNonFiniteBurstKeepsLevelMatchAudible (Test 65),
  testANonFiniteVelvetDensityDoesNotFreezeTheDensity (State test 128)
- History [Partially Verified]: CHANGELOG.md [0.8.2], [0.8.3]
- Related incidents: `../../POSTMORTEMS.md` INC-003 (crossover explosion), INC-004 (meter NaN-latch)

## Mono Maker retained cutoff on re-prepare - 2026-12-19 UTC

The owner approved the prepare-only correction to the Nyquist-safe cutoff
contract. After accepting the new sample rate, both Mono Maker profiles
re-clamp the stored finite cutoff with the existing setter before snapping
the filter. A retained 30 kHz cutoff becomes 19,845 Hz on a 96 to 44.1 kHz
re-prepare. A later direct prepare at 96 kHz keeps 19,845 Hz without a
new cutoff request. The NaN path still keeps the current cutoff bounded for
the new rate. The live glide and the engine's parameter reapplication
retain their existing operations.

This is a prepare-time amendment to the original production source copy
recorded under HD-37. The build still selects the production copies for
shipping targets and the wider LR4 candidate for opted-in diagnostics.

Evidence [Verified]:
- Source: src/dsp/lr4_production/MonoMaker.cpp:7-19 and src/dsp/MonoMaker.cpp:7-19 (prepare);
  src/dsp/AnamorphEngine.cpp:167-169,213,1377 (engine parameter reapplication and snap).
- Test: tests/mono_maker_reprepare_tests.h (direct owner and engine first-block comparisons in both profiles).

## T-01 implementation correction — validate raw delay readback

The established output-finiteness requirement has no approved raw-bypass exception.
Historical ER-DSP-04 fixed the correlation-meter latch, while noting that bypass
could reintroduce non-finite raw samples after the processed-output guard. Test 59's
original Stereo/non-bypassed matrix did not exercise that path. Its assertions are
preserved and extended by `testNonFiniteBypassBoundary`.

A non-finite sample can be captured by the raw delay, then discarded by Left/Right
Only input conditioning. The processed output is finite, so the existing guard
correctly performs no reset; its conditional bypass-scratch clear never runs. Every
read from the existing raw delay into `bypassDryScratch` now substitutes zero for a
non-finite value. This covers both bypass and forced-duck consumers and history
recorded by the unchanged write-only path. The ring can retain invalid bits until
overwritten, but no consumer receives them: all reads pass through this boundary.
Finite values, including signed zero and headroom above unity, copy unchanged.

Alternatives considered: normalizing on every raw-ring write would also close the
path, but adds work to the common write-only branch; normalizing only in the final
bypass blend leaves the earlier forced-duck consumer uncovered; moving/duplicating
the processed-output guard would alter stage placement and require Architecture
Review. The selected check is within the existing raw-capture/readback node, with
no new node, signal-order change, thread path, buffering or reset-order change. It
implements this accepted requirement rather than choosing a new contract.

D-01's endpoint selection is independent: coefficient zero must retain processed
bits, interior coefficients keep their blend, and coefficient one must select the
validated raw sample. Tests cover the unmodified blend and combined correction.
D-02 remains distinct: an extreme finite sample (about `1e38` at +24 dB Output Gain)
can overflow the processed path and trigger its existing whole-scratch clear,
muting an unaffected channel. A finite-only readback check deliberately does not
change that reset or its Level-Match consequences. No broader scratch/reset
redesign or finite-audio limiter is authorized here.

## D-02 implementation correction — retain independent raw bypass data

Baseline: merged main `d428cc0a4d21c6a4804c9aad8b85d7fd68eb5c61`, after #233/#234.
A finite left sample near `1e38`, +24 dB Output Gain, Bypass On and a 64-sample
block reproduced 64/64 zero samples in the otherwise valid right channel (`0.25`).
The processed-output guard cleared both channels of the already finite raw scratch,
then discarded raw-delay history. Its stateful wet resets were necessary; those
raw clears were not, because T-01 validates every raw read before either consumer.

The same existing guard now retains raw scratch and ring contents. Stateful module,
Level-Match, conditioned dry and OS compensation resets retain their order and
scope. Non-finite raw history remains inaccessible without validation; inactive
scratch is refilled before any consumer can read it. Prepare/explicit reset keep
clearing raw history. This restores the existing valid-audio requirement inside
nodes 0b/6b without a graph, stage, threading, latency or parameter change.

Alternatives: retaining scratch alone still failed 140/1,512 focused assertions
because later latency reads lost valid history. Selectively scanning or clearing
raw poison adds work already performed at every read. Retaining the limitation
would preserve a reproducible valid-audio mute despite the small local correction.
Moving/adding a guard or redesigning self-heal is unnecessary and would need the
Architecture Review Gate. R-01 is an independent interpolation failure.

Evidence [Verified]: `testSelfHealRetainsRawBypass`, Test 59 extension, also
`AnamorphTests --bypass-selfheal-probe`; 1,512 assertions, 252 failures on the
baseline and zero with this correction. The independent R-01 regression still
fails 54/756 assertions with D-02 alone. These are production-engine witnesses,
not native-DAW incidence evidence. Earlier implementation notes retain their
historical scope; no accepted Decision is amended.

### D-02 regression-oracle review correction — 2026-11-11

Review of PR #235 found that its Drive-on premise assertion could pass without an
observed wet self-heal. The final Test 59 oracle asserts the finite Haas spike's
scrubbed sample only for Drive-off cases. A temporary counter at the actual production
branches showed that Haas/Drive-off does not engage the wrap at selected 2x/8x; with
Drive 6 the wrap runs but this finite input remains finite. The added
`testD02WrappedModulationSelfHeal` covers Chorus/Dimensional with Drive off, where the
wrap actually runs and the same `1e38` / +24 dB spike produces four wet non-finite
samples and one self-heal block per engine. Its latency-aligned finite response differs
from the base-rate control; current raw scratch and next-block raw history are checked
by float bits. The final focused probe passes 1,358 checks. Independent controls fail
on restored scratch clearing, history clearing, disabled wet scrubbing and removed
modulation-only wrap activation. The earlier 1,512 / 252 / 140 measurements above
retain their original pre-review oracle and remain historical evidence. No production
code, reset order or ADR-0009 behavior changed in this review correction.

## Conditioned dry history after self-heal — N2-04

The D-02 note above records the scope at its own implementation date. The
separate N2-04 correction preserves valid conditioned dry delay slots when the
existing processed-output guard fires, while zeroing only non-finite slots
before later reads. Aligned dry and oversampling-compensation history still
clear; raw bypass retains D-02's independent validation. The fixed-size scan
replaces an existing bounded clear on the exceptional path. Prepare and host
reset semantics, stage order, latency and the accepted decision above do not
change. The [focused record](../../../worklogs/N2_04_CONDITIONED_HISTORY_0.10.2.md)
distinguishes original-clear and unsafe-unconditional-retention controls.


## Multiband Enable interior arithmetic - HD-08, 2026-12-06 UTC

HD-08 permits wider convex interpolation only when finite operands
overflow the ordinary interior difference. The change applies to
both uses of the shared Enable kernel. N2-03's exact endpoints and the
ordinary interior float expression remain in force. An already invalid
aligned Dry slot and persistent bank failure need distinct recovery. Under
HD-14 and HD-19 ADR-0074 owns both recovery routes and the consuming Mix
arithmetic. This branch carries the shared Enable kernel only. The earlier
slot-only design remains evidence at `ee9f01c89788460c2ec7052f63817590dd263fb0`.

In the selected 48 kHz reproduction, the shared Enable blend produces
finite aligned Dry in both directions at OS Off and 4x. The otherwise
unchanged downstream Mix dry-source difference can still overflow
with individually finite opposing inputs. A diagnostic at that later
stage confirms this separate mechanism. A real Wet-side Enable trigger
remains unestablished.

## LR4 exceptional arithmetic - HD-07, 2026-12-06 UTC

The owner approved wider arithmetic for LR4 split and dedicated allpass
only when finite valid input/state overflows the ordinary float path.
The JUCE-equivalent ordinary arithmetic remains the contract. Validate
both outputs and all consumed next states before committing recovered
values. An unrepresentable result or invalid state uses affected-lane
finite-output recovery. An independent lane retains its filter state.
Latency, graph and dependences keep their existing contracts. Candidate
verification remains separate.

The first candidate hid faults in incoming audio from the existing
upstream recovery. It failed two F14 assertions. The corrected version
keeps an invalid upstream sample observable without committing new LR4
state. The full DSP suite then passed 5,816 checks. All 32 engaged and
five transition twin-dump records match the same-toolchain parent.
At 48 kHz, 128 samples, OS Off and 256 measured blocks, Callgrind
counted +7.8%, +16.2%, and +22.3% whole-engine instructions for the
two-, three-, and four-band workloads. This is an offline cost
measurement. Native deadline performance remains open.

### HD-14, HD-15 and HD-17 follow-up - 2026-12-06 UTC

The overflow path can report wider recovery, invalid upstream input,
invalid coefficients or lost recursive state. A valid caller that requests
no fault status takes the ordinary float path. The grouped exponent test
proves all checked output and state values finite when an exponent bit is
missing. Otherwise it checks every value separately, so a combination of
finite exponent fields cannot trigger a false reset. The Multiband cutoff
owner can repair an invalid coefficient set while retaining finite
integrators and the existing target order. Solo Monitor checks each consumed
bank before processing. It rebuilds invalid coefficients at that bank's
existing finite cutoff, using the valid target when the cutoff itself was
lost. The rebuild preserves the integrators and any in-flight fade. The
injected coefficient cases establish recovery in the active and incoming
banks of both processors. Ordinary host automation has no demonstrated route
to the injected state.

The standalone H4 owner must integrate first. The disposable explicit
fault handoff exceeded the HD-15 ceilings at all three settled band counts
(25,410,752, 37,611,318 and 48,433,633 instructions). This branch awaits
an eligible joined Dry recovery and must be reviewed with that dependency
visible. These are matched offline instruction counts.

### Coherent bank recovery (HD-24 and HD-25, 2026-12-06 UTC)

Multiband Width and Solo Monitor recover cutoff metadata as a complete bank.
Each bank retains its own last completed cutoff vector, including the last
glide before a fade. If live metadata, split metadata and that record disagree,
prefer the bank's last coherent vector. Validate bounds, ordering and
separation before accepting a complete replacement. Restore the split and
its Dry and compensation companions from the same cutoff, preserving valid
integrators. Repair coefficient-only faults at the existing cutoff. Preserve
active and incoming bank identities and the existing transition timing.

The wider LR4 candidate remains deferred. Qualification requires both the
standalone H4 repaired-block oracle and all three published instruction
ceilings. The cutoff consistency change does not qualify the existing
combined candidate.

### Corroborated cutoff recovery and Mono Maker (HD-32 through HD-34)

The live cutoff vector can narrow below the target vector's 1.1
separation during an ordinary glide. A frozen bank retains that valid
ordered vector. Live metadata and the actual split coefficients
corroborate the configuration. The bank also retains an independently
checked record of its last completed configuration. A corrupted record
cannot move a healthy bank. A verified record can restore lost metadata
or invalid coefficients at the bank's own cutoff.
The block boundary also compares the actual coefficient bits with the set
recorded when the filter last computed or adopted its cutoff. A finite
coefficient-only fault therefore reaches the same recovery path even if
all cutoff metadata still agrees. The exceptional branch corroborates the
bank with actual coefficient math. Ordinary sample arithmetic and glide
timing retain their existing operations.

Matching cutoff records still require an ordered live vector. The
exceptional path retires an invalid fade endpoint at the block boundary.
A survivor holds its configuration until it can glide or fade toward a
valid request. If both endpoints fail, the restart uses an eligible
request or a temporary safe vector and resets only active filter histories
whose coefficient configuration is lost. The temporary vector belongs to
the restarted bank. A partial request fills omitted cutoffs from the last
eligible request accepted by the setter, even if no block has observed that
request yet. The setter reapplies the current sample rate's bounds and
spacing before accepting the completed vector. The previous-block record
continues to serve step detection. The full target vector must satisfy the
registered ordering and spacing before a bank uses it as a destination.
Ordinary cutoff and fade timing remains the same.

Mono Maker restores invalid crossover coefficients before processing
with its existing current cutoff, or a safe target if that cutoff is
unavailable. It retains the valid recursive state held by both lanes.

HD-37 retains the LR4 production deferral. Recovery ownership for the
lost Dry trajectory and the combined instruction ceilings still gate
the combined candidate.

### Owner-rate bank admission (HD-43)

Multiband Width and Solo Monitor restore coefficients at the owning
sample rate when they restart a rejected bank or admit a retired bank
into a new fade. The owning rate and the complete cutoff vector determine
the coefficients before the bank consumes audio. Multiband companion
filters adopt the restored coefficients and rate with their existing copy
operation. A valid survivor continues with its existing integrators, and
coefficient-only repair with valid bank-local metadata retains valid state.
When an owner prepares at a lower rate, its existing target clamp and
ordering preserve legal splits and bound an out-of-range retained target
before either bank is initialized.
The tests inject rate corruption. Ordinary automation reachability has
not been established. The separate H4 Dry handoff and performance gates
remain open.

### Compile-time production deferral (HD-37)

The plugin and its Standalone format compile the approved crossover
sources in `src/dsp/lr4_production/`. At the #268 reconciliation
(`465a70e`), those copies were byte-identical to the production crossover
sources at `b2acf840784178fb7165eb99d18020f45955a844`, including the
independent PR #270 re-prepare fix. PR #265 subsequently added selective
Wet recovery and a shared processing status interface to the production
profile under [ADR-0075](ADR-0075-mix-zero-recovery-ownership.md). This
changed the production file identities while retaining the compile-time
selection. The DSP and State suites, fuzzer, benchmark and DSP dump also
use production sources by default.
`ANAMORPH_LR4_DIAGNOSTIC_TESTS=ON` independently selects the candidate
for the DSP, State and fuzz targets. The benchmark and DSP dump can select
it with `ANAMORPH_LR4_DIAGNOSTIC_TOOLS=ON`. Every profile selects matching
sources and headers at build time. Hosted sanitizer and fuzz matrices
exercise both profiles. The H4 regression remains in production verification.

### Diagnostic Dry correction

The maintainer authorized ChatGPT's technical review of the test-only
H4 reference binding (D268-REF) and the diagnostic Dry correction
(D268-DRY). ADR-0074 continues to define affected-lane ownership, first
loss, and the repaired-block return.

The diagnostic LR4 leaf distinguishes a lost current reconstruction from
loss of continuation after a valid finite output. MultibandWidth retains
that finite sample and repairs the lost continuation before the next
block reads it. Unusable reconstruction uses the same-index clean Dry
before the aligned history write. The owner also checks an overflowing
fade blend independently of leaf status because both banks can be healthy.
A surviving bank keeps its history. A cutoff restart that discards Dry
integrators arms both lanes before sample processing. Empty and Wet-only
calls leave that return pending. A coefficient repair that preserves the
integrators leaves the recovery progress unchanged. The 12 ms Dry return
and 20 ms Mix ramp retain their timing.

D268-PRODUCTION retains the shipped source selection. HD-15 and HD-37
still gate production activation. The historical combined experiment
exceeded all three production ceilings and failed four H4 comparisons.
