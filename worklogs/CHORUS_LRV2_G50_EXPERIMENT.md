# LRV2-G50 — owner-reviewed nonshipping Chorus experiment

**Status:** Research implementation and validation in progress. No artifact is
approved for installation until every owner-required pre-install gate passes.
ADR-0079 is Accepted for this research scope; ADR-0077 remains Proposed.
The production 14 ms Chorus, production compatibility, merge, release and
Level 5 listening remain outside this authorization.

## Owner decision and provenance

The owner reviewed the prior V1/V2 evidence, ADR-0079 and candidate design and
approved one LRV2-G50 implementation, its `±0.5` read guard, causal centered
wet filter, working-rate substep OS strategy, exact Mid-policy research
exception, public nonshipping loose-file artifact route and research-only
policy/ADR-0003 amendments. This is the owner's human DSP/audio review; it is
not a claim of another independent reviewer. Governance was recorded before
DSP work in commit `3e0237e5c982879e7c91e932031c2bd351b40536` on this isolated
branch. The reference source is REF8 `4f1b15cd683561e8a76e58191abe8a46c080441e`;
main is `cd665d1cfe2af41a6eb4d544122147be4c9f19c8` at the baseline check.
The original user worktree's uncommitted changes are preserved.

PRs #251–#253 remain open Draft historical references; #254/#255 remain closed
and owner-rejected. The historical V0/V1/V2 evidence is retained unchanged;
[model and external reference comparisons](CHORUS_REFERENCE_V1_V2_INVESTIGATION.md) describe
black-box measurements, not Apple source-code identification. Strict Mid
preservation conflicts with conventional Chorus in the existing implementation;
this research exception does not resolve the production policy discrepancy.

## Candidate state and boundaries

`ChorusEngine` retains the old Dimensional code, its oscillator, delay ring,
smoothing, and parked path. Conventional Chorus alone gets a double phase,
independent reference state `s`, guarded read state `q`, complementary triangle,
cubic Lagrange reads and a three-point wet response. Its linear Amount blend,
existing global Mix, plugin identifiers, state fields and host PDC stay as
before. Depth zero settles to zero excursion, a deliberate research semantic
change. A zero Rate remains a module-only static control; the host registry
retains 0.05–5 Hz. Same serialized sessions can therefore sound different.

At OS factor `k`, base and excursion are scaled from host-clock values;
`alpha=1-pow(.999,1/k)` is computed when rate/factor changes. Current delay
uses the preceding `q`; a single real update then precedes a local forecast
of at most `k-1` further steps. Cubic reads of the future wet term use only
already-written ring history at the supported audio rates. Its last interpolation
node is `floor(n+k-delay)+2`, no later than `n` for the reviewed base bound.
History holds the previous `k` wet samples. A true reset clears rings, controls
and wet history; snap sets Amount and the legacy depth target without guessing
a modulation phase. A rate/factor reconfiguration starts a new control/FIR
segment; the existing engine performs its reset at the OS duck bottom. A
prediction cannot anticipate an unseen future automation or reset boundary.
It never mutates the true timeline. OS Off is the reference-fidelity condition;
OS-on equivalence to external reference has not been established.

At Amount-zero's exact parked fixpoint the output is unchanged sample by
sample while delay, modulation and FIR histories remain warm. The conventional
path has extra idle work; the Dimensional parked optimization is unchanged.
No allocation, locks, I/O or unbounded work were added to audio processing.
Final-output nonfinite recovery and denormal handling remain owned by the engine;
independent real-time and numerical platform gates remain necessary.

## Research verification so far

- `tests/lrv2_g50_tests.h` replaces invocation of the historical fixed-8-ms
  fixture for this different topology. That original fixture is retained
  verbatim. Its independent reference recurrence and cubic/FIR witness exercise
  four host rates, four OS factors, control steps, causality, guarded positive
  source-time motion, bounds, warm Amount-zero history and reset.
- The [mutation witnesses](chorus-lrv2-g50/mutation-results.json) reject an
  omitted guard, wrong filter weighting, duplicate real-state update, wrong OS
  base scaling, unreset control state and a forecast incorrectly committed to
  the real timeline. These are targeted leaf regressions, not a host gate.
- The [module capture comparison](chorus-lrv2-g50/stream-comparison.csv) covers
  the retained C/D stimulus recordings with the predeclared external capture
  origin and an unaligned zero-origin comparison. It reports model and external reference
  residuals separately; it is **not yet a hosted-plugin comparison**. Dynamic
  module-vs-guarded-model residuals range approximately −119 to −151 dB;
  the −119 dB case reflects float representation of 10% Depth. The controlled
  external reference residuals reproduce the prior model within rounding, e.g. S07 −36.48,
  V02 −67.61 and V05 −48.42 dB. Large raw unaligned errors illustrate host
  initialization sensitivity; no per-file fitted alignment is used.
- [Dimensional leaf controls](chorus-lrv2-g50/dimensional-leaf-bitwise.json):
  four modes × four host rates × four OS factors match REF8 bit for bit under
  the same local GCC toolchain and stimulus. This does not replace full-engine
  Haas/Velvet/Dimensional, host, transition or cross-platform comparisons.
- The [actual-control stress report](chorus-lrv2-g50/control-metrics.csv) records
  a deliberately abrupt 120 ms sine/control sequence at each rate/factor. The
  guard reaches its ±0.5 bound (minimum source increment 0.5, corresponding
  to up to 1200 cents), engages for a substantial part of that stress and
  catches up by its end. These are control diagnostics, not proof that
  automation sounds transparent or safe in every host.
- The [local timing sample](chorus-lrv2-g50/leaf-timing.csv) includes synthetic
  input generation and concurrent build load. It is only a rough cost warning:
  the candidate performs materially more work than REF8, even while parked;
  this is not a representative plugin CPU budget or acceptance measurement.

## Artifact containment and pending gates

The research workflow stages only AU/VST3 loose bundles, an unmistakable
nonshipping marker, installation/restoration instructions and per-file hashes.
It still constructs and validates platform installers on CI but quarantines
the installer upload. The packaging regression injects a nested installer and
requires rejection; the original receipt-scheduling control remains active.
A CI artifact marked UNVALIDATED is not permission to install. The exact
candidate commit, Actions run, bundle checksums and verified extracted contents
must be attached when available.

Full DSP/state, host automation and latency, same-toolchain unaffected
algorithms, all OS transitions, full sanitizer/RTSan/TSan/Valgrind, Linux,
Windows and native macOS AU/VST3 pluginval remain required independently.
Native DAW listening, final musical acceptance, production compatibility and
production Architecture Review remain pending. Do not infer a pass from a
leaf test, a historical PR, an archive existing, or this authorization.

## Initial full-suite finding and fixture reconciliation

The first candidate CI run
[47154559380](https://github.com/skyRolly/Anamorph/actions/runs/47154559380)
failed its ASan/UBSan job because **State test 126** reported three Chorus
assertion failures. The retained log identifies no sanitizer memory or UB
report: the test compared every sample of a 256-frame/48 kHz block to the
pre-delay dry coefficient, assuming every delay exceeded that whole block.
The new candidate's 110-sample base produces valid wet signal in that block.
The same run's host-reset-versus-fresh tests were bit-identical for OS Off/2x;
tail clearing and Dimensional checks passed. The independent local first full
DSP run completed 5,784 checks with no failures before the final recurrence
and state-fixture updates.

For this experimental topology only, the original pre-arrival coefficient
and tolerance are now checked over the first 64 frames, which lie before the
shortest possible Chorus wet arrival at 48 kHz. A new premise check requires
that delayed wet does arrive in the remainder of the same block. Dimensional
still uses the original full-block assertion. The host reset, fresh prepare,
reprepare, clean-tail and AU-order checks remain intact. A separate leaf
negative control demonstrates that omitting the post-reset Amount snap makes
the pre-arrival witness fail. An actual preliminary hosted VST3 render measured
maximum first-64-frame error `2.98e-8` at Amount 0.7 and later wet deviation
`0.3633`; this is evidence of the fixture's timing premise, not a substitute
for rerunning the full state suite and sanitizers on the corrected source.

## Preliminary hosted parameter-resolution control

The first Linux VST3 host comparison found that the displayed 0.50 Hz Rate
was serialized by the plugin as the float `0.4999999701976776` Hz; displayed
5 Hz was exactly `5.0`. The initial candidate build's V05 noise render had a
−67.23 dB residual versus an independent model using mathematical 0.5 Hz, but
−144.24 dB versus the same guarded model using the physical Rate read directly
from its serialized host state. This is a deterministic parameter-resolution
control, not a fitted phase, timing or gain adjustment. external reference-reference
residuals and the raw zero-origin results remain separate. These numbers are
preliminary, from the earlier arithmetic-order build; the final-source hosted
capture and all platform pre-install gates must still be rerun.

## Local full-suite and unaffected-module results

The updated local GCC 14.2/JUCE 9.0.6 Release DSP suite passed **5,786
checks, 0 failures**. The complete state suite and filesystem-isolation
wrapper passed **16,559 checks, 0 failures**, including the corrected State
test 126, clean-reset twins and Dimensional controls. The test driver uses the
same setup and tolerances as the repository suite; this is not the native
macOS or cross-platform gate. Local ASan/UBSan on the standalone LRV2 fixture
also passed. The final candidate CI runs retain independent results.

[Haas/Velvet leaf comparisons](chorus-lrv2-g50/unaffected-leaf-bitwise.json)
match REF8 bit-for-bit under the same local compiler and four rates. Combined
with the separately recorded four-mode Dimensional leaf comparisons, these
are module-level evidence only; they do not replace same-toolchain host-level
or OS-transition tests. On this x86-64 GCC build `sizeof(ChorusEngine)` is
280 bytes versus 128 bytes for REF8; the existing preallocated delay-ring
capacity is unchanged. The figures exclude allocator overhead and other
engine/plugin memory.

## Actual hosted VST3 evidence — source commit `50bb3ae1`

A local Linux VST3 was built with GCC 14.2.0 and pinned JUCE commit
`654bdbc7a9db0dae90849b44abe91f339e9f0768`. Its module SHA-256 is
`8d730f4af528f68e21e943fa3517bf5ea7b83fa0df3506a3f9a29535986ec62b`.
The build is an internal diagnostic, not an installable owner deliverable.
[Hosted comparison data](chorus-lrv2-g50/hosted-reference.csv) retain requested
Rate, exact serialized Rate, controlled-origin and unaligned outputs separately;
[per-band residuals](chorus-lrv2-g50/hosted-residual-spectra.csv),
[signed kernels](chorus-lrv2-g50/hosted-signed-kernels.csv.gz),
[kernel summary](chorus-lrv2-g50/hosted-kernel-summary.csv) and
[actual module trajectories](chorus-lrv2-g50/trajectory.csv) with a
[plot](chorus-lrv2-g50/trajectory.png) are retained. At the state-observed
Rate, hosted-vs-guarded-model residuals range −142.28 to −145.96 dB for the
eight tested S/V captures. Controlled-origin hosted-vs-external reference residuals are
−49.47 dB for S03, −36.17 dB for S07, −67.37/−94.14 dB for V02/V03,
−48.18/−73.17 dB for V05/V06, −82.16 dB for V08 and −79.78 dB for V10.
The model is not a unique identification of Apple's implementation.

The actual VST3 [bass-tone comparison](chorus-lrv2-g50/hosted-bass.csv) retains
the owner's 0.5-second edge exclusions. At 60 Hz it measures −5.18084 dB
stereo and −8.19837 dB mono versus external reference's −5.18085/−8.19839 dB in that
particular capture and alignment. These are measurable reference responses,
not proof of musical preference. The 398 signed channel kernels per rate give
centroid RMS errors of 0.00257 samples at 48 kHz and 0.01215 samples at 96 kHz;
their complete coefficients and relative kernel errors remain in the CSVs.

A [host automation smoke](chorus-lrv2-g50/hosted-safety.csv) kept outputs finite
at four host rates and four settled OS selections. A separate
[OS/state switching trace](chorus-lrv2-g50/hosted-os-transitions.csv) found that
Pedalboard's reported latency lagged requested live state restores in both REF8
and LRV2 by the same observed pattern. The existing processor delivers latency
on its message thread; the trace alone does not establish whether this is host
message-loop behavior or a contract failure. The tested fixed selections report
0/4/6/6 samples, and the local engine/state suites pass their latency and restore
checks. Actual host PDC during such transitions remains a limitation, not a
verified pass. The two binaries in the trace and audition comparison used
separately recorded compilers; they are not same-toolchain bitwise evidence.

Actual-VST3 diagnostic and automation WAV packages, produced from synthetic
material plus the owner's external reference V10 capture, are kept under the workspace's
`/workspace/scratch/lrv2-audition/`. Their manifests include the source and
binary identities and both identical-setting and K-weighted power comparisons.
They are audio evidence only and do not establish Level 5 acceptance. The
[execution script](chorus-lrv2-g50/hosted_audition.py) records the different
compiler provenance of the retained 14 ms/REF8 binaries and this local build.
