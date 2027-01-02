# TESTING.md

### Chorus Depth default and persisted recovery

The State suite runs `chorus_depth_default_tests::run()`. Select only this
coverage with `AnamorphStateTests --chorus-depth-default-probe`. It verifies the
registered default and both knob reset gestures, the ten factory presets, A/B,
undo/redo, modern and legacy restore, existing and new user files, saved repaired
values, exact usable Depth and notification counts. A 50% processor control
covers unaffected algorithms and switches at OS Off and 4×. The test feeds a
deterministic stereo signal through the real processor at 48 kHz. Native
host metadata, recall and automation acceptance are verified separately under
[ADR-0081](../architecture/design-decisions/ADR-0081-chorus-depth-default.md).

The owner-approved production workflow restores the normal platform and
installer artifact contract; its exact-head packaging and native checks remain
required. The parked-Chorus comparison, including six behavioral mutations and
an instrumented unused-work control, runs in `source-lint` via
`python3 scripts/verify-chorus-parked.py`. It compares every rendered sample
and field-by-field persistent-state snapshots with immutable source
`df4bcb869ae0e920fdd64f1628eb794e7634b74a`. The gate and its isolated Git
fixtures require Git 2.45 or newer to disable promisor-remote lazy fetching.
The gate verifies that commit and
its two source blobs locally first; if needed, it fetches from canonical
upstream, with the retained archive ref as a fallback. It fails before the
comparison if the pinned objects cannot be verified. The command
`python3 scripts/test-chorus-review-regressions.py` exercises the
missing-`lscpu` result path and a competing writer arriving after the hosted
replay's initial check. Isolated Git fixtures verify offline local use, fork
routing, canonical fallback, missing or corrupt objects and wrong-reference
rejection, including independently mismatched source/header digests and
their bypass mutants. See
[CI/CD](CI_CD.md#chorus-production-preparation) and
[ADR-0080](../architecture/design-decisions/ADR-0080-chorus-production-compatibility-proposal.md).

[Chorus reference V1/V2](../../worklogs/CHORUS_REFERENCE_V1_V2_INVESTIGATION.md) adds standalone
offline capture, negative-control, causal-filter and source-time probes. They
exercise the standalone model; they do not by themselves validate the plugin
or any production gate. [Actual candidate evidence](../../worklogs/CHORUS_LRV2_G50_EXPERIMENT.md)
and the owner audio attestation are recorded separately.

The nonshipping [Reference Chorus research record](../../worklogs/CHORUS_REFERENCE_SYSTEM_IDENTIFICATION.md)
documents standalone Python controls for its offline model, PCM decoder and
generated input files. Those controls do not test the plugin, replace any
production validation gate or establish listening acceptance.

**JUCE 9.0.7 integration:** [PR #271](https://github.com/skyRolly/Anamorph/pull/271) is merged on main under [ADR-0084](../architecture/design-decisions/ADR-0084-juce-9.0.7-upgrade.md). Remaining compatibility, native/Level-5 and release acceptance remain separate. Earlier results retain their original version scope.

## LRV2-G50 nonshipping Chorus test

`AnamorphTests --chorus-centre` selects the LRV2-G50 fixture also run by the
full DSP suite. It checks the independent guarded control recurrence, source
progression and catch-up, causal cubic-read bounds, centered-FIR streaming,
Amount-zero warm re-engagement, reset and block behavior across rates and OS
factors. The older fixed-8-ms `tests/chorus_centre_tests.h` is retained as
historical source; the current test entry point runs `lrv2_g50_tests::test()`.

Test 69 (1i) uses a dedicated right-channel 175 Hz tone on the same seeded
noise. The historical 250 Hz tone put the 9 ms Match measurement only 0.015 dB
behind the fresh state, and the stale-result premise requires 0.3 dB. The 175 Hz
control measured 4.46 / 4.10 / 3.65 dB behind at 14 / 9 / 8 ms. Pre-edit movement
remained below 0.004 dB in this calibration. The re-prepare, flush and bitwise
restore assertions and all thresholds retain their original meaning. Other
Test 69 legs still use their original programme.

## Drive finite endpoint (N2-07)

`AnamorphTests --drive-endpoint` selects the same actual-engine regression as
full DSP. A one-band full-wet case isolates Drive from Mix endpoint arithmetic;
positive and negative extreme inputs on both channels are compared to an independent
saturation reference. Right-channel terminal, wrapped and held-envelope observations
independently exercise the separate production calls. A settled twin, copied smoother clocks and discriminating in-block
terminal samples exercise the unwrapped ramp. A selected x4 wrap has nonzero
latency, and a deliberately injected OS fade exercises the held-envelope path;
that injection does not establish host reachability. The interior case compares
each channel against the historical float expression and requires samples
that distinguish it from the reordered weighted sum. Invalid-input self-heal
and subsequent valid processing remain checked.
This is headless numerical evidence, not a listening or native-DAW result.

## Raw bypass retention during wet self-heal (D-02, Test 59 extension)

`AnamorphTests --bypass-selfheal-probe` selects the same Test 59 extension run by
full DSP. The final oracle has 1,358 checks. Its 216-case Haas matrix spans blocks
1/64/512, selected Oversampling Off/2x/8x, both channels, Drive off/on, and finite,
NaN, +Inf, -Inf and normal controls. It compares raw output bits against an independent
latency/history oracle and processed output against a continuously active production
twin; it retains settled On/Off, both ramps, the forced-duck read and clean recovery.

The finite-spike self-heal premise is asserted only for the Drive-off Haas cases. In
that configuration the selected 2x/8x factors use the latency stand-in; the nonlinear
wrap is not active. With Drive on, the shaper keeps the finite spike finite, so those
cases are not described as self-heal executions. `testD02WrappedModulationSelfHeal`
separately covers Chorus and Dimensional with Drive off at 2x/8x: a latency-aligned
0.001-fs response differs from the base-rate control, the `1e38`/`+24 dB` case reaches
the scrubbed wet sample, and both current raw scratch and the next block's raw-delay
history remain bit-exact. Both channel orientations and post-heal recovery are checked.

A temporary counter at the actual production branches confirmed the six Haas cases:
Off/Drive 0 = no wrap, one wet non-finite sample, one self-heal; Off/Drive 6 = no
wrap and no self-heal; 2x/Drive 0 = no wrap, one wet non-finite sample, one heal;
2x/Drive 6 = wrapped, finite wet output, no heal; 8x/Drive 0 = no wrap, one
non-finite sample, one heal; 8x/Drive 6 = wrapped, finite wet output, no heal. For
Chorus/Dimensional at 2x/8x with Drive off, the production wrapped branch ran, each
wet twin saw four non-finite samples, and each engine entered self-heal.

Negative controls reintroducing both clears fail 268/1,358 checks; scratch-only
clearing fails the current-block bit oracle (260 failures), history-only clearing
fails the next-block history oracle (148 failures), disabling the wet scrub fails
260 checks, and removing modulation-only wrap activation fails the four response
checks. The predecessor's 1,512-check version reproduced 252 failures on integrated
main `d428cc0a4d21c6a4804c9aad8b85d7fd68eb5c61`; those historical counts retain that
version's scope. Original Test 59 and independent T-01 assertions remain enabled;
the numbered DSP inventory stays at 76. This is headless engine evidence, not DAW
incidence evidence.

## Finite-endpoint bypass overflow (R-01, Test 76 extension)

`AnamorphTests --bypass-overflow-probe` selects the same additional Test 76 matrix
run by the full DSP suite. Its 756 assertions span blocks 1/64/512, OS Off/2x/8x,
either polarity-inverted channel, normal headroom, small normal/signed-zero samples,
`1.5e38`, maximum float and values straddling the subtraction-overflow threshold.
Both ramp directions and exact endpoints are checked separately. A continuously
active production twin provides wet endpoints; independent latency-indexed input
provides raw endpoints. Every finite original float blend must remain bit-identical.
Exceptional samples must remain finite and close to an independent long-double
convex reference, including the fallback boundary's normalized curve/step error.
Normal-level Drive cases engage the actual selected OS filters; extreme cases use
the linear latency stand-in so wet endpoints stay finite, isolating R-01 from D-02.

On merged main `d428cc0a4d21c6a4804c9aad8b85d7fd68eb5c61`, this matrix fails
54/756 assertions and the original witness emits 958 non-finite interior samples.
Exception-only wider evaluation passes; globally wider interpolation fails 72
assertions by changing valid normal results. Original Test 76 and all independent
Test 59/T-01 assertions remain enabled; the D-02 premise was corrected separately.
The numbered inventory stays 76. These are headless engine witnesses.
## True-bypass exact endpoints (D-01, Test 76)

`AnamorphTests --bypass-endpoint-probe` runs the same regression as the full DSP
suite. Test 76 compares float representations against latency-aligned raw samples
at Bypass On and a continuously processed twin at Bypass Off. It covers both
transition directions, initial On/Off, 44.1/48 kHz, blocks 1/64/127/512, all four
oversampling selections with Drive and Chorus actually engaging the selected
filters, input Mono and Mono Maker, unequal magnitudes, small normal samples and
signed zero. Interior finite results must retain the original 10 ms float arithmetic,
including blocks in which a ramp reaches an endpoint. The twin and identical
Level-Match readings also check that bypass does not suspend processing/analysis.
This is engine evidence; it makes no native-DAW claim. Existing Test 3+4 and
Tests 20–22 remain enabled.

## Non-finite raw bypass readback (T-01, Test 59 extension)

`AnamorphTests --nonfinite-bypass-probe` selects the extension also run by ordinary
Test 59. Every original Test 59 assertion remains. The extension covers NaN and
both infinities, Stereo/Left Only/Right Only routing, block sizes 1/64/512,
Oversampling Off/2x/8x with Drive engaging the selected filters, settled endpoints,
both ramp directions, the earlier forced-duck scratch consumer and re-entry over
raw history written with bypass off.
Finite controls include headroom above unity and very small normal samples.
For the routed-away finite channel, settled bypass also compares directly with
the raw input bits: comparing two engines alone would miss a clamp shared by both.
Discarded poison must match a zero-substituted twin bit-for-bit without an extra
DSP reset; poison reaching the processed path retains the existing self-heal.
The assertion observes final output after bypass. Headless engine tests do not
establish native host incidence. Historical ER-DSP-04 corrected a meter latch;
it did not approve an exception to ADR-0009 or close this raw bypass path.

## Linux CI environment repair (PR #231)

`linux` and `tsan` select `ubuntu-24.04`; TSan keeps `ubuntu:24.04` userspace.
[Accepted ADR-0073](../architecture/design-decisions/ADR-0073-linux-ci-environments.md)
records the original and targeted-retry failures, the prior passing comparison and
the corrected jobs' final-head and post-merge CI passes.
Run `scripts/test-workflow-routing.py --self-test` and its ordinary report invocation
after workflow edits. These fixtures do not establish native sanitizer or ABI success.
The required TSan evidence is the real seeded race with a nonzero exit, all five
probes x5, the complete state suite and suppression liveness; Linux must pass the
unchanged `check-linux-abi.py` on both rebuilt shipping formats. All packaging,
pluginval and existing Multiband regressions retain their normal CI gates.

## Multiband frequency input and animation (State 158)

`AnamorphStateTests --multiband-frequency-probe` runs the full required input table
and additional boundary/normalization cases through all three production parameter
converters and the inline editor's Enter/focus callbacks. It checks invalid/no-op
side effects, every active endpoint layout, coordinated display movement, interruption
and exact whole-row Undo/Redo. The same tests run in the ordinary State suite.
The [investigation record](../../worklogs/MULTIBAND_FREQUENCY_INPUT.md) distinguishes
parsed targets from projected positions and records original/fixed results.

The small private `advanceFrame(dt)` body is the same code the visibility-guarded
FrameClock callback calls. The existing friend adapter drives it at deterministic
time steps without adding a native window, a clock or another easing implementation.
Native focus delivery, OS vblank scheduling, visual appearance and real DAW behavior
remain separate from these component callback/paint/frame assertions.

The [JUCE 9.0.5 review packet](../../worklogs/JUCE905_UPGRADE_REVIEW.md) records
executed old/new comparisons and the exact remaining native checklist. Linux GCC 14 comparisons
are bit-identical (32 steady / five transitions and cross-version session renders); shipping-toolchain
CI is recorded separately. Level-5 listening and native/manual acceptance are **PASS — newly owner-attested for 9.0.5**,
recorded 2026-11-04 Asia/Shanghai. Exact tested payload/environment and execution date were not
supplied; historical 9.0.4 attestations retain their scope.

## State-suite filesystem isolation

Owner-reviewed #219 merged at `395e06d3cf9c19b3f59b64c026c83f2baf55a0d0`,
including #220's fuzz isolation and #222's B2 source. Its tree equals the
reviewed isolation tree. Synchronized-head [Build 42244850092](https://github.com/skyRolly/Anamorph/actions/runs/42244850092)
passed the selected cross-platform, sanitizer, isolation and fuzz jobs. The
separately triggered combined-main results are tracked in the [current register](../../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md).

The State executable creates a fresh, uniquely named test-owned directory before
constructing any processor, for the full suite and direct probe selectors. The
nonshipping State build directs the real `PresetManager` to its `presets` child;
save, load, enumeration and identity tests still execute the production manager.
Test-created temporary files use a separate child of the same root. Failure to
create or identify the root stops the process before tests run. The shipping build
does not compile the test-directory override. The separate fuzz lifecycle below
installs the same nonshipping directory seam with a different teardown scope.

The parent is JUCE's OS temporary directory. The fixture resolves and compares the
actual production preset path before installing the override, so on Linux that
read-only check can consult the caller's `user-dirs.dirs`. It never enumerates or
modifies the caller's presets. Directory identity and a unique marker are checked
before cleanup; a replaced root or symlink is preserved. Normal exits attempt to
remove the owned tree; setup/cleanup failure, a crash, SIGKILL, termination or
machine loss can leave it under the temporary parent. Remove a leftover only
after identifying it as test-owned.
The mechanism is for accidental user-data and concurrency isolation, not a
sandbox against a hostile process running as the same user. It does not confine
all framework reads or arbitrary files supplied by a test.

`tests/state_isolation_tests.py` launches the actual executable directly with a
disposable caller profile. Its `--full-suite` mode runs every State test first
and checks that caller-home and shared-temp sentinels remain unchanged. It then
checks production save/load, two simultaneous
distinct roots, setup failure, replacement with a copied marker, normal cleanup,
termination and unchanged caller-home/shared-temp sentinels. `run-tests.sh` and
the Windows CI State step use that full-suite mode; the shell path preserves any
`ANAMORPH_TEST_RUNNER` prefix. CI execution on each platform
is required evidence; source inspection of a platform is not an executed result.
The controller requires one full State banner, the exact State test 8
preset round-trip witness and one positive zero-failure summary in order.
A failed check, malformed or repeated verdict, missing final newline or
nonzero child exit blocks success. The manifest negative test's internal
`2 checks, 1 failed` message remains expected. Run
`python3 tests/state_isolation_tests.py --self-test` for the snapshot and
stream controls. They run before full-suite use too. Only completion
of all isolation operations permits the outer pass line.

The save/load probe uses one processor for **A→B→C→B** (normalized Width 0.13→0.73→0.41→0.73),
verifying each leg; both B applications use the real `loadFile`. Readiness is
emitted only after the repeat succeeds. `omit-return-load` skips only the last
application and must exit 3 with `isolation probe return load failed`, without
readiness, then remove its owned root. Concurrent probes report the effective
preset/temp paths and create a temporary-file witness in the separate `temp` child.

The disconnected-controller control closes the controller-side stdin **after
readiness**. The held probe observes EOF, exits 3 with `isolation probe release
failed`, and its owned root must be gone. This is an expected release failure
with normal C++ unwinding, distinct from the newline release (exit 0 and cleanup).
It does not kill the controller or child. The separate child-termination control
requires a leftover owned root; SIGKILL and machine loss have no cleanup guarantee.
These controls run in the ordinary Linux, Windows, native Intel macOS, arm64
macOS and x86-64 Rosetta full-suite configurations. Sanitizer/TSan lanes that launch
the State binary directly do not thereby execute this Python controller.

`--filesystem-path-witness` exits before fixture/processor construction, reporting
the production JUCE application-data, `PresetManager::presetDirectory()` and
temporary-parent paths without creating or enumerating presets. On Windows the
controller independently compares JUCE's result with `SHGetFolderPathW(CSIDL_APPDATA)`;
HOME/USERPROFILE/APPDATA guesses are not evidence. It takes a read-only before/after
snapshot of the actual resolved preset tree (including absence), checking content,
identity, modes and modification times. A symbolic link or reparse point in the
protected root, any ancestor or any descendant is explicitly unsupported: the
controller refuses before trusting the snapshot, rather than treating unchanged
link metadata as unchanged target contents. Production PresetManager may still use
a linked preset directory; this nonshipping controller does not verify that setup.
It never recursively follows arbitrary link targets. **No sentinel
is written there.** Fake-HOME sentinels remain disposable collision controls and
do not represent the actual Windows or macOS preset path. Snapshot equality detects
persistent changes, not transient writes, reads, atime changes or hostile races.
The same invocation first runs disposable snapshot controls: regular-tree equality
and content mutation; unchanged redirect/target; unchanged redirect with changed
target; ancestor/descendant redirect; changed/outside-boundary redirect; and broken
redirect. Windows uses a directory junction if symbolic-link privilege is absent.
`--self-test` runs these without launching State. The immutable original snapshot
misses a target mutation and fails the new controls; the corrected controller
refuses it. The supporting `state-isolation-symlink-review.json` records that Linux
comparison; platform execution still belongs to the final-head CI.
Unsafe overlap and loss of the installed override are rejected before processor
construction; `--test-overlapping-isolation-root` and
`--test-bypass-isolation-override` must fail with exit 2. The latter deliberately
removes the seam, proving the pre-construction check detects the production path
without constructing a manager against it. Unreadable protected data fails the
controller rather than silently claiming preservation. No profile/shell setting changes.

On Linux a fake redirected preset directory, also reached through a symlinked
TMPDIR, must be rejected before a test can run.
The [Linux execution record](../../worklogs/engineering-review/state-isolation-linux-2026-11-05.json)
binds the local full-suite output to its source inputs and test binaries; it is
supporting engineering evidence, not native acceptance.

## Fuzz filesystem lifecycle

`tests/fuzz_state.cpp` installs a fresh owned preset/temp profile per supported-size
input, before the real processor constructor. It clears the previous override
before setup, retains unmodified input/round-trip behavior and per-input processor
destruction, and explicitly checks profile cleanup before returning to libFuzzer.
Setup, inactive override or refused/failed cleanup abort the harness with a
`FUZZ_HARNESS_FAILURE=setup|override|cleanup` classification. EOF release uses
`release`. These are mandatory harness invariant failures, not automatically
product memory-safety findings. Valid restore inputs have no operation that replaces
the profile root/marker; external replacement, damaged ownership or filesystem IO
failure must stop the campaign rather than continue under broken isolation. The intentionally
leaked JUCE initialiser is unchanged: no global GUI shutdown or new exit handler.
Per-input storage adds filesystem overhead; campaign duration/seed/corpus/sanitizers
are unchanged, so input throughput must be read from each actual run.

The Linux `fuzz` CI job runs `tests/fuzz_isolation_tests.py` against the actual
libFuzzer executable before its ordinary campaign, with the existing detector
settings. The opt-in `ANAMORPH_FUZZ_ISOLATION_CONTROL=hold` pauses only after the
actual restore/round-trip and processor destruction. READY/CLEAN messages identify
the actual monotonically numbered callback and its root. A `-runs=8` argument bounds
work only; it is not an exact callback-count oracle. The controller releases and
checks every reported callback until exit, requiring at least two transitions,
unique roots, previous-root removal before the next callback, matching post-cleanup
acknowledgements and final exit cleanup. More than two callbacks are accepted and
verified. A single stdout reader owns the transcript; stderr is retained separately
so `communicate()` cannot steal handshake messages. Two processes must have separate roots. EOF must fail after
cleanup; replacing a root with a copied marker must refuse deletion and abort
with `FUZZ_HARNESS_FAILURE=cleanup`, preserve the replacement/moved trees, and
produce no ASan memory-corruption report in that controlled case;
forced kill may leave a root. `invalid-parent` and `bypass` fail before processor
construction, without readiness. Caller-profile sentinels are created only in the
controller's disposable Linux HOME; all deliberate leftovers/artifacts are confined
to its disposable parent. This is not Windows/macOS fuzz execution or arbitrary
file/host isolation. Oversize inputs still return without processor construction.
The same invocation first proves the protocol checker rejects missing callbacks,
skipped/repeated IDs, reused roots, missing/mismatched cleanup and surviving data;
`--self-test` runs these disposable controls without a fuzz executable. A normal
campaign treats an unexpected classified abort as failure, retaining its finding
artifacts for filesystem/environment triage. Expected negative controls are
separate subprocesses and never make an ordinary campaign abort acceptable.



## NR-026 B2 Knob lifecycle regression

Accepted ADR-0072 is the owner's architecture decision, not implementation or
release acceptance. `tests/knob_lifetime_tests.h` runs in the ordinary State suite
and `--knob-lifetime-probe`; the focused launch also runs State86/88 and 111/112.
It drives the real Width Knob, ValueBox, parameter notifications and TextEditor
command path against a surviving processor, with two edit/destroy/reopen cycles
per case on that same processor. It checks exact host-route Begin/End counts,
known normalized Width endpoints, meaningful Undo, actual Redo, reopened state
and balanced dispatch. Parameter-listener callback multiplicity is not a host count.

The matrix covers live/begin/value/end, standalone/held, signed/horizontal/reverse,
zero/duplicate, tiny interval-floor, rail/nonfinite/disabled input, ValueBox held
teardown, actual typed commit followed by Wheel (including zero delta), Return,
focus-loss and Escape. Dedicated cases destroy before edit and after application,
including interrupted no-edit input. Host feedback destroys the editor inside
Slider notification without creating a gesture, echo or user history. Repeated
notches on one live binding must restart its closed record and remain one Undo
step. Reentrant host feedback must be banked after value delivery, for both Knob
and ValueBox: a delivered 0.8 stays 0.8 on drag continuation while Undo/Redo retains
the user's 0.5/0.53 endpoints. Dropping this guarded completion is a detected control.
State86/88 and the existing ADR-0053 cases retain routing, multi-device,
drag continuation, modifier/absolute/relative/velocity and unrelated-edit grouping.

A typed commit and a subsequent moving notch have two distinct host pairs in one
named Undo action. Teardown during the typed edit cancels the not-yet-applied notch;
Begin-time teardown cancels its pending store and still closes once. Standalone
no-edit input has no pair; a held no-edit press retains its original one pair and
no meaningful Undo. The test-only friend adapter reaches the actual copied
standalone callback for pre-edit destruction; it adds no shipping UI API.
Text tests dispatch the pinned TextEditor messages through Component's public
virtual command API; they are automated component evidence, not native focus/DAW
acceptance. The processor must outlive the complete event/record close.

`worklogs/engineering-review/nr026-b2/` retains separate source/build/output and
mutation identities. Original NR-026 diagnostics and rejected B1 records remain
untouched. A partial local GUI-module ASan build is explicitly distinguished from
full-suite ASan/UBSan/Valgrind and platform CI. No detector option is relaxed for B2.

Source checkpoint `f9d8cbd3` passes 16,074 full State and 2,443 focused checks
locally; the partial ASan probe passes 2,115. Six copied-source mutants fail
gesture/history/anchor assertions without ASan, and missing press staging triggers
ASan. The unmodified probe passes after those controls. Run the B2 bundle's
`verify.py --self-test` for payload integrity and three corruption controls. These
local counts do not replace full final-head CI or native/manual acceptance.

### Post-integration source verification

#222 integrated the correction at main `2b256e90`. A fresh build of that exact source executes the existing focused probe (2,443 assertions, all 166 lifecycle observations) and 945 DSP checks. The [execution record](../../worklogs/engineering-review/post-b2-integration.json) retains compiler/link commands, binary/source hashes, actual read-only JUCE/PresetManager path witnesses and compressed raw streams. A different disposable profile is rejected by the same path verification before test launch; no live-user preset sentinel is written. This is a Linux GCC14 component run, not ASan or native host evidence. Post-merge main and combined-isolation CI have separate source/run identities.

The State source header now describes direct component events and selected peer/popup diagnostic modes accurately. This four-line comment update changes no runtime statement or line coordinates. KI-035 closure is limited to the executed editor-only contract; processor loss during callbacks, native focus/usability and DAW incidence remain unmeasured.

## NR-026 Option B nonshipping experiment

The [review packet](../../worklogs/NR026_OPTION_B_REVIEW.md) inventories the separate
B1 overlay and proposed B2 contract. It does not change ordinary State86/88 or
claim their baseline results validate a new Wheel implementation. The retained
49-case matrix crosses standalone/held, live/begin/value/end, signed/horizontal/
reverse/zero/duplicate input with two attempted cycles on one surviving processor.
Final host-route gesture/Undo/Redo/reopen witnesses distinguish parameter-listener
redispatch; the earlier observer calibration is retained separately. Twelve ASan
aborts and six contract failures (including the deliberate omitted-End control)
reject B1. Text/ValueBox, full drag/modifier/parity and native hosts remain unmeasured
for B2. Never count an equality check as Redo when no Undo step exists.

Run `python3 worklogs/engineering-review/nr026-option-b/verify.py --self-test`
to check retained source/stream/matrix identities and its three corruption controls.
This verifies the evidence bundle, not production correctness. Executed build and
probe snapshots are retained with their original absolute paths; reproduction uses
a separate disposable b2e36abf checkout/build and official JUCE 9.0.5, stages the
exact patch in a source copy, and re-aims recorded build/output paths. Do not apply
the rejected overlay to shipping source or weaken the historical NR-026 runner's
source guard. Every new observation needs its own identities and untouched outputs.

## SpectrumImager teardown coverage — NR-029 / KI-037

The actual editor and laid-out imager are used with production hit-testing and
synchronous APVTS listeners. Each selected phase runs both a live editor and an
editor destroyed by that notification. Event counts must be positive, destruction
must match the selected control, and parameter/gesture/history assertions must
hold; a function name alone is not coverage evidence.

| Callback group | Executed production route and selectors | Verified oracles and limits |
|---|---|---|
| Width/crossover reset | Alt `mouseDown` invokes `resetParam` (`reset-begin`, `reset-value`) or `resetCrossover` (`split-reset-begin`, `split-reset-value`, `split-reset-end`) | Actual default/primary value changes, balanced gestures and exact original Width/all three splits after Undo. No dedicated Width-reset-end case or exhaustive neighbor-store/topology matrix. |
| Inline crossover frequency | `mouseDoubleClick` opens the real TextEditor, then its component-owned `onReturnKey` commits `5 kHz`; `freq-commit-begin`, `freq-commit-value`, `freq-commit-end` | Notification reached, one begin/end pair, processor edit completes, Undo restores all three original splits. Focus-loss shares commit code but is not directly invoked; Escape is not probed. |
| Solo toggle | Real header solo hit through `mouseDown`/`mouseUp`; `solo-mask-begin`, `solo-mask-value`, `solo-mask-end` | Mask changes, gestures balance, Undo restores the exact original solo mask. Not a matrix of all bands/modifiers. |
| Topology solo remap/removal | Real add/remove mouse affordances; `add-solo-begin`, `add-solo-value`, `remove-solo-begin`, `remove-solo-value` | Live count/mask are legal; destruction cancels before stores without partial count/solo changes or empty Undo, and original splits/widths remain exact. Only selected mask begin/value phases and positions, not every removal notification. |
| Standalone crossover wheel | Real `mouseWheelMove` reaches `takeWheelNotch`; `wheel-split-begin`, `wheel-split-value`, `wheel-split-end` | One balanced pair; begin-time destruction cancels before store, later phases complete and Undo restores the original split. Native/host wheel routing is not executed. |
| Wheel during held Width drag | Real press followed by production `takeWheelNotch` with held-button modifiers; `held-wheel-width-value` | Changed Width, exactly one pending gesture close, exact Undo, and retained guard-removal sanitizer failure. Helper entry does not exercise the parent/OS wheel route; no independently selected begin/end destruction phases. |

`AnamorphStateTests --spectrum-imager-lifetime-probe [selector]` runs the generic
sweep or one selector. The three `freq-commit-*` aliases delegate to the dedicated
`--spectrum-frequency-editor-lifetime-probe [begin|value|end]` fixture. Both
fixtures also run in the ordinary suite. Other existing selectors cover Width
begin/store/end, split begin, topology add Bands begin/value, first band-move pin
begin and both closes, and explicit drag cancellation ends. The default generic
sweep skips the three delegated aliases; do not count them as six extra cases.

These are component/state and instrumented lifetime tests. They neither certify
all editor teardown orders nor replace owner-deferred native visual, lifecycle,
accessibility or performance acceptance. NR-026/KI-035's pinned JUCE Slider wheel
scope is a separate unfixed issue. See [the evidence ledger](../../worklogs/engineering-review/spectrum-imager-lifetime.json).

## Parameter-triggered adoption cycle — State157 / NR-028

Run `AnamorphStateTests --editor-restore-lifetime-probe timer` or `preset`;
omitting the selector runs both, and the normal suite runs the same fixture.
Each callback/live-or-destroy case reuses ONE processor for A→B→C→B. Every leg
holds a real off-thread restore after sound install, changes the live A/B sound,
publishes the restore, and invokes the actual private timer or component-owned
preset-button callback. Synchronous Width notifications may delete the editor.
Immediate notification, metadata, baseline, sound, Settings/latency, history and
dispatch checks run before serialization. Both saved A/B payloads and a reopened
Width attachment are checked on each leg. Final B must match first B's complete
normalized parameter vector, and all three actual adoptions must be counted.
Live controls also verify timer continuation or popup opening. The existing
handoff/pacing deadlines are unchanged. Only in-memory popup placement metadata
is supplied without a display; this is not native visual acceptance.

Test-only controls skip the final callback or truncate before the return to B;
they must fail the immediate/return/repeat oracles. Original editor-source
controls retain the destructive lifetime witness. Main already contains #209's
exact protection; no duplicate source guards or shadow-warning baseline are added.
Results and historical failures are retained in the
[evidence ledger](../../worklogs/engineering-review/gui-restore-adoption-lifetime.json).

## Restore callout destruction — State155 / NR-025

`tests/gui_restore_lifetime_tests.h` delivers the actual preset-name callback and
private timer override without changing the shipping class definition. A real
off-message-thread restore waits for adoption; its synchronous latency listener
destroys the editor during menu adoption or the timer poll. Assert completed
restoration/latency, cleared dispatch, reopened Width readback and a stale copied
menu callback leaving a second restore pending. Repeat each case twice.
Run `AnamorphStateTests --gui-restore-lifetime-probe` for the three headless cases,
or select `menu-close`, `timer-close`, `timer-live` or `popup-live`. Unknown
selectors fail. The last case requires a display and fails explicitly without one;
Linux CI runs it with Xvfb. It verifies an actual popup still opens, while the
headless survivor verifies the timer still refreshes its Undo indicator.
These are automated component controls, not manual host or visual acceptance.
The default fixture executes79 checks; the explicit displayed case executes32.
Original ASan fails both teardown paths; removing each guard or using the raw
stale callback restores a UAF. Always-return mutants fail the survivor controls.
Corrected actual-editor-TU ASan passes all four selections with leak detection;
other linked objects are unchanged, so full sanitizer CI remains separate.

## Transport metadata arithmetic — State153 / NR-023

`tests/transport_position_tests.h` runs through the real `processBlock` in the
ordinary state suite and `AnamorphStateTests --transport-position-probe`.
208 checks distinguish int64 add/subtract/absolute-value overflows, invalid or
unrepresentable PPQ conversions and invalid tempo. Assert held-peak behavior,
clock recovery, ordinary negative/variable-block playback, missing tempo and
the existing finite-tempo floor, sample-clock priority, stop/restart and exact
transparent audio. Original production source fails33 checks; corrected passes208.
An actual-wrapper-TU UBSan control independently reports four fault categories
on the original and none corrected. Full existing sanitizer CI still applies;
this targeted control instruments the wrapper, not every linked object.

## Reentrant editor command destruction — State154 / NR-024

`tests/editor_command_lifetime_tests.h` invokes actual component-owned Undo/Redo
callbacks and A/B mouse-down. A synchronous real parameter listener destroys the
editor during each processor action.115 checks cover ordinary live display
refresh, completed processor/history endpoints, A↔B, destruction/reopen/repeat and
copied dead-editor callbacks. No timer pumping, sleeps, native host or visual
acceptance is substituted. Run the full state suite, or
`AnamorphStateTests --editor-command-lifetime-probe [undo|redo|ab]`; unknown selectors fail.

An earlier uninstrumented repro aborts134 with allocator corruption. Instrumenting
the actual editor TU reports UAF for each command; corrected probes exit0. A
mutant borrowing the callback's captured weak handle instead of owning a stack
copy also reports UAF for all three. Full existing sanitizer CI remains required;
these targeted controls do not claim every linked object was instrumented.
The display oracle finds the existing `presetname` component ID; it permits
abbreviated/empty captions and asserts the dirty-state change instead of assuming
an unabridged Default caption.

## Synchronous scale/resize teardown — State156 / NR-027

`tests/gui_scale_lifetime_tests.h` drives the real host-DPI `setScaleFactor`, timer
scale and Advanced-mode paths, and the component-owned Advanced button callback.
A real JUCE parent callback may synchronously destroy the actual editor during its
`setSize` or `setTransform`; live-editor controls check ordinary layout and scale
composition, while destroyed-editor controls check that parameter values, latency,
dispatch state and the processor's reopened view remain valid. The focused selector
is `AnamorphStateTests --gui-scale-lifetime-probe [dpi|timer-scale|timer-mode|advanced]`;
unknown selectors fail. State156's full fixture runs in the ordinary state suite.

At baseline `29150f3`, State156 passes 741/741 checks. The original production
translation unit reproduces ASan heap-use-after-free in all four destroy cases.
Separately removing the post-`setSize`, post-`setTransform`, or timer-return guard
restores sanitizer failures; suppressing scale/layout work fails the live controls.
Corrected actual-editor and JUCE OpenGL translation units pass all eight ASan
destroy/live cases with leak detection enabled. Other linked objects are not
instrumented in this focused control, and this is not native host or visual
acceptance; full repository sanitizer CI remains required.

**Owner direction, 2026-11-02:** native performance, GUI/host/editor/assistive and
hardware-dependent installation execution is deferred this round. Acceptance
requirements and worksheets remain outstanding; continue independent automated work.

## Owner-native evidence collection — NR-006 / NR-010 / NR-014

For the supplied 2026-11-07 owner evidence, run the following from this checkout:

```sh
python3 worklogs/native-validation/verify-adr0070-archive.py <archive.zip>
```
It checks the archive manifest, source hashes, all 400 request/raw records, paired
outputs, reported per-probe publication/consumption/liveness controls and independently
recomputed aggregates without extracting or changing data. The native-validation tests
include synthetic archives with regenerated checksums and summaries that must reject
failed publication, inert scope or reader consumption, an inert working engine and zero
timings. For active/stalled readers the collector and verifier also reject the initial
FNV checksum when no sample consumption is observable; it remains valid with no reader.
This is a liveness control, not a reconstruction of sample buffers.
The owner-approved scope and measurement limitations are in the native package.

Follow the [native package](../../worklogs/NATIVE_VALIDATION_PACKAGE.md) for
platform commands and the exact host/AX procedure. The existing opt-in Bench's
`--native-json` mode retains per-call timings and consumption/latency controls;
the collector rebuilds only the original Engine/Bench objects against the
immutable original ring. Original access stays serial. Current-only paced
active/stalled reader models are not native rendering or audio callbacks.
Normal collection requires five repetitions/ten seconds, identifiable native
compiler/configuration and complete raw provenance; manual acceptance and owner
cost review remain separate. No timing threshold is imposed in CI.

The optional [serial engine-group probe](../architecture/PERFORMANCE_BUDGET.md#optional-serial-engine-group-probe)
collects a separate raw timing record for one, two, four or eight engines.
Validate fixed-input hashes and complete scope publication for each engine.
For an explicit band-count sweep, retain `--bands`, the case and the JSON
record for each cell. Compare the two-band `mb-drag` output with the settled
two-band output on the same input. An inactive crossover cannot exercise the
drag.
The native validation collector continues to use schema 2 from `--native-json`.

Run `python3 tests/native_validation_tests.py` for command parsing/output
rewrites, compiler/platform boundaries, plan and archive controls. Missing/zero
timings, inert engine work, wrong read normalization, unsafe legacy concurrency,
vacuous readers, incomplete matrices, changed audio/latency and partial journals
are rejected. Three-platform `native-evidence-smoke` exercises actual compiler/
linker overlays and short paired measurements; partial logs are retained on
started-step failure/cancellation. Synthetic runs cannot pass native acceptance.
Evidence review controls cover the lifetime test's nested `original-overlay/src`
links: packing prunes excluded build trees before traversal, while retained file,
directory and broken symlinks still fail. Packing reserves the root `SHA256.json`
entry. Before writing the ZIP, it refuses a file or directory that extracts
to that root name, including case variants and Windows path aliases.
Nested receipts of the same name remain payloads. The native Windows test
uses ordinary reserved names. POSIX fixtures also create literal aliases
that Windows extraction normalizes.
Complete parser packets also verify that analysis reproduces the saved
collection summary. Valid timing edits or changed/missing summaries fail without
replacing prior analysis or collection evidence. Tool CI now runs the documented
pack command after analysis on all
three platforms, including the combined Linux lifetime-control packet.

Primitive controls are independent: skipped timed pushes and read copies both
passed the former static-data checks in compiled mutants, and now exit2 through
publication/data checks respectively. Push old storage differs from new input;
read output planes are poisoned and consumed after every timed copy. Raw probe
schema2 records publication progress and requires a nonempty consumption hash.
Retain earlier schema1 smoke as historical tool evidence, not current acceptance.
Linux smoke also runs `scripts/test-native-reader-lifetime.py` against the actual
benchmark/Ninja commands. It injects a producer exception and a pending read
finishing at shutdown: ASan must accept the fixed lifetime (controlled exit2) and
detect heap-use-after-free with the former owner scope. Derived instrumented
binaries are diagnostic only; raw logs/options/hashes are retained, not timings.

## NR-014 rotary metadata and delivered-key coverage

State152 (`tests/gui_accessibility_tests.h`) runs in the normal state suite and
`--gui-accessibility-probe`. Two host writes identify each of 12 actual rotary
attachments through Simple→Advanced→Simple editor destruction/reopen. The test
checks existing captions/titles, attached values, delivered Right/Left and modified
arrow routing, non-vacuous visible/enabled controls and unrelated normalized
parameter preservation. Widget lookup/readback alone allows float/double skew
conversion precision; DSP and unrelated-value expectations are unchanged.

The nonshipping `tests/experiments/nr014_rotary_metadata_control.py` reuses the
actual Linux/Ninja state compile/link commands and swaps only the pinned original
editor object in temporary storage. Original36/924 failures are exclusively the
titles; corrected924/0. Full local suites945 DSP/11911 state. This is component
metadata/event delivery coverage, not native screen-reader value access, Tab/global
focus or DAW shortcut dispatch. The wider human UX/assistive-device audit remains
pending; software-pixel equality does not close it. Reproduction, source hashes,
negative logs and unavailable Xvfb peer probe are in the
[NR-014 record](../../worklogs/NR014_ROTARY_ACCESSIBILITY.md).

## Accessible names for editor controls

State test 160 in [the GUI suite](../../tests/gui_accessibility_tests.h)
runs in the full State suite. It identifies five parameter choices from their
item lists and two Settings choices independently of the titles being tested.
It checks the Save name field, persistence slider and eight actions. The
initial preset must be visible before any timer tick. The test then forces
a clipped preset name, a failed load and a successful load to check which
text is exposed. The focused rotary probe above keeps its original set of
assertions.

For a screen-reader pass, try Simple and Advanced at XS, M and XL with
tooltips disabled. Check
the selected value and the control name separately. Verify announcements for
previous/next preset, Undo/Redo, a long preset name, the load warning and
Save Preset. Record the host, assistive technology and build. Programmatic
titles alone cannot establish announcements, focus order or operability.

## ADR-0070 scope regression and concurrency coverage

State tests **150–151** (`tests/scope_snapshot_tests.h`) run in the normal state
suite and `--scope-snapshot-probe`. Deterministic hooks exercise tag/payload reuse,
a copied-prefix/later-slot lap and an in-flight overwrite before block publication;
wrap/oversize/bit-pattern/lifecycle checks and actual offscreen Vectorscope/imager
failure/retry checks guard consumers. A real producer and two independent readers
record accepted/rejected/overlap counts, checking every accepted position/stereo
frame without placing assertions on worker threads. Test hooks compile away on
production paths. `check-scope-snapshots.py --self-test` instruments an immutable
original-source fixture in temporary storage: original 3/3 contract failures,
fixed 3/3 successes, removed-validation and missing-invalidation controls detected.
Schedules execute on one thread, so the original control does not execute a C++ race.

The State 150 payload fixture writes both channels from integer object
representations and checks the input bits before publication. The accepted
snapshot must match the same patterns, including both signs of signaling NaN.
Optimized MSVC 19.52 quieted a float-constructed fixture value before the
producer received it.

State 150 also observes actual Vectorscope `repaint()` invalidations using a
headless cached-image observer and the same scheduler called by visible ticks.
It accepts an active picture, polls 8,000 zeros, rejects the final-silence paint
after that poll, then requires a scheduled retry on later silent audio. The retry
must replace the retained waveform with zeros and restore idle suppression.
A second rejection must retry at a frozen publication and then stop after success.
Seven assertions supplement the existing checks. The former clear-on-schedule
implementation fails three of the 34 focused checks; the corrected implementation
keeps its GUI-local dirty flag until a copy succeeds. No protocol/atomic ordering,
audio work or new thread is involved. See the retained
[review evidence](../../worklogs/nr006-production/REPAINT_RETRY_REVIEW.md).

The concurrent harness uses the suite's existing `d2::Pace` for its waiting and
independent worker loops, outside the production APIs and uniformly in every
lane. Head `0991b2f` failed its memcheck run after busy `yield()` loops starved
progress until the 10-second bound. The unpaced harness also fails locally with
zero memcheck errors. Blocking, cost-scaled pacing hands serializing checkers
their CPU share; the million-frame workload, two-reader non-vacuity checks,
per-sample bit checks, observation checkpoint and 10-second bound are retained.
This is test scheduling, not a producer wait or an assertion about native WCET.

The state suite’s test-owned processors and the DSP suite’s legacy engines use
scoped heap fixtures: the new fixed
ring doubles inline size, and the old inlined fixtures exceeded the existing 1 MB
stack gate. Assertions, lifecycle/destruction ordering and stack limit are retained.
The native Windows DSP failure before Test52’s banner required the DSP counterpart
after local Clang had passed: its seven sibling-scope engines exceeded the MSVC
stack budget. The conversion preserves 61 engine lifetimes and all 554 existing
DSP check expressions; no stack/guard/expectation is relaxed. This is test
scaffolding, not an audio allocation or a new product owner. Full
native suites/sanitizers/pluginval remain required; headless GUI checks do not
replace the targeted native visual/editor-lifecycle acceptance in ADR-0070.

## Nonshipping NR-012 alias measurements

The [bounded study](../../worklogs/NR012_OVERSAMPLING_ALIAS_STUDY.md) uses coherent
high tones through the actual engine, an injected-alias calibration/omission control,
linear/bypass references and repeated periods/executions. It records selected
odd-harmonic folded-bin powers normalized to measured carrier power. The Linux/
Ninja reproduction utility reuses existing engine/JUCE objects and flags; no
production build target or mandatory quality assertion changes. Native quality
interpretation and broader grids remain unverified; “the wrap runs” and measured
alias suppression remain different evidence. No frozen waveform is introduced.

## Concurrent memcheck execution controls

The sanitizer job runs the independent DSP/state Valgrind processes through
`python3 scripts/run-memcheck.py --build-dir build-vg`. Both must finish with zero
status and prove completion in their own output. After the DSP banner, require
one positive check count with zero failures, then `ALL TESTS PASSED`. After the
State banner, require the State test 8 preset round trip and one positive
zero-failure State summary. This direct run has no isolation wrapper. The
manifest test's seeded failures and the Memcheck FTZ warning remain expected.

`python3 scripts/run-memcheck.py --self-test` exercises both streams through
the CLI, including empty, swapped, truncated and conflicting results. Run
with assertions enabled. The runner keeps the raw logs and native exit codes.
For a single recorded child, the same parser can be exercised independently
with `python3 scripts/suite_completion.py dsp child.log` (or `state`). It copies
the original bytes, accepts `-` for stdin and has no access to the child
status. The launcher must enforce that status too.

A completed child also records `completion_error` in `results.json` (null on
valid evidence). A nonzero exit always fails. Valgrind retains responsibility
for reporting memory errors through its exit status.

Labelled output remains live even when the 60-minute job cap cancels execution.
The upload also runs after cancellation while the runner remains available;
skipped/unstarted suites do not upload. Atomic status checkpoints retain completed
peer results and explicitly incomplete statuses before both processes finish.
SIGINT/SIGTERM tests preserve those partial logs/statuses, require nonzero parent
exit and join TERM-ignoring validators after bounded process-group cleanup.
The routing regression covers 15 actual-upload-condition cases across success,
failure and cancellation, including absent/skipped steps, with three negative
controls. Hard runner loss can still make an artifact unavailable; never infer a
suite result from it or a partial log. The upload has its own five-minute bound; the job limit stays 60 minutes
and server cancellation grace can truncate retention sooner.
Options, allocation-guard/FTZ instrumentation dispositions and assertions are
unchanged. `--self-test` requires actual child overlap and catches either/both
nonzero statuses, missing validators/binaries and lost stderr/completion evidence.
Warnings/workflow commands must remain at the start of their output line so
GitHub annotations survive; controls exercise that forwarding as well. These
controls do not replace real Valgrind or final-head CI. Evidence:
`worklogs/CI_MEMCHECK_BUDGET_FOLLOWUP.md`.

## Completed edit before A/B polling — NR-022 / State test 149

`tests/ab_undo_tests.h::testAbSwitchPreservesACompletedUnpolledEdit` runs in the
ordinary state suite and through `AnamorphStateTests --ab-pending-undo-probe`.
It uses the real processor and parameter gestures without sleeps or message pumping.
A completed Width edit followed by A→B→A must retain its Undo/Redo endpoints even
when the coalescer timer has not polled. The test repeats the cycle and exercises
both explicit slot selection and the relative toggle.

Controls cover the same sequence with a pre-switch poll (passes on old code), a
separate B history, exact step counts, a later host Drive write outside the gesture,
same-slot selection, automation-only state and an empty gesture. Thus a whole-state
snapshot, globally shared history, unconditional step or committing before the
same-slot no-op cannot masquerade as the fix.

On unchanged production source from `f64f9d1`/`4c13688`, 10/126 checks fail only on
the unpolled edit path. With commit `0e5e644`, 126/126 pass. Full local GCC 14.2.0
Release suites pass 945 DSP / 10,953 state checks under `MALLOC_PERTURB_=1`; locked
Linux VST3 pluginval strictness 10 completes deterministic/randomise ×3, all on first
attempts. Native CI, sanitizers/RTSan/TSan and human PR review remain separate gates.
Source-citation positions and four historical re-aim targets moved mechanically;
expected tokens/checker behavior are unchanged. This fix does not alter audio,
serialization, parameter identities, admission/locking or reported latency.


## A/B Copy and both stacks - State test 149

The same focused probe and the normal State suite also run
`testIdenticalAbCopy` in [ab_undo_tests.h](../../tests/ab_undo_tests.h).
Copy in each direction across the 128-entry cap. Identical copies must
preserve the original change, the source gesture and target Redo, including
a position between two gestures. A changed Copy must still branch history.
Check exact raw values, ADV, multiband solo, Bypass, name, baseline, factory
ID, user path spelling and decoded or missing slots. State test 89 remains
the positive bound check with 130 different copies.

## P1 replacement regressions and customer notes (2026-10-30)

The original `--nonfinite-audio-probe` measured 288 checks / 24 sustained-mute failures;
the original `--restore-reentry-probe` measured 30 checks / 4 metadata failures with callback
saves passing. Under Accepted ADR-0067/0068 both are passing regressions in the default suite
(State 146/148), with their focused CLI entry points retained. Expanded State 147/148 cover
every parameter and complete nested callback state. Finite output alone is insufficient:
the existing self-heal produces finite zeroes, so audio controls remain required.
At this historical checkpoint, State invocations used the caller environment and
could reach real presets; setting only `XDG_CONFIG_HOME` was insufficient with
pinned JUCE on Linux. The subsequent [State filesystem fixture](#state-suite-filesystem-isolation)
gives the current State executable a separate test-owned preset/temp root. The nonshipping
[NR-026 reproduction wrapper](../../worklogs/engineering-review/nr026-repro/README.md)
runs its complete suite and diagnostic cases with individually verified disposable
HOME/config/temp directories, with negative, concurrency and interruption controls.
That historical wrapper is separate from the general State executable's fixture.

`python3 scripts/check-release-notes.py --self-test` precedes the ordinary check in the same
`source-lint` job. It permits customer changes, evidence citations and actual signing/CPU
limitations; rejects readiness/approval/worklog/risk prose; and tests real awk extraction with
internal text in Unreleased/history and a contaminated current section. The ordinary check
uses the CMake version and production extractor, or `--notes <downloaded-body.md>` for a remote
body. Release already requires this Build job. Existing extraction/date/tag checks are intact.
Local `scripts/preflight.sh` runs the same self-test and ordinary invocation immediately
after the structural documentation check, so structurally valid readiness prose fails locally.
The routing self-test also runs the actual draft-creation shell against an inert recording CLI,
requiring the exact source SHA target, draft/verified-tag safeguards, title, notes and 11 assets.
Missing target, mutable `main`, missing draft and missing verified-tag controls must be rejected.

## 0.10.0 approved P1 regressions (PR #187)

- **State 146** promotes the real-processor non-finite audio diagnostic: host/text NaN and
  both infinities, fresh/live/reset/re-prepare, finite and audible output plus exact
  declared-default twin output when the raw atomic is non-finite (320 checks).
- **State 147** covers all 36 registered parameters in Simple/Advanced modes through host
  writes, text parsing and direct raw-atomic fault injection. It checks the entire snapshot,
  unchanged readback, text formatting and exact processor audio against a finite twin across
  reset/re-prepare. It cycles invalid session/preset/A-B values and verifies usable-raw
  resolution before JUCE's first notification, final exact raw and the next save (2552 checks).
  NaN Output Gain text is pinned to its declared `0.0 dB`; ARM's finite round-trip can
  format `-0.0 dB`, so that existing finite text is preserved rather than normalized.
- **State 148** keeps the original F9 diagnostic intact and adds repeated inline/background
  nested latency callbacks, pump/no-pump saves, all Settings, both A/B slots, Undo, preset
  identity/name/baseline and dirty state. A non-blocking lock witness proves delivery
  admission under an outer state command and a recursively pumped timer. A callback that only
  publishes a background restore and returns supplies no nested save/pump: the outer drain
  must still serialize all newer metadata with its sound. Repeated getter/timer cases and
  assertions on the actual captured save detect 54 failures in the first implementation;
  a fresh application pass after notification makes all 2011 checks pass.
- **State 43** still requires immediate newer engine priming during adoption; ADR-0068 adds
  a deferred in-flight host report and the correct report after the complete drain. Only
  State 128/138 premises about processor invalid Density/crossover defaults change; direct
  engine DSP 64/74 held-density guarantees and unrelated finite assertions remain intact.

Focused CLI modes are `--nonfinite-audio-probe`, `--nonfinite-boundary-probe` and
`--restore-commit-probe`. These same regressions run in the default suite, before State 145
(which stops the real message loop and must stay last). Original production-path negative
controls measured 24/288 audio failures and 4/30 metadata failures; do not equate finite
zero output with repaired audio. Full platform/sanitizer/pluginval and targeted manual
validation remain separate gates. Preflight's two new real-shell negative/positive note
fixtures require structural checking, same-run note self-test and ordinary content checking
before the next source gate; `KI-029 remains open` must fail locally.

## Release permission regression (2026-10-30)

`python3 scripts/test-workflow-routing.py --self-test` and its ordinary report invocation
validate the production Release caller's permission map against every nested Build job.
Explicit maps reset omitted scopes to none; read cannot satisfy write. The liveness controls
remove the caller's Actions read grant to reproduce the 0.10.0 startup rejection, then give an
explicitly disabled optional child an Actions write request. Both must fail the same production
assertion. Job `if` selection cannot excuse a static permission violation. No compiler, installer,
dispatch or tag is executed by these fixtures; native workflow startup remains separate evidence.

## Exact-zero Level Match reset assertion (2026-10-28)

DSP Test 69 (6a) requires the exact +0.0f representation written by
`LoudnessMatch::reset`, using the test's existing byte-comparison helper.
Its same-run control accepts +0 and rejects -0, the smallest subnormal,
an ordinary small nonzero value, infinity and NaN. This is stricter than a
floating equality under denormal modes; no epsilon or platform skip is used.
The diagnostic records the hexadecimal value, raw bits, floating comparison
and bit-exact result so a rounded decimal cannot conceal a discrepancy.

Historical failure: run 40599339270/job 122523254764 at
c09f7bbefb9eba44312aec85ffd7acde36d21f3e, x86_64 under Rosetta, 940 checks,
one failure, exit 1; the state suite after it did not run. The original
operator== failure's technical cause remains unconfirmed until discriminating
runtime evidence exists. This test-oracle correction changes no DSP code,
compiler flags, CI gate or Accepted ADR, and does not explain the separate
historical Test 61 scope-ring or AU teardown observations.

Run `AnamorphTests --match-reprepare`
for the full Test 69. The existing assertions also run in the full DSP suite.
The crossover leg (1k) checks its premises and compares both published Match
values and audio bit for bit. On a failed comparison the diagnostic reports
the count and first and last positions of differing words, raw float bits
and floating-point control/status. The focused command reports those controls
even when (1k) passes. Observations bracket the test's denormal scope and the
two first same-rate prepares; reporting follows the comparison.

With `ANAMORPH_MATCH_REPREPARE_DUMP` set to a file path, the test also writes
the (1k) output and Match trajectories and a separate input capture at the
same path with `.input` appended. Each value is a raw little-endian float32
word. The output starts with 48,128 live/restore pairs ordered by block,
frame and L/R channel, then 94 live/restore published dB pairs. The input is
578,560 L/R-interleaved words spanning both sides of the first re-prepare
through the first block of the second one. Record both SHA-256 values with the
exact binary and x86_64 slice identities. The files use seeded test buffers.
The ordinary macOS job retains the universal DSP binary, x86_64 slice, build
receipts and distinct native and translated captures before customer uploads.
The wrapper preserves the full-suite process exit and independently fails on
missing, truncated or inconsistent evidence. Raw files and full logs are
uploaded even after an assertion failure when the job is not cancelled.

Run `python3 scripts/run-macos-test69-evidence.py self-test` before preparing
the evidence root. Inert children exercise both architecture labels. On a zero
exit, the runner and manifest verifier each require exactly one DSP summary
(`N checks, 0 failures`), one State summary (`N checks, 0 failure(s)`) and the
complete State filesystem isolation success line, in that order. Each count
must be positive. A conflicting summary, `[FAIL]`, `TESTS FAILED` or a
failed full State suite assertion invalidates the result.
The State integrity controls can still report their expected failures.
A complete archive can verify even when the test process failed or was killed.

How to run and interpret the validation suite. Acceptance levels and the hard gate are defined in
`docs/policies/TESTING_POLICY.md`.


## Normal validation evidence boundary (2026-10-25)

The temporary publication-only selection and pending marker have been removed.
Run the production Build/Release routing regression with
`python3 scripts/test-workflow-routing.py --report <report.json>`; it uses safe
context fixtures and never dispatches a workflow or runs an installer. A Release
rehearsal on a review branch must select normal Build gates even though its
inherited event/ref equals direct Build dispatch. Normal checks must complete on
the actual candidate; retained native results remain bound to their original inputs.
The Release prerequisite controls check that Draft creation waits for successful
validation and Build. They reject local fixtures that remove either tested dependency,
and exercise failure, cancellation, and skip outcomes without dispatching Release.
The ordinary-user helper recorder, where present, still models root metadata and
cannot establish real privileged interpretation. Installer artifacts remain gated
by their actual installed-resource checks. No kernel/security setting changes,
exploits or unrelated fuzz campaigns are part of these checks.

### macOS Release link coverage

Follow the normal universal Release job on a clean tree. Before stripping,
run `python3 scripts/check_macos_lto.py --capture build "$receipt"` with
a new receipt path outside the staging tree. Keep the build directory.
After normal extraction, stripping and signing, run
`python3 scripts/check_macos_lto.py --verify dist "$receipt"` in the same
workspace. The final job step also runs `python3 scripts/test_macos_lto.py`
for malformed, missing, interchanged and stale inputs.

For each AU, VST3 and Standalone architecture, require the expected
`N_OSO` path, CPU and object type, matching recorded timestamp when
present, and unchanged object identity and digest. Verify the packaged
code section and UUID against the unstripped image and the dSYM UUID
against the packaged slice. Require debug information, line tables, the
correct wrapper, the format entries and three shared source locations
(processor, editor and preset writer). Inspect the 30 address results
across six slices. Derive addresses each run. Investigate toolchain or
source changes that move a function. Preserve failed evidence and the
original matched images before considering a different witness.

These are build-time checks. For retained downloads, use the independent
offline checks below with artifacts from the same run. Do not substitute a
rebuild or assume that symbol coverage establishes host stability.

The [2027-01-01 nonshipping comparison](https://github.com/skyRolly/Anamorph/actions/runs/53148954279/job/164583521015)
used a clean universal Release build on Apple Silicon with Ninja. Relinking
the same inputs with the previous shared path produced identical `__text`
in all six slices. Relinking AU refreshed its two objects and left the
other four untouched. All 30 locations resolved. Moving the arm64 VST3
object away, substituting the x86_64 object and replacing it with the
Standalone arm64 object each failed the intended check. Restoring the original gave the same 30 results.
Thin builds, Xcode, Make and multiple configurations were exercised with
small link fixtures. This comparison covers these inputs and cannot
supply missing information for a historical binary.

### Offline macOS source locations

Use matching loose Anamorph-macOS and Anamorph-macOS-debug ZIPs.
Verify both artifact IDs against the same source revision, job and
attempt in the job log. Take the two expected SHA-256 values from
the Actions artifact records. Keep output private.

```sh
python3 scripts/audit_juce_binary_debug.py --self-test
python3 scripts/audit_macos_symbols.py --self-test \
    --tools "$LLVM_BIN" --mac "$MAC_ZIP" --mac-sha256 "$MAC_SHA256" \
    --mac-debug "$DEBUG_ZIP" --mac-debug-sha256 "$DEBUG_SHA256" \
    --output "$NEW_PRIVATE_JSON"
```

Repeat the self-tests with `python3 -O`. The historical Linux/macOS
name inventory requires one well-formed, distinct UUID per Mac slice.
The separate location audit uses Python and LLVM's `llvm-nm` and
`llvm-dwarfdump` (tested with LLVM 19.1.7). It inspects the staged
universal files as data, one format at a time. It records both hashes,
slice identities, sections, compile-unit root names, line rows, stderr
and per-address outcomes. Each image supplies its AU factories, VST3
exports or Standalone LC_MAIN, plus a control at index floor(3N/4)
among N ordered function starts. A line number of zero has no usable
location. Optimization and inlining can remove individual names or
locations. Treat a successful audit as a measurement. Read each cell,
including absent or partial data. Invalid identity or tool errors
return nonzero. An unreadable member leaves the other formats measurable.
No output certifies full coverage or changes release
eligibility.

### Windows and macOS customer upload conditions

The routing regression reads the four bundle and installer conditions from
the packaging jobs in `build.yml`. Run
`python3 scripts/test-workflow-routing.py --self-test` or inspect
`customer_upload_liveness` in the report above. Inert fixtures vary each
required step outcome and output independently, including missing values
and failed outcomes with successful conclusions. The controls
remove each predicate and substitute wrong steps, status calls and output tests.
The evaluator accepts the current single-line conjunctions of status calls and
string comparisons, with explicit equality to `'true'` for outputs. The CMake
project declaration selects the product. Unsupported syntax requires review.

Both Windows artifacts require the suites, Save custody and icon checks. The
loose bundle uses the `public_ok` checkpoint. The installer requires package and
behavior checks. Both macOS uploads require the native arm64 and translated
x86_64 suites, icon checks and Test 69 manifest and evidence steps. Each uses
its own packaging outcome. Only the PKG requires receipt liveness and installed
receipts. Native Intel validation remains a separate job.

Job cancellation suppresses customer uploads. A pluginval-only failure allows
beta artifacts while still blocking the build. Debug symbols, Windows custody
and Test 69 evidence retain their independent conditions after a failed check.
The fixtures exercise selection only and perform no upload.

## Build-time icon resource checks

Run `python3 scripts/check-icons.py --self-test` before `python3 scripts/check-icons.py`.
The self-test drives real PNG/ICO/ICNS/PE-group parsers, source verification and 49
matching-platform native fixtures, without artwork, network or a build tree. It exercises
production `check_native()` on valid/invalid Windows layouts and embedded groups/frames,
macOS bundles/plists/resources and extraction failures, and Linux ELF layouts with Standalone
enabled/disabled and staged output. Only the Windows loader API and macOS native utilities
are stubbed; resource selection and validation remain production code. The source check pins B0
file hashes/dimensions and the CMake consumers. It adds no third-party Python dependency.

After a native build, use `--platform linux`, `--platform windows` or `--platform macos` and
optionally `--report build/icon-validation.json`; another OS is explicitly rejected. Windows
checks actual RT_GROUP_ICON/RT_ICON payloads in the EXE/VST3 through native resource APIs.
macOS checks actual bundle plists/resource copies and complete compatible ICNS representations
(ARGB, paired RGB/masks, PNG in suitable slots, bounded metadata). PNG in icp4/icp5/icp6 is
rejected even when valid as an image. Native iconutil/sips extraction must contain all ten
standard names. AppKit renders the application bundle at 16/32/64/128/256/512 logical points,
each at 1x and 2x, and compares premultiplied color, alpha and silhouette against a separate
application fixture assembled independently from the approved optical/large PNGs. Both images
come through `NSWorkspace.icon(forFile:)`, so host styling such as macOS 26's frame/inset is
present on both sides. The reference never uses candidate ICNS bytes or the production CMake
generator. Its native container is retained as `approved-reference.icns` beside the renders.
RGB mean absolute error <=4%, alpha <=3%, silhouette
intersection/union >=95%, >=3% transparent and >=50% opaque pixels are required. On macOS
15.8.1, corrected output measured <=1.05% RGB error, zero alpha error and 100% overlap;
the old small encoding produced 37–41% RGB error and lost transparency in affected sizes.
`python3 scripts/test-macos-icons.py` runs four tests: real iconutil/parser controls, the old
PNG-in-small-slot rejection, native positive/negative rendering, and structurally valid wrong
artwork that must fail the independent reference comparison. Evidence lives in
`build/icon-render-regression`. Old rendering that
does not fail on another OS is reported explicitly; its structural rejection remains required.
Linux checks only
its ELF outputs. `--staged-dir dist/Anamorph-Windows` or `dist/Anamorph-macOS` repeats the
native check on staged output. CI runs the self-test before use in every consuming job.

`scripts/preflight.sh` always runs that self-test and source/provenance validation first,
including immutable approved digests independent of the editable provenance. Existing native
Release outputs trigger the matching check. When none exists it explicitly reports the native
skip, candidate paths and configure/build/check commands; no product rebuild is attempted.
`python3 scripts/test-icon-preflight.py` runs eight shell-entry regressions in `source-lint`: a
missing build still reaches the next existing gate; corrupt PNGs, coordinated provenance edits,
wrong CMake paths, wrong source commits and altered Linux resources fail before that gate,
without any build tree. On macOS use a real `TMPDIR` path (for example a workspace directory)
when the existing Linux asset self-test rejects `/var`'s symlink ancestry.

Native AppKit rendering proves the exercised bundle/size/scale path; it does not prove
Launchpad display or its cached state. Other OS versions, shell display and DAW artwork behavior
Those remain manual tests. No global Linux icon files are installed. Exact paths, optical
frame policy, baseline comparison and pending session tests are in
[the integration record](../../worklogs/NATIVE_ICON_INTEGRATION_ROUND1.md) (ADR-0062).

Windows artifact discovery has a separate regression test:
`pwsh -NoProfile -File scripts/find-windows-vst3.ps1 -SelfTest`. Synthetic filesystem fixtures
reproduce JUCE's four configure-only icon directories, then require exactly one actual module;
missing modules and two built configurations must fail. The Windows job also tests a System
attribute on the bundle. This fixture checks selection, not native PE validity; the native icon
resource check and pluginval remain separate gates. The filesystem portion can also run in
PowerShell on another OS, without claiming Windows resource or shell validation.
Run `python tests/windows_product_discovery_tests.py` on Windows to exercise the
public staging checkpoint with disposable files. It checks configure-only and
duplicate candidates, denied VST3 and Standalone traversal, literal paths and
restored staging.

## Headless self-tests (DSP + state)

```bash
scripts/build.sh                 # build (produces AnamorphTests + AnamorphStateTests)
scripts/run-tests.sh             # runs BOTH console apps (fail-closed: a missing binary fails)
```

`run-tests.sh` finds `AnamorphTests` and `AnamorphStateTests` under `build/` and runs both; it
exits non-zero on any failed `check` or missing binary. Evidence [Verified]: scripts/run-tests.sh.

### What the tests cover

`python3 tests/juce_cache_tests.py` runs 28 CMake cache/source-provenance regression tests
(CMake, Ninja, Git and a C/C++ compiler required). They exercise the real top-level build file
with a local JUCE stand-in: fresh/repeated configuration, previous 9.0.2/9.0.3/9.0.4 fields,
full/partial resets, custom pins and intentional local comparisons. Git-backed source overrides
must match immutable pins. Explicit archives remain supported, including without Git installed
and inside an unrelated repository; normal fetched sources without Git identity and overrides
with broken metadata are refused. Archive tests reach a deliberate product-target boundary
marker after the provenance check. No JUCE download or plugin compilation occurs.
The `linux` and `merge-check` CI jobs run them before their normal configuration.

`tests/dsp_tests.cpp` has **77 DSP tests** (Test 1 to Test 77; Tests 3 and 4 run as one) and the A/B
active-slot clamp guard, using a `check(cond, "what")` harness, covering: MS
round-trip (bit-exact), transparent default, true-bypass null + latency match, Mono Maker
(post-Mix), Multiband mono-compat, Solo band selectivity + transparency, Level Match
(unity/no-ratchet/silence-freeze/mix-coupling/multiband-unity), crossover automation safety,
meter NaN recovery and finite-square overflow recovery (Test 19), including finite
RMS publication, continued recovery, held peak and RMS clip feedback, latch reset
and the unaffected channel; four click-free crossfade tests (transitions, bypass, multiband enable,
solo+multiband-enable), the dry-align gate comb regression (`testDryAlignGateRecomb`,
Wave 2 / H4: aggregate mono RMS through a Mix dip after a gated full-wet stretch;
this default-crossover noise case does not establish worst-frequency/sample-level reconstruction), the split-movement regression
(`testMultibandSplitDragNoPitchShift`, Test 29): the worst 100 ms pitch chunk of a 150 Hz tone
must stay < 18 cents (the accepted controlled-FM bound of the R(f) = 4·max(1, f/300) oct/s
slew-limited smoother, ADR-0015 final + slow-drag fix) through drags and the whole catch-up —
including an unbroken crawl-crossing scenario where the crossover passes the tone (~14 cents
measured; the pre-0.8.10 uncapped ~8 oct/s glide measures ~28 and the interim bare one-pole
tracker ~50, both fail) — the max spectral spur around a 1 kHz tone during a 60 Hz-cadence drag
must stay below −31 dBc (measures −41.3; the interim chained bank crossfades measure −28.5 dBc
and the rejected fref=150 cap variant −27, both fail), a discrete 4-octave target step must land
within ~200 ms via the bank crossfade, a RELEASED 6-octave flick must land by plain gliding well
under a second, and a NORMAL-SPEED drag (150 Hz → 12 kHz over 0.95 s at a 60 Hz cadence,
~600 px/s on the real display) must have its audible band edge AT the target 0.1–0.35 s after
release on both paths (the flat 4 oct/s cap of the slow-drag regression measures 0.47 of full
level on the solo path and 0.60 of the width-0 leak on the multiband path — both fail), all
click-free — on both the Multiband and Solo-monitor paths; and the forced-duck dry-fill gain regression (`testDryFillRespectsOutputGain`, Test 30):
with Output Gain at −24 dB an undo/redo-style Mix toggle must not spike beyond 2× the steady
output (the unscaled raw-level fill measures 15.8× and fails) while still filling the dip; and
the forced-swap-during-fade-out regression (`testForcedSwapDuringOrdinaryFadeOut`, Test 31): a
forced bulk swap landing while an ordinary discrete duck is still fading OUT must keep forced
semantics — stale delay-line audio must not replay after the silent bottom (the pre-fix engine,
which dropped the consumed forced request in that window, measures a 0.494-peak Haas-tail replay
against silent input and fails) — while the upgrade stays click-free and the duck still bottoms
at silence; and the high-sample-rate terminal-snap regression (`testHighRateCrossoverSnap`,
Test 32): a moved crossover must land **bitwise-exactly** on its target and let the solo
monitor's settled fast path go cold, at 44.1/48/96/192 kHz, through targets inside the measured
192 kHz float-stall zones (just above the binade edges ≥ 2048 Hz) including the worst one
(16.6 kHz) — the pre-fix glide, whose one-pole add stalls below `ulp(f)/2` while the gap is
still above the terminal-snap eps, rests 0.4688/0.9375/1.8750/3.75 Hz short at 192 kHz, never
goes cold, and fails, while the normal-rate passes double as the unchanged-behavior guard; and
the solo-monitor cold-through-drag regression (`testSoloColdThroughDrag`, Test 33, Wave 3): with
NOTHING soloed, dragging the splits at UI cadence must leave the monitor's settled fast path
engaged — the bank stays cold, the output buffer is **bit-untouched** on every block — and
re-engaging a solo must snap the cutoffs to the freshest drag targets under the engage crossfade
(the pre-Wave-3 gains+cutoffs gate wakes the bank on the first target move and glides instead of
snapping, failing both the stayed-cold and freshest-snap checks); and the parked-Haas
warm-history regression (`testHaasParkedWarmHistory`, Test 34, Wave 4): with Haas selected and
Amount settled at exactly 0 (under FTZ, as on the real audio thread) every block must pass
through **bit-untouched**, re-engaging on silent input must play back audio recorded WHILE
parked (the delay lines must keep recording through the parked fast path — this fails if a
future change stops the parked ring writes), and re-parking must return to bit-transparency
once the wet glide drains; and three feature-coverage tests added after a 2026-08-18
line/branch-coverage audit found these shipped stages had **zero** executions in either suite:
mono-sum input conditioning (`testMonoSumInputConditioning`, Test 35: a pure-side tone is
silenced, a mono tone passes at level with no side content, and mono-sum-off preserves the side
control), M/S input solo (`testMsSoloInputIsolation`, Test 36: Mid solo passes mono / rejects
side, Side solo passes side — and, the documented feedback-#15 property, Side solo on mono
content stays silent even at full Amount because the solo runs BEFORE the widener), and the
Level-Match injection consume paths (`testMatchInjectRestore`, Test 37, feedback #16/#23: both
the un-ducked defensive consume and the forced-duck silent-bottom consume adopt the injected
per-A/B-slot trim as a SEED — measured ≤ −4 dB displayed from a −6 dB injection — after which
MEASURE re-converges as the design intends, with no level slam); and the audio-path allocation
guard (`testProcessIsAllocationFree`, Test 38, ADR-0029): `tests/AllocationGuard.h` replaces
`operator new`/`delete` and interposes the malloc family, arms the counters **only** around
`process()` (allocation in `prepare()` is required by policy), and asserts zero across the same
algorithm × oversampling × M/S matrix — 3,840 armed calls. It is the tier that reaches **MSVC**,
where RealtimeSanitizer does not run, since `operator new` replacement is standard C++. The test
**self-checks its counters first** and discloses any half that is not live: the malloc half is
compiled out under ASan (an executable-defined `malloc` fights ASan's allocator) and the whole
guard is compiled out for the valgrind build (`-DANAMORPH_NO_ALLOC_GUARD` — memcheck reports
`Mismatched free() / delete []` when `operator new` hands back `std::malloc` memory), each with a
`::warning::` rather than a silent pass. Under RealtimeSanitizer the whole guard is compiled out
too, and there it is a correctness requirement rather than a convenience — its interposers would
shadow RTSan's own and blind that lane (ADR-0029 §7). That stand-down is detected by
`__has_feature(realtime_sanitizer)` and **cross-checked from outside the compiler**: the
`realtime` job also passes `-DANAMORPH_RTSAN_LANE=1`, and the header `#error`s if the lane is
declared while the guard is still live, so a renamed or removed feature name fails the build
instead of silently hollowing out the lane.

The **A7-9 near-silent parked-identity guard**
(`testA79ParkedNearSilentIdentity`, Test 42, added 2026-08-30). A 2026-08-30 review pass measured that the pre-A7-9
stalled paths moved **near-silent NONZERO** input too — the absorption `x + residual == x` needs
`|x| >= 2^24 * |residual|`, and tails at 1e-25…1e-37 of full scale with warm loud history differ
from the parked paths by up to 1.204e-35 inside the delay-history window
(`worklogs/performance/PERF_AUDIT_A7-9_NEARSILENT_SCOPE.md`). The test drives one instance to the
stall the way a user does, re-warms the history, and asserts the parked output is **bit-exact
identity** (`memcmp`) on 1e-30 and 1e-35 tails — two amplitudes because the discriminating window is
posture-dependent (FTZ: both fire against the pre-fix sources; `ANAMORPH_TESTS_NO_FTZ`: the 1e-35
tail fires) — plus a stimulus self-check so it cannot pass vacuously. Twelve checks, proven to fail
against the pre-A7-9 sources on all four module/rate cases.

The test before it is the **A7-9 parked-path liveness gate**
(`testA79ParkedPathsReachableAfterStall`, Test 41). It answers a question this suite could not ask
for two waves: *is a fast path ever actually reached?* `VelvetNoise`, `HaasProcessor` and
`ChorusEngine` each carry a cheap Amount-0 path, and each was gated on the wet glide reaching
**exactly** 0 — which under FTZ it never does, because with a 0 target the update is `a -= k*a` and
the DECREMENT underflows before `a` does, stalling the glide just under `FLT_MIN/k`. Every one of
those paths was therefore dead after a user turned Amount down, and nothing observed it, because on
ordinary real signal `x + 1e-35*(d - x)` is bit-exactly `x` (Test 42 above covers the near-silent
class where that absorption fails).

The oracle is **a second instance of the same module**. `S` is driven the way a user drives it —
engaged, then turned down and left to stall. `P` sees the identical input with Amount at 0 from
`prepare()`, so it is genuinely parked. All three modules record the **input** in their delay lines
rather than their own output, so the two rings hold identical history and any difference between the
two outputs is the residual and nothing else. Three checks per case, each a different claim: real
signal must be **exactly** equal (the "A7-9 changed no audible bit" guard, true before and after);
digital silence must stay within the derived `FLT_MIN/k` stall ceiling; and digital silence must be
**exactly 0** — which is the gate, and which **fails on all four cases against the pre-A7-9
sources**. `ChorusEngine` is run at 48 kHz *and* 192 kHz because its smoothing coefficient is the
only rate-dependent one of the three, so 192 kHz is where the worst case lives and it is asserted
rather than extrapolated. Under `ANAMORPH_TESTS_NO_FTZ` the stall still
occurs — at a ~7e-43 subnormal rather than ~`FLT_MIN/k` (an earlier version of this paragraph and of
the test's own comment claimed the glide walks to a true zero there; both were corrected against
measurement — platform-coverage audit F-2) — the fixpoint gate parks on it, and the exact-zero check
would still fire against the pre-fix sources. No discrimination is lost without FTZ; only the stall
value moves.

The DSP test before it is the **Velvet gather/per-sample path-equivalence oracle**
(`testVelvetGatherEqualsPerSampleLoop`, Test 40, A7-2T). It exists because the guard described next
is a RELATIVE one: Test 39 compares the build under test against itself at different block lengths,
so its oracle cannot see a defect that is a pure function of the sample stream -- a gather whose
taps all read one sample too deep gives the same wrong answer at every block length. Test 40 supplies
the missing ABSOLUTE reference, and needs no product change to do it: the module already contains two
implementations of the same arithmetic, and the gather's eligibility gate ends with
`numSamples <= (int) accum.size()` while `accum` is sized from `prepare()`'s `maxBlockSize` alone --
so an instance prepared for a SMALLER block runs the per-sample loop over the same audio, with an
identical ring, tap set, weights and coefficients (all derived from the sample rate and seed, never
from the block size). The two must be **bit-identical**. Swept at **44.1 / 48 / 96 / 192 kHz** over
block sizes **32 / 128 / 512 / 4096** plus a **density-1.0** pass: 4096 exceeds `decorrSamps` at 44.1
and 48 kHz, so every tap splits into a ring run plus a same-block tail -- a regime Test 39 cannot
reach, its largest block being 512 -- and density 1.0 activates all 64 taps, where the default 0.5
activates only the shallow 32. It **proves itself live** on a seeded one-sample tap-delay error,
which fails 20 of its 20 equivalence checks at sample 3 of block 0. The same seed is caught by Test 39
too, but through that test's SCHEDULE rather than its oracle -- at block 215, its transport stop;
with the stop removed, at block 247, its moving density; with every path crossing removed, not at all.
**This test is the gate for A7-2**: the ring-gather rewrite is bit-identical when right and silently
wrong-by-a-constant-delay when not, and it must not land before this is green.

The DSP test before *that* is the **Velvet block-length invariance guard**
(`testVelvetBlockLengthInvariance`, Test 39, A7-1 / 0.9.5; renamed under A7-2B). It was written when
`VelvetNoise` carried its H5 linear history image ACROSS blocks -- slid forward rather than
re-gathered -- which made the image cross-block state, correct only while every path that did not
maintain it invalidated it. **A7-2B deleted the image and the slide**, so that state no longer
exists; the test is kept unchanged because its assertion is about the module's contract rather than
that mechanism, and it now guards the ring split's block-anchored arithmetic instead. The test
drives the module through one fixed schedule (engage, park,
re-engage, transport stop, moving density) at **44.1 / 48 / 96 / 192 kHz**, once in 512-sample
blocks, once in 32-sample blocks and once through a **cycle of mixed sizes** (32, 128, 64, 256, 32 --
summing to 512, so the events still land on a block boundary and every neighbouring pair differs),
and requires all three to be **bit-identical**: every piece of state here advances per SAMPLE, so the
output is a function of the sample stream alone, and any per-block bookkeeping that is wrong BY THE
BLOCK LENGTH -- a stale slide offset then, a mis-split ring run now -- perturbs the runs differently
and cannot survive the comparison. The mixed cycle is what
exercises the slide arithmetic's real subject: `linHistSlide` carries the JUST-PROCESSED block's
length, so a run whose blocks never change size could be correct with the offset confused for a
constant. The comparison is made on BITS rather than with `==` -- `-Wfloat-equal` is at zero in the
Clang baseline, and a float `==` is the wrong predicate for a bit-identity claim anyway, calling +0
and -0 equal (which this module's own signed-zero algebra cares about) and NaN unequal to itself. The same test passes unchanged against the pre-0.9.5 engine, so it asserts a
contract the module already had rather than one invented for the change. It **proves itself live**
three ways: the engaged stretch must really decorrelate; the transport stop must really flush the
wet (measured 15.4-25.2 % of the engaged figure with the stop, 90.6-128.9 % with the stop event
removed, so the 50 % bound sits between two measured populations); and both defect classes were
seeded and caught -- a wrong slide fails at sample 32, a missing invalidation at the stop block.
`worklogs/performance/PERF_AUDIT_0.9.5_IMPLEMENTATION.md` §2.2.

**Road-map R7's production-path coverage — Tests 59–61 (PR #155, 2026-09-22).** Three paths every host runs
and no test had executed, found under gcov and each proven live by mutation
(`worklogs/R7_PRODUCTION_PATH_COVERAGE.md`). **Test 59** (`testNonFiniteBurstSelfHeals`) feeds one
block of NaN / +Inf through `AnamorphEngine::process` — the ADR-0009 guard's scrub-and-reset block
had run zero times — and asserts, over the four algorithms × Oversampling Off / 2× × Level Match
off / on, that no non-finite sample reaches the host, that the published Level-Match gain stays
finite, and that the chain is not left latched (within 6 dB of a twin fed zeros; Haas and Velvet
back within 0.1 dB). **Test 60** (`testEngagedWrapCarriesTheReportedLatency`) measures the engaged
oversampling wrap's processed-path phase delay at 300 Hz against the reported latency (within 0.01
samples) and pins the reported 4 / 6 / 6 at 44.1 / 48 / 96 kHz; Tests 3+4 and 52 measure only rings
delayed BY that number. Its 0.35 fs control is also the only check in either suite that Drive
engages the wrap at all. **Test 61** (`testScopeRingHandsTheNewestFramesOldestFirst`) drives
`ScopeBuffer` single-threaded at 441-frame blocks across 2.7 laps: `readLatest` returns exactly the
newest frames, oldest first, including through the second copy segment a straddling block takes;
on failure it prints the first mismatched frame's write count, read length, index and exact
hexadecimal expected/actual samples at reporting time (Build & Validate #1777's Rosetta
investigation). Those print operands may be reloaded after the comparison; they do not
necessarily identify the values or flags used by the failing comparison. The main
98232689 recurrence is recorded in `worklogs/2026-10-25-normal-validation.md`.
The owner-authorized [Phase II](https://github.com/skyRolly/Anamorph/blob/dc67f1a242577882f2c2144ffd13177d73361b17/TEST61_PHASE2_REPORT.md)
completed four bounded original/observer DSP runs without reproduction; it did
not run State or repair the original failure. Active investigation is deferred,
with reopen triggers in `docs/FUTURE_RISKS.md` RISK-021. The unchanged normal
Rosetta DSP and following State suites remain mandatory release gates.
That original Test 61 is deliberately serial. ADR-0070 adds independent production
State tests 150–151 for the cross-thread contract and consumer failure behavior;
the original test is retained unchanged. Tests 55–58, from the same
PR's earlier rounds, have no entry here yet; their evidence is in CHANGELOG `[0.9.9]` and the ADR
corrections those entries cite.

**The host reset's chorus re-seed — Test 62 (PR #155, 2026-09-23).** A host reset
(`ResetScope::audioTailsOnly`) now re-seeds the Chorus / Dimensional wet and depth, as `prepare()`
does (ER-DSP-09); State test 126 below proves the sound. **Test 62**
(`testHostResetChorusSeedIsScoped`) pins where that seed sits and when it must not run, at engine
level: a host reset inside a forced swap (Chorus 0.3 → 0.9) and inside an ordinary duck (Haas →
Dimensional) is bit-identical to a fresh engine at the NEW settings, so the seed runs after the duck
flush; a NaN Amount pending at the reset is not seeded, so no block is self-healed when the host
recovers (ADR-0009); and a Haas session host-reset then switched to Chorus is bit-identical to the
same session with no reset, so an idle chorus is left alone. Against the pre-fix engine: 2 of its 4
checks fail (the forced swap and the duck). Each guard is proven live by its own mutant
(`worklogs/R6_HOST_RESET_SCOPE_AND_STATE_COVERAGE.md` §U).

**A host reset inside a forced swap lands where the swap's bottom would — Test 63 (PR #155,
2026-09-23).** A forced swap (A/B, preset load, undo, redo) applies its new state at the silent
bottom of a ~6 ms fade, smoothers snapped and every node cleared (ADR-0004, decision 1). A host
reset landing before that bottom adopted the new state after the node resets and without the snap,
so Mix / Width / Output / balance glided in over 20 ms (Drive 32 ms, polarity 5 ms) and the Haas delay and the
multiband crossovers and widths glided from the OLD values, the delay stalling short of its target
for good. **Test 63** (`testHostResetInAForcedSwapLandsSettled`) compares, bit-exactly over 1 s,
a host reset inside the fade with a fresh engine at the target: the engine smoothers in both
directions with the reset 1, 64 and 289 samples in (289: silent, bottom not yet run); the Haas delay
both ways; crossover, band width and Band Solo; a latency-changing Oversampling Off → 2× swap with
Drive; swaps into Chorus and Dimensional (with Test 62's re-seed); and the other three ways into a
forced fade-out (an ordinary duck upgraded, a re-arm from the fade-in, a retarget). Its adversarial
legs pass on both engines: a swap finished before the reset, a reset in the fade-in, a live edit's
glide (engine smoothers, Haas amount, Mono Maker cutoff, Velvet density) and an ordinary duck's
riders left gliding (oracle: the same controls on silent history, no reset), and an unconsumed duck
request commuting with the reset. Against the pre-fix engine 15 of
its 22 checks fail, every in-fade leg; each rejected variant (the snap alone, the reorder alone, a
snap on every duck or every reset, a module-glide snap on every reset) fails a named leg
(`worklogs/R6_HOST_RESET_SCOPE_AND_STATE_COVERAGE.md` §V).

**A non-finite glide target does not latch Mono Maker or the Velvet density — Test 64
(2026-09-24).** Two module glides had R7's latch shape (`current += k·(target − current)`, a
`reset()` that never reseeds it). A NaN Mono Maker cutoff at any `prepare()` muted the output
through a finite value, a host reset and a forced swap until a finite re-prepare; a NaN Velvet
density froze the density (and a re-prepare while NaN built zero taps) with the output finite, so
the self-heal never fired. **Test 64** (`testNonFiniteGlideTargetsDoNotLatch`) drives the engine
API — Mono Maker's parameter range maps a host NaN to 500 Hz, so that half is the engine's own
contract — through eight legs (bad at the first prepare, live then a re-prepare, Mono Maker off at
prepare then switched on, and a re-prepare from 96 to 44.1 kHz with a 30 kHz cutoff; for Velvet the
first two, a re-prepare, and a NaN landing on a density glide in flight) × five spellings (quiet
NaN, a payload NaN, −NaN, ±Inf), then a finite value, a host reset and a forced swap. Each leg must
be bit-identical, block for block, to a twin engine that kept the last finite value (a fresh engine:
120 Hz / density 0.5; ±Inf on Mono Maker: ±FLT_MAX, which the clamp maps to the same range ends),
with a control proving the finite move is audible. Against the pre-fix code its equality check
fails in 32 of the 40 legs (Mono Maker NaN muted 248–270 of 260–320 blocks; Velvet differs from the
finite move on, or from the bad block itself — ±Inf on the live legs, every spelling mid-glide);
removing either guard alone fails it, and so
does the first version of the Mono Maker guard, which kept the cutoff unclamped across the rate drop
(`worklogs/NONFINITE_PARAMETERS_AND_F13.md`).

**Mono Maker finite cutoff re-prepare (ADR-0009).** Run
`AnamorphTests --mono-maker-reprepare` in the production and diagnostic
builds. The full DSP suites run the same fixture. Direct calls prepare at
96 kHz, process an initial block, and compare the first 44.1 kHz block bit
for bit with a fresh owner at the bounded cutoff. The cases include the
20 and 500 Hz parameter limits, 350 Hz, the 19,845 Hz ceiling, a retained
30 kHz cutoff, and a NaN target. Returning to 96 kHz checks the stored
clamp without issuing another cutoff request. A complete engine compares
its first new-rate block with a fresh engine using the equivalent snapshot.
The comparison requires finite output, an audible reference and no reported
direct-call fault. [Fixture](../../tests/mono_maker_reprepare_tests.h)

**A sustained non-finite input burst does not silence the output with Level Match on — Test 65
(2026-09-24).** The matcher publishes NaN from a non-finite input sample until the self-heal's
`loudness.reset()` later in the same block, and the engine made that reading its match target —
`decibelsToGain (NaN)` = 0, a finite value the self-heal never sees. **Test 65**
(`testNonFiniteBurstKeepsLevelMatchAudible`) feeds a NaN in every 97th sample for 1 s to twin engines
with Level Match off and on (Haas, Velvet, Chorus × Oversampling Off / 2×, Drive 6 dB), and asserts
that the output stays finite, that Level Match on leaves no more silent blocks than off (+2), and that
its burst level is the off level moved by the pre-burst match gain (within 3 dB). Against the pre-fix
engine both level checks fail: 164–165 of 187 blocks silent with Level Match on, 0–2 with it off.

**Level Match engages at the level it measured when the switch changes only its gain — Test 66
(2026-09-24; ADR-0007, Amendment 2026-09-24, owner ruling O4g; KI-031).** While Level Match is off its
applied gain rests at unity, so every engage faded in at unity and glided to the published value over
~0.6 s — up to +7 dB above both ends of the switch, or a mirror dip at a positive match. A switch that
turns Level Match on and changes nothing the measurement reads now lands the applied gain on the value
published right after the bottom block's measurement (`measurementInputsDiffer`, and `duckMeasDirty`
for what an ordinary duck made live on the way down); any other switch keeps the glide, pending F13(2).
**Test 66** (`testLevelMatchEngagesAtTheLevelItMeasured`, the engine contract) reads the applied gain
against an event-matched twin — same seeded noise and history, the SAME duck, Level Match off at a known
Output Gain — as a per-block least-squares gain whose residual must stay ≤ 1e-3. LAND is max|D| ≤ 0.1 dB
for 0.6 s from the first full-level block, no excursion over 0.2 dB outside [pre-switch gain, published],
and an un-ducked −20 dB injection proving Level Match is on; NOT LAND is glide fraction φ ≥ 0.5
(0.797–0.806 measured). Legs: (1) forced Undo of Apply at Drive 4 / 8 / 10; (2) a positive match;
(3) hand engages at Output Gain m, from −12 / 0 / +6, with Output Gain, Output Balance, Band Solo and
Bypass riding the snapshot, and a re-engage that re-ducks a dirty disengage's fade-in; (4) every
tolerant field at ±1 ulp (the log-mapped crossovers and Mono Maker Freq at ±2e-6, just over the 1.6e-6
preset drift that sizes the tolerance) under Haas / Multiband / Mono Maker, Chorus and Velvet — LAND;
(5) 31 Case-B legs, forced and ordinary-same-snapshot: Drive +0.01 dB and +1 ulp, Mix −0.001 and −1 ulp,
Width +0.001, each discrete change, Drive edits arriving or returning mid-fade-out, an ordinary engage
upgraded to forced, and the discrete edits that change no sample but re-arm — NOT LAND; (6) the A/B
injection at a forced bottom and at the defensive (ordinary) consumer, (7) Redo and Apply, (9) a host
reset in the fade-out and in the fade-in — each bit-identical to its unchanged twin; (8) Level Match on
in both states, Drive 0 → 10 — φ ≥ 0.3 (0.755), pinning current behaviour pending F13(2); (10) a field
sweep over every `EngineParameters` member (a structured binding makes the count a compile error to get
wrong) and five bases, where a pair of Level-Match-off engines decides "measurement-inert" by a
bit-identical published trajectory and the engaging engine must land exactly when the field is inert;
(11) WHEN it lands: an ordinary engage while the matcher moves ~0.66 dB per block, |D| ≤ 0.1 dB in the
bottom block itself. The allocation guard is armed around every landing (2,916 calls, 55 of 55 landings,
zero allocations). 29 checks, ~1.07 s native. Against the pre-fix engine 6 of the 29 fail (D at the first
full-level block +2.95 to +6.66 dB, −4.95 dB at the positive match). All 21 engine variants of worklog §J
are rejected, each by a named leg — among them an ungated landing, no dirty flag, a tolerant Drive or
Mix, no `!procChanged`, an injection that loses priority, a band guard one band high, a tolerance tighter
than the drift, and a landing before the bottom block's measurement (leg 11).

**An A/B injection re-arms the Level-Match analysis when the slots differ in what it reads, and a
same-rate re-prepare keeps the result — Test 67 (2026-09-24; ADR-0007, Amendment of 2026-09-24,
F13(2) Q1 and Q5; KI-030).** The matcher has an *analysis* (the K-weighting biquads and two 0.4 s
integrators) and a *result* (`displayedGainDb`, `prevPredictedGainDb`, the published value);
`softReset()` clears the first and keeps the second. Before this round an A/B injection landed the
destination slot's gain on the source slot's analysis, which dragged it back toward the source for
seconds, and every re-prepare flushed a result that still described the sound. Now an injection
consumed at a duck bottom re-arms the analysis iff the switch changes a measurement input
(`measurementInputsDiffer`, or `duckMeasDirty` for what an ordinary duck made live) — at the forced
consumer and at the defensive one — and a `prepare()` at an unchanged rate whose primed snapshot moves
no measurement input keeps the result bit-exact and re-arms the analysis. **Test 67**
(`testLevelMatchAbRearmAndSameRateReprepare`, the engine contract) observes a re-arm through the public
API by feeding silence right after the event: a re-armed analysis closes the matcher's gate at once and
the published value holds exactly; a stale one keeps the gate open and moves it (HOLD < 1e-6 dB, 0
measured; MOVE > 1 dB, 1.88–4.67 measured), and every probe first proves its injection was consumed in
the block it judges. Transients are read against a fresh engine prepared at the destination and fed
the same seeded input from sample 0 — the published D(t) and a per-block least-squares output gain,
for 3 s. Legs: (1) an A/B-shaped forced swap for every `EngineParameters` member under four bases
(Haas; Velvet, 2 bands, Mono Maker; Chorus, 4 bands; Dimensional, 1 band, Mono Maker) plus the
identical slot — the value holds iff the field is a measurement input or a `processingDiffers` path
change, and the post-tap, guarded-out and identical rows move; (2) a continuous-only A/B, Drive 2 ↔ 8,
injecting the fresh destination's converged value — within 0.1 dB of the fresh engine for 3 s (0.018 /
0.015 dB published, 0.017 / 0.012 dB output); (3) Drive 0 ↔ 10 — the same A/B (0.019 / 0.014 dB), and
the forced swap without an injection (undo / preset), which does not re-arm and tracks the same edit
made live within 0.5 dB from the first full-level block (0.348 / 0.167 dB) — pinned as-is (Q2); (4) an
ordinary duck upgraded to forced by an A/B re-arms when a Drive edit went live during its fade-out,
and the defensive consumer re-arms at an ordinary bottom that changed a measurement input — neither
one block before or after that bottom, or without a duck; (5) re-prepare: same rate and block, 256 →
512, and a primed Output-Gain-only snapshot keep the value bit-exact through the first block (the
value is displaced off the predict floor first, so a keep that lost `prevPredictedGainDb` is caught),
then silence holds; the audible run applies −6.080 dB in its first block against the converged
−6.084 dB and stays within 0.1 dB for 3 s; 48 → 44.1 kHz and a primed Drive change flush to exactly
0 dB and then match a first prepare bit for bit; a first prepare at 44.1 kHz — the rate an unprepared
engine reads — from the default snapshot measures like one primed with the sound (within 0.3 dB after
2 s; 0.016), which only "prepared before" tells from a same-rate keep. Leg (1b): an injection above the
predict floor is published exactly and holds, so the re-arm clears the analysis and not the predict's
memory. The allocation guard is armed around every injection bottom (664 calls, zero allocations).
37 checks, ~0.75 s native. Against the pre-change engine (`daa6809`) 13 of the 37 fail — the A/B runs
sit 1.33 / 1.63 dB off at Drive 2 ↔ 8 and 3.46 / 4.92 dB
off at 0 ↔ 10, and every re-prepare flushed (2.02 dB off at the first block) — while the path rows,
the move rows, the forced-without-injection legs, the ordinary controls and the flushes pass on both.
Eleven engine variants are each rejected by a named leg: a re-arm at every injection, no `duckMeasDirty`
in the rule, a forced bottom that re-arms without an injection, a fallback consumer that always
re-arms, no defensive re-arm, a keep across a rate change, a keep that ignores the primed snapshot, a
keep that loses the predict's memory, a keep that does not re-arm, an injection re-arm through
`reset()` (leg 1b), and a keep decided without "prepared before" (leg 5).

**A kept Level-Match result is the applied gain from the first block after a same-rate re-prepare, at
any input level — Test 68 (2026-09-25; ADR-0007, Amendment of 2026-09-24, F13(2) Q5, and its
correction of 2026-09-25; the Devin review of PR #156).** Q5 keeps the published result across a
same-rate re-prepare, but `prepare()` wrote the applied gain (`matchGainSmooth`) to unity and only the
silence→audio snap in `process()` landed it — a snap that fires only on a block whose conditioned
input reaches `inSq ≥ 1e-6·n` (~−60 dBFS). Audio resumed below it played the smoother's 0.12 s glide
from 0 dB to the kept value. **Test 68** (`testLevelMatchKeptResultIsTheAppliedGainFromTheFirstBlock`,
the engine contract) reads the applied gain per sample as run / twin, the twin an event-matched engine
with Level Match off at Output Gain 0 dB (exact to one rounding; the per-block least-squares residual
≤ 1e-6 once the gain is constant, ≤ 9e-16 measured). Legs: (1)–(5) kept re-prepares with Level Match on
— Drive 8 (retained −6.087 dB) resumed at −70 dBFS (the Devin review's example), −90 and −125 dBFS;
Drive 20 / 24 / 2 (−10.41 / −10.95 / −2.79 dB); a positive match (Width 0 on anti-correlated input,
+7.71 dB) — each applied within 0.02 dB of the retained value from the first sample and at every
sample for 0.149 s, with premises asserted: the keep (bit-exact across prepare), the twin sharing the
measurement, the published value holding, every resumed block's input mean(L² + R²) under half the
snap's rule, Level Match engaged, and the re-prepare real (the first block's output energy ≥ 30 dB
below a no-re-prepare control still carrying the loud Haas tail); (6) Level Match OFF across a kept
re-prepare, engaged in the first block after it: a Case-B engage still glides from unity (φ 0.765), a
Case-A engage lands (the smoother was left at unity); (7) 48 → 44.1 kHz, the flush unchanged — the
applied gain starts at unity and glides to the predict floor at every quiet level (the behavioural proof
that those levels are under the detector) and snaps at the loud one; (8) an invalid result falls back to
unity — a NaN that reaches `prepare()` through the engine API (`injectMatchGainDb (+Inf)` with Level
Match off; the processor cannot inject it), a NaN burst the self-heal flushes, a primed Drive change;
(9) an injection right after a kept re-prepare still wins; (10) a host reset after one leaves the
applied gain alone; (11) through the unprimed engine API, a kept re-prepare that resolves an in-flight
Level-Match engage applies the kept value from the first sample (the state `reset()` settles decides).
30 checks, ~0.16 s native. Against the pre-fix engine (`a7d2b88`) 5 fail — the claims of the kept legs: every one started at unity (−70 dBFS: −0.001 / −0.373 / −1.170 / −2.521 /
−6.087 dB at 0 / 10 / 30 / 60 / 120 ms), at −125 dBFS as at −70. Rejected variants: the silence
detector lowered to 1e-12·n instead of the fix (the −125 dBFS legs, and the quiet flushes snap), a snap
on `prevInputSilent` alone (Case B lands, the quiet flushes snap), the fix without its Level-Match gate
(Case B φ 0.094), the keep without its `isfinite` term (the NaN is kept and the run goes silent), and
the write placed before `reset()` or gated on the Level-Match state read before it (leg 11).

**A same-rate re-prepare keeps the Level-Match result only while it is current — Test 69 (2026-09-25;
ADR-0007, Amendment of 2026-09-25; the Devin review of PR #156, "Live edits retain stale match
gain").**

*The contract.* F13(2) Q5 kept the published result whenever the snapshot `primeParameters()`
adopts changes no measurement input. But a live edit, a drag, a duck bottom, a forced swap and a
host reset that completes one have all written `p` before the host re-prepares, so the prime saw
nothing. The kept value then described the previous sound: Width 1 → 2, 5 ms, kept 2.28 dB off.
`LoudnessMatch::inputsChanged()` now marks every such adoption. `prepare()` keeps a result only once
`isResultCurrent()` holds: the post-change measurements make up at least half of the published value,
and it agrees with their mean within 0.1 dB. A block counts toward them only while the input heard
since the change is above the silence gate and at least half of the dry integrator. `prepare()` also
refuses while a duck that changes a measurement input is in flight: before its bottom, which reports the
change and retires the flag (Test 72).

**Test 69** (`testLevelMatchReprepareKeepsOnlyACurrentResult`, the engine contract) reads the published value across
`primeParameters → prepare → setParameters`, the processor's `prepareToPlay` sequence. "Flush" means
exactly 0 dB after it, and then the restore control's published trajectory, bit for bit. The restore
control is the same state primed without the live edit. "Keep" means bit-identical across it. A fresh
engine prepared at the destination and fed the same seeded input is the measure's answer. Every leg
first proves its premises:
- the edit was heard, from its block's output against a no-edit twin;
- the measure had not caught up (≥ 0.3 dB off the fresh engine, 0.62–6.54 dB measured), or had caught up,
  read through the published value itself: 0.5 s all within 0.05 dB of the fresh engine and moving
  < 0.01 dB. No leg waits a fixed guess.

Legs:
- **(1a)–(1s) One per measurement-input category, re-prepared right after the change.** Each flushes
  like the restore route. The categories:
  - Drive up (the predict floor) and down, Mix, Width (the Devin case), Amount, Input Balance;
  - Haas delay, Velvet density and Chorus depth under their algorithms;
  - a Multiband width and split, the Mono Maker frequency, a polarity flip;
  - Drive with Level Match off;
  - an algorithm change through its ordinary duck, a forced swap without an injection (preset / undo),
    an ordinary duck's entry, a Width edit in a duck's **fade-in** (no bottom follows to report it,
    with its no-edit twin kept), and a forced swap completed by a host reset.
- **(7) A drag** of 0.5 s, one edit per block: flushes.
- **(2a)–(2f) Convergence, and a second edit.**
  - Width, Drive, Mix and Amount, and a small Width 1 → 1.05, keep bit-exact once the measure has caught
    up: 2.3–5.7 s after the edit, 0.011–0.018 dB off the fresh engine.
  - The same edits flush while they are still ≥ 0.3 dB off.
  - A second edit on a caught-up result flushes again.
- **(3a)–(3g) What the measurement does not read keeps:**
  - Output Gain, where it is heard (Level Match off), Output Balance, Bypass, Band Solo;
  - two guarded-out fields, whose edit blocks are bit-identical;
  - the Level Match switch through its duck.
- **(4a)/(4b) Silence after an edit.** A Width edit followed by 3 s of digital silence still flushes:
  silence confirms nothing. Once audio resumes and the measure catches up, it keeps.
- **(5a) An A/B injection** keeps the injected slot gain, and P1b's re-arm is unchanged.
- **(5b)–(5d) A host reset right after an edit.** A re-prepare one block, or 0.5 s, later flushes. This
  is the rejected first design's failure mode: the reset empties the pre-change energy. Once the
  measure has caught up, it keeps.
- **(6) A NaN result still flushes.**
- **(8) A kept value resumed at −70 dBFS** is the applied gain from the first sample (Test 68's metric).
- **(9) The unprimed engine API:** `prepare()` with a forced duck to a measurement change in flight
  flushes, while its Output-Gain-only twin keeps.
- **(10) The matcher directly**, where its currency is public. Pre-change audio still in the pipeline
  arrives after the change and counts as post-change audio:
  - (10a) the input stops at the change while a wet tail goes on for 10 s. The published value settles
    on the tail's ratio to the silence floor, yet the result never goes current. Its twin, with the input
    6 dB under the same wet, goes current;
  - (10b) the same after a host reset right after the change: never current. The reset empties the
    pre-change snapshot, so only the gate rejects it;
  - (10c) tails of the old programme against a sliver of post-change input, over 25 input levels ×
    dry-tail lengths: never current while ≥ 0.3 dB off the returned ratio, and current on it 3.2 s
    after the input returns.

102 checks, ~2.0 s native. Against the pre-fix engine (`0fbce03`) 29 of the 94 checks of legs
(1)–(9) fail: exactly the flush claims. Every premise, keep and control passes on both engines. Leg
(10) drives the API the fix adds, so it has no pre-fix run; each rejected gate fails it (worklog §N5).

**An A/B slot's remembered Level-Match gain comes back with the validity of the result it was taken from
— Test 70 (2026-09-25; ADR-0007, Amendment of 2026-09-25, A/B provenance; the Devin review of PR #156,
"Unsettled A/B gain survives re-prepare").**

*The contract.* `LoudnessMatch` answers two questions:
- **current** (`isResultCurrent`, what `prepare()` keeps): the published value describes no previous state;
- **measured** (`isResultMeasured`): the value is the measure's own confirmed answer for the inputs it
  reads now. Measured implies current.

A flush is current and not measured, and the predict floor lowering a measured value leaves it current,
not measured. The engine keeps one record per A/B slot (`requestAbSwitch`): the value, whether it was
measured, and the adopted state and sample rate it was measured for. At the switch's bottom the record's
value is always restored, with the applied gain. It is restored as measured only if it was measured, at
the rate running now, for the same measurement inputs; otherwise it is restored not current. *Revised
2026-09-26 (Test 73):* a record not measured also carries the measure's post-change evidence, and when that
evidence is a measurement, at this rate for these inputs, the restore publishes its mean, measured. Leg
(3b)'s double switch restores such a record (A's), so its identity is now asserted by bit-identity with
(3a)'s bottom rather than by closeness to A's recorded value.

**Test 70** (`testAbLevelMatchMemoryCarriesItsProvenance`) drives the matcher directly and the engine
through the processor's prime / prepare / setParameters sequence. A same-rate re-prepare keeps a current
result bit-exact and flushes anything else to exactly 0 dB, so the verdict reads the validity. Every
restore is observed on digital silence through its bottom, so the published value there is the restored
value, compared bit for bit with the record; (2g) alone is heard. A fresh engine at the destination gives
what a keep is compared with.

Legs:
- **(1) The matcher.** A flush is not measured and is confirmed 2.68 s later; silence confirms nothing;
  `softReset` keeps the bit; `inputsChanged` and `setDisplayedGainDb (v, false)` clear it. A value
  restored unmeasured is not confirmed by the next audible block. The floor over a measured value
  un-measures it, and it is re-confirmed 0.89 s later. In every block, measured implies current.
- **(2) Capture and restore.** A measured record is kept 0.024 dB off. These flush: a stale source (a
  keep would be 1.71 dB off), a dirty ordinary duck (1.72, with its control kept), a flush-current
  capture (1.08), a floored restore left 3 blocks later (1.74, with its no-floor control kept), and a
  forced duck whose pending snapshot was never adopted (1.72, with its Output-Gain control kept).
  **(2g)** restores the stale record audibly against the same value injected as measured: published
  values and output are bit-identical, and only the verdict differs. Restoring the value and restoring
  its validity are separate.
- **(3) The request word.** A → B → A before a block, a second switch while armed, and `requestDuck`
  after a switch each keep B's record. `forgetAbMatchMemory` resets the records, drops a pending switch
  or an armed restore, and keeps a pending duck.
- **(4) The rate stamp and the prime.** A 48 kHz record at 44.1 kHz flushes by the stamp (the value is
  0.13 dB from a fresh 44.1 kHz engine). 48 → 44.1 → 48 keeps. A switch the prime takes restores B's
  record exactly on the first block at the same rate, and flushes at a new rate.
- **(5) The tolerance.** A preset round trip's drift (1.2e-6) keeps; 1e-4 flushes, with the same value.
- **(6) The raw API.** `injectMatchGainDb` stays caller-asserted measured; a NaN record or injection
  is never restored.
- **(7) P1b, separate from currency.** Across a Width difference the restore re-arms, measured or not;
  into identical inputs it does not re-arm, measured or not.

62 checks, ~0.6 s native. The API does not exist at `20af101`. The HEAD-equivalent composite (every
record measured, every restore current) fails 15; HEAD's own engine behind a six-line shim fails 23.
Every premise and keep passes on both. Each of M1–M15 (worklog §O7) and five further variants the
verifier added is rejected.

**A gain-only Level-Match engage lands on the value the matcher publishes, current or not — Test 71
(2026-09-25; ADR-0007, Note of 2026-09-25, stale engage; the Devin review of PR #156, "Level Match engages
on stale compensation").**

*The contract.* The matcher runs whether or not Level Match is on. A switch that turns Level Match on and
changes nothing the measurement reads (Case A) therefore finds it already measuring the sound that plays.
The applied gain lands on the value that block publishes: the value Level Match on throughout publishes
there, whether or not it has caught up with an earlier edit (`isResultCurrent`). Currency decides what a
result may be carried into (a re-prepare, an A/B record), not where the applied gain joins the published
trajectory. The landing validates nothing.

**Test 71** (`testLevelMatchEngageLandsOnThePublishedTrajectory`) drives the engine through the processor's
prime / prepare / setParameters sequence. Each lane runs from sample 0 on one seeded programme.
- **Currency.** A same-rate re-prepare inserted into the run's own script keeps a current result bit-exact
  and flushes anything else to exactly 0 dB (Tests 69 / 70). It primes a snapshot differing from the adopted
  one only in the Level Match switch, so only currency decides it. Case B (E) is the exception: it is read
  before the engage and after its fade-in, where neither the prime nor the in-flight-duck guard flushes.
- **Converged.** A flush is current from its first block, so KEPT alone proves nothing. The published value
  must also have moved ≤ 0.02 dB over the 0.5 s before the edit (0.002 dB measured).
- **The applied gain.** Test 66's least-squares fit of the run over an event-matched Level-Match-off twin.
- **On throughout.** The same script with Level Match on from sample 0 and no duck, read against its own
  twin.
- **Fresh.** A fresh engine at the destination.

Legs (Haas 50 %, Drive 8, Level Match off, the edit live at 5.5 s):
- **(1) The review's case.** Width 1 → 2, then the toggle 0.3 s later.
  - Premises: current and converged before the edit; the edit reached the engine (its block differs from
    the lane without it); NOT current after it, at the engage and right before the bottom; the bottom at
    event + 2.
  - Claims: the bottom block plays the value it publishes (−5.760 dB against a fresh −7.798); the
    published trajectory is the on-throughout lane's, bit for bit; the applied gain joins that lane's
    (0.110 → 0.000 dB over 0.6 s); FLUSHED right after the landing; KEPT 6 s later, within 0.010 dB of
    fresh; a 44.1 kHz re-prepare flushes.
- **(1') One block after the edit.**
- **(2) Other measurement inputs.** (2a) Drive 8 → 12, recovery included; (2b) Mix 1 → 0.5; (2c) Amount
  0.5 → 1.0; (2d) Haas Delay 12 → 30 ms. (2d) is not current yet 0.017 dB from fresh: currency is not
  accuracy.
- **(3) A forced engage.** Judged from the first full-level block: phi 0.006, and the published trajectory
  within the forced bottom's module restarts (0.005 dB).
- **(4) A positive stale value.** Anti-correlated programme, Drive 0, Width 0 → 2, 21 ms later: lands a
  +6.00 dB boost, +10.12 dB over fresh. This pins the decided behaviour. The surge is the Width-blind
  predict's, which Level Match on throughout plays too.
- **Controls.**
  - (C) current: lands, no excursion.
  - (D) Output Gain 0 → −6: never stale, lands.
  - (E) Case B in the engage's own snapshot: phi 0.798, FLUSHED after its fade-in. The bottom's report is
    the only one an ordinary duck's change gets; no suite covered it before.
  - (G) a flush's current, not-measured value: lands.

27 checks, ~2.6 s native. Engine variants rejected (worklog §P6):
- land only when current (the review's guard): 9 checks here, 6 in Test 66;
- land only when measured: 10;
- a landing that marks the result current: 8;
- no landing: 12;
- a landing blind to `measChangedAtBottom`: 1, (E);
- a capped start for a non-current boost: 1, (4);
- an ordinary duck's bottom that does not report its measurement change: 1, (E). No suite covered this
  before (E)'s verdict moved after the fade-in.

**A measured A/B gain restored at an upgraded duck's bottom survives a same-rate re-prepare in the fade-in
— Test 72 (2026-09-26; ADR-0007, Note of 2026-09-26, the duckMeasDirty lifecycle; the Devin review of PR
#156, "Valid A/B gain lost on re-prepare").**

*The contract.* `duckMeasDirty` records an ordinary duck's live measurement change that nothing has
reported yet. The duck's bottom reports it — `inputsChanged()`, the Case-A landing refused, an A/B restore
or injection re-armed (P1b) — and retires it there. Before the bottom, a re-prepare, a host reset and an
A/B record treat the change as in flight. After it, the result's currency, or a restore's provenance,
carries the change.

**Test 72** (`testAbRestoreSurvivesAReprepareInTheFadeIn`) runs Test 70's engine lanes on programme N at
48 kHz / 256. A verdict is the lane's own script with a same-rate prime / prepare / setParameters before
block k: keep is bit-identical, flush is exactly 0 dB. The applied gain is Test 66's fit against a
Level-Match-off, Output-Gain-0 twin.
- **The route.** Slot B (Drive 12) is left measured at 4 s (−7.5992, the fresh engine −7.5992). On A (Drive
  8), an ordinary duck opens: a band count with Multiband off, carrying Width 1 → 2. One block later
  `requestAbSwitch (A → B)` lands with B's snapshot.
- **Premises.**
  - The switch block plays 2.4e-5 of the level before, and is bit-identical to the duck alone through it:
    an upgrade.
  - The switch block publishes A's value; the bottom (event + 2) publishes B's record.
  - The blocks before the verdicts play 0.00 and 0.22 of a fresh B's energy: the fade-in.
- **(B) Before the bottom.** A re-prepare flushes the live result. The armed restore lands in the first
  block, and a re-prepare 3 blocks later keeps it. Both engines.
- **(C) (A) (D) The fade-in gaps + 1, + 3 and + 5.** + 1 is Devin's ~10 ms.
  - This tree: kept bit-exact, 0.014–0.023 dB off fresh, the next block's applied gain within 0.005 dB, and
    kept again 3 blocks later. After a quiet resume (−70 dBFS) the kept value is applied from the first
    block.
  - The pre-fix engine: flushed; the next block applies the floor (−6.01, 1.58 dB off), and the quiet
    resume −0.094 dB.
  - After the fade-in, kept on both engines. At 44.1 kHz, flushed on both.
- **(E)** The ordinary duck alone: flushed before its bottom and in its fade-in (Case B: not current), kept
  6 s later.
- **Controls.** The switch alone, and the upgraded duck carrying no measurement change: kept.
- **(F)** B's record NOT measured (its visit 0.5 s long): restored and flushed. Retiring the flag marks
  nothing current.
- **(H1)** A host reset in the fade-in, then a re-prepare: kept (−7.5831) / flushed on the pre-fix engine.
- **(H2)** B → A in the fade-in, 1 s on A, then back: B was recorded measured and is kept / flushed on the
  pre-fix engine.
- **(G) P1b on silence.** (G1) A Width change live only through the duck still re-arms at the upgraded
  bottom: the value holds, 0 dB. (G2) No measurement input changed: not re-armed, 1.30 dB of movement.

34 checks, ~0.6 s native. Against the pre-fix engine (`d910a1e`) 11 fail: the four fade-in legs' keep and
applied gain, the quiet resume, (H1) and (H2). Engine variants (worklog §Q3):
- the flag retired where the fade-in ends: the same 11;
- `prepare()`'s guard alone narrowed to the fade-out (Strategy B): 6, the second re-prepare of each
  fade-in leg, (H1) and (H2);
- retired at the upgrade: (G1), and Tests 66 and 67;
- retired before the bottom reads it: (G1), Tests 66 67 68 71, and State tests 130 132 135;
- retired at a forced bottom only, or all three readers narrowed to the fade-out: 0 (equivalent, recorded).

**An A/B slot left before its result is measured carries the measure's post-change evidence — Test 73
(2026-09-26; ADR-0007, A/B provenance, revision of 2026-09-26; worklog §R, O8(1) and O8(2)).**

*The contract.* While a result is not measured, `LoudnessMatch` sums the post-change measurements its
currency counts a second time, with the slow glide's weight whatever step the published value takes
(`LoudnessMatch::Evidence`): the share is 0.5 after 0.62 s of counted audio, and `sum / share` is their mean.
It is reset with the post-change share, kept by `softReset`, and reads empty while measured. An A/B record
left not measured carries it (none while a duck in flight carries a live measurement change). Restored at
the rate and for the measurement inputs it was taken at, evidence of share ≥ 0.5 publishes its mean,
measured (`restoreUnmeasured`); less is carried to the next visit with the value restored not current. A
record for another rate or other inputs drops it. Measured records and records without evidence restore
exactly as before.

**Test 73** (`testAbRecordCarriesThePostChangeEvidence`) drives the matcher directly, then Test 72's engine
lanes with Test 70's observation (digital silence from 8 blocks before a return through its bottom, so the
bottom publishes exactly what was restored) and verdict (a same-rate re-prepare 3 audible blocks after the
bottom: keep bit-exact, flush exactly 0 dB). Programme N, 48 kHz / 256; slot B is A (Haas, Drive 8) edited
to Drive 12 or 2 at 3 s, its result measured by then — asserted: left the block before the edit for A at Drive
12 and back, its record comes back bit for bit (the measured path; a record certified by its evidence comes back as
the mean) and a re-prepare keeps it; the same visit 1.5 s in, B not yet measured, publishes the mean, 0.27 dB from
the record; 2 s on A per visit.
- **(1) The matcher**, the wet 2× then 3× the dry (every block's post-change ratio is the target, −9.5424
  dB). The first counted block 0.277 s after the change; the share follows `1 − (1 − c)^n` to 6e-16 and
  reaches 0.5 after exactly 117 counted blocks (0.624 s), its mean exact, while the published value is
  1.9 dB away and not measured (confirmed live 2.74 s later); after a 12 dB change, whose counted blocks glide
  fast, the share still follows the slow step. That evidence restored publishes its mean,
  measured; the block before it (share 0.4971) restores the value not current with the evidence carried
  bit-exact, and the same audio then certifies it 0.496 s after the restore instead of 0.901 s. An empty
  evidence is `setDisplayedGainDb (v, false)` bit for bit for 3 s; a non-finite share or mean certifies
  nothing; `softReset` keeps the evidence, a change, a flush and an unmeasured restore clear it, and so does
  the floor's un-measure of a certified value.
- **(2) O8(1), one visit.** Left 0.3 s after the edit: the record restored exactly, flushed. Left 1.1 s
  after it (not measured: a re-prepare there flushes): the bottom publishes the evidence's mean and a
  re-prepare keeps it — Drive 8 → 12 −6.8001 (0.80 dB off fresh) → −7.6054 (0.016 off); 8 → 2 −3.9079 (1.76
  off) → −2.1897 (0.031 off) — and a return 1 s later publishes the same value. Left 6 s after it
  (measured): as before.
- **(3) O8(2), repeated visits.** Visits of 0.3 s: returns 1–3 restore the record exactly and flush, the
  4th restores the mean and keeps it (0.066 / 0.055 dB off fresh); visits of 0.6 s: from the 2nd return
  (0.033 / 0.008). The event-matched control, each return's Drive 0.01 dB away from the record's
  (alternately), flushes at the same return.
- **(4) What drops the evidence.** A duck in flight carrying Width 1 → 2 when B is left (the Width-2 level
  is 2.17 dB from the Width-1 one): the record exactly, flushed — the same duck without Width keeps the
  mean. A return into Width 2: flushed. A return the prime takes: at 48 kHz the first block publishes the
  mean, kept; at 44.1 kHz the record, flushed. A forget: 0 dB restored, flushed.

56 checks, ~1 s native. It drives an API the revision adds, so it has no run at `3a779f5`; the variant that records
no evidence (the head-equivalent composite) fails 17 of its checks. The variants rejected are listed in the test's
header and worklog §R6.

**A non-finite Velvet Density is compared as the density the Velvet plays — Test 74 (2026-09-26; ADR-0007,
Note of 2026-09-26, the non-finite Velvet Density; worklog §S; Devin review "Identical Velvet slots lose matched
levels").**

*The contract.* `VelvetNoise::setDensity` ignores a non-finite density (ADR-0009): the Velvet keeps playing the
one it holds. Every Level-Match comparison therefore reads the Density a state PLAYS — its own when finite, else
the one the Velvet holds (`withPlayedVelvetDensity`; `measurementChangeFrom` for the seven consumers that compare
the heard state with a new snapshot; the A/B record stores the Density its slot played). NaN of any payload or
sign, and ±Inf at the engine API, are that held density; a finite Density is compared with it to the usual 1e-5.
Every other input keeps "NaN reads as a change".

**Test 74** (`testANonFiniteVelvetDensityIsTheHeldDensity`) runs every lane beside its TWIN — the same script
with each non-finite Density replaced by the density the Velvet held then — and compares their published values
and output bit for bit, every block; the verdict is a same-rate re-prepare, KEEP bit-identical or FLUSH exactly
0 dB. Programme N (seed 6901), 48 kHz / 256; Velvet, Amount 0.8, Width 1, Drive 8, Level Match on; the Density
0.3 from the first block.
- **(0) Premise, Level Match off:** NaN, NaN 0x7fc00123, −NaN, +Inf and −Inf from block 5 play bit-identically
  to 0.3; 0.7 does not.
- **(1) The matrix:** the row's first Density at block 5, its second at block 20 (a live edit), a re-prepare at
  22. The three same-bit rows (NaN → the same NaN, +Inf → +Inf, −Inf → −Inf) make no edit at block 20 — the
  bitwise gate returns first — so they test block 5's edit and the prime. KEEP for NaN → NaN, → another payload,
  → −NaN; ±Inf pairs (engine API); 0.3 → NaN; NaN → 0.3 (the held density); NaN → 0.300002 and 0.3 → 0.300002
  (inside 1e-5); Output Gain under NaN. FLUSH for NaN → 0.30002 and 0.3 → 0.30002 (outside 1e-5), NaN → 0.7,
  +Inf → 0.7, 0.3 → 0.7, and Drive 8 → 9 under NaN. Every lane twin-identical.
- **(2) The duck consumers under NaN** (Bands 4 → 3, Multiband off): re-prepared in the fade-out, after the
  bottom, and after a host reset in the fade-out — KEEP; the same duck carrying Drive 8 → 9 — FLUSH.
- **(3) The A/B record**, B left 3.5 s in (measured from 2.56 s), 2 s on A, a re-prepare 3 audible blocks after
  the bottom: identical NaN slots, B back as another payload or as −NaN, B +Inf with A −Inf — KEEP; A at Drive
  4 and B at 8, both NaN, a quiet bottom — B's record −8.3353 back bit for bit, KEEP; A plays 0.7 for 0.5 s of
  the visit, then NaN — FLUSH; S5 (B Drive 8 → 12, left 1.1 s later) — the evidence's mean −10.5988 against the
  record −9.5818, KEEP; the identical route at 44.1 kHz — FLUSH.
- **(4) O4g under NaN:** Level Match turned on at 3.5 s — twin-identical.
- **(5) The held density is the Velvet's target, not its glide.** (5a) 0.3 → 0.7 at block 5: the float glide
  stalls at 0.69998014, 2e-5 short of 0.7 and so further than 1e-5; after it is re-measured, NaN and then 0.7
  again are no change — KEEP. (5b) B (NaN) left for A at Haas, under which the glide does not run: the host
  writes 0.7 on A, then NaN, and B's record comes back bit for bit but not current — FLUSH, for B's NaN now
  plays 0.7. The control, the same visit without the write, is KEPT. Twin-identical.

34 checks, ~0.5 s native. Against `b82a294` 25 fail: ten of (1)'s eleven KEEPs and its +Inf → 0.7 FLUSH (KEPT
there: `|Inf − 0.7| ≤ 1e-5 · Inf`), (2)'s three KEEPs, all eight of (3), (4), (5a) and (5b)'s control. The
mutants are in worklog §S8.

**A forced bulk swap adopts the complete destination or nothing — every interleaving of the handshake — Test 75
(2026-09-27; ADR-0057, Accepted; `KNOWN_ISSUES.md` KI-032, fixed; worklog §V).**

*The rule.* A bulk swap (an A/B switch, undo, redo, a preset load) raises its request carrying a sequence, writes
the new sound one parameter at a time, and publishes its completion with release after the last write. The engine
takes the request word with acquire before and after reading each snapshot (`setParametersFrom`), adopts nothing
while it awaits the newest sequence, and starts the forced duck only on a snapshot read between two takes after the
completion.

**Test 75** (`testABulkSwapIsAdoptedOnlyWhenComplete`) drives the engine API on one thread against a MODEL of the
message thread whose "live" snapshot moves from a source S toward the destination one field per write (a discrete
field among them). Each case assigns every event of the swap — the request, each write, the completion — a slot
relative to the audio thread's blocks: before a block's first take, between that take and the read, between the
read and the second take (the reader runs them — the engine calls it between its takes), or after the last block.
EVERY non-decreasing assignment runs, so each sequentially consistent placement of the swap's events between one
block's three steps is covered exactly (that a weak-memory execution adopts only a complete state too is ADR-0057's
Claims 1–4, not this test). After every block and host reset the adopted snapshot must equal one of
the complete states bit for bit; after the tail it must be the final destination with nothing pending, and a swap
whose completion was published must start by the end of the next block.
- **(1) One swap**, 4 writes, two blocks: 924 interleavings × 5 ways — both blocks `setParametersFrom` (no reset, a
  host reset after the first block, or after the second), or one block handing in a snapshot it read earlier
  (`setParameters`, one take) — 4,620 cases; the swap alternately an A/B switch and a bare forced duck.
- **(2) Two swaps back to back**, 2 writes each: 3,003 interleavings — a completion and the next request in one
  word, a completion of an already superseded swap, a newer request inside a read.
- **(3) The activation** (`prepareFrom`), the prime's read inside the writes: 84 interleavings, without and with a
  host reset right after (JUCE's AU order) — 168.
- **(4) Sequences:** 40 swaps wrap the 4-bit sequence twice; a completion of another sequence is ignored and the
  matching one starts the swap; a forget while a swap is awaited drops its A/B switch, not the swap; a sequence-0
  (engine-API) request starts at once and lands, as before.

Families (1), (2) and (4) run with the allocation guard armed around every engine call, the message-thread ones
included (Test 38's pattern); a failure is recorded with the guard paused, so the count is the engine's. 7,791
cases, 0 with a state no swap completed, 0 allocations; ~0.1 s native. It drives API this change adds, so it has
no run on the pre-fix head; the negative controls (worklog §V) are: the sequence ignored — (4)'s sequence check; the
snapshot read before the first take — (1) 141 and (3) 12 cases; no second take — (1) 564, (2) 490, (3) 24; trust
after a first take that left a swap awaited — 3,704 cases across (1)–(3) and two of (4)'s checks; the one-take path
ignoring an awaited swap — (1) 391; the activation re-using the prime's snapshot — (3) 15. The release / acquire
ordering itself is not observable on one thread: State test 139 (F2) is its ThreadSanitizer witness.

Before PR #155, the newest DSP test was the **Oversampling → Off handoff guard**
(`testOversamplingOffHandoffKeepsProcessing`, Test 54, ADR-0035 points 8–9, 0.9.7). It pins that
switching Oversampling from 2×, 4× or 8× **to Off** does not take the processing with it.

**Why it exists, and why Tests 52 and 53 could not have caught it.** The path crossfade `osBlend`
is a mechanism for a LIVE flip of `osActiveFor` — a Drive move or an Algorithm change, which is
exactly what Test 53 covers. A **factor** change is not that: it ducks, and it moves the reported
latency, so the two paths are not sample-aligned and must not be mixed at all. The blend was
nevertheless left in flight across that duck bottom, and in the `→ Off` direction the path it was
still weighting did not exist — `currentOversampler()` is null for Off, so the wrapped buffer was
never computed and the mix ran toward an `osPathScratch` holding the raw input. For the 12 ms of
the ramp the Drive stage and the modulation algorithms were simply absent, at full level into the
wideners' delay lines. Test 52 never leaves a factor selected across a switch and Test 53 never
changes the factor, so neither gesture reaches this bottom.

**The control is a factor→factor switch** (2× → 4×), not an Oversampling-Off run: it opens the
identical duck, moves the reported latency the same way and performs the same oversampler, chorus
and stand-in-ring resets, and differs in exactly one respect — the wrap runs on both sides of it,
so the crossfade has nothing to hand over. Every threshold is therefore calibrated against a
measurement rather than a constant, and the control's own dip (the chorus is reset at every duck
bottom by design) is not mistaken for a defect.

**The observable is the drive's third harmonic**, H3/H1 by Hann-windowed Goertzel on a 1 kHz mono
probe — a ratio of two bins, so the duck's fade, which is a large time-varying gain sitting on top
of everything in this window, cancels out of it. A waveform-difference or a bare level metric is
dominated by that envelope exactly where the defect lives. The drive stage and the mod algorithms
share the single wrapped buffer and stand or fall together, which is why one probe answers for
both; the second scenario is Chorus **with** drive, so the mod path really is engaged. Modulation
cannot be read directly during the handoff — the chorus is reset at the duck bottom in every run,
so its side energy is 0.000 there on the control as well as on the legs.

**32 checks; 12 fail against the pre-change engine and 0 after.** Measured at the duck bottom:
H3/H1 0.103 before against 0.289 after and a 0.288 control, recovering over exactly the 12 ms of
the blend; output level 0.014 before against 0.022 after and 0.022 on the control. A companion
probe, `AnamorphTests --os-off-probe`, prints the H3/H1 and RMS traces for all seven switch
directions — out of the wrap, into it, and between two factors — and asserts nothing.

Before it, the **oversampling path-swap guard**
(`testDriveCrossingIsSeamlessWithOversampling`, Test 53, ADR-0035, 0.9.7). It pins that crossing the
Drive threshold with a factor selected is **indistinguishable from crossing it with Oversampling
Off** — 24 combinations of {2×, 4×, 8×} × {Haas, Velvet} × {0 → 6 dB, 6 → 0 dB} × {instantaneous
step, 300 ms knob sweep}, each against its own Oversampling-Off control.

**Why it exists, and why Test 52 could not have caught it.** Engaging or disengaging the wrap swaps
the nonlinear region between two paths, and the click-free duck that used to cover the swap **cannot
cover it**: the duck's gain is applied at the output stage, downstream of Haas (12–35 ms) and Velvet
(~21 ms). The discontinuity entered their delay lines at full level and re-emerged one widener-delay
later, with the ~28 ms fade-in over. Test 52 leg E measures the same gesture and passes throughout,
because it reads BLOCK RMS and a few-sample discontinuity 19–28 ms downstream does not move a block's
RMS. **Nothing in the suite inspected this transition at sample resolution**, which is why the defect
survived the round that fixed the latency. Measured on the pre-change engine as a multiple of the
settled sample-to-sample step, arriving at duck bottom + the widener's own delay: Haas 2.62× (0 → 6)
and 1.16× (6 → 0), Velvet 5.77× and 2.42×, against Oversampling-Off controls of 2.00 / 0.96 / 1.89 /
1.00 — and the arrival offset does not move with the factor, which is what identifies the widener's
delay line rather than the latency as the carrier.

**The control is Oversampling Off**, for the same reason Test 52 leg E's is: the same knob move with
no factor selected engages no path swap, so whatever it measures is the Drive change itself, and
requiring the oversampled runs to match it asks the only question worth asking — can you tell from
the signal that the wrap was switched? **Both gestures**, because they fail differently: the
instantaneous step is what automation and preset recall deliver, the sweep is what a knob delivers
and is what was reported, and the step additionally caught a second defect the sweep does not — the
drive envelope advanced `factor` times faster inside the wrap, so the two paths diverged mid-crossfade
by 2.0× / 4.0× / 7.3× at 2×/4×/8×, scaling with the factor.

**56 checks; 26 fail against the pre-change engine and 0 after.** A companion probe,
`AnamorphTests --forced-swap-probe`, prints what an A/B swap, preset recall or undo actually does to
the level, the stereo image and the sample continuity for seven swap classes; it asserts nothing and
is the record behind the seamlessness investigation.

Before it, the **oversampling latency-stability guard**
(`testOversamplingLatencyIsFactorOnly`, Test 52, ADR-0034, 0.9.7). It pins that the latency reported
to the host is a function of the **Oversampling factor alone** — the fix for a reported host-graph
restart on an ordinary Drive or Algorithm move — and it is built so that the two wrong fixes fail it.

**Four legs, each rejecting a different wrong answer, plus a fifth that catches a click the change
also removes.** *Leg A* walks the whole
{factor}×{algorithm}×{drive} grid (80 combinations) and requires every cell of a factor to predict
that factor's number; its non-vacuity check requires the factors not all to report the same number
(they do not: 4, 6, 6 at 2×, 4×, 8×). *Leg A2* is the reported gesture — a live Drive sweep from 6 dB
to 0 across the engagement threshold, 400 blocks with the duck running inside it — and requires the
reported number never to move, which is a stronger statement than leg A's endpoints. *Leg B* is the
state the suite had never covered at all: a factor **selected with the wrap skipped**, where the
delay comes from the stand-in ring; it measures the impulse through the bypass path and requires the
peak at exactly the reported sample, so a build that reported a latency the chain did not have would
fail. *Leg C* keeps the CPU saving honest: twin instances on identical noise, one with oversampling
Off and one with the factor selected at Drive 0, and the second must be the first **delayed by
exactly `lat`, bit for bit**. A build that made the number constant by simply running the
oversampler all the time passes A, A2 and B and fails C — measured on exactly that counterfactual at
**1.31–1.57 absolute** on a ±1 stream, because a half-band IIR round trip is not an integer shift.

*Leg D* is the fifth, and it was found by auditing the change rather than by the report: in true
bypass the output is the raw input read from a ring at `-lat`, and the Bypass crossfade is applied
AFTER the switch duck's gain — so while fully bypassed the duck attenuates nothing and a `lat` that
moved on the Drive threshold jumped the read position by 4–6 samples at full level. It sweeps the
threshold crossing while bypassed and requires the worst sample-to-sample step not to exceed a smooth
signal's own bound. **Its start phase is swept over 16 offsets, and that is load-bearing**: the jump
steps the output by |x(t) − x(t+lat)|, which is near zero at a peak of the sine and maximal at a zero
crossing, so a single fixed phase measures whatever the block arithmetic lines up. The first draft
ran at one phase and **passed against the defective engine**; the same code at a different block size
measured 0.068 / 0.094. Swept, the pre-change engine measures **0.07162** (2×) and **0.09988** (4×,
8×) against a 0.01440 bound, and the post-change engine measures exactly the bound.

*Leg E* is the one that keeps the whole test honest about what was actually reported. Holding the
NUMBER still is only half of it: the crossing is still a discrete path change, so it still opens the
click-free duck, and an ordinary duck fades to **silence** — an interruption on an ordinary knob
move, invisible to every other leg here. Measured with the latency fix in place and the dry-fill
branch absent: **−52.6 / −53.3 / −53.3 dB** at 2×/4×/8× with **6.7 ms** more than 20 dB down. The leg
uses **Oversampling Off as its control** rather than a fixed dB threshold, because the same knob move
with no factor selected opens no duck at all and its shallow dip (the drive blend easing out) is the
floor any correct build must match; asserting a number would have to guess how much of the dip
belongs to the blend.

**26 checks; 12 fail against the pre-change engine and 0 after.** Note which: six are in legs A and
A2, three in leg D, three in leg E. Legs B and C pass on the pre-change build too — trivially,
because there the skipped state reports 0 and delays by 0 — so they are there to catch a bad *fix*,
not the original defect, and the test says so rather than implying twenty-six discriminating checks.
Leg C asserts BIT-exactness and its comment records why that is legitimate in its configuration and
must not be copied to one that engages a widener: `HaasProcessor` is not shift-invariant (its
fractional read coefficient depends on the absolute write index), a pre-existing property unrelated
to this change. The companion probe `AnamorphTests --os-latency-probe` prints the full matrix; on the
pre-change build its `predict` column read 0 → 4 (2×) and 0 → 6 (4×, 8×) for a Drive move of
0.005 dB → 6 dB.

Before it, the **extreme-finite balance guard**
(`testCorrelationBalanceExtremeFiniteInput`, Test 51, ER-DSP-11, round 23). It is the sibling of
Test 50 and is deliberately kept independent of it: that one owns the phase meter's `ll * rr`
**product**, this one the balance's `ll + rr` **sum**, and fixing the product did nothing for the
sum. Both accumulators stay finite, the numerator `rr - ll` cannot overflow either (it lies in
`[-ll, rr]` for non-negative operands), but the float sum leaves float past `FLT_MAX` and
`finite / +Inf` is a well-formed **0** — so a badly lopsided pair published **perfectly centred**.

**Built around the overflow edge, not around large values.** `1.8e19 / 0.2e19` is *more* lopsided
than `1.8e19 / 1.0e19` and read correctly in both builds, because its energies sum to 3.277e38 and
stay under `FLT_MAX`; the test asserts that case unchanged, which is what proves level is not the
variable. The defect legs assert the **value**, both directions — `-0.5285` and `+0.5285` against
the double reference — because `-0.0` is finite, is symmetric with `+0.0`, and is the exact wrong
answer, so neither "is it finite" nor "is it symmetric" would have caught it. **12 checks**: three
normal-range controls at three distinct values (balanced reads centred, L-louder and R-louder read
their true figures — so "always 0", "always non-zero" and "always one-sided" each fail one), a
premise leg (a perfectly correlated extreme pair must still read +1, proving `sanitize` never fired
and the accumulators are healthy), the two extreme unequal legs, an exact sign-flip symmetry check,
the balanced-extreme leg that must stay centred, the non-overflowing lopsided discriminator, an
**ER-DSP-10-intact** leg, and the Test 45 poison contract. **2 of the 12 fail against the pre-fix
build, 0 after.** Normal-range behaviour is additionally verified bit-for-bit outside the suite:
pre- and post-fix compared over 19,671,802 randomised finite-sum energy pairs spanning 1e-40 to
1e38, **zero differing bit patterns**; and scale invariance was swept across the edge itself — at a
fixed 3:1 energy ratio the true balance is −0.5 throughout, and the pre-fix build holds −0.5 up to
`s = 8.5e37` then drops to −0.0 the moment the sum stops being finite, while the fixed build holds
−0.5 across the whole sweep.

The DSP test before that is the **extreme-finite phase-meter guard**
(`testCorrelationMeterExtremeFiniteInput`, Test 50, ER-DSP-10, round 21). **It is not Test 45's
class and the two must not be merged.** There a NON-finite sample poisons an accumulator and
`publish()`'s `sanitize()` is the cure; here every value that guard can see is FINITE — the samples,
the three per-sample products and all six accumulators — so it never fires, and the overflow happens
*after* it, inside `correlation()`, where `ll * rr` is a float multiply. The test asserts that
premise rather than assuming it: `getEnergy()` (which IS `llFast + rrFast`) must read finite and
`> 1e19`, so a flushed accumulator would fail the leg that establishes the setup.

**It is built around the threshold, not around "big numbers", and that is what makes it a proof of
the mechanism.** √FLT_MAX ≈ 1.844e19, so the product overflows once `|l| > 4.295e9`. The test drives
correlated mono at **4.0e9** and at **5.0e9** — one binade apart, differing in exactly one respect —
and requires +1 from both. The pre-fix build prints `4.0e9 -> fast 1.0000 | 5.0e9 -> fast 0.0000`.
Beyond that: extreme anti-phase must read −1 rather than the −0.0 the overflow produced (−0.0 is
finite, which is why "assert the result is finite" would have been no test at all); a **scale
invariance** leg requires 0.5 and 1.0e10 to agree to 1e-6, which is the contract the overflow
actually violated; and an unequal-but-correlated extreme pair must still read +1 with a truthful L/R
balance. **Three normal-range controls** refuse the degenerate fix — ordinary correlated reads +1,
ordinary anti-phase reads −1, and a decorrelated input (alternating L-only/R-only frames) reads ~0,
which "always return +1" cannot pass — and a final leg re-asserts the Test 45 poison contract, so
the new branch cannot have rescued a genuinely non-finite sample instead of healing it.
**13 checks; 6 of them fail against the pre-fix build, 0 after.** The normal range is additionally
verified bit-for-bit outside the suite: the pre- and post-fix expressions were compared over
19,995,466 randomised finite-product triples spanning `ll`/`rr` from 1e-40 to 1e19 with **zero
differing bit patterns**.

The DSP test before that is the **restored-session settling guard**
(`testRestoredModulesDoNotGlideIn`, Test 49, ER-DSP-09, round 20). It pins the contract that
`AnamorphEngine::prepare` now states: a restored non-default session must OPEN in its own sound, not
glide into it over the first 10-100 ms. Each subject is compared against a REFERENCE of the same
module settled on the same targets, so the assertion is "these two are the same signal" rather than
a level threshold — the subject is exact (a snap assigns the target), and the whole residual belongs
to the reference, whose settled-by-silence legs approach their targets asymptotically at ~1e-8 after
200 blocks. The 1e-5 bound therefore sits four orders above the reference's own noise and four
orders below the defect, which moves the first block by ~0.2 of full scale. **Eleven checks**: a leg
per module (Haas, Velvet, Mono Maker, Chorus), each with a non-vacuity check that the module really
acts on the input so an "identical" verdict cannot be identical silence; an ENGINE leg; and a
live-smoothing control.

**The engine leg is the one that discriminates, and it exists because the first version of this test
did not.** The four module legs call `snapToTargets()` themselves, so they pass whether or not
`AnamorphEngine::prepare` calls it — verified by deleting the engine's four calls and watching the
test stay green. The engine leg drives the real `prepare` → `setParameters` → `process` path and
fails without them. It uses the **Mono Maker** deliberately: it is the one affected module with no
delay line, so a fresh instance's empty history cannot be mistaken for the glide the test is about
(and it is an ADVANCED-mode control, so the leg enables advanced mode or `toEngine` never maps it).
The **live-smoothing control** is the counterpart requirement from the same round: a parameter moved
AFTER prepare must still glide, so it asserts the first block after the move is *audibly different*
from the settled result — a fix that simply disabled smoothing fails it.

The suite
additionally carries **one state-restoration robustness guard**,
`testAbActiveClampOnCorruptState` — it drives a corrupted `<AB active="…">` blob through the same
read+clamp the processor uses (`anamorph::clampAbSlotIndex`, `src/AbSlotIndex.h`) and asserts an
out-of-range A/B index can never index `abSlot[]`/`abUndo[]` out of bounds, while valid 0/1 are
preserved. Evidence [Verified]: tests/dsp_tests.cpp (`main` registers all tests).

### State-compatibility self-tests (0.8.13 harness)

`tests/state_tests.cpp` additionally carries a **ThreadSanitizer probe that the suite never
runs**: `AnamorphStateTests --state-thread-probe` drives host `setState`/`getState` calls from a
second thread against the editor tick's reads on the main thread — the interaction RISK-007
describes. It is gated behind that flag precisely because, if the risk is real, running it IS
undefined behaviour; it exists to be run under TSan, where the question has a mechanical answer.
Round 2 ran it and it reported four data races (`docs/FUTURE_RISKS.md` RISK-007).

A second opt-in instrument sits beside it: `AnamorphStateTests --latency-restore-probe`. It
**measures and prints** — it asserts nothing and returns 0 either way — because what it examines is
the reported latency, an `ARCHITECTURE_REVIEW_GATE.md` hard-stop category, so a probe that encoded
an expectation would be legislating one. It answers whether a restore that moves Drive or Algorithm
through the absent-PARAM path leaves the host holding a stale latency. Round 2's answer: no.
Step 0 shows a bare `setValue()` does not re-report (4 samples before and after), and step 0b shows
why that does not matter — `apvts.replaceState()` on its own takes Drive to its default and the
latency 4 → 0, because `updateParameterConnectionsToChildTrees` appends an empty `PARAM` node for
every adapter the new tree lacks, and that append reaches `setValueNotifyingHost` through the
APVTS's own `valueTreeChildAdded`. Keep the probe with the finding it refuted (ER-STATE-07, and
with it round 1's ER-STATE-01): a later JUCE bump can change that internal, and this is what would
catch it.

`AnamorphStateTests --legacy-ab-probe` is the third opt-in instrument, and the one whose printed
numbers are the evidence behind State test 26. It seeds a "previous project" with distinguishable A
and B sounds, restores a session that carries no A/B data into the SAME instance, then switches
slots and prints what comes back — measuring the contamination rather than asserting the contract,
so a later reader can see the sizes. Pre-fix it printed `slot B carries the PREVIOUS project's
sound: YES` (raw width 0.10 against a restored 0.75) and, with the previous project left active on
B, `first switch after the restore reads A: 0.90 -> CONFIRMED stale`. Kept beside the test for the
same reason as the two above: the test asserts the rule, the probe shows the magnitude.

`AnamorphStateTests --legacy-match-probe` is the fourth, and like `--latency-restore-probe` it
**measures and prints without asserting** — because what it examines was REFUTED on impact, so a
probe that encoded an expectation would be pinning a non-defect. It asks whether the per-slot
Level-Match gains (then `abMatchGain[]`, never reset on any restore path and never serialized; reset by
every restore since round 16, and since 2026-09-25 the engine's per-slot record, which a restore forgets —
ADR-0007, Amendment of 2026-09-25, A/B provenance) reach the
output after a restore that carries no A/B data. Round 9's answer: the stale figure IS injected
(engine match −7.10 → −2.18 dB on the block it lands, tracking the previous project's B), but the
output level does not move — matched same-instance counterfactual, fresh-instance control and a
worst-case switch with no settle are all indistinguishable. The injection lands at the silent bottom
of the switch duck and is superseded by the live loudness measurement before the fade-in completes.
Keep the probe with the finding it refuted: it is what a later round re-measures instead of
re-deriving.

State test 25, the cross-version field capture, **checks its fixture's integrity first, and nothing
else when that fails.** Both capture files are pinned by an FNV-1a-64 content hash: they are what the
rebuilt 0.9.5 binary wrote, the manifest's label in that binary's spelling included (ADR-0059). A file whose
hash does not match is no longer that binary's output, so the test reports the hash failure, prints
`FIXTURE INTEGRITY FAILED: ... restore the file from git`, and parses, restores and compares nothing
from it. Until 2026-09-29 an edited manifest also failed "the active slot's sound reproduces from the
0.9.5 capture", which points at the build (a review finding). The test then checks that gate itself,
on in-memory copies of the bytes. The checks go through a sink of the test's own (`FieldCaptureSink`):
by default into the suite's `check`, `checkNear` and stdout, and for the gate legs into a
`CapturedChecks`, recorded instead of counted or printed. The suite's shared helpers are deliberately
untouched: a first spelling made `check` itself capture-aware, which changed how clang inlines six other
processor-holding tests into `main`, and under ASan (every inlined local in a slot of its own) `main`'s
frame then overflowed the 8 MB stack (CI `sanitizers` on `a8230c0`):
- (a) intact: 19 checks, the two hashes and the 17 that depend on the capture, and none fails (the
  count is pinned, so a check that stops running fails the leg);
- (b) slot A's width edited in the manifest, and (c) a stored width edited in the blob: that file's
  hash fails, alone, with the integrity note, and nothing else runs;
- (d) the label rewritten to the bare spelling, with the manifest's pinned hash re-pinned to the edit:
  the label check fails, alone, and every dependent check still runs.

The legs start from the capture as committed, so they run only when it passed intact: on a hash
mismatch the test ends at the integrity note, and on any other failure a `gate legs not run` line says
so. Controls, each through the whole suite on an edited copy of the
fixtures: a manifest with a slot value edited (outside or inside the 1e-5 tolerance), its label
rewritten, or its CRLF converted to LF, or a blob byte edited, fails 1 check, the hash, with the
integrity note; the label rewritten with its hash re-pinned fails 1, the label. The gate's mutants
each fail it: the early return removed (gate legs b and c, 2 failures), the integrity condition
`&&` for `||` (2), the label check made to pass always (d, 1), the label compared without its prefix
(d, 1), a return before the slot-B checks (a, 1), and the sink ignoring the capture (7).

State test 27's first leg is **deterministic** since round 12, and it says exactly what it proves.
It uses a barrier the product itself provides: `AudioProcessor::setLatencySamples()` notifies its
`AudioProcessorListener`s synchronously, from inside the call, whenever the reported value changes
(pinned JUCE 9.0.4, `juce_AudioProcessor.cpp:415-436` — that file is byte-identical across the
9.0.1 → 9.0.4 bumps, ADR-0054, ADR-0060, ADR-0061), and the listener lock is released before
each callback — so a test listener can hold a delivery open while a real off-message thread makes
a second request *inside* it, with no test hook in production code and no timing race. A build that
clears the request flag AFTER delivering fails it (measured in round 12: `next tick -> 4, expected
0`); the pre-round-11 double-clear window — two adjacent atomics on one thread with no call
between them — is **not reachable** by any external mechanism, so that fix rests on inspection and
the leg's comment says so. The two waits are bounded polls for the processor's own 20 Hz timer
(deadline 40 periods), not sleeps standing in for synchronisation: the outcome is fixed the moment
the request is or is not in the flag. Two harness lessons from its earlier versions are kept in the
comment — comparing 0 with 0 (latency only moves with Drive when oversampling is on), and a tight
`callPendingTimersSynchronously()` loop, which fires nothing against a 20 Hz timer.

`AnamorphStateTests --legacy-settings-probe` is the fifth opt-in instrument and the evidence behind
State test 28: it feeds malformed host-hidden Settings ("nan", "inf", "1e39", "abc", "7", …) through
the real 0.2 restore and prints what `migrateFromLegacyApvts` put in the tree, what the clamped
consumers saw, and what a re-save then wrote. Pre-fix on x86-64 every non-finite value became
−2147483647 (an impossible ComboBox id, persisted on save), "2147483647" wrapped to INT_MIN, and
scopePersist passed NaN/±inf/out-of-range straight through. Round 13 extended State test 28 to the
repository's real frozen pre-0.8.4 fixture (`legacy_pre_0_8_4_view_params.xml`), mutated in place — only
the six Settings values replaced, the surrounding session (width, mix, `My Vocal`, both slots) asserted
intact on every restore — so the guard runs on the genuine legacy file and not only a synthetic shape. The DSP suite gained a sibling,
`AnamorphTests --match-inject-probe`, the engine-only half of the ER-STATE-13 question, written so
it cross-builds with nothing but AnamorphDSP and runs under `qemu-aarch64-static`.

`AnamorphStateTests --partial-settings-probe` is the sixth opt-in instrument and the evidence
behind State test 29. It asks whether a MODERN session that omits one host-hidden Setting leaves the
previous project's value in force on a reused instance, and it deliberately reports the modern and
legacy paths side by side — because the review that raised the finding located it in
`migrateFromLegacyApvts`, and the measurement put it the other way round: **6 of 6 fields inherited
on the modern path, 0 of 6 on the legacy one**. Keep the two columns; they are what stops the two
paths being confused again.

**EVERY ONE OF THE SIX BLOCKING PROBES NOW REFUSES TO REPORT A ZERO IT CANNOT SUPPORT (2026-09-21).**
`--band-move-adopt-probe` and `--solo-alias-probe` have aborted on a dead control since they were
written. The other four did not: `--add-target-probe`, `--add-edge-probe` and `--band-move-probe`
each ran a control with the lane silent and **printed** the result without testing it, and
`--split-snapshot-probe` had no control at all. A probe whose instrument stops reaching its window —
a moved affordance, a changed cursor, a drag that no longer crosses the 4 px gate — then printed
`TOTAL …: 0` and passed the gate having measured nothing, which is the failure mode this repository
has recorded twice. Each of the four now ABORTS with a named reason:

| probe | what the control proves | how it fails |
|---|---|---|
| `--split-snapshot-probe` | with the lane silent the drag MOVES split 0, and the detector does NOT fire on an ordinary drag | `[!! the drag wrote nothing]` / `[!! the detector fired with no lane]` |
| `--add-target-probe` | with the lane silent the click adds a split near 15 kHz | `[!! the control added nothing]` |
| `--add-edge-probe` | the same | `[!! the control added nothing]` |
| `--band-move-probe` | with the lane silent the drag MOVES a band, and does NOT write the out-of-range parameter | `[!! the control moved no band]` / `[!! control wrote freqP[2]]` |

Demonstrated in both directions in round 53: all four exit 0 on the shipped tree, and all four exit 1
with the abort message when their own targeting is perturbed so the instrument cannot reach.

**`tests/xml_boundary_differential.cpp` (ADR-0056) is the newest gate in the `linux` job**, and it is
the only one that asserts a *contract between two components* rather than a behaviour of one:
`textIsAdmissible(t, 8, parserSafetyOnly) == true` must imply `juce::parseXML(t)` RETURNS — a
document or a null, either is a pass; what is forbidden is not returning. It exists because round 52
shipped a hand-written model of the parser that was right about a comment, a CDATA section and a
processing instruction and wrong about an opening tag with an unterminated quote, and nothing in the
tree compared the two. With JUCE 9.0.5 (ADR-0071), five contained-outcome canaries prove
accepted return, parser rejection, signal, timeout and setup-error classification; setup errors
fail the gate. A well-formed depth-9 document must parse in JUCE but be refused by the unchanged
product depth-8 boundary. The five historical deep controls must be rejected by the hardened
parser and the product boundary. The pre-9.0.5 comparison branch retains its measured crash-depth
search. All 18 named shapes, seven writer-shaped documents and 1 500 generated cases remain;
legitimate documents must be admitted, and the sweep must exercise early-exit branches. The
controlled timeout adds one second. **Linux-only by construction**
(`fork` + `pthread_attr_setstacksize`) and deliberately not folded into `AnamorphStateTests`, whose
run must not contain a case that can take the process down with it; State test 116 leg E2 carries the
same shapes as ordinary assertions on the boundary's VERDICT, which every platform runs.

`AnamorphStateTests --split-snapshot-probe` (ADR-0047) is the one probe in this list that MEASURES A
DEFECT RATE rather than handing the verdict to a sanitizer, because the thing it drives is not a data
race — every read and write involved is on a `std::atomic<float>` — but a **logical** one: the drag's
plan basis and its ownership stamp came from two separate reads of the same parameter, so an
automation write landing between them was proved absent and then written over. An automation thread
alternates `mbFreqMid` between two values while the message thread presses, drags split 0 six pixels
and releases; a message-thread write to `mbFreqMid` while that lane is armed is the laundering, and
nothing else in the program produces one. **Thread identity is the discriminator, not the value** — a
laundered split is written back to the lane's PREVIOUS value, which the lane itself wrote a moment
earlier, so comparing values cannot tell the two apart.

| | spin 0 | spin 40 | spin 120 | spin 400 | total |
|---|---|---|---|---|---|
| before ADR-0047 | 18 | 17 | 6 | 51 | **92 / 1200 (7.7 %)** |
| after | 0 | 0 | 0 | 0 | **0 / 1200** |

Repeated twice more on the same box after unrelated edits to the probe's spin loop: **84** and **72** of 1200. The rate varies with scheduling; what does not vary is that it is never zero before the change and always zero after it.

Two things about this probe are worth keeping in mind. **The writer had to be continuous.** The first
version fired one write per drag on a spin lattice and reached the window about once in 4000 drags —
enough to prove the class existed, useless as a detector — because a lane can only be straddled at a
TRANSITION, and a one-shot lane has one. **And the strong proof is not in the probe.** Inserting
`std::this_thread::sleep_for (std::chrono::microseconds (200))` between the two reads in
`captureDragOrigins` and timing one write into it gives 200/200 laundered before the fix and 0/200
after — the fix removes the second read, so there is nothing left to widen. That diagnostic edits
production code for one build and is therefore NOT shipped; the recipe is here so anyone can redo it
in one line.

**It is the one gate in the workflow that measures a race instead of asking a sanitizer, and it
ASSERTS.** `--split-snapshot-probe` exits non-zero when anything launders, because after ADR-0047 the
expected count is not "low" but zero — the pair is one reading by construction. The `linux` job runs
it at 300 drags per spin after the self-tests ("The split snapshot is still one reading (ADR-0047)"),
and the exit code was self-tested in both directions: 1 on the pre-fix tree (84 laundered that run),
0 on the fixed one. **ThreadSanitizer is silent over this probe** — verified, exit 0 with no warning —
because every read and write involved is on a `std::atomic<float>`. The defect was never a data race;
it was a logical one over two correctly-synchronised reads, which is exactly why it needed a
behavioural gate and why TSan could never have found it. The large "drags that wrote nothing" count the probe reports alongside is the safe path
working: a lane that moves during the drag makes `gestureIsStale()` true and the gesture abandons.

`AnamorphStateTests --add-target-probe` (ADR-0048) is the second probe of that kind and the second
CI gate built on one. It drives an automation thread moving `mbBands` while the message thread clicks
to add a band high in the top band of a two-band layout. The verdict is a message-thread write into
[7 kHz, 8 kHz) — a frequency the correctly targeted path never produces (the control places the split
at 15030.7 Hz every time) and the lane never writes, so no other event can be mistaken for it.

| | run 1 | run 2 | run 3 | pooled |
|---|---|---|---|---|
| before ADR-0048 | 6 / 1600 | 28 / 1600 | 21 / 1600 | **55 / 4800 (1.1 %)** |
| after | 0 | 0 | 0 | **0 / 4800** |

**Read the "no add" column too.** Under a lane that keeps moving the count, most clicks add nothing —
the ADR-0040 per-store proofs abandon the burst — and that rate is 1534–1582 before the change and
1569–1588 after. It is reported precisely so a future reader can check that the fix did not buy its
misplacement number by turning clicks into no-ops.

**Two mistakes made while building this probe are recorded in its source, because both changed the
answer.** Parking `mbFreqHigh` at 9 kHz instead of 16 kHz made the pre-fix misplacement count fall
from 5 to 0, which for a moment looked like the defect evaporating: the observable needs the lane to
have raised the count to three so that the click's add is a 3 → 4 add, and that constant is one of
the four bands' edges. And the "a split stands near the click" half of the breakdown was testing
`f2 > 12000`, which the 16 kHz parking satisfies on its own — a verdict that cannot be wrong is not
evidence. The misplacement count never depended on either, because that verdict is the listener.

**Its discriminating power is real but probabilistic**, unlike `--split-snapshot-probe`'s 7.7 %:
pooled 0.83 % across every pre-fix run, so the CI step's 1200 clicks expect about ten hits. A single
run is a strong detector, not a certain one, and one pre-fix run in six produced none at all. That
outlier is on the record rather than averaged away.

`AnamorphStateTests --add-edge-probe` (ADR-0051) is the third of that kind, and it measures the
residual ADR-0048 recorded and did not close: with the band COUNT held fixed, `bandAtX` and
`bandAddTarget` still read the split VALUES separately, so a click's band index and that band's edges
could come from two readings of the row. The lane alternates `mbFreqLow` between 500 Hz and 16 kHz —
**across** the click, which is what the defect needs — at a constant two bands, and the verdict is a
message-thread write above 16 000.5 Hz or into (400, 499.5) Hz.

| | before ADR-0051 | after |
|---|---|---|
| spin 0 / 40 / 120 / 400, 400 clicks each | 15 / 11 / 22 / 27 | 0 / 0 / 0 / 0 |
| pooled | **75 / 1600 (4.7 %)** | **0 / 1600** |
| placed correctly (the control column) | 856 | 847 |

The placed-correctly column is unchanged across the fix, so the misplacement number was not bought by
turning clicks into no-ops: the 75 become adds that `addBandAt` abandons on its own ADR-0040 proofs,
which is the fail-safe direction.

**THE CLAMP HAS TWO DIRECTIONS AND THE FIRST TWO AIMS OF THIS PROBE SAW NEITHER.** A detector written
only for the upward clamp (`bandAtX` reads the split below the click, `bandAddTarget` reads it above,
so the new split is dragged up to the band's left edge) measured **0 before and 0 after** — as did a
lane that moved the split between 500 Hz and 6 kHz without ever crossing the click. Both are what an
instrument pointed at the wrong place looks like, and neither is distinguishable from a defect that
does not exist. Only the DOWNWARD clamp fires here (`bandAtX` reads the split above the click and
answers "the band below"; `bandAddTarget` then reads it below, putting that band's right edge to the
left of the pointer). Both windows are watched now, and the three aims are recorded in the probe's own
header rather than tidied away, for the same reason the TSan suppression's assertion mechanism was
corrected on 2026-09-08: a gate that cannot fail is worse than no gate.

`AnamorphStateTests --band-move-probe` (ADR-0046, completed) is the fourth of that kind. A band move
takes THREE readings of `mbBands` and proves one of them: `beginBandMove`'s (the pins and the T
range), `moveBand`'s (the plan's EXTENT), and `writeCrossovers`'s per-store check against the press's
latch. Three bands, so the live splits are `freqP[0]` and `freqP[1]`; the lane alternates the count
3/4 as an ABA generator; the verdict is a message-thread write to `mbFreqHigh` during the move, which
a correct three-band band move cannot produce.

| | before | after |
|---|---|---|
| pooled over 3600 moves | **40 (1.1 %)** | **0** |
| only `moveBand` reverted (the extent) | 7 / 1200 | — |
| only `beginBandMove` reverted (the pins) | **0 / 1200** | — |

**The extent is the load-bearing half and the pins are not**, which is stated here because the
escalation note that raised this finding asserted the opposite. The pins are threaded on ADR-0046's
rule rather than on evidence, and the probe header says so instead of borrowing the extent's numbers.

**Two corrections to the instrument, both of which changed the answer, are in its header.** Parking
`mbFreqHigh` at 15 kHz put it beyond the min-gap packing, so `out[2]` equalled its origin and the
store was elided — 0 before AND after, even with a 300 000-iteration spin widening the ABA window.
And running the lane across `mouseDown` let some presses latch four bands, after which writing
`freqP[2]` is CORRECT; that false positive is what left the first post-fix run at 1/1200. The lane is
now quiet for the press, and the window under test lies entirely inside the drag events.

`AnamorphStateTests --reprepare-race-probe` is the ninth, and like `--state-thread-probe` it is
built to run under ThreadSanitizer: a thread that is not the message thread moves Drive and then
re-prepares the processor, 200 times over, while the main thread does only what the real message
thread would — serve the processor's own 20 Hz latency timer. On the pre-round-15 code TSan names
the two races the review predicted — `AnamorphEngine::prepare` writing `latency2` against
`predictLatency` reading it from `timerCallback`, and `AudioProcessor::setLatencySamples` reached
from both threads — and the plain build counts 3,980 of 4,000 deliveries running on the host's
thread; after the fix both are zero and TSan is silent over the probe and the whole suite. The
value-level symptom (the host left holding the older number) was **not observed** in 4,000
iterations: it needs the timer's compare-and-store to straddle the host's, and only an instance's
first prepare can change the number at all, so the probe reports the counts and asserts nothing.
State test 30 pins the invariant that closes the class deterministically instead — no delivery from
the preparing thread, the report unchanged after the join, and the tick then serving the PREPARED
value, equal to a message-thread prepare's.

`AnamorphStateTests --modern-settings-probe` is the eighth opt-in instrument, and like
`--latency-restore-probe` it **measures and asserts nothing**: what it examines is the recovery
semantics for a malformed MODERN host-hidden Setting, which no document stated when it was written
(`SERIALIZATION_REGISTRY.md` has stated them since round 18), so a probe
that encoded an expectation would be legislating one. It writes nineteen malformed values — out of
domain, non-numeric, `nan`, `inf`, `1e39`, coerced booleans — one at a time into a genuine modern
save's `ANAMORPH_INTERNAL` node, restores each, and reports the tree value, every consumer, whether
the next save persists it, and whether opening the real editor repairs it. Round 16's answer, in
full: **no crash and no undefined behaviour on any of the nineteen** (the legacy path's undefined
`(int)` conversion has no modern counterpart — `juce::var`→`int` on a string is a safe parse), and
**every DSP-facing read is clamped at source** (`oversampleIndex` through `jlimit(0,3)`,
`uiScaleIndex` through `jlimit(0,4)`), so nothing can index out of range whatever the tree holds.
What the probe does show is that the value itself is kept verbatim: **19 of 19 persist into the next
save**, eight leave an out-of-domain ComboBox id in the tree, and three leave a **non-finite** scope
persistence — `scopePersist()` being the one consumer with no clamp at its read. Opening the editor
repairs four of them (the Slider's range constrains a too-high or overflowing persistence; the
ComboBox coerces a fractional id) and leaves the rest, including `nan`. The ingress is bounded and
worth stating with the result: the modern values are written by the constructor's defaults table,
`restoreState`, the clamped `migrateFromLegacyApvts`, and the Settings widgets — all of which
produce valid values — so a malformed modern value can only arrive from a hand-edited or corrupted
file. **No production code was changed on this evidence** (round 16, ER-STATE-21): defining what a
malformed *present* value should mean is a serialization-contract decision, and the registry's
`ANAMORPH_INTERNAL` table currently states defaults for ABSENT only.

**Round 17 followed the one unclamped consumer to its end, and found a defect there.** The probe
gained a second table that models the real editor chain for `scopePersist` — Value to Slider, then
`applyScopePersist`'s `pow(v, 0.737f)`, then `Vectorscope::setPersistence`'s `jlimit`, then
`windowFrames()`'s `jmap` and its `(int)` conversion. Two of seven inputs arrive at that conversion
non-finite: `"nan"`, which travels intact because `juce::jlimit` returns its argument when neither
comparison is true; and any NEGATIVE value, which is finite in the file and becomes a NaN at the
`pow`. `(int)` of a non-finite float is undefined, the same class round 12 closed on the legacy
path. Fixed at the consumer, where the invariant is declared, and pinned by **State test 32**: a
unit leg over the real `Vectorscope`, and an end-to-end leg that restores four malformed sessions,
constructs the real editor and reads the persistence back off the scope component itself. **7 checks
fail without the guard, 0 with it.**

**Round 18 implemented the maintainer's answer to the contract question** — Policy B, repair during
restore and persist the repaired value. **State test 33** is that policy's contract: thirty-nine
cases across all six settings and every malformed class (out-of-domain, fractional id, non-numeric text,
`nan`, `inf`, `1e39`, boolean-shaped junk), each asserted three ways — the live value is the repaired
one, the malformed text is GONE from the next save, and reloading that save reads the same value
back. **Ten of the thirty-nine are valid-value controls**, which is what stops a fix that merely
resets everything to defaults from passing, and a final leg pins ABSENT as a separate rule that still takes
the documented default (ER-STATE-18). **83 checks fail against the pre-policy build, 0 after.** The
probe above now shows the repaired behaviour rather than the verbatim one.

**Round 20 took it from thirty to thirty-nine cases, for the half of the policy the first
implementation got wrong** (ER-STATE-22). Policy B was implemented with `v != 0.0` for the three
boolean settings — the C coercion rather than the field's domain — so a corrupted `-1`, `-2`, `2`
or `0.5` SWITCHED THE SETTING ON and the repair then persisted that as a genuine `true`; `0` was the
only value on the whole real line that could not. Nine cases were added (`-1`, `-2`, `0.5` and `2`
across the boolean fields) and **one existing case's expectation was corrected**: `int_metersOn` =
`"2"` was written down as resolving to `true`, which is the defect stated as an expectation rather
than caught. The boolean rows now carry **six** of the ten valid-value controls — including
`int_uiAnimations` = `"0"`, so that a fix which simply forced every boolean to its default cannot
pass. **12 of the suite's checks fail against the `v != 0.0` build**, and they are the whole delta:
nothing outside the boolean rows moves.

`AnamorphStateTests --risk008-probe` is the ninth opt-in instrument and is **synthetic by
construction, labelled as such in its own output**. It answers what a pending D-1 latency request
costs when nothing is servicing the JUCE message queue — the state a Linux VST3 host leaves behind
when it supplies `IRunLoop` only through `IPlugFrame` and the editor closes. The CAUSE is established
by reading the pinned wrapper, not by running a host: none was available in the review
environment. (The missing half arrived separately — the maintainer ran the predicted-failure
workflow on Linux in REAPER with the real VST3, and the latency updated with the editor both open
and closed; `docs/FUTURE_RISKS.md` RISK-008 carries that result and its limits. The probe is
unchanged by it: what it measures is the COST of an unserviced queue, not whether a host produces
one.) The CONSEQUENCE is exact,
because `juce::Timer` delivers only by posting a message for the message thread to run, so a console
harness that does not pump IS an unserviced queue — the same reason State tests 27, 30 and 31 have to
pump explicitly. Measured: across a 1000 ms unserviced window the reported latency does not move, and
22 ms after servicing resumes the request is delivered in full. It **asserts nothing and returns 0**,
and no sleep stands in for synchronisation: the negative phase asserts a state that cannot become
true later without servicing, and its deadline only bounds the run.

`AnamorphStateTests --risk014-probe <shape> [n]` is its RISK-numbered sibling, added in round 50,
and it is the one instrument in this file that **the suite must never call**: two of its shapes end
the process with a SIGSEGV and two never return. It measures what a crafted host chunk does to the
two XML parser paths ADR-0055 left outside the preset boundary — `setStateInformation` →
`decodeRestore` → `getXmlFromBinary` → `juce::parseXML`, and the A/B slot payload's own
`parseXML (slotPayload)` one level further in. One shape per invocation, the verdict being the exit
status rather than an assertion; `drive` is the witness in the printed line, default `0.0` and
carried as `0.9` plain (`0.0375` normalised), so the value says whether the chunk was refused or
accepted **and applied**. Measured on `de89b1a`, x86-64 Linux, Release, then-pinned JUCE 9.0.2, with the
1 MB rows under `ulimit -s 1024` for Windows main-thread parity: SIGSEGV between 2 500 and 3 000
levels of nesting on 1 MB and between 20 000 and 30 000 on 8 MB, **on both paths**; a two-level
recursive-entity `DOCTYPE` of ~230 bytes SIGSEGVs on both while a one-level one of ~150 bytes had
not returned after 60 s; peak RSS linear to 521–650 MB with no cap; and two documents in one chunk,
trailing prose, a NUL disguise, invalid UTF-8 and a chunk truncated to half its length each
**accepted and applied**. One negative matters as much: the A/B payload **amplifies** depth rather
than inheriting it, the 3 000 levels living inside one attribute value of a well-formed 3-deep
session. **The probe's external-entity shapes now report leg G's measurement, not their own.** Round
51 claimed the canary check was gone; it was not — `session-system` / `ab-system` still asked
`reportShape` whether a canary from a file on disk turned up in the serialized state afterwards,
which cannot distinguish *"the file was never opened"* from *"the file was opened and read, and the
document was then rejected"*. Round 52 finished the correction by **reusing** the existing mechanism
rather than inventing a second one: both shapes call the same `measureExternalEntityAccess()` helper
State test 116 leg G asserts on, print the positive control, the present/absent differential and a
`VERDICT:` line, and print an explicit guard when the control does **not** fire — a probe that has
stopped discriminating says so rather than reading clean. `reportShape` no longer takes a `canary`
at all, so the discredited oracle cannot be reached from any shape.

**State test 116 is what the suite runs**, and it is deliberately NOT this probe. Its inputs sit one
level past each cap — depth 9 against 8, one byte past 256 KB — so a regressed tree fails an
assertion instead of taking the process with it, and its `DOCTYPE` legs carry an elapsed-time bound
rather than relying on a timeout. Leg G is the external-entity oracle the probe used to get wrong:
**a filesystem differential with a positive control.** With a counting `juce::InputSource` installed
on the same document text the parser opens the file **once** and the entity resolves to `LEAKED` —
which is what makes the negative falsifiable. Through `juce::parseXML (const String&)`, the call both
host-state paths make (`juce_XmlDocument.cpp:53-56` is literally
`XmlDocument (textToParse).getDocumentElement()`), the result is the unresolved `leak` and is
**byte-identical whether the file exists or not**. That identity is the property; canary absence in
downstream state never was, because a parser could read a file and then reject the document.

`--risk014-probe census` is the same instrument pointed the other way and is the only shape that
asserts nothing about corruption: it prints the size and depth of the sessions the product really
writes, so a proposed cap can be read against them. This build 10 438 B / depth 3, the 0.9.5 field
capture 10 629 B / depth 3, the three legacy roots 268 / 590 / 740 B at depth 2–3, and the capture's
two slot payloads 2 046 and 2 051 B at depth 2. Round 50 shipped **no regression test** for any of it, deliberately: a regression test
asserts that behaviour is intended, and whether it was intended was the open question. Round 51
answered it — ADR-0056 is **Accepted**, the boundary is in `src/XmlBoundary.h`, and **State test
116** is the regression. The probe stays as the instrument for the shapes a suite must never run.

`AnamorphStateTests --legacy-match-probe` gained a companion in State test 31 rather than a new
probe: the per-slot Level-Match memory (ER-STATE-20) is observed through the product's own
behaviour. Two properties make that exact rather than a tolerance game — after a restore with no
A/B data both slots are re-seeded from the SAME restored state, so the switch is parameter-neutral,
and `LoudnessMatch` holds its published value on silence by documented design — so a switch
performed over silent blocks leaves `getMatchGainDb()` reading the injected value verbatim. The
test restores each blob into a reused instance AND a fresh one and requires them to agree, which is
the state-isolation contract stated directly and cancels the matcher's feed-forward predict term
exactly. It also performs the host's ordinary post-restore activation, without which the reused
instance's leftover audio in its delay lines flushes through and moves the reading 0.052 dB —
engine history rather than A/B state.

**State test 36 pins the durability half of the repair contract** (ER-STATE-25, round 27). State
test 20 already covers "a repaired parameter reaches the saved state", but it poisons with `nan`,
which makes `applyNorm`'s `! (|norm - getValue()| <= 1e-6)` gate true **on the comparison alone** —
so it exercises the repair path and never the gate's other side. This test takes that other side:
malformed text whose repair lands on the value the parameter already holds. **The precondition is
arithmetic, and the test searches for a qualifying parameter rather than hard-coding one** —
`replaceState` reads unusable text as the denormalised 0, `applyNorm` resolves it to the default, so
the gate is false exactly when `convertTo0to1(0) == getDefaultValue()`. It asserts on the
**serialized artefact**, not the runtime value, because "restore → parameter == default" passes
before the fix: the live APVTS tree that `copyState()` reads, and the bytes `getStateInformation`
emits. The whole poison→restore→save→reload cycle runs **twice**, so corruption cannot survive one
cycle and return on the next. Three legs guard the boundaries: a genuinely valid value equal to the
default must be left **exactly as written** (no needless rewrite), an out-of-range `raw` must be
rewritten canonically too, and a malformed `raw` beside a valid `value` must still fall back to the
value. **11 of its 30 checks fail against the pre-fix build, 0 after.**

**State test 35 pins the other half of a refused load: it must have no AUDIO side effect**
(ER-GUI-06, round 26). Round 24 made a foreign preset a no-op for STATE; the editor was still
raising the masking duck *before* asking the manager to load, so a load the manager then refused
still dry-filled the next ~32 ms. **The test drives the real editor**, because the defect was in the
editor's ordering and nothing below it could see the bug: `presetPrev`/`presetNext` carry
`setComponentID ("presetnav")` and differ by button text, so the child walk reaches the production
`onClick`. The harness writes two preset files whose names put the foreign row immediately after a
valid one — asserted, not assumed — loads the valid one so `currentIndex()` points at it, and then
clicks Next so `step(+1)` lands on the foreign row and is refused. **The observable is Test 48's**:
a MONO stimulus into an engaged widener, so every trace of side energy in the output is the
widener's own and a duck's dry fill collapses it; twin processors are driven identically and
compared to each other rather than to a threshold. **Both directions are asserted**, which is what
stops "delete the duck" from passing: a refused step must leave the next block *identical* to the
un-clicked control (to 1e-9), and a successful `loadFile` must still collapse it. A malformed file
takes the same no-side-effect path. **2 of its 16 checks fail against the pre-fix build, 0 after** —
measured side RMS 0.201786 against a 0.443549 control before, 0.443549 against 0.443549 after.

**State test 34 pins the preset loaders' acceptance test** (ER-STATE-24, round 24). A `.anamorph`
file is an `<ANAMORPH>` root, and a document with any other root is refused by **both** loaders
exactly as an unparsable one is — `loadFile` returns `false`, `load(index)` is a clean no-op, and
neither the sound nor the preset identity moves. The test is built so a reset cannot hide: the
sentinel is **five** parameters at values each asserted to differ from that parameter's own default
(the failure mode *is* "everything becomes its default", so a one-parameter probe could pass by
coincidence), and preservation is compared **exactly**, against what the parameters actually hold
after being set rather than against the literals requested — a stepped parameter quantises what it
stores, and the claim is preservation, not equality with a literal. The foreign document carries
`PARAM` children with *our* `id` spellings, so the rejection cannot be attributed to unrecognisable
children, and the log prints the before/after values so the failure mode is legible rather than
inferred from a boolean. Both loaders are exercised — the OS-chooser path and the menu path, the
latter after a `refresh()` that is asserted to have listed the file — and the whole rule is re-run
from a **second** distinct sound, per the repository's repeated-state-mutation discipline. Three
legs guard what must NOT change: malformed XML keeps its existing rejection, a valid `<ANAMORPH>`
root with only one `PARAM` still adopts that one and still defaults the rest, and a full valid
preset still round-trips. **6 of its 29 checks fail against the pre-fix build, 0 after.**

`AnamorphStateTests --restore-fade-probe` is the tenth opt-in instrument and, like
`--modern-settings-probe`, **measures and asserts nothing**. It drives the ordinary host order —
restore a non-default session into a fresh instance, THEN activate — and prints each module's
per-block deviation from the input over twelve blocks, so a module that opens at its restored target
reads the same in block 1 as in block 12. It is the magnitude behind ER-DSP-09 in the product's own
terms. **Its ratio deliberately does not separate two causes**, and the probe says so in its own
header: a smoother gliding from the wrong start (the defect) and empty delay-line / filter history
filling up (not a defect — `prepare` clears that history by contract, and Haas's own 28 ms line is
longer than the block the first point covers). So the ratio RISES when the fix lands without
reaching 1.0 — measured block1/block12 before → after: Haas 0.17 → 0.72, Velvet 0.09 → 0.18,
Chorus 0.29 → 0.68, Dimensional 0.39 → 0.90, Mono Maker 0.35 → 0.58 — and a ratio below 1.0 here
is not by itself evidence of a defect. **DSP Test 49 is the discriminating instrument**, because its
reference cancels the history term exactly.

`AnamorphStateTests --state-prepare-race-probe` is the eleventh, and the third TSan probe the suite
never runs (`--state-thread-probe` and `--reprepare-race-probe` are the others; if the race is real
the probe's own execution is undefined behaviour, which is why it is opt-in). It answers the one
thread pairing D-2's recorded scope does not mention: a host calling `setStateInformation` on one
thread and `prepareToPlay` on another while the editor tick reads. **The verdict is the REPORT SET**,
compared against the four `--state-thread-probe` already measures — `abActive`, the `abUndo` vector
twice, and a `juce::String` refcount exchange. Measured round 20: the same four reports and no
others, which is what classified ER-STATE-23 as already covered by D-2 rather than a new bug
(`docs/FUTURE_RISKS.md` RISK-007).

**D-2 / ADR-0036 (2026-09-03) closed that class, and the three probes are now expected SILENT** —
and are run to prove it rather than trusted: the **`tsan` CI job** builds this suite with
`-fsanitize=thread`, proves the lane live with a seeded-race canary (`tests/tsan_canary.cpp`), then
runs each of the four probes five times with `halt_on_error=1` and the whole suite once under the
instrument. The fourth, **`AnamorphStateTests --d2-stress-probe`**, is the twelfth opt-in instrument:
every thread the ownership model names at once — a host thread restoring three sessions in turn and
saving after each, a second host thread re-preparing at alternating rates, the audio thread
processing noise, and the main thread doing what the editor and the processor's timer do (the tick's
reads, `pollUndoCoalesce`, a Settings binding read and written, A/B switches, undo/redo, factory
preset loads, gesture edits, the timer). On the pre-D-2 tree it reports the register's classes and
more (the Settings tree, the slot handles); after, silence, in every run.

**State tests 37–41 pin the ownership contract deterministically** (42–43, below, its round-2 closures), one per contract the task set
(`tests/state_tests.cpp` §D-2), each draining through `pollUndoCoalesce()` — the editor's own path —
so the same file measures the pre-fix tree with the same instruments:

- **37 (A/B)** — a host thread restores two sessions with different slot sets in turn while the
  owner cycles A → B → A → B between them. Before the drain the owner still sees the *previous*
  program whole (active index, name, undo history) while the sound has already moved; after it, the
  restored one whole. A host-thread save taken *inside* the pending window is byte-identical to the
  owner's save after the adoption, and one taken after it is too.
- **38 (restore)** — B → C → B → C off the message thread with the audio thread running: the
  oversampling atomic is stored before the restore returns, the Settings tree follows at the drain,
  the reported latency reaches a message-thread restore's truth, the audio path stays finite, and a
  save after the last restore is byte-identical to the session restored.
- **39 (preset)** — every factory preset loaded twice round with the audio thread processing and a
  host thread saving in a loop the whole time. Each load must report success exactly once and its
  deferred queue must drain within the bounded retry before checking identity by index and name,
  every parameter against a control instance, and a sequenced host-thread save against the owner's.
  A real host save is held at `insideDurableCapture` before preset 1 on **both** laps: the load must
  report `deferred` with no premature completion, then finish after release (ADR-0036 §31).
  This reproduces #1783's scheduling-dependent failure without weakening any original state check.
  The focused `--preset-transitions-probe` runs this same test. With the held-save seam and the
  original immediate assertions, local reproduction exited 1 (12 failures in 86 checks).
- **40 (prepare / re-prepare)** — restores on one host thread and re-prepares at alternating rates
  and block sizes on another, the editor-shaped main thread reading and draining: no latency report
  from either host thread, and the timer leaves the host holding the final session's truth with the
  atomic and the tree agreeing.
- **41 (undo)** — history exists; a host restore leaves it whole until the drain and clears it at
  the drain; the owner then walks new history — undo, undo, redo, redo, a Copy undone on the other
  slot — while a host thread saves throughout, and every step lands exactly.

**State tests 42–57 (rounds 2–11, the PR review's findings) reproduce a reviewed interleaving
deterministically** rather than by timing, through the seams `AnamorphAudioProcessor::seams` exposes
for exactly that, plus `PresetManager::beforeStateCapture` for the save and load paths (all empty in
production: one null check each, on non-audio paths). Each was
mutation-tested — its fix reverted in isolation makes it fail, 42 alongside 37's window check
(44 uses no seam for its first three legs, the adoption seam for the fourth):

- **42 (first-save consistency)** — the host thread is inside its save and has TAKEN the mailbox
  (the previous program's snapshot); the seam holds it there while the owner adopts the restore and
  republishes; the host side then decides. Its save must equal the owner's save after the adoption.
  The round-1 tree read two generation atomics after the take, saw "adopted", and wrote the old
  snapshot's name, slots and Settings around the restored sound; the generation now travels inside
  the snapshot (ADR-0036 §5).
- **43 (overlapping restores)** — two layers. On an `InternalState` alone: restore A (generation 1),
  restore B (generation 2), then A's delayed completion, an edit inside the window, B's completion, an
  edit after it, a late republication of A, a newer C — the engine-config word holds the latest
  arrival's oversampling throughout (ADR-0036 §8). On the processor: the owner has taken A from the
  cell, B lands from a host thread before A's tail runs (the adoption seam), and A's tail must not
  overwrite B's oversampling — an activation in the window primes the engine at B's setting and
  reports B's latency; B's adoption then brings the tree to B and a save equals B's session.
- **44 (Settings edits inside the pending window, round 3)** — precedence by arrival (ADR-0036
  §9): each of the six Settings edited alone after a restore arrived stands through the adoption
  while the other five take the restore's values, the engine word and a save agreeing; all six
  edited stand; an edit made *before* the restore arrived is replaced by it; two restores around
  two edits through the adoption seam (an edit after R1 but before R2 survives R1 and is replaced
  by R2, one after R2 survives both); an inline restore replaces every field. Every edit starts
  from a shown program it actually changes (a toggle can only flip what is shown). Mutation-tested:
  the adoption writing every field again fails it.
- **45 (an action in the handoff window, round 4)** — the restoring thread is held at the
  `beforeRestorePut` seam, where its SOUND is applied but its handoff is not in the cell, so the
  message thread cannot see it; an A/B switch (then, in a second leg, a Copy-to-other) runs there
  against the outgoing session; the handoff completes and the restore is adopted. The result must
  be ONE session: the restored metadata, the restored sound, the restored slots, and a save
  byte-identical to the session restored. Mutation-tested — with the adoption's sound re-install
  removed the save carries the restore's identity over the action's sound (ADR-0036 §10).
- **46 (an inline restore over a pending one, round 4)** — a restore handed over from a host
  thread, then one arriving on the message thread. The `afterRestoreTake` seam fires inside the
  drain and the live sound there must be the PENDING session's: the incoming session's decode has
  not run yet, because the inline path drains first. Mutation-tested — decoding before the drain
  adopts the pending restore against the incoming session's sound.
- **47 (a sound edit while a restore is pending, round 5)** — the counterpart to 45, and the case
  its first cut got wrong: after the handoff returns the restore sits in the cell until the next
  drain, and a knob turn is the one message-thread mutation that does not drain. One edit, then
  several across two parameters, then an untouched parameter — the edits must survive the adoption
  while the restored session's program, Oversampling and identity land, and a save must equal a
  message-thread restore of the same session carrying the same edit. No seam is needed. Mutation-
  tested — keying the adoption's re-install on `soundParamGen` (any change) instead of
  `soundSetGen` (wholesale replacements) erases every edit (ADR-0036 §12).
- **48 (a replacement overlapping the decode, round 6)** — the `afterRestoreSoundApplied` seam fires
  inside the decode, exactly where round 5 read the replacement counter back, and the owner's thread
  performs an overlapping operation there. Three legs through that one seam, which is what makes the
  individual/wholesale discriminator visible rather than merely asserted: an **A/B apply** and a
  **preset load** must each be superseded by the adoption (the restored sound re-installed, a save
  byte-identical to the session restored), and an **ordinary edit at the identical instant** must
  survive it (§12's rule, checked at the same timing as the case that must not survive).
  Mutation-tested — restoring the read-back makes both replacement legs publish the restored
  metadata over the other operation's sound (ADR-0036 §13).
- **49 (a replacement that finishes last, round 7)** — the counterpart to 48, one level down. The
  `beforeSoundReplacementWrites` seam holds a wholesale replacement after it has begun and before it
  writes; the restoring thread then installs the restored sound and completes its handoff *inside*
  that hold; the replacement is released and finishes writing, so it is the last writer of every
  sound parameter. Three legs — an **A/B apply**, an **undo** and a **preset load** — each must end
  as one session: the restored metadata, the restored sound, the restored Oversampling, and a save
  byte-identical to the session restored. Mutation-tested — allocating each replacement's token at
  its start again (round 6's ordering) makes all three publish the restored metadata over the
  replacement's sound (ADR-0036 §14). The ordinary-edit control stays in 47 and 48.
- **50 (the drain reaches a fixed point, round 8)** — every message-thread entry point drains the
  pending-restore cell before it touches program state, and what it needs from that drain is not
  “one restore was adopted” but “nothing is pending any more”. The `afterRestoreTake` seam injects a
  SECOND restore from a host thread while the first is being adopted; one `abSwitchTo` must fire the
  seam **twice**, and the switch that follows must land on the second restore's slot set and survive
  a further drain unchanged. Mutation-tested — taking one restore per pass makes the switch land on
  the superseded session's slot and be wholesale-overwritten by the later adoption, 17 checks across
  43, 44 and 50 (ADR-0036 §15).
- **51 (a preset saved while a restore is pending, round 8)** — the invariant is the user-visible
  meaning of *clean*: **reloading the selected preset reproduces the sound it was saved with**, so
  the test saves, then loads the very file it just wrote and compares. Leg 0 puts a restore in the
  cell while an A/B switch is mid-write (through `beforeSoundReplacementWrites`), so the adoption
  re-installs the restored sound *during* the save; leg 1 is the no-restore control. Mutation-tested
  — draining after the write and re-reading the live sound as the baseline marks the preset clean
  against a sound its own file does not hold (0.76 written, 0.64 baselined) (ADR-0036 §16).
- **52 (a save's bytes and its clean baseline, round 9)** — the `beforeStateCapture` seam fires at the
  one instant a mutation must land to split the file from the baseline it is judged against. Five legs:
  one mutation in the window, **sustained cycling automation** (the reported case), several parameters
  at once, a real concurrent automation thread, and a **sub-step discrete value with no concurrency at
  all**. The assertion is the user-visible invariant — *if the preset reads clean, reloading it changes
  nothing* — checked at **both** values the automation cycles between, so a baseline naming either is
  caught without the test guessing which; the structural form (`baseline()` equals the signature of the
  bytes on disk) is asserted alongside it. Mutation-tested twice: restoring round 8's two-read save
  makes the sustained leg fail with the baseline naming width 0.24 while the file holds 0.76 *and* the
  preset reading clean at 0.24 while reloading moves the sound to 0.76; removing the preset-grid
  canonicalisation makes the discrete leg fail with the baseline naming 0.66 where the file holds and
  reloads 0.66667 (ADR-0036 §17). The single-mutation leg does **not** discriminate against round 8 —
  one mutation lets its retry settle — which is exactly why the sustained leg exists.
  Four further legs pin what the argument asserts. **(f)** *measures* the save-time signature equality
  instead of arguing it — 20001 points × 33 parameters, uniform then pseudo-random because a uniform
  grid never lands near a 5-decimal rounding boundary, and it asserts that every preset-carried
  parameter is ranged, which pins the one approximate branch as dead. **(g)** requires a freshly saved
  preset to read clean at a custom-mapped frequency value. **(h)** requires a sub-step move on a
  discrete parameter to move neither the modified-marker nor the undo history. **(i)** measures the
  save→load round trip over 3000 points: a reloaded preset must never read modified and the reloaded
  sound must be the saved sound, while the baseline-string and re-saved-byte drift are recorded as
  observations (the preset format's own denormalised round trip, which predates this round and moves
  no marker). Mutation-tested: canonicalising the file side a *second* time fails (f) and (g) —
  4 sweep points in 20001 — and reverting the undo signature fails (h).
- **53 (the A/B toggle derives its target after the drain, round 10)** — a pending restore that flips
  the active slot; one `abToggle()` must land on the *other* slot of the **restored** session, for both
  flips, and a second toggle must return. The explicit `abSwitchTo (int)` is pinned as intent: "go to
  B" after a restore onto B is a no-op, "go to A" moves. Mutation-tested — deriving the target before
  the drain (the editor's old expression) fails 8 checks (ADR-0036 §18).
- **54 (a Settings publication carries only its field; edits order by observation, round 10)** —
  (B) a pending restore has published its Oversampling; an unrelated edit (Meters) must leave the
  engine word on the restored value, and the adoption must keep the edit and install the rest.
  (C) both observable orderings of an edit against a restore: published *before* the edit's callback
  → superseded at the adoption; published *after* → replaces it; and the Oversampling field itself
  both ways, tree and word. Mutation-tested — the user-edit branch republishing the whole tree fails
  (B). Making the *adoption* branch republish the whole tree is **not** caught, and deliberately not
  asserted: Oversampling is the first field in the table, so no stale republish is observable there.
- **55 (a loaded preset's baseline is fixed from what the load wrote, round 10 — KI-029)** — the
  `beforeStateCapture` seam mutates `width` after the apply and before the baseline, through both
  `load` and `loadFile`: the preset must read **dirty** at the automated value and **clean** at the
  file's, and clean must reload as a no-op. Every factory preset must be exactly clean after loading.
  A 3000-point sweep asserts what the load path guarantees on any toolchain — a just-loaded preset is
  **never** dirty, and the pure prediction is never off by more than float tail — and *prints* the
  pure prediction's exact string agreement (0 of 3000 on the reference Release build; not 0 under the
  ThreadSanitizer build, which is why the load path reconciles the prediction against a read-back at
  signature resolution rather than trusting it bare) alongside the save-side formula's count (**2**),
  the measured reason the two flavours exist. Mutation-tested — a read-back baseline fails 4 checks;
  the save-side formula fails 3. The first version asserted exact string agreement and failed under
  TSan; that failure is what produced the reconciliation.
- **56 (the preset step derives its target after the drain, round 10)** — found by the round's own
  entry-point audit, the fourth instance of §18's rule: `step()` computed "the row after this one"
  from `currentIndex()` and then called `load`, whose drain adopts the pending restore *after* the
  index was chosen. Two sessions on two factory rows; the restore that moves the selection is pending;
  one Next (and, separately, one Prev) must land relative to the **restored** row, with that row's
  factory sound and reading clean. Mutation-tested — deriving the row before the new `adoptPending`
  drain fails 4 checks (ADR-0036 §18).
- **57 (no tolerance absorbs an automation write, round 11)** — round 10 reconciled the load's
  predicted baseline against a live read-back within `1e-6`, which absorbed a real automation write
  landing in the load window and let the preset read clean against a sound its file does not hold.
  The tolerance is deleted (ADR-0036 §19). A tolerance finer than the signature's own five-decimal
  resolution can only change the answer at a rounding boundary, so the test **searches** a
  deterministic grid for a value whose rendered form sits just under one together with a sub-`1e-6`
  nudge that crosses it, asserts it found one, and then requires the preset to read **dirty**. Each
  of the four boundary legs — two log mappings (`monoMakerFreq` centred, `mbFreqLow` plain) × both
  directions — is **confined to its own band** of the normalised range and asserts its witness came
  from that band: an unconstrained search always terminates within a few steps of zero, and four
  legs then measure one neighbourhood. The baseline oracle is an **undisturbed load of the same
  file**, not the function under test. Further legs: the **grid margin**, asserting over the whole
  parameter set that every grid parameter's smallest step (8.08e-5, Chorus Rate) stays larger than
  the signature's `1e-5` quantum, so a future range change cannot silently make one full step of a
  real control read clean; the **grid domain** for Amount *and* Chorus Rate, where movement inside a
  cell is correctly not an edit (§17), one whole cell is, and a sub-`1e-6` write **across a snap
  boundary** is (so "only the gridless ranges can see a tiny write" is not claimed); the same tiny
  write through the **`load(index)`** path as well as `loadFile`; and **accumulation**, which first
  asserts one nudge alone changes nothing and then that repeated nudges become visible and stay so.
  Mutation-tested — restoring the `1e-6` reconciliation fails 10 checks across State tests 55 and 57.
- **58 (a restore is a fixed point, round 11)** — the sibling audit found one more `1e-6` comparison
  of the same shape, on the restore path: `reassertParameters` declined to write a restored value
  within `1e-6` of the live one, while the baseline travelling with that session is adopted verbatim
  — "live value from before, baseline from the file", the shape that lights the modified star on an
  untouched preset. It is exact now (ADR-0036 §20), which is only safe because a restore is a fixed
  point: 300 sounds × 10 re-applications of their own chunk must move no parameter, no signature and
  no serialized byte, and 300 project save/reopen round trips must reopen clean on a **fresh**
  instance. Honest scope: no test discriminates the two gates, because the two agree on every
  observable measured; 58 guards the property that makes the exact form safe.
- **59 (a host save inside the pending window carries the edit, round 12)** — a Setting changed while
  an off-message-thread restore was pending vanished from an immediate host save. A restore has two
  generations — its **arrival** (the engine-config word's CAS, which is what a Settings edit records
  against its field) and its **adoption** (`adoptedGeneration`, which stamps the published snapshot) —
  and `covered` is written against the second, so a Settings edit can never raise the generation of
  the snapshot it publishes and that snapshot is *guaranteed* rejected inside the window. Rejecting it
  is right for the session fields; the Settings are per-field, arrival-ordered state and now travel
  with the per-field generations that decide them (ADR-0036 §21). Nine legs: the reported case for
  each of the six fields and all six at once; an edit made *before* the arrival, which the restore
  correctly replaces; an edit after **two** arrivals, which stands over the later restore; an edit
  *between* two arrivals, which that restore supersedes and the overlay must not resurrect; a save
  whose snapshot was taken before the edit published — driven through the `afterHostSaveTake` seam —
  which correctly carries the restore's values while the very next save carries the edit; saves on
  both sides of the adoption, the in-window one required to equal the owner's own; and the identity
  half, where the overlaid save must still name the **restore's** session and never the outgoing one
  (§5, State test 42). The oracle is built from §9's rule rather than from any production merge.
  Mutation-tested — writing the restore's Settings as decoded fails **16** checks. Its legs are
  separate functions taking their processors from the HEAP: see the 1 MB-stack note below.

* **State test 79 legs C and D — the solo bracket's SOUND proof** (ADR-0045, applied again).
  `setSoloMask` calls `beginChangeGesture()` **before** its guard, so this window is REENTRANT and
  needs no thread and no probe — which also makes it the counter-example to `mouseUp`'s old comment
  claiming the solo store paths were cross-thread-only. Leg C installs a same-count split from inside
  that gesture open with a real `AudioProcessorParameter::Listener` and asserts the solo bit is
  refused; leg D is the control that an undisturbed click still writes the mask. **Mutation record:**
  removing `&& ! soundMovedUnderGesture()` fails leg C.

* **State test 79 leg E — a RE-ENTRANT CANCELLATION disarming the release action's ownership**
  (ADR-0050, applied again). Leg C proves that a same-count install inside `setSoloMask`'s gesture
  bracket refuses the solo bit. Leg E is **the identical install with `cancelActiveDrag()` called
  ahead of it**, from the same listener, modelling a host that answers `beginChangeGesture` by
  pumping the message loop into the editor's stuck-drag reconcile.

  `cancelActiveDrag` clears `gestureBands` on its **first line**, in front of the cheap exit that is
  meant to make a re-entrant call a no-op — and every ownership predicate in the class self-disables
  at `gestureBands < 0`. So the nested call closes nothing and still switches off the guard the store
  is about to run. **Reentrant, single-threaded, no probe:** the pre-fix diagnostic is
  *"a re-entrant cancellation disarmed the record and the solo bit was written anyway: mask 0x8,
  split 1 2000.0 → 6500.0 Hz"*.

  **Mutation record:** removing `cancelActiveDrag`'s decline, or removing `mouseUp`'s claim on the
  record, each fails leg E. Removing the handle-drag branch's bespoke `gestureBands == pressBands`
  compare now fails **nothing** — that compare was always labelled unmeasured and is now redundant
  defence in depth; it is kept and is **not** claimed as load-bearing.

* **State test 85 and `--solo-alias-probe` — a PRESS HIT-TEST answering under a transient layout**
  (ADR-0046, completed). `mouseDown` stamps `gestureBands` and the split row on its first two lines
  and then called `soloHit`, which re-read both. The index it returns is latched as `soloPressBand`
  and **no consumer re-derives it** — not `tick`'s hold audition, not `mouseDrag`'s band move, not
  `mouseUp`'s toggle — and no store-side guard can catch a wrong one, because a solo bit above the
  live count is a legitimate PARKED bit by design (State test 79 leg A). So the index had to be right
  at derivation or not at all.

  **The geometry is exact.** The three split parameters are independent and unconstrained —
  `kMinGapPx` is applied only by `projectGaps`, and `MultibandWidth`'s ordering clamp is on a local
  copy that is never written back — so `mbFreqLow == mbFreqMid == mbFreqHigh` is installable by a
  host. There bands 1 and 2 have zero width, fail the 30 px gate that hides a headphone, and are
  skipped, putting band 3's headphone centre exactly on band 1's two-band centre. Measured at x
  **677.5** on the shipped layout.

  **State test 85** holds the contract, not the race: the window holds no dispatch and is
  cross-thread only. Leg A discovers, by clicking, which headphone belongs to which band at four
  bands (the non-vacuity leg); leg B presses that point in a two-band layout with the same row and
  requires no bit above the live count; leg C is the ordinary-click control at the count's last band,
  which is the one `bandRightX` resolves from the threaded count; leg D is the delete's release-time
  confirmation, which would otherwise become a silent no-op if the press row were wrong; **leg E is
  the review's own worked example** on the collapsed row.

  **`--solo-alias-probe`** measures the window itself, and unlike the withdrawn wheel probe below it
  **can fail for the right reason**. Its mandatory control soloes band 1 on a clean tree and it
  aborts if that fails. The lane alternates `mbBands` 2/4 across `mouseDown` only; it is stopped and
  the count pinned to 2 before every release, so a press that legitimately latched four bands is
  *refused* rather than counted as a defect — the false-positive class `--band-move-probe`'s header
  records. **491 / 1200 before the fix, 0 / 1200 after.** **Mutation record:** reverting the call
  site kills nothing deterministic (the probe is what catches it); making the hit-test answer under
  an unproved count of 4 fails legs B, C and E; making the release-time delete confirmation answer
  under an unproved count fails leg D and 27 checks across the delete tests; ignoring the threaded
  count in `bandRightX`, the threaded row in `soloBox`, or reverting the release confirmation to a
  live read each kill **nothing**, and are recorded as unkilled rather than hidden.

* **A withdrawn probe, recorded rather than deleted.** `--wheel-adopt-probe` was built for the
  within-tick wheel window and **is not in the tree**. Its detector gated on a `laneLanded` flag the
  lane set *after* its store returned, with no ordering against the message-thread store, so it
  counted benign ticks: 38/1200 before a fix that could not have changed them and 34/1200 after, with
  the counted iterations ending at the ordinary two-tick value of `mbFreqMid` rather than the lane's.
  A control-only bug was found and fixed on the way (the burst reset the flag it had just set), which
  is what made the first reading look like signal. Shipping it would have been a gate that cannot
  fail. Worklog §62 carries the full diagnosis.

* **State test 77 legs E and F — the wheel latch's ROW half** (ADR-0045, applied again). Leg A covers
  the count; leg E covers the split row, which the latch did not stamp. Unlike State tests 81, 82 and
  84 this one **can** fail on its own defect, and did: the window is between two wheel ticks, i.e.
  user time, so no thread and no probe are needed. Pre-fix diagnostic: *"band 1 moved 1.060 → 1.120
  after a same-count split move under a hand that never moved"*. Leg E also asserts the tick still
  edits **something** — that pins re-deriving over aborting the burst. **Leg F is the control the row
  half needs**: a split burst writes the very row leg E watches, so a stamp not refreshed by the
  burst's own confirmed stores would drop the latch on the second tick of every ordinary wheel burst.
  Its delta is **1.0 and that is the instrument** — at the 0.20 used elsewhere the split stays inside
  `handleNearX`'s 7 px grab radius, so a wrongly dropped latch re-derives onto the same handle and the
  leg passes on broken code (measured: at 0.20 it killed neither stamp mutation). **Mutation record:**
  the row comparison removed → leg E (1 check); the stamp refresh removed → leg F (1 check); the seed
  at latch creation removed → **nothing**, recorded as unkilled rather than deleted, because
  re-deriving a width burst's latch over an unchanged row is idempotent.

* **State test 76 legs K and L — `removeBand`'s per-store DESTINATION re-proof.** This closes the
  coverage gap escalated by the round-4 audit and re-measured open on this tree: deleting
  `bandCount() != expectedBands || ! exactlyEqual (bandWidth (k), wd[k])` and its split twin from both
  loops left all 2866 checks green. Leg F kills the ADR-0044 **mask** re-proof; legs B and C are the
  ADR-0042 controls; none of them touched this one. **Why these are not the opposite of legs B and C:**
  those poke a slot the transaction has already finished with, and ADR-0042 says such a write is a
  newer authority and must stand. K and L poke a slot the plan has **not yet reached**, from inside the
  store one iteration earlier — already-written versus about-to-be-written is the line ADR-0042 draws.
  Both are isolated from the ADR-0049 **source** proof, which at the relevant iteration reads a slot
  the legs never touch. **Mutation record:** the width destination re-proof removed → leg K (3 checks);
  the split one removed → leg L (2 checks); both → 5. **Leg K sets band 2's width explicitly**, and
  that is not decoration: at the shared fixture's values `nw[1]` equalled `wd[1]` and the k = 1 store
  was elided, which made one of its checks vacuously true under the mutation — measured, then fixed.
  Both legs use a **non-notifying** probe (`WriteFromInsideAStoreQuietly`): the notifying one takes the
  target's listener lock while the source's is held, and leg L must poke the same parameter pair as
  leg C in the opposite direction, which gave ThreadSanitizer a lock-order cycle. Removing the second
  lock was preferred to adding a second `deadlock:` suppression.

* **State test 84 — a band move derives its origins from the record it proved** (ADR-0051, applied
  again). Honest scope in its own header and repeated here: **this test cannot fail on the defect it
  accompanies.** That defect lives between `mouseDrag`'s ownership gate and `beginBandMove`'s
  seeding, a stretch containing `plot()` and three scalar assignments — no store, so no dispatch, so
  nothing single-threaded can be injected into it. `--band-move-adopt-probe` is what reaches it. What
  the test pins is the contract the fix must not have changed: leg A, the move is **reversible** —
  bring the cursor back to the press point and every split returns to where the press found it, which
  is a direct assertion that `dragOrigX` still holds the PRESS's row; legs B and C, a foreign width
  and a foreign split change during the move each still void the gesture (the width half is the one
  the pre-fix re-stamp disarmed outright, because `writeCrossovers` proves splits and nothing else);
  leg D, the positive control that an undisturbed move keeps committing. **A first draft of leg A
  asserted the wrong contract and is recorded in the header rather than quietly replaced** — it
  claimed a rigid pixel translation leaves the two edges' frequency ratio invariant, which it does
  not (10.000 → 9.357), because the three split parameters have their own ranges and quantisation.
  **Mutation record:** reverting `beginBandMove`'s `seedDragOrigins()` to `captureDragOrigins()`
  leaves all 2860 checks green *and reports leg A's frequencies to the digit* — which is the
  inertness claim measured rather than argued. The probe is the coverage.

* **`--band-move-adopt-probe` — a foreign write taken INTO the ownership record.** Distinct
  instrument from `--band-move-probe`, which drives `mbBands` and cannot see a value-half defect. The
  lane writes `mbWidthHigh` **once** per iteration, timed by a spin-fence sweep, because a band move
  never writes a width so any width change during one is unambiguously foreign — and because a
  *continuous* lane leaves the record stale again by the next event, which makes both builds abort
  and measures nothing. `before 148 / 18000, after 0 / 18000`, one second either way. Its control
  line must print *late crossover stores SEEN* or it aborts. Two aiming mistakes are recorded in its
  header because both changed the answer: pointing the detector at `freqP[1]` while pressing band 0's
  solo button (a band-0 move never moves `freqP[1]`), and releasing the lane *after* `mouseDown` (a
  blocked thread's wakeup latency alone carried the write past all of drag event 1). The reading is
  load-sensitive — the same instrument measured 4 / 1200 on a box busy with another build — so a
  small total is not evidence of a small defect, though a non-zero one is always a real adoption.

* **State test 83 — a cancellation closes each open gesture exactly once** (ADR-0050, amended). The
  reachable half of the reentrant double-close class ADR-0050 escalated for three sites and closed
  for one. Unlike State tests 81 and 82 this one CAN fail on its own defect, because `endGesture` is
  `endChangeGesture()` — a synchronous listener dispatch — so a real
  `AudioProcessorParameter::Listener` re-entering `cancelActiveDrag` from the close it is watching
  reproduces the production path (a host pumping the message loop, reaching the editor's stuck-drag
  reconcile, whose predicate reads the MOUSE and not `gestureBands`). Leg A a split drag, leg B a
  width drag, leg C a band move whose pin is closed through `endBandMove`; each counted **2** closes
  before the fix. Leg D is the control: an uninterrupted cancellation still closes exactly once, so
  clearing the identifiers first cannot have made the function a no-op. **Mutation record, and the
  two sites are one ensemble:** reverting `cancelActiveDrag`'s clear alone fails legs A and B (2
  checks); reverting `endBandMove`'s alone fails **nothing**, because the first one's cheap exit
  stands in front of it; reverting **both** fails legs A, B and C (3 checks). A surviving single-line
  mutation at either site is therefore not evidence of a hole — the same shape `removeBand`'s count
  proof already carries.
  **Legs E and F (2026-09-10) take the same re-entry from the OPEN, during startup**, which is a
  different window and needed a different fixture. `beginBandMove` is the only function in the class
  that brackets two parameters, and its two `beginGesture` calls are two statements — the first
  dispatches, `mouseDrag` has already published `soloMovedBand = true`, and the nested
  `cancelActiveDrag` then ran `endBandMove()` over BOTH pins. Leg C could never see this: it presses
  the **last** band, whose move has one pin (`soloMoveRight == -1` at `b == N - 1`). Leg E presses a
  **middle** band — found by walking the solo lane and taking the second contiguous run of
  "Solo this band" rather than by hardcoded geometry — so both pins are live.
  **The fixture's ORDER is the production order, and an earlier draft had it backwards.** During a
  drag the button is genuinely down, so the editor's stuck-drag reconcile is inert (KI-013's round-4
  resolution gave that predicate the OS's real button state, which is what makes it so); the live one
  is `tick`'s `if (gestureIsStale()) cancelActiveDrag();`, whose gate is **false** on entry because
  `mouseDrag`'s first statement has just proved the record. So the leg's listener writes `mbFreqMid`
  to 6500 Hz **first** — that is what makes the gate true — and only then runs the reconcile's body.
  The direct `cancelActiveDrag()` stands in for `tick`, which a headless fixture cannot drive: it
  returns at `isShowing()` before the reconcile, the standing residual already recorded for the
  held-audition guard.
  One sequence, **four** assertions: no close ever arrives on the second pin while no open is
  outstanding (pre-fix: closed 1, opened 0); the raw argument to `onSoloPreview` is a single valid
  band bit, where the resumed handler computes `1 << soloPressBand` after the cancel set that to
  `-1` (pre-fix: `0x80000000`); the host's 6500 Hz split survives (pre-fix: written back to
  2000.0 Hz with the gesture count at −1); and an ordinary bracketed Width edit performed
  afterwards is still undoable. That fourth one is the consequence that outlasts the drag and it was
  missed by the first draft of this leg: JUCE walks `listeners` in **reverse**, and the processor
  registers itself at construction, so the whole nested cancellation runs — both its
  `endChangeGesture`s landing while `openGestures` is still 0, where they are no-ops — before the
  outer `beginChangeGesture` reaches the processor and takes the count to 1, which nothing can bring
  down. `pollUndoCoalesce` refuses to commit while that count is up, so pre-fix the later edit
  records no undo step at all. Leg F is the control — an uninterrupted band move still opens both pins
  exactly once and closes both exactly once, so a "fix" that merely stopped opening the second pin
  would fail it. **Mutation record:** removing `beginBandMove`'s claim fails leg E's four checks and
  nothing else; removing `cancelActiveDrag`'s decline fails those four **and** State test 79 leg E;
  removing `mouseUp`'s claim fails State test 79 leg E only. The three together are the
  orthogonality proof — each claiming site is measured on its own and neither subsumes the other.
  Degrading `gestureActionDepth` from a counter back to a set/clear flag kills **nothing**, and is
  recorded as unmeasured at the declaration rather than claimed.

* **State test 82 — the add target and its edges answer under one topology** (ADR-0048). Same honest
  scope as State test 81, stated in its own header: it CANNOT fail on the defect ADR-0048 fixes,
  because `bandAtX` and `bandAddTarget` are both pure reads with no dispatch between them and only
  another thread can put a count change in that window. What it pins is the CLAMP CONTRACT the fix
  must not have changed — leg A, a click high in the TOP band of a two-band layout adds a split near
  the click because that band's right edge is the plot edge; leg B, the same click inside the MIDDLE
  band of a three-band layout is clamped to that band's own right edge, which is the behaviour the
  racing case produced by accident and this one produces legitimately; leg C, the position the hover
  affordance offers is one the press accepts. **Mutation record:** reverting ADR-0048 (letting
  `bandAddTarget` read the count for itself again) leaves all 2814 checks green. The probe is the
  coverage.

* **State test 81 — the plan and the proof are one reading** (ADR-0047). Its honest scope is stated
  in its own header and repeated here: **this test cannot fail on the defect ADR-0047 fixes.** That
  defect lives between two pure reads of the same parameter, and pure reads dispatch nothing, so the
  window is reachable only from another thread — `--split-snapshot-probe` above is what reaches it.
  What the test pins is the pair of corners either side of the window, both of which the fix leaves
  exactly as they were: leg A, an automation write landing BEFORE the capture is part of the
  gesture's world and is not reverted (and the drag still moves the split the user grabbed); leg B,
  a write landing AFTER the capture makes the gesture refuse — it writes nothing at all; leg C, the
  control.

  **The guard behind leg B was established by mutation, not assumed.** The first draft of the test's
  comment credited the per-slot `ownsSplit` proof inside `writeCrossovers`. Disabling that proof
  fails State test 71 legs B and H and leaves leg B green; disabling the ADR-0038/0039 staleness gate
  at the top of `mouseDrag` fails leg B and two of State test 71's leg G checks. The gate owns it.

  **Mutation record, including the miss:** reverting ADR-0047 itself — `captureDragOrigins` back to
  two reads — leaves all 2804 checks green. That is the limit of the deterministic suite here and the
  whole reason the probe exists.

* **State test 80 — a wheel notch inside a held press belongs to that press** (ADR-0053; the entry
  it replaces is described below rather than deleted). Until 2026-09-12 this test was *"a wheel tick
  during a held drag finishes the press"*, and it pinned ADR-0041's Consequences line in three
  parts: the press was dead after the tick, the host change gesture closed AT the tick rather than at
  mouseUp, and the drag so far was committed as its OWN undo step. ADR-0053 reverses that consequence
  on maintainer instruction — a notch now ADDS to the value the press has produced, the press carries
  on FROM it, and the whole interaction is ONE undo step at the release — so all three assertions are
  inverted. **ADR-0041's DECISION is untouched and is what makes the replacement safe**: the new
  branches refresh nothing, so the rule that a refresh unable to bring every piece of state to the
  same sound refreshes none of it has nothing to refuse.

  **Leg A (Bandwidth) has four value checks and each catches a different failure**, which is the
  whole design: the drag must move the value at all (or the fixture is not driving a drag); the notch
  must move it (or it did nothing, which is what JUCE's own handler does while a button is held); the
  next drag event must still write (or the press was finished — the behaviour this test used to
  assert); and that write must NOT land back where the same cursor position put it BEFORE the notch
  (or the value was written without moving the anchor, which is ADR-0041's T1 defect arriving from
  the other direction, and the failure a naive implementation actually produces). Leg B is the
  uninterrupted control on its own processor; leg E is the same mechanism for a SPLIT press; leg F
  asserts that a SECOND notch after further drag accumulates too — task section 2's last clause,
  which an implementation that re-anchors only once would fail.

  **Leg E had to be rewritten before it measured anything**, and that is recorded rather than
  quietly fixed. Its first version compared the final split against the frequency the press started
  from (`200.0 Hz`), which a split drag cannot reproduce bit-for-bit through `freqToX`/`xToFreq` — so
  `! exactlyEqual` passed whether or not the notch had survived, and the mutation that drops
  `dragGrabDX` went **undetected**. It now takes a baseline with a drag event at the press x, puts
  the notch in, and drags to that same x again: with the grab offset unmoved the plan, the store and
  the read-back are identical, so the comparison is exact.

  **Leg C survived the inversion and its REASON did not.** Under ADR-0041 a notch during a held solo
  button SWALLOWED the click (`cancelActiveDrag` cleared `soloPressBand`). Under ADR-0053 the press
  is never cancelled — the notch turns it into a band move — so the release runs the move's branch
  and the toggle is not reached. The mask is `0x0` either way, and the leg's comment now says which
  mechanism it is pinning. **Leg D** keeps ADR-0052's rule with one check added that is only
  meaningful under the new rule: an ignored wheel event must make no EDIT either. That is not
  cosmetic — the threshold sits above the press branches precisely because below them `deltaY == 0`
  yields `sgn == -1` and the width branch would write `base - kWheelWidthMin`, a silent downward
  nudge on every sideways trackpad scroll.

* **State test 86 — a scroll is ONE undo step, and the next scroll of the same control extends it**
  (ADR-0053). Twenty legs across the knob family, the multiband display and the Settings bar. **A**:
  three notches on one knob, polled between each, are one step — one Undo returns the knob to the
  value before the whole scroll and there is no second step behind it. **B**: scroll, drag, scroll is
  THREE steps in that order, which is what section 5.3 means by another editing method starting a new
  one. **C**: two controls, two steps. **D** and **E**: the multiband split and bandwidth — these
  assert both that a multiband wheel edit is undoable **at all** (it was not before this round;
  KI-010's second path) and that a whole scroll of one is a single step. **F**: the Settings
  Persistence bar still records nothing, for a scroll or a drag — task section 4's stated exception.
  **G**: two gestures inside one poll period are nobody's scroll; it is the one leg in the suite that
  deliberately does **not** poll between two edits. **H**: a host automation write between two
  scrolls ends the chain. **I**: a host write from inside the notch's own gesture-open is left
  standing — a window that did not exist before this round, because the multiband wheel opened no
  gesture at all. **J**: a reentrant `cancelActiveDrag` from inside that same dispatch changes
  nothing (ADR-0050's guard, for the burst). **K**: a double-click reset is its own step. **L**: an
  EMPTY click between two notches -- a press and a release with no movement and no poll between them,
  so its close shares a batch with the next notch -- does not split the scroll into two steps. **M**: a
  burst that part-wrote and then aborted is a step of its own rather than an extension of the scroll
  before it. **N**: a drag that RETURNS to the value it started from still ends the chain — the
  round-11 finding; the poll records the chain's name only where it records a step, and a round trip
  records none. **O**: a host write landing in the commit window does not let the batch extend the
  scroll before it. **P**: the guard on N — two notches of the SAME scroll inside one poll period
  also edit and net zero, and that batch must keep its chain or one continuous scroll becomes two
  undo steps. **Q**: a notch that can write nothing opens no host change gesture, at a split's
  travel limit and at a bandwidth rail, with the control that a notch which CAN move still brackets
  exactly one. **R**: a blocked in-press notch does not ENGAGE the width drag the 3 px threshold has
  not — and it opens with a control, because the first version of this leg pressed at the lane's
  middle where no width drag is latched at all and therefore passed against the very mutation it
  exists to kill (M34, caught by re-running the sweep rather than by reading it). A width press is
  latched only within 8 px of the band's width LINE, which at width 2.0 sits at the top of the
  lane; the leg sweeps for the "Band width" tooltip to find it, and its control drags TWICE,
  because the first drag past the 3 px threshold only arms the drag and anchors it where it armed.
  **S**: the other side of O's window — a host write arriving BEFORE the next notch's gesture
  opens, which a close-time measurement cannot see. **T**: a scroll taken immediately after an Undo
  is still ONE step — the guard on the foreign-write rule, and the defect this round's own
  adversarial verification found IN ITS OWN FIX.

  **Legs N, O, P and S are one rule read four ways**, and each of the four is a separate mutation
  (M26-M29). The rule is that a step belongs to a scroll only if the batch that asked for it holds
  nothing else: not another editing method (N), not a foreign write from either side of the commit
  window (O, S) — and that "anything else" is judged by the batch's NAME rather than by the
  signature moving, which is what keeps P's same-control pair merging as one scroll.

  **Leg T is the one this round did not think to write, and it is the reason the round's own fix
  was verified adversarially rather than only tested.** Every program state jump -- Undo, Redo, a
  preset load, an A/B switch -- polls FIRST and applies its parameters AFTER, and applying them
  notifies the host, so the sound generation advances once per parameter with no poll behind it.
  The foreign-write test therefore read a generation stale by N and called the FIRST notch after an
  Undo somebody else's write: unnamed, so the notch after it started a second undo step. The leg is
  deterministic because it does not poll between the Undo and the notch; in a host the 24 Hz tick
  usually lands in that gap and hides it, which is exactly the kind of defect a suite that polls
  tidily between every step will never see.

  **Legs Q and R need a listener, not a value**, because what they assert is invisible in every
  value the plug-in holds: an empty `beginChangeGesture`/`endChangeGesture` pair moves nothing,
  records no undo step and changes no signature — it is a touch/latch punch-in and nothing else.
  `CountGestures` is the host's own view of the parameter, and the legs assert `opens == 0` with the
  value unchanged. Each also carries its positive control (a notch that CAN move still brackets
  exactly one gesture), so a fix that simply stopped opening gestures would fail them.

  **Legs I, J and M are three different orderings of the same question**, and only the third can
  discriminate the store-result half of the naming rule. I and J reach their refusal through a host
  write made from inside the gesture-OPEN, and `juce::ListenerList` calls listeners in reverse order of
  registration -- the processor registers in its constructor, the probe with `addListener` -- so that
  write always lands BEFORE the coalescer samples the sound generation, and the empty-gesture test
  alone already declines to name the burst. M lands its write inside the burst's own FIRST store
  instead, which is reachable single-threaded because `writeCrossovers` proves every split in the row
  and not only the ones it moves: the generation has moved, the transaction has failed, and the burst's
  own result is the only thing left that can tell the two apart. Legs I and J each also assert the
  outcome (one Undo stops at the value the previous scroll ended on) so that a regression in EITHER
  half is visible, not just in the one they can discriminate.

  **Leg K is a measurement that contradicted its own premise, kept for that reason.** JUCE delivers
  `mouseDoubleClick` from `internalMouseUp` AFTER `mouseUp`, so the drag gesture the second press
  opened is already closed when `Knob::doReset` runs and its `setValue` reaches the parameter with no
  gesture of its own — the KI-010 shape, and the obvious reading says the reset cannot be undoable.
  It is. The second press's gesture brackets no VALUE change, so its close leaves a commit pending
  with the signature unchanged; the reset moves the value before the next poll, and that poll finds
  both. The reset rides the press's own empty gesture. Reliable — the two are consecutive
  message-thread callbacks and the poll is on a 24 Hz timer — but a coincidence of ordering rather
  than a bracket, which is why it is pinned rather than left to be rediscovered.

  **Two fixture constraints this test had to learn, both recorded in it.** JUCE's slider wheel
  handler DEDUPES on the event time, so every synthetic notch is stamped a few milliseconds on or
  exactly one of three lands. And the imager's scroll LATCH survives a press, a release and a
  `cancelActiveDrag` — only a pointer move of more than 3 px, a `mouseExit` or a topology change
  drops it — so each multiband leg moves the pointer to its own target first, or it inherits the
  previous leg's latch and edits the previous leg's control. Leg J failed for exactly that reason
  before the hover was added.

* **State test 87 — holding a band's solo button and scrolling moves the band** (ADR-0053, task
  section 7). **A**: with the button held, a notch moves BOTH of a middle band's edge splits and does
  not touch its width. **B** is the control the change would otherwise break: with no button held the
  wheel still edits that band's Bandwidth and moves no split. **C**: drag and notch accumulate, and
  the drag carries on from the notched position — its last check is the one that fails if the notch
  writes the splits without moving `bandAnchorX`, because the cursor returns to the press point and
  `moveBand` puts the band back exactly where it started. **D**: the whole held-solo interaction is
  one undo step, with exactly one change gesture on the band's left edge.

  **Leg E is ADR-0052 applied to this round's own new branch, and it is the defect the round's own
  adversarial pass found.** At ONE band there is no edge split: `beginBandMove` leaves both pins at
  `-1` and `moveBand` returns at `M <= 0` having written nothing and opened nothing, so the notch
  performs no edit — yet the first implementation converted the press into a "move" regardless, and
  the release then took the move's branch instead of the toggle's and swallowed the solo click for
  no gain whatsoever.

  **Leg F is the same rule where a user actually reaches it** (round 11). Leg E's case needs a
  one-band layout; this one is an ordinary four-band layout with the band parked against the end of
  its travel, which is what happens when somebody scrolls a band to the edge and keeps scrolling.
  The clamp returns the translation the band already has, so nothing is written — but the press was
  converted, the release took the move branch, and the click was swallowed: measured as *"it
  swallowed the click: mask 0x0 where the uninterrupted press gives 0x2"*. The leg parks the band
  with one over-large notch inside a press of its own, RE-FINDS the solo button (the lane is laid
  out from the splits, so the button moved with the band), and then measures the blocked press:
  splits unchanged, `CountGestures.opens == 0` on the left edge split, and the solo mask equal to
  what an uninterrupted press produces.

* **Round 14's own legs, and what each of them is the only witness to.** **86 leg Y** is the
  canonical sequence ADR-0008's amendment is written against — *A, then the user's edit to B, then
  the host's automation to C* — and it asserts BOTH endpoints: Undo gives A, Redo gives B. It is the
  only leg that can see a Redo destination redefined by automation, because every other undo leg
  either has no automation after the step or asserts only the near endpoint. **86 leg D2** is the
  only leg in which a multiband split is scrolled far enough to PUSH its neighbour: leg D's own
  fixture never packs (three notches of 0.4 x 28 px against a decade of separation), so leg D would
  pass whether or not the pushed neighbour is in the step, and the guarantee its message names would
  be gone with nothing to notice. **88 leg M** is the only observable in the suite that can see a
  value published and overwritten INSIDE one `mouseDrag` call: every other leg samples between whole
  events or counts undo steps, and both are blind to a write sequence. It uses a processor-level
  `juce::AudioProcessorListener` rather than a parameter listener, because JUCE walks a parameter's
  own listener list in reverse registration order — a listener a test adds is called BEFORE the APVTS
  adapter that stores the DSP atomic, and would read the previous value. **88 leg N** re-tested a
  documented limitation instead of re-reading it: KI-010 said a typed value creates no undo step, and
  it does (one gesture open, one close, one Undo returns it). The entry was closed and the manual
  corrected.

* **Round 15's legs — the reset's own spread.** **86 leg Z** is the only leg that drives a RESET far
  enough to push a neighbour, and the only one that asserts a reset's Undo AND Redo over the whole
  split row. Its fixture is chosen so one Alt-click walks all three splits: split 0 parked at 50 Hz,
  far below its 180 Hz default, with the other two packed at 200 and 280 Hz just above that default,
  so restoring split 0 pushes both of them — while split 0's own handle stays 100+ px clear of them,
  which is what makes it findable by the tooltip scan at all (the grab radius is 7 px). Leg D2 cannot
  stand in for it: the wheel makes every one of its stores inside one open gesture, which is exactly
  the case that was already right. **86 leg Z2** holds the other half of the same rule — a spread
  store an authoritative write REFUSED is not in the step, so one Undo takes back the reset and
  leaves that write standing. **86 leg Z3** is the typed-value commit, which reaches the same
  `spreadSplits` by a different door. **86 leg Z4** is the ADD, whose `setParam` writes sit in the
  same position (inside the batch `setSoloMask` opens, outside every bracket) and whose declaration
  had NO coverage at all before this round — mutation M57 survived the entire suite at `ef6d4f0`.
  `removeBand` has the identical shape and is covered by the same declaration; the leg drives the
  add because the add affordance is findable from the tooltip and the delete x is not (`getTooltip`
  asks `deleteHit` about the LIVE mouse position, which a synthetic event does not move).

  **Leg Z asserts its Redo on the RENDERED grid, and that is not a tolerance.** `storeOwned` leaves a
  parameter holding what it read back — one `convertTo0to1 (convertFrom0to1 (.))` from the store's
  own input — and that map is not idempotent on a log-skewed frequency range, so a live split can sit
  one more round trip off the grid `soundSignature` and the poll's move test both use. Redo writes
  the recorded value back and the parameter re-renders it onto the grid: measured
  `0.421038747 -> 0.421038717` on split 2, 3e-8 normalised. Comparing plain Hz exactly there would
  assert a property the parameter itself does not have; `renderedOf` compares the rendered values
  EXACTLY, which is the property that matters. Recording the rendered endpoints in the poll instead
  was tried and changed nothing measurable, so it was not kept.

* **Round 16's legs — the topology stores, and the history cap.** **86 leg Z5** is the only leg in
  which a host answers a topology store's OWN dispatch and the transaction carries on: `addBandAt`
  proves slot *i* before storing slot *i* and never again, so the store is replaced and nothing
  downstream can see it. It is written on **split 1, not split 0**, and that is the whole reason it
  is a `setParam` leg rather than a re-run of an accepted residual: the click that adds a band
  returns index 0 and `mouseDown` opens a change gesture on `freqP[0]` for the drag that may follow,
  which declares split 0 by GESTURE whatever its store did. Split 1 gets no gesture in an add, so
  `setParam`'s declaration is the only thing that can own it. **86 leg Z6** is the same probe through
  `removeBand`, pressed and released on `deleteBox(0)` — the coordinates State test 69 established —
  which opens no gesture on any split either. **State test 89** drives 130 A/B Copies and then counts
  the Undos the slot will actually perform, which is the only thing a user can see and the only thing
  the cap is for; each Copy carries its own Drive value, so the test can say WHICH entries survived
  rather than only how many, and it checks the redo side across the same boundary.

* **Round 17 — State test 90, and why it drives the parameters directly.** The endpoint rules are
  processor bookkeeping, so this test opens and closes change gestures on the parameter itself
  (`beginChangeGesture` / `setValueNotifyingHost` / `endChangeGesture`) rather than through the
  editor. That is exactly what JUCE's parameter attachments do for every knob, slider, value box,
  button and combo — the dominant declaration path, and the one with no `beginChangeGesture` call
  site anywhere in `src/` — and it is the only way to place a host write at an EXACT instant between
  two gestures. A gesture-less `setValueNotifyingHost` is host automation by the only definition the
  coalescer has.

  **Leg A** is the reported case: Drive by the user, automation on Drive, then a Width edit, all
  before one 24 Hz poll. **Leg B** is the same parameter twice with automation between, which
  distinguishes "before is the FIRST ownership" from "before is the last gesture's start".
  **Leg C** is a parameter the batch never owned. **Leg D** is the empty press — a click that starts
  no drag — landing after a host write, which is the face round 12 tried to fix with a push gate.
  **Leg E** is three parameters at once, including one the user first takes AFTER automation moved
  it, which is the only leg that can see a `before` taken at the batch's open. **Leg F** re-asserts
  the completed-step `A -> B -> C / Undo A / Redo B` sequence so the round cannot quietly trade one
  guarantee for the other. Legs B, C and F passed at `85b91f9` and are controls, not regressions;
  legs A, D and E failed there.

* **M65 SURVIVED its first run, and leg Z7 exists because of it.** The rule it attacks — a store that
  declared its own endpoint is not second-guessed by the live read at its gesture's close — had no
  observable in the suite, because no leg placed a host write in the one window where the two can
  disagree: after the drag's final `storeOwned` has installed AND PROVED its value, and before that
  same split's gesture closes. `storeOwned`'s read-back cannot see that write; it lands after the
  store returned. Leg Z7 reaches it by registering a probe on the split's own parameter that fires on
  the gesture CLOSE — JUCE walks a parameter's listeners in REVERSE registration order, so a listener
  the test adds runs before the processor's handler and its write is already in place when the close
  reads. Recorded rather than quietly fixed: a mutation that survives is the only routine thing that
  finds a rule nothing was watching, and this is the second round running in which one did.

  The probe REUSES `WriteFromInsideAGestureOpen` with an `onClose` flag rather than adding a new
  type, deliberately: `tests/tsan-suppressions.txt` carries `deadlock:WriteFromInsideAGestureOpen`
  because writing a parameter from inside a gesture dispatch re-enters JUCE's listener lock, and the
  CI gate asserts every entry in that file is matched — a second, differently named probe of the
  identical shape would need a second entry for no gain.

* **Round 18 — M65's final disposition, and it is not the one round 17 recorded.** Round 17 reported
  M65 as a survivor closed by leg Z7. Re-run at the round-18 head it is **KILLED, with seven failing
  checks**: leg Z7's two, plus five in the new State test 91, which reaches the same rule through the
  JUCE attachment path instead of a declaring store. The classification "survivor" belonged to the
  suite as it stood before leg Z7 existed and must not be carried forward — it is recorded here as
  killed, by measurement, on the current suite.

* **Round 18 — State test 91, and why it drives real controls where State test 90 drives
  parameters.** State test 90 establishes the endpoint RULES by calling
  `beginChangeGesture` / `setValueNotifyingHost` / `endChangeGesture` directly, which is exactly what
  a JUCE attachment does — but it can only place host automation BETWEEN gestures. The window this
  round is about is INSIDE one, so every leg of State test 91 builds a real editor and drives a real
  attachment-backed knob with synthetic mouse and wheel events. Two instants are used deliberately,
  because different code reaches them: a bare `setValueNotifyingHost` interposed between the last
  `mouseDrag` and `mouseUp` (a whole message-loop turn wide — what a DAW's automation lane does), and
  `WriteFromInsideAGestureOpen` with `onClose`, which fires from inside the `endChangeGesture`
  dispatch itself.

  | Leg | What it pins | At `8b136fa` |
  |---|---|---|
  | A | the reported case at the tightest instant — the host answers the gesture close | **failed** |
  | B | three user writes, then automation, then the close: `after` is the LAST user value | **failed** |
  | C | automation BETWEEN two user writes: the later user write is the endpoint | passed (control) |
  | D | the ordinary instant — automation between the last `mouseDrag` and `mouseUp` | **failed** |
  | E | two parameters in one batch, automation on one: endpoints stay independent | **failed** |
  | F | sequential gestures in one batch — the round-17 guarantee | passed (control) |
  | G | the standalone wheel, plus ADR-0053 chain extension and termination | **failed** |
  | H | a host write REENTRANT inside the user's own store | passed (control) |
  | I | a gesture-less UI write states no endpoint | passed (control) |
  | J | ...and cannot become a later empty press's endpoint | passed (control) |

  Leg G's first version passed against the defect and is recorded rather than quietly fixed: it took
  two notches, and the second notch's own close overwrote the first one's stolen endpoint. It now
  measures one notch in isolation first, and the chain assertions follow separately.

* **Round 21 — State test 94, and the leg that found a hole in the fix it was written to defend.**
  Two findings, one test. Legs **F** and **G** are the deadlock; legs **A** and **H2** are the bare
  imager stores.

  **Legs F and G build a lock cycle out of two real threads rather than asserting about one.**
  `seams.insideSoundReplacement` parks a host thread inside `applySoundTree`'s write loop WITH the
  replacement lock held; `HostSeat`, which sits behind `finalListener` where a wrapper sits, polls
  from inside `endChangeGesture` with the parameter's `listenerLock` held. What is measured is the
  elapsed time of the nested poll: **0 ms** on the fixed tree, ~4.4 s under M84/M85/M86, against a
  replacement held open for 4000 ms. The seam's wait is BOUNDED on purpose — a build carrying the
  cycle reports a slow poll and fails the check instead of hanging the suite, which is the same
  rule State test 27 leg ER-STATE-14 follows.

  **Leg G exists because the first version of the fix was incomplete and nothing else said so.**
  Leg F covers the poll body's acquisition, which is the one the review finding cites. The drain has
  two more — the restore tail's sound re-install and `syncCommitted`'s baseline snapshot at the end
  of that same tail — and the first commit gated only the first of those. Leg G, which puts a
  restore in the cell before parking the replacement, measured **4366 ms**. That is the whole reason
  a second leg was written rather than one: a cited line is where a reviewer looked, not the extent
  of the defect.

  **The first attempt at the fix hung the suite, and the measurement is what rejected it.** One
  try-lock around the whole timer tick is the obvious shape and it is wrong: the adoption calls out
  to the host from inside itself (a restored Oversampling delivers the reported latency
  synchronously, and `AudioProcessorListener`s run on this thread while it does), so holding the
  replacement lock across it is the same inversion pointing the other way. State test 27 spun at
  99% CPU in ER-STATE-14 for three minutes until it was killed. Recorded because the suite caught a
  threading change that reasoning had approved.

  **Legs A and H2 are the bare stores, and leg H is a control that says so.** A drives a width-line
  double click (`resetParam`) with the host answering the store's own write re-entrantly; H2 does
  the same on the solo chip (`setSoloMask`). Both fail under M83 with Redo landing on the HOST's
  value — 1.6400 for the width, mask 2.0000 for the solo — which is the reported defect reproduced.
  Leg H holds under M83 too and is labelled a control in its own comment: a batch has only ever
  owned the parameters whose gesture it opened, so a host's concurrent Drive write was never going
  to be in that step. Leg C is a control as well — the same reset with nothing answering it, which
  must stay an ordinary undoable action whose Redo destination is the default.

  **Legs A and C mis-targeted on their first run, and the code was right.** At two bands the lane
  midpoint is the SPLIT HANDLE, so `mouseDoubleClick` resolved a handle and called `resetCrossover`;
  `resetParam` was never reached and the legs failed for a reason that had nothing to do with the
  fix. They now run on a one-band layout. Recorded for the same reason round 20 recorded its two:
  a leg that reaches no branch proves nothing, and only its own failure said so.

  **Two mutations SURVIVE, and neither is claimed away.** M87 removes the `committedNeedsResync`
  repair at the top of `pollUndoCoalesceAdopted`. The line is not dead — it is reached when a
  timer's adoption had to defer the baseline snapshot, the next door's drain finds the cell empty
  because the newer restore has announced and installed but not yet handed over, and that door's
  body then takes the gesture branch and pushes. ~~No pair of seams in this suite can place a thread
  in that window, so there is no leg for it~~ and the mutation stands unkilled rather than recorded as
  equivalent. M88 reverts `PluginEditor.cpp`'s 24 Hz tick to the blocking door; ~~the suite drives the
  poll directly, so no leg observes which door the editor picks, and that one line is covered by
  inspection only.~~

  **SUPERSEDED BY ROUND 23 — both struck sentences were about the HARNESS and both were wrong.** The
  window M87 needs is reached through `seams.afterRestoreTake`, and the door M88 changes is driven
  through `juce::Timer::callPendingTimersSynchronously`. State test 97 kills both. The paragraph is
  kept because the REACHABILITY it establishes for M87 — which interleaving makes the line live — is
  still the right description of the defect, and because a survivor recorded as a survivor rather
  than argued away as equivalent is what made the round-23 leg findable.


* **Round 22 — State test 95, and two more legs on tests 88 and 94.**

  **State test 95 (`a restore is consumed only when its sound can go with it`, ADR-0036 §27)** forces
  three states rather than racing them, and needed a NEW SEAM to do it. The contender for
  `soundReplacement` that makes the defect reachable is not another restore — a restore announces its
  generation before it installs, so the adoption's guard is false against it and skipping really is
  the same answer as waiting. It is a NON-ANNOUNCING holder: `copyStateWithRawValues`, the durable
  capture behind every save, reached on a host thread through `getStateInformation` → `writeState`.
  `seams.insideDurableCapture` fires inside it, with the lock held, on whatever thread took it — so a
  harness can park exactly that holder. It fires very often (every message-thread A/B slot, undo step
  and baseline reaches the same function), so a leg must filter by thread; its contract is otherwise
  `insideSoundReplacement`'s, and a harness must never join a thread performing a replacement or a
  durable capture of its own.

  The leg then: parks the pending restore between its install and its handoff
  (`seams.afterRestoreSoundApplied`) and runs an A/B switch in that window, so its sound is stale and
  its adoption genuinely owes a re-install; parks a host-thread save inside the durable capture; and
  runs the timer door. The door returns in **0 ms** and publishes nothing, and the next door adopts
  the restore whole — same sound, same metadata, byte-identical save. M89 restores round 21's shape
  and three checks fail.

  **State test 94 leg J** (`a reset with nothing to reset is not an edit`, ADR-0052, R853-864) asserts
  that ADR's Decision verbatim on the imager's width reset: no gesture, no write, no sweep, no undo
  entry. It drives the width to the value a reset would install and then double-clicks the line.
  Under M90 three of its four checks fail; the fourth — no undo entry — holds under the mutation too,
  because no entry was reachable on the round-21 head either (entries are built only from owned
  parameters whose rendered endpoints DIFFER, and push/extend are gated on a non-empty edit list).
  The leg asserts it anyway rather than dropping it: it is what the ADR's Decision says, and a check
  that is true for a reason elsewhere in the code is still a check that fails if that reason goes.

  **State test 94 leg L** covers the two resets that bracket their own gesture (`resetCrossover`,
  `commitFreqEditor`), whose `ok = (i < M)` arm leaves the gesture open around no store at all when a
  host lane drops Bands inside the gesture open — `M` is re-read after `beginChangeGesture`, which
  dispatches.

  **ROUND 22 WROTE THIS LEG BLIND, AND ROUND 23 FIXED IT.** As written, the leg measured no undo step
  and mutation **M93** — which removes the refusal the leg exists for — measured no undo step either,
  so M93 was recorded as a survivor whose blocking rule "was not isolated". The rule was the leg's own
  probe. JUCE dispatches a parameter's listeners in **reverse registration order**
  (`juce_AudioProcessorParameter.cpp:80`, `:103`, `:115` all walk
  `for (int i = listeners.size(); --i >= 0;)`), and a test registers its probe AFTER the processor
  has registered its own. The probe was armed on the gesture OPEN, so it ran BEFORE
  `AnamorphAudioProcessor::parameterGestureChanged` seeded the batch: the host's 900 Hz became the
  step's `before`, and a close-time live read of the same 900 Hz cannot disagree with it. Nothing was
  shutting the window; the leg could not see it.

  The band drop still belongs on the OPEN — it is what makes `ok = (i < M)` false and voids the store
  — but the AUTOMATION now lands at the CLOSE, through the new `WriteOnGestureClose` probe, where the
  live read is the first thing to see it. **Measured both ways:** with the refusal, `"a step was
  recorded: no"`; under M93, `"a step was recorded: yes"` and the Redo check fails. M93 is KILLED and
  the refusal at `resetCrossover` is load-bearing after all.

  The general lesson, worth more than the leg: in this harness the instant a probe fires is chosen by
  JUCE's listener order, not by the order the test reads in. A probe on the OPEN runs before the
  processor's bookkeeping; a probe on the CLOSE runs before the processor's close logic. Both are
  useful and they measure different windows.

  **State test 94 leg K and State test 88 leg O** (RISK-012's empty press) are the same measurement on
  the imager's width line and on a knob: press, host automation moves that parameter INSIDE the press,
  release. Exactly one gesture is bracketed, the host's value is live afterwards, and NO step is
  recorded. Leg O carries its own control — a press that DOES move the knob is still one undoable step
  whose Redo restores the user's own value — because the fix is a refusal, and a refusal stated too
  widely would silently delete real steps. M91 and M92 each fail exactly their own leg.


* **Round 23 — State test 96, and the probe that changed what leg L can see.**

  **State test 96 (`Anamorph's own bare brackets declare their endpoint`, R1117-1119, ADR-0008)**
  exists because the review finding it answers described a path that does not exist. The reported
  scenario was a generic HOST editor opening a gesture, and no JUCE wrapper can:
  `grep -rnE '(\.|->)(begin|end)ChangeGesture' build/_deps/juce-src/modules/juce_audio_plugin_client/`
  returns **zero** across VST3, AU, AUv3, AAX, LV2, VST2, Standalone and Unity, and all 14
  "ChangeGesture" hits there are the OUTBOUND `audioProcessorParameterChangeGestureBegin/End`
  overrides. The defect underneath it is real and is first-party:
  - **leg A** drives `applyAutoGain` — the editor's Apply Gain button, the last bare bracket in the
    tree — with a host lane answering its own `setValueNotifyingHost` re-entrantly. Before the fix:
    `Undo -> 6.0000, Redo -> -11.5000`, the host's value standing as the user's Redo destination.
  - **leg B** is the control that keeps leg A honest: an uninterrupted Apply is still one undoable
    user step whose Redo restores what Apply produced.
  - **leg C** drives a `Knob` reset whose ADR-0052 guard answered on a stale slider. It stages the
    disagreement the guard cannot see — write the parameter onto its default WITHOUT notifying, so
    `ParameterAttachment` never hears it and the slider keeps its old value — then Alt-clicks, with
    the host write landing at the gesture CLOSE.

  **Both defects were reproduced before either was fixed**, which is the only reason the legs can be
  trusted: the suite went 3485 checks / 2 failures on the unfixed tree, and the two failures were
  exactly leg A's and leg C's Redo assertions.

  Mutations **M94** (Apply Gain back to a bare bracket) and **M95** (the Knob resets state no
  refusal) are each killed by exactly their own leg and nothing else.

  **`WriteOnGestureClose`** is new and is the round's most reusable piece. See the leg L narrative
  above for why the instant a probe fires is decided by JUCE's reverse listener dispatch order rather
  than by where the test reads; a probe on the OPEN and a probe on the CLOSE measure different
  windows, and round 22 used the wrong one.

* **Round 30 — State tests 106, 107 and 108: the mapping a notch lands in, the press that owns it,
  and the hand that is holding the button.**

  **State test 106 — a notch inside a velocity drag** (`src/PluginEditor.h:R822-828`). Four legs,
  each one of them arithmetic rather than "the wheel changed something":

  | Leg | What it does | What it proves |
  |---|---|---|
  | A | the same drag with and without the swap modifier | the modifier really selects a DIFFERENT mapping, so the rest of the test is about the branch it claims to be about |
  | B | a clean velocity run with no wheel at all | the expectation the reproduction is compared against, measured rather than assumed |
  | C | the reported sequence: velocity drag to a known value, one notch, one more drag event | `0.0042 -> notch -> 0.1542 -> next drag 0.1558`, expected `0.1558`, error `+0.0000` — the drag resumes from the WHEEL-PRODUCED value |
  | D | climb to 0.8, wheel back to 0.0, then a long climb | no ceiling and no stale baseline: one more event gives 0.2000 and the travel reaches 1.0000 |

  **What State test 106 found on its first sanitized run.** It is the first test in this repository
  ever to drag a knob with the velocity-swap modifier held, and `-fsanitize=float-divide-by-zero`
  fired immediately at juce_Slider.cpp:929: `sliderRegionSize` is **0 for every rotary slider**,
  because `juce::Slider`'s constructor lays the control out while the style is still the default
  `LinearHorizontal`. The division is JUCE's, its IEEE result (`+inf`) is JUCE's intended branch, and
  the disposition is a second section in `scripts/ubsan-ignorelist.txt` — one sub-check, one FILE
  rather than the tree — verified in both directions as that file requires: with the entry the run is
  clean, and with a `1.0 / 0.0` seeded into `tests/state_tests.cpp` it still fails.

  **State test 107 — an ownerless press still owns the wheel** (`src/gui/SpectrumImager.cpp:R3302-3304`).
  Eight legs, and **every one carries a positive control**, because *"nothing moved"* is the easiest
  assertion in the world to pass against a fixture that has quietly stopped delivering events.

  | Leg | The press | What it proves |
  |---|---|---|
  | A | an Alt-click reset, held, pointer on ANOTHER knob and then on the reset knob itself | neither moves, and no host change gesture opens on the pointed parameter |
  | B | a held button with nothing claimed at all | no knob and no display movement, and nothing became undoable |
  | C | an **Alt** press on the display's blank area (a plain one latches `dragBand` and IS a width drag) | the display does not move and the pointed knob does not either |
  | D | a real drag | the wheel still reaches the press that owns it — the rule did not silence the case it exists to serve |
  | E | the §8 velocity matrix: {vertical, horizontal} × {pointer inside, pointer elsewhere} | four runs, the press takes every notch |
  | F | the Settings Persistence bar under a foreign press | a `juce::Slider` that is not a `Knob` obeys the same rule |
  | G | an Alt-click reset, then a drag | **a disproof kept as a regression**: the drag writes nothing, because `~ScopedDragNotification` has set `sliderBeingDragged = -1` and every store in `Pimpl::mouseDrag` is behind a test on it |
  | H | a value-box press the rotary-parent branch DECLINES (two clicks) | the second press that claims nothing is silenced too |

  **State test 108 — one press per pointing device** (`src/gui/LookAndFeel.cpp:R16`). Driven through
  the register's own `WheelPointer` overloads rather than through the editor, and that is forced
  rather than chosen: nothing public creates a second `juce::MouseInputSource`
  (`MouseInputSourceList::addSource` is private and reached only from a peer, which a test-built
  editor does not have), so the device cannot be varied through a `MouseEvent`. Legs A–F drive the
  routing matrix with three distinct keys; leg G pins `wheelPointerOf` against the real source, which
  is the one inch the other legs cannot reach.

  **Mutation coverage (M156–M167).** M156 an ownerless press falls through again; M157 the pointer
  retargets an active press; M158 a declining press frees the wheel; M159 the notch goes through the
  normal drag span in the velocity branch too; M160 the velocity baseline is never updated; M161 the
  notch is applied on every later event; M162 the wheel ends the velocity drag; M163 the injection
  lands outside JUCE's own clamp; M164 the register is process-wide again; M165 an idle device clears
  every claim; M166 a release only reaches one device; M167 a press JUCE never saw still drags.
  **Eleven killed. M163 is EQUIVALENT and is recorded as such rather than as covered**:
  `handleVelocityDrag`'s next line clamps the same expression (juce_Slider.cpp:843-845) and
  `stopAtEnd` is true for every slider here, so no test can distinguish it; the `jlimit` is kept
  because the wrap branch two characters away would be distinguishable. **M167 survived its first
  run and that is how the round's own hypothesis was disproved** — the guard it removed changed no
  observable behaviour, so the guard was removed too, and leg G above is what stayed.

* **Round 43 — a preset file is ONE well-formed document, and every loader says so when it is not.**

  **State test 114** (ADR-0055). The acceptance test asked only whether the root was `<ANAMORPH>`,
  so everything else `juce::parseXML` tolerated came in with it. Six legs, each naming the
  measurement it came from on `0e32e65`:

  | Leg | What it drives | What it proves |
  |---|---|---|
  | A | two and three complete presets concatenated, in both orders | the reported case: the file loaded and applied the FIRST preset, because `parseDocumentElement` reads one element and never looks at the rest |
  | B | a valid preset followed by prose, by `<JUNK/>`, by raw binary — and by whitespace and a comment | the same mechanism with less ceremony, and the one trailing shape that is still legal, so the rule is a boundary rather than a blanket |
  | C | eleven malformed documents inside a correct root | each was ACCEPTED by being silently ignored, which is what made them dangerous: the document said two things and the loader picked one |
  | D | 5 000 levels of nesting (twice — once plainly, once on a **512 KB** thread stack), one level past the depth cap, a recursive-entity `DOCTYPE` with an elapsed-time bound, a `SYSTEM` `DOCTYPE` with a real sibling file to read, and a file one byte past 256 KB | the three shapes that detonate INSIDE the parser, before the plug-in holds anything |
  | E | eleven preserved tolerances, including `raw`, `<ANAMORPH/>`, an unknown `id` and a malformed `value` | the risk of a round like this is refusing files that are FINE |
  | F | an absolute pick of a corrupt row, Next and Prev over it, and a row whose file has vanished | the list half: report and stay; step over; rescan a vanished row away; never touch the user's file |

  **Two legs are built so they cannot pass by accident.** The `DOCTYPE` leg asserts an ELAPSED
  TIME, because without the guard it does not fail — it never returns (a 220-byte file was still
  running after 60 s). The deep-nesting leg is run twice: once for the refusal, and once on a
  thread whose stack is **512 KB**, below the 1 MB size at which the crash was measured between
  2 500 and 3 000 levels. On that thread an unguarded parse of 5 000 levels has nowhere to go, which
  is exactly what the re-run of M206 below demonstrates.

  **State test 18 is rewritten and State test 35 is re-driven**, because this round changed what
  each was asserting. 18's value-less `<PARAM id="width"/>` is now a corrupt file rather than a
  tolerated one, so leg A asserts the refusal and that it moved nothing, leg B moves the
  "absent means default" claim onto the shape that is still legal (a preset that simply omits
  `width`), and leg C asserts the SESSION path still resolves the same node to the default — this
  round narrowed the preset boundary and nothing else. 35's refusal now travels through the
  ABSOLUTE door (`load(index)`, which is what the preset menu calls and what still refuses), since
  the editor's Next button no longer stops at an unreadable row; a new leg asserts that Next lands
  on a row that really loads and therefore ducks, without naming the landing row, because the folder
  this suite shares decides what follows.

  **Mutation coverage (M204-M217). Twelve killed, one equivalent with the proof in source, one
  survivor that is a bounded coverage gap.**

  Killed: **M204** remove the size cap, **M205** step over a `DOCTYPE` instead of refusing it,
  **M206** raise the depth cap to a million, **M207** allow a second top-level element, **M208**
  allow non-whitespace outside every element, **M210** allow a non-`PARAM` child, **M211** drop the
  `PARAM`-is-a-leaf rule, **M212** stop checking the attribute set, **M213** allow a duplicated
  `id`, **M214** make `step` stop at an unreadable row again, **M215** make a refused list load
  report success, **M216** stop rescanning a vanished row away.

  **M206 and M210 each survived the first pass, and both were coverage gaps rather than
  equivalences — they are recorded because the fix was to the TEST.** M206 survived because
  `<N>` is not a `PARAM`: with the cap raised, the deep file still failed the shape rule on a
  runner whose 8 MB stack survives 5 000 levels, so the leg proved the pair rather than the cap.
  The 512 KB-stack leg was added for it, and M206 now **kills the suite by segmentation fault** —
  the honest signal for a guard whose entire purpose is that the parser never runs. M210 survived
  because `<MALWARE payload="x"/>` also fails the attribute rule; `<NOTAPARAM id="width"
  value="0.5"/>` was added, which is a leaf with exactly `id` and `value` and a unique non-empty
  `id`, so the tag rule is the only thing left that can refuse it.

  **M209 IS EQUIVALENT, with the proof in JUCE's source.** It removes the text-element check.
  `XmlElement::createTextElement` builds its element with an EMPTY tag name
  (`juce_XmlElement.cpp:970-975`, and `isTextElement()` at `:918-921` is exactly
  `tagName.isEmpty()`) and gives it one attribute, `getJuceXmlTextContentAttributeName()`. So every
  text element is refused twice over without that line: `hasTagName ("PARAM")` is false, and its
  one attribute is named neither `id`, `value` nor `raw`. The check stays because it names the
  shape at the point the rule is about, and because it is the line that still reads correctly if the
  attribute set ever widens.

  **M217 SURVIVES, and it is a coverage gap this harness cannot close.** It deletes the editor's
  failure arm (`presetWarnTime = 1.5`). That arm is reached from the preset MENU and from
  `Load Preset…`, and a headless harness can click neither — a `PopupMenu` result and an OS file
  chooser are both outside it. The ‹ › buttons ARE clickable and are driven by State test 35, but
  they can no longer produce a failure to show: `step` fails only when nothing in the whole list
  loads, and the ten factory rows always do. What is covered is the decision the arm consumes:
  M215 proves the refused load reports `false` and that the completion is called exactly once. The
  uncovered statement is one assignment. Recorded rather than papered over, in the same way M15 and
  M189 are.

* **Round 52 — the depth cap now enforces the depth definition the repository already had.** A
  review found the shared walk one level short of its own limit: it advanced `depth` on an opening
  tag and skipped a self-closing one entirely, so
  `<a><b><c><d><e><f><g><h><leaf/></h></g></f></e></d></c></b></a>` — **nine** elements deep — passed
  a cap of eight. **No configured value moved and no second definition was written**: ADR-0055 calls
  a preset whose deepest element is the self-closing `PARAM` *"nested exactly two deep"*, ADR-0056
  calls a session three, and the `--risk014-probe census` walk returns `d + 1` at every element
  including childless ones. All three count the leaf; only the scan did not. **State test 116 leg
  A2** pins it — eight accepted and nine refused under BOTH `DocumentRule`s, the depth-9 fixture
  carrying a self-closing leaf so the bypass is the thing under test, `<ANAMORPH/>` handled as a root
  that opens and closes at once (admitted at `maxDepth` 1, refused at 0), and both depths driven
  end-to-end through `setStateInformation`. Restoring the pre-fix lines produces **4 failures**; M5
  (depth 8 → 9) now kills **2** where it killed 1. **The probe's oracle was consolidated, not
  duplicated.** `--risk014-probe session-system` / `ab-system` had kept the canary-in-serialized-state
  check that leg G replaced; rather than build a second interception model they now call the same
  `measureExternalEntityAccess()` helper leg G asserts on, print the present/absent differential with
  a `VERDICT:` line, and print a guard when the positive control does not fire — so a probe that has
  stopped discriminating says so instead of reading clean. `reportShape`'s `canary` parameter is
  gone, and the destructive shapes stay destructive. **The five new PREfast `C6262` claims are
  disposed `DO NOT FIX` on measurement**, not on being test-only: see `docs/procedures/CI_CD.md`.
  **State 4 632 / 0**, DSP 396 / 0, both suites green under `ulimit -s 1024`, preflight exit 0.
  Version unchanged at 0.9.9.

* **Round 51 — both host-state parser surfaces bounded, and a test oracle that actually tests.**
  The owner ruled on ADR-0056: narrow host-state acceptance, protect **both** parser surfaces, use
  ADR-0055's limits (**256 KB, depth 8, no `DOCTYPE`**), and correct the trust classification. **One
  walk, two rule sets.** `src/XmlBoundary.h` carries the scan, parameterised by a `DocumentRule`;
  the preset path asks `oneWellFormedDocument` and the two host paths `parserSafetyOnly`, so
  ADR-0055's rules are the same code rather than a second model of what JUCE's parser does with a
  `<` — State test 114's twelve legs are the proof it did not move. **What could not be shared, and
  why**, was established rather than assumed: the byte-level preset rules (UTF-16 BOM, embedded NUL,
  UTF-8 validity) read a FILE the way `String::createStringFromData` is about to, while a session
  chunk is decoded by `String::fromUTF8` and an A/B payload has no bytes of its own. **The session
  scan runs on the parser's own string**, not a reconstruction — `juce_AudioProcessor.cpp:975-976`'s
  expression on its own range — because `String::fromUTF8` stops at the first NUL
  (`juce_String.cpp:99`) and a raw byte scan would refuse documents the parser never sees. **Each
  document is bounded separately**, which the round-50 amplification measurement is the reason for.
  **Refusal semantics are the ones each path already had**: `decodeRestore` returns false and
  touches nothing; a refused payload leaves the slot invalid for `abEnsureInit()` to re-seed
  (ER-STATE-02). **State test 116** is the regression, in eight legs — the cap VALUES themselves
  (leg 0, because every other leg sizes its fixtures FROM the constants and would move with them),
  session depth 8 vs 9, a session `DOCTYPE` with an elapsed-time bound, 256 KB vs one byte past it,
  the A/B payload's own depth and `DOCTYPE` and the containment argument for its size, the five
  shapes the boundary deliberately still accepts, every retained fixture plus a live round trip, and
  the rebuilt external-entity oracle. **Six mutants, six kills — and two of them survived the first
  draft.** M2 (the A/B guard always admitting) survived because the A/B assertions read `width` at
  its default either way, which cannot tell *refused* from *admitted but empty*; the payloads now
  carry a top-level `width` of 1.6 so the two outcomes are different numbers. M5 (depth 8 → 9)
  survived because every leg sized itself from the constant; leg 0 now pins the values. Both
  survivals were real coverage gaps, and both are recorded rather than quietly fixed. **The Devin
  finding on the probe's external-entity oracle was reported closed here and was NOT** — leg G was
  rebuilt but the probe kept the canary check; round 52 above finished it. Left as written, with the
  correction next to it, rather than edited to look right. **State 4 625 / 0**, DSP 396 / 0, libFuzzer 10 990 runs / 181 s under ASan+UBSan with
  no findings, preflight exit 0. Version unchanged at 0.9.9.
* **Round 50 — RISK-014 measured instead of inferred, and stopped at the gate.** The brief asked for
  the disposition of RISK-014: the host session blob and the A/B slot payload reach the same parser
  the preset boundary now guards. Investigation first, and the investigation changed the entry in
  both directions. **The call graphs.** `setStateInformation` → `decodeRestore`
  (`src/PluginProcessor.cpp:3133-3141`) → `getXmlFromBinary` → `juce::parseXML`; and inside the same
  decode, `readSlot`'s `adoptIfAnamorph` (`:2855-2862`) → `juce::parseXML (slotPayload)` on a string
  attribute value of the already-parsed session document. `getXmlFromBinary` validates exactly two
  things — chunk longer than 8 bytes, first four bytes `0x21324356` — and the A/B payload is not
  framed at all. **The measurements**, through the real entry point on `de89b1a` with
  `--risk014-probe`, one shape per process: SIGSEGV between 2 500 and 3 000 nesting levels on a 1 MB
  stack and between 20 000 and 30 000 on 8 MB, **identically on both paths**; a two-level
  recursive-entity `DOCTYPE` of ~230 bytes SIGSEGVs on both, a one-level one of ~150 bytes had not
  returned after 60 s on the session path and took 54.1 s on the A/B path, three levels hangs on
  both; peak RSS linear with no cap to 521 MB (session) and 650 MB (A/B) at 128 MB of input; and
  two complete documents in one chunk, trailing prose/element/binary, a NUL followed by a second
  complete document, invalid UTF-8 in an attribute value and a chunk truncated to half its length
  are each **accepted and applied**. **Two corrections to the risk record**, both from source rather
  than from the preset round's reasoning. The `SYSTEM`-`DOCTYPE` arbitrary read is **NOT** reachable
  on either path: `XmlDocument::getFileContents` opens nothing without an `InputSource`
  (`juce_XmlDocument.cpp:182-193`), and both paths reach the parser through `parseXML (const
  String&)`, whose constructor leaves it null (`:38`) — only the `File` overload, which the preset
  path used to call, installs one; measured with a real canary file, no leak on either path. And
  the likelihood argument — *"the bytes come from the host's own project file rather than from a
  file the user opens"* — does not hold: in the pinned VST3 SDK
  `PresetFile::restoreComponentState` calls `component->setState`
  (`…/public.sdk/source/vst/vstpresetfile.cpp:470-475`), which JUCE forwards to
  `setStateInformation` (`juce_audio_plugin_client_VST3.cpp:2821`), so **a `.vstpreset` the user
  picks in the host's browser reaches this parser**. **The A/B path is a separate question, not the
  same one one level down:** its payload amplifies depth rather than inheriting it — the 3 000
  levels sit inside one attribute value of a well-formed 3-deep session — so a depth cap on the
  session document alone refuses none of the A/B rows. **The compatibility answer the deferral was
  made for**, from `--risk014-probe census`: every session ever written is depth ≤ 3 and ≤ 10 629
  bytes, a slot payload ≤ 2 051 bytes at depth 2, and none carries a `DOCTYPE` because
  `TextFormat::dtd` defaults empty. **Disposition: NEEDS DESIGN DECISION / STOP.** Narrowing what
  `setStateInformation` accepts is a semantic change to a contract `SERIALIZATION_REGISTRY.md`
  records — an Architecture Review Gate item and an AI-agent hard stop — and ADR-0055's standing
  ruling explicitly excludes these two paths. **No `src/` change, no regression test, no
  suppression**: a regression test asserts that behaviour is intended, which is the question being
  asked. The evidence, the five options and the one open judgement (the size cap; 10.6 KB is the
  largest session ever measured, and what multiple of it is safe is not a measurement) are
  **ADR-0056, Proposed**; RISK-014 is rewritten to the measurements and its likelihood raised to
  Medium. State 4 584 / 0 and DSP 396 / 0, both unchanged, because nothing the suite runs moved.
* **Round 49 — the whole Code Scanning surface, from the raw SARIF of every retained run, and the
  one annotation that was half-written. ONE CODE CHANGE, in a test header.**
  A complete audit of **both** analyzers — CodeQL (`c-cpp` and `actions`) and MSVC `/analyze`
  (PREfast) — over the entire window in which raw SARIF still exists, not just the newest run.
  **235 results on the current head `b6af84e`**: PREfast 185 (`C6262` 169, `C26495` 8, `C26498` 4,
  `C28252` 4), CodeQL `c-cpp` 50, CodeQL `actions` 0. Every anchor was re-read against the working
  tree: **184 of 185 first-party anchors resolve, 0 files missing, 0 past EOF, 0 landing on
  unrelated code**; the 185th is the one JUCE result. The 29 `C6262` anchors that sit on a bare `{`
  are lambda bodies, as in the 2026-09-07 audit.
  - **Source of truth: the artifacts, because the alert API is not reachable here.** This session
    has GitHub Actions tools and no Code Scanning alert tool, which is precisely the case
    `codeql.yml` and `msvc.yml` added their `Upload raw ... SARIF` steps for. Seventeen PREfast
    SARIFs were downloaded and parsed — every push/schedule run on `main` from `c7471d01`
    (2026-09-03, the first run with the artifact step) through `b6af84e`, plus all six PR heads of
    the 0.9.9 preset series — together with six CodeQL SARIFs across four commits (`c-cpp` at
    `faac9fa9`, `19bb50be`, `661a90b5` and `b6af84e`; `actions` at the last two). **What the artifacts cannot say is alert STATE** — open, fixed or
    dismissed — and nothing in this round claims it.
  - **CodeQL is inert on this repository and has been all window.** 50 results at `faac9fa9`,
    `19bb50be`, `661a90b5` and `b6af84e`, byte-for-byte the same rule distribution
    (`cpp/integer-multiplication-cast-to-long` 41, `cpp/alloca-in-loop` 7,
    `cpp/comparison-with-wider-type` 1, `cpp/unsafe-use-of-this` 1), and **every one of them is
    under `build/_deps/juce-src`** — in `locations`, in `relatedLocations` and in every `threadFlow`
    step. **No first-party CodeQL result appears at any commit sampled here**, and the 2026-09-07
    audit found the same at `2ed512c6`. Third-party
    JUCE is accepted, not fixed: `docs/policies/DEPENDENCY_POLICY.md` pin-locks and review-gates it.
    `actions` is 0 at both sampled points.
  - **The four `C6001` the 2026-09-07 audit called false positives are gone, and the reason is not
    the same for both.** They were two defects' worth of reports, each doubled (`X` and
    `X[BYTE:0]`). `nf` in `src/gui/SpectrumImager.cpp` vanished at `faac9fa9` (PR #143) as a SIDE
    EFFECT of the ADR-0044/0049 guard work — nothing was done about the alert, and the condition
    never existed: `removeBand` writes `nf[0 .. N-3]` and reads exactly that range, for every
    reachable `N` and `dropX`. `saved` in `src/PluginProcessor.cpp` vanished at `19bb50be` (PR #144)
    because round 28 DID change the code — one named `constexpr size_t viewCount` instead of two
    separate `std::size (pid::viewParams)` spellings, so /analyze can no longer take the bound as
    zero in one loop and non-zero in the other. **The analyzer version is constant at PREfast
    14.51.36256.0 across all seventeen SARIFs**, so neither disappearance is toolchain drift.
  - **FIX — `tests/AllocationGuard.h`, and the finding was right.** The four `C28252` do not say
    "no annotations" any more; they say the prior instance carries `SAL_success(return!=0)`. That
    prior instance is `vcruntime_new.h`'s own declaration, which spells the nothrow contract
    `_Ret_maybenull_ _Success_(return != NULL) _Post_writable_byte_size_(_Size)`. The guard's
    `ANAMORPH_GUARD_RET_MAYBENULL` had the first and third and not the second — and a
    `_Post_writable_byte_size_` with no `_Success_` applies on EVERY return, so the half-annotated
    form promised the analyser `sz` writable bytes on the null return as well, contradicting the
    `_Ret_maybenull_` next to it and hiding exactly the missing-null-check shape /analyze exists to
    find. `_Success_(return != 0)` is added. **This is not a suppression**: it states what
    `rawAlloc`/`alignedAlloc` actually do. The throwing forms are untouched — `_Ret_notnull_`
    already makes their post-condition unconditional and no `C28252` opens on them.
    **No test can prove this**; SAL has no run-time behaviour and the only oracle is the analyzer,
    so the proof is the `C28252` count in the next `msvc.yml` SARIF. **Measured: 4 -> 0.** Run 457
    on `b676b9f` reports **181** results where `b6af84e` reported 185 -- `C6262` 169, `C26495` 8,
    `C26498` 4, `C28252` **0** -- and the two `C28252` identities (`new`, `new[]`) are the only
    difference in either direction. The `C6262` set is identical between the two heads at every
    `(file, line, bytes)`, so the finding was RESOLVED, not moved and not traded for another.
  - **DO NOT FIX — `C6262` x 169, measured again rather than argued.** All 169 are test-only
    (`tests/state_tests.cpp` 122, `tests/dsp_tests.cpp` 47); on this head `src/**` draws **no**
    PREfast result at all. `g++ -fstack-usage` on ninja's own compile lines measured **1,683**
    functions across the two translation units: the largest real frame is **709,760** bytes
    (`testSettingsPublicationIsFieldLevelAndOrderedByObservation`, `tests/state_tests.cpp:22266`,
    67.7 % of the Windows 1 MB reserve) and **289,440** in the DSP suite
    (`tests/dsp_tests.cpp:1434`, 27.6 %). **Nothing reaches 1 MiB.** PREfast's largest claim is
    1,285,476 at `tests/state_tests.cpp:15566` against a real 284,800 — 4.5x — and across its 20
    largest claims the overstatement runs 1.01x to 9.02x and never inverts. The control that holds
    this line is the `ulimit -s 1024` guard step, not the alert.
  - **DO NOT FIX — `C26495` x 7, and the 2026-09-07 justification for them was WRONG.** That entry
    said the structs are "aggregate-initialised at every construction site". Two of the three sites
    are not: `Scenario scenarios[2];` (`tests/dsp_tests.cpp:1658`) and `Case c;` (:14230) are
    DEFAULT-initialised, which does leave `const char* name` and `double minRatio` indeterminate.
    The correct evidence is that every member default-initialisation leaves indeterminate is
    assigned before the first read — checked member by member for both elements of `scenarios` and
    for every `mk()` call. The third site, `Case cases[4] {}` (:1780), IS value-initialised **and is
    still flagged four times**, which proves the rule is about the DECLARATION having no
    default member initialisers, not about any site — so writing `{}` at the other two would change
    no alert while changing test code for a dashboard.
  - **DO NOT FIX — `C26498` x 4 and the JUCE `C26495`.** The four are `con.5` style suggestions to
    mark four `const float` locals `constexpr` (`tests/dsp_tests.cpp:3817`, :3977,
    `tests/state_tests.cpp:19312`, :19313); identical values either way, no defect, test-only. The
    JUCE one is `juce_audio_plugin_client_VST3.cpp:1826`, third-party, reachable by neither
    `ignoredIncludePaths` nor `ignoredTargetPaths` because that translation unit compiles INTO
    `Anamorph_VST3` — already documented in `msvc.yml` and accepted under `DEPENDENCY_POLICY.md`.
  - **A gap, named rather than glossed.** `msvc.yml` run 451 on `ca865f17` FAILED in its Build step
    and produced no SARIF and no Code Scanning upload, so that head has no analyzer record at all.
    The cause is already fixed: `ca865f17` used `ssize_t`, which MSVC does not declare in this
    namespace, and `7076359` replaced it the same round. The only other missing runs are the two
    `main` merges that predate the artifact steps (`ac47151b`, `e666b29f`).
  - **Two stale figures, and the reason they went stale.** `docs/procedures/CI_CD.md` and
    `docs/procedures/TESTING.md` both carried the state suite's maximum frame and PREfast's largest
    claim anchored as BARE FILENAMES (`state_tests.cpp:8967`, `state_tests.cpp:17430`,
    `state_tests.cpp:2659`). `check-citations.py` claims a citation only when the path is one of
    `TRACKED` verbatim, so none of the three was ever re-aimed, and all three now land in unrelated
    tests. Re-measured and rewritten in full-path form, which puts them under the gate from now on.
    The measurements themselves held up: the state maximum is the same function (+1,280 bytes since
    round 17), the DSP maximum is unchanged to the byte.

* **Round 48 — the navigation walk repeats only when the user turns around, and the measurement
  says to leave it alone. NO CODE CHANGE.**

  Review finding: *"preset navigation can repeatedly read the same unreadable user preset files
  across separate navigation operations"*, cited at `step`'s candidate call. Round 47 measured the
  walk WITHIN one operation (leg L: four reads for four rows considered). This round measures what
  happens ACROSS operations, which is what the finding is actually about, on `448e0b6` through the
  real `PresetManager` on a real processor, counting every read through the `beforePresetRead` seam.

  **The walk always ends on a factory row, so repeated presses in one direction do NOT repeat it.**
  Ten factory rows sit at the front of the list, `examineRow` answers a factory row from the table
  with no file touched at all, and `step` therefore fails only when nothing in the whole list loads
  — the same fact the M217 note above records. Measured with a folder of twenty unreadable user
  presets, five presses of Next cost **20, 0, 0, 0 and 0 reads**: the first press walks the corrupt
  block and lands on `Default`, and every press after it steps between factory rows for nothing.
  The reported scenario — press navigation repeatedly, pay for the corrupt rows every time — does
  not occur in one direction.

  **It occurs when the direction alternates across the factory/user boundary, and that is the whole
  of the finding.** Sitting on the last factory row with every user row corrupt, Next walks the
  twenty user rows and lands on `Default`; Prev from `Default` walks the same twenty backwards and
  lands where it started. Six alternating presses: **20 reads each, 120 in total, every file read
  exactly once per press** (`0.18`–`0.26` ms per press for those rows). It repeats for as long as
  the user keeps turning around.

  **Within one operation the work is already the floor, and there is nothing left to reuse.** Each
  press reads every row it considers exactly once — 4 reads for K=3, 21 for K=20, 101 for K=100,
  maximum one read of any single file — because the walk visits each index at most once and the
  chosen row's parsed tree is carried into the load (round 45). `PresetManager` holds no
  parse-derived per-row state to reuse: an `Entry` is a name, a file, a factory id and a flag.
  `refresh()` and building the menu perform **zero** file reads; they are a directory listing and an
  in-memory scan.

  **The cross-operation re-read is intentional, and ADR-0055 says so in words.** *"Nothing deletes
  or hides a user's file. Ever. It is their data, it is plain text, it is hand-recoverable, and the
  corruption may be transient."* A row remembered as unreadable would contradict that rule directly.
  Measured: with a corrupt row between two valid ones, Next skips it; repair it on disk and **the
  very next press lands on it** (one read); break it again and the press after that skips it again
  (two reads). Any cross-operation reuse is a cache plus an invalidation policy — both excluded by
  this round's constraints, and both would have to give up that property to be worth anything.

  **So no code was changed.** The per-press cost is bounded by the number of user rows, each row is
  read once per press, and the only reuse point the architecture offers was taken three rounds ago.

  **What the per-row skip actually costs, by corrupt shape** (fifty rows of one shape, the whole
  `step` walk timed, best of five): an empty file **8.0 µs**, a non-XML file **8.3 µs**, a truncated
  preset **11.8 µs**, two concatenated documents **18.7 µs**. Those are the shapes a real folder
  grows — an interrupted save, a hand-edit, a doubled write — and even five hundred of them is
  single-digit milliseconds. The price is carried by the files that reach `parseXML` before being
  refused: a 12 KB foreign-rooted document is **331 µs** a row and a 250 KB one is **7.9 ms** a row,
  because the root-tag rule is a property of the parsed document and is therefore answered after the
  parse. That is a property of the per-row refusal, not of repetition, and it is listed as a
  residual rather than changed: moving the root test before the parse would move an ADR-0055
  boundary, which this round has no mandate to do.

  **Headless limits.** The probe drives the real `step` on a real processor and counts real reads,
  so the read counts are exact. What it cannot do is press the ‹ › buttons through a live message
  loop: the latency figures are measured at the `step` call, not from the click, and they exclude
  whatever the host's own event dispatch adds. No test was added or changed, because no code was.

* **Round 47 — the bytes must be the encoding they claim, and the navigation walk is measured
  (ADR-0055 amendment).**

  **State test 114 leg K -- invalid encodings.** The boundary validated the DECODED TEXT, and the
  decode is not lossless: `String::createStringFromData` asks whether the bytes are valid UTF-8 and,
  when they are not, reads them as **Windows-1252** instead (`juce_String.cpp:2017-2021`). Measured
  on `7076359` through the real `loadFile`, `raw="\xC3\x28"` decoded from 63 bytes to 64 and
  LOADED, and so did a truncated sequence, bare continuation bytes, an overlong encoding, a
  surrogate encoded in UTF-8 and a UTF-16 file with an unpaired surrogate.

  Eleven refusals: invalid UTF-8 in an attribute (the reported case), in element content, and
  **inside a COMMENT** -- the discriminating one, because a comment is stripped by the parser and
  permitted by the scan, so nothing but the encoding rule can refuse that file; a truncated
  sequence; bare continuation bytes; an overlong encoding; a surrogate encoded in UTF-8; a code
  point past U+10FFFF; and three UTF-16 shapes -- a lone high surrogate, a lone low surrogate, and a
  high surrogate at the very end of the file.

  **Seven acceptances, and they are the point of the leg.** The real preset this plug-in writes;
  VALID multi-byte UTF-8 (`café`) in an attribute; a UTF-8 byte-order mark; a correctly PAIRED
  UTF-16 surrogate (U+1F3B5) in both endiannesses; and a plain UTF-16 LE preset. Without those the
  rule could degenerate into "refuse anything above ASCII" or "refuse every surrogate" and the suite
  would not notice -- which is exactly what M238 tries.

  **State test 114 leg L -- the navigation walk, counted.** The review also reported repeated I/O in
  `step`. The double read of the CHOSEN row was already removed in round 45, when `examineRow` began
  carrying its parsed tree into `loadAdopted`; leg I asserts that for one row. Leg L measures the
  whole walk instead of asserting a property of one: with three unreadable rows between the current
  preset and the next readable one, it counts reads per file through the `beforePresetRead` seam and
  asserts **1, 1, 1 for the skipped rows, 1 for the row that loads, 0 for the row it started from,
  four in total for four rows considered**. That is the minimum a skip decision can cost without
  caching anything, and the counting is what makes it a measurement rather than a claim.

  **Mutation coverage (M236-M240). All five killed.** **M236** the UTF-8 check removed -- 7.
  **M237** the UTF-16 surrogate validation removed -- 3. **M238** every surrogate refused, paired or
  not -- 2, both of them acceptance legs, which is the proof the rule is not over-broad. **M239**
  the UTF-16 zero code unit allowed again (round 44's M220 re-run under the restructured branch) --
  1. **M240** `step` no longer carries the candidate's tree (round 45's M229 re-run) -- 7, which now
  includes leg L's read counts: the mutant makes the chosen row's count 2, and the leg says so.

* **Round 46 — the XML declaration is not an ordinary processing instruction, and an MSVC-only
  compile error (ADR-0055 amendment).**

  **State test 114 leg J.** Review finding, reproduced first. The byte scan stepped over every
  `<?…?>` wherever it sat, and the second-top-level-element refusal guards only an opening TAG -- so
  `<ANAMORPH/>` followed by `<?xml version="1.0"?>` passed the scan, `juce::parseXML` returned the
  first element and ignored the tail, and a malformed document loaded as a preset. XML allows the
  declaration first, once, with nothing before it; that is now the rule.

  The leg is built around the writer rather than around a literal: it first asserts that
  `good.startsWith ("<?xml")` -- the real preset this harness saves really does carry a declaration,
  at offset zero -- so the accepted shape under test is the shape the plug-in actually produces, and
  the refused shapes are derived from it. Refused: a trailing declaration; one after a trailing
  instruction that is itself legal; a doubled one outside the root and a doubled one inside the
  prologue; one after a comment; one after mere whitespace; and one spelled `<?XML`, which pins the
  case rule. Accepted, and each is a tolerance a careless rule would have taken: the writer's own
  leading declaration, the full prologue (declaration, comment, instruction, root), a trailing
  instruction, a trailing comment, and `<?xmlstylesheet …?>` -- a target that merely BEGINS with
  `xml` and is a different instruction.

  **Mutation coverage (M232-M235). All four killed.** **M232** the position check removed, so every
  `<?…?>` is an ordinary instruction again -- 8. **M233** the target matched case-sensitively -- 1,
  the `<?XML` leg, which is the only check that can see it. **M234** the declaration allowed
  anywhere before the root (refused only after it) -- 3, the prologue legs. **M235** any
  `<?xml`-prefixed target counted as a declaration -- 1, the `<?xmlstylesheet` leg, which is the
  control that the rule is not over-broad.

  **The MSVC-only compile error, and why no local gate could have caught it.** Round 45's bounded
  read was written `in.readIntoMemoryBlock (raw, (ssize_t) (maxPresetBytes + 1))`. JUCE declares
  `ssize_t` ITSELF only under `#if JUCE_WINDOWS` (`juce_MathsFunctions.h:97-99`) and takes the
  system one everywhere else, so an unqualified `ssize_t` inside `namespace anamorph` resolves to
  the POSIX global on Linux and macOS and is **undeclared** on MSVC -- `C2065`, in the `windows`
  build step and in Code Analysis's identical build step, which is why both lanes failed on the same
  line and every Clang and GCC lane was green. The bound is now spelled `(int)`: 256 KB + 1 fits an
  `int` on every supported platform and converts to whichever `ssize_t` is in play. **No local gate
  covers this class** -- the repository has no MSVC host, `check-portability.py` guards the JUCE
  SIMD overload hazard and nothing else, and the warning gates read build logs from Clang and GCC.
  CI is the gate for MSVC-only compilation, and it fired.

* **Round 45 — two rules that were stated but not enforced (ADR-0055 amendment).**

  Two review findings against `2953f7e`. Neither changes what a preset file may contain; both make a
  rule hold when the filesystem moves underneath it. Both are driven through a NEW test seam,
  `PresetManager::beforePresetRead`, which fires between `parseSoundFile`'s size check and its
  read -- the one point at which "another process replaced this file" is reproducible at all, and
  the reason neither leg below is a race. It is the same reasoning, and the same shape, as
  `beforeStateCapture`; empty in every shipping path.

  **State test 114 leg H -- the cap was applied to what was stat'ed, not to what was read.**
  `getSize()` describes the file at the instant it is asked; the read happened afterwards, and
  `File::loadFileAsData` re-stats and takes the WHOLE file into memory (`juce_File.cpp:559-566`)
  with the cap never re-applied. The read is now bounded at one byte past the cap and the cap is
  re-measured on what arrived. **The leg's replacement file is built so that neither half of the
  guard can hide behind the other**: a complete valid document of ~200 KB, comfortably under the
  cap, followed by ~80 KB of whitespace. Read whole it is a valid preset; read bounded at the cap
  it is still a valid preset followed by whitespace, which this boundary accepts. The only thing
  that can refuse it is the size of what arrived -- which is exactly the rule under test. A control
  leg loads the same file unswapped, so the harness cannot pass by never having worked.

  **State test 114 leg I -- the chosen row was read twice.** `step` parsed a candidate row to decide
  whether to skip it and `loadAdopted` parsed the same file again to load it; a file that changed in
  between turned a working skip into the wall it exists to remove. The candidate's tree is now
  carried into the load. The leg corrupts the row on its **second** read and asserts `readsOfB == 1`
  -- so it measures the absence of the second read directly, not merely that the step happened to
  survive. It then asserts the sound that landed is the candidate's, that a row corrupted for real
  is still stepped over onto C, and that the ABSOLUTE door is unchanged: `load(index)` on the
  corrupt row still reads the file, still reports `failed`, still stays, and still never deletes it.

  **Mutation coverage (M226-M231). Five killed, one recorded survivor.**

  Killed: **M226** the post-read cap check removed (bound kept) -- 2; **M227** the whole pre-fix
  read restored, `loadFileAsData` with no re-measurement -- 2; **M229** `step` no longer carries the
  candidate's tree -- 5; **M230** `loadAdopted` ignores the tree it was handed -- 5; **M231** `step`
  no longer skips an unloadable row -- 8. M231 is round 43's M214 under its new spelling: the anchor
  moved from `rowIsLoadable` to `examineRow`, and the mutant it names is the same one.

  **M228 SURVIVES, and it is equivalent for every finite file.** It removes the READ BOUND and
  leaves the post-read cap check in place. Any file that is over the cap is then read whole and
  refused by the check, so no suite assertion can separate the two: the bound's value is that the
  oversized content never enters memory at all, and peak allocation is not something this harness
  can observe portably. Recorded rather than papered over, in the same way M209 is -- and the bound
  stays, because "a much larger file can enter memory before the cap is applied" is the half of the
  finding a post-read check does not answer.

* **Round 44 — the file is its bytes, and the warning has a life (ADR-0055 amendment).**

  Three review findings against `f03aa06`, the head that first implemented ADR-0055. All three were
  reproduced through the real code before anything was changed.

  **State test 114 gains leg G — an embedded NUL.** `parseSoundFile` read the file with
  `loadFileAsString` and scanned the result, and a `juce::String` ENDS at the first NUL: every
  reader below -- the ADR's own pre-scan and `juce::XmlDocument` alike -- walks it with a
  CharPointer that stops there. One 0x00 therefore hid the rest of the file from the boundary, and
  the shapes legs A and B refuse came straight back. Measured on `f03aa06` through the real
  `loadFile`: a **263-byte** file holding a preset, a NUL and a COMPLETE second preset decoded to
  **131 bytes** and LOADED, applying the first -- the same file without the NUL was refused. Leg G
  refuses six shapes (NUL then a document, NUL then text, NUL then a tail that is not valid UTF-8,
  a NUL truncating the document, a file that is one NUL, a NUL before the document) and, just as
  importantly, keeps four ACCEPTED: plain UTF-8, UTF-8 with a byte-order mark, UTF-16 LE and
  UTF-16 BE. Those four are what make the guard encoding-aware rather than a blanket zero-byte ban
  -- every second byte of a UTF-16 preset is zero -- and they are the legs that fail if it ever
  becomes one. Two UTF-16 shapes that hide bytes (a zero code unit, a trailing half code unit) are
  refused on the same principle.

  **State test 115 -- the `PRESET UNREADABLE` state's lifecycle, and the round-43 coverage gap.**
  Two defects. `presetWarnTime` counted down BELOW `stepMicroAnims`' idle-gate early returns, and a
  refused load satisfies every condition that gate seals on (it changes no generation and lights no
  widget), so with the cursor outside the editor the warning stopped counting on the next frame and
  stayed in the top bar indefinitely. And `presetLoadFinished(true)` did not clear it, so a preset
  that loaded within 1.5 s of a refusal was shown as UNREADABLE, its own name suppressed, for the
  remainder. Four legs, all read from the REAL top-bar button found by its component ID
  (`presetname`): **A** a refused load shows the state and the loaded preset keeps its name; **B**
  with no mouse movement, no click and no other animation it is still shown at 1.00 s and gone by
  1.75 s -- the leg that pins the duration in both directions, and the one that needs the gate to
  be sealed, which is why it drives 20 settling frames first; **C** a success clears it with no
  frames driven at all, so the clear is immediate rather than eventual; **D** a run of successful
  loads never raises it.

  **What the harness reaches, and what it cannot.** Round 43 recorded M217 as an uncovered
  assignment because the failure arm is reached from a `juce::PopupMenu` row and an OS file chooser,
  and the ‹ › buttons cannot produce a failure (`step` fails only when the WHOLE list refuses, and
  the factory rows always load). That is still true of those doors. What changed is the seam:
  `presetLoadFinished`, `stepMicroAnims` and `refreshPresetDisplay` are now public, for the reason
  `showSavePreset` and `abortAbandonedDragGestures` already are -- they are the same functions
  production calls, and their production drivers (a menu window, a `VBlankAttachment`, a privately
  inherited `juce::Timer`) do not exist in a headless suite. **M217 is now killed.** Still out of
  reach and deliberately not faked: the menu row and the chooser themselves, the warn COLOUR (a
  `LookAndFeel` paint decision -- the test asserts the `warn` property the paint reads), and the
  0.45 s sweep, which has no observable other than the private timer.

  **Mutation coverage (M217-M225). All nine killed.**

  **M217** delete the editor's failure arm (the round-43 survivor) -- 5 failing checks. **M218**
  remove the byte scan entirely -- 6. **M219** remove its UTF-8 NUL loop, keeping the UTF-16 half --
  4. **M220** allow a zero UTF-16 code unit -- 1. **M221** allow a trailing half code unit -- 1.
  **M222** make the guard encoding-blind, so any zero byte refuses -- 2, all of them the UTF-16
  acceptance legs, which is the proof the rule is not over-broad. **M223** decode with
  `MemoryBlock::toString` (`String::fromUTF8`) instead of `String::createStringFromData` -- 3, which
  is the proof that the decode really is the one `loadFileAsString` used. **M224** put the warning
  decrement back below the idle gate -- the exact pre-fix code, two edits -- 3 failing checks, all
  in leg B, which is what makes leg B a regression rather than a description. **M225** stop clearing
  the warning on success -- 2, in leg C.

* **Round 34 — a nested notification keeps its own depth's request.**

  **State test 111** (`src/PluginEditor.h:R256-262`). `AttachmentWitness` saved the previous
  `attachRequest` in ONE slot per witness, so a control whose notification was re-entered before its
  own `after` hook overwrote the outer save with the inner one. The inner completion then restored
  the inner save and the OUTER completion restored a blank — leaving an enclosing gesture's close to
  fall back to a live read that a re-entrant host write had just changed. The save is now a stack,
  one entry per open notification depth.

  **A IS A COMBO BOX, and that is what makes the defect reach an endpoint.** A slider's gesture
  closes from `sliderDragEnded`, after every `sliderValueChanged` hook, so its witness has already
  declared; a `ComboBoxParameterAttachment` calls `setValueAsCompleteGesture` — begin, write, **end**,
  all inside the control's own callback — so the close runs between the witness's two hooks with
  nothing declared, and reads the request. That is what round 20 built the request for.

  | Leg | What it proves |
  |---|---|
  | A | §5 A: one level of nesting — B's completion restores A's request exactly, and the Undo step is A's own |
  | B | §5 B, **the primary Devin case**: A → B → B. Each depth arms its own request; the recursive completion restores the outer B save; the outer completion restores A's; Undo returns to the start and **Redo goes to what the user selected, not what the host wrote** |
  | C | §5 C: the same recursive run with and without a re-entrant host write plus a nested `pollUndoCoalesce` at A's close — the endpoint is identical, which says the host cannot reach it rather than that it happened not to |
  | D | §5 D: two sequential, non-nested selections are two Undo steps in order, and a completed notification restores what it replaced |
  | E | §5 E: gesture 2's endpoint is gesture 2's, and it restored exactly what it found — nothing of gesture 1's depth stack carried forward |
  | F | §5 F: re-selecting the live index changes no value, records no step and leaves the request slot exactly as it found it |

  **MEASURED BEFORE THE FIX**, on the real editor: A armed `A@1.0000`; the nested B armed `B@0.6500`
  saving A; the recursive B armed `B@0.8000` saving `B@0.6500` — *A lost here*; the recursive
  completion restored `B@0.6500`; the outer completion restored **`none`**. The user selected index
  3, the host wrote 1, and **Redo went to 1**.

  **Mutation coverage (M204-M210). All seven killed**, one per shape the round's brief names: M204
  one shared slot again (the pre-round-34 implementation), M205 the nested pass overwrites the outer
  save instead of stacking, M206 restore the wrong depth (`front()` rather than this depth's own),
  M207 pop without restoring, M208 clear the saves at the push, M209 skip restoration once anything
  is nested, M210 the close stops preferring the request over its live read.

  **M211 and M212 are not distinguishable by any safe test, and are recorded rather than covered.**
  M211 drops the `straddleArmed` guard on the push: it cannot misalign a depth, because `after` pops
  the back and every real notification pushes its own — the unguarded version merely keeps one
  construction-time entry at the bottom for ever. M212 removes the destructor's unwind, which is
  reachable only by deleting the editor from inside its own notification; doing that in the harness
  means returning through the freed frames of the attachment still on the stack. The `raised` unwind
  beside it has no leg either, for the same reason, and both rest on the same structural argument.

* **Round 35 — a notification's own frame, and the timer door's lock order.**

  **State test 112** (`src/PluginEditor.h:R280-281`). Round 34 made the saved request depth-matched
  and left `wasNorm` a single witness-level float beside it. Everything a before/after pairing owns
  is now one `Frame` — the previous request, `wasNorm`, and `statedInside`.

  | Leg | What it proves |
  |---|---|
  | A | §6: the same control driven again inside its own notification. The knob reads **1.3** at the outer hook while the parameter holds **1.6**, and Redo restores **1.6** — the latest value the action produced, not the outer's stale live read |
  | B | **the measurable defect.** A re-entrant write of the same parameter during the user's own notification; the attachment echoes it into the knob, whose nested notification clobbered the shared `wasNorm`. Round-34 tree: **`step = 0`** — the user's move to 1.3 was not undoable at all. Fixed tree: `step = 1`, Undo → 1.0, Redo → **1.3** |
  | C | the ordinary press with nothing re-entering keeps its own endpoint exactly as it always has |
  | D | a bare host push with no press at all is still not an undoable user edit |
  | E | two presses in a row, the first recursive: nothing of the first press's frame stack survives into the second |
  | F | §10: the unarmed initial update's residual. The register names index 17 (Multiband Enable) at 1.0000 with no notification open; a user click on **its own toggle**, starting AT that value, redoes to the user's 0.0000; an unrelated control's complete gesture leaves the residual exactly as it found it |

  **Mutation coverage (M213-M219). All seven killed**, one per shape the round's brief names: M213
  keep one witness-level `wasNorm` (the round-34 shape), M214 the inner notification overwrites the
  outer frame's, M215 restore the wrong depth's request, M216 pop the request and `wasNorm` from
  different frames, M217 skip the restoration, M218 classify with the enclosing frame's `wasNorm`,
  M219 let the outer produced value overwrite the newer inner endpoint. M213 and M214 die on leg B;
  M216, M218 and M219 on legs A and E; M215 and M217 on the request legs of State test 111.

  **State test 113** (`src/PluginProcessor.cpp:R1601-1602`). The reported host-callback/timer
  deadlock, measured step by step instead of argued: leg A no timer re-entry (inside our own
  dispatch the tick does nothing, and the identical call outside it does both), leg B safe timer
  re-entry (`insideDispatch()` reads zero in a HOST-started dispatch, and the tick really does reach
  the poll body and `apvts.copyState()`), leg C every one of those acquisitions runs with
  `soundReplacement` held — measured from a second thread whose `tryEnter` fails — leg D the refusal
  when the lock is already taken (microseconds, no APVTS acquisition, nothing consumed), leg E the
  whole triple with a concurrent production restore **parked at `soundReplacement`, parameters
  untouched**. **Mutations M220** (bypass the safe-boundary guard/defer) **and M221** (reintroduce
  the blocking acquisition) **are killed** by legs B and D, so the leg set is not vacuous.

* **Round 33 — a refused press establishes nothing, for the whole of its life.**

  **State test 110** (`src/gui/LookAndFeel.cpp:R101-103`). Round 32 refused the second device's
  claim and returned `void`; the caller could not see the refusal, so the rejected press ran the rest
  of its `mouseDown` and replaced the anchor the first device was dragging from. `claimDragWheel` is
  now `[[nodiscard]] bool`, and the register gained a read-only twin, `dragWheelHeldByOther`, that
  the press's OTHER events ask — because `Pimpl::mouseDrag` writes the parameter from whatever
  cursor it is handed and `Pimpl::mouseUp` ends with an unconditional `currentDrag.reset()`.

  | Leg | Where | What it proves |
  |---|---|---|
  | A | real editor | the first device's press really starts the component's one drag, inside one host gesture |
  | B1–B4 | real editor | §4 B: a rival's `mouseDown` is refused at all four drag implementations — rotary knob, `LinearHorizontal` knob, value box, multiband display — acquiring no claim, moving no thumb and no parameter |
  | B5 | real editor | the same press's DOUBLE CLICK resets no knob, opens no value-box editor and resets no split |
  | C | real editor | **§4 C, the primary regression**: the identical press-drag-drag-release run twice, the second with a rival's whole press spliced in, must give a **bit-for-bit equal** parameter — in both mappings, and again taken to the end of the travel |
  | D | real editor | §4 D: the holding device's notch still reaches the drag it is making; the refused device's is consumed and reaches nobody |
  | E1/E2 | real editor | §4 E, both release orders: a rival's release ends no drag, closes no gesture and hands back no claim; the owner's release ends all three |
  | F | real editor | §4 F: the single-device press-drag-wheel-release path is unchanged |
  | G | registry + real editor | §4 G: a duplicate press from the OWNING device is accepted, not refused as its own rival |
  | H | real editor | §5: an editor-level handler with no drag state of its own (`ABControl`) leaves a live drag and the register alone |
  | I1/I2 | real editor | §5: the rival's drag and release measured in the value box's and the display's own terms |

  **THE SECOND DEVICE IS THE REGISTER'S, NOT JUCE'S.** Nothing public mints a second
  `MouseInputSource`, so every real event this suite can send carries the `(mouse, 0)` key. The
  component's drag state is not per device — `Pimpl` holds one of each field — so the legs seed it
  through the real mouse and then name a finger as the register's holder, which is exactly the state
  production reaches when the finger pressed first. `wheelPointerOf` is pinned against the real
  source by State test 108 leg G.

  **Mutation coverage (M187-M203). Sixteen killed, one equivalent, and two survivors that were
  coverage gaps rather than equivalences.** The claim side: M187 the refusal reports success, M191
  the claiming device's own cell is not cleared so the holder is refused as its own rival (kills on
  108 leg L and 110 leg G), M192 the refusal still registers a second claim, M199
  `dragWheelHeldByOther` ignores the pointer so the owner becomes its own rival (221 failures — the
  broadest kill in the suite, because it breaks every ordinary drag). The callers ignoring the
  refusal: M188 knob, M189 value box, M190 display. Every guard on the rest of the press:
  M193/M194/M201 knob release, drag and double click; M195/M196/M200/M203 value box release, drag,
  `Label` forward and double click; M197/M198/M202 display release, drag and double click.

  **M190 AND M194 SURVIVED THEIR FIRST RUN, and both were the suite's fault.** M194 removes the
  knob's `mouseDrag` guard: leg C compared only the owner's CONTINUATION, which a rival write
  followed by a velocity integrator can land back on — so leg C now also measures what the rival's
  own three events wrote (`rivalWrote`, required to be exactly 0). M190 makes the display's
  `mouseDown` ignore the refusal: with the rival's later events guarded, a re-latched
  `dragHandle`/`dragBand`/`gestureBands` showed up nowhere until the OWNER dragged again — so leg B4
  now relabels the register back and requires the owner's next drag to move the split it was
  dragging and no other. Both mutants die on the added assertions.

  **M189 IS EQUIVALENT, with the proof in source.** It discards `claimDragWheel`'s answer inside
  `ValueBox::mouseDown`'s condition. The guard one line above has already established that no other
  device holds the box, and `claimDragWheel` returns false exactly in that case (it clears the
  calling device's own cell before scanning), so the call cannot return false there. The call stays
  because it is the WRITE that registers the press, and consuming its value is how a `[[nodiscard]]`
  is honoured.

* **Round 32 — one component, one drag; and the gate that dropped a standalone command.**

  **State test 107 legs I-N and State test 108 legs D, H, I, L** (`src/gui/LookAndFeel.cpp:R106-110`).
  The owner's rule is that a component supports one active drag at a time, so a second device
  establishes no second claim on it and no claim outlives that drag. 107 measures it against the real
  editor and real parameters; 108 measures the registry itself.

  | Leg | Where | What it proves |
  |---|---|---|
  | 107 I | real editor | §4 A + F: the single-device path is unchanged — the held press takes the notch, and standalone scrolling resumes after mouse-up |
  | 107 J | real editor | §4 B: after A then B press the same knob, only A holds it |
  | 107 K/L | real editor | §4 C + D: after either release the claim is gone, and on the knob's NEXT drag a notch from the other device moves **nothing**, while the owner's own moves it |
  | 107 M | real editor | the release path on a real knob (destruction is 108 leg F, §4 E) |
  | 107 N | real editor | the round-29/30 rule intact: a LIVE press still takes the notch from under the pointer |
  | 108 D | registry | three devices press one control: the first holds it, the other two hold nothing, one release empties the table |
  | 108 H/I | registry | the second device's wheel is consumed by the held-button rule and delivered to **nobody**, while the owner's still reaches the control |
  | 108 L | registry | a lost release followed by a press on a held control leaves the device holding nothing |

  **THE DISCRIMINATOR IS NEVER "WAS IT CONSUMED?"** Round 30's approved rule consumes a wheel that
  arrives with a button down and nothing claimed, so the defect and the fix consume alike. What
  separates them is DELIVERY (108) and the PARAMETER (107 K/L), which is why those legs press the
  knob a second time: a stale claim is inert against a knob whose drag has ended and only becomes
  visible once the knob has a live drag again.

  **State test 109** (`src/StateCommandGate.h:R163-172`) — a `PresetManager` built from an APVTS with
  no processor hooks. Leg A: `saveUser` returns `completed`, calls its completion once and the file is
  on disk. Leg B: `loadFile`, the other command through the same admission. Leg C: `step`, which
  returns nothing and could only have failed silently. **Leg D is the control**: the processor's own
  wired manager still defers a save issued inside a `ScopedUserTransaction` and still runs it at the
  boundary, so the fix is proved to touch only the null-lock configuration.

  **Mutation coverage (M179-M186). All eight killed; one survivor investigated and its leg added.**
  M179 null `soundReplacement` treated as a failed try again; M180 the null-lock path routed into the
  empty enqueue; M181 it admits nothing and reports deferred; M182 the unwired hooks refuse always
  (a standalone command incorrectly deferred); M183 a second device may claim a held component;
  M184 round 31's exact shape — second claim allowed AND the release clears one cell; M185 the
  release does nothing; M186 the claiming device keeps its own previous cell. **M186 SURVIVED its
  first run**, which is how the one path that line serves was found — see 108 leg L above.

* **Round 31 — the modifier-transition matrix, and a release that names its device.**

  **State test 106 legs E–J** (`src/PluginEditor.h:R1045-1047`). Which of JUCE's two drag mappings
  an event takes is that event's own question — `isAbsoluteDragMode (e.mods)`, juce_Slider.cpp:928 —
  so ctrl, alt or command can change between a notch and the next mouse move with the cursor
  perfectly still. Six legs, one per transition §1 of the round named:

  | Leg | The transition | What it measures |
  |---|---|---|
  | E | absolute → notch → the modifier goes DOWN → drag | the first VELOCITY event continues from the value the notch produced (pre-fix 0.0421 against 0.1917) |
  | F | velocity → notch → the modifier comes UP → drag back to the press point | the ABSOLUTE mapping carries the notch across the transition (pre-fix 0.0000 against 0.1500), and a full range of travel still reaches the top |
  | G | ctrl, alt and command, one run each | `testFlags` is ANY of the three, and alt mid-drag is not the reset (that is `mouseDown` only) |
  | H | the modifier goes down BEFORE the notch | the notch is worth the same on either side of the modifier — the asymmetry `lastDragMode` introduced |
  | I | the pointer outside the control and the notch delivered to ANOTHER control | the press still owns it, the pointed-at control never moves, and the transition still continues from the notch |
  | J | absolute → notch → absolute → velocity | 10 px of travel is worth ONE event, not one event plus the pixel offset banked into `mousePosWhenLastDragged` (pre-fix −0.0188, sign inverted) |

  **The tolerance is the interval grid, computed rather than chosen**: `Slider::setValue` snaps to
  `getInterval()`, so a value read back can sit one step from the arithmetic — 4.2e-4 of Drive's
  range. Two steps of that is the tolerance, and the error the legs exist to catch is 0.15.

  **State test 106 leg A also gained the R909 upgrade tripwire**: the rotary must still report a
  linear region of ZERO through `getPositionOfValue`, which is the outside-visible witness of the
  private `sliderRegionSize` that makes JUCE's own divisor 0. A future JUCE that gives a rotary a
  region fails there, next to the behaviour that depends on it.

  **State test 108 legs H–K** (`src/gui/LookAndFeel.cpp:R77-82` and `:36`). H and I are §2's required
  regression in both release orders: two devices press the same control, one releases, the other is
  still held and scrolls. **The discriminator is the DELIVERY, not the consumption** — a lost claim
  still consumes the event (round 30's rule: a held button moves nothing else), so a leg that only
  asked "was it consumed?" would pass against the defect. J is the older half of the rule, that only
  the control which claimed the wheel may hand it back. K is the cross-instance and registry-lifetime
  disposition: one device holds one control at a time, and `claimDragWheel` reuses that device's row
  rather than appending one per press.

  **Mutation coverage (M168–M178). All eleven killed; no survivors.** M168 bank from the mapping the
  notch itself sees (round 30's shape, restated); M169 choose the branch from the bank instead of the
  modifiers; M170 spend no pixel offset in the absolute branch; M171 fill only the velocity bank;
  M172 never discharge the debt, so it is applied twice; M173 hand the velocity branch an unshifted
  event; M174 release every claim on the component; M175 release without checking the component;
  M176 release every claim EXCEPT the releasing device's; M177 treat a zero region as absolute rather
  than as JUCE's `+inf`; M178 remove the `[float-divide-by-zero]` section — the triggering-path half
  of the ignorelist's both-directions check, which reports exactly one runtime error at
  `juce_Slider.cpp:929` and none with the section present. **M163 keeps its round-30 disposition:
  EQUIVALENT, not distinguishable, and not re-attempted** — the `jlimit` it removes is unchanged by
  this round.

  **One thing this round measured and did NOT fix, because it is neither new nor this round's.**
  A local ASan+UBSan build of the state suite with **clang-18** dies in `main`'s prologue:
  `AddressSanitizer: stack-overflow`, with `bp - sp` about 14 MB against an 8 MB `ulimit -s`. Every
  test function is `static` with one call site, so `-O2` inlines all 147 of them into `main` and
  their locals become one frame — the same large-test-frame shape PREfast's C6262 findings name.
  **It is pre-existing**: the identical overflow reproduces on `b4744b0` with round 31's changes
  stashed, at `main` in the same way. It is also **local to that toolchain** — CI's `sanitizers` job
  is clang-22 and its ASan build runs the suite (on `b4744b0` it reached State test 106 before the
  UBSan report stopped it). So ASan coverage for this suite is CI's, and a clang-18 ASan run of it is
  not available without raising the stack limit. Recorded here rather than acted on: nothing in this
  round caused it, and making 147 test entry points `noinline` to suit one local toolchain is a
  change to the harness that no gate is asking for.

  **One test-harness defect this round found in its own tooling, recorded because it invalidated a
  first pass:** restoring a mutated file from a backup gives it the BACKUP's mtime, which is older
  than the object built from the mutant — so ninja kept that object and the next mutant's run was
  contaminated by the previous one's. The driver now stamps the restored file, and every verdict
  above is from the re-run.

* **Round 29 — State test 105: the wheel reads both axes, and it belongs to the press rather than
  to the pointer.**

  Twelve legs against the real editor, driven through the real handlers. Three fixture rules make
  the legs mean what they say, and each of them was learned by a leg failing for the wrong reason:

  - **Every event gets its own instant.** Both JUCE's wheel handler and this repository's in-drag
    one dedupe on `eventTime`, so a fixture that stamped one instant would land exactly one notch
    of any burst and prove nothing. `stamp()` advances 7 ms per event.
  - **The cursor TRAVELS; it is never teleported.** A held press receives every mouse move, inside
    its own bounds and outside them, and the multiband display anchors in CURSOR space
    (`dragGrabDY`, `dragGrabDX`, `bandAnchorX`). Moving the pointer by writing a wheel event at a
    far-away position, without the intervening `mouseDrag`, leaves that anchor describing a
    position the press was never told about — which looks exactly like a product defect and is not
    one. Legs C, D and K drag the cursor out.
  - **The hit-test is spelled out.** `juce::Component::getComponentAt` answers `nullptr` for a
    component that has never been made visible, and an editor built for a test has no peer to make
    its ROOT one, so the legs walk the tree by the rule the real one uses (descend where clicks
    pass to children, answer where they are accepted) and fall back to the editor, which is where a
    scroll over bare background really does arrive.

  | Leg | What it does | What it proves |
  |---|---|---|
  | A | Drive held and dragged, pointer over the multiband display, vertical notch | the notch reaches Drive; the display does not move at all; the drag continues from the notched value; ONE undo step |
  | B | the mono-maker slider held, pointer over Drive | the same on an ABSOLUTE linear mapping, and Drive is untouched |
  | C | a Bandwidth drag carried out of the display onto Drive, **horizontal** notch | a sideways trackpad gesture steers the Bandwidth it is holding; Drive does not move; the drag carries on |
  | D | a split-frequency drag carried just outside the frame, **horizontal** notch, pointer over something that is neither a `juce::Slider` nor the display | the same for the split, and the notch can only have arrived through the EDITOR backstop |
  | E | three notches over Width while Drive holds the press | Width does not move and no host change gesture opens on it |
  | F | knob: drag to half, wheel to the bottom in-press, then a full further range | the top is reachable — the reported "sticks around 50 %" is gone |
  | G | the same on the absolute linear slider | ditto |
  | H | **verification, not a fix**: the same sequence on the multiband Bandwidth | the 2.000 rail is reached unaided; the defect is absent there, and nothing in that code is changed |
  | I | vertical, horizontal-only and mixed notches on both control families | dominant-axis, on knobs and on the display alike |
  | J | zero/zero, sub-threshold, a null notch posted to a held press, and a scroll after the release | ADR-0052 no-op semantics preserved, and the register does not strand |
  | K | a split dragged past the merge margin, then a notch | a FROZEN split owns the notch and adds nothing; nothing under the pointer moves; the drag recovers from the cursor on return |
  | L | knob and slider: drag, notch, then the cursor returns to the PRESS POINT | the notch moved the drag's ANCHOR — the discriminator legs F and G cannot be, because a full further range saturates whether the notch was banked or discarded |

  **Mutation coverage (M145–M155).** M145 the register never claims (the pointer retargets);
  M146 a knob's notch moves the value but not the anchor; M147 a notch inside a display press ends
  the press (ADR-0041's superseded consequence); M148 the dominant-axis rule reverts to `deltaY`
  alone everywhere; M149 the display's IN-PRESS notch ignores `deltaX`; M150 the display's
  STANDALONE notch ignores `deltaX`; M151 the notch is posted to the press AND left for the pointed
  control; M152 a notch inside a knob's own press is treated as a standalone scroll; M153 the wheel
  offset is folded in `snapValue` again, outside JUCE's clamp; M154 the editor backstop is removed;
  M155 a frozen split accepts the notch and re-anchors.

* **Round 28b — State test 103 legs L and M, and State test 104: the two defects the admission's
  own first cut carried.**

  **Leg L (`R834-835`, "deferred commands execute out of order") makes a command's admission fail
  AFTER the flush has begun walking the batch**, which is the one moment the round-28 flush got
  wrong: it ran the rest of the batch anyway and compared queue sizes afterwards, so the command
  behind the refused one executed first. Two commands are queued in the order the user gave them
  with the replacement lock held; the lock is then released, so the flush's own try succeeds and it
  really does walk the batch; and `seams.atRelativeDecision` — `abToggle`'s `afterDrain` hook, the
  single point inside an admission that is after its drain and still outside the lock — parks a
  holder from there, so exactly THAT command's `tryEnter` fails and no other's. The leg asserts the
  negative first (B did not run, A did not run, both are still queued, neither duplicated) and then
  the positive after the contention clears: A runs, and B, which records the A/B slot it sees,
  reports the slot A had already switched to.

  **Leg M is the other half, and it is why the flush cannot decide anything from the queue's
  SIZE**: a command that was admitted and DID run may legitimately queue work, so a queue that
  comes back the same size says nothing about which of the two happened. A runs, queues C from
  inside a transaction of its own, and C runs behind B. The implementation tells the two apart by
  asking whether the invoked command had made any PROGRESS when the deferral happened — a
  deferral underneath a GRANTED admission, or with a transaction the command itself opened — which
  is ADR-0036 §32's table.

  **State test 104 (`R405-406`, "canceled save closes newer dialog") drives the real Save overlay.**
  The panel is found by SHAPE rather than by name — the one panel in the editor that owns a text
  field and a "Save" and a "Cancel" button — and the buttons are invoked through their `onClick`,
  so nothing about the test depends on a private member or a menu. The deferral is the production
  one: a save issued inside a `ScopedUserTransaction` is queued by the admission and runs when the
  transaction closes. No seam, no timer, no sleep.

  | Leg | What it does | What it proves |
  |---|---|---|
  | A | a deferred save that completes with its own dialog still open | `SAVING...` while it waits, nothing written yet, then the dialog closes and the file is there |
  | B | a deferred save that FAILS with its own dialog still open | the dialog stays open, says exactly `SAVE FAILED`, and keeps the name for correction |
  | C | the dialog is cancelled while the save is queued | the WRITE is not cancelled — the file is written, the save selects it, and the preset display follows it — while nothing re-opens or touches a dialog |
  | D | cancelled, a NEW dialog opened, the OLD save SUCCEEDS | the newer dialog stays open with its own title and its own name; the older attempt's file is still written; the newer attempt then closes it normally |
  | E | the same, but the OLD save FAILS | the newer dialog is not wearing `SAVE FAILED` and its outline colour is untouched |
  | F | the editor is destroyed while the save is queued | the queued write still completes and the completion touches nothing (the `SafePointer` half, unweakened) |

  **A FAILING WRITE IS PRODUCED PORTABLY, and the first attempt at it did not work.** Leaving an
  EMPTY directory where the file must go is not an obstacle: `replaceWithText` deletes the target
  before moving its temporary in, and JUCE's delete removes an empty directory quite happily — the
  save succeeded and legs B and E passed for the wrong reason until the run showed it. The
  directory now has a file in it, which cannot be removed and cannot be replaced on any platform
  this ships to.

  **Mutation coverage (MB1–MB6), all killed.** MB1 never recognises a refusal (leg L, 3 checks);
  MB2 puts the refused command behind the rest (leg L); MB3 walks the batch to the end regardless
  (leg L, 3); MB4 deletes the save-attempt identity check (legs D and E, 3); MB5 stops
  `showSavePreset` ending the association (legs D and E, 3); MB6 skips the unconditional internal
  half of the completion (leg C).

* **Round 28 — State test 103: the admission that does not need to know who started the dispatch.**

  Round 27 gave the invariant a predicate and round 27's own entry above says what the predicate
  does not reach: *"a dispatch the host starts is not seen."* **State test 103**
  (`no state-replacing command waits for a whole-sound replacement`, R802-807, ADR-0036 §31) is
  eleven legs against exactly that case.

  **EVERY GESTURE IN THIS TEST IS THE HOST'S, and the seat asserts it.** `HostPumpedCommand` is
  State test 100's `PumpedUserInteraction` with one field added: it records
  `anamorph::param::insideDispatch()` at the instant it fires, and every leg checks that the answer
  is **false**. The carrier gesture is driven with raw `juce::AudioProcessorParameter` calls, which
  is what a host's own gesture looks like. So whatever protects these commands, the test proves it
  is not the depth counter — and leg G proves the converse by raising the depth as well and getting
  the same answer.

  **THE CARRIER IS BYPASS, AND THAT IS NOT A DETAIL.** The seat fires from a gesture END, so the
  carrier gesture is itself a user edit; on a SOUND parameter it becomes an undo step at the next
  poll and sits in front of every deferred command the leg then measures — which is round 25's
  ordering working exactly as designed, and it made the first version of legs A and B assert the
  wrong thing. `pid::bypass` is a view parameter: never an undo step, never in a sound signature,
  and it raises the same `listenerLock` and reaches the same `finalListener`.

  | Leg | What it delivers from inside the host's dispatch | What it proves |
  |---|---|---|
  | A | a direct `undo()` with NO transaction open | refused in **0.0 ms** against a held replacement, queued exactly once, and run whole at the next door |
  | B | a direct `redo()` | the same |
  | C | a direct `abSwitchTo` | the same |
  | C2 | `abToggle`, which does not route through `abSwitchTo` | the same |
  | D | `abCopyToOther` | the same |
  | E | `PresetManager::load` | the same |
  | F | `PresetManager::step` | the same |
  | G | `undo()` with the plug-in's OWN dispatch depth also raised | the protection does not depend on plug-in-owned dispatch: refused for the first reason instead of the third, queue still exactly one deep |
  | H | `undo()` with a real host restore PENDING | **0.2 ms**, and the drain is the admission's: the command waits for no lock and the queue empties at the next door |
  | I | three commands queued from one dispatch | they run in the order the user gave them |
  | J | a command issued inside a `ScopedUserTransaction` | the transaction's own Undo step is committed FIRST, and the deferred Undo then undoes THAT step (round 25's ordering, re-asserted against the new door) |
  | K | `saveUser` refused by the admission | R640's contract intact: `deferred`, nothing said, nothing written — then one completion with the real answer and the file on disk |

  **THE HOLDER IS NON-ANNOUNCING, AND THE WATCHDOG IS THE HARNESS'S.** Each leg parks an
  off-message-thread `getStateInformation` inside `copyStateWithRawValues` through the
  `insideDurableCapture` seam — the documented and only way to park a holder of `soundReplacement`
  that never wants a `listenerLock` (ADR-0036 §25). The cycle is therefore never actually closed,
  and a regressed tree FAILS the elapsed-time assertion instead of hanging the run; a 400 ms
  watchdog releases the holder either way. Same rule as State tests 27, 100 and 101.

  **TWO EXISTING SEAMS MOVED, because the admission holds the replacement lock across the whole
  command and they are on the wrong side of it now.** `seams.atRelativeDecision` (A/B toggle) and
  `PresetManager::beforeRelativeTarget` (preset step) exist to land a restore *after* the command's
  drain and *before* its decision (§23). With the drain inside the admission, the only point that is
  still after the fixed point and outside the lock is inside the admission itself, so the gate grew
  an `afterDrain` hook and both seams fire from there. Their harnesses spawn a host thread and
  **join** it; fired under the held lock, that join is a harness deadlock production cannot create —
  which is exactly the shape §6 of the brief forbids a test from inventing. Found by running it: the
  suite stopped at State test 61 and did not come back.

  **AND ONE ORDERING BUG IN THE GATE ITSELF, found by an existing leg rather than a new one.** The
  first version asked the nesting question before the refusal question. `pollUndoCoalesce` is itself
  an admitted command, so every command its flush runs is nested — and a command that opened a
  transaction of its own and queued work from inside it had that work ADMITTED instead of queued.
  State test 101 leg H printed `1 3 2` where it requires `1 2 3`. The order is now refusal first,
  nesting second, and the comment in `StateCommandGate.h` says why.

  **AND TWO THINGS THE MUTATION SUITE AND CI FOUND AFTERWARDS, both of them coverage rather than
  behaviour.**

  *`PresetManager::load`'s admission was the one whose deletion killed nothing (mutant M137).* Every
  other command's admission is killed by several legs; `load`'s survived because `load` is an
  admission followed by `loadAdopted`, which carries an admission of its own — so deleting the outer
  one still refuses inside a transaction, still refuses inside a dispatch and still takes the lock.
  What it loses is the DRAIN, because `loadAdopted` is contractually forbidden one (§23): the
  pending restore stays in the cell, the preset is applied, and the next drain adopts the restore
  over the top of it. **State test 50** — "the restore drain reaches a fixed point before the caller
  acts" — grew a second entry point for exactly that: a restore pending, a factory preset loaded,
  then the assertion that the preset is still the current one after a later drain. M137 now fails
  two checks.

  *State test 41's contended edits needed the retry door the rest of its walk already had.* The walk
  makes two gesture edits while a host thread saves in a loop, and `gestureEdit` polls for the
  commit itself. Since round 28 that poll is an ADMITTED command: with the saving thread inside
  `copyStateWithRawValues` it is refused and queued, `pendingGestureCommit` is still standing when
  the next gesture ends, and the two edits commit as ONE step. `macos-intel` lost that race (run
  35071437456: undo #1 landed on the restored sound, redo #1 on 0.60 — one merged step); the other
  thirteen jobs did not. Two gesture ends inside one 20/24 Hz tick have always merged — that is what
  `pollUndoCoalesce` is named for — so this is the existing coalescing window widened by the length
  of a contended one, not a new behaviour, and the merged step is coherent (the walk's later legs
  passed). What it is not is deterministic, and this walk asserts a step COUNT. Each contended edit
  now settles before the next one, which is the door production gives it.

* **Round 27 — State tests 101 and 102: the invariant gets a predicate, and `true` stops meaning two things.**

  **State test 101** (`a timer retry never runs a blocking command from inside a parameter dispatch`,
  R1390, ADR-0036 §30). Round 26 closed the flush's own wait and wrote down the half it did not
  close; this is that half.

  **THE PROBE DRIVES THE DISPATCH THROUGH `anamorph::param`, AND THAT IS THE TEST RATHER THAN A
  CONVENIENCE.** The first run of this test used a raw `driveP->endChangeGesture()` and measured
  **nothing**: the fix brackets the calls THIS PLUG-IN makes, and a raw JUCE call from the harness
  is a dispatch no part of the plug-in ever starts, so the depth read zero and every leg passed on
  the unfixed tree too. In production every gesture close goes through the wrapper — the imager's
  `endGesture`, the editor's Alt-click reset, `applyAutoGain` — so the probe spells it the same way.
  Leg J then drives the same invariant through a REAL editor control, which is what proves the
  wiring rather than assuming it.

  | Leg | Shape | The thing only this leg measures |
  |---|---|---|
  | A | a queued Undo, then a pumped **timer retry**, with a holder parked inside the command's own `applyStatePreservingView` | the defect, measured: the retry must not WAIT from inside the dispatch — and the Undo then runs at the next door, unprompted |
  | B | the same pump with `soundReplacement` held throughout | **preservation** — round 26's try still answers this one, so it passes on both trees by design, and a later change cannot take that guarantee away while satisfying round 27's |
  | C–F | a transaction closing inside the dispatch, once per command class (Undo, Redo, A/B, preset) | none of the four runs inside the extent, all four run at the next boundary, and each really took effect |
  | G | two commands queued from one pumped transaction | order preserved across the boundary, and the A/B switch really happened |
  | H | a command queued BY a deferred command | the nested enqueue is not stranded, and it runs behind the ones already in front of it |
  | I | a real edit inside the pumped transaction, then a deferred Undo | round 25's ordering at the new boundary: the transaction's own step is standing before the command runs, and the Undo pops THAT step |
  | J | a real editor, a real slider, a real JUCE attachment write | the one bracket `check-dispatch.py` cannot see — and the depth is zero after construction, after the write and after destruction |

  **THE HOLDER IS PARKED FROM INSIDE THE COMMAND**, which is what makes leg A R1390 rather than
  R651: `seams.beforeSoundReplacementWrites` fires at `applyStatePreservingView`'s last instant
  before it takes the lock, so a tree that runs the command from the timer blocks THERE, after the
  flush's own try has already succeeded and been released. It is a non-announcing holder (an
  off-thread `getStateInformation`) and a harness watchdog releases it at 400 ms, so a mutant fails
  an elapsed-time assertion instead of hanging the suite.

  **State test 102** (`a deferred preset operation reports its real result, not its queueing`, R640,
  ADR-0008 round-27 amendment).

  | Leg | Shape | The thing only this leg measures |
  |---|---|---|
  | A | a plain synchronous save | `completed`, and the completion fires once with `true` — the leg that caught the moved-from `std::function` |
  | B | an illegal name, outside AND inside a transaction | a bad name is refused NOW either way, so an open transaction cannot turn it into queued work |
  | C | a save inside a transaction | `deferred`, nothing claimed and nothing written until the boundary, then one completion saying `true` |
  | D | the same, with the write made to fail | the failure the old `(void) saveUser` discarded reaches the caller |
  | E | a foreign-rooted file, outside AND inside a transaction | a load's only failure mode is synchronous, so the deferred half has none left |
  | F | the whole save issued from inside a pumped parameter dispatch | the completion still arrives, and still only when the work is done |
  | G | two saves queued from one transaction | one completion each, in the order the user gave them, both files written |
  | H | the editor destroyed before the boundary | there is no cancellation: the completion runs anyway and touches nothing destroyed (ASan/UBSan/valgrind run this suite) |
  | I | the REAL Save button, panel and name field on a real editor | the sentence the finding actually reported: the panel stays open and Save is disabled while the save is queued, and closes when it has happened |
  | J | Queue a save that inserts a row before an absolute load. Then remove the selected file while an adopted load waits. | The original file and Width follow a resort. A vanished file fails exactly once even with a valid successor at the old index. A snapshot from the displayed menu follows the same rule. |
  | K | Save a new edit under a name that would alias an existing file after removing a separator. Also try an overlong name. | Both fail synchronously inside a transaction. Check the seeded file and dirty mark after the queue drains, then require an intentional overwrite to work. |

  | Mutation | What it changes | Result |
  |---|---|---|
  | M120 | the dispatch guard deleted from `flushDeferredCommands` — the round-26 behaviour restored | **KILLED** — 15 checks, leg A measuring **411.9 ms** against 0.1 ms |
  | M121 | `ScopedDispatch`'s destructor does not lower — an extent that never ends | **KILLED** — 42 checks: the depth only ever rises, so every deferred command strands forever |
  | M122 | `raiseDispatch` drops its `straddleArmed` guard — the `sendInitialUpdate` leak restored | **KILLED** — 20 checks, the same stranding, from a depth of 14 at editor construction |
  | M123 | `~AttachmentWitness` drops its unwind — the backstop for a control deleted mid-notification | **SURVIVED** — see below. NOT equivalent, and not claimed to be |
  | M124 | the transaction's history committed AFTER the commands | **KILLED** — State test 99 leg E and round 27's own leg I2 |
  | M125 | a refused flush clears the queue — commands dropped | **KILLED** — State test 100 legs C and D |
  | M126 | the queue walked in reverse — user order lost | **KILLED** — State test 100 leg D |
  | M127 | `saveUser` returns `completed` for work it queued — the R640 defect restored | **KILLED** — State test 102 leg C |
  | M128 | the deferred save's completion says `true` unconditionally — the failure discarded again | **KILLED** — State test 102 leg D |
  | M129 | the Save panel closes on queueing rather than on completion | **KILLED** — State test 102 leg I, on the real button and the real panel |
  | M130 | `loadFile`'s synchronous failure path does not call the completion | **KILLED** — State test 102 leg E |
  | M131 | the name check moved BEHIND the deferral — section 9 bypassed | **KILLED** — State test 102 leg B |

  **M123 SURVIVED, AND IT IS NOT EQUIVALENT — IT IS UNREACHABLE FROM THIS HARNESS.** The line it
  deletes unwinds a raise the witness still holds when it is destroyed, and the only thing that can
  leave one standing is a control deleted from inside its own notification: `juce::Slider` dispatches
  through `listeners.callChecked` with a `Component::BailOutChecker` on itself
  (`juce_Slider.cpp:368-369`, `:387-388`, `:401-402`), so a deletion there skips every remaining
  listener — including the witness's `after` hook. A host closing the editor from inside a pumped
  attachment write does exactly that; the suite cannot, because the before hook and the attachment
  are both JUCE's or the editor's and a test can only append a listener BEHIND the after hook, where
  it is too late to delete anything. Killing it would need a production seam whose only purpose is to
  make this mutant killable, and that seam would itself be untested. **Recorded as a survivor with
  its reason, not dropped and not called equivalent** — the rule this repository has applied since
  round 15's M57 and round 20's M71.

  **AND ONE ROUND-27 CHANGE HAS NO MUTANT AT ALL, WHICH IS ALSO RECORDED.** The A/B letter's tick
  reconciliation (`timerCallback`, and see the sibling-audit note) is a `repaint()` request. JUCE
  exposes no public accessor for a component's pending repaint region, and painting the component
  into an image bypasses the defect entirely — `ABControl::paint` reads `abActiveSlot()` live, so it
  always draws the CURRENT slot; the bug is that nothing ever asks it to draw. There is therefore no
  headless observable, the change carries **no** regression leg, and its correctness rests on
  inspection plus the three reconciliations immediately above it in the same function that it copies
  exactly. Said here rather than left to be assumed from the absence of a row.

  **LEG D NEEDED A NON-EMPTY DIRECTORY, AND THE FIRST VERSION PASSED VACUOUSLY.** An empty directory
  at the target path was supposed to make `File::replaceWithText` impossible; measured, the move onto
  it succeeded, the leg reported success and asserted the wrong thing about a setup that did not
  hold. A directory with a child in it cannot be replaced by a file on any platform. Recorded because
  it is the same lesson as M114's: only running a leg tells you whether its premise is true.

  **THE SUPPRESSION FILE SHRANK, AND THAT IS THE ROUND'S BEST EVIDENCE.** `tests/tsan-suppressions.txt`
  carried FOUR deadlock entries after round 26. Run on the round-27 tree with `print_suppressions=1`
  it matched only two — `WriteFromInsideAGestureOpen` and `PumpedUserInteraction` — which trips CI's
  *"Every TSan suppression still matches something"* step, whose whole purpose is that a dead entry
  is silent. Re-run with suppressions OFF, the full suite raises **two** lock-order reports where the
  round-26 tree raised four, and the two that are gone are State test 93's `HostSeat` and State test
  98's `PumpFromGestureEnd`: both reach `apvts.copyState()` through `pollUndoCoalesceFromTimer`, and
  both pump from a gesture the PLUG-IN opened, so the round-27 predicate reads non-zero and the tick
  does nothing. Their entries are therefore **deleted**, per the file's own rule — never broadened —
  and the deletion is what makes a regression loud: re-open either door and the report comes back
  with nothing left to absorb it.

  **THE ONE THAT SURVIVES SAYS EXACTLY WHERE THE BOUNDARY IS.** State test 100's report reaches
  `copyState` through `flushDeferredCommands` -> `pollUndoCoalesceAdopted`, and the flush did not
  refuse because the gesture it is nested in was opened with a RAW
  `juce::AudioProcessorParameter::beginChangeGesture` in the harness — deliberately, because that is
  what a host's own gesture looks like and a host's dispatch raises no depth of ours. So the measured
  boundary is the one `src/ParameterDispatch.h` claims and no more: every door whose dispatch this
  plug-in starts is closed; a dispatch the host starts is not seen. `docs/FUTURE_RISKS.md` RISK-009
  records that as still OPEN rather than rounding it up to closed.

  **AND THE `linux` JOB WENT RED ON A PROBE THIS ROUND DID NOT TOUCH, which turned out to be the
  probes' own drain.** The ADR-0046 completion step reported `TOTAL OUT-OF-RANGE WRITES: 1` at
  `spin 40` — 1 in 1200, which is the exact figure `--band-move-probe`'s own header records as its
  residual false positive. Round 27 changes nothing in the band-move path: the whole
  `SpectrumImager.cpp` diff for this round is the include plus fifteen one-for-one
  `anamorph::param::` substitutions, and ~58 000 local samples score 0.

  The cause is in the harness, and it is shared by **five** probes. The automation lane published
  `writing` INSIDE its inner loop, *after* reading `phase`, while the GUI stopped it with
  `phase = 0; while (writing) {}`. A drain that sampled `writing` in that gap saw `false` while one
  more `setPlain (bandsP, …)` was still to come; that late write lands in the NEXT iteration,
  between `reset()` and the press, so the press latches a count the lane was supposed to be too
  late to change — and a four-band move writing `freqP[2]` is then **correct** and counted as a
  defect anyway. Fixed by publishing `writing` BEFORE reading `phase`, with both accesses
  `seq_cst` (release/acquire on two objects is the store-buffer shape and leaks the same way; the
  in-source comment carries the total-order argument).

  | tree | 50 µs forcing on the gap | presses latching a count ≠ 3 | "defects" per 1200 |
  |---|---|---|---|
  | round-27 head, old drain | on | 3 | 2 |
  | round-27 head, new drain | on | 0 | 0 (nine runs) |
  | round-26 head `24b7400`, old drain | on | — | 3, 4, 2 |
  | round-27 head, new drain | off | 0 | 0 (~58 000 samples) |

  The round-26 row is the attribution: the hole predates every line of round 27. All six
  CI-gated probes — `--split-snapshot-probe`, `--add-target-probe`, `--add-edge-probe`,
  `--band-move-probe`, `--band-move-adopt-probe`, `--solo-alias-probe` — exit 0 on the fixed
  harness. **Nothing about what the probes measure changed**: the fix only makes the lane actually
  stopped where every one of them already intended it stopped, so it can remove false positives
  and cannot hide a true one.

* **Round 26 — State test 100, and a door that may not wait.**

  Round 25 put the BLOCKING poll at the user transaction's outermost `1 -> 0` boundary. **State
  test 100** (`the deferred-command flush never waits for a whole-sound replacement`, R651,
  ADR-0036 §29) builds the nesting that makes that a deadlock and measures it.

  **THE NESTING IS THE TEST.** Round 25's probe had the transaction as the OUTER thing and the
  pumped command as the inner one; R651 needs the opposite. `PumpFromGestureEndOf` is a host seat
  that delivers a whole USER INTERACTION: a bare knob gesture closes, the host pumps from that
  `endChangeGesture`, and the pump dispatches the Add-band click — so the entire transaction, its
  deferred command and its close all run with JUCE holding mbDrive's `listenerLock`.

  **Measured, on the round-25 tree** (leg B, with a non-announcing holder of `soundReplacement`
  parked inside `copyStateWithRawValues`):

  ```
  [leg B] with the replacement lock HELD, the pumped transaction took 412.4 ms (holder still parked: no)
  ```

  It waited until the harness released the holder. On the fixed tree the same line reads
  `0.0 ms (holder still parked: yes)`.

  **THE HOLDER IS NON-ANNOUNCING, AND THAT IS DELIBERATE.** It is an off-message-thread
  `getStateInformation`, which reaches `copyStateWithRawValues` (ADR-0036 §25) and never wants a
  `listenerLock` of its own — so the cycle is never actually CLOSED and a mutation of the fix FAILS
  the leg instead of hanging the suite. The other half is not in doubt and is not re-measured here:
  `applySoundTree` holds the lock across `apvts.replaceState`, and round 25 captured a thread under
  gdb doing exactly that, blocked in `sendValueChangedMessageToListeners`.

  **AND THE PROBE HAD TO BE RENAMED, WHICH IS A FINDING ABOUT THE SUPPRESSION FILE.** Its first
  name was `PumpFromGestureEndOf`, and TSan's suppression matching is by SUBSTRING — so the
  round-24 entry `deadlock:PumpFromGestureEnd`, written for a different type, silently absorbed the
  new probe's reports as well. The only visible symptom was the matched-suppression count moving
  from 5 to 6, which is exactly why `print_suppressions` is on and why a count is checked rather
  than an exit code: an over-broad entry swallowing a NEW report is the failure mode
  `tests/tsan-suppressions.txt` exists to prevent, and it nearly happened to a test written in the
  same round. The probe is now `PumpedUserInteraction`, which no entry matches, so whatever it
  reports is reported. **The general rule for future probes: a new harness type must not share a
  prefix with any existing suppression string.**

  **THE WATCHDOG IS THE HARNESS'S, NOT THE PRODUCT'S.** A second thread releases the holder after
  400 ms. On the fixed tree it is tidy-up; on a tree where the flush waits, it is the only thing
  that can wake a message thread stuck holding a `listenerLock`, which is what turns a hang into a
  failing assertion.

  | Leg | Shape | The thing only this leg measures |
  |---|---|---|
  | A | the pumped transaction, nothing holding the lock | the control: the nesting is really built, and with no contention the flush completes at the boundary exactly as round 25 left it |
  | B | the same, with `soundReplacement` HELD | the defect: the message thread must not WAIT from inside the dispatch — and nothing is dropped, the next door does both in order |
  | C | a refusal, then no user action at all | the TIMER door retries it, so a refused flush cannot strand its queue |
  | D | two commands and a NESTED transaction, across a refusal | the inner close releases nothing, the outer close releases nothing while the lock is held, and the retry runs BOTH in the order the user gave them |

  | Mutation | What it changes | Result |
  |---|---|---|
  | M110 | the round-25 BLOCKING door restored at the flush | **KILLED** — leg B measures 412.4 ms, 3 checks |
  | M111 | the refusal consumes the queue anyway (moved before the try) | **KILLED** — legs C and D: the commands are dropped |
  | M112 | the transaction's history is committed AFTER the commands | **KILLED** — State test 99 leg E |
  | M113 | the retry doors removed | **KILLED** — legs C and D: the queue strands |
  | M114 | the flush becomes eligible at an INNER transaction boundary | **KILLED** — the suite does not terminate (see below) |
  | M115 | the flush's re-entrancy guard removed | **KILLED** — leg E |

  **M114 AND M115 SURVIVED THEIR FIRST RUN, AND THE REASON WAS A DUPLICATED GUARD.** Both rules
  were written twice — once in `flushDeferredCommands` and once at each of its three call sites —
  so the caller's copy answered before the callee's could be wrong, and the mutant never produced
  the behaviour it was written to produce. This is round 25's M103 lesson repeating: a mutant that
  cannot express its own defect is a bad mutant, not an equivalent one. The guards now live in ONE
  place, the function whose rule they are, and the call sites call it bare.

  **M114 KILLS BY NON-TERMINATION, AND THE MECHANISM IS WORTH THE SPACE.** With the depth guard
  gone the flush becomes eligible at an INNER transaction boundary — where the depth is still
  non-zero — so the first deferred command reaches `deferWhileUserTransactionActive`, is told a
  transaction is open, and **re-defers itself into the loop that is running it**. The suite spins in
  State test 99 leg D (the preset step, which defers at its outermost entry point). That is not a
  tidy failing assertion, and it is recorded as what it is; it also corrects a loose sentence round
  25 left in `endUserTransaction`, which said the flush "cannot spin" because "a command is only
  ever queued by a real user action the host pumped in". Leg E disproves the second half — it
  queues a command from inside a command, with no user action anywhere. The real reason the loop
  terminates is the depth guard: a command runs at depth zero, so it cannot re-queue itself, and the
  only way to add to the list is to open a transaction first.

  **M115 NEEDED A NEW LEG, NOT A NEW SPELLING.** The flush moves its queue into a local before
  running anything, so a re-entrant flush that finds the list empty is invisible — with one command
  in flight the mutant is genuinely unobservable. Leg E puts TWO commands in the queue and has the
  first one open a transaction that queues a THIRD: guarded gives `1 2 3`, unguarded runs the third
  at the inner close and gives `1 3 2`. That is the guard's only observable job, and it is now
  covered.

* **Round 25 — State test 99, and the door round 24 left open.**

  Round 24 stopped the undo POLL from committing half a topology. A poll is not the only thing a
  pumped message loop can deliver. **State test 99 (`a state-replacing command does not run inside a
  user transaction`, R1279-1283, ADR-0008)** arms the same host seat with a COMMAND instead — Undo,
  Redo, a preset step, an A/B switch, an A/B Copy — and every one of them reaches the message thread
  the ordinary way, as a button's `onClick`.

  **Measured before the fix, leg B:** after an Add-band click interrupted by a re-entrant Undo,
  `bands 3, solo 0x4, Drive 3.00`; one Undo of the recorded step gave
  `bands 2 and solo 0x4 disagree`. The corruption is not the value restore — it is
  `resetBatchOwnership()`: the stores the burst had already issued lost their declarations, the ones
  still to come declared into a fresh batch, and the step that was committed described only the tail
  of the action. R1092's mixed topology, by another door.

  **THE PROBE IS COMMAND-PARAMETERISED ON PURPOSE.** `CommandFromGestureEnd` holds a
  `std::function`, because the question is never about one command: it is about what a state
  replacement does to a transaction. `toFire` is a count rather than a flag so one leg can dispatch
  TWO commands from a single pumped close, which is the only way to see what a queue does with more
  than one.

  **The legs, and what each one alone can see.**

  | Leg | Shape | The thing only this leg measures |
  |---|---|---|
  | A | the same Undo with no transaction running | the command itself is not the defect and still works |
  | ordering | one Undo, deferred | the transaction's step is committed BEFORE the command, so the Undo pops the Add and the user's earlier edit is untouched — the reverse order would have popped the earlier edit and left the Add standing |
  | B | Undo | every state Undo can reach is a whole topology |
  | C | Redo | a deferred Redo finds an empty stack — the Add cleared it, as any new user action does — which is EXECUTION, not a drop |
  | D | preset step | the Add is still a step of its own BENEATH the preset switch; `onAboutToLoad`'s flush skips during a transaction, so a load allowed to run inside one deletes that step rather than reordering it |
  | E | A/B switch and Copy | `abSwitchToAdopted` calls `syncCommitted()`, which clears `pendingGestureCommit` — the only command that DELETES the step outright, and therefore the only leg that can see a wrong commit order |
  | F | nested transactions | only the outermost `1 → 0` releases |
  | G | two commands from one close | both run, in order, neither coalesced away |
  | H | nothing deferred | round 24's timing is byte-identical — the press still leaves its commit to the poll that follows it |
  | I | a HOST RESTORE adopted through the timer door | the ninth entry in the command matrix, and the only one this round FOUND rather than inherited |
  | J | a command stranded in a transaction a COMMAND started | the flush DRAINS rather than flushing once, so a nested deferral is bounded and not merely not-erased |

  **Legs D and E were each strengthened after a mutation survived them**, and that is the useful
  part of this round's record. The first version of leg E asked only "is the topology whole and was
  the switch honoured" — both true under a wrong commit order, because an A/B switch replaces
  everything either way. What it could not see was that the Add's undo step had been DELETED. Leg D
  had the same hole for the preset path. Both now assert that the transaction's own step survived
  and undoes to the whole topology, which is what kills M104, M105b and M106.

  | Mutation | What it changes | Result |
  |---|---|---|
  | M101 | `undo()` executes immediately during a transaction | **KILLED** — 7 checks |
  | M102 | deferred commands are DISCARDED instead of queued | **KILLED** — 5 checks, including the "HONOURED, not dropped" ones |
  | M103 | released at the INNER boundary (with the depth forced to zero so it really runs) | **KILLED** — leg F |
  | M104 | the commit before the commands is removed | **KILLED** — leg E |
  | M105 | only Undo protected; Redo, A/B and preset left bare | **KILLED** — legs C, D, E |
  | M105b | the PRESET guards alone removed | **KILLED** — leg D |
  | M106 | the commit is performed AFTER the commands | **KILLED** — leg E |
  | M107 | nothing is ever deferred (the pre-round-25 tree) | **KILLED** — 13 checks |
  | M108 | the non-blocking drain no longer refuses inside a transaction | **KILLED** — leg I, by two independent oracles |
  | M109 | the flush walks its queue ONCE instead of draining | **KILLED** — leg J |

  **Two mutations survived their first run and neither was called equivalent.** M103's first spelling
  dropped only the outermost-depth test in `endUserTransaction`, and the command re-deferred itself
  through the depth check inside `deferWhileUserTransactionActive` — so the mutant never produced the
  behaviour it was written to produce. M104's first spelling was masked by `undo()`'s own
  `pollUndoCoalesce()`, which commits the step on the way in. Both were re-spelled to produce the
  forbidden behaviour for real (M103 forces the depth to zero around the flush; M104 is measured on
  the A/B path, which has no such flush), and both then died. A mutant that cannot express its own
  defect is a bad mutant, not an equivalent one.

  **LEG I FAILED WHEN IT WAS FIRST WRITTEN, AND THAT IS WHY IT EXISTS.** It was written to assert
  that a host-restore adoption reached re-entrantly through `pollUndoCoalesceFromTimer` would
  truncate the burst coherently — the drain is the FIRST line of that door, ahead of round 24's
  guard. It reported instead `bands 3, solo 0x4` after the click and
  `undo step 1 left bands 2 with solo 0x4`: R1092's mixed topology, through the adoption. The burst
  did not abort because ADR-0036 §12 makes `reinstallRestoredSound` deliberately SKIP the sound half
  when `soundSetGen` has not moved since the decode, so the adoption changed no parameter the burst's
  guards test and ran its TAIL anyway, wiping `pendingGestureCommit` and the batch ownership. The fix
  is a refusal rather than a queue — a restore cannot be lost by refusing, because nothing is
  consumed and the cell keeps it whole for the next door. The leg now measures all three halves: that
  nothing was adopted inside the transaction, that the restore was adopted at the very next door
  anyway, and that the add completed as one coherent topology.

  **AND LEG I FIRST DEADLOCKED THE HARNESS, which is a fact about the harness and not the product.**
  Its first construction handed the restore over from inside the gesture-end callback and joined the
  thread there. Measured under gdb: the message thread in `std::thread::join()` at `setSoloMask`'s
  close, holding mbSolo's `listenerLock` — JUCE takes it across the whole listener call
  (`juce_AudioProcessorParameter.cpp:101-108`) — and the restoring thread in
  `sendValueChangedMessageToListeners` waiting on that same lock, because `apvts.replaceState` has to
  write mbSolo. No host produces that shape: one that pumps from a gesture end does not also block
  the pump on a thread of its own that is writing the same parameter. The leg was rebuilt around the
  PRODUCTION shape instead — the restore arrives earlier, on its own thread, and is still in the cell
  when the message thread reaches a door re-entrantly — which is also the shape that isolates the
  adoption as the thing that mutates state.

* **Round 24 — State test 98, and the class the finding named only two members of.**

  **State test 98 (`a multiband topology change is one user action, so it is one undo step`, R1092,
  ADR-0008)** drives the SHIPPED `mouseDown` / `mouseDrag` / `mouseUp` handlers and a host that pumps
  its message loop from the gesture-end callback it has just been handed. Nothing in it is a
  harness path: the press is the editor's, the transaction is `addBandAt`/`removeBand`, and the pump
  is the `HostSeat` shape RISK-009 and ADR-0036 §26 already accept as production.

  **The measurement, before the fix:** one Add-band click on a two-band layout with band 1 soloed,
  then one Undo — `bands 2 (started 2), solo 0x4 (started 0x2), more undo available: yes`. 0x4 names
  band 2 in a two-band layout, and `SoloMonitor::process` masks it with `((1 << bands) - 1)` down to
  nothing, so the user's soloed band is silently gone in a layout no completed action produced.

  **WHY THE PUMP LANDS WHERE IT DOES, which is the whole of the reachability argument.**
  `AudioProcessorParameter::endChangeGesture` notifies every `AudioProcessorParameter::Listener`
  first — the processor among them, which is what drops `openGestures` to zero and raises
  `pendingGestureCommit` — and only THEN the `finalListener`, which is
  `AudioProcessor::ParameterChangeForwarder` and which fans out to every `AudioProcessorListener`,
  i.e. to the host (`juce_AudioProcessorParameter.cpp:102-108`,
  `juce_AudioProcessor.cpp:1476-1487`). The host therefore arrives with the processor's bookkeeping
  already done and both of the poll's eligibility tests already satisfied. This is the dispatch order
  round 23 measured for the OTHER direction (reverse registration order among the parameter
  listeners); the same reading answers this question too.

  **The seven legs are the §5 matrix.** A is the control (no pump, one add, one step). B is the add
  under the pump. C is the removal, reached by the shipped drag-out-to-delete gesture. D lands host
  automation on a parameter the transaction never touches, from inside the burst, and checks it is in
  NO user step — the transaction holds the poll open longer than before, so the first question to ask
  is whether that window collects somebody else's writes; it does not, for ADR-0008's own reason. E
  is the no-op: at the four-band cap every add is refused and nothing is recorded. F is the crossover
  reset and its spread. G is Apply Gain.

  **Two of the seven cover code the finding did not name, and that is the point of the sweep.**
  `resetCrossover` and `commitFreqEditor` store the primary INSIDE a gesture, close it, and only then
  call `spreadSplits` — so splitting there is **R515's defect (round 15) arriving through a different
  door**, one Undo putting the reset back and leaving the pushed neighbours where the reset shoved
  them. `applyAutoGain` is code ROUND 23 wrote: two read-back stores, two gesture brackets, and the
  first one's close is a commit point. Leg F measures `the Alt-click reset moved 2 of the three
  splits`, which is its own non-vacuity check — a reset that spread nothing would prove nothing.

  **Mutations M96-M100, and what each one is for.** They are not five spellings of one mutation: each
  attacks a different sentence of the decision, and the failure counts differ accordingly.

  | Mutation | What it changes | Result |
  |---|---|---|
  | M96 | the `\|\| userTransactionDepth > 0` guard removed | **KILLED** — 11 checks, legs B, C, D, F and G |
  | M97 | the guard DISCARDS `pendingGestureCommit` instead of skipping | **KILLED** — 14 checks; the step vanishes entirely rather than being made whole |
  | M98 | the scope begins AFTER `setSoloMask`, i.e. the commit moves back to the inner boundary | **KILLED** — 4 checks, legs B and D |
  | M99 | only `addBandAt` is protected; `removeBand` left bare | **KILLED** — 4 checks, leg C alone |
  | M100 | `endUserTransaction` is a no-op, so no transaction ever ends | **KILLED** — 44 checks across the whole suite |

  **M97 is the one to read.** It is the difference between "the poll waits" and "the poll throws the
  commit away", and the symptom of getting it wrong is the opposite of the defect: no undo step at
  all rather than two. A guard written as a discard would have passed a test that only asked "is
  there exactly one step", which is why legs B, C, F and G each assert the CONTENT of the step as
  well as its count.

  **The suppression file grew by one, and round 21's "it did NOT grow" bullet below is history rather
  than a rule.** State test 98's host double polls from a gesture-end callback — the seat `HostSeat`
  occupies, through a different type — so TSan reports the same APVTS-vs-`listenerLock` pair under a
  stack neither existing entry names. The cycle still cannot close, and the reason is one line of
  round 21's own fix rather than a repeat of its argument: `pollUndoCoalesceFromTimer` takes its
  `ScopedTryLock` on `soundReplacement` BEFORE the poll body and holds it across all of it, so the
  `listenerLock` → `copyState` order this report names is taken with `soundReplacement` already held
  by that thread; the other order takes it first too; and had a host thread been holding it, the try
  would have FAILED and the poll would never have reached the APVTS lock. `PumpFromGestureEnd` is a
  test type, so a real host-vs-host inversion on these locks is still reported. Measured on the fixed
  tree: `Matched 5 suppressions` across **3 entries** — `3 deadlock:HostSeat`,
  `1 deadlock:WriteFromInsideAGestureOpen`, `1 deadlock:PumpFromGestureEnd` — which is what CI's
  "every suppression still matches something" step asserts.

* **Round 23 — State test 97, and the two survivors round 22 left standing.**

  Round 22 recorded M87 and M88 as unkilled rather than as equivalent, and gave a harness reason for
  each. Both reasons were wrong, and the mutation record is the only thing that made that findable.

  **State test 97 leg A (`the deferred baseline`, M87).** `syncCommitted (mayBlock = false)` may fail
  its try on `soundReplacement` and leave `committed` describing the session the adoption has just
  REPLACED; it raises `committedNeedsResync`, and the repair is the FIRST line of
  `pollUndoCoalesceAdopted`, ahead of every branch that pushes. An undo entry takes its `before`
  name, baseline and selection from `committed` (`applyUndoEntry`), so without the repair the next
  ordinary gesture pushes a step whose `before` names the PRE-restore session and one Undo moves the
  preset identity to a session the user never left.

  The window is reached through **`seams.afterRestoreTake`**, which fires AFTER the take's own
  acquisition has been released and BEFORE the tail that snapshots. A non-announcing holder parked
  from there — the durable capture behind a host save, §25 — is therefore still holding when
  `syncCommitted` makes its try, while the take it could not have blocked has already succeeded.
  Parking it BEFORE the door instead is a different test: there the take fails and nothing is
  adopted at all, which is State test 95's own subject. That is the whole of round 22's error: it
  looked for one seam that could do both jobs, and the two jobs are on opposite sides of one lock
  release.

  **The repair was DEAD CODE under this suite until leg A, and that was measured rather than
  inferred.** A temporary `printf` on `syncCommitted`'s deferral arm — the `else` that raises
  `committedNeedsResync` — fires **exactly once across 3 505 checks**, inside leg A. Every other
  leg that parks a holder on `soundReplacement` parks it BEFORE the door runs, so under §27 the take
  fails, nothing is consumed and the tail that snapshots is never entered at all. That is why
  deleting the repair changed nothing: the flag it consumes was never raised.

  **State test 97 leg B (`the door the shipped editor picks`, M88).** ADR-0036 §26 made both TIMER
  doors non-blocking because a timer is a MESSAGE-QUEUE CONSUMER and can be inside a host's pump with
  a parameter's `listenerLock` held (RISK-009). The editor's 24 Hz tick is one of those consumers,
  and `juce::Timer::callPendingTimersSynchronously()` runs every DUE timer on the calling thread with
  no message loop — so the shipped wiring can be driven directly, and `timerCallback` need not be
  reachable (it is private, and `juce::Timer` is a private base; nothing in production was opened up
  for this leg). With a non-announcing capture parked, the correct door reaches neither the drain's
  acquisition nor the poll body; the blocking door waits for both. Measured under M88: the slowest
  pass took **4387 ms**, the poll body was entered, and the restore was consumed — three checks, each
  failing for its own reason.

  **`seams.insidePollBody` is what makes leg B specific to the editor.** Two timers are live in that
  leg, and only `pollUndoCoalesceAdopted` fires that seam:
  `AnamorphAudioProcessor::timerCallback` drains and never polls. A poll-body entry on the owner
  thread during those passes can therefore have come from nowhere but the editor's tick.

  **A parked replacement alone would prove nothing, and that is the other half of the leg.**
  `pollUndoCoalesceAdopted` early-returns when the sound generation has not moved and no gesture
  commit is pending, and in that state NEITHER door reaches a lock — a leg that parks a replacement
  and pumps an idle editor measures 0 ms on both builds. Leg B's work is the PENDING RESTORE, so the
  contention is on the very first thing the tick does: the blocking door's drain takes
  `soundReplacement` for the take itself.

  **A FIXED SLEEP MADE THE LEG VACUOUS, and it was caught by measurement, not by reading.** The first
  version slept 100 ms and called `callPendingTimersSynchronously` once; it passed under M88, and a
  temporary `printf` in `timerCallback` showed why — the tick had not fired at all. Due-ness is
  decided by JUCE's `TimerThread`, which with no message loop consuming its `CallTimersMessage`
  re-posts on a 300 ms wait and so advances the countdowns in coarse steps. The leg now starts a
  **witness timer** immediately after the editor's, at the same rate, so the two are due in the same
  pass, and it drives passes until the witness counts one — timing each PASS rather than the waiting
  around it. This is leg L's lesson again in a different mechanism: a leg that reaches nothing proves
  nothing, and only its own failure under the mutation said so.

* **Round 21 — the suppression file did NOT grow, and the reason is worth reading before editing
  it.** `deadlock:HostSeat` still matches — 3 times, measured on the fixed tree — because TSan's
  deadlock detector keeps a PAIRWISE lock-order graph and the tree still contains both orders.
  Reading the stacks with the suppressions off also corrected round 20: BOTH orders of that report
  are taken with `soundReplacement` already held, and were before this round too, so the
  APVTS-vs-`listenerLock` pair could never close. The cycle that could hang was on
  `soundReplacement` itself. The entry's justification has been rewritten to say both things,
  because it used to call itself a placeholder for an owner decision and to name the pair that was
  never the reachable one.

* **Round 20 — State test 93, and the leg that exists for exactly one mutation.** The proofs are
  legs **A** (a combo selection whose close the host both poisons and polls), **E** (the same with a
  second gesture in the batch) and **J** (the same with a control notification nested inside the
  one under test). A, E and J each fail at `e9a0353`.

  **Leg J was added because M79 survived without it.** M79 makes `restoreAttachmentRequest` clear the
  request instead of handing back the previous one — which is only observable when one control's
  notification runs INSIDE another's, and no other leg nests. Rather than record M79 as an equivalent
  mutant, the leg that distinguishes it was written: the host answers the combo's write by moving
  Drive *notifyingly*, so Drive's attachment drives Drive's slider and Drive's witness pair runs
  nested. M79 is now killed, by leg J alone.

  **Leg B is a control, and the measurement is why.** It drives the identical shape on a Button.
  Every toggle in this editor drives a `RawBool` (`getNumSteps() == 2`), so the only value a host can
  install that is not the one the user just produced is the one the user just left — which restores
  the committed sound, and the batch's `sig != committedSig` gate then correctly records nothing.
  A two-valued parameter cannot carry a WRONG endpoint, so the button case is recorded as a control
  even though the review named buttons alongside combo boxes. Legs C, D, F, G, H and I are controls
  too: the round-18 case without a poll, the poll without a host write, unrelated automation, the
  slider path (structurally out of reach), round 19's refusal with a nested poll on top, and a wheel
  notch.

  **Two control legs failed on their first run, and the harness was wrong, not the code.** Legs G and
  I read "what the user produced" from the PARAMETER, which the host had already overwritten by that
  point; they now read it from the control, which is what the witness records. Recorded because the
  same mistake made a leg of round 18 pass against the defect.

* **Round 20 — the test found a second thing, and the suppression file grew for it.** State test 93
  is the first test here to drive `pollUndoCoalesce` from inside a gesture dispatch, and TSan's
  deadlock detector reported a lock-order inversion between a parameter's `listenerLock` and the
  APVTS lock. It is NOT the RISK-009 shape: its second edge is what a host that pumps inside its
  gesture-end callback does, so it is reachable in a shipped build. A second suppression entry names
  the harness type (`HostSeat`) so the suite stays meaningful, the risk is recorded in
  `FUTURE_RISKS.md` under RISK-009, and the fix — a threading-model change — is left to the owner as
  an architecture-review item. `tests/tsan-suppressions.txt` now has two entries and TSan's per-entry
  breakdown has two lines, which is what the `tsan` job's "every suppression still matches something"
  step requires.

* **Round 19 — State test 92, and the one leg that is a control rather than a proof.** The refusal
  path is shared: every split and every bandwidth store in the multiband display goes through the one
  `SpectrumImager::storeOwned`, so a leg that reaches the refusal reaches it for all of them. Legs B
  (bandwidth drag, no earlier store standing), C (several notches, the last refused) and E (the
  standalone notch) each failed at `98464db` and each is killed by all four round-19 mutations.

  **Leg D is a control, and its measurement is printed rather than asserted away.** It drives the
  same refusal on a split-frequency store, and the split is left holding the controller's value —
  but no undo step is recorded for it, before the fix as well as after, so this leg never reached the
  window the other three reach. Recorded as a control for the split path rather than as a second
  proof, because a leg that passes for a reason the round did not establish is not coverage. Legs A,
  F, G and H are controls too: a store that stood, a refusal sharing a batch with a later gesture,
  automation after a completed batch, and the round-18 attachment path driven through the real Drive
  knob so that the refusal rule cannot be bought at its expense.

* **M71 SURVIVED and is an EQUIVALENT mutant, proven rather than assumed.** It removes
  `noteOwnedParamEndpoint`'s refusal to state an endpoint for a parameter the batch does not own.
  Both of its effects are unobservable. The `batchCloseValue` it writes for an unowned slot can never
  be read — `pollUndoCoalesceAdopted` gates on `batchOwnedParam` before it looks at either endpoint —
  and it is overwritten the instant the parameter becomes owned, because `noteFirstOwnership` seeds
  BOTH ends from the value at the open. The episode bit it sets can only make a later close skip a
  live read for a parameter whose `before` and `after` are then equal, which the poll drops either
  way. Legs I and J assert the behaviour the refusal states and pass with the mutation applied; they
  are controls, not kills. The refusal is kept as a local statement of the contract — a reader should
  not have to reconstruct that two-step argument — and is documented here as defence in depth rather
  than as covered code.

* **Three legs were RE-BASED by the amendment rather than extended, and the previous expectation is
  recorded in each.** **86 legs I and J** asserted that a burst whose own store was refused did not
  extend the previous scroll, which was true only because that burst recorded a whole-state step whose
  only content was the host's write; under the amendment it records nothing and one Undo correctly
  reaches the scroll before it. **86 leg V** asserted that an empty press's step "stands between the
  automation and the scroll"; there is no such step now, and what the leg asserts instead is that the
  host's write is not undoable at all. Legs O and X, which printed measurements for three rounds
  because the implementation and the intended rule disagreed, became assertions in the same change.

* **State test 88 — a wheel notch inside a KNOB press belongs to that press** (ADR-0053, task
  sections 2, 3 and 4). **A** is a rotary knob, **B** the numeric value box under it — a different
  drag model entirely, mapping `downProp + (-dragY)/180` and never consulting JUCE's drag state — and
  **E** the Settings Persistence bar, which is `LinearHorizontal` with `snapsToMousePos`, so its drag
  does not anchor at all and every event recomputes from the absolute cursor x. Each of those three
  ends on the same check: the cursor is returned to where it was before the notch, and the value must
  not return with it. An implementation that writes the value and forgets fails exactly there and
  passes everything else.

  **Leg J is the one-notch-means-one-notch measurement** (round 11), and it is the only leg in the
  suite that synthesises a trackpad-sized delta: `deltaY = 0.5/256`, one macOS precise-scroll unit,
  because a mouse wheel's 1.0 is ~250 times Amount's 0.001 interval and would pass either way. It
  measures the SAME 20 notches twice — inside a press and with no button held — and asserts the two
  travels agree to within half an interval. Before the fix they were 0.0000 and 0.0200: JUCE floors
  a notch to one interval of value movement and the in-drag path did not. The tolerance is half a
  grid step rather than bit-equality because both halves snap to the same grid from different points
  on it; the failure it exists to catch is twenty whole steps wide.

  **Leg K is ADR-0052 one control family further out** (round 11): an Option/Alt-click on a knob
  already at its default used to bracket the reset in a change gesture and run the sweep animation
  for a `setValue` JUCE then dropped. `CountGestures.opens == 0` with the value unchanged, and the
  control immediately after it — a reset from anywhere else — still brackets exactly one gesture.

  **Leg L is the other half of leg J's rule, and it exists because leg J's fix created the hazard
  it measures.** JUCE dedupes wheel events on `e.eventTime` for a stated reason — *"since we're
  going to bump the value by a minimum of the interval, avoid doing this twice"* — so the filter
  and the floor are one mechanism, and giving the in-drag path the floor without the filter would
  make a held control move TWICE as far as an unheld one on any platform that sends a notch twice.
  The leg sends two events bearing ONE timestamp, which is exactly the input JUCE's filter is
  written against, so it needs no platform and no device: once to the knob during its own drag,
  once to the value box during its (each keeps its own stamp), each with the standalone path as the
  control.

  **Every leg of test 88 stamps its events from its own instant, five seconds past the leg
  before** (`legStamp`, declared once above leg A), and that separation is load-bearing rather
  than cosmetic. `juce::Time` is millisecond-resolution, and the first CI run carrying leg L
  failed on the macOS **arm64** host — and only there; the same binary under Rosetta reported
  `3079 checks, 0 failure(s)`. The failing check was `leg L: the box takes the first notch`, the
  leg's own premise: leg I delivers its notch to the KNOB, which forwards it to the child holding
  the drag — the very value box leg L then scrolls — so leg I stamps that box's `lastNotchTime`,
  and one shared millisecond was enough for the duplicate filter to discard leg L's FIRST notch.
  Leg L cannot dodge this with the `++seq * 7 ms` step the other legs use, because a pair of
  events sharing ONE stamp is its entire input.

  The separation is per leg rather than per stanza because the hazard is not leg L's alone.
  Collapsing `legStamp` to a single instant (`return suiteBase;`) — the limit case of a host fast
  enough to run every leg inside one millisecond — fails **three** checks, not one: leg L's box
  premise and both of leg I's assertions. That collapse is the standing probe for this rule; it
  is what proves the offsets are doing work. Nothing under test compares an event time to the
  wall clock or to another event's — JUCE's `Slider` and both in-drag handlers only ever ask
  whether two stamps are EQUAL — so a base in the future is indistinguishable from "now" to
  everything the legs exercise. **The rule: a stamp that must be shared has to be unique to the
  leg sharing it, or running the legs faster changes what they measure.**

  **Legs U and U2 are the poll's own boundary, and they need a seam because nothing else can reach
  it.** The poll samples the sound generation on its first line, builds the signature, and only then
  captures `committed` from the live parameters — so a host write landing in between is inside the
  baseline the poll commits while the sampled generation does not name it, and the next gesture reads
  a clean batch as carrying somebody else's write. Nothing the poll body calls re-enters a parameter
  write (the signature only reads; `currentStateSet` copies the tree and JUCE suppresses its own
  write-back callback while flushing), so the race is cross-thread only and no reordering of calls in
  a leg can produce it. `Seams::insidePollBody` fires once, immediately after the signature is built,
  and the legs arm a one-shot gesture-less write there. That is faithful rather than a shortcut:
  every consumer of this window reads only the relaxed counter and live parameter values, so a write
  made on the test thread at that program point is indistinguishable from a host write that landed
  there. Leg U lands it in the poll's non-gesture FOLD; leg U2 lands it in the branch that COMMITS a
  step. Two legs because the edge is taken on two lines and one leg cannot kill both — M41 and M42
  each survive the other's leg.

  **THE TWO BRANCHES NEED OPPOSITE ANSWERS FROM THE SAME EDGE, which is why leg U2 was rewritten
  in round 13 after round 12 asserted the wrong one.** In the non-gesture FOLD the poll ends the
  chain itself (`lastStepWheelKey = 0`), so the only question is whether the scroll AFTER it is
  penalised a second time -- leg U says it must not be. In the COMMITTING branch nothing else ends
  the chain, so the edge is the only thing that can, and a host write the snapshot absorbed must
  make the step foreign -- leg U2 says it must. Round 12 published the post-snapshot edge but left
  `foreign` measured from the poll's opening sample, so the committing case reported nothing
  foreign and every later notch extended a step the automation was inside: *"the chain extended
  straight across the host write: one Undo went all the way back to 0.0000"*. Leg U2 asserted that
  as correct. It is not, and the leg now asserts the opposite -- **a test that locks in a
  regression is worse than no test**, which is the reason this paragraph exists rather than a
  silent edit. The fix is an ordering: capture the baseline, read the counter, then decide.

  **Leg X is the fifth timing, and it is a MEASUREMENT.** Automation landing while a user gesture is
  OPEN has no window to hit -- the poll refuses to fold while `openGestures > 0`, so `committed` is
  frozen for the gesture's whole duration. The leg holds a gesture open across two polls to make
  that explicit and prints what Undo and Redo do to the host's parameter. It asserts only the half
  that is not in question (the user's own edit is undone and redone exactly); the automated
  parameter is printed, because that is RISK-012 and it is escalated rather than settled.

  **What legs U and U2 cannot measure, stated rather than implied:** real concurrency. The counter is
  read `std::memory_order_relaxed` throughout, so nothing here proves that a write counted in
  generation G is visible to a signature read taken after G was observed; that guarantee is not in
  the memory model and is not tested. What the legs prove is the ORDERING of the reads inside the
  poll, which is the half the fix is about.

  **Legs V and W are MEASUREMENTS, and they print rather than assert**, in the shape leg O
  established. Leg V is an empty press batched with a gesture-less host write: the step it records
  contains only that write, and one Undo takes the write back. Leg W is a host write that the
  RENDERED signature calls no change — a sub-step nudge on a choice parameter, which the leg verifies
  really does render identically before using it — which still ends a scroll's chain because
  `foreignSinceEdge` counts raw stores. Both are recorded in `docs/FUTURE_RISKS.md` (RISK-012 and
  RISK-013) rather than asserted as correct, because neither has a fix that costs less than it.
  **Leg V's own history is why it is a measurement:** the round that added it first shipped a fix —
  gate the undo push on whether the batch edited anything — and the suite refused it. Leg K's
  double-click reset has no gesture of its own and is undoable only through the signature rule, and
  legs I and J depend on the step a refused burst records to stop the next Undo reaching past the
  automation. All three failed under the gate, and the gate was withdrawn. Leg V asserts the half
  that survives: the step stands between the automation and the scroll before it.

  **State test 80 leg G is the packed split.** The in-press split wheel clamped its target to the
  frame edges and anchored from that, which is not the limit the store applies: `projectFromOrig`
  pushes the splits between the pin and the edge aside by `kMinGapPx` each and then runs its ordering
  pass backwards, pulling the PIN back to `hi - (M - 1 - handle) * kMinGapPx`. The leg presses the
  first of three splits, scrolls it hard right until the store refuses (proved by a notch that moves
  nothing), and then asserts the two things the bank costs: ONE notch back must move it, and the
  MOUSE drag after it must not be dead either — `dragGrabDX` is the offset the drag steers by, and
  the notch is the only thing that rewrites it. Measured before the fix: 92 px banked, nine notches
  back before the split moved at all, and 20 px of cursor travel leaving it parked at 8440.1 Hz. A
  control stanza scrolls a split whose target was feasible all along and checks that each notch moves
  it and one notch back returns it, so the fix is shown to change nothing where the old clamp was
  already right.

  **One fixture constraint the first version of leg G got wrong, recorded rather than deleted:** the
  saturation notch must not be the one the "ONE notch back" check is measured against. With the
  parked value read BEFORE a notch that still moved the split, an up/down pair could cancel out and
  the leg failed against a working fix. Forty notches also did not saturate the travel — 11.2 px each
  against more than 600 px of room — so the leg now scrolls 160 and takes its baseline after a notch
  that provably moved nothing.

  **Leg D is the standalone half of the value box**, and it is about the FORWARD rather than the box:
  a notch over the box is not handled by the box at all — `juce::Component::mouseWheelMove` hands it
  to the parent Slider, which names the control by its parameter. So a notch over the knob and a
  notch over the number beneath it must extend ONE undo step rather than record two, which is what
  sections 3 and 5 mean by treating them as the same control.

  **Leg B goes through the base-class pointer**, because `juce::Label` narrows
  `Component::mouseUp` to protected and the override that matters lives one level further down, in
  the `ValueBox` in `LookAndFeel.cpp`'s anonymous namespace.

  **Legs F and G are the POINTED control**, which JUCE decides and capture does not:
  `getTargetForGesture` hit-tests the peer at the event position whether or not a drag is in flight
  (`juce_MouseInputSourceImpl.h`), so both legs hold a press on Drive and then deliver a
  button-down wheel event to a different component -- the Width knob in F, the Settings Persistence
  bar in G. F asserts all four halves of the rule: the pointed control moves, the pressed one does
  not, the press carries on dragging, and one Undo takes back both because the notch landed inside
  the open gesture. G asserts the same delivery for the Settings bar together with its exclusion --
  the knob's press is the ONLY undo step, and undoing it does not move the bar back.

  **Leg I is the value box's notch arriving at the KNOB**, which is what the pointer actually
  produces: the box drag maps 180 px of travel across a box under 20 px tall, so the cursor leaves
  the box almost immediately and the rest of that drag's notches are delivered to the parent. Its
  deciding check is the drag event AFTER the notch, at the same cursor position — writing the value
  on the slider passes every other check in the leg and fails that one, because the box recomputes
  from `downProp` and erases anything written behind it.

  **Leg H is the VELOCITY drag branch**, which nothing else in the suite exercises: Ctrl switches
  `Slider` from `handleAbsoluteDrag` to `handleVelocityDrag`, which accumulates incrementally from
  its own `valueWhenLastDragged` rather than recomputing from a press-time anchor.
  `applyWheelDragOffset` composes with both by construction, and this leg is the measurement of it.
  It opens with a POSITIVE CONTROL -- the same 20 px with no modifier moves the control by a
  different amount -- so that it cannot quietly degrade into a second copy of leg A if the modifier
  ever stopped selecting the branch. Ctrl specifically, because Alt is `Knob::mouseDown`'s reset.

  **It drives the mono-maker slider and not a rotary knob, and that is a measurement rather than a
  convenience.** `Slider::Pimpl::resized` assigns `sliderRegionSize` only for horizontal and
  vertical styles, and the slider's own constructor takes that branch once with JUCE's DEFAULT
  `LinearHorizontal` style against empty bounds -- so **every rotary slider carries
  `sliderRegionSize == 0` for its whole life**. `getPositionOfValue(max) - getPositionOfValue(min)`
  is `pos * sliderRegionSize` and measures it from outside: **0.000 for Drive, 246.000 for the
  mono-maker slider**. Velocity mode is selected by
  `(normRange.end - normRange.start) / sliderRegionSize < normRange.interval`, so a velocity drag of
  a KNOB divides by zero there. The IEEE result is `+inf`, the comparison is false, and the velocity
  branch is taken exactly as intended -- the behaviour is correct -- but it is still a division by
  zero inside JUCE, it is what the `sanitizers` job reported when the first version of this leg
  used Drive, and the gate is right to report it. Verified in both directions on a local
  clang-18 `-fsanitize=undefined,float-divide-by-zero` build: the rotary drag reproduces
  `juce_Slider.cpp:929:86: runtime error: division by zero`, the leg as it stands runs clean. No
  ignorelist entry was added: `scripts/ubsan-ignorelist.txt` says in as many words that
  `float-divide-by-zero` still instruments the vendored tree in full, and silencing it to admit one
  test would be exactly the trade that file exists to refuse.

  **Mutation record for ADR-0053 — twenty-five mutations across two rounds, twenty-three killed.**
  Each was applied alone, built, and the whole suite run; every entry below names the checks that
  failed and nothing else failed in any run. M1-M16 are the first round, M17-M23 the review round.

  | | Mutation | Killed by |
  |---|---|---|
  | M1 | `Knob::applyWheelDragOffset` never applies the offset | State test 88 leg A, 2 checks |
  | M2 | `Knob`'s in-drag wheel branch removed (falls through to JUCE, which discards it) | 88 legs A and C, 4 checks |
  | M3 | `ValueBox`'s in-drag wheel branch removed | 88 leg B, 3 checks |
  | M4 | the multiband WIDTH notch does not move `dragGrabDY` | 80 leg A, 2 checks |
  | M5 | the multiband SPLIT notch does not move `dragGrabDX` | 80 leg E, 1 check — **and it survived until leg E was rewritten**, see above |
  | M6 | the band-move notch does not move `bandAnchorX` | 87 legs A and C, 2 checks |
  | M7 | the extend rule removed (always push) | 86 legs A-E, 9 checks |
  | M8 | the extend rule ignores the name (extend whenever the stack is non-empty) | 86 legs B, C and G **and five pre-existing preset/undo checks**, 9 in all |
  | M9 | the mixed-batch name guard reverted (take the last gesture's name) | 86 leg G, 1 check |
  | M10 | the no-band-to-move guard removed | 87 leg E, 1 check |
  | M11 | the multiband split burst opens no change gesture | 86 leg D, 2 checks |
  | M12 | the multiband width notch opens no change gesture | 86 leg E, 2 checks |
  | M13 | the poll's non-gesture fold no longer ends the chain | 86 leg H, 1 check |
  | M14 | the standalone burst drops its ADR-0050 ownership claim | 86 leg J, 1 check |
  | M15 | the in-press width notch drops its `ownsWidth` proof | **SURVIVES** — see below |
  | M16 | the standalone width store drops its `ownsWidth` proof | 86 leg I, 1 check |
  | M17 | the pointed-control delivery removed (hand JUCE the event with its buttons still down) | 88 legs F and G, 2 checks |
  | M18 | the standalone WIDTH burst names its step even when its store was refused | **SURVIVES** — see below |
  | M19 | the standalone SPLIT burst names its step even when its store was refused | 86 leg M, 1 check |
  | M20 | the empty-gesture test removed (every close contributes its name) | 86 leg L, 2 checks |
  | M21 | the batch-name guard reads `pendingGestureCommit` again instead of `pendingStepNamed` | 86 leg L, 2 checks |
  | M22 | the poll no longer clears `pendingStepNamed` with the key it consumed | 86 legs A, B, C, L and five more, 12 in all |
  | M23 | `applyWheelDragOffset` returns unconditionally (the leg-H liveness control) | 88 legs A and H, 4 checks |
  | M24 | the knob stops asking a child that holds a drag gesture to take the notch | 88 leg I, 1 check |
  | M25 | `ValueBox::takeWheelNotch` writes the value but does not move `downProp` | 88 legs B and I, 3 checks |
  | M26 | a step carrying a foreign write may extend the scroll before it again | 86 legs O and S, 2 checks |
  | M27 | a round-trip edit no longer ends the chain | 86 leg N, 1 check |
  | M28 | ...and it ends the chain even when the name is the chain's own | 86 leg P, 2 checks |
  | M29 | the foreign test drops its OPEN side (close-time only) | 86 leg S, 1 check |
  | M30 | the in-drag notch drops JUCE's one-interval floor | 88 leg J, 2 checks |
  | M31 | the solo notch converts the press without measuring the travel | 87 leg F, 2 checks |
  | M32 | the standalone SPLIT branch opens its gesture before testing for a no-op | 86 leg Q, 1 check |
  | M33 | the standalone WIDTH branch does the same | 86 leg Q, 1 check |
  | M34 | a blocked in-press notch engages the width drag again | 86 leg R, 1 check (see below) |
  | M35 | the Alt-click reset brackets a reset that resets nothing | 88 leg K, 1 check |
  | M36 | `doReset`'s own no-change guard removed | SURVIVES -- see below |
  | M37 | the knob's in-drag duplicate-event filter removed | 88 leg L, 1 check |
  | M38 | the value box's removed | 88 leg L, 1 check |
  | M39 | a state jump stops re-syncing the gesture-edge generation | 86 leg T, 1 check |
  | M40 | the poll publishes its FIRST-LINE sample as the gesture edge again | 86 legs U and U2, 2 checks |
  | M41 | the non-gesture fold stops taking the edge at its own snapshot | 86 leg U, 1 check |
  | M42 | the committing branch stops taking the edge at its own snapshot | 86 leg U2, 1 check |
  | M43 | the split wheel anchors from its REQUEST again instead of the projection's answer | 80 leg G, 2 checks |
  | M44 | `dragCrossoverTo` reports the argument rather than the projected row | 80 leg G, 2 checks |
  | M45 | the foreign test measures from the poll's OPENING sample again | 86 leg U2, 2 checks |
  | M46 | the committing branch publishes the opening sample as the edge | 86 leg U2, 3 checks |
  | M47 | the fold branch stops taking the edge at its own snapshot | 86 leg U, 1 check |
  | M48 | `Knob` publishes the pure drag value and corrects it afterwards again (the round-13 shape) | 88 leg M, 2 checks |
  | M49 | the redo destination is taken from the LIVE parameters at Undo time | 86 leg Y, 1 check |
  | M50 | `storeOwned` stops declaring its store through `onOwnedWrite` | 86 legs D2, Z and Z3, 3 checks |
  | M51 | a step owns everything that moved between the batch edges, declared or not | 86 leg X, 1 check |
  | M52 | the double-click reset writes outside a change gesture again | 86 leg K, 1 check |
  | M53 | the ownership record is re-based at every gesture open, not only a fresh batch's | 86 legs G and Z4, 4 checks |
  | M54 | the batch's closing values are never snapshotted | 15 checks across State tests 3, 10, 41, 83 and 86 |
  | M55 | `storeOwned` declares its store BEFORE proving the read-back (the round-14 order) | 86 leg Z2, 1 check |
  | M56 | a declaration no longer writes its own slot of the closing snapshot | 86 legs Z and Z3, 2 checks |
  | M57 | `setParam` stores without going through the proof at all | 86 leg Z4, 1 check |
  | M58 | `setParam` declares unconditionally again (the round-15 body) | 86 legs Z5 and Z6, 2 checks |
  | M59 | `abCopyToOther` appends without the cap | 89, 4 checks |
  | M60 | the cap evicts the NEWEST entry instead of the oldest | 89, 4 checks |
  | M61 | the gesture close retakes the WHOLE parameter list again (the round-16 body) | 90 legs A and E, 2 checks |
  | M62 | `noteFirstOwnership` drops its already-owned guard, so `before` moves | 90 leg B **and three pre-existing legs** (86 legs G and D, 86 leg Z4), 4 in all |
  | M63 | `before` comes from a whole-list snapshot at the batch open again | 90 legs D and E |
  | M64 | a declaring store no longer contributes its own endpoint | 86 legs Z and Z3 |
  | M65 | a live read at the close overrides a store's own declaration | 86 leg Z7, 2 checks |
  | M66 | the attachment witness records nothing at all | 91 legs A, B, D, E, G |
  | M67 | the endpoint declaration does not set episode bit 1, so the close overwrites it | 91 legs A, B, D, E, G |
  | M68 | the witness records the LIVE value instead of what the control asked for | 91 leg H |
  | M69 | the endpoint stops updating after the batch's first user write | 91 legs A, B, D, E, G |
  | M70 | the witness fires on host automation as well as the user's write | 91 legs A, B, D, E, F, G |
  | M71 | the endpoint declaration no longer refuses an unowned parameter | **SURVIVED — equivalent, proven below** |
  | M72 | the close live-reads again after a refused store | KILLED — 92 legs B, C, E |
  | M73 | `storeOwned` stops reporting its refusal | KILLED — 92 legs B, C, E |
  | M74 | a refused store declares the controller's value as the endpoint | KILLED — 92 legs B, C, E **and 86 legs Z2, Z5, Z6** |
  | M75 | the refusal is recorded but the preserved endpoint is overwritten | KILLED — 92 legs B, C, E |
  | M76 | the close ignores the request and live-reads again | KILLED — 93 legs A, E, J |
  | M77 | the witness arms the request in `after` instead of `before` | KILLED — 93 legs A, E, J |
  | M78 | the request records the LIVE value instead of what the control asked for | KILLED — 93 legs A, D, E, F, J |
  | M79 | `restoreAttachmentRequest` clears instead of restoring | KILLED — 93 leg J **only** |
  | M80 | the witness never arms a request at all | KILLED — 93 legs A, E, J |
  | M81 | the request carries the index but not the value | KILLED — 93 legs A, D, E, F, J |
  | M82 | the combo witness is registered AFTER the attachment on both hooks | KILLED — 93 legs A, C, E, J |
  | M83 | the three bare imager stores as they were before round 21 | KILLED — 94 legs A, H2 |
  | M84 | the timer door goes back to the blocking `pollUndoCoalesce` | KILLED — 94 legs F, G |
  | M85 | the restore tail's sound re-install blocks on the replacement lock again | KILLED — 94 leg G |
  | M86 | `syncCommitted`'s baseline snapshot blocks on it again | KILLED — 94 leg G |
  | M87 | the `committedNeedsResync` repair is removed | **KILLED in round 23** — 97 leg A (the Undo after a deferred adoption leaves the restored session) |
  | M88 | `PluginEditor.cpp`'s tick goes back to `pollUndoCoalesce` | **KILLED in round 23** — 97 leg B (3 checks: the pass takes 4387 ms, it reaches the poll body, and it consumes the restore) |
  | M89 | the drain takes the restore BEFORE trying the lock and skips the re-install (round 21's shape) | KILLED — 95 (3 checks: the name is published, the width reads the switch's `0.700000048` where `0.3` is expected, the save no longer matches the session restored) |
  | M90 | `resetParam` runs its sweep and opens its gesture before asking whether the reset would move anything | KILLED — 94 leg J (3 of its 4 checks: gesture opens/closes, the host is told of a write, the sweep runs) |
  | M91 | `AttachmentWitness` states no refusal when a press produced nothing | KILLED — 88 leg O |
  | M92 | `SpectrumImager::endGesture` states no refusal | KILLED — 94 leg K |
  | M93 | `resetCrossover` states no refusal on its unstored arm | **KILLED in round 23** — 94 leg L, once its host write moved from the gesture OPEN to the gesture CLOSE |
  | M94 | `applyAutoGain` back to a bare bracket (declares neither a write nor a refusal) | KILLED — 96 leg A |
  | M95 | `Knob`'s Alt-click / double-click resets state no refusal | KILLED — 96 leg C |

  **M34 is the row that proves the sweep is worth running twice.** Against the FIRST version of
  leg R it SURVIVED -- the leg pressed at the lane's middle, where no width drag is latched, so
  every check in it passed on a press that reached no branch at all. Nothing in the leg's own run
  said so; only the surviving mutation did. The leg now opens with a control that fails if the
  press latches nothing, and the mutation is killed. Recorded because a leg that cannot fail is
  worse than no leg, and the only routine thing that catches one is mutating the code it claims to
  cover.

  **M36 survives, deliberately, and the reason is recorded rather than the row deleted.** The
  Alt-click path is already guarded before its gesture opens (M35 covers that), so removing the
  guard INSIDE `doReset` leaves only the double-click path, where the press's own gesture exists
  whether or not the reset moves anything and the remaining cost is the sweep animation and the
  `vpos` seed. Neither is observable in this harness -- the animation is a timer-driven repaint and
  `vpos` is written by every other reset too -- so the guard is defence in depth for a cost the
  suite cannot see. Kept because the two paths should not diverge, recorded because an unkillable
  mutation that is not explained reads as untested code.

  **M15 survives, and the reason is worth stating rather than hiding.** The proof it removes sits
  behind the press branches' own `gestureIsStale()` gate, which is two lines above it and compares
  every split and every width exactly. A foreign width write that PERSISTS is therefore caught by the
  gate before the proof is reached; what the proof covers is a write landing BETWEEN the gate and the
  store, and there is no dispatch in that stretch for a single-threaded harness to enter. It is the
  same class ADR-0046, ADR-0047, ADR-0048 and ADR-0051 all record surviving mutations for, and it is
  kept for the same reason: one comparison, correct by ADR-0047's rule, inert with nothing racing.

  **M18 survives for the same structural reason as M15, measured the same way.** The width branch has
  exactly ONE store and nothing of its own dispatches before it, so the only reentrant write that can
  refuse that store arrives during the gesture-open — and a write from there is delivered before the
  coalescer samples the sound generation (reverse `ListenerList` order), which means the empty-gesture
  test already declines to name the burst and the store result changes nothing observable. The
  ordering was instrumented rather than inferred: open `gen=63`, close `gen=63`. What M18 removes is
  the cover for the OTHER ordering — a cross-thread write landing after the sample — which no
  single-threaded harness can produce against a single-store branch. Its split-branch twin M19 is
  killed, because `writeCrossovers` gives that branch a second proof after its own first store.

  **M8 is the one that reaches outside this round's own legs**, and that is the useful part of it:
  extending on every commit rather than only on a matching name breaks the preset-identity and
  undo/redo assertions that predate this change entirely. The name is not decoration.

* **State test 79 — the far side of a coupled commit is covered by its caller** (ADR-0044
  clarification, not a new decision). `setBands` and `setSoloMask` prove BOTH the count and the mask
  on the near side, adjacent to their store, but each re-reads only its OWN parameter afterwards
  (`SpectrumImager.cpp:639` and `:662`) — so a listener moving the other parameter from inside the
  store's own dispatch is invisible to the function that just committed. Legs: (A) a solo click
  whose count drops from inside the mask store parks the solo bit *exactly* as a plain count drop
  does, and the bit returns identically when the count returns — measured against a control that
  uses no reentrancy at all, so the window publishes no state ADR-0039 does not already publish by
  design; (B) a removal whose mask is re-asserted from inside the count store commits its own count
  and leaves the newer mask parked above it; (C) **the cover** — an add whose count moves inside the
  mask store abandons at the caller's next re-proof. Control: (D) both operations complete normally
  unprobed.

  **The mutation record is defence in depth, and is reported as such.** M1 (remove the one
  re-proof leg C names, `addBandAt:839`) **survives** — `setBands`' own near-side `expectedBands`
  guard is a second layer. M2 (remove both loop count re-proofs *and* that guard) kills leg C with
  `the add committed its count (Bands 3) after the topology it proved had already moved to 4 inside
  the mask store`, and kills State test 76 leg H alongside it. Leg C therefore pins the
  *combination*, not a single line; no single-line mutation proof exists here and none is claimed.

  **Leg B runs on a second processor, and that is load bearing.** Legs A and C nest the two
  parameters' JUCE `listenerLock`s solo -> bands; leg B nests them bands -> solo. Both orders on the
  main thread close a cycle in ThreadSanitizer's lock-order graph -- the RISK-009 shape, harmless
  because one thread takes both orders at different times, but a report the `tsan` job halts on. The
  first version of this test did exactly that and **failed TSan**, caught by running the job rather
  than by review. Widening `tests/tsan-suppressions.txt` to cover `WriteFromInsideAStore` was
  rejected: the round that narrowed that file to a single entry did so precisely because a wider
  entry absorbs future reports too. Giving leg B a processor of its own -- constructed while the
  first is still alive, so the mutex addresses cannot be recycled -- means no cycle forms, nothing is
  suppressed, and the detector keeps its teeth.

* **State test 78 — a derivation answers under the topology it was given** (ADR-0046). Four probes,
  one per band of a four-band layout, each at least 20 px clear of every split handle (the handle
  grab radius is 7 px) and located from the component's own tooltip, never from the test's idea of
  where a band ought to be. Legs: (A) at four bands the four probes steer four *different* bands in
  left-to-right order; (B) at two bands, with the hand not moved, no probe steers a band the
  topology has not got **and** every probe still steers the band it is over — both halves matter,
  because the write bound turns a derivation under the wrong topology into *silence* rather than
  into a wrong band, and silence is a lost user edit (`steered nothing: 0 1 -1 -1` under mutation
  Q1); (C) at two bands an alt-click resets no band outside the topology (`reset a width for band 3,
  which a two-band topology does not have` under mutation Q2b). Control: (D) an uninterrupted
  alt-click still resets exactly one band's width.

  **Mutations Q2, Q3 and Q4 survive, and were run to measure that rather than to assert it.** Q2
  (the derivation alone answers under an unproved topology) is caught by the bound, not by a test.
  Q3 (the wheel's width store loses its topology proof) and Q4 (the wheel stamps with a later read —
  the exact pre-ADR-0046 shape) are **not deterministically testable**: the window ADR-0046 closes
  holds no dispatch, so a test would have to move `mbBands` from another thread inside a span of a
  few instructions and then observe the store and the count atomically, which it cannot do. A stress
  probe was considered and rejected — it can assert no invariant across that window that is sound
  without observing both together, and a probe that cannot fail for the right reason is worse than
  none. What State test 78 holds is the *contract* the fix rests on; Q1 and Q2b show that contract
  is live. Recorded here rather than left implicit: this is a deliberate, measured coverage limit,
  not an oversight.

* **State test 77 — a positional latch is void once its topology moves** (ADR-0045). Two paths the
  ADR-0038/0039 chain never covered, both found by the round's own audit. Legs: (A) a wheel burst
  whose band count changes between two ticks does not keep steering the band its first tick latched
  (`band 1 moved 1.060 -> 1.120 after the count changed under a hand that never moved` under
  mutation R1); (C) an alt-click width reset whose count drops from inside `resetParam`'s own
  `beginChangeGesture` stores nothing (`1.600 / 1.000 / 1.600` under mutation R2). Controls: (B) two
  ticks with the topology unchanged steer the same thing; (D) an ordinary alt-click still resets.
  Both controls are green under both mutants, so neither fix is a false refusal. The legs assert
  about the slot the wheel *chose* rather than the slot the geometry ought to produce — the test is
  given no access to the component's private layout and none was added for it.

* **State test 76 — a topology transaction does not commit a layout it does not own** (ADR-0044).
  ADR-0040's *"re-validated before every store"* and ADR-0042's *"committed only when the parameter
  says so"* both look FORWARD; neither re-proves a value the transaction committed EARLIER, and the
  band count is written LAST. Because `SoloMonitor::process` masks the solo word with
  `((1 << bands) - 1)`, the count is the one store that *reinterprets* another value. Legs: (A) the
  mask replaced from inside a LATER store of the same transaction does not let the count commit
  (`Bands 3 with mask 0x8` before — a word for four bands that three bands then mask to nothing,
  while the button stays lit); (F) the transaction stops **at** the divergence rather than at the
  end, asserted by the splits never being written (`split0 2000.0` before, untouched is 200.0) —
  this is the ONLY leg that distinguishes re-proving before every store from re-proving once before
  the count; (G) the mask written from inside `setBands`'s **own** `beginChangeGesture`, the one
  window a caller-side check cannot reach, because that dispatch precedes the guard. Controls, and
  the line a careless fix must not cross: (B) a **width** and (C) a **split** replaced mid-burst do
  **not** abandon the transaction and the newer value stands — `mbWidthLow` means band 0's width
  under either topology, and ADR-0042 measured aborting there to be worse; (D) an uninterrupted
  removal still commits and remaps; (E) an uninterrupted add still commits. Leg (H) is the same
  adversarial shape on the **add** path, which had no coverage at all until the follow-up round —
  every other leg drives `removeBand` (`Bands 3 with mask 0x8` under mutation R3). Mutations: Q1
  (in-loop mask re-proof removed) → **F only**; Q2 (`setBands` stops proving `expectedMask`) and Q3
  (call sites pass −1) → **G only**; Q4 (both) → **A, F and G**, leg A being doubly covered; R3
  (the add path's three windows) → **H only**; R4 (the removal's WIDTH-loop check alone) → **F's
  width assertion only**, which is why leg F carries one. The round's
  own first fix — proving the whole prefix and converting the leaves to `storeOwned` — is what legs
  B, C and G were written to refute.

* **State test 75 — a commit that carries no user intent writes nothing** (ADR-0043). Two shapes on
  the frequency chip and its sibling reset. Legs: (A) the chip editor **dismissed without typing**
  does not write its opening snapshot over a newer host value (`5000.0 Hz was installed and 200.0 Hz
  was written over it`) — `openFreqEditor` seeds the box from the live split and the commit is
  reached by Return, by focus loss and by any `mouseDown` in the component; (C) the same dismissal
  with nothing moved issues **no store at all**, asserted by counting `parameterValueChanged` rather
  than by inferring it from the value; (D) a typed commit whose `projectGaps` projection **slid the
  pin** — the cluster slide at `SpectrumImager.cpp:300-301` moves the pin by an amount derived from
  the neighbours — is computed from where those neighbours ARE, so a host moving one from inside the
  gesture open can no longer leave the first split above the second
  (`8440.1 / 3000.0 / 19500.0` before); (F) the same on the **reset** path, where a layout packed to
  the left slides the other way and resets its third split to `4732.0` Hz rather than its `3000` Hz
  default. Positive controls, and the line a careless fix must not cross: (B) a **typed** value still
  replaces a host write made while the box was open, because the user's own action is the newer
  authority; (E) and (F)(i) an uninterrupted crowded commit and reset still land their ordered
  projection. Mutations, each killed by exactly the intended leg: the intent gate removed → A and C;
  the plan computed before the gesture opens, in `commitFreqEditor` → D and in `resetCrossover` → F.
  Legs (G) and (H) come from the systematic half of the same round — the audit of *every* write path,
  not only the two the review named: (G) a spread whose **pin** moves under it writes no further
  neighbour, because every position in the plan was computed to make room for that pin (`300.0 /
  11407.5 / 15122.0` before, the pin dragged to 300 Hz and the neighbours still spread for a pin at
  8440); (H) a **wheel** burst does not write a neighbour that is no longer its own — `mouseWheelMove`
  clears `gestureBands`, which waived both `ownsSplit` and the count re-proof for the burst that
  follows, so the one path ADR-0040 did not cover still carried the defect ADR-0040 was written for
  (`5000.0 Hz was installed and 1476.4 Hz was written over it`). Mutations: the pin re-proof removed
  → G; the wheel burst unowned → H. The held-solo half of the same round has **no test** — see the
  `FrameClock` entry in §Gaps.

* **State test 74 — a store is not committed until the parameter says so** (ADR-0042). The far side
  of the window ADR-0040's round-3 correction closed on the near side: `setValueNotifyingHost`
  dispatches every listener synchronously from inside itself, so a host write-back lands between the
  store and the next statement. Legs: (A) a **mask store overwritten from inside its own dispatch**
  does not let `removeBand` go on to change the band count (`Bands 3 with mask 0x9` — and
  `SoloMonitor.cpp:85` then masks `0x9 & 0x7`, so the soloed top band disappears); (B) an **alt-click
  reset** does not spread its plan over a newer authoritative write (`5000.0 Hz was installed and
  2000.0 Hz was written over it`); (C) the same for a **text commit**; (D) an **add whose count store
  did not stand** opens no gesture on a split it did not create (`the count store did not stand
  (Bands 2) and the press still latched the add and opened 1 gesture(s) on the new split`); (I) and
  (J) the **primary store is confirmed before the spread runs**, each in two halves — (i) proves the
  push exists at all by landing the typed or reset value next to its neighbour, (ii) removes the
  primary store from inside its own dispatch and requires that no neighbour is written; (E), (F), (G),
  (H) positive controls — an uninterrupted delete still removes and remaps, an uninterrupted reset
  still resets, an uninterrupted text commit still commits, an uninterrupted add still adds and opens
  exactly one gesture. Legs A, B, C, D, I(ii) and J(ii) fail against `e247c11`. Mutations, each killed
  by exactly the intended leg: `setSoloMask` ignoring its far side → A; `setBands` ignoring its far
  side → D; `spreadSplits` dropping the ownership check → B and C; `resetCrossover` not confirming
  its own store → J(ii); `commitFreqEditor` not confirming its own store → I(ii); `removeBand`
  ignoring a refused mask store → A **and** State test 73 leg (c); `addBandAt` ignoring a refused
  count store → D. Legs (K) and (L) come from the adversarial pass over the shipped fix and hold the
  two inconsistencies it found: (K) a spread whose **band count** moved under it writes no neighbour
  — `was[k]` cannot see a `mbBands` change, because that is a different parameter; (L) an add burst
  whose split moved by **20 Hz at 10 kHz** — inside the old half-pixel window, five orders of
  magnitude above the parameter's resolution and fully automatable — does not raise the band count
  and leaves the value that arrived standing. Mutations: dropping the count re-proof → K; the split
  guard back in pixel space → L. Leg (M) comes from the transaction half of the same pass: an add
  must leave a split its plan does not move **bit-identical**, because the plan is carried in pixels
  and `xToFreq (freqToX (f))` is a bisection over a monotone-spline axis, not the identity — measured
  before the fix as `split0 200.000015259 -> 199.999847412, delta -1.678e-04`, an automation and undo
  entry with a new value for a split the user never touched. Asserted exactly, since "close enough"
  is what let it stand. Mutation: writing the slot the plan leaves alone → M. Leg (N) is the one
  defect the audit reached that no earlier round had: the frequency **text editor** is proved against
  a live split when it OPENS and nothing closes it when the band count moves, so a host lane dropping
  Bands while the user types left the commit writing a split the topology no longer uses and spreading
  the live ones around a pin that is not there. Mutation: committing a vanished split → N.

* **State test 73 — a coupled update is all of it or none of it** (ADR-0041). Three review findings
  of one shape: part of a coupled change applied, the rest not, and nothing downstream able to tell.
  Legs: (a) a wheel tick during a **width** drag must not adopt an outside width its `dragGrabDY`
  predates (`a wheel tick adopted the installed width 1.700, and the drag then wrote 0.650 from an
  anchor taken before it`) — this also corrects State test 72 leg (c)'s generalisation, which holds
  for splits and not for widths; (b) a **solo click** whose topology moved inside the store writes no
  mask (`the click soloed band 3 of a four-band layout, Bands became 2 inside the store, and the mask
  was written as 0x8 anyway`); (c) a **transaction whose mask store was refused** does not go on to
  change the band count (`Bands 3 with the mask left in the old numbering (0x5)`); (g) the
  **threshold**: a 20 Hz host move at 10 kHz is invisible on screen, five orders of magnitude above
  the parameter's resolution and fully automatable — the discriminator is whether the drag *stops*,
  because a move that small is under the write-suppression threshold and would not be overwritten
  either way; (d), (e), (f) positive controls — a plain solo click still solos, a removal still remaps
  `0b1010` to `0b0101`, an uninterrupted width drag still moves its Width. Legs (a), (b) and (c) fail
  against `799113f`. Mutations, each killed by exactly one leg: the wheel leaving the press running →
  (a); the solo click carrying no topology → (b); `removeBand` carrying on after a refused mask store
  → (c); ownership back in pixel space → (g).

* **State test 72 — the check is adjacent to EVERY store, including the ones that open a gesture**
  (ADR-0040, same-day correction). ADR-0040's first form claimed the comparison and the store are
  adjacent "with no call between them"; an adversarial pass over the shipped code found that false at
  three stores. Legs: (a) `setBands`/`setSoloMask` are `beginChangeGesture(); setValueNotifyingHost();
  endChangeGesture();`, and `beginChangeGesture` dispatches to every listener **before** the value
  goes out (`juce_AudioProcessorParameter.cpp:65-86`), so a host write from inside that open was
  written over (`Bands was moved to 2 from inside the gesture that opens the commit, and the commit
  wrote 3 over it`); (b) the ownership record was a bare read-back, so a listener writing **the same
  parameter** the gesture had just stored was adopted as the gesture's own (`the echoed value
  500.0 Hz was adopted ... and then overwritten with 131.3 Hz`) — a case State test 71 is
  structurally unable to reach, because every one of its legs aims its probe at a *different*
  parameter from the one it hooks; (c) **not a defect, recorded as such**: `mouseWheelMove` re-seeds
  `dragOrigX` and `gestureX` together, so a wheel tick mid-drag overwrites nothing — the leg passes
  before and after and guards that pairing; (d), (e) positive controls — a steady delete x, and the
  wheel still moving a split with no gesture in flight. Mutations: the bare read-back restored →
  leg (b); the commit store no longer re-proving after the gesture open → leg (a). **Not caught:**
  removing `writeCrossovers`' per-store count re-proof, whose consequence is inert writes to splits
  above the live count.

* **State test 71 — a gesture writes only what it owns, and claims only what it wrote** (ADR-0040).
  The round that moved the ownership question from HANDLER ENTRY to the STORE. Its probe is a
  `juce::AudioProcessorParameter::Listener` that writes one other parameter from inside a store,
  because `setValueNotifyingHost` dispatches listeners synchronously
  (`juce_AudioProcessorParameter.cpp:59-63`, `:111-121`) and `ParameterChangeForwarder`
  (`juce_AudioProcessor.cpp:1467`) hands every one to the host — so a host write-back lands *between
  two stores of the same burst*, which is a place no entry check can see. Legs: (a) an external
  **width** change during a width drag is not overwritten (`the installed width 1.700 was overwritten
  with 0.650 by a drag anchored before it`); (b) a **crossover** written from inside the burst is not
  overwritten by the rest of it (`reclaimed as 10000.0 Hz`); (c) a **Bands** change from inside
  `removeBand`'s seven-store burst is not written over (`the rest of it wrote 3 back`); (g) the
  laundering half in isolation — at two bands the write loop is one slot wide, so a change to the
  third split is never overwritten, and the discriminator is whether the gesture **stops** rather than
  adopting it; (h) the same guard on `addBandAt`, the sibling transaction, proved rather than argued;
  (d), (e), (f) positive controls — an uninterrupted width drag, the neighbour push and spring-back
  (#8–#11), and a steady delete x. Legs (a), (b) and (c) fail against `6e37e6e`. Mutations, each
  killed by exactly one leg: widths out of the detector → (a); no ownership check before the crossover
  store → (b); the blanket post-burst capture restored → (g); `removeBand`'s unguarded burst → (c);
  `addBandAt`'s unguarded burst → (h). **What this test does NOT prove:** a genuinely concurrent store
  from another thread. It reproduces the synchronous-reentrancy class exactly and the
  between-events class (leg (a)) exactly; the cross-thread window is narrowed to one store and is not
  claimed closed.

* **State test 70 — a sound change under a gesture voids it, count or no count** (ADR-0039). The
  half `gestureBands` could not see: a restore, preset, A/B apply, undo or automation lane can
  install a whole sound at the SAME band count, and the drag then keeps projecting from `dragOrigX`
  — the positions of the sound that was just replaced — and writes the unpinned splits back over it.
  Legs: (a) a value-only change under a **crossover drag**, which prints `the restored split
  15000.0 Hz was pulled back to 10000.0 Hz by a drag that never named it` against `b65ce4e`; (b) the
  same through a **band move**; (c) positive control — a ten-step drag must still move its own split,
  so the drag's own writes can never read as somebody else's; (d) positive control — a neighbour must
  still be pushed aside and still spring back (#8–#11), which is what forbids "re-seed `dragOrigX`"
  as the fix. Mutations: dropping the sound half of the predicate kills legs (a) and (b); dropping
  the `writeCrossovers` refresh of `gestureX` kills leg (d).

* **State test 69 — a gesture owns the topology it created, and none it did not** (ADR-0039). One
  leg for each direction of the ADR-0038 guard. Legs: (a) the split the press **created** must follow
  it — the add-area branch raises Bands *after* the old snapshot was taken, so the first `mouseDrag`
  cancelled the brand-new drag (`the new split stayed at 1392.1 Hz (from 1392.1 Hz)`); (b) an
  **external** change after that same add still voids, so the re-snapshot licenses only the press's
  own change; (c) a Bands move landing **inside `mouseUp`** removes no band and rewrites no split or
  width (`Bands 4 -> 3: the release read a count the check never saw`) — the window is made
  deterministic with a `juce::AudioProcessorParameter::Listener` on the dragged split, because JUCE
  dispatches `parameterGestureChanged` synchronously from `endChangeGesture`
  (`juce_AudioProcessorParameter.cpp:101`) and `mouseUp` calls `endGesture` before the removal;
  (d) positive control — the delete x still deletes; (e) positive control — a steady outward drag
  still removes; (f) repeated topology changes inside one gesture write nothing either. Legs (a) and
  (c) fail against `b65ce4e`. Mutations: dropping the topology contract, restoring the whole
  pre-ADR-0038 `removeBand` (clamp and all), **and** restoring the round-3 caller-side liveness check
  in place of the contract each kill leg (c) — the last being the measurement that shows a
  caller-side check is not a fix; dropping the add branch's re-snapshot kills leg (a).

* **State test 68 — a gesture whose topology moved writes nothing further** (ADR-0038). Pins the
  invariant rather than a consumer: a `SpectrumImager` gesture is defined against the band topology
  it began in, and once that moves it is **void** — no further write, no on-release action. Legs:
  (a) a **band move** stale against a restore must not overwrite the restored split — this is the one
  the previous rounds missed, because `projectFromOrig` returns early with `out[]` still holding
  drag-start positions and `writeCrossovers` then writes the ones that differ, which only shows when
  the topology change moved the crossover **values** too, as a restore does and an automation lane on
  Bands alone does not; (b) the same scenario through a **crossover drag**, which passed *before* the
  fix as well — `dragCrossoverTo` validates and returns — and is kept precisely as the measurement
  that rejects per-consumer validation; (c) a topology **rise** voids the gesture just as a fall does;
  (d) a voided gesture fires no on-release removal; (e) no split the gesture never named is modified.
  Legs a, c and e fail against `aa55f20`. Mutation: deleting the centralized guard fails 3 checks
  across tests 66 and 68, printing `the restored split 900.0 Hz was overwritten with 200.0 Hz`.
  **What this test does NOT prove**, recorded because an earlier draft claimed it did: `removeBand`'s
  refusal of a non-live index is shadowed by the guard on every path a single-threaded suite can
  build — restoring the clamp *and* deleting the call-site guard leaves all checks green. It exists
  for the TOCTOU a check cannot close, and that window needs a real concurrent write.
  **Superseded in part by ADR-0039**: `removeBand` now refuses a topology it was not aimed at, not
  merely an out-of-range index, and State test 69 leg (c) **does** reach it — restoring the whole
  pre-ADR-0038 `removeBand` is mutation M6 and fails that leg.

* **State test 67 — an outward drag whose split has vanished removes nothing** (stale-drag review).
  Dragging a split far outside the plot arms `dragRemovePending`, and the release deletes the band
  that split opens: `removeBand (dragHandle + 1)`. `dragHandle` is latched at `mouseDown` and names
  a split by **position**, so a host write of `mbBands` that LOWERS Bands mid-drag makes it stale —
  `dragCrossoverTo` stops steering it, correctly, but the drag stays **armed** — and `removeBand`
  **clamps** its argument into the live range. Four bands, drag split 2 out, host drops Bands to 2,
  release: `removeBand (3)` was clamped to band 1, and Bands fell to 1. The invariant is asserted as
  an **exact band count**, never as "the result is legal" — one band fewer is perfectly legal and is
  the bug. Legs: (a) Bands falls while the drag is armed; (b) the drag is re-armed *after* the fall
  (`dragRemovePending` is recomputed on every drag event); (c) the **positive control** — at an
  unchanged band count the same gesture must still delete its band, 4 → 3, so a fix that simply
  stopped removing on release fails here; (d) the boundary, Bands falling to 1, where `removeBand`
  returns early anyway. Mutation-tested: restoring the unguarded `if (dragRemovePending) removeBand
  (dragHandle + 1)` fails legs a and b, printing `Bands 2 -> 1 on release of a drag whose split had
  gone`. Same editor/mouse-injection harness as State test 66, probing for the **rightmost** handle
  — at four bands that is split 2, the only one a fall to two bands makes stale.

* **State test 66 — a split the drag never captured keeps its place when the host moves Bands**
  (Code Scanning follow-up to PR #143). `dragOrigX` is seeded once when a gesture begins and read
  for the whole gesture, but both consumers — `SpectrumImager::dragCrossoverTo` and `::moveBand` —
  re-read a **live** `bandCount()`. The seeding loops wrote only the splits in USE at the press, so
  a host write of `mbBands` that RAISED Bands mid-gesture made them ask `projectFromOrig` for
  origins nobody had written; those slots still held the `{0,0,0}` initialiser (stale, not
  indeterminate — this half was never UB), x = 0 sits left of the plot, and the min-gap pass packed
  the new splits hard against the dragged one, which `writeCrossovers` then pushed to the host
  inside the drag's own change gesture. `captureDragOrigins()` now seeds every slot. Legs, all
  asserting the automation-visible crossover frequency rather than that the call returned:
  (a) crossover drag, Bands 2→4 — both uncaptured splits must stay put; (b) 2→3, the
  increase-by-one case, where only the first new split is exposed; (c) 2→3→4 **inside one drag**;
  (d) the **band** drag (solo handle dragged sideways), where `beginBandMove` seeds on the first
  drag event so the rise has to land after it for `moveBand` to be the consumer that sees the larger
  count; (e) the falling direction — the PR #143 stale-pin guard — driven through the **last** band's
  solo handle, the only press that latches `soloMoveLeft = b - 1` with `soloMoveRight = -1` and so
  the only one a falling Bands makes stale, asserting that a drag whose pins have all gone stale
  writes **no parameter at all**. Mutation-tested, two mutants each killed: the pre-fix capture
  bound (`bandCount() - 1`) fails 7 checks in legs a–d, printing mid 1 kHz → 122.2 Hz and high
  8 kHz → 169.4 Hz; the pre-PR-#143 `leftPin`/`rightPin` from the raw arguments fails leg e,
  printing low 8 kHz → 35.8 Hz, stable over five runs.
  **No new production seam.** `SpectrumImager` is a `juce::Component` whose mouse handlers are
  public overrides, and this suite already builds the real editor, walks its child tree and injects
  `juce::MouseEvent`s. The one thing a test cannot compute is where a handle *is* — `freqToX` runs a
  30-iteration bisection over a private axis table — so the probe finds it the way a user does: it
  sweeps `mouseMove` and reads the public `SettableTooltipClient` tooltip, which
  `setContextTooltip` sets to *Drag to change the split frequency* / *Solo this band* exactly when
  that hotspot is under the cursor. A sweep that finds nothing fails the test rather than passing
  vacuously, and the editor is built with `advancedMode` already on because `PluginEditor::resized`
  lays the imager out only in Advanced.
  **Legs (a)-(d) were superseded by ADR-0038** and now assert the stronger statement: a rise
  VOIDS the gesture, so the pinned split does not move either. Leg (a)'s liveness check —
  written when the gesture was expected to continue across the rise — inverted, and
  `captureDragOrigins()` became defence in depth, since a voided gesture never reads the
  slots beyond its snapshot.

* **State test 64 — a durable capture never records a sound assembled from two replacements**
  (round 18, ADR-0036 §25). §24 excluded two replacements from each other but left every READER of
  the live parameters unsynchronised; whether that could persist a mixture depended on the shape of
  the replacement, and this test measured both rather than assuming either. A session-shaped
  replacement (`applySoundTree`, `applyStatePreservingView`) is `replaceState` — every parameter
  moved under the APVTS lock that `copyState` shares — plus the exact-value reassert loop, so a host
  save landing mid-loop already held one session (leg C, round-17 tree: 22 exact, 11 round-tripped,
  **0 from the outgoing session**); that leg is kept as the property pin. A preset-shaped
  replacement (`PresetManager::applySoundTree`, `applyDefaults` + the factory overrides) has no
  `replaceState`, and a host save landing mid-loop recorded **3 parameters of the preset and 30 of
  the outgoing session** into the project file (leg A). The save is landed through
  `insideSoundReplacement` (lock held: the seam ARMS the save and waits bounded; the join comes
  after the replacement returns). `writeState` also captures the live sound ONCE per save now and
  copies it into the root and any lazily-seeded slot — it used to capture up to three times under
  separate scopes. Mutation-tested — removing the lock from `copyStateWithRawValues` fails leg A
  with the same 3 / 30 figure.

* **State test 65 — a legacy A/B slot is canonical at the decode boundary, and no baseline is a
  live read** (ADR-0037; closes ADR-0036 §22's *recorded, not changed*). A pre-0.6.4 slot (params
  alone under `AB@slotA`) arrived with an empty baseline that `setMeta` resolved by reading the live
  parameters on the first switch-in; `readSlot` now derives it from the slot's own bytes at decode.
  Legs: (a) the frozen fixture re-saves with both slot baselines equal to the session predictor over
  the slot tree *as parsed*; (b) switched into, the slot reads clean and its baseline is the live
  signature; (c) **the seam** `betweenStateSetApplyAndMeta` lands an automation write exactly where
  the old read looked, and the slot must read DIRTY with its baseline still the bytes' — the direct
  proof the read is gone; (d) the invariant across payload shapes (legacy full / one-parameter /
  malformed value; modern with `slotABase` absent / present-empty; a stored dirty baseline kept
  verbatim; an unparsable payload re-seeded whole) plus the **searched raw value** 0.690675139 on
  `mbFreqLow`, where the preset predictor and the session predictor print different five-decimal
  signatures — 192 of 4 000 000 random raws on that range — so a raw-bearing slot's derived
  baseline must be the session prediction; (e) repeated restore into one instance; (f) the
  **one-pass sweep**: 3 216 session-shaped applies (root install and slot switch, value-only and
  `raw`-bearing) over the four log-mapped ranges, each required to report exactly one
  `normalisedAsRendered` of `anamorph::sessionNormalisedValue`, bit for bit, with the live signature
  equal to `soundSignatureAfterRestoring`; (g) a session with no `presetBaseline` restores CLEAN at
  each searched raw, which round 15's predictor did not give. Mutation-tested, four mutants each
  killed by named checks: the boundary derivation removed (32 checks), the pre-ADR-0037 behaviour
  restored with the live read (16, leg c among them), `reassertParameters` reading the copy handed
  to JUCE (leg f), and the preset predictor in the session seats (leg d's searched value). State
  test 5's assertion that a legacy slot re-saves with **no** baseline inverted in the same change.

* **State test 63 — an obsolete restore cannot reassert over a newer authoritative one** (round 18,
  ADR-0036 §25). A host thread's restore used to INSTALL its sound and only then ANNOUNCE its
  generation; the adoption of an older, still-pending restore evaluated its guard inside that window
  — the word carried its own generation, the counter had moved — and re-installed a superseded
  session over the newer one, deterministically once round 17's lock woke it at the newer install's
  release. Four cases over sessions that differ in sound, oversampling and active slot: one restore
  (A); the older taken and the newer completing whole while it is in hand (B); **the critical case**
  — the newer sound installed and its thread held at `afterRestoreSoundApplied` while the older
  restore's guard runs (C), asserting the newer sound stands, that a host save taken there persists
  the newer sound, and that the newer adoption then settles sound, Settings and A/B state together;
  and three restores in sequence each held after its install (E) — C and E also read the
  engine-config word at the seam and require it to carry the installing restore's oversampling
  already, the ordering rule observed directly; and a Settings edit landed while a restore is
  mid-install (through `insideSoundReplacement`, lock held, so the seam only signals and waits
  bounded), required to survive that restore's adoption (F, the boundary that moves with the
  announcement). The oracle is the authored sessions. Scenario D as stated needs two host state
  calls in flight (outside §11) and is structurally impossible under the new order.
  Mutation-tested — reverting to install-then-announce fails **8** checks (C, E, F): width 0.21
  where 0.57 is the newer session's, in the live sound and in the host save; removing the guard's
  announcement term alone fails **4** (C, E), which is the term shown load-bearing.

* **State test 62 — a settled sound is one session's, never a mixture** (round 17, ADR-0036 §24).
  A whole-sound replacement is `apvts.replaceState` (locked by JUCE) followed by a LOOP of
  per-parameter writes that was locked by nothing, so a host thread's restore install and a
  message-thread A/B apply, undo or preset load interleaved and the settled parameter set held values
  from BOTH sessions — repaired only at the next adoption, up to one 20 Hz period later. Four
  observation points: the settled parameter set; live playback from an audio thread across the
  overlap; an immediate host save; and a preset load — factory rows included, whose apply is
  "defaults, then the table's overrides" and never passed through the tree-shaped path. The competing
  restore is landed exactly mid-loop through the `insideSoundReplacement` seam rather than raced for;
  a `fireOnce` latch is required because the seam fires inside EVERY replacement, the competitor's
  own included. Its oracle is a pair of vectors read from instances that restored one session each
  and nothing else, never a production helper compared against itself; leg G classifies against the
  PRESET's own sound, because a factory apply writes values belonging to neither authored session and
  "not a mixture of A and B" would otherwise be vacuously true. Three legs classify BEFORE the
  adoption runs, since the §14 re-install repairs a mixture wholesale and a later reading measures the
  repair. The playback leg asserts only on samples taken once both writers have provably finished: a
  reader that lands inside ANY replacement, uncontested ones included, necessarily sees a partial set,
  and `replaceState` additionally carries a choice parameter through the tree's denormalised form, so
  it momentarily reads as its snapped neighbour. Mutation-tested — removing the five exclusion scopes
  fails **6** checks, with 30 parameters from one session and 3 from the other. Heap-allocated
  processors: see the 1 MB-stack note below. **Two seams, opposite contracts**:
  `beforeSoundReplacementWrites` (used by State tests 49 and 51) fires BEFORE the §24 lock, so a
  harness may hold a replacement open there and let a competitor run to completion;
  `insideSoundReplacement` fires part-way through the write loop WITH THE LOCK HELD, so a harness may
  sample or arm from it but must never join or wait on a thread that itself replaces the sound. One
  coverage gap is stated rather than glossed: the view-param (`bypass`) capture moved inside the
  scope in the same round has NO regression, because this test's oracle classifies the preset-carried
  set and `bypass` is excluded from it.

* **State test 61 — a relative operation acts on the session it observed** (round 16, ADR-0036 §23).
  `abToggle` and `PresetManager::step` derive a target and then call a primitive that DRAINS on the
  way in, so a restore landing in the gap was adopted after the target had been derived from the
  session it replaced: the A/B toggle became a NO-OP (its target was already the restore's active
  slot, so `abSwitchTo`'s "already there" guard returned) and `step` loaded the neighbour of a
  selection that was gone, onto the restore's session. Both operations × six orderings: nothing
  pending; already pending; **arriving at the decision point** (through the `atRelativeDecision` /
  `beforeRelativeTarget` seams, which fire at the operation's last observation point); adopted just
  before the call; two restores around one operation; and repeated operations with a restore between
  them. Discriminated by fields the operations do not move — the preset name, the adopted Settings
  TREE (not `oversampleIndex()`, which is the engine-facing atomic the restoring thread publishes
  synchronously by design), and the active slot. Mutation-tested — pointing the two operations back
  at the draining shells (`abSwitchTo`, `load`) fails **9** checks.

* **State test 60 — a restore that carries no baseline is clean against ITS sound** (round 15,
  ADR-0036 §22). The two session shapes that record no `presetBaseline` — written before 0.6, or
  saved on a nameless A/B slot (present-but-empty since 0.9.2) — used to have their clean baseline
  read off the LIVE parameters when the message thread adopted the restore, so every sound edit made
  in the pending window was absorbed and the indicator called the user's own edits clean. Four
  shapes (absent, empty, its own sound, another sound) × five orderings: adoption alone, an edit
  inside the window, an edit before the arrival, an edit after the adoption, and several edits then
  a second restore. The `another sound` shape is the discriminator — it is the only one whose right
  answer differs from what the fallback produces. The oracle is a CONTROL INSTANCE that restores the
  same bytes and is never touched, so it shares no code with the decision under test. Mutation-tested
  — restoring the live read fails **16** checks.

State tests 22 and 27 were re-shaped in the same change: their off-thread requester used to be a
`juce::Value` written from a worker, which after D-2 models nothing the plug-in does; both now drive
the real `setStateInformation` from the worker, and 27 asserts the ORDER of reported values because
the tick that adopts a restore delivers its latency from inside the adoption.

**Windows has a 1 MB stack, and the suite must fit in it.** Linux and macOS give the main thread
8 MB; a Windows console EXE gets **1 MB**. `AnamorphAudioProcessor` is ~138 kB, and a compiler gives
each of a function's sibling-scope locals its own frame slot rather than reusing one — so a test that
declares several of them overflows on Windows ALONE, and does it on ENTRY to the function, before its
first line runs. State test 59 did exactly that in round 12: the whole suite died there, the buffered
log went with it, and CI reported one truncated line and no summary. **A test needing more than a
couple of processors must take them from the heap** (`std::make_unique`) — splitting the legs into
separate functions is not enough, because the compiler inlines them back into one frame. Reproduce
the Windows stack locally:

```bash
( ulimit -s 1024 && ./build/AnamorphStateTests_artefacts/Release/AnamorphStateTests )
( ulimit -s 1024 && ./build/AnamorphTests_artefacts/Release/AnamorphTests )
```

The `linux` job runs exactly that as a blocking step (*Self-test suites under a 1 MB stack (Windows
parity)*), so the constraint is checked on every push where the suites are actually developed rather
than only by the slowest job in the matrix. It is a proxy — MSVC's frame layout is its own — but it
reproduces the failure it exists for.

**The DSP suite is in the guard too, since 2026-09-07.** It used to be excluded because it "holds no
processors". It holds no `AnamorphAudioProcessor` — `AnamorphTests` compiles `tests/dsp_tests.cpp`
alone — but that is not the rule: what overflows a frame is a large automatic of any type, and
`dsp_tests.cpp` declares `anamorph::AnamorphEngine engine;` as a local in dozens of tests. Measured
with `g++ -fstack-usage`, the largest frames are **709,760 bytes** in the state suite
(`testSettingsPublicationIsFieldLevelAndOrderedByObservation`, `tests/state_tests.cpp:22266`) and
**289,440** in the DSP suite (`testPendingDuckDoesNotSurviveActivation`, `tests/dsp_tests.cpp:1434`)
— 68% and 28% of the Windows reserve. Use `-fstack-usage` to judge headroom, never a PREfast `C6262`
alert: /analyze sums a function's locals across disjoint sibling scopes, so its number for
`tests/state_tests.cpp:15566` is 1,285,476 where the real frame is 284,800.

**Both anchors re-measured 2026-09-19 on `b6af84e`, and both written in full for the first time.**
The state figure read 708,480 at `state_tests.cpp:17430` and the PREfast example 1,280,508 at
`state_tests.cpp:2659`; both were spelled as BARE FILENAMES, which `check-citations.py` does not
claim as citations — it requires a `TRACKED` path verbatim — so neither was re-aimed when the
functions moved, and :17430 and :2659 now land in the middle of unrelated tests. The measurement
itself held up: the state maximum is still the same Settings test (+1,280 bytes since round 17's
708,480), the DSP maximum is unchanged to the byte, and of the **1,683** functions `-fstack-usage`
reports across the two translation units, **none** reaches 1 MiB.

**The four ADR-0053 tests PREfast flags on PR #144, measured rather than argued (round 16).** The
wheel work added four functions and PREfast opened one `C6262` on each. One `AnamorphAudioProcessor`
automatic is `sizeof` **141,320 bytes**, which is the whole of it:

| Alert | Function | PREfast says | `-fstack-usage` says | Of the 1 MB reserve |
|---|---|---|---|---|
| 167 | `testAWheelNotchInsideAPressBelongsToIt` (:4801) | 569,696 | **284,224** | 27 % |
| 182 | `testAScrollIsOneUndoStep` (:7093) | 432,084 | **142,688** | 14 % |
| 187 | `testHoldingSoloAndScrollingMovesTheBand` (:8784) | 142,296 | **142,400** | 14 % |
| 189 | `testAWheelNotchInsideAKnobPressBelongsToIt` (:9109) | 426,672 | **142,464** | 14 % |

**Re-measured after round 17, which added State test 90 and State test 86 leg Z7.** The four figures
above move by +32 bytes each (leg Z7's locals) and are otherwise unchanged: **284,256 / 142,720 /
142,432 / 142,464**. The new `testAUserStepsEndpointsBelongToTheUser` is **141,888** — one
`AnamorphAudioProcessor` and nothing else, **13.5 %** of the reserve, the smallest of the family, so
if `/analyze` opens a `C6262` on it the disposition below already covers it without re-measurement.
`testTheABHistoryObeysItsCap` (round 16) is **141,712**, likewise. The suite maximum is still the
pre-existing Settings test, now 708,624.

Test 80 is the only one of the four that holds **two** processors live at once — an outer `proc` plus
one of `proc2`/`proc3`/`proc4` in a nested scope — and 2 x 141,320 is its real frame almost exactly.
The other three hold one each, and the two that PREfast puts near 430 K are the sum-across-siblings
artefact this section already documents; test 87's claim is the one that happens to be accurate,
which is the control that says the tool is not simply wrong everywhere. **None of the four raises the
suite's maximum frame** — that is still the pre-existing Settings test at 68 % — and both binaries
run green under `ulimit -s 1024`, which is the control that actually holds this line.

**Alert 209 on PR #149, measured rather than argued (round 44).** PREfast reported *"Function uses
'433548' bytes of stack"* at line 13318 as PREfast anchored it -- `tests/state_tests.cpp:14647`
today (:13701 when this was written; re-aimed 2026-09-19, and the alert now reads 433740 at that
line) -- which is
`testNonFiniteParameterInStateIsRejected` -- **State test 17, a pre-existing test this round did not
touch**. The same alert, byte-identical at **433548**, is in the predecessor run's SARIF on
`0e32e65` at `state_tests.cpp:12870`, which is where that function sat before State test 114 was
inserted above it; only the line moved, which re-keys a Code Scanning alert and makes it read as
new. It is the sum-across-siblings artefact again: three `AnamorphAudioProcessor` automatics
(3 x 141,320 = 423,960) in scopes where only two are ever live at once, plus about 9.6 KB of other
locals. Measured with `g++ -fstack-usage` on ninja's own compile line, the real frame is
**289,360** bytes -- **27.6 %** of the Windows 1 MB reserve, and well under the suite maximum,
which is still the pre-existing Settings test at **709,600** (67.7 %). Both binaries run green
under `ulimit -s 1024`. **No change was made**, on the rule this section already states: the alert
text is not a frame size, and the control that holds this line is the guard step. Round 44's own
two functions were measured on the same run and raise nothing:
`testAPresetFileIsOneWellFormedDocument` is **143,360** and
`testThePresetUnreadableStateExpiresByItself` is **142,096** -- one processor each, 13.7 % and
13.5 %.

**Re-measured for round 23's two new tests, on the same compile line.** State test 96
(`testAnamorphsOwnBareBracketsDeclareTheirEndpoint`) is **142,112** bytes — three
`AnamorphAudioProcessor` automatics in DISJOINT sibling scopes, and GCC gives them one slot, which is
the lifetime overlap /analyze does not model and the reason a `C6262` on this function (if one opens)
is the same artefact as tests 80 and 87's. State test 97
(`testTheDeferredBaselineAndTheDoorTheEditorPicks`) is **480** bytes: both of its processors are on
the heap. The suite maximum is still the pre-existing Settings test, measured **708,864** on this
toolchain (the 708,480 / 708,624 figures above are the same function on the round-16 and round-17
measurements; the drift is the toolchain's, not a new automatic), and both binaries run green under
`ulimit -s 1024`.

**Both suites also run with `stdout` unbuffered**
(`setvbuf(..., _IONBF, ...)`), so a crash can no longer take the log with it: on Windows the CRT
buffers a pipe fully, which is why the round-12 failure arrived unreadable.

**A background thread must prove it ran, and must not eat the machine.** Several state tests keep a
thread alive for the whole of an operation because that is the condition under test — an audio
thread processing under a restore (38, 39), a host thread autosaving under a preset walk or an undo
walk (39, 44), an automation thread writing under a preset save (52 leg (d)). Two rules apply to
every one of them, both learned from failures rather than from first principles.

*Prove it ran.* `std::thread` guarantees the thread starts, **not** that it is scheduled before its
creator does anything else, and a Release-build save is a few hundred microseconds. State test 52's
automation thread lost that race on a macOS arm64 runner on 2026-09-04: the save finished first, the
writer saw the stop flag on its first look and wrote nothing, and the leg's own non-vacuity check
failed the suite (2236 checks, 1 failure) on a tree whose only change since the previous green run of
the same job was one markdown file. Every such leg now WAITS, bounded, for the worker's own counter
to advance before the operation starts, and asserts that sample rather than a count taken after the
join — a post-join count cannot tell "wrote during the operation" from "started as it returned".
Tests 39 and 44 already did this; 38 and 52 were brought into line in round 13.

*Do not eat the machine.* A free-running spinner is nearly free natively — it lands on another core
while the message thread sits in `d2::waitFor`'s 5 ms sleeps — and ruinous under a **serialising**
checker. valgrind runs one thread at a time and instruments every instruction, so an unpaced spinner
takes turns with the thread under test and consumes most of the run. Measured on this suite:

| | native | under `valgrind --tool=memcheck` |
|---|---|---|
| State test 38, unpaced | < 0.5 s | **5 m 05 s** (CI), ≥ 9 min locally |
| State test 39, unpaced | 20.4 s | **> 30 min**, unfinished at the job's 45-minute cap |
| State test 38, paced | < 0.5 s | **< 1 s** |
| State test 39, paced | < 0.5 s | **6 s** |
| whole state suite | 27.5 s → **6.9 s** | never finished → **9 m 42 s**, 2272 / 0, `ERROR SUMMARY: 0 errors` |

`d2::Pace` is the fix and it is uniform: no lane, job or environment variable changes behaviour. A
spinner rests a multiple of what its own last iteration cost (capped at 50 ms), so it takes a bounded
SHARE of the machine on any target — proportionally tiny natively, most of the serialised CPU handed
back under memcheck. It also removed a self-inflicted native cost: on a 4-core box two unpaced
spinners were starving the message thread they were supposed to be running underneath, which is most
of what State test 39's 20.4 s was. Any new long-lived worker in this suite uses it, and asserts its
non-vacuity counter.

**Historical shared-folder concurrency finding.** Before the State filesystem fixture, the suite
wrote into the real user preset folder, parked and restored same-named presets,
and several tests asserted the folder's *listing* (row order, a deleted preset ticking nothing, a
foreign file's position). Two instances running concurrently therefore read each other's files:
measured in round 10, a plain run overlapping the `tsan` lane's own suite run failed State test 52
leg (i) about 1 run in 9 — a probe preset reloaded with the other process's bytes — and two
deliberately concurrent plain runs failed 2 and 8 checks across tests 10, 12, 13, 24 and 28. Nothing
is wrong with any of those tests; the old harness assumed exclusive use of the folder. The current
State executable gives each process its own preset/temp root and the direct-launch controls exercise
overlap. Other resources and performance-sensitive measurements may still require serial execution.

### 0.9.10 focused state and host interaction coverage

`tests/state_hardening_tests.h` is included by the existing state target (no new target or private
production access). Its four numbered tests run in the ordinary suite:

- **142:** safe NaN formatting through real session/preset writers, both host threads and A/B
  slots; finite XML identity, unchanged live readback, existing invalid-value restore rules.
- **143:** a host gesture listener delivers the only `mouseUp` during drag/wheel band-move
  startup, with cached button state already up. No second release or cancellation supplies the
  expected closes. Both pins balance, Solo stays unchanged and the next user edit has its own
  Undo boundary. Stale-state and gesture-close reentry legs cover cancellation and duplicate
  closes; a nested no-op wheel event during a store must not drain the release before its caller.
  Failure-only cleanup runs after the assertions; it cannot make a broken leg pass.
- **144:** original bytes versus decoded text at the outer and inner parser surfaces: all five
  RISK-015 classes, declared-length controls, refusal/application witnesses, repeated restores and
  invalid UTF-8 that makes the inner 256 KB check independently reachable.
- **145:** host advancedMode writes with closed/open editor, background update/coalescing,
  resize reentry, pending-update destruction and restore overlapping construction. Runs last
  because it starts/stops JUCE's event loop; Linux/BSD editor cases use Xvfb and no native peer.

Each can run alone via `--nonfinite-save-probe`, `--nested-release-probe`,
`--host-acceptance-probe`, `--advanced-mode-probe`. `--nonfinite-ingress-probe` prints current
host/text/restore semantics. `--restore-lock-probe` measures F9's outer-held-lock edge;
`--restore-reentry-probe` retains the original assertions and also runs inside State 148.
It checks saves inside the latency callback so an adoption guard cannot hide a mixed snapshot;
Accepted ADR-0068 fixes its former metadata failures by committing before the callback.
These direct State probes initialise the same per-process filesystem fixture as the full suite.
Evidence, negative controls, commands and environment limits:
`worklogs/STATE_HOST_HARDENING_0.9.10.md`.

`tests/state_tests.cpp` (**146 tests**, State tests 1–149 with 13–15 unassigned; own console target `AnamorphStateTests`) automates the
COMPATIBILITY policy family against the **real `AnamorphAudioProcessor`** (the target compiles
the plugin sources; since 2026-08-21 it also constructs and destroys the real editor, headlessly
and without ever showing it. Later interaction fixtures drive real components; State test 145
runs the real message queue on Linux/BSD, still without a native host peer):
serialized-schema shape (every `SERIALIZATION_REGISTRY.md` field), a **parameter-registry
snapshot** (IDs/names/order/automation flags/step texts exact + range mappings probed at 5
normalised points, vs `tests/fixtures/parameter_registry.snapshot`), a raw-exact
save→load→save round-trip (byte-identical; APVTS + `raw` + InternalState + A/B slots + preset
meta; undo cleared), the three legacy migration paths via frozen fixtures
(`legacy_0_2_bare_apvts.xml`, `legacy_pre_0_6_4_ab_slots.xml`,
`legacy_pre_0_8_4_view_params.xml`), corrupt/foreign-state robustness (garbage/truncated blob,
out-of-range `AB@active` clamp end-to-end, unknown future fields, corrupt slot XML), the user
preset save→reload round-trip incl. the exclusion rules (`mbSolo` reset, Bypass/`advancedMode`
untouched), A/B + view-param preservation across restore, **factory/user preset identity when a
user preset carries a factory preset's name** (0.9.2: saving under the shared name selects the USER
row, both rows stay individually selectable, an A/B round-trip keeps the identity, an undo after a
save keeps it too, a preset switch invalidates redo when the identity moves even if the two presets
sound identical **but re-picking the already-selected row does not**, and a
`.anamorph` loaded from OUTSIDE the preset folder or a user preset deleted from disk both tick
**nothing** rather than falling back to the same-named factory row),
**factory-id integrity** (ids present, unique, and every one resolving in the table — an
unresolvable id would apply the plain defaults, so exactly one factory preset may sit on the
all-defaults signature), and the **indicator identity across a session reload** (factory and user
identities restore, per A/B slot; an unresolvable factory id, a deleted user preset, a preset nested
in a SUB-folder of the preset folder, a preset whose file NAME `juce::File::isAbsolutePath` accepts
(a leading `~` on POSIX) and a pre-0.9.2 session with no identity each take their documented
fallback; and in EVERY one of those
eight paths — the seven that go through the reload helper plus the A/B slot check — the restored
parameters are asserted bit-identical, because the identity is metadata and must never influence the
sound), and the **wrapper audio path** (`testWrapperProcessBlockAudioPath`, 2026-08-18: the real
`processBlock` over a denormal-provoking noise→silence matrix with **no test-side FTZ arming**, so
it regresses `processBlock`'s own `ScopedNoDenormals` — and it is the only test in either suite
that drives the wrapper's audio path, which is what points the `sanitizers` job's ASan/UBSan and
valgrind runs of this suite at the wrapper's parameter snapshotting and buffer handling; a
liveness RMS check first proves the invariant is not vacuously green, and the
`ANAMORPH_TESTS_NO_FTZ` escape relaxes only the denormal half, exactly as in the DSP suite),
and the **editor lifetime** (`testEditorConstructDestroy`, 2026-08-21: `createEditor()` five times
over, each laid out and destroyed through `editorBeingDeleted`, asserting the premise first — a
non-null editor of the concrete type — then that layout ran and that **no peer was created**, so
"headless" is a property the test proves rather than one the environment happens to supply).
It needed no new target and no CMake change: this binary already compiled `PluginEditor.cpp` and
already linked `juce_audio_utils`/`juce_dsp`/`juce_opengl`, because `createEditor()` references
them — it had simply never been called. What that buys is the reason to do it here at all: this
suite already runs under **ASan+UBSan+vptr, LeakSanitizer, valgrind memcheck and LTO codegen**, so
the editor's constructor and destructor — 68 direct children, three LookAndFeels, an
`OpenGLContext` member, a `VBlankAttachment` and a `FrameClock` — now run under all of them.
Measured clean on the first exposure: 940×720, 68 children, five construct/destroy cycles, no
sanitizer report. **Linux-only by construction** (`#if JUCE_LINUX || JUCE_BSD`): headless editor
construction is unverified on Windows and macOS where this suite is also a blocking gate, and
KI-007 records that the GPU-less Windows runner cannot host editor GUI tests at all — every
instrument this test feeds is a Linux job, so the scoping costs no coverage. Widening it needs one
green run on the other two, not an argument.
Evidence [Verified]: tests/state_tests.cpp; CMakeLists.txt (`AnamorphStateTests`).

**Road-map R7's production-path coverage in the processor — State tests 123–125 (PR #155,
2026-09-22)**,
each driven through `AnamorphAudioProcessor` as a host drives it and proven live by mutation
(`worklogs/R7_PRODUCTION_PATH_COVERAGE.md`). **State test 123**
(`testAHostNanParameterDoesNotLatchTheChain`) sends one NaN `amount` through
`setValueNotifyingHost` — the call JUCE's VST3 wrapper makes, which passes NaN to the raw parameter
(a control asserts that premise, so a JUCE that starts rejecting NaN says so instead of passing) —
and requires every algorithm back within 6 dB one second after the host is finite again. Before the
`HaasProcessor` / `VelvetNoise` `reset()` reseed (ADR-0009, Implementation note 2026-09-22) Haas and
Velvet stayed at −180 dB until a re-prepare. **State test 124** (`testTheDocumentedIoContract`)
checks the README / `COMPATIBILITY_MATRIX.md` I/O contract through the real negotiation — stereo →
stereo and mono → stereo accepted, mono → mono and stereo → mono refused — and that a mono → stereo
processor fed junk in its output-only second channel produces output bit-identical to stereo →
stereo fed L = R, with widening engaged. **State test 125**
(`testTheTransportMachineWithoutASampleClock`) drives a ppq-only playhead at 123.4 BPM, and one that
reports play state only: continuous playback keeps the held peak, a seek clears it (ppq only), a
stop keeps it and the restart clears it. Its rig calls `setRateAndBufferSizeDetails` before
`prepareToPlay`, as every JUCE wrapper does: without it `getSampleRate()` is 0, every derived
position is 0, and the continuous-playback leg passes for the wrong reason.

**The host reset keeps the configured modulation sound — State test 126 (PR #155, 2026-09-23).**
**State test 126** (`testAHostResetKeepsTheConfiguredChorusSound`) drives
`AnamorphAudioProcessor::reset()` — the call VST3 `setProcessing(false)` and AU `Reset()` make —
for Chorus and Dimensional. It asserts that the configured Amount (1.0 and 0.7) is the effective wet
from the first sample after the reset; that the output is bit-identical to a fresh processor for
0.5 s at Oversampling Off and 2× × Amount 1.0 and 0.7; that audio tails are still cleared (silence
after loud material is exactly 0, against a no-reset control that rings); that `prepare()` is
unchanged; and that the AU order, `prepareToPlay()` then `reset()`, is bit-identical to
`prepareToPlay()` alone. Before the fix a host reset zeroed the chorus's wet and depth, so every
transport stop faded the sound back in from dry over ~50 ms and left the depth glide stalled short
of its target (−47 dB at 48 kHz); 8 of its 16 checks fail against that engine. Its rig sets the
parameters before `prepareToPlay`: set after it, they open a discrete duck the fresh twin does not
have.

**A host reset inside an A/B, preset, undo or redo swap lands settled — State test 127 (PR #155,
2026-09-23).** **State test 127** (`testAHostResetInsideAForcedSwapLandsSettled`) drives each route
that raises a forced swap — A/B in both directions, a reload of the Haas factory preset "Drum Spread"
(found by id), undo and redo — with Advanced Mode on and an edit that moves Mix, Width, Output (not on
the preset route) and the Haas delay, both ends kept off the smoothers' neutral values, and calls
`AnamorphAudioProcessor::reset()` 64 samples and 287 samples (the fade is 288) after the route, and
again after the swap has finished. Every leg must be bit-identical to a processor holding
the post-route parameters, set before `prepareToPlay`, over the next 0.5 s. Against the pre-fix
engine the ten in-fade legs fail (max|d| 0.15–0.44; every one still differs at the end of the 0.5 s
window, where the Haas delay stalled) and the five finished-swap legs pass.

**A non-finite Velvet density does not freeze the density — State test 128 (2026-09-24).**
**State test 128** (`testANonFiniteVelvetDensityDoesNotFreezeTheDensity`) is Test 64's Velvet half
through the processor: a host's NaN and the text "nan" through the parameter's own text parser (the
editor's value box and a host's text entry both call it) reach `velvetDensity`'s raw value, live, before
`prepareToPlay`, and before a re-prepare; then the host sends 0.9 and resets. Every leg must be
bit-identical to a processor that never received the NaN, with a control proving the move audible.
Premise controls: the NaN reaches the raw parameter, "nan" parses to NaN, and a host NaN on Mono
Maker Freq lands finite (500 Hz) — which is why Test 64's Mono Maker half is engine-only. Against the
pre-fix code all four legs differ (from the finite move, or from the re-prepare).

**Level Match Apply never writes a NaN into Output Gain — State test 129 (2026-09-24).** The matcher
publishes NaN for the few microseconds between a non-finite input sample and the self-heal's reset,
and Apply locked it into Output Gain: silence through a host reset and a re-prepare, `value="nan"` in
the saved session, and an Undo to 0 dB instead of the user's value. That window lives inside
`engine.process()`: no public API can plant the NaN, and a serialised scheduler almost never lets a
click land in it (valgrind reached it in 1 of 4 runs, one pinned CPU in 1 of 8), so the first
version of this test could pass without Apply ever reading a NaN (Devin review). **State test 129**
(`testApplyNeverWritesANonFiniteGain`) therefore has three legs. **A** — the processor's test seam
`seams.atApplyMeasurement` (empty in production) hands Apply the NaN; the seam must fire exactly once,
which proves Apply ran to its measurement, and then Output Gain must keep the user's value bit for
bit, Level Match stay on, the host see no notification or gesture, the saved Output Gain stay
unchanged, and the plug-in keep playing. **B** — the control: the same seam with the matcher's own
finite reading, which Apply must lock (Output Gain = the reading, Level Match off, a host
notification inside a gesture), so a pass of A means "refused a NaN", not "does nothing". **C** — the
real window: an audio thread on NaN-laced input, the main thread applying the instant it reads NaN;
corroboration only, reported rather than required. Pre-fix (guard removed): A fails five checks with
its liveness satisfied, and C fails; with Apply disabled, A's and B's liveness checks fail. Legs A
and B run identically on one pinned CPU.

**Level Match engages at the level it measured, on every production path — State test 130
(2026-09-24; ADR-0007, Amendment 2026-09-24; KI-031).** The processor half of Test 66, through
`AnamorphAudioProcessor` (Advanced Mode on, Haas, Drive 8, Output Gain −3 dB, 48 kHz / 256, seeded
continuous noise), with the same metric: a twin processor takes the same forced duck at the same block
(the same user-preset load, or `getEngine().requestDuck()`) and keeps Level Match off. Legs: (1) Undo of
Apply cycled Apply → Undo → Redo → Undo at Drive 8 (Redo keeps the applied Output Gain within 0.02 dB),
and Undo of Apply at Drive 4 and 10 — LAND; (2) Level Match on by hand after Apply, and from Output Gain
−12 dB — LAND; (3) a positive match — LAND, no dip; (4) a user preset that turns Level Match on with the
sound unchanged, under Haas (Drive 8) and Chorus (Drive 10), reloaded twice — LAND, with Chorus Rate's
one-ulp reload drift reported (a `::warning::` if it ever moves 0 ulp); (5) Case B — a user preset with
Level Match on and Drive 10, and Advanced Mode turned on with the Level Match parameter on at Mix 0.5 —
glides (φ 0.80), with the Mix 1 / Multiband-off toggle as the landing control; (6) A/B from slot B (off)
to slot A (on) — max|D| ≤ 0.1 dB, and on a Multiband-off base bit-identical from the first full-level
block to the same switch between two Level-Match-on slots; (7) a host reset one block into the
Undo-of-Apply fade-out and inside its fade-in — max|D| ≤ 0.1 dB, with liveness: the reset block's energy
differs from the same Undo without the reset; (8) Level Match on in both states, an Undo moving Drive 0 →
10 — glides (φ 0.71), pending F13(2). Preset files use unique names; a same-named user file is parked and
restored (State test 8's pattern). 114 checks, ~0.63 s native. Against the pre-fix engine 24 of the 114
fail — both LAND checks on each of the twelve LAND legs (D_F +2.84 to +5.65 dB, +3.34 on the Chorus
reloads, −4.88 dB at the positive match); a bitwise sound comparison fails Chorus reload #1 (+3.34 dB);
an injection that loses priority fails leg 6's identity pair.

**Level Match re-arms what an A/B injects and keeps what a re-prepare did not change — State test 131
(2026-09-24; ADR-0007, Amendment of 2026-09-24, F13(2); KI-030).** The processor half of Test 67,
through `AnamorphAudioProcessor` exactly as a host and the editor drive it (Advanced Mode on, Haas
50 % / Width 130 %, Multiband off, Output Gain −3 dB, 48 kHz / 256, one seeded correlated-noise stream,
every processor on the heap). Two instruments: the **re-arm probe** (State test 120's observation — a
lane sharing the run's whole history is fed silence from the event on; a re-armed analysis holds the
published value, < 1e-6 dB over 1 s from the duck's bottom, a carried one moves it) and the **accuracy
metric** (a fresh processor prepared directly at the destination and fed the identical input from
sample 0: D per block, and g, the per-block least-squares gain of the outputs, residual ≤ 1e-3).
Legs: (a) A/B between slots that differ only in Drive (2 ↔ 8, 0 ↔ 10; Level Match on in both, each
slot left converged) — the bottom block publishes the destination slot's remembered gain, then
max|D| and max|g| ≤ 0.3 dB for 3 s (0.020–0.147 dB; pre-change 1.38–4.92 dB) and the probe holds;
(b) A/B between slots that differ only in Output Gain, in Level Match (off → on) or in Dimensional Style
under Haas, the destination's memory deliberately stale — not re-armed (the probe moves 2.12 dB) and
bit-identical from the first full-level block to the same switch between identical slots, whose probe
moves too; control: a Width one grid step off is re-armed (its probe holds); (c) Undo and a user preset
moving Drive 0 → 10 and 10 → 0 beside the same live edit — within 0.5 dB of the live edit from 0.1 s
(0.317 / 0.167 dB) and every probe moves, with the route proof that the forced swap adopts the Drive
rise at its bottom, two blocks after the live edit (Q2, unchanged); (d) Undo of Apply still lands
(max|D| 0.028 dB) and a user preset that turns Level Match on with Drive 8 → 10 still glides (φ 0.80)
(Q3, Q4, unchanged; State test 130 is the depth); (e) `prepareToPlay (48 kHz, 256)` again after 2.5 s
at Drive 8 keeps the published value bit-exact (−6.03 dB; pre-change 0 dB), plays within 0.1 dB of
the fresh processor from its first proportional block (0.017; pre-change 1.95 dB) and re-arms; a
512-sample re-prepare and a restore of Output Gain alone keep too; a new rate (44.1 kHz) and a restore
that moved Drive flush to exactly 0 dB. A fresh Apply after a valid callback writes the kept value
(−6.03; pre-change 0.00); (f) a settled host reset keeps and re-arms, and a host reset one block into (a)'s
fade-out stays within 0.3 dB of the fresh destination (0.080); (g) Apply 0.5 s after (a)'s first A/B
writes within 0.2 dB of the fresh destination's match (−2.770 against −2.826; pre-change −4.400), and
Undo restores Level Match on at −3 dB. Preset files use unique names; a same-named user file is parked
and restored (State test 8's pattern); (h) a fresh processor first prepared at 44.1 kHz and configured
afterwards measures within 0.3 dB of one configured first (0.016 dB after 2 s). 97 checks, ~0.65 s
native. Against the pre-change engine 21 of the 97 fail — (a)'s D, g and probe on all four switches,
(b)'s control, (e)'s seven keep / re-arm / Apply checks and (g)'s Apply. Eight engine variants are each
rejected by the leg that pins what they change: no injection re-arm, a re-arm at every injection (leg
b), a re-arm at every forced bottom whose measurement inputs differ (leg c), no same-rate keep, a keep
that ignores the rate or the primed snapshot, a keep that does not re-arm, and a keep decided without
"prepared before" (leg h). **State test 120**'s leg 2 now pins the same boundary from the R6 side: after
re-converging, a same-rate re-prepare keeps the published gain bit-exact and
silence then moves 0.000000 dB, and a re-prepare at a new rate still flushes the whole matcher (2 of
its 16 checks fail against the pre-change engine: 0 dB kept, 4.06 dB of movement).

**A kept Level-Match result plays from the first quiet block after a same-rate re-prepare — State test
132 (2026-09-25; ADR-0007, Amendment of 2026-09-24, F13(2) Q5, and its correction of 2026-09-25; the
Devin review of PR #156).** The processor half of Test 68, through `AnamorphAudioProcessor` exactly as
a host drives it (APVTS parameters, `prepareToPlay` for the re-prepare, `setStateInformation` for a
restore, `processBlock`; 43 heap processors in lockstep on one seeded stream). The applied gain is run /
twin per sample, the twin a processor identical but for Level Match off at Output Gain 0 dB. Legs:
(1) the Devin review's example — Drive 8 converged to −6.0306 dB, `prepareToPlay (48000, 256)` again,
resumed at −70 dBFS: the applied gain is the kept value at the first sample and for the whole 0.12 s
(pre-fix −0.001 / −0.371 / −1.162 / −2.503 / −6.031 dB at 0 / 10 / 30 / 60 / 120 ms), with a no-re-prepare
control (liveness) and a loud resume that snaps on both engines (within 2e-4 dB of that block's value,
so a kept start that suppressed the snap is caught); (2) −90 and −125 dBFS; (3) Drive 20,
Drive 2 and a positive match (−10.40 / −2.76 / +7.66 dB); (4) a 512-sample re-prepare and a restore of
Output Gain alone (both keep); (5) a restore that turns Level Match on across a same-rate re-prepare —
kept, the consistent answer (a loud resume snaps there too); (6) right after a kept re-prepare, an A/B
(the slot's gain wins; since 2026-09-25 that pair plays a 4 s pre-roll of its own first, so slot A is
MEASURED when its early visit leaves it and the kept premise is the measure's — ADR-0007, Amendment of
2026-09-25, A/B provenance) and a host reset (the applied gain continuous and still kept). A fresh Apply
after a valid callback writes the kept value. The output comparison starts eight blocks after the
accepted Apply. (7) Level Match off across the re-prepare, then a hand Case-A engage (lands) and Case-B
engage (glides from unity, φ 0.78); (8) 44.1 kHz — the unchanged flush, a quiet glide and a loud snap;
(9) invalid results — a restore that moves Drive (flush), a NaN input sample the self-heal flushes, and
`injectMatchGainDb (+Inf)` with Level Match off leaving a NaN published value at the boundary (flushed
by the `isfinite` term): each starts at unity and glides. 124 checks, ~0.4 s native. Against the pre-fix
engine 30 fail — exactly the three kept-contract checks on each of the ten kept legs; every premise,
liveness, snap, A/B, Apply, Case A / B, 44.1 kHz and invalid-result check passes on both.

**A same-rate re-prepare keeps the Level-Match result only while it is current, through the processor
— State test 133 (2026-09-25; ADR-0007, Amendment of 2026-09-25; the Devin review of PR #156).** This
(`testLevelMatchReprepareKeepsOnlyACurrentResultThroughTheProcessor`) is the processor half of Test 69, driven through `AnamorphAudioProcessor` as a host and the editor
drive it: gestures with `pollUndoCoalesce`, `processBlock`, `prepareToPlay`, `reset()`, undo / redo,
`abSwitchTo`, the preset browser's load, and `applyAutoGain`. Heap processors run in lockstep on one
seeded stream.
- **Flush and keep.** "Flush" means the published value is exactly 0 dB after `prepareToPlay`; "keep"
  means it is bit-identical across it.
- **The oracle.** A fresh processor at the destination sound is the measure's answer.
- **The restore route.** This is the same edit made with no block before `prepareToPlay`, which the
  prime sees.

Legs:
- **(1) Devin's example.** Width 1 → 2, one block, re-prepare. It flushes, then publishes and plays
  bit for bit what the restore route does for 3 s. A second re-prepare 1 s later keeps the restarted
  measure.
- **(2) The same claims for Drive up and down, Mix, Amount (at Width 2), and a 48-block Width drag.**
- **(3) Forced swaps changing Drive** (Undo, Redo, a user preset), re-prepared right after the bottom:
  - they flush, where the no-swap lane keeps;
  - left to converge, they keep;
  - an A/B between converged slots keeps the injected gain, with P1b's re-arm unchanged.
- **(4) Apply, and Undo of Apply:** kept (not measurement inputs).
- **(5) Output Gain (with Level Match on and off) and Output Balance:** kept.
- **(6) Width re-prepared half-way (2 s, 0.41 dB off) flushes;** caught up (6 s) it keeps.
- **(7) After (6)'s keep, a −70 dBFS resume** plays the kept value from the first sample (State test
  132's metric).
- **(8) Host resets.** Each keeps the published value, and a re-prepare after it still flushes: one
  block after the edit; 1 block or 0.5 s after a Drive rise; 1.5 s after the edit; one block into a
  preset's fade-out, where the reset completes the swap. The first implementation of this change
  (current once the pre-change energy was under half and one block agreed) called two of these
  current and kept them 0.42–1.59 dB off.
- **(9) A new rate:** still flushes.
- **(10) An ordinary duck** (Level Match turned on by hand) carrying the Width edit in its entry
  snapshot, or given it in its fade-out, re-prepared before its bottom: flushes. `prepare()`'s
  in-flight-duck test alone holds this leg. The same duck alone keeps.
- **(11) The same duck given the Width edit in its fade-in,** after the bottom. The phase is proved
  from the run's per-sample gain over a no-duck twin: the silent bottom (−240 dB) comes before the edit
  block, the gain is still rising at the edit (−9.9 dB at its first sample), and the output is at full
  level from event + 7. `prepareToPlay` comes 0.2 s later, after the duck has finished: it flushes. The
  mid-duck report is the only thing that sees this change. The same duck without the edit keeps.
129 checks, ~1 s native. Against the pre-fix engine (`0fbce03`) 31 fail: exactly the flush claims.
Every premise, liveness, keep, control, (7) and (9) pass on both engines.

**An A/B slot's remembered Level-Match gain carries the validity of the result it was taken from,
through the processor — State test 134 (2026-09-25; ADR-0007, Amendment of 2026-09-25, A/B provenance;
the Devin review of PR #156).** This (`testLevelMatchAbSlotCarriesTheValidityOfItsResult`) is the
processor half of Test 70. It is driven as a host and the editor drive it: `abSwitchTo`, `abCopyToOther`,
undo, gestures, `processBlock`, `prepareToPlay`, `setStateInformation`, and the shared Oversampling
setting. 63 heap processors run in lockstep on one seeded stream.
- **The verdict.** A `prepareToPlay` 4 blocks after the switch back: keep is bit-identical, flush is
  exactly 0 dB.
- **Premises and controls.** Every leg proves its route: the bottom publishes the slot's record, or the
  edit's block differs from, or is bit-identical to, the lane without it. A fresh processor at the
  destination is the reference, and each claim has an event-matched control.

Legs:
- **(A) A slot left measured** is kept, 0.008 dB off.
- **(B) Devin's case.** A slot left 0.1 / 0.3 s after a Drive edit flushes; the pre-fix processor kept
  it 1.61 / 1.54 dB off. Left 1.1 s after it, the pre-fix processor kept it 0.81 dB off; since the revision
  of 2026-09-26 (State test 137) its ~0.83 s of post-change evidence is a measurement: the bottom publishes
  the evidence's mean (0.013 dB off fresh, ≥ 0.5 dB from the value recorded) and `prepareToPlay` keeps it
  (0.016 dB off).
- **(C) Re-establishing currency.** Re-confirmed on a later visit and left measured, the slot keeps.
  Beside a Level-Match-off twin, the not-measured value is still the applied gain from the bottom:
  the value and its validity are restored apart.
- **(D) An edit just before leaving.** Output Gain and Output Balance keep; Width flushes.
- **(E) P1b separate from currency.** A differing slot re-arms, measured or not. Identical slots do
  not re-arm and keep when the record was measured, and flush when it was not. A never-visited slot
  flushes.
- **(F) Quiet resume.** At −70 dBFS, for a negative and a positive match, the kept value is applied
  from the first sample. The stale twins flush.
- **(G) The rate stamp.** 48 → 44.1 flushes; 48 → 44.1 → 48 keeps. A switch the prime takes flushes at a
  new rate and keeps at the same rate. The slot the prime recorded keeps, and after a Copy it flushes.
- **The windows.** Each flushes where the pre-fix processor kept 0.58–2.13 dB off:
  - (a) an edit in the switch's own turn;
  - (b) an ordinary duck carrying a live Width edit when the slot is left (its control, and (b'), the same
    duck finished 6 s earlier, keep);
  - (d) a Copy;
  - (e) the Oversampling setting;
  - (f) an edit in the return fade;
  - (h) an Undo in the switch's turn.
- **(c0) / (c1) A → B → A before the engine adopts B.** The event's own bottom restores A's value.
  B's record is untouched: visited later, B is bit-identical to the lane without the event and kept.
  The pre-fix processor had given B A's value, 1.59 dB off.
- **(S) Session restore.** It forgets every record. A switch pending when it lands is dropped; the
  pre-fix processor restored the previous project's B onto slot A.
- **(w5) Flush-current captures**, and **(F2) a floored restore**, flush; their controls keep.
- **(drift)** Off-grid crossover and Mono Maker frequencies, moved by the round trip, keep.

135 checks, ~2.2 s native. Against `20af101` 29 fail: exactly the flush claims, (c0)/(c1)'s own-value
checks, and the pending switch at a session restore. Every keep, premise, route, probe and control
passes there. Each engine variant of the brief (M1–M15) and seven further ones the verifier added is
rejected (worklog §O7).

**A gain-only Level-Match engage lands on the value the matcher publishes, current or not, through the
processor — State test 135 (2026-09-25; ADR-0007, Note of 2026-09-25, stale engage; the Devin review of
PR #156).** This (`testLevelMatchEngageLandsOnThePublishedTrajectoryThroughTheProcessor`) is the processor
half of Test 71. It is driven as a host and the editor drive it: gestures, `applyAutoGain`, `undo`,
`abCopyToOther`, `abSwitchTo`, `processBlock` and `prepareToPlay`. Heap processors run in lockstep on one
seeded stream.
- **Currency.** A `prepareToPlay` on a lane whose script is the run's up to that point: keep is
  bit-identical, flush is exactly 0 dB. Converged before the edit means P moved ≤ 0.02 dB over the 0.5 s
  before it.
- **The applied gain.** State test 130's least-squares fit against a twin with Level Match off, whose duck
  is opened by an inert Multiband Bands move, or by `requestDuck()` for an Undo.

Legs:
- **(1) The review's case.** Width 1.0 → 2.0 by gesture, then the toggle 0.3 s later.
  - Premises: current and converged before; the gesture reached the engine; NOT current after it, at the
    toggle and right before the bottom; the bottom at event + 2.
  - Claims: the bottom block plays the value it publishes (−5.761 dB against a fresh −7.792); the
    published value is the on-throughout lane's in every block; FLUSHED right after the landing; KEPT 6 s
    later, within 0.010 dB of fresh; a 44.1 kHz `prepareToPlay` flushes.
- **(1')** the toggle one block after the edit; **(2a)** Drive 8 → 12; **(2b)** Mix 1.0 → 0.5.
- **(3) Undo of Apply on a stale result.** Apply, then a Width edit and its Undo (a forced bottom that
  adopts a measurement change), then Undo of Apply 0.3 s later. It is FLUSHED at its bottom, yet lands:
  D_F +0.006 dB, excursion 0.016 dB. O4g's own route keeps KI-031 closed on a non-current result.
- **(4) A/B, Level Match off in both slots.** Slot B is left 0.3 s after its Width edit, so its record is
  not measured. It comes back not current. The toggle on B lands and is FLUSHED after it: the engage
  promotes nothing. (4c) B left measured: KEPT throughout.
- **Controls.** (C) current: lands, no excursion. (D) Output Gain 0 → −6: never stale, lands. (E) Width
  and the toggle in one turn (Case B): phi 0.799 (residual 2.7e-5), FLUSHED after its fade-in.

23 checks, ~1.7 s native. Engine variants rejected (worklog §P6):
- land only when current: 6;
- land only when measured: 6, and 18 more in State test 130;
- a landing that marks the result current: 5;
- no landing: 9;
- a landing blind to `measChangedAtBottom`: 1, (E);
- an ordinary duck's bottom that does not report: 1, (E).

The capped start passes here, because there is no positive leg; Test 71 leg (4) rejects it.

**A measured A/B gain restored at an upgraded duck's bottom survives a same-rate `prepareToPlay` in the
fade-in, through the processor — State test 136 (2026-09-26; ADR-0007, Note of 2026-09-26, the
duckMeasDirty lifecycle; the Devin review of PR #156).** This
(`testAnAbGainRestoredAtAnUpgradedBottomSurvivesAReprepareInTheFadeIn`) is the processor half of Test 72. It
is driven as a host and the editor drive it: gestures, `abCopyToOther`, `abSwitchTo`, `processBlock`,
`prepareToPlay` and `reset()`. One heap processor runs per lane on one seeded stream.
- **The route.** Slot B is a Copy of A, active from the first block and edited to Drive 12 there, and left
  measured at 4 s (−7.5946). On A, Bands 4 → 3 with Multiband on (Devin's case: the band count itself is a
  measurement input); `abSwitchTo (B)` one block later.
- **Premises.** As Test 72's. The switch block is bit-identical to the duck alone; it publishes A's
  −5.2889 and the bottom B's −7.5921.
- **Legs.**
  - (B) before the bottom: flushed, then the restore lands and a later `prepareToPlay` keeps.
  - (C) (A) (D) the fade-in gaps + 1, + 2, + 4, + 6: kept, and kept again 3 blocks later / flushed on the
    pre-fix processor.
  - Multiband off with Width 1 → 2: the applied gain after + 2, audible (−7.5863 against the kept −7.5894 /
    −6.0093) and at a −70 dBFS resume (−7.5894 / −0.098).
  - After the fade-in: kept. At 44.1 kHz: flushed.
  - (E) the duck alone flushes, then keeps 6 s later.
  - Controls: the switch alone, and the band count alone with the switch.
  - (F) a not-measured record flushes.
  - (H1) `reset()` in the fade-in, then `prepareToPlay`: kept / flushed.
  - (H2) a switch away in the fade-in, then back: kept / flushed.

18 checks, ~1.5 s native. Against the pre-fix processor 8 fail: the four fade-in legs, the two applied
gains, (H1) and (H2). Strategy B fails 6; the flag retired where the fade-in ends fails the same 8.

**An A/B slot left before its Level-Match result is measured carries the measure's post-change evidence,
through the processor — State test 137 (2026-09-26; ADR-0007, A/B provenance, revision of 2026-09-26;
worklog §R).** This (`testAnAbSlotCarriesItsPostChangeEvidence`) is the processor half of Test 73, on
State test 134's spine (slot B a Copy of A at Drive 8, active from the first block, edited to Drive 12 or 2
at 3 s, its result measured by then — asserted: `prepareToPlay` the block before the edit keeps it and 1.5 s in
flushes it, B being stale from the block-0 switch until the measure confirms it; 2 s on A per visit; `prepareToPlay` 4 blocks after a return). One heap processor per lane, seed
137; driven by gestures, `abCopyToOther`, `abSwitchTo`, `processBlock`, `prepareToPlay` and `reset()`.
- **(A) One visit.** Every premise asserted (a `prepareToPlay` at the leave flushes for 0.3–2.1 s and keeps at
  6 s; A plays ≥ 1 dB from a fresh B). 0.3 / 0.6 s: flushed. 1.1 / 2.1 s: the bottom publishes the
  evidence's mean and it is kept — Drive 8 → 12 0.011 / 0.008 dB off fresh (the value recorded 0.80 / 0.29
  off); 8 → 2 0.032 / 0.008 (1.75 / 0.64). 6 s: kept.
- **(B) Repeated visits**, a verdict lane per return: 0.3 s visits flush at returns 1–3 and keep from the 4th;
  0.6 s visits flush at the 1st and keep from the 2nd (0.003–0.085 dB off fresh). The control — each
  return's Drive moved 0.01 dB in its own turn, alternately — flushes there.
- **(C) A cycle:** left at 0.6 s, back (flushed), 0.5 s more, left, back — kept 0.028 dB off; its control
  flushes.
- **(D) Copy.** B left 1.1 s after its edit (~0.83 s of evidence). A Copy that moves B's measurement inputs
  (A at Drive 8 onto B's Drive-12 record): flushed. A
  edited to Drive 12 first, then copied: B's evidence mean, kept 0.005 dB off.
- **(E) Without a forced bottom.** `reset()` in the return's fade-out, and the return primed by
  `prepareToPlay` in the same turn: the 1.1 s record kept on both, flushed when primed at 44.1 kHz; the
  0.3 s record flushed on all three.
- **(F) The applied gain.** The kept mean is applied from the first block of a −70 dBFS resume; without a
  `prepareToPlay`, the return's first full-level block applies it too (not the value recorded, 0.8 dB
  away).
- **(G) A change in flight.** B left inside an ordinary duck (Bands 4 → 3, Multiband off) carrying Width
  1 → 2: flushed; the band count alone: kept.

54 checks, ~1 s native. Against the engine before the revision (`3a779f5`) 23 fail — (A) 1.1 / 2.1 s on both
routes, all twelve of (B) (no return is ever kept), (C), (D2), (E1), (E2) at the same rate, (F) twice and (G)'s
control — and every premise, flush and control passes there.

**A NaN Velvet Density from the host is no change to what Level Match measures, through the processor — State
test 138 (2026-09-26; ADR-0007, Note of 2026-09-26, the non-finite Velvet Density; worklog §S).** This
(`testANaNVelvetDensityFromTheHostIsNoChangeToTheMeasure`) is the processor half of Test 74 and the Devin
reproduction. One heap processor per lane on State test 137's stream (seed 137), 48 kHz / 256; Advanced Mode,
Velvet, Amount 80 %, Width 100 %, Multiband off, Drive 8, Output Gain −3, Level Match on, Density 0.3 before the
first prepare. Each block runs the message thread's commands, a `prepareToPlay` if one is due, then the HOST's
write of the Density (NaN in the lane; in its twin, the density the Velvet holds), then `processBlock`. A switch
writes the slot's stored Density, and for a stored NaN that is the default (measured 0.5, a restore's repair),
which the host's NaN then replaces, so the engine reads NaN on every block, as under a NaN automation lane. The
verdict is `prepareToPlay` 4 blocks after a return; each lane is compared with its twin bit for bit.
- **(A) The Devin case:** Copy A → B and switch at block 0, B left 3.5 s in, 2 s on A, back, `prepareToPlay` —
  KEPT (−8.3285), twin-identical. Premises: the raw Density is NaN before the leave, in the visit, after the
  return and at the prepare; the slots B, A, B; both slots store the NaN — applying either (B at the return, A
  again after the verdict) writes the parameter's default, a restore's repair, where the twin's slots bring back
  0.3 (read there rather than from `getStateInformation`, which with a NaN parameter reaches undefined behaviour
  in JUCE: worklog §S10); with Level Match off the output is bit-identical to the twin's through the switches and
  the prepare; B is measured when left (on the twin: a `prepareToPlay` at the leave block keeps, one 1.5 s in
  flushes).
- **(A2) A quiet return:** the published value jumps from A's −8.1148 to −8.3287, 0.0005 dB from B's record
  (identical slots keep their analysis), where without the return A's reads −8.1200 — the restore happened; kept.
- **(B)** B at Drive 12, A at 8, a quiet return: B's record back bit for bit (−10.5744), kept.
- **(C)** No A/B, `prepareToPlay` 3.5 s in, primed with the host's NaN: kept.
- **(D)** The host's NaN changes payload (0x7fc00123) or sign at the return, reaching the raw value: kept.
- **(E) Control:** the host writes 0.7 for 0.5 s of the visit, then NaN — flushed, as the twin is.
- **(F) S5:** B's Drive 8 → 12 at 3.5 s, left 1.1 s later: the evidence's mean (−10.5601) 1.0 dB from the
  record, kept.
- **(G) Control, the rule is the Density's alone:** a host NaN into Multiband Split 1 (2 bands) is held live but
  muted by a prepare (the output is silent after) — it reads as a change: flushed. Its sibling, a finite Split 1
  move at the same block (180 → 190 Hz), is kept by the same `prepareToPlay`: the flush is the NaN's.
- **(H) The target, not the glide:** A is turned to Haas in the visit, where the Velvet does not run; the host
  writes 0.7 for 0.5 s, then NaN; a quiet return brings B's record back bit for bit but not current — flushed,
  as the twin is, for B's NaN now plays 0.7. The same visit without the write is kept.

15 checks, ~0.6 s native. Against `b82a294` 10 fail. The KEEPs of (A), (A2), (B), (C), both (D), (F) and (H)'s
control flush there ((A) −8.3086 → 0 where the twin keeps −8.3285). (E) and (H) flush there too, but their NaN
lanes leave their twins at the first switch's bottom. The three premises, (G), its sibling and every control's
flush pass there.

**An A/B switch whose forced bottom would have fallen inside the destination's writes adopts the complete
destination — State test 139 (2026-09-27, rewritten as the regression the same day; ADR-0057, Accepted;
`KNOWN_ISSUES.md` KI-032, fixed in 0.9.9; worklog §T, §U, §V).** Until ADR-0057 was implemented this test
(then `testAForcedBottomInsideTheSlotWritesAdoptsThePartlyWrittenSlot`) CHARACTERIZED the Devin finding "A/B
switches can adopt incomplete slot state": it pinned that the bottom adopted the partly written slot. It now holds
the fix (`testAForcedBottomInsideTheSlotWritesAdoptsTheCompleteDestination`).
- **The method.** Deterministic, the production path. The audio thread's progress runs ON the message thread at an
  exact point of the switch's write sequence: the processor's seam `beforeSoundReplacementWrites` (position 0:
  after the request and the leaving capture, before the first write) or an APVTS listener right after the k-th
  parameter the switch changes. Three blocks run there — the request taken, the fade-out, the bottom: where the
  pre-fix engine adopted.
- **The twins.** Each race is compared, bit for bit, with a COMPLETE-AT-COMPLETION TWIN — the same history, the
  same blocks run BEFORE switching, then a complete switch — which is what the handshake promises: nothing adopted
  while the swap is written, and then the swap exactly as an atomic switch made at its completion. A PARTIAL TWIN
  (the destination slot holding only the k written parameters) shows what a partial adoption would have played, so
  every comparison is shown able to fail. The partial twin reads the edited parameters' raw values exactly as the
  race does (the arm64 FMA lesson of the first version: a parameter JUCE never wrote holds its default's unsnapped
  round trip, and (E) writes A's Chorus Rate and Depth in every rig).
- **The rigs.** One heap processor per rig, 48 kHz / 256, seed 139. A: Haas, Amount 80 %, Drive 8, Width 100 %,
  Mix 100 %, Output Gain −3. B, a Copy edited on B: Drive 12, Width 180 %, Mix 70 %, Output Balance +0.2, Haas
  Delay 20 ms, Input Balance +0.3, Mono Maker on at 200 Hz — eight writes.

The legs:
- **(A) Field by field,** Level Match off, at write positions 0, 1, 4, 7 and 8 of 8: the three blocks inside the
  writes and the 24 after them are bit-identical to the complete-at-completion twin; below 8 the partial twin plays
  something else.
- **(B) Level Match** on, positions 0, 4 and 8: B's record is restored MEASURED — judged against the complete
  destination — and a same-rate `prepareToPlay` 4 blocks after the landing KEEPS it, bit-identical to the twin
  (−8.7672; the pre-fix engine flushed it to 0 dB at positions 0 and 4). A complete return to A keeps A's record
  (−5.8077): the leaving capture is A's complete state.
- **(C) Settling.** After position 4 the parameters read B's everywhere and the output is the twin's, bit for bit,
  for two seconds.
- **(D) A host reset, and a same-rate `prepareToPlay`,** one block after the request at position 4: bit-identical to
  the twin making the same call before its switch — neither completes nor primes the partly written slot.
- **(E) The algorithm first.** Haas → Chorus (2 Hz, 80 %), six blocks inside the writes at position 1 (Algorithm
  written, Rate and Depth not): bit-identical to the twin, never Chorus at A's rate and depth.
- **(F1) The real race.** An audio thread — paced to real time, then free-running — against 6 + 20 switches from
  the message thread: after EVERY block the adopted state is A's or B's complete state; the output is finite; every
  switch lands. The audio thread runs until the switches are done (a 60 s wall-clock cap bounds a hang): the first
  version stopped at a block count, which CI's arm64 macOS runner reached while the message thread was still
  switching, leaving the last swap — correctly — unstarted.
- **(F2) The ordering, for the `tsan` lane.** A plain `int` the message thread writes after a swap's writes and
  before its completion, read by the audio thread once its own take has seen that completion (200 swaps). The
  release / acquire pair is the only edge between the two threads there, so ThreadSanitizer reports a data race on
  it if either side is relaxed (the relaxed-orders control, worklog §V); with the pair every read sees the value
  written.

~1.5 s native. Every check passes on the final code and with FMA contraction. The pre-fix behaviour — the handshake
disabled, every request sequence 0 (worklog §V, control N9) — fails 12 checks: all five (A) positions, (B)'s three landings, (C), both (D) and (E) — (F1)'s threaded race is timing-dependent and did not catch it in that run; publishing the completion before the
writes (N1) fails 13 of them: all five (A) positions, (B)'s three landings, (C), both (D), (E) and (F1).

**Every interleaving of a bulk swap's writes with the audio thread adopts only complete states, on every path that
raises one — State test 140 (2026-09-27; ADR-0057, Accepted; KI-032; worklog §V).**
(`testEveryInterleavingOfABulkSwapAdoptsOnlyCompleteStates`) makes worklog §U4's scratch enumeration permanent,
through the production processor: blocks, host resets, re-prepares and snapshot reads run from INSIDE the message
thread's bulk writes, at the APVTS notification after each raw-value store, so every placement is enumerated
exactly. After EVERY block, host reset and re-prepare the adopted snapshot must be one of the command's complete
states, bit for bit; each command must end on its destination with nothing pending; a measured record must land
measured; each output twin must be bit-identical. Five combinations of 2 / 2 / 3 / 4 / 8 written fields.
- **S1** A/B at every write position × 1, 2, 3 or 8 blocks (96; Level Match ON); **S1t** the same at 1 and 3 blocks
  against a complete-at-completion twin (48 twins). **S2** slow writes (10). **S3** repeated alternation, 8
  switches each with blocks inside (120).
- **S4 / S5** undo and redo of one multi-field step at every write position × 1, 2, 3 or 8 blocks (96 each).
- **S6** two factory presets, a block or three after every write (84); **S6f** a user preset FILE through
  `loadFile` (52).
- **S7 / S8** a host reset / a re-prepare at every write position after 0, 1 or 3 blocks (72 each).
- **S9a–d** a snapshot read inside the writes and handed in after the completion — to `setParameters` and a block,
  the same and a host reset, a prime and its activation, the same and a host reset (42 each); **S9e** `prepareFrom`
  whose first read runs the whole switch, with and without a host reset (28).
- **S13** a snapshot read inside the writes after the engine's previous take (19); **S13b** `setParametersFrom`
  whose read runs the whole switch (19).
- **S10** a completion and the next request in one word (42). **S11** supersession during a completed switch's
  fade (288; Level Match ON). **S12** Copy between switches and around one (48).

1,358 cases on x86-64 Linux, 0 with a failure (1,352 on arm64 macOS, where the two factory presets' loads change 80 / 50 parameters instead of 84 / 52; the floor is 1,300 and each scenario asserts it ran); ~4 s native. The negative controls (worklog §V): the
completion before the writes — 1,066 cases; no sequence — S3 70, S10 42, S11 34 (123 landings not measured); the
read before the first take — S9e 12; no second take — S9e 28, S13b 15; trust after an awaited first take — 1,075;
the one-take path ignoring an awaited swap — S9b–d 84; the activation re-using the prime's snapshot — S9e 14; the
pre-fix behaviour (N9) — 1,120 of the 1,358 cases, including 361 landings not measured (S1, S11).

**The opt-in probes** (not part of the suite): `AnamorphStateTests --bulk-swap-probe [trials] [stall-us]` re-runs
worklog §U1's threaded measurement — six combinations × 1×, 4×, 16×, 64×, 112×, 256× real time and free-running, an
audio thread against `abSwitchTo` — and fails a trial if any block holds neither slot, the switch does not land on
B measured, or a same-rate `prepareToPlay` afterwards does not keep B's level; its audio thread runs until the
switch has returned and 48 blocks more. With a stall, it runs at 1× only, with one message-thread stall after the
first write. `--bulk-swap-stress [trials] [stall-us]` free-runs an audio thread (1×–256×, unpaced) against A/B,
repeated, superseding, undo, redo, preset, Copy, host-reset and re-prepare commands, each optionally stalled at a
random write, and checks every block, reset and re-prepare. Results on the final code are in ADR-0057, *Evidence*.

**Every bulk swap's request is completed on its refusal and exception paths — State test 141 (2026-09-27; ADR-0057,
precondition 4; the pre-merge audit, worklog §W).** The engine adopts nothing while a completion is awaited, so a
request that is never completed would freeze the adopted sound for good — every later swap joins the open one and
never completes either. The ordinary paths complete explicitly and are State tests 139 and 140's; this test pins the
others, on an A/B pair that differs in a continuous and a discrete field:
- **(R)** six refused preset loads — through the menu's `load (idx)`, a row whose file is gone, a foreign root and an
  unparsable file, and through the chooser's `loadFile` the same three — each refused, raising no request, leaving
  nothing pending and the engine on A; then the next A/B switch lands on B whole;
- **(E1)** an exception thrown at the processor's `insideSoundReplacement` seam, part-way through an A/B switch's
  writes: `BulkApply`'s destructor publishes the completion, nothing stays pending, the engine holds what the
  parameters hold, and the next switch lands on B whole;
- **(E2)** the same inside a factory preset's writes, through `SoundAppliedGuard`'s destructor.

What a half-applied command leaves in the parameters is that command's failure, not this test's subject; the engine
must only never freeze on it. 20 checks. Its negative controls (worklog §W), each failing State test 141 and nothing
else in the suite: `~BulkApply` without its completion — 4 checks, (E1) and then (E2) (the open swap swallows every
later one); `~SoundAppliedGuard` without its `fire()` — 2, (E2); the request raised before `loadAdopted`'s refusals —
11, every refusal and then everything after it. No committed test failed any of the three before this one.

**Changing the parameter surface intentionally** (`PARAMETER_REGISTRY.md` updated, plus an ADR where
`PARAMETER_COMPATIBILITY_POLICY.md` requires one — a display-name change needs none, rule 2): re-freeze the snapshot with
`AnamorphStateTests --write-snapshot` and let the snapshot diff be reviewed in the PR. An
**unintentional** change fails the suite on all three CI platforms — that is the point.
The registry comparison is numerically tolerant (1e-4 relative) only for the numeric fields —
the five range-mapping probes, the default, and the interval (libm ULP differences across
platforms); IDs, names, ordering, flags, counts and step texts compare exactly.

### Adding a test

Bug fixes ship a regression test that **fails on the old code and passes on the fix** (the
project's established practice; `docs/policies/TESTING_POLICY.md`). Use the existing
`check(cond, "description")` harness and add the call in `main` (DSP behaviour →
`tests/dsp_tests.cpp`; state/serialization/preset behaviour → `tests/state_tests.cpp`).

## Opt-in targets (not built by default, not shipped)

Three targets exist behind OFF-by-default options or outside CMake entirely. None of them enters a
release build; each answers a question the two self-test suites structurally cannot.

| Target | How to build | What it answers |
|---|---|---|
| `AnamorphBench` | `-DANAMORPH_BUILD_BENCH=ON`, Release | The `PERFORMANCE_BUDGET` §"required benchmark procedure" matrix — ns/sample and worst single block across sample rate, block size, algorithm, oversampling and multiband. |
| `AnamorphFuzzState` | `-DANAMORPH_BUILD_FUZZ=ON` with Clang + `-fsanitize=address,undefined` | `setStateInformation` against inputs nobody wrote by hand. |
| `AnamorphDspDump` | `-DANAMORPH_BUILD_DSPDUMP=ON`, Release | Whether a dependency bump changed engine output at all — §Proving a dependency bump is bit-identical. |
| `tests/realtime_effects.cpp` | no target — `clang++ -fsyntax-only -Werror=unknown-warning-option -Werror=function-effects`, then the same command again with `-DANAMORPH_EFFECTS_CANARY`, which must FAIL | Whether the JUCE-free leaf DSP is provably effect-clean at **compile** time, on branches no test executes — and, through the second compile, whether the diagnostic proving it is still active at all. |

```bash
# Benchmark. It REFUSES to run (exit 2) if it cannot identify the CPU and
# ANAMORPH_BENCH_CPU is unset -- PERFORMANCE_BUDGET constraint C2: a number
# without its machine and method is not a measurement.
cmake -B build-bench -G Ninja -DCMAKE_BUILD_TYPE=Release -DANAMORPH_BUILD_BENCH=ON
cmake --build build-bench --target AnamorphBench
ANAMORPH_BENCH_SECONDS=10 ANAMORPH_BENCH_REPS=5 \
  ./build-bench/AnamorphBench_artefacts/Release/AnamorphBench

# State fuzzing. A REJECTED blob is a pass; the oracle is the sanitizer.
cmake -B build-fuzz -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo \
  -DCMAKE_C_COMPILER=clang-22 -DCMAKE_CXX_COMPILER=clang++-22 \
  -DCMAKE_C_FLAGS="-fsanitize=address,undefined -fno-omit-frame-pointer" \
  -DCMAKE_CXX_FLAGS="-fsanitize=address,undefined -fno-omit-frame-pointer" \
  -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=address,undefined" \
  -DANAMORPH_BUILD_FUZZ=ON -DANAMORPH_BUILD_TESTS=OFF -DANAMORPH_BUILD_STANDALONE=OFF
cmake --build build-fuzz --target AnamorphFuzzState
# Note: libFuzzer SAVES new coverage-increasing inputs into the corpus
# directory it is given. They are .gitignore'd (only the `*.bin` seeds
# are tracked), so a local run cannot add them to a commit by accident.
# The note sits ABOVE the command, not between its continuation and its
# arguments: a `\` followed by a comment line splices the two into
# `ASAN_OPTIONS=... # ...`, which sets nothing for anything, and the fuzzer
# then runs on the next line with leak detection ON -- see below.
ASAN_OPTIONS=detect_leaks=0 \
  ./build-fuzz/AnamorphFuzzState tests/fuzz-corpus -max_total_time=90
```

`detect_leaks=0` on the fuzz run is required, not optional: the harness leaks JUCE's
`ScopedJuceInitialiser_GUI` on purpose, because letting `shutdownJuce_GUI()` run under libFuzzer's
`exit()` double-frees in `DeletedAtShutdown::deleteAll()` during `__run_exit_handlers`. Leak coverage
for the same code is the `sanitizers` job's, which runs with `detect_leaks=1`.

State test 116 leg F2 feeds the three unchanged legacy binaries through
`setStateInformation`. In addition to framing and parameter movement, it checks
each layout, the live and re-saved width, the oversampling combo ID and both
directions of a slot switch on fresh and preloaded processors. The bare 0.2
seed restores drive 6 and width 1.5 with default Settings. The pre-0.6.4
slot keys restore B at 1.2, A at 1.8 and combo 2. The pre-0.8.4 seed uses
modern slot keys but legacy view settings, with A at 0.8, B at 1.5 named
`Slot B Preset` and combo 3. Tests 4-6 exercise the XML fixtures independently.

The separate wrapped Settings/A/B test restores the actual
corpus bytes, switches to B, and alternates twice with a copy omitting the
Settings child and B sound payload. The outer width still applies on each
load. The hidden oversampling value, B width and B preset identity witness
the additional paths the new seed gives the fuzzer.

**CI now builds all four and gates on three of them.** The fuzz run and the compile-only effects
check are hard gates on their output. `AnamorphDspDump` joined them on 2026-08-21 and is the third:
`linux-lto-tests` runs it with `--self-check`, which asserts every scenario is repeatable and that
they are distinct from each other, and exits 3 if not — so the gate is on the instrument's ability to
discriminate. That job checks no stored baseline. The Windows A/B job compares builds
and retains raw dumps and JSON reports. The advisory macOS job compares the two
slices and reports differences. The dependency comparison remains a separate step
at bump time (§Proving a dependency bump is bit-identical). Until that date no
job built this target at all, which made it the one committed harness with no protection against the
rot its neighbour's CI step exists to prevent. The benchmark is built and smoke-run but its
*numbers* are not gated — measured run-to-run spread on an idle machine is 7.2% (median ns/sample)
and 65.4% (worst block), so a threshold would be noise rather than signal; what the build catches is
a harness that has silently stopped compiling against the engine it measures. The fuzz run and the
compile-only effects check are hard gates.

## Proving a dependency bump is bit-identical

`DEPENDENCY_POLICY.md` rule 2 makes bit-identical engine output the gate a JUCE bump must pass.
`tests/dsp_dump.cpp` is the instrument, and it is **committed** — the two bumps that passed this rule
before it existed each used a scratchpad tool that was then discarded, so the gate was permanent and
the instrument was rebuilt from scratch every time.

The tool prints one deterministic line per scenario: an FNV-1a hash over **every output byte** plus
the engine's reported latency, across 32 scenarios (4 algorithms × 4 oversampling factors × M/S
off/on) at 48 kHz / 512 samples, 120 blocks of fixed-seed noise then 120 of digital silence — the
silence phase is what catches denormal and tail differences the noise phase hides.

```bash
# Build the SAME source against two JUCE checkouts, otherwise identical flags.
for JUCE in /path/to/JUCE-old /path/to/JUCE-new; do
  out="dump-$(basename "$JUCE")"
  cmake -B "build-$out" -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DANAMORPH_BUILD_DSPDUMP=ON -DANAMORPH_BUILD_TESTS=OFF \
        -DANAMORPH_BUILD_STANDALONE=OFF -DANAMORPH_JUCE_PATH="$JUCE"
  cmake --build "build-$out" --target AnamorphDspDump
  "./build-$out/AnamorphDspDump_artefacts/Release/AnamorphDspDump" > "$out.txt"
done
diff dump-JUCE-old.txt dump-JUCE-new.txt && echo "bit-identical"
```

An empty diff is the proof. Any differing line names the exact scenario to investigate, and the
latency column moving is its own finding — a reported-latency change is an AI-agent hard stop.
Scenario names are `<algorithm>-<factor>-<lr|ms>`. The fourth algorithm's name is `dimensional` from
0.9.9, when the algorithm was renamed, so a dump from an older tree differs from a newer one in those
eight names alone; compare such a pair on the hash and latency columns.

**Runs on record.** 9.0.1 → 9.0.2 (ADR-0054) and 9.0.2 → 9.0.3 (ADR-0060, 2026-09-29, one frozen
source tree at `756a5c2` against both checkouts): 32 of 32 identical, latency column included, and
`--self-check` green on both sides. The 9.0.3 run was taken twice because the bump also adds two
`JUCE_*` flags — once with `JUCE_USE_OPUS` / `JUCE_USE_WEBP` at JUCE's defaults and once pinned to 0
as shipped — and all four tables match the 9.0.2 one. A bump that adds or changes a `JUCE_*` flag
runs the harness under the shipped flag set, not only the default one.

**The tool checks itself before it reports.** In both steady modes, each of the 32
scenarios runs twice with a fresh engine and stimulus. Its audio hash and reported
latency must match exactly within that binary. All 32 audio hashes must also be
distinct. Synthetic records exercise the same checker with a valid matrix, a
changed hash on a middle repeat, changed latency on the last repeat and a collision.

In both suites the tool retains the verified records for output. It prints the
success line only after all applicable checks, including the silent transition
checks in steady mode. A failed check exits **3** without that line or a table.
`--self-check` skips the table. The separate Windows steady A/B comparison
still treats a latency difference **between builds** as a metadata warning.

The distinctness check has caught a real defect. The first run of the original scratchpad tool left
`algoAmount` at its `0` default, which is identity for the wet path, so the algorithms hashed the
same as one another and the tool reported 32 matching hashes while never reaching the code under
test. It was caught by a human noticing two rows that should differ did not. Setting `algoAmount`
back to `0` in the committed harness today reproduces it exactly — 16 colliding scenario pairs,
named, exit 3. **Fix the scenario set; never relax the check.**

Two build choices are deliberate. It does **not** link `juce_recommended_lto_flags`, unlike
`AnamorphBench` beside it: the bench must measure the shipped binary so it carries the shipped
flags, while this tool must isolate one variable and LTO is a second one — link-time inlining can
differ between two runs for reasons unrelated to the dependency under test. There are
no committed golden hashes, because that would be the golden-master DSP baseline this repository
deliberately rejects. The question is never "does this match a stored value" but "does build A match
build B", and only a diff between two runs answers it.

## Validating Windows A/B DSP dump records

### Additive NR-011 transition suite

`AnamorphDspDump --transitions` emits five separate four-field records:
scenario, audio hash, final engine latency, and a 16-hex hash of the before/after
engine-latency observations for every 128-sample block. The five fixed-seed,
48 kHz scenarios each run 256 blocks: bypass/Mix cycles with selected-but-skipped
OS, algorithm/factor cycles, crossover glides, solo/topology/enable cycles, and
reset/transport/silence/zero-length-idle/restart cycles. This is engine-level
coverage, not measurement of the host's asynchronous latency callbacks.

Every invocation, including the unchanged legacy/default `--self-check` path,
checks transition repeatability, finite output, phase-end latency adoption,
distinctness and comparison against an inert-action projection. Seeded one-bit
sample and one-observation latency controls must change their respective evidence
only. Silent success in legacy mode preserves its original stdout/32-row schema.

The inert projection proves aggregate scenario activity. Separately, 57 omission
replays suppress one phase/parameter field, crossover ramp, reset or transport
edge while leaving other actions/input live. Fifty-four require an audio change;
three masked writes (dry Bypass, bypassed Mix, disabled Solo) require an observed
adopted-parameter change and make no audibility claim. Same-value holds and fixed
input epochs are outside that action count. Edge-only transport calls and a final
stop at block 240 expose each resume's later effect; only the reset/idle fixture's
new audio hash changes. The adoption trace is internal and never contaminates
sample/latency evidence or exported schemas. Five compiled single-action mutants
pass the aggregate-only oracle but fail their isolated controls; details and exact
scope are in the NR-011 worklog. All entry points still run these controls.

```bash
AnamorphDspDump --transitions > transitions-a.txt
AnamorphDspDump --transitions > transitions-b.txt
python3 scripts/check-dsp-dump.py --self-test
python3 scripts/check-dsp-dump.py ab --suite transitions --left transitions-a.txt \
  --right transitions-b.txt --report transitions-ab.json
```

The suite must be selected explicitly; neither parser auto-detection nor missing/
mixed/duplicate records are admitted. Transition A/B audio differences fail as
NUMERICAL, engine latency/final-trace differences as TRANSITION_LATENCY, malformed
evidence as INFRASTRUCTURE. Optional C remains nonblocking. The original default
32-scenario parser/JSON schema and ADR-0032 warning-only latency behavior below
are unchanged. No cross-platform golden hashes or new Class-B tolerance is imposed.
Same-machine/configuration comparisons isolate one build variable; intentional
approved DSP numerical changes still need their existing Class-B evaluation.

The Windows job compares both suites from its existing A/B/C executables and
retains separate raw/JSON evidence. Existing GCC/macOS dump self-check callers
also exercise the new silent controls. Local Clang evidence, negative-control
method and remaining scope are in
[NR011_DSP_TRANSITION_COVERAGE.md](../../worklogs/NR011_DSP_TRANSITION_COVERAGE.md).

### MSVC dump target evidence

Run `python -BO scripts/check-msvc-dump-flags.py --self-test` for portable
Release tracking records, contradictory per-source options, unrelated project
markers, stale cache, wrong link and machine controls. The Windows process
fixture uses synthetic target records with its own compiled executable. It
also checks rejection of an incorrect option and changed executable bytes.
The hosted comparison uses actual fresh MSVC records and Release executables.

### Windows comparison process controls

On Windows run `python tests/windows_dump_execution_tests.py`. It exercises
the workflow body and public parser with disposable dump producers. It checks
omitted launches, stale output, invalid or inconsistent receipts, numerical
and latency results, optional C failure and restored success. Inert variants
corrupt a successful receipt or conceal a genuine raw hash difference in
either suite. The verifier checks the raw records and completed process exit
before publishing a verdict. The normal job separately builds and executes
the real targets. The routing regression also exercises the citation check's
first topic-branch merge base, incremental base and missing-ref fallback
with disposable Git history. Default-branch and tag fallbacks are covered.

The process fixture checks the order of the self-check and dump launches
for A, B and C. For both suites it supplies valid later records but
withholds or corrupts the separate self-check result. Empty, failed,
duplicate, contradictory, wrong-suite, wrong-count, truncated and
unterminated output must stop that measurement. The controls also cover
stale success, launch failure, exit 3 and stderr diagnostics. PowerShell
7.4 or newer preserves native stdout bytes for the exact LF or CRLF
check. Optional headers in the standalone parser remain independent.

### Legacy 32-scenario contract

The `windows-avx2-ab` gate uses `scripts/check-dsp-dump.py`, with Python's standard
library. Run its inert production-entry regression suite with assertions
enabled. Optimized Python is refused for the self-test before fixtures run.
The ordinary comparison entry points still support optimized Python.

```bash
python3 scripts/check-dsp-dump.py --self-test
python3 scripts/check-dsp-dump.py ab --left d-a.txt --right d-b.txt --report dsp-dump-ab.json
python3 scripts/check-dsp-dump.py c --left d-b.txt --right d-c.txt --report dsp-dump-c.json
```

Windows CI uses `python`; optional `--summary <path>` appends the same diagnostics
to its step summary. The existing instrument/builds, self-check execution, MSVC
14.30+ boundary and A/B flag liveness checks remain in the Windows workflow.

**Accepted records.** Exactly one `<scenario> <hash> <latency>` per current key:
the Cartesian product of `haas`, `velvet`, `chorus`, `dimensional`; `os1`, `os2`,
`os4`, `os8`; and `lr`, `ms`, joined with hyphens. Identity is case-sensitive.
The hash has exactly 16 hexadecimal digits (either case, normalized to lower
case). Latency is ASCII decimal digits in `0..2147483647`, matching the harness's
nonnegative C++ `int`; leading zeros are allowed. Whitespace between fields and
at line edges is ignored; LF, CRLF, CR and an initial UTF-8 BOM are supported.
Row order is irrelevant: both fields are compared by identity.

Blank lines and the current optional success/header forms are deliberately
recognized, with whitespace normalization: `dsp-dump self-check passed: 32
scenarios, all repeatable and all distinct.`, the `# AnamorphDspDump -- <rate> Hz,
<block>-sample blocks, <noise> noise + <silence> silence blocks` header (decimal
integers), and `# scenario fnv1a-64 latency`. Other output is refused, including
failed/changed self-check messages and arbitrary comments. These status lines
do not replace the executable's existing self-check gate.

**Refused records.** Missing/extra/unknown identities (including 32 wrong keys),
any duplicate before insertion, missing/extra fields, malformed hashes, missing,
signed, fractional, nondecimal, negative or overflowing latency, empty/truncated
input and unsupported/record-like malformed lines. Identical duplicates are as
ambiguous as conflicting ones. Invalid A or B yields **INFRASTRUCTURE** (helper
exit 2; the workflow blocks) with scenario/line/reason and no hash verdict.
A valid hash mismatch yields **NUMERICAL** (exit 1), naming each scenario and
both hashes. Valid matching hashes yield **IDENTICAL** (exit 0), explicitly
limited to hashes: ADR-0032 does not assert equality of every dump field.

**Separate latency metadata.** Every validated record retains latency and the
source line. The latency comparison reports `EQUAL` or `DIFFERENT` with both
values per differing scenario; differences emit `METADATA` warnings without
altering ADR-0032's hash disposition. This is not a change to reported product
latency. The general dependency-bump procedure above still treats a latency
change as its own finding requiring review; this Windows flag comparison does
not implement that entire procedure or close RH-F4.

**Result schema (version 1).** `mode` is `ab` or `c`; `classification` and
`exit_code` record the disposition above. `inputs` is keyed by A/B or B/C, each
with `path`, raw-byte `sha256`, `valid`, `record_count` and `records` keyed by
scenario (`hash`, integer `latency`, input `line`). Invalid input has null
`record_count`/`records`; unreadable input also has null digest. `hashes` and
`latency` independently contain `status`, `compared_scenarios` and `differences`
(scenario plus A/B or B/C values). Invalid input makes both `NOT_COMPARED` with
null comparison counts and empty differences. `errors` and `warnings` retain
the labelled reasons. Raw files are never rewritten.

**Evidence path safety.** Before comparison or either evidence write, the CLI
checks both `--report` and `--summary` against both input paths by resolved path
and existing file identity. Direct, relative, parent-directory, symlink and hard-link
aliases of a raw dump are refused. If either output aliases an input, neither
output is written or retried: diagnostics go only to stdout, with INFRASTRUCTURE
exit 2 for A/B and a warning with exit 0 for C, without a comparison verdict.
The report and summary must also resolve to separate destinations. A shared
path or shared existing file identity preserves both outputs' previous bytes
or absence, with the same A/B and C exit conventions. The self-test covers
direct and relative aliases, parent traversal, hard links and available
symlinks for both suites. Independent output files remain supported.
When both original lookups fail with missing files, the checker verifies
that both resolved paths are also absent before exclusively reserving an
empty output. Only a name that becomes visible during the reservation
indicates an alias. The self-test covers a missing directory before `..`
that resolves to an existing dump. If the original lookup fails, the JSON
retains that input error. The checker verifies the reservation's identity
and size before removal.

A dump path below a regular file cannot name that file. The self-test
checks both a file already on disk and a temporary report or summary
reservation above a missing dump. The JSON and summary must preserve the
labelled read error after cleanup, including the original missing-file
error when only the reservation blocked traversal. This exception applies
only to dump lookups, never to evidence destinations or permission errors.

Some filesystems give one existing file different IDs per spelling.
For existing paths differing only by case, the checker also requires
distinct directory entries at a differing component. The self-test checks
that case variants stay absent or untouched on a case-insensitive
filesystem and produce separate JSON and text on a case-sensitive one.
It covers filename and parent case, dangling links, distinct parents and
extended paths on supported Windows drives. Where distinct resolved
spellings alias, omitting the fresh-name check must expose the corrupted
report.

If a raw dump denies a file status lookup, a fresh output in a provably
different directory can still record the read failure. Each requested
output must pass this check. An existing output could be a hard link,
so an unknown input identity blocks that write. A shared or unverified
parent also blocks the write. The self-test models denied status and
read operations separately and checks the labelled JSON and summary,
the null digest and the refusal of ambiguous writes in both modes.

**C is optional.** Mode `c` returns 0 for valid differences and input/evidence
failures. Valid data has classification `INFORMATIONAL`; invalid/missing data
has `INFORMATIONAL_UNAVAILABLE`, warnings and no numeric comparison count.
No C numerical count is derived from partial/invalid data. C build/run failure
and an unexpected checker failure also warn in the workflow, whose final exit
remains 0 after a completed A/B gate. Report/summary write failure is infrastructure
for A/B and warning-only for C. The always-attempted evidence artifact retains
raw dumps and JSON, including on failure, plus source/run/toolset/flag context.

**Regression and liveness coverage.** `--self-test` executes the same public CLI
on the independent inert `scripts/fixtures/dsp-dump/valid.txt` matrix and edits
of it: identical/reordered/header/whitespace forms, a real hash difference,
missing/extra/same-count wrong keys, identical/conflicting duplicates and the
changed-hash-then-baseline-duplicate false pass, every invalid latency form,
empty/truncated/malformed input, separate latency differences, invalid A/B with
no verdict and invalid C without affecting A/B. A seeded production mutant
disables duplicate refusal only; the exact same refusal assertion must detect
its false IDENTICAL result with 32 dictionary keys from 33 records. This is
executed behavior, not a source-literal assertion. Source-lint, local preflight
and the Windows A/B job run it; the Windows self-test precedes actual comparison
in that same job. These fixtures contain synthetic text hashes, no audio or
committed golden DSP baseline. Local execution, including PowerShell, does not
establish native Windows behavior. Evidence-path regressions invoke
the CLI with each output aliasing each input, for both A/B and C, and assert exact
raw-byte preservation and that the other evidence output is untouched. They cover
absolute/relative/parent-directory equivalents and hard links everywhere; symlinks
also run where creation is permitted, otherwise an explicit warning records that
coverage limit without changing host privileges. Links to independent outputs
are accepted. The same byte-preservation assertions detect executed report and
summary clobbers when a seeded mutant bypasses the evidence-path guard.

### macOS cross-slice DSP dump report

`python3 scripts/report-macos-crossslice.py --self-test` exercises unique and duplicate
executable discovery with inert files. It also checks complete, reordered
and rejected records, and counts hash and latency changes in the same scenario
once. Complete pairs separate hash-only, latency-only and combined
differences. Each latency change shows the arm64 and x86_64 values. The
three counts reconcile to the original scenario total. A simulated second
measurement checks that the first summary and flushed annotation are
already visible. A simulated cleanup error must leave
both completed verdicts intact and produce a separate warning. The A7-5E job
runs these inert controls before either flag pair and validates both dumps
with the steady-record parser. The report includes the
executed binary and dump SHA-256 digests. Missing, duplicate, wrong-slice or
failed evidence receives **NO VERDICT** for that pair. Only complete records
support an agreement count. This experiment remains reporting-only.

## pluginval (VST3 + AU conformance)

```bash
scripts/run-pluginval.sh 10 deterministic        # fixed seed (mode A)
scripts/run-pluginval.sh 10 randomise            # --randomise x3 (mode B)
scripts/run-pluginval.sh 10                      # deterministic (default mode)
scripts/run-pluginval.sh                         # default strictness 8 (the working bar)
scripts/run-pluginval.sh 10 deterministic au     # the AU, macOS only (see below)
```

Strictness targets (spec 11.3): `5` development, `8` standard gate, `10` pre-release gold standard.
The value CI enforces is `ANAMORPH_PLUGINVAL_STRICTNESS` in `.github/workflows/build.yml`, which is
the single place it is written down.

Each `mode` — `deterministic` and `randomise` (`--randomise`, randomised test **order**) — runs
**3 consecutive** passes, and **both must pass on all three platforms** (Windows uses
`run-pluginval.ps1`): the randomise mode exercises state restoration under an order a fixed run
cannot reach.

**The deterministic seed is nonzero, and it did not used to be.** Both scripts passed
`--random-seed 0`, which pluginval reads as *"generate a random seed"* (`Source/PluginTests.h`;
`Source/CommandLine.cpp` forwards the flag only when it differs from that default) — so the
"deterministic" mode drew a fresh seed on every run and a failure in it could not be reproduced from
the log. The seed is now pinned to a nonzero value, identically in both scripts. It is meaningful
*without* `--randomise`: it seeds the RNG the tests themselves draw from, while `--randomise` only
shuffles test order, so the two flags are independent.

**The third argument is the format**: `vst3` (default) or `au`. `au` is macOS-only and **errors**
(exit 2) on any other host rather than skipping — a gate that quietly does nothing is worse than no
gate. The AU is the only format the native macOS AU host and GarageBand load, and it is validated in CI on macOS in both
modes ×3, exactly like the VST3. macOS resolves Audio Units through the **AudioComponent registry**,
which only knows about bundles under a `Components` directory, so a freshly built, never-installed
`.component` can report *zero plugin types* however correct it is. Install it first — CI copies it to
`~/Library/Audio/Plug-Ins/Components` and kills `AudioComponentRegistrar` to force a re-scan — and
point the script at it with `ANAMORPH_PLUGINVAL_BUNDLE`. That variable is fail-closed: set but
missing is an error, never a silent fall back to discovery.

Without an explicit path, the POSIX wrapper requires a successful depth-eight
search with exactly one match. A failed search returns the original exit status
and diagnostic before acquisition, even if it already printed a valid path.
Both modes in the macOS jobs use explicit VST3 and installed AU paths.
The acquisition tests run the real wrapper with inert tools, counting preparation
and launches for complete, ambiguous, failed and overridden searches. They also
check the three passes and their arguments in each mode.

Both wrappers prepare pluginval through `scripts/acquire-pluginval.py`, using the single
`scripts/pluginval-release.json` authority and Python's standard library (`python3` on POSIX,
`python` in PowerShell). Python 3.8+ is required and is already used by these CI jobs. The shell
wrapper still uses `xvfb-run` when available (Linux editor tests need a display).

Acquisition verifies archive SHA-256 and length before opening the ZIP. It rejects malformed
locks, unsupported hosts, wrong assets, failed/partial downloads, escaping paths (including
Windows backslash/drive/UNC/ADS/device/alias spellings), links/special types, collisions and
incomplete bundles. Files are written only in private staging; the final path is published after
preparation succeeds. No quarantine/security policy is changed. Cache storage is
`.tools/pluginval-releases/<version>-<platform>-<archive-sha256>/`. Reuse rehashes the archive,
reads its full inventory, and compares every extracted file/directory against it; metadata,
resources and signature files in the macOS app count as tool content. A marker or executable's
presence is never sufficient. Damaged/incomplete caches fail setup before the validator loop.
If concurrent first-time calls race to publish the same target, the loser rehashes the
winner's archive, rebuilds its inventory and verifies its full tree before returning that path.
Its own stage is discarded; an invalid/incomplete winner remains a setup failure, and a
publication error with no winner still fails. No existing cache is deleted or replaced.
Remove **only the exact content cache directory named by the setup error** to reacquire; legacy
`.tools/pluginval`, `.tools/pluginval.exe` and other unrelated files are not removed or reused.
Concurrent malicious modification after verification is outside this local cache check's scope.

`python3 scripts/test-pluginval-acquisition.py` exercises the production preparation functions
with inert data-only ZIPs, transport stand-ins and counting invocation boundaries. It covers
valid reuse without download, bad/missing/truncated inputs, stale version/platform content,
modified executables, bundle metadata/resources, containment/type refusal and setup propagation
through the real shell/PowerShell setup sections. A barrier forces two fully staged calls to
compete on each platform shape; assertions require the losing call to inspect the published
archive, inventory and full tree. Invalid-winner and no-winner publication faults also fail.
No archive member is executed. The PowerShell
leg is required by `--require-powershell` in the existing Windows CI job; a host without `pwsh`
reports that leg as skipped. The source-lint job and local preflight run the suite too. Every real
acquisition runs a seeded digest failure through the same archive assertion; the suite disables
that verifier to prove the canary itself refuses a dead gate. Existing exit-classification
self-tests remain unchanged. Manual upgrades and provenance: `DEPENDENCY_POLICY.md`.
Evidence [Verified]: `scripts/acquire-pluginval.py`, `scripts/test-pluginval-acquisition.py`,
`scripts/run-pluginval.sh`, `scripts/run-pluginval.ps1`.

### Signal-only retry (known X11 host flake)

`run-pluginval.sh` treats a real
validation failure as a failure immediately. On Linux it retries up to 3 times **only on
a crash** (§What counts as a crash, below) to absorb a use-after-free in **pluginval's own JUCE** X11
`XEmbedComponent` (a `ConfigureNotify`→`callAsync` on rapid editor open/close), not a plugin defect —
the plugin already drops its OpenGL child window on Linux (ADR-0011). On Windows,
`run-pluginval.ps1` fails immediately on a real validation failure **and, since 2026-08-31, on a
real abnormal termination too** (a negative / ≥256 exit code, i.e. a Win32 exception of a launched
validator): until then its loop still gave every crash up to 3 tries per pass — a retry originally
justified by the null-`$LASTEXITCODE` detection problem that the KI-007 `WaitForExit` fix had
already retired, leaving it excusing exclusively genuine crashes on a platform with no documented
flake (ER-CI-01). Its 3-attempt loop now covers only a `$null` exit code, which after that fix can
mean nothing but "the process never launched" — a setup fault, not a verdict.

**The retry is scoped to the platform its justification names.** Until 2026-08-18 the script applied
the same three attempts on **macOS**, which shares none of that X11 machinery: there, a crash had two
extra chances to pass and no documented flake to absorb, and this section already described the
behaviour as Linux-only. `CRASH_RETRY_ATTEMPTS` is now set from `uname -s` — 3 on Linux, **1**
everywhere else — and a single-attempt failure prints a distinct message so it cannot be misread as
an exhausted retry. The 2026-08-31 Windows change above completes the same scoping for the third
platform. Evidence [Verified]: scripts/run-pluginval.sh (`run_one_pass`, and the `case
"$(uname -s)"` above it); scripts/run-pluginval.ps1 (verdict block).

### What counts as a crash (the exit code alone does not say)

**A signal death does not look the same on every platform, and until 2026-09-06 this script assumed
it did.** On Linux a crashing validator really is killed by the signal, so the shell reports 128+N
and the old "exit < 128 is a real validation failure" rule held. On macOS it does not: pluginval
traps SIGFPE, SIGILL, SIGSEGV, SIGBUS and SIGABRT itself — `kill9WithSomeMercy` in its
`Source/CommandLine.cpp`, `#if JUCE_MAC` in both the definition **and** the `CommandLineValidator`
constructor that installs it — logs `pluginval received <signal>, exiting immediately` and calls
`std::_Exit (SIGKILL)`. SIGKILL is 9, so a macOS crash arrives as **exit 9**, and this script called
it a plug-in that failed validation. Observed on PR #141 (run 34019453055, job `macos`, AU randomise
pass 2/3): all 25 tests passed, pluginval printed `SUCCESS`, and only then came a
`std::bad_function_call` after test completion — reported as "real validation failure, not a
crash", the furthest-apart verdict this gate can reach.

`classify_pass_exit` now returns `pass`, `crash` or `fail` from the host, the exit code **and**
pluginval's captured output. Exit 0 is a pass; ≥ 128 is a signal death; the handler line is a
trapped signal **on any host**, because gating proof of a crash on a platform check is exactly the
mistake above; and a bare exit 9 is a crash on **Darwin only**, where it is that handler's signature
and pluginval otherwise exits 0 or 1. The pass output is therefore `tee`'d with `2>&1` — load-bearing
rather than tidy, since pluginval installs no `juce::Logger` and the line reaches `stderr` through
`outputDebugString` — and the verdict reads `${PIPESTATUS[0]}`, pluginval's own code, never the
pipeline's.

**This renames the verdict; it does not move the gate.** A crashed pass still fails, still with
pluginval's exit code, and the retry policy above is untouched: 3 attempts on Linux, 1 everywhere
else. Two things it deliberately does not separate, both pre-existing and neither reachable from
CI's own invocation: a malformed command line exits 255 and reads as a crash, and a pluginval
**timeout** exits 1 and reads as a validation failure, which it is. Windows needs no counterpart —
nothing installs that handler there, and an abnormal exit still carries its Win32 exception code.
`scripts/run-pluginval.sh --self-test` drives the classifier, and `run_one_pass` itself against a
stand-in validator, over recorded strings — 22 cases, no build tree, no pluginval, no display — in
`source-lint` and in `scripts/preflight.sh`. Evidence [Verified]: scripts/run-pluginval.sh
(`classify_pass_exit`, `run_one_pass`, `self_test`); scripts/run-pluginval.ps1 (verdict block).

## CI integration

### Native Intel AU teardown diagnostic control

`au-teardown-diagnostic.yml` is a nonshipping investigation branch workflow. Its
initial reconstruction/first-throw captures run on native Intel macOS 15; the
current same-AU/validator comparison runs on native Intel macOS 26. It does not
change the ordinary build matrix, strictness, three-pass requirement or crash retry.
The observer's native empty-function canary must reach the typed first throw;
an abort after AppKit unwinds the caller is not equivalent evidence.

The comparison separately builds `tests/au_listener_teardown.mm` using:

```sh
xcrun clang++ -std=c++17 -g -fblocks tests/au_listener_teardown.mm \
  -framework AudioToolbox -framework CoreFoundation -o apple-au-listener-control
./apple-au-listener-control > apple-au-listener-control.log 2>&1
./apple-au-listener-control --queued-disposal > apple-au-queued-control.log 2>&1
./apple-au-listener-control --entry-disposal > apple-au-entry-control.log 2>&1
```

This executable links only Apple frameworks, loads the Apple LowPassFilter and
requires callback delivery in its first cycle. It then repeats 2000 listener
create/notify/dispose cycles with varied run-loop timing. Exit 0 means those
cycles completed; 2 means a missing component or failed AudioToolbox API call;
3 means the callback path was not live. Any signal/abort is a failed observation,
not a retryable pass. The macOS 26 comparison completed with 13744 callbacks,
while the original AU still threw in AudioToolbox. The control's success therefore
neither reproduces nor rules out the observed host/product interaction. Interpret
it with the first-throw report and worklog, never as a conformance-gate substitute.
The follow-up `--queued-disposal` mode schedules disposal in a timer, then blocks
the main thread for 25 ms to make delivery and disposal due in the same turn.
Exit 4 means the disposal timer never ran; neither that result nor absent initial
callbacks qualifies as evidence that the event/disposal path was exercised.
This is an ordering probe, with no reproduction claim until the native results.
The mutually exclusive `--entry-disposal` variant disposes in a run-loop entry
observer, before queued blocks drain; the timer variant can run after that drain.
Exit 4 in either variant means disposal was not exercised. The callback liveness
requirement and all other exit meanings are identical.
The workflow runs entry, drained and queued controls through `--apple-control` in the typed
observer, after the real throw canary and before the AU campaign.
The debugger campaign passes `--cycles 128` per mode within 180 seconds; standalone
invocations default to 2000 (range 2–2000). Progress is flushed every 16 cycles.
Read their individual outcomes in `report.json` and first-throw stacks/exit states in
`au-teardown-evidence/apple-{entry,drained,queued}.log`. A clean control needs exit 0
and a nonzero callback count. Ordinary conformance gates retain immediate failure
on macOS crashes; RISK-017 records the unresolved interaction.
The current diagnostic AU follow-up is bounded to one trial; a clean bounded
campaign does not close an intermittent defect.
In the verified entry probe only the initial cycle delivers callbacks; later
disposals complete, but this does not establish that a delivery block was pending
at disposal. Read the per-mode counts and captured AU failure in the worklog.
`au_pending_block_control.mm` adds a separate enqueue-boundary fixture (build command:
CI_CD's diagnostic section). It keeps the Apple AU alive, queues listener disposal
before an observed AudioToolbox delivery block and then invokes that original block.
Both enqueue operations must finish before disposal; initial callbacks must be live.
The fixture uses direct AUEventListenerNotify after AudioUnitSetParameter, as the
real wrapper does. Its observer logs up to 16 CoreFoundation enqueue call sites.
Exit 5 rejects absent enqueue/disposal/block-return evidence. The driver first disables
the hook with `--no-enqueue-hook` and requires exact exit 5 before observing the armed
fixture under `--pending-control`. Read `apple-pending-disarmed.log`, `apple-pending.log`
and their report fields. These controls introduce no exception handler or validation retry.
The fixture implementation is built as a separate interposition library; its small
executable links it using an executable-relative rpath. `--pending-library` also sets
the inferior's DYLD_INSERT_LIBRARIES through LLDB rather than the protected launcher.
The report records that library's measured hash; the ordinary validator loads none of it.
Native run 41085754050 verifies the pending-block path with listener-only disposal;
it completes safely while the AU stays alive. The additional `--dispose-unit` case
destroys the component before queued delivery and has its own log/report outcome.
Run 41086686014 completes both pending-block cases with eight live initial callbacks
and exit 0 after verified enqueue, disposal and block return. The disarmed case exits 5.
Neither case reproduces the real-host exception. This is an intermittent failure with
an unproven cause, accepted by the owner for this investigation's disposition;
RISK-017 records when to reopen it. Each ordinary macOS crash still fails immediately.
Evidence: `worklogs/CI_1957_NATIVE_INTEL_AU_TEARDOWN.md`; CI_CD.md's diagnostic section.

### Ordinary CI gates

The Linux composite action runs `scripts/configure-ci-apt-mirrors.sh --self-test` before applying
its mirror correction. Eight fixture checks cover HTTP/HTTPS Azure entries, whitespace and priority
metadata, comments/custom/ports/security mirrors, exact URL matching, an already configured list,
empty input and an absent list. A no-op mutation of the rewrite fails three checks. The fixtures
exercise the actual helper without root access or downloads; throughput is evidenced separately
by Build & Validate #1777's logs (`CI_CD.md`, "Job timeouts").

All three build jobs run the self-tests + pluginval in **both** modes (deterministic ×3 + randomise
×3), and **all three are blocking** — Windows/macOS do not use `continue-on-error`, so a non-zero
pluginval exit fails the job on every platform. Linux/macOS use `run-pluginval.sh`; Windows uses
`run-pluginval.ps1`. macOS additionally runs the whole gate a second time for the **AU**, and runs
the self-tests a second time for the **x86_64 slice under Rosetta 2**.

A fourth build job, **`macos-intel`** (`macos-15-intel`), runs the same self-tests and the same
full gate — VST3 and AU, both modes ×3 — against a thin `x86_64` build on **native Intel
hardware**, and it is blocking too. It exists for the difference between *an x86_64 binary running
under Rosetta* and *an x86_64 binary running on an Intel CPU*: Rosetta translates and then executes
on arm64, so the DSP invariants that depend on the hardware denormal-flush bits are being checked
against the wrong register file. It packages and uploads nothing — the shipped macOS artifact is
still the universal bundle from the `macos` job. Its first step **fails** the job if `uname -m` is
not `x86_64` or `sysctl.proc_translated` is not `0`, so it can never report a green Intel result
from somewhere that is not Intel.

Seven further jobs run beside the build jobs, none in a `needs:` chain in either direction, so a
finding in one never skips a binary that is otherwise fine. (`merge-check` is not among them: its
`if:` is the exact complement of every other job's, so it runs only on the same-repo pull-request
event — where it is the only job that runs at all.)

| Job | Run it locally as |
|---|---|
| `docs` | `python3 scripts/check-docs.py --self-test && python3 scripts/check-docs.py` |
| `source-lint` | `python3 scripts/check-portability.py --self-test` then the lint, `python3 scripts/check-realtime.py --self-test` then that lint, `python3 scripts/check-dispatch.py --self-test` then that lint, `python3 scripts/check-state-coverage.py --self-test` then that lint, then `python3 scripts/check-citations.py --self-test` then `--check --base <rev>` |
| `linux` (the ADR-0048 step) | `./build/.../AnamorphStateTests --add-target-probe 300` — exits non-zero if any click is clamped into a band it was not aimed at. Self-tested in both directions: exit 1 on the pre-fix tree, 0 on this one |
| `linux` (the ADR-0046 completion step) | `./build/.../AnamorphStateTests --band-move-probe 300` — exits non-zero if a band move sizes its plan from a reading nothing proves, so a split outside the pressed layout is written inside the user's gesture. Self-tested in both directions: exit 1 on the pre-fix tree (40 / 3600), 0 on this one |
| `linux` (the ADR-0051 step) | `./build/.../AnamorphStateTests --add-edge-probe 300` — the same question with the band COUNT held fixed and a split moving across the click instead. Exits non-zero if the click's band index and that band's EDGES came from two readings of the split row. Self-tested in both directions: exit 1 on the pre-fix tree (75 / 1600), 0 on this one |
| `linux` (the ADR-0047 step only) | `./build/.../AnamorphStateTests --split-snapshot-probe 300` — exits non-zero if anything launders. It is the only race gate outside the sanitizer jobs, because the thing it measures is a LOGICAL race over two correctly-synchronised atomic reads, which no sanitizer can see (TSan is silent over it, verified) |
| `sanitizers` | ASan+UBSan over both suites, then valgrind memcheck over both suites (the valgrind step sets `ANAMORPH_TESTS_NO_FTZ=1` — see below) |
| `realtime` | `cmake -B build-rtsan -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_C(XX)_COMPILER=clang(++)-<major> -DCMAKE_C(XX)_FLAGS="-fsanitize=realtime -fno-omit-frame-pointer" -DCMAKE_EXE_LINKER_FLAGS=-fsanitize=realtime`, build `AnamorphTests`, run it with **no `RTSAN_OPTIONS`** (ADR-0029 — `halt_on_error=false` would make it report and pass) |
| `tsan` | `cmake -B build-tsan -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_C(XX)_COMPILER=clang(++)-<major> -DCMAKE_C(XX)_FLAGS="-fsanitize=thread -fno-omit-frame-pointer" -DCMAKE_EXE_LINKER_FLAGS=-fsanitize=thread -DANAMORPH_BUILD_STANDALONE=OFF`, build `AnamorphStateTests`, then with `TSAN_OPTIONS=halt_on_error=1:exitcode=66` run `--state-thread-probe`, `--state-prepare-race-probe`, `--reprepare-race-probe` and `--d2-stress-probe` (five times each in CI) and the suite once; the canary first (`clang++ -fsanitize=thread tests/tsan_canary.cpp` must FAIL with a data-race report). Add `:suppressions=<checkout>/tests/tsan-suppressions.txt:print_suppressions=1` — the four harness `deadlock:` entries documented in that file; the actual entry count is computed from the file on every run; data races are not suppressed and the canary proves it (RISK-009, and the file itself carries the reasoning). The DSP suite is NOT built under TSan: `tests/AllocationGuard.h`'s global `operator new`/`delete` collide with `libclang_rt.tsan_cxx`, and it has no cross-thread path of its own. Needs `libclang-rt-<major>-dev`. Record the existing kernel/entropy and require the actual pinned-runtime seeded-race canary to report its race; do not lower ASLR or change host security settings. A follow-on step then asserts that the number of ENTRIES THAT MATCHED equals the number of entries in `tests/tsan-suppressions.txt`: an entry that stops matching because its helper was renamed is already loud (the report returns and `halt_on_error=1` exits 66 -- measured), but an entry that matches NOTHING because the legs that produced the report were restructured is silent (measured: `exit=0` with one breakdown line while the file carried 2), and that is the mode the file's own header calls dangerous. **It counts the per-entry breakdown lines, NOT the summary number, and the first version got that wrong for a day.** `ThreadSanitizer: Matched N suppressions` is the SUM OF HIT COUNTS -- measured on a purpose-built two-inversion binary: one entry absorbing two reports prints `Matched 2` with ONE breakdown line (so the summary FAILS a correct file), and a dead entry beside one hit twice also prints `Matched 2` (so the summary PASSES the exact file the step exists to reject). Two further measurements from the same session, both recorded in the suppression file: a suppression is REPORT-scoped, so an inversion pairing a production edge with a harness edge is absorbed while one whose stacks are ALL production is still reported (exit 66, verified); and two entries that both match the same report are credited as ONE, which is why the file's old note that `WriteFromInsideAStore` "matched nothing" was wrong -- it was redundant, not dead |
| `linux-lto-tests` | `cmake -B build-lto -G Ninja -DCMAKE_BUILD_TYPE=Release -DANAMORPH_BUILD_STANDALONE=OFF -DCMAKE_C_FLAGS=-flto -DCMAKE_CXX_FLAGS=-flto -DCMAKE_EXE_LINKER_FLAGS=-flto`, build both test targets, run both — the suites against the shipped optimization class (see `CI_CD.md`) |
| `fuzz` | the `AnamorphFuzzState` recipe under §"Opt-in targets" above, verbatim — the CI step adds only `-seed=20260818 -rss_limit_mb=4096 -print_final_stats=1` and an `-artifact_prefix` for the reproducer it uploads on a finding |

The realtime lint self-test covers same-file calls with attached template arguments,
including nested calls and calls inside comparisons. Declarations reached only from
prepare, calls qualified to another scope and separate relational statements stay
quiet. A seeded IO call in diagnostic LR4 recovery is reported through `processSample`.

For an additional local check on Python 3.12 or later, run
`python3 -W error::SyntaxWarning scripts/check-docs.py --self-test`.
This detects invalid escapes in the validator's own Python literals before
any fixtures run. Keep both ordinary commands in the table above.

**The `docs` job's self-test runs `release.yml`'s validate step.** `check-docs.py --self-test` runs the
step verbatim in scratch repositories, as each trigger runs it (`GITHUB_EVENT_NAME`, `GITHUB_REF`), and
evaluates the `draft-release` job's `if:` on what the step writes to `GITHUB_OUTPUT`, reading the workflow
and that file as GitHub and the runner read them (the `validate` job's own step, each value whole, the
`name<<DELIMITER` form). Only a push of an
annotated, dated tag that names the CMake version reaches the draft release. A `workflow_dispatch` from
that tag or from `main`, or another event at the tag, is a rehearsal. A prefixed, leading-zero,
malformed or lightweight tag, or one that disagrees with the CMake version, is refused (ADR-0059).

**`ANAMORPH_TESTS_NO_FTZ=1` is for valgrind and nothing else.** The DSP suite treats a denormal in
the engine output as a failure, which holds because the audio path runs under
`juce::ScopedNoDenormals` and the CPU flushes denormals to zero *in hardware*. valgrind emulates
floating point and does not honour the FTZ/DAZ bits, so under memcheck denormals survive and the
check fails on a build that is correct on every real CPU — while memcheck itself reports **zero
errors** on the same run. The variable relaxes that half of the check (NaN and Inf stay failures)
and only a literal `1` enables it. Every native job runs without it, so the invariant is gated on
every push on every platform; never set it for a normal run. A run that *is* relaxed says so — the
suite prints a `::warning::` naming the un-asserted half at start-up and repeats it beside the
verdict, so an inherited or stale setting cannot produce a `ALL TESTS PASSED` line that looks like a
full gate.

**`check-citations.py` needs a base revision, and which one you pick changes the answer.**
Use the [CI procedure](CI_CD.md) to check the event base alongside local
preflight. The first topic push and a multi-commit push can both use a
base earlier than `HEAD~1`. A local run against `origin/main` can differ, because a document whose
citation *count* differs from the base falls back to matching base spellings still present verbatim
and reports re-spelled or removed anchors as unchecked. If you re-anchor a citation deliberately, declare the pair in
`DELIBERATE_REAIMS` in the **same change set**: the tool cannot tell a repair from a drift, so a fix
landed on its own turns the gate red on the commit that fixed it.

A reviewed change to the contents of an unchanged citation is a different
case. `REVIEWED_CONTENT_TRANSITIONS` records a directed old-to-new review for
one document, exact citation spelling, source path and ordered ranges. Each
record names a full immutable base commit, a review rationale, and SHA-256
fingerprints of all old and new cited logical lines. The base commit must
contain the old fingerprint and that document's exact citation. The digest
uses a versioned prefix, an anchor-type byte, and eight-byte length framing for
the range count, each range's bounds and line count, and each UTF-8 line,
including empty lines.
CRLF, CR and LF are compared as logical newlines, as in the drift checker.
Incomplete or out-of-range content has no valid fingerprint. An unchanged
base commit is not required: another base with the same cited old content can
match, while a later edit or a reversed transition cannot. Used, mismatched and
inactive records are reported separately. This declaration does not approve a
PR, create a re-aim, or replace gloss and versioned-line guards. The checker
does not create declarations; review of the exact content transition remains
separate from automated mapping.
The record fields are `document`, `citation`, `source`, `anchors`,
`base_revision`, `old_sha256`, `new_sha256` and `rationale`; anchors are
ordered `(start, end)` pairs, with `None` for a single line. The
`cited_content_sha256` helper computes candidate fingerprints from decoded
logical lines and parsed anchors; it does not install a declaration.
Provenance commit and document reads disable Git replacement objects. Before
using a record, the compared base's cited source and document are also checked
against their unreplaced Git objects. Other comparisons retain the caller's Git
view. A missing, substituted or unreadable provenance object is not an approval.
For a reviewed claim still present in the working document, the baseline's
ordered same-source citations must agree with the unreplaced document. This
also detects a replacement that hides the claim before ordinary pairing.
Each retained reviewed spelling is also checked against the unreplaced source
before ordinal pairing, including when current citations have been reordered.
An incomplete comparison range is reported separately from a missing source,
document or claim and from a genuine difference between Git views. Missing
fingerprints never establish equality or authorize a transition; Git and text
decoding errors still fail. The same diagnosis applies to paired citations and
to unchanged spellings in the count-mismatch path. The disposable CLI controls
also preserve the affected document and source bytes on each failure.
The paired, added and removed citation controls use independent temporary Git
repositories and two bounded workers. Each repository owns its index and
replacement refs. Completion-driven scheduling advances each repository in
case order without waiting for unrelated repositories. The driver checks every
task and both CLI modes execute once, replacement refs are cleared, and source
and document bytes remain intact. Event controls cover the two-worker and
per-repository bounds, progress past an unrelated slow task, and propagation of
worker failures and timeouts.
An independent fail-fast control keeps a third repository queued while two
workers are active. It observes the first failure at the scheduler's future,
then lets the other worker finish successfully. No queued or later-case work
may be submitted after that observation. The simultaneous-failure control
remains separate and verifies that both exceptions are reported.
The repair mapper rejects an incomplete baseline range before applying a line
offset, while a complete unchanged neighbor may still move. A new document
without reviewed records is decoded strictly but has no citation-drift baseline;
its citations are not parsed by the drift comparison. New documents with
reviewed records still reach the reviewed-baseline checks.
The CLI resolves a symbolic base to its Git object once, before comparison, so
repair and its final read-only verification use the same baseline even if the
branch moves during the run. The moving-base control verifies the resulting
repair against the original object and repeats the repair for idempotence.
The incomplete-range, moving-base, new-reviewed-document and reordered-claim
fixtures run in separate parent directories with at most two workers. Their
start and completion identities are checked, and worker failures are propagated.
Each fixture clones a common immutable seed into its own Git directory; selected
source bytes are compared with the seed. Clone setup and fixture commits are
serialized, while the independent citation CLI checks can run concurrently.
All real CLI assertions still run; the integrity timeout is unchanged.

ADR-0006 opts into symbol-level gloss checks for the Mono Maker and Band Solo call sites.
The citation self-test requires both recognized claims and exercises wrong targets, an absent
symbol and a same-path addition. The gloss check verifies the named source text; stage order
still requires source review and the corresponding DSP tests.

The self-test also creates a temporary local Git baseline from the tracked source targets and
opted-in documents, then runs the actual `--check` CLI on a clean fixture and on each invalid
ADR-0006 symbol gloss. It checks the exit status and named diagnostic, so disconnecting the
CLI verifier fails even while helper tests still pass. The Mono Maker enable fixture accepts
whitespace variations and requires exactly one matching source condition.
Temporary checker copies replace only the parsed reviewed-content assignment
with fixture-owned records; the normal CLI still validates the shipped table.
An unsanitized synthetic entry must fail the real CLI, while the isolated copy
must pass. This keeps future reviewed entries out of unrelated temporary Git
histories without weakening checks of the live declarations.
The temporary live-table checker is read relative to its fixture repository,
so native path spellings do not change the selected-file safety boundary.

Git process results are captured as bytes. Successful repository text is decoded as strict
UTF-8 with universal newline handling; unknown diagnostic bytes are escaped separately, so
they cannot hide a Git failure or a missing baseline document. NUL-delimited Git paths retain
Unicode names without relying on quoted path spellings. The temporary baseline includes UTF-8
source and documentation, its diff includes UTF-8, and file enumeration includes a synthetic
UTF-8 filename. The self-test runs the CLI with both its ambient environment and a measured
non-UTF-8 subprocess default. Its forced fallback alters only implicit text-mode subprocesses
inside the test child; explicitly encoded and binary captures remain unchanged. The actual
fallback was exercised on Python 3.10 and 3.12, with UTF-8 child output. Four combinations of
the existing backtick and
double-quote gloss forms, permitted spacing, and an earlier repeated claim each run a clean
CLI check and independent invalid-symbol checks. Mutations select the parsed citation and
gloss span; unrelated parentheticals cannot redirect them. The source-text gloss check is
still separate from verification of DSP stage ordering.
The Git controls exercise localized stderr, failed existence and diff queries, malformed
payloads and working documents, Unicode path identity and a later drifted document through the
real CLI. A new document has no drift baseline, but its text must still be valid UTF-8.
Restoring shared text-mode capture must fail these controls, even when the underlying Git
output is valid.
For source files containing lone CR line endings, the checker maps normalized lines using
Git's no-index diff; ordinary LF and CRLF sources keep the existing repository diff path.
The CLI fixture checks drift, repair and a clean recheck, and rejects failed or malformed
normalized diff results. A lone-CR document keeps its text and unrelated citations.
The normalized-diff self-tests also isolate inherited and repository-local Git
configuration in disposable subprocesses. Their controls prove the injected
configuration would fail Git before checking that isolation preserves the map.
The temporary directory control also nests that directory under a repository
with invalid local Git settings and a path-list separator in its name. A private
Git directory prevents parent-repository discovery without parsing that name as a list.
The fixture itself also contains a path-list separator; its relative Python hook
path keeps the child controls active without splitting the directory name.
Ordinary checker invocations retain their own Git environment and working directory.

The path and repair integrity driver runs from the citation self-test in disposable Git
repositories. It filters NUL-delimited path bytes before decoding selected UTF-8 paths,
keeps native temporary paths separate, and exercises literal baseline lookup under inherited
pathspec modes. A Windows-valid bracket filename is tested on every platform; POSIX adds
filenames containing `*` and `?`. The fixture selection is checked without claiming native
Windows execution. State-consistency fixtures seed and compare explicit bytes so platform
newline conversion cannot change their input oracle. Missing new working copies are
distinguished from missing baseline files.
The native-path control independently observes bytes passed to Git and checks the
returned canonical directory by filesystem identity; an external symlink spelling
of the temporary root is exercised separately from links inside the selected tree.
Gloss repair controls explicitly seed both LF and CRLF source and document bytes,
find the unique logical call line, and compare the resulting document bytes.
The driver has a bounded 15-minute window on Windows for its subprocess-heavy
matrix; the window is five minutes elsewhere. A timeout still fails the self-test.
Selected paths must be regular files with no linked parent; out-of-scope paths are not read.
The self-test fixture copies source files through the same check. This protects a static
working tree, not against concurrent path replacement.

Repair applies citation-number edits to the original UTF-8 bytes, preserving newline spelling
and unrelated content. Logical no-index diff records are separately terminated for mapping;
range repairs require unchanged, contiguous source lines. After a tracked source rewrite its
map is rebuilt, glosses are checked again, and a successful `--fix` requires a fresh read-only
`--check` against the same base. A repair that invalidates a declared re-aim exits nonzero.
The earlier lone-CR fixture compared normalized text and did
not prove byte preservation. The integrity driver compares bytes directly and tests the CLI
postcondition, linked paths, pathspec modes, invalid path bytes and moved glosses.

**A dependency bump has TWO ways to fail this gate, and they mean opposite things.** A line whose
content changes on its own schedule — `CMakeLists.txt:14`, and the JUCE pin at `:67`, `:70` and
`:71` — is declared in `VERSIONED_LINES`, which replaces the base comparison with "does this line
still contain its stable token". That is what stops a routine bump reporting drift it did not cause.
Because the token is version-INDEPENDENT by construction, each entry also names **what watches the
value it stops watching**: the document's own gloss, another gate (named in the entry and printed
each run), or — for a line that merely restates another — the line it restates. An entry declaring
the gloss guard with no value-bearing gloss covering its line is refused as an **unpaired
suppression**.

**The pin is TWO independently asserted values and each is guarded on its own line.**
`ANAMORPH_JUCE_VERSION` (`:70`) is compared **exactly** — `9.0.2` and `9.0.20` are different values —
and `ANAMORPH_JUCE_TAG` (`:71`) as an **abbreviated object id**: the claim must be hexadecimal, at
least 7 characters (git's own abbreviation) and a prefix of the source value, so `7278278…` is the
same value and a different id is not. A document asserting the current pin therefore carries both
claims, e.g. `CMakeLists.txt:70-72` (`9.0.2`) beside `CMakeLists.txt:71` (`7278278`). One claim never
pays for the other: a bump that moves the object id with the version, documented by a document that
updates only the version, fails on the tag alone.

**And every document answers for its own claim.** A gloss that covers a guarded line is compared to
the value that line assigns, by that entry's matcher — not by the substring test the gate uses for
ordinary symbol glosses. The two halves are separate questions and both are asked: the line-level
check asks whether ANY document still watches the value (an unpaired suppression if none does), and
the per-citation check asks whether THIS document is right. Before 2026-09-18 only the first was
exact, so one updated document supplied the watcher while another kept a stale claim that
containment accepted — `9.0.2` is a substring of `9.0.20`, and a truncated or interior piece of an
object id is a substring of the live one. A stale document is now named individually, and every
stale document is named, not just the first.

So: update the pin AND the documents and the gate is silent; update only the pin and it names every
document still claiming an old value, and which value.

See `CI_CD.md`. Evidence [Verified]: `.github/workflows/build.yml`; `scripts/check-citations.py`
(§`VERSIONED_LINES`, `versioned_line_claims`, self-test section 8g).

## Raw scanner output (SARIF artifacts)

Level 1 of `TESTING_POLICY.md` (static analysis) runs two SARIF-producing scanners in CI, and both
publish their findings twice: to GitHub Code Scanning, and — since this change — as an Actions
artifact carrying the scanner's own raw SARIF.

| Analyzer | Workflow | Artifact | SARIF on the runner |
|---|---|---|---|
| CodeQL | `codeql.yml` | `codeql-sarif-<language>-<sha>` | `${{ runner.workspace }}/results/<database-language>.sarif` |
| PREfast (MSVC `/analyze`) | `msvc.yml` | `prefast-sarif-<sha>` | `build\results.sarif` |

**Why the artifact exists.** The Code Scanning alert and check-run annotation APIs are not reachable
from every audit context, so the dashboard could not always be read back. The artifact is the raw
scanner report, retrievable through the ordinary Actions artifact interface.

**Two things to know before reading one.**

- The CodeQL artifact is **strictly richer than the dashboard**. `paths-ignore: build` filters the
  fetched JUCE tree out of the *alerts*, but those results are still present in the raw SARIF — so a
  non-zero result count here does not mean a first-party finding. Check the `uri` of each location:
  anything under `build/_deps/` is third-party JUCE.
- The CodeQL filename is the **database** language, not the matrix language — the `c-cpp` entry
  writes `cpp.sarif`, the `actions` entry `actions.sarif`. The workflow globs `*.sarif` rather than
  hard-coding that mapping.

Retention and failure behaviour are documented under "Raw scanner SARIF artifacts" in `CI_CD.md`:
the upload is gated on `!cancelled()`, not on success, because a report Code Scanning rejects is
exactly when the raw SARIF is most worth keeping.

## Failure analysis

| Symptom | Likely cause | Where to look |
|---|---|---|
| A `check` assertion fails | DSP regression | the named test in `tests/dsp_tests.cpp`; compare against the invariant it guards (`docs/policies/DSP_POLICY.md`) |
| A state-test `check` fails | serialization / parameter-surface regression | the named test in `tests/state_tests.cpp`; if the change is INTENTIONAL it needs the compatibility-policy process (registry update, an ADR where that policy requires one, `--write-snapshot`) |
| pluginval: `FAILED … real validation failure` | a genuine validation defect | the pluginval log line; do **not** retry — and note a *timeout* also lands here (exit 1, log line `*** FAILED: Timeout after`) |
| pluginval: `CRASHED …` / `crashed …` | a signal death (exit ≥ 128), or one pluginval trapped itself (macOS: exit 9 + `pluginval received …, exiting immediately`) | on Linux the known X11 host flake, retried 3× and then a failure; elsewhere it fails at once (`scripts/run-pluginval.sh:140-228`, `run_one_pass`, `classify_pass_exit`) |
| `AnamorphTests`/`AnamorphStateTests` `not found` | not built yet | run `scripts/build.sh` first (`scripts/run-tests.sh:67-72`) |
| `AnamorphTests`/`AnamorphStateTests` `search did not complete` | binary discovery could not enumerate the build tree | read the original `find` diagnostic. The launcher rejects partial results before either suite runs (`scripts/run-tests.sh:63-66`). |

The ordinary POSIX run checks the DSP child's combined output before State.
It requires the full DSP banner, exactly one positive check count with zero
failures and the final pass line in order. A failed launch or nonzero DSP
status takes precedence over a missing result. A focused selector with only
a count cannot stand in for the full suite. The filter passes through the
original bytes, including stderr diagnostics and any trailing failures.

Run `python3 tests/run_tests_discovery_tests.py` to exercise the POSIX launcher
with disposable test executables. The controls cover missing, ambiguous and
unique results and nonzero discovery exits after a match for either suite.
They also exercise the runner prefix, CRLF, launch errors and incomplete
or conflicting DSP output. Rejection must prevent State from starting.
For a missing runner path, compare the launcher with a direct invocation
under the same Bash options. With `set -e`, Bash 3.2 can return 1 where
newer Bash returns 127. Separately, the DSP stub exits 23 or 127 with
empty or complete output. The launcher must preserve each exact status.

On Windows, run `python tests/windows_self_test_launch_tests.py` from the checkout
with PowerShell and the normal native build tools available. It runs the actual
Windows CI self-test step in a temporary tree using a small native executable.
Temporary fixtures cover missing and ambiguous programs, unreadable subtrees, a
unique Debug result, literal paths, DSP and State launch and exit handling,
replay exit 77, and restored success. The DSP child writes actual LF and
CRLF bytes. Its banner, one positive zero-failure count and final pass must
appear in order in its own stdout. An incomplete or contradictory result
must stop the step before State, including when the DSP process exits zero.
The checker reads a binary pipe, so a denied launch cannot be masked
by temporary file cleanup. The fixture checks the original access denial
(WinError 5), no DSP startup and successful launch after restoring access.
The launch probe checks raw stdout and stderr independently. The shared
runner defaults to text for the CSV and diagnostic checks in
`tests/windows_product_discovery_tests.py`. Run that
staging test too when changing the helper. The ordered trace distinguishes
the Python dispatcher from its test-owned native child.

## Disposable filesystem for Linux production-host tests

Use a fresh filesystem sandbox before a production plugin test can save presets.
The State and fuzz overrides apply to their test binaries. A production Linux
plugin uses JUCE's application-data directory, including its `~/.config`
fallback. An XDG environment variable, portable host profile or private display
alone leaves the normal storage path reachable. [Preset manager](../../src/PresetManager.cpp)

Run the preflight on the same Linux machine and account that will run the host.
The launcher supports Python 3.10 and newer and requires Linux pidfd support.

```sh
python3 tests/linux_native_isolation_tests.py --scratch-parent /tmp
```

The preflight exercises a real bubblewrap filesystem, a writable disposable
home, denied direct and symlinked writes to an outside fixture, unsafe path
rejection, retained evidence and test-directory cleanup. It also proves that
namespace denial prevents the command from running. A failed preflight blocks
the writable host test. Run the preflight with Python assertions enabled.
It observes namespace exit at the directory removal boundary on command exit
and on SIGINT or SIGTERM during setup and after startup.

Use `scripts/run-linux-native-isolation.py` with an absolute scratch parent
outside the account home and absolute, symlink-free `--input` paths. Each input
is read-only at `/inputs/<zero-based index>/<basename>`. Keep the scratch and
input paths stable while the test runs. The launcher starts the protected
system `/usr/bin/bwrap` with a limited environment. It supplies fresh mount
and process namespaces, a private account home and a generated directory at
`/test`. Put the authenticated `run-x11-key-probe.py` inside that namespace for
injected input. Check the loaded binary and preset directory before entering
a name. Record private Save bytes and the outside directory snapshot after
exit. The launcher holds the host command until it has opened a pidfd for
bubblewrap's namespace init. It waits for that descriptor to signal exit
before removing the directory through its open parent. Early cancellation
keeps the command blocked and joins the same namespace. Use `--retain` when
keeping the directory for evidence.

This is a developer procedure. The existing production preset resolver and CI
gates apply unchanged. A controlled virtual-display observation records the tested
DAW and configuration. Physical keyboard and other host acceptance need their
own executions.

## Existing user presets (ADR-0085)

`AnamorphStateTests --preset-replacement-probe` exercises file identity,
two claims on the same revision, late creation, edits, deferred admission,
dismissal, stale clicks, overlap of button hit areas and exact saved Width
bits. The new cases also run in ordinary State. Use only test-owned folders.

The normal and focused suites run the same
[replacement cases](../../tests/preset_replacement_tests.h). Exercise the
editor timer before, during and after confirmation. From Factory Default
edit Width, then save over User Default. Undo selects Factory, Redo selects
User. From the same User file both remain User. Check the menu tick, caption,
accessible title, parameter values, clean signature and saved bytes. Repeat
with a new name, Save after Undo, wheel coalescing, host changes, deferred
commands, a failed write and a second instance. The manual gesture must
retain its own value even if automation moved the value saved to disk.

The `spelling:` records identify the actual storage behavior using open
file identities. Use case-sensitive and case-insensitive folders. For
`Pulse` and `pulse` and for composed and decomposed accents, check both
outcomes. One entry must update the other slot and history, including
the inactive slot saved with the session. Two distinct entries stay
independent even when byte-identical. A removed row must leave no tick.
Do not infer the expected behavior from the runner OS.

On each supported local volume, use two instances in separate host
processes. Seed a user preset, edit Width and bring up both questions.
Save in one instance. The other must refuse the old revision without a new
metadata update. A fresh review can save. Repeat with an absent name and
a late competing create. Verify file bytes after each refusal. Compare
case and normalization aliases according to that volume. Check unavailable
storage and ensure a failed Save preserves the text and dirty state.

Check the whole name, including 128 characters with no spaces, at every
UI scale. Compare the heading, button size and hover and press transitions
with Save Preset. Toggle UI Animations both ways while each panel is open.
Neither Save button position (including retry) may overlap Replace.
Double-click Save and verify the second click cannot overwrite a file.

Replace starts focused on the left. Tab and Shift+Tab move to Cancel on
the right and back. Confirm that a fresh Return or keypad Enter activates
only the focused choice. Escape and Cancel restore the selection. With a
screen reader, check the target, consequence and distinct action names.
Exercise the mouse, accessibility press and Ctrl+Shift+Space separately.

Focus Save on a seeded user file and open the question with Ctrl+Shift+Space.
Release both modifiers, keep Space down and deliver Return to Replace.
Verify rejection, release both keys and use a fresh Return. Repeat with
keypad Enter. Check the delivery witness, both posted stages, unchanged
bytes and zero effects before one successful replacement and reload.

Use `--preset-replacement-probe` to check the name and accessible title
after replacing a changed preset, both before and after the gesture poll.
Undo must mark the restored settings as different. Redo clears the star if
all values match. Check the file never changes during either step. Include
the inactive A/B history, same-name files in distinct folders, an unrelated
host edit, failed save, damaged file and subsequent deletion. Explicit
Load has its own bounded validation. The star requires no file access.

Hold the opening key and overlap both keys in either order. Reject repeats,
translated text, stale clicks and unbound Return events. On Windows use
both the hook and the JUCE pump. Queue plain Space before Ctrl and Shift,
then witness dispatch with those modifiers already down. Verify that only
a distinct fresh chord activates the choice. For every refusal, require
real delivery and drain both posted stages before checking unchanged bytes
and zero callbacks, captures and metadata publications. A subsequent
Replace must complete exactly once with the intended settings. Record
host and physical input results separately from test-owned peers.

## Editor Return and keypad Enter

The Linux build runs a separate native X11 test in Xvfb with the existing
State executable:

```sh
python3 scripts/run-x11-key-probe.py ./build/AnamorphStateTests_artefacts/Release/AnamorphStateTests --editor-return-key-probe
python3 scripts/run-x11-key-probe.py ./build/AnamorphStateTests_artefacts/Release/AnamorphStateTests --editor-return-key-queue-probe
```

The launcher owns the authenticated private Xvfb and temporary storage. On
cancellation it waits for its server to be reaped before returning exit 130.
`python3 scripts/test-x11-key-probe.py` checks this boundary using a slow
terminating owned fake server. The fixture verifies the X server socket's peer before enabling XTest
(`libXtst.so.6`) to send real Return and keypad Enter
events, clicks, focus changes and repeat to JUCE's native peer. It sets the
repeat rate on its isolated Xvfb display and checks
initial, Tab, mouse and restored focus; closed and open menus; options,
buttons, toggles and hyperlinks; numeric and frequency entry; Save Preset
and Escape; and another instance closing its popup. The held-key case verifies
that repeat actually reaches the newly opened Save name field without creating a
preset or dispatching a command. After a dispatched release, a later fresh press
saves exactly once. Both keys are covered. A listener verifies key delivery to the focused
dropdown after selection or Escape. Separate checks
exercise Alt+Down opening the focused dropdown, Ctrl+Shift+Space activating a
focused toggle, and unmodified Space reaching the containing window. It disables the test
link's URL and counts the action. Effect counters track parameter writes,
gestures, Settings state, undo, preset loads and commands. Existing component
and lifetime tests still run in the ordinary State suite.

The Linux CI step runs both commands as blocking checks. In the queued probe,
a physical release and new press reach the server before JUCE dispatches
either event. The fixture disables repeat only for the deterministic queue
pairs and restores it afterward. Earlier cases exercise real server repeat.
All four same-key and alternating combinations must save once, with one
metadata update. The earlier physical-state snapshot guard missed
all four confirmations. The ordered X11 dispatch now classifies the queued
events in the focused field.
[Native schedule, controls and review boundary](../../worklogs/save-preset-return/README.md).

On macOS, `AnamorphStateTests --editor-darwin-return-key-probe` uses a
test-owned AppKit peer and the real Save Preset editor. Replay covers
main Return and keypad Enter in both overlap orders, continued repeat,
genuine-release custody in the replay, and a later distinct confirmation.
The same-window case attaches two distinct JUCE native views to one
NSWindow. It offers one original NSEvent in stop-on-handled order and
checks that only the actual receiving peer delivers it to the field.
The fixture checks callback, preset bytes, and metadata across both posted
Save boundaries. Its replay admission is compiled into the State test only.
Record constructed-event controls and AppKit execution separately from
physical input in named hosts. See the D261-DARWIN amendment to ADR-0083.

```sh
python3 scripts/run-darwin-key-probe.py ./build/AnamorphStateTests_artefacts/Release/AnamorphStateTests
```

Both launch paths require a zero child exit and exactly one newline-terminated
`N checks, 0 failure(s) in test-owned AppKit peer replay` line with a positive
count. The unpatched `--comparison` runs the narrower `mouseAndEscape` fixture and
can report a different count. Diagnostics are allowed. An explicit replay
failure or another suite summary invalidates a zero exit. Missing, truncated
or contradictory completion evidence returns status 2. A failed child's
nonzero status takes precedence. The launcher uses one 120-second timed
wait, kills and reaps the child on timeout and returns 2. It echoes combined
output after reap, including partial output. The plain launch removes its
temporary log with the isolated replay directory.

The normal native Intel CI replay adds `--evidence-dir` for an attempt-specific
artifact. It stores the pre-launch executable and build receipt, the raw bytes
written by the process, and a separate exit and timeout record. It reads
optional trace data only after reaping. A successful process also requires
an intact manifest. `python3 scripts/run-darwin-key-probe.py --self-test`
exercises the plain, comparison and Intel evidence paths with portable fixture
processes, including State-only output, duplicate or conflicting results,
a nonzero exit, a timeout with partial output and refusal of a mismatched binary.
A late-success control stalls any live trace read for four seconds while a
child would report success after three. The two-second fixture timeout must
win and preserve the partial output, trace and manifest.
These controls do not execute AppKit. The retained output can identify the exact
failing process in a new RISK-022 recurrence. The native Intel evidence run
also retains bounded observations from the same-window replay. They record
posting, callback entry, the text field lifetime check, insertion, completion
publication, and the existing wait and pump stages. Monotonic and thread CPU
times describe the observed intervals. The optional `appkit-pump.bin` is
listed in the attempt manifest when readable. The recorder preserves a
bounded prefix of complete records, including on process timeout. The
dropped-record count identifies incomplete coverage. Missing or unreadable
observations are advisory. The launcher retains the original process and
evidence verdicts. Elapsed time alone leaves blocking, scheduling and
source handling unresolved. The completion assertion retains its
three-second wait. [Trace format](../../tests/appkit_pump_trace.h)
[RISK-022](../FUTURE_RISKS.md#risk-022---native-intel-appkit-callback-completion-failure)

For the owner-authorized Intel follow-up, inspect the manifest and process
result before interpreting the observations. Keep older AKTPUMP2 captures
with their original schema. AKTPUMP3 retains the 32-byte little-endian
header and event layouts, points 1-19 and existing order. The two clocks
are Darwin `CLOCK_MONOTONIC_RAW` and thread CPU in ns (all ones if missing).
Of 32,768 slots, activity records may use at most 16,384. Count and drops
bound interpretation even if the child was killed. For each traced text
wait, CF begin value 1 means the default-mode observer was installed.
Point 20 records activity (low 32 bits) and observed nesting (high 32 bits)
inside the existing CF call. Entry increments depth before recording and
exit decrements afterwards. Compare entry, timer/source preparation,
before/after waiting and exit with callback markers and the CF result.
A handled source does not identify the source or imply JUCE delivery.
A wait phase is not a measurement of time asleep.

AKTPUMP4 samples the same test-thread CPU clock at the existing
`nextEventMatchingMask` and `sendEvent` endpoints (points 8-11).
V2 and V3 do not measure that CPU time. V4 retains the V3 layout, CF
phases and event order. Dequeue result 0 means no event and 1 means an
event was returned. Durations include any nested callback. Do not add
callback time to the enclosing interval or treat elapsed time minus CPU
as a scheduler diagnosis. Neither the 3,000 ms wait nor the 120 s parent
watchdog uses these samples.

The [e46af701 Intel capture](https://github.com/skyRolly/Anamorph/actions/runs/51604989341/job/159502811793)
also included live thread samples in `result.json` under `first_wait`. A
synchronous query could block across the watchdog deadline and allow a late
success. The launcher no longer takes those samples. The retained phase and
CPU records alone cannot distinguish blocking from descheduling.

For offline analysis of a verified, extracted Intel attempt, run the portable
controls before reading its committed prefix. The reader opens only
`result.json` and `appkit-pump.bin`. Verify the ZIP digest against GitHub
and the payloads against the attempt's `SHA256SUMS` separately.

```sh
python3 tests/appkit_pump_reader_tests.py
python3 scripts/read-appkit-pump.py /path/to/verified-attempt
```

The JSON keeps the launcher result separate from the trace. The reader's
exit status describes decoding only. A missing or invalid trace gives
`trace_error` and exit 2 without changing the recorded result. Compare each
case's post and wait values, last callback marker and open spans with the
ordered events. Null means unavailable. A nonzero tail is outside the
committed prefix. Drops, unknown records and partial spans limit conclusions
about missing stages. V2 used a steady clock and had no phase observer.
V3 and V4 distinguish an installed observer with no recorded activities
from an unavailable observer. For paired events, `elapsed_ns` uses the
trace clock. `thread_cpu_ns` requires both CPU timestamps for that span.
A missing endpoint leaves the other spans independent. In an otherwise
readable V3 or V4 CF bracket, a backwards CPU sample identifies the
previous known sample with `cpu_clock_backwards_from`. The reader omits the
affected CPU duration and retains the raw samples and elapsed intervals.
Reversed CF or V4 AppKit CPU endpoints reject the trace. The pump checks its
deadline between iterations. `observed_excess_ns` measures
elapsed wait time above three seconds without rejudging completion.

For an unpatched comparison, configure `ANAMORPH_JUCE_PATH` with a clean
disposable JUCE checkout at an explicit alternative revision, build
`AnamorphStateTests`, and pass `--comparison` to the same launcher. It
checks keyboard refusal, mouse Save, and Escape in that build.

On Windows, run the Release State executable in an interactive session:

```powershell
& .\build\AnamorphStateTests_artefacts\Release\AnamorphStateTests.exe --editor-windows-return-key-probe
```

The isolated fixture verifies that its own HWND owns native focus before
replay. Exit 77 identifies the unavailable focus prerequisite. The
controlled replay covers both physical confirmation identities, the
queued release and distinct press, and the host-offer path with a
pending character. The observer crosses both posted Save boundaries and
checks the written preset and metadata.

On the regular Windows CI step the probe must exit zero and write exactly
one complete Win32 replay result to stdout with a positive check count and
zero failures. The [launcher controls](../../tests/windows_self_test_launch_tests.py)
preserve its native status and test empty, truncated, repeated and unrelated
results. In particular, successful custody regressions cannot stand in for
the replay. Exit 77 remains a failed prerequisite. If the replay cannot
start, the fixture requires the original WinError 5 and no replay event.

The separate Windows custody step runs
`--editor-windows-custody-probe <route> <key>` with the overlay's test-only
trace enabled. `scripts/run-windows-custody-tests.py` runs each route in
its own process for both `main` and `keypad`. It records the executable
hash and checks the completion marker for each case. In CI,
`--build-receipt` binds that hash to the built revision. A manual run
without the receipt records the invocation checkout and leaves the
binary's built revision unset. The filtered-removal controls exercise
the original flagged removal independently of the exact `PM_REMOVE`
host path.

The test exits with code 76 if native key-up cleanup cannot be proved.
The fixture only attempts recovery in an owned foreground window. Both
replay drivers stop on unproved cleanup, including a timeout or unexpected
process exit. Reset the test session before another native run. An
omission needs its expected assertion with cleanup complete.

Record the existing VST3 hook's actual removal and the known JUCE
`GetMessage` pump as separate ingress routes.
A direct host-offer call or a constructed WndProc message can exercise
its own behavior and cannot substitute for either queue witness. Record
the original message, removal flags, reported keyboard origin, receiving
HWND, native focus and retrieval or dispatch order. Verify both physical
keys in the focus-retarget case. Require the same tagged release to reach
the new focused peer after transfer before claiming custody. A release
still addressed to the former peer has no such authority. An older release
must preserve a newer down or repeat. Equal-time or unproved routing
must preserve custody. The next eligible fresh press must save once
with the preceding typed text. Run the ordered state controls for equal
ticks, the age bound, rejection of a prior-era message and recovery by
a valid later message after wrap separately from native routing.

Keep controlled input injection, installed host-hook execution and a
physical keyboard in a named host as separate results. Include only
executed schedules in the receipt.

For native DAW validation, open the final AU or VST3 in a disposable project
with two instances. In each editor mode, try both Enter keys after opening,
Tabbing, clicking each action category, closing About or Settings, and
confirming or cancelling a menu. The editor should stay idle. Then try both
Enter keys while a knob number, Multiband frequency, Preset menu,
Oversampling menu or Save Preset name is active. Verify a single edit,
selection or save, followed by no effect from repeats. Hold each key to select
Save Preset in the open menu. The name field should stay open through repeat and
submit only after a fresh confirmation or mouse activation of Save. With
a seeded user name this must stop at the question. Check Escape, Tab,
arrow navigation, Ctrl+Shift+Space on a focused button, Alt/Option+Down on a focused
dropdown, the host's transport shortcut, and the platform screen
reader's explicit press action. Close and reopen while an editor or menu is
active. This host dispatch and assistive-device validation remains a manual gate.

## Gaps in the automated coverage (known, deliberate)

**Current surface reconciliation — 2026-11-06 (Asia/Shanghai).** The harness now directly delivers component mouse/Wheel/drag/key and TextEditor events (`tests/state_tests.cpp:7-10`); the B2 tests execute real value/gesture/history/reopening paths (`tests/knob_lifetime_tests.h:125-179`). State154–158 and the selected displayed popup probe also provide specific callback surfaces. A blanket claim that all GUI interaction or lifetime has no automated surface is obsolete; B2 uses ordinary regression tests, not ADR-0025's exception.

The older four-part disclosures below are retained as **historical absence rationales**, with their old header references bound to the pre-correction source snapshot. They do not justify omitting a test for a path today's harness reaches. Exact native modal-pointer/focus delivery, vblank arrival, visual/menu-rendering and hover contracts are not all established by the newer component tests. Their remaining coverage must be assessed per behavior before any future exception is invoked; neither the header update nor B2 marks those gaps closed. The original human visual attestations retain only their recorded scope.

Things the gates above do **not** do. All are recorded so nobody assumes coverage that
doesn't exist. One entry — automated AU validation — is now **closed** and kept struck through
rather than deleted, because a gap that was real and is now covered is worth being able to find.

- **ADR-0057's memory ordering is reasoned, not observed, on weakly ordered hardware** (2026-09-27). The
  bulk-swap handshake is correct only with a RELEASE completion, ACQUIRE takes and `seq_cst` (acquire or
  stronger) parameter loads in `toEngine` (ADR-0057, Claims 1–4 and preconditions 1–5). x86-64 is TSO and
  every read-modify-write there is a locked instruction, so no x86-64 run can show a relaxed order failing.
  What covers it: the logic with the orders removed (Test 75, State tests 139 and 140, the negative controls);
  State test 139 (F2) as a ThreadSanitizer witness of the release / acquire edge (the relaxed-orders control
  is reported as a race there); `check-realtime.py` rejecting a relaxed or consume load in `toEngine`;
  disassembly of an AArch64 cross-build (`completeBulkApply` → `CASL` / `LDXR`+`STLXR`, `takeRequestWord` →
  `SWPA` / `LDAXR`+`STXR`, 36 `LDAR` for `toEngine`'s 36 loads); and CI's native arm64 macOS run of both
  suites. None of these can exhibit a weak-ordering reordering on demand: the suites passing on arm64 is
  evidence the protocol's logic holds there, not proof its ordering is exercised.

- **Former gap: the `FrameClock` tick had no headless test.** Revisited 2026-11-08:
  State 158 drives `SpectrumImager::advanceFrame(dt)`, the production visible-frame
  body, including a stale held-solo promotion and its live control. The display/hold
  body no longer needs the exception; native vblank delivery and visibility remain
  outside that deterministic surface. The original disclosures below are historical.
  A **`TESTING_POLICY` rule-1 exception under
  ADR-0025**, invoked by ADR-0043 for the held-solo audition. Its four required disclosures:

  1. *Why no reliable test exists.* The promotion lives in `SpectrumImager::tick (double)`, which is
     private (`src/gui/SpectrumImager.h:66`) and is driven only by `juce::VBlankAttachment`
     (`FrameClock::start`, `src/gui/FrameClock.h:44-58`). The suite constructs the editor but never
     shows it ([pre-correction harness-header snapshot](https://github.com/skyRolly/Anamorph/blob/2b256e90adab35077fa5906419743ee6a69c606e/tests/state_tests.cpp#L6-L11): "no peer, no message loop, no interaction"), and a
     component with no peer receives no vblank, so nothing in the harness can make a tick happen. No
     existing test drives one. **Corrected 2026-09-08 (ADR-0044's round), because the original
     disclosure understated the depth:** the vblank is not the only obstacle. `tick` opens with
     `if (! isShowing()) { wasShowing = false; return; }`, and `isShowing()` requires a peer, so
     even a PUBLIC `tick (dt)` called directly from the suite would return at that line without ever
     reaching the guard. Making `tick` public — the obvious first idea — is therefore not sufficient
     on its own, which is why item 4 names a shown editor rather than a visibility change.
  2. *What replaced it.* A source-level proof plus the two sibling consumers. The promotion is the
     third reader of `soloPressBand`, a band index by POSITION; the other two — `mouseDrag`
     (`SpectrumImager.cpp:2044`) and `mouseUp` (`:2107`) — already ask `gestureIsStale()` before
     acting on it and cancel through `cancelActiveDrag()`. The fix is the same call in the same
     place, so the behaviour it produces is the behaviour those two are tested for. What is not
     covered is only the TRIGGER: that a tick, rather than a mouse event, is what notices.
  3. *Where the gap is tracked.* Here, and cross-referenced from ADR-0043 and
     `worklogs/SPECTRUMIMAGER_REMAINING_OWNERSHIP_AUDIT_0.9.8.md` §12.
  4. *Whether infrastructure could close it.* **Yes, concretely, and it is a harness change on its
     own merits.** A test seam that lets the suite step one frame — either a public
     `FrameClock::fire (double dt)` for tests or a shown editor with a driven message loop — would
     reach this and every other per-frame behaviour (the eases, the display glide, the idle gates),
     none of which has coverage today. It was not done in this change because adding a production
     seam to test a one-line guard inverts the cost, and because a driven-message-loop harness is
     the same infrastructure the GUI-lifetime entry below is waiting on. Per ADR-0025 §5 this entry
     is revisited when that harness lands. **Re-examined 2026-09-08** on maintainer instruction, and
     the disposition is unchanged with the options recorded: (a) making `tick` public is
     insufficient (see item 1); (b) splitting the hold promotion into its own public method is the
     smallest change that yields real coverage, and is a production seam existing only for the test
     — the maintainer's call, not a review round's; (c) showing the editor (`addToDesktop`) changes
     the harness's contract on all three CI platforms for one guard. (b) is what ADR-0025 §5's
     "what would close it" now names.

- **GUI-lifetime defects have no headless test.** This is a **`TESTING_POLICY` rule-1 exception
  under ADR-0025**, and this entry is the register that ADR names. Its four required disclosures:

  1. *Why no reliable test exists.* The Level-2/3 surface is two console targets
     (`scripts/run-tests.sh`), and [pre-correction harness-header snapshot](https://github.com/skyRolly/Anamorph/blob/2b256e90adab35077fa5906419743ee6a69c606e/tests/state_tests.cpp#L6-L11) records that it constructs and
     destroys the editor but never SHOWS it — "no peer, no message loop, no interaction". A defect
     that exists only while a
     **modal child is open and its owner is destroyed** — the 0.9.2 preset drop-down crash,
     **INC-010** — has no object to act on there. Level 4 does open and close the editor, but
     pluginval drives a host we do not control and never opens a menu first.
  2. *What replaced it.* The fix removes the lifetime rather than the symptom: a menu given
     `withParentComponent` is a child component, so `ModalComponentManager`'s
     `ComponentMovementWatcher` cancels it with result 0 on the owner's destruction **or hide**, and
     it has no independent lifetime left to get wrong. The remaining asynchronous window is closed by
     a `SafePointer`. Every other async/modal callback in the editor was audited for the same shape;
     the "Load Preset…" file chooser was the only other one, and it got the same guard. The
     mechanism was re-derived from the pinned JUCE source rather than assumed — see INC-010.
  3. *Where the gap is tracked.* Here, and cross-referenced from `POSTMORTEMS.md` INC-010.
  4. *Whether infrastructure could close it.* **Partly, and concretely.** The *structural* half —
     "is the menu a child of the editor" — becomes assertable the moment the harness instantiates an
     editor, which the sibling plug-in Anabasis already does in its own suite on all three CI
     runners. That is a harness change to prove on the Windows and macOS runners on its own merits,
     not to fold into a crash fix. The *behavioural* half — destroy the owner while the menu is
     modal and then click an item — needs a driven message loop and remains out of reach. Per
     ADR-0025 §5 this entry is revisited when that harness lands, not left standing.

- **Editor interaction defects have no headless test either.** A second
  **`TESTING_POLICY` rule-1 exception under ADR-0025**, covering **all six** 0.9.3 GUI fixes.
  Enumerated in full rather than leaving any to be inferred, because ADR-0025 §3 makes the four
  disclosures mandatory *per invocation* and every one of the six ships without a regression test:

  1. the Multiband add-split preview line stalling under a moving pointer;
  2. the unified pop-up dismissal shield — a dismissing click must close the pop-up and touch nothing
     underneath (Settings drop-downs, the Save Preset text menu, the preset menu);
  3. **pop-up lifetime** — a drop-down must not outlive the editor being hidden, destroyed or sent to
     the background, and cancelling one must neither pull the host window back to the front nor apply
     a half-typed inline edit;
  4. menu width measured from the item text (it clipped *Select All*);
  5. disabled menu items drawn dimmed;
  6. **Tooltips off meaning off** — gated at the source through the virtual `getTipFor`.

  The same four disclosures apply to all six:

  1. *Why no reliable test exists.* They need things the two console targets do not have — a real
     vblank tick plus pointer motion over a settled spectrum for the first, JUCE's modal machinery
     delivering a real mouse-down for the shield, and a rasteriser plus a font for the menu-width and
     disabled-item rendering. The editor is constructed but never shown
     ([pre-correction harness-header snapshot](https://github.com/skyRolly/Anamorph/blob/2b256e90adab35077fa5906419743ee6a69c606e/tests/state_tests.cpp#L6-L11)), and neither suite has a pointer or a display.
  2. *What replaced it.* Every root cause was traced to specific lines — our own S2 repaint gate for
     the first, `juce_Component.cpp:2507-2544` and `juce_ModalComponentManager.cpp:81-89` in the
     pinned tree for the shield, and the mismatch between `getIdealPopupMenuItemSize` and
     `drawPopupMenuItem`'s own layout for the width. Where a GUI test would normally be the evidence,
     the shield's riskiest property is instead **proved from the source**: it cannot be raised in
     front of a menu, because `MenuWindow` sets `alwaysOnTop` (`juce_PopupMenu.cpp:380`) and
     `Component::toFront` on a non-always-on-top component inserts behind every always-on-top sibling
     (`juce_Component.cpp:914-922`). Conditions and reasoning in
     `worklogs/GUI_INTERACTION_FIXES_0.9.3.md`, plus a manual check per platform. That check was
     **performed and signed off by the maintainer on 2026-08-09 for the first two fixes** (the
     add-split preview line and the pop-up dismissal behaviour), discharging this disclosure for
     those. The later three — the shield's interception-only redesign, the two menu-rendering fixes
     and the Tooltips transition — carried a sign-off on the **problem reports and the required
     contract** rather than on a manual test of the implementation. The **visual** half of what was
     then still owed is now discharged: the maintainer **reviewed and approved it on 2026-08-11** —
     the equal-width Widen / Style-Focus row is confirmed **intentional**, the narrower Simple-mode
     Widen control is **accepted**, the current pop-up/menu width behaviour is **accepted**, and the
     remaining visual verification items are **approved** (recorded in
     `worklogs/GUI_INTERACTION_FIXES_0.9.3.md` §7 and §10). That sign-off covers the **visual/UI**
     items only: the behavioural per-platform checks in the same lists (a dismissing click reaching
     no control, pop-up lifetime across a hidden/closed/backgrounded window, the out-of-process host
     confirmation) and the **installer** checks in the fifth bullet below are **not** covered by it
     and remain owed. None of this touches the Level-5 *audio* audition or
     the compatibility checklist, which are separate and remain open (`HANDOVER.md` §Release Status).
  3. *Where the gap is tracked.* Here, alongside the INC-010 entry above, and referenced from
     **INC-011**'s Prevention field.
  4. *Whether infrastructure could close it.* **Yes, and it is the same infrastructure** the INC-010
     entry names: a harness that instantiates the editor and drives synthetic mouse events. All of
     these become assertable at that point — a hover move must dirty the frame, a click while a
     pop-up is open must reach the shield and no control, and a measured menu must fit its longest
     item. Revisited when that harness lands.

- **Hover occlusion under an open pop-up has no committed test.** A third
  **`TESTING_POLICY` rule-1 exception under ADR-0025**, for the 0.9.4 fix that stops a control
  covered by a drop-down reporting itself hovered (`cursorIsOverOpenPopup()`). The four disclosures,
  written fresh per ADR-0025 §3 rather than deferred to the entry above:

  1. *Why no reliable regression test exists.* It would have to live on the Level-2/3 surface, and
     that surface has no pointer and nothing on screen: [pre-correction harness-header snapshot](https://github.com/skyRolly/Anamorph/blob/2b256e90adab35077fa5906419743ee6a69c606e/tests/state_tests.cpp#L6-L11) records that it
     "constructs and destroys the editor but never shows it", and the defect is
     a property of `Component::getMouseXYRelative()` — `getLocalPoint (nullptr,
     Desktop::getMousePositionFloat())` (`juce_Component.cpp:3233-3236`) — so reproducing it needs a
     **real OS cursor** over a **real menu window**, i.e. a display. Level 4 opens the editor but
     pluginval drives a host we do not control and never opens a menu, let alone positions a pointer
     inside one.
  2. *What verification was performed instead.* Not a structural argument — a **measurement**, on
     the running editor. A throw-away harness (not committed; see disclosure 4) linked the real
     `AnamorphAudioProcessor`, instantiated the editor into a window on an `xvfb` display, warped the
     real pointer with `Desktop::setMousePosition`, and read the eased `"hovA"` property the
     LookAndFeel actually paints from. With the pointer at the centre of an open combo list
     (menu `702,279 125×114`), the `Knob` underneath (`705,307 122×131`) read **0.990 before the fix
     and 0.000 after**, three runs each, same geometry and same probe point; the combo that owns the
     list read ~0.02 both ways, so the fix removes the false highlight without touching the true one.
     Dismissing the list with the pointer unmoved returned the knob to **0.990**, so nothing is left
     stuck dark. The preset-menu branch was **mutation-tested**: with the modal-child scan disabled
     and a preset library large enough to make the menu 690 px tall, the A/B control underneath read
     **0.990**; restored, **0.000** — so that branch is load-bearing, not defensive. The un-settle in
     `refreshPopupShield` was mutation-tested the same way (**1.000 → 0.022** with it, **0.990 →
     0.990** without).
  3. *Where the gap is tracked.* Here, and from `CHANGELOG.md` `[0.9.4]` and `HANDOVER.md`. The two
     defects the same measurement found were filed as **KI-024** (the Settings / About / Save-Preset
     overlays occlude identically — measured at hovA **0.990** behind an open Settings panel) and
     **KI-025** (the idle gate could seal on a still-lit control when the pointer left the editor
     inside one frame — measured **0.990**). **Both were fixed on 2026-08-19** and removed from
     `KNOWN_ISSUES.md` per its fixed-item rule. Those fixes ship under this same exception and for
     the same reason, and were verified the same way — the harness above, extended to every overlay,
     plus three mutation runs and a before/after idle-pass measurement.
  4. *Whether infrastructure could close it.* **Yes — and this fix narrows the standing claim above,
     which is worth recording rather than repeating.** The INC-010 and 0.9.3 entries both state that
     the *behavioural* half — a driven message loop with synthetic pointer input — "remains out of
     reach". Measured 2026-08-19, on Linux it is not: `xvfb` is already installed on the CI runner
     for pluginval, and the harness above drove the editor, opened menus and positioned the pointer
     with no repository change at all. What is still owed is making it a **committed** target — a
     CMake target, an `xvfb` wrapper in `run-tests.sh`, and the same thing proven on the Windows and
     macOS runners, where no equivalent virtual display is configured. That is a harness change to
     land on its own merits with its own CI evidence, exactly as the INC-010 entry says, and not to
     fold into a hover fix. Revisited when it lands; at that point this entry and the two above are
     closed together, because the same harness reaches all three.

- ~~**The AU is never validated automatically.**~~ **CLOSED.** The macOS job now runs the full
  pluginval gate against `Anamorph.component` as well as `Anamorph.vst3` — same strictness, both
  modes, ×3 each — so the build the native macOS AU host and GarageBand load passes the same format-conformance
  gate as the VST3. The registry problem this entry described is solved the way it predicted: an
  install step copies the bundle into `~/Library/Audio/Plug-Ins/Components/` and forces a
  refresh (`killall -9 AudioComponentRegistrar`) before validation, and
  `ANAMORPH_PLUGINVAL_BUNDLE` points the script at *that* copy rather than at the build tree.
  **Ordering:** the AU (and VST3) gates run **after** the packaging step, against
  `dist/Anamorph-macOS/` — the stripped, ad-hoc-signed tree the artifact is uploaded from — so the
  validated bytes are the shipped bytes. The stripped-but-unsigned state this entry warned about
  never arises, because `package` signs *after* it strips and the gate runs after both. The
  installed copy is removed again once the AU gates have reported, so reproducing these steps by
  hand does not leave a plug-in behind in your real `~/Library`. One thing this deliberately did
  **not** do, so the remaining scope is not overstated:
  - It uses **pluginval**, not Apple's `auval` (`auval -v aufx Anmr RTec`, matching the
    `PLUGIN_CODE` / `PLUGIN_MANUFACTURER_CODE` in `CMakeLists.txt:436-437`). pluginval hosts the AU
    through JUCE's `AudioUnitPluginFormat`, which is the same resolution path a JUCE-hosted DAW
    takes and the same test set the other two platforms are held to; `auval` is Apple's own
    conformance tool and tests things pluginval does not. Adding it is a further step, not a
    substitute for this one.
- **No frozen golden-audio reference exists.** `tests/fixtures/` holds a parameter-registry
  snapshot and three legacy session XMLs — metadata, not audio. The DSP suite pins *behavioural
  invariants* (exact nulls, click-freeness, spectral-spur and pitch bounds, cold-path bit-identity)
  rather than a stored waveform, which is deliberate: a golden audio file would freeze bit-exact
  output and collide with the Class-B numerical changes `DSP_POLICY.md` explicitly permits. The
  right tool for "did this change alter the sound" is the **twin dump** — build the engine before
  and after, run the same scenario matrix through both, compare hashes and reported latencies —
  which is what the JUCE 9 migration used across 32 scenarios
  (`worklogs/JUCE9_MIGRATION_0.8.13.md`). That harness has been **committed** since the
  2026-08-18 round as `tests/dsp_dump.cpp` (§"Proving a dependency bump is bit-identical" above)
  — this bullet said "session-local and not committed" for five rounds after that stopped being
  true (ER-TST-05); the method no longer needs re-creating per investigation.

- **The legacy twin dump hashes a fixed engaged steady-state matrix.** Each of the 32 scenarios applies one parameter set, calls
  `reset()` (which flushes any in-flight switch duck), and hashes 240 settled blocks — so the
  compared surface includes the continuous-smoother glides, the M/S conditioning loop, and all
  four algorithm modules engaged, but **excludes** the switch-duck/adopt machinery, the Bypass
  and Multiband-Enable crossfades and their off paths, M/S solo, `SoloMonitor`'s band-pass, the
  L/R-domain conditioning branch, the crossover glide, the full-wet idle path, and the NaN-heal
  pass — all first-party float code compiled under the same ISA flags. On GCC/Clang the
  contraction risk in those blind paths is closed binary-wide by ADR-0031's 0-FMA objdump
  census; on MSVC it rests on documented `/fp:precise` semantics plus the toolset ≥ 14.30
  assertion, not on measurement. ADR-0032 hedges with "for this instrument's coverage"; this
  entry is where that boundary is actually written down (ER-TST-02, 2026-08-31). Extending the
  matrix is now complemented by NR-011's separate five-scenario transition suite
  above. It exercises selected switch/Bypass/Mix/crossover/solo/band/reset/idle
  cycles, not every configuration or the host wrapper. The remaining M/S-solo,
  channel-conditioning and non-finite-heal combinations are outside that new
  differential set; existing behavioral tests and binary-wide contraction rules
  retain their separate scope. No whole-engine exhaustive bit-identity claim follows.

- **Installation coverage is platform-specific (reconciled 2026-10-25).** Merged Windows
  installer tests run on disposable hosted VMs. The combined candidate retains actual
  Linux entry-point/resource tests in private roots and the default-full macOS receipt
  and payload gate now on main. Optional selections/co-installation remain separately
  attributed artifact evidence. GUI/DAW appearance and genuine upgrades need their own
  evidence. **INC-012** is what that historical gap costs: bundle relocation is a
  property of Installer.app's behaviour, invisible in the archive, and every manual check until
  then had been a first install onto a machine with no prior copy — the one case it cannot affect.
  The checks that remain owed to a human:
  - **macOS `.pkg`, each format selected independently (VST3 / AU / app), four cases each:** fresh machine · over an
    existing install · after moving the installed item elsewhere · after deleting it. Each must end
    with the item present at the destination in
    `docs/procedures/PACKAGING.md` §"macOS reinstall behaviour", and a moved copy must be left
    where the user put it.
  - **Linux `install.sh`/`uninstall.sh`:** both modes, plus the failure paths (no `sudo` on
    `PATH`; a `sudo` the user cannot authenticate). *Verified 2026-08-11 on Linux against a stubbed
    payload* — default/`1`/unrecognised answers all install per-user with no elevation, `2` installs
    system-wide via `sudo`, missing `sudo` and denied elevation each exit 1 having installed
    nothing, root skips the prompt, and install→uninstall round-trips in both modes. The
    **replacement transaction** was verified the same way and to the same date, by injecting each
    failure rather than reading the code: failed staging, failed commit, `INT`/`TERM`/`HUP` delivered
    inside the swap window, `SIGKILL` in the window followed by recovery on the next run (including
    a next run that itself fails), staging location on a normal layout and on a `~/.vst3` symlinked
    to a second filesystem, uninstall after an interrupted install, and the coexistence warning —
    each against a control run of the previous script that ends with nothing installed. *Re-verified
    2026-08-20 against a stubbed payload* for the options and the staging guards brought over from
    the sibling product: `--help`, `--user`/`--system` non-interactively, both flags together and an
    unrecognised option each exiting 1, a repeated flag accepted, `--user` under root refused by
    both scripts; a `TERM` inside the copy and inside each of the two rename windows leaving either
    the previous plug-in or the new one in place with no scratch left behind; a symlinked and a
    foreign-owned candidate together stopping the run with both paths named and nothing installed;
    a group-writable candidate refused, left untouched and fallen through; a parked copy restored by
    the next install, reported rather than skipped when its directory is no longer usable, kept by a
    plain uninstall and removed only by `--discard-parked`; and a system-wide install as root
    naming the per-user copy it coexists with. `INT` was delivered as `TERM` because a job
    backgrounded by a non-interactive shell inherits `SIGINT` ignored — a property of the harness,
    not of the script, whose three signal traps are identical. What those
    runs do **not** cover, and a real machine must: that a DAW actually finds
    `~/.vst3/Anamorph.vst3` after a per-user install.
  - **Windows installer:** unchanged in 0.9.3 beyond the two 0.9.2 casing corrections.
  **Could infrastructure close it:** yes, and cheaply for macOS — `installer -pkg … -target /`
  on the runner, then assert the three destinations, re-run after `mv`-ing one away. That is the
  obvious follow-up if this class recurs.

## What cannot be verified headlessly

Audio **sound quality** and GUI/vectorscope **visual appearance** cannot be judged in a headless
sandbox. Load the built `.vst3` in a DAW (e.g. Reaper) on a machine with audio + display. A green
build + pluginval pass is "ready to audition," not final sign-off
(`docs/policies/TESTING_POLICY.md` Level 5).

## Product identity regression (ADR-0063)

Run `python3 scripts/check-product-identity.py --self-test` then the source check; after a
Release build add `--build-dir build --report build/product-identity.json`. Synthetic good/bad
source, generated Linux/Windows/macOS, AU/VST3 and expanded-package fixtures run the production
selection/parsing functions. Only Windows VERSIONINFO access is stubbed. Native CI checks the
actual artifacts independently. DAW recall/rescan after CFBundleIdentifier changes remains a
human validation gap; preserved independent codes do not certify every host.

The package identity self-test also covers productbuild normalization: six input references
and nine generated references can name the same three components. Named component directories
must own their exact receipt (VST3/.vst3, AU/.au, App/.app); choice IDs, their receipt references
and payload filenames must agree. All three receipt transpositions, duplicate/missing/unknown
components, wrong payloads/choices/outlines and malformed namespaces are rejected. Fixtures use
real component names, not numeric enumeration. A mutation disabling receipt ownership must fail
the self-test specifically on a swapped receipt. Native `build-pkg.sh` validates freshly expanded
metadata; retained CI metadata supplies a separate read-only check without installing receipts.

## Windows installer resource/ownership tests (ADR-0064)

Run `python3 scripts/check-installer-icon.py --self-test` and its source check, plus
`pwsh -NoProfile -File scripts/test-windows-installer.ps1 -SelfTest`. MAINICON fixtures use
the production validator with only the resource API stubbed; source/hash, optional-component,
missing/altered resource cases must fail. The snapshot suite checks 3 valid choices and 32
seeded failures through the same decision function used by native installation tests.
A separate temporary file fixture checks the selected payloads with identical, stale or
missing VST3 metadata and with both metadata copies missing. Standalone-only ignores
the unselected VST3. Every VST3 selection requires a byte match, including
`Contents/Resources/moduleinfo.json`. Run the portable fixture with `-SelfTest` only.

Native CI validates actual Setup/uninstaller resources and VST3-only, Standalone-only and both
installs, same-version reinstall, registry icon paths, native copies, shortcuts, System
attribution, safe uninstall and unrelated sentinel preservation. Only a fresh GitHub-hosted
Windows VM is permitted. The existing GetVst3Dir/custom destination UI is unchanged; chooser
interaction, shell DPI/cache display and real DAW appearance remain manual validation gaps.

The native harness reads the existing disabled-page/default-group directives: Inno 6.7.1
ignores /GROUP with DisableProgramGroupPage=yes. It requires the product menu group to be
absent before use on the disposable VM, then inspects its real shortcut targets. One good/two
bad source fixtures reject unreviewed menu configuration changes. Failed native snapshots and
setup-log tails are retained for diagnosis; missing shortcuts still fail the gate.

## Linux VST3 installer and legacy preservation regression

The corrected 0.10.0 candidate uses `scripts/check-linux-package.py --self-test`
before source/staged checks. It rejects desktop/AppStream payloads, extra archive
members, altered scripts and modes other than `0755` on `install.sh`, `uninstall.sh`,
portable `Anamorph` and the VST3 module. Its self-test independently changes each
executable to `0644`, requires rejection for that file's mode and restores a valid
stage before the next case. The real installer sets the installed VST3 module
executable before publication. Old desktop publication, GIO/icon lookup and
replaceable-helper snapshot tests are retired with that feature.

```sh
python3 scripts/check-linux-package.py --self-test
python3 scripts/check-linux-package.py
python3 tests/linux_install_native_plan_tests.py
python3 tests/linux_install_tests.py
# Against an already staged native Linux customer tree:
python3 scripts/check-linux-package.py --staged-dir dist/Anamorph-Linux
python3 tests/linux_install_tests.py --staged-dir dist/Anamorph-Linux
```

The R2 source check compares the script, approved text digest and the
first text block in `EULA.md`. The private terminal in
`tests/linux_install_terminal.py` answers only after the script prints the
prompt. Check the complete terms before that prompt, interactive accepts,
decline on Enter and EOF, pipe and split-terminal refusal, changed text,
preserved files and removal without agreement. A refusal sentinel traps
premature sudo. Only the separate real-sudo cases exercise elevation.
The fixture runs inside the original private roots with the existing
outer timeouts. It tests the script, not physical presence or legal assent.

Local behavior tests invoke actual scripts inside Bubblewrap private roots with no
live-path fallback. They cover fresh/repeat/upgrade/remove, both modes, portable-only
Standalone, missing optional app payload, writable icon parents without chmod/chown,
preservation of owned legacy resources and Standalone copies, malformed/missing receipts,
modified/link/unowned resources and unknown journals, unrelated file/settings
preservation, parked bundles, failed/killed swaps and recovery, destination links,
XDG roots and clean ZIP extraction. Private mutants that reintroduce legacy deletion
must violate the same resource preservation assertion. Test logs stay outside tracked files.

The installer suite also exercises empty, textual, short, truncated,
wrong-architecture and directory payloads, including a copy fault after
reading a good source. Each refusal must preserve the installed module,
then an intact install must succeed. The system case starts with private
extraction permissions and checks the installed paths and original modes
separately. Occupied probes must survive install and removal in both modes,
including with a parked copy. A subsequent empty probe must permit recovery.
These cases are required in the hosted suite too.

The `inaccessible-parent` case sets an icon parent to mode `000` and requires a
retained icon and ownership receipt without legacy cleanup warnings, and successful VST3
removal without changing the inaccessible parent's permissions.

The native gate runs the same mandatory cases plus real per-operation sudo and
system killed-swap recovery on the disposable hosted VM in private mount/PID/network
roots with actual root/ordinary identities. No user namespace, metadata mock,
substituted interpreter or host security-setting change supplies this evidence.
Archive upload requires the complete successful native result. Plan/coverage tests
remain nonprivileged and prove executor planning, private writable mounts, fixed
PATH, case omission/empty-verifier rejection and incomplete report ineligibility.

The optional `--legacy-archive` local check can exercise preservation of the exact earlier
0.10.0 Standalone from a digest-verified downloaded archive. All old executables,
desktop resources and incomplete/unknown legacy journals are left untouched.
No GUI/DAW, power-loss or concurrent same-root operation guarantee is implied.
The following dated desktop-era records remain historical, not current procedures.

## Real Linux private-root gate (2026-10-25)

On a fresh disposable GitHub-hosted Linux VM with the normal build dependencies,
Bubblewrap, sudo, desktop-file-utils and GTK Python introspection, run:

```sh
sudo -n --preserve-env=GITHUB_ACTIONS,RUNNER_ENVIRONMENT,RUNNER_OS,GITHUB_REPOSITORY \
  python3 tests/linux_desktop_native_tests.py \
  --staged-dir dist/Anamorph-Linux --report build/linux-desktop-install.json
```

The driver refuses other hosts and uses actual UIDs in private mount/PID/network
roots, rather than user namespaces or modeled ownership. Root-owned read-only test
utility overlays retain the real utility at `/native-real`, preserving production
PATH and the pinned helper. The real shell is never replaced. Observation at the
helper's dirname call measures its protected input and shell argv, including the
original asset directory as argument four. Failure/SIGKILL cuts assert they were
reached before retry/uninstall; normal signal cuts verify cleanup and status.
The source recorder runs separately as an ordinary user. No live host environment
may be spoofed and no kernel/security settings are changed. A failing native report
keeps customer eligibility false. See the dated normal-validation worklog.

## Native installed-receipt smoke test

`scripts/test-macos-receipts.py --self-test` exercises the installed-metadata parser,
payload comparison, receipt ownership, separation and environment guards. The macOS
packaging job runs it before `--package <actual.pkg> --staged-dir <validated tree>`.
Only this repository's disposable GitHub-hosted macOS VM may install. Existing product
receipts or system bundles cause refusal; no receipt is forgotten and no plug-in folder
is deleted. The real installer targets `/`; VM disposal is cleanup.

The gate reads real `pkgutil --pkgs`, `--pkg-info`, `--pkg-info-plist` and `--files`, checks
the three canonical `.vst3`/`.au`/`.app` IDs, versions, volume, installation locations,
component-owned file paths, installed bundle IDs/AU codes, and exact installed versus
staged payload bytes. Pre-existing receipt IDs remain present; sibling receipt metadata/file lists and
any sibling payload hashes must be unchanged. An empty sibling snapshot does not prove both products were co-installed.
The installed-receipts artifact retains JSON, installer log and raw receipt metadata.
PKG upload requires this gate. The smoke test covers default full installation; choice
combinations, broader upgrades, Finder/Dock and real DAW recall remain separate tests.
Linux self-tests are parser evidence, never a native installation pass.


Review-closure enforcement (2026-10-24): native `install-location` fixtures are
under `scripts/fixtures/macos-receipts`; the alternative `location` field is rejected.
Ownership covers all payload files and symlinks, not just plist/executable. Resource,
signature and symlink omission regressions leave both trees identical; bypass mutants
must fail specifically on missing receipt ownership. Content equality remains independent.

`receipt_liveness` explicitly gates native installation and PKG upload. Run
`python3 scripts/test-macos-receipt-gates.py` for production-condition fault replay,
including `!cancelled()` overriding implicit success. Failed/skipped liveness runs no
installer and yields no PKG; failed installation yields retained diagnostics and no PKG.
The separate bundle ZIP keeps its existing independent gate; this changes no release policy.
Raw native evidence also retains host/head/package digest and actual choice XML.

The TSan lane uses the disposable `ubuntu-22.04` runner image and checks its
existing shadow-memory capability before the unchanged canary and tests. It never
lowers ASLR entropy. An incompatible runner fails visibly; selecting this test-only
image changes no shipping compiler, dependency pin or product artifact.


Optional native macOS integration review consumes independently identified finished
package/staged artifacts through the direct Build manual input `integration-review`.
The JSON manifest names each product's repository, run ID, exact artifact head and
independently measured PKG SHA-256. Its default is empty; reusable Build calls define
no input and Release passes none. Normal validation always retains its full gates.
Seven selection jobs per product use separate fresh hosted Macs, measured choice
IDs and a selection-aware expected receipt/bundle set. The production default-full
exact-three assertion is unchanged. The Anamorph manual review also runs both real
two-product installation orders on separate clean Macs, requiring all six receipts
and preservation of the first product's metadata, listings and installed hashes.
These optional evidence consumers introduce no sibling build dependency, no live
host guard spoof and no receipt forgetting or pre-existing product deletion.
`python3 scripts/test-macos-integration-review.py --self-test` exercises pure fixture
validation only; native installs require the real disposable host guard and actual
identified artifacts. Archive digests are checked against GitHub metadata, and PKG
bytes against the independent manifest digest, before native installation.

The test-only TSan job uses Ubuntu 24.04 container userspace on the Ubuntu 22.04
host so the existing dependency setup and pinned Clang build use the proven package
set. A read-only host capability check precedes setup and retains its actual value.
Both the sanitizer canary and all state probes/suppression checks remain mandatory;
no kernel setting or container security profile is changed. The first Jammy-native
attempt failed during dependency setup; its exact package error was unavailable
through the permitted GitHub read tools, so no specific cause is asserted.

The first real native-gate attempt exhausted the former 40-minute Linux job
budget without a completed report or customer upload. Its observer launched Python
for every dirname call; the test overlay now filters snapshot paths in shell before
starting observation. Atomic per-operation progress remains explicitly incomplete
and ineligible until the full suite finishes. Each test-owned subprocess is bounded
at 45 seconds, the native driver at 30 minutes, and the Linux build/test job at
60 minutes. No cut or ownership/runtime claim is inferred from the timed-out run.

The containerized TSan run at head
ace86aeccf548904aa48bf14dc77d0822b468a6d reached the liveness canary, which
failed. That retained result is red; passing the entropy precheck is not sanitizer certification. Fresh
test-owned canary output/exit status is retained as structured diagnostic evidence
alongside the host capability artifact. The binary, compiler flags, required race
message, probes and suppression checks are unchanged; no failure is suppressed.

The obsolete publication-only helper review workflow is retired. The ordinary-UID
12-test capture harness remains in normal source-lint, separate from real native
installation evidence. No event-containment prerequisite remains for normal CI.

Normal source-lint also restores the existing ordinary-user entry-point reliability
selector in private user/mount namespaces on Ubuntu 22.04, with its test-only tools.
It uses no hosted-namespace-permission flag and changes no kernel/security setting;
an unavailable namespace capability fails. The four user smoke cases plus all-ten
receiptless checks and bounded user cleanup cuts remain a subset, separate from the
mandatory staged real-root gate. The 12-test recorder remains an ordinary process
and still never elevates or interprets its inert fixture helper bytes.

The second native attempt completed with diagnostic failures: Bubblewrap rejected
ordinary UID selection without a user namespace. Already-root observations and
31 reached system cleanup cuts were retained, but no full gate or customer upload
was certified. The native driver now creates VM-private mount/PID/network roots
with unshare/chroot and uses real setpriv UID transitions. It retains a dedicated
namespace init and real setuid sudo; no user namespace or interpreter recorder is
used. Host runtime files are read-only, product writes remain task-private, and
mount capabilities are dropped before the installer runs. Signal targeting walks
only the bounded test-owned ancestry and verifies the pinned literal bootstrap.
The existing customer priv() maps errors to 1; separate execution of its exact
embedded bootstrap verifies 130/143/129 signal status and snapshot cleanup. No
production helper, digest, PATH or permission/failure contract was changed.

Native namespace setup verifies distinct mount/PID/network namespaces before any
mount operation and retains the original user namespace. The task-owned root is
entered before forking the installer; a dedicated init reaps only its descendants.
A one-time real UID/sudo capability preflight stops the native suite if the VM
cannot provide this isolation. Trusted project code and test instrumentation run
inside a disposable VM; the test root is not claimed to contain hostile root code.
Source-lint's ordinary namespace probe also fails before its unit selection when
that separate capability is unavailable. Its 20-minute job budget covers the
bounded existing user reliability cases and dependency setup.

The ordinary native-plan recorder checks production executor selection, real-UID
plan fields, implicit-root/uninstall arguments, fixed PATH and task-private writable
mounts. Its four tests execute no namespace, sudo, interpreter or fixture contents.
Planned UID 0 is data only; these tests cannot replace native filesystem evidence.
The original 12-test protected-helper recorder remains separate and unchanged.

The routing fixtures use the real open/synchronize PR merge ref
`refs/pull/N/merge`, while retaining the independent head branch field. Direct Build
and inherited Release manual contexts retain their exact shared branch event/ref.

The native private root preserves the complete read-only /usr runtime, including
sudo/GIO libexec helpers, while shadowing product destinations with task-owned
writable mounts. The recording plan regression checks this runtime completeness.


TSan workspace correction (2026-10-25): artifact 12580933816 at head
632d8917a1c1435e65fd82456fa1c24bebe3719f records exit 66 because the container
could not read the suppression file at the host workspace path. Resolve the
suppression file from the checked-out container working directory and export the
same sanitizer flags before the unchanged canary/probes. The production environment
body is exercised in an inert private directory containing spaces with an invalid
host workspace path. The fixture checks the exact option order and the full
physical checkout path from `pwd -P`, also via a directory symlink where
available. Positive, same-name wrong-directory and reordered-option controls
run before the command. The fixture runs no sanitizer, compiler, installer or privileged
operation. Keep the real canary mandatory and retain its output/options; this
fixture does not establish sanitizer liveness. No suppression rule, compiler pin,
container security profile or kernel setting changes.


Native installed-resource evidence (2026-10-25): push run 40147299614 at head
0a667695aa1684eef07c0bd085dc3d39c3a78c73 completed all 29 native tests with zero
failures/errors. Artifact 12582266259 has ZIP SHA-256
d16c68c3284ea57e6632bb91d475622a23e2e35c91687dd7f22150ed0b035830.
The genuine ordinary UID/sudo/root preflight returned 1001/0/0. There were 317 real
protected snapshot observations (root UID/GID, 0700 directory, 0600 single-link
file, pinned helper bytes and original assets argument), 93 reached cleanup cuts
(62 user, 31 system) and six TERM/HUP/INT signal cases. The exact embedded
bootstrap preserves signal status; the existing customer priv() maps failures to 1.
Actual customer artifact 12582391207 has ZIP SHA-256
c75b84fa50c4bef01ed0a082b54c62dcbb8a2c8f9fd727032ccc3c56e9942103; all 19
entries match that native run's staged hashes and modes (four 0755, fifteen 0644).
This supersedes earlier pending runtime statements for this tested head and bounded
contract only. It is not a distinct-principal exploit demonstration, GUI/DAW
certification, release approval or evidence for a later changed candidate. The
final-head normal checks remain required after the separate TSan workspace fix.


Release tag fixture reconciliation (2026-10-25): Anamorph's Accepted ADR-0059 uses
bare version tags. The routing fixture now derives its representative tag from the
production Release push trigger and CMake version, rather than assuming the sibling
product's prefix. This corrects the fixture, changes no Release trigger or product
version, and creates no tag/release. Both review-branch dispatch collisions and the
actual bare-tag push/manual contexts remain covered by production-file checks.


### Review regression closure (2026-10-25)

`python3 scripts/test-workflow-routing.py --report <report.json>` now runs its
bounded self-test before production selection on every invocation. The same
production assertions accept a valid control and must specifically reject the
named-review-branch Release dispatch collision. Expression and needs controls
cover enabled/disabled jobs and failed/skipped prerequisites. A disabled verifier
cannot satisfy the negative control. No Release dispatch or tag is created.

The draft-argument fixture runs the creation body with a Bash function that
records arguments, a fixture-only `PATH` and no inherited startup settings.
The recorder works on a `noexec` temporary filesystem. Missing or repeated
invocations must fail. Keep this offline control separate from release jobs.

Native partial diagnostics now use actual unittest result callbacks and stopTest,
after cleanup callbacks, instead of a tearDown checkpoint. Ordinary in-process
fixtures cover body failure, setup error, cleanup error and incomplete execution.
Partial reports remain in_progress and archive-ineligible; only the complete
suite result determines final counts and eligibility. SIGKILL can prevent a final
checkpoint. The unchanged source report writer already creates an absent report
parent, verified by executing only its production writer AST. No redundant
workflow mkdir or customer helper change is needed. The real complete native gate
must run on this updated result implementation; recorder evidence cannot replace it.

The optional integration consumer authenticates run/head, artifact ZIP and PKG
bytes as before. Before installation, native `pkgutil --expand` supplies the
PackageInfo component identities/versions and Distribution references, checked
against staged Info.plist metadata. Receipt expectations come from that verified
component mapping, never installed receipts or a fixed current product version.
CFBundleShortVersionString identifies the marketing release used by build-pkg.sh;
CFBundleVersion identifies its build and can differ. Both fields must agree with
their corresponding native package declarations; they are not required to equal
each other. See Apple's [bundle version keys](https://developer.apple.com/library/archive/documentation/General/Reference/InfoPlistKeyReference/Articles/CoreFoundationKeys.html).
The supported `--self-test` covers current/alternate versions, metadata/receipt
mismatches, missing/duplicate/foreign components, Distribution reference failures
and distinct marketing/build strings, using inert files with no native/network call.
ZIP extraction requires a fresh empty private root, checks resolved containment,
and tests alternate spellings and archive link behavior. The reported spelling
escape remains unconfirmed; these fixtures are bounded evidence, not universal
safety proof. Existing ownership/content/location/selection/co-installation checks
and the production default-full exact-three gate remain unchanged.

## 2026-10-25 staged-merge reconciliation

The owner merged PR #174 as `04e6ed48acc3532a112ab8a6ea1fb969f4abc83b`. Its complete
tree matches the reviewed first-PR head; both parent commits and relevant feature
bytes were checked against actual main. ADR-0066 remains Accepted and its
implementation is now effective on main. ADR-0065 remains Accepted, but its
implementation on main still awaits PR #175; importing actual main into this
feature branch does not perform that second merge. Owner confirmation remains
2026-10-25 and is distinct from formal GitHub reviews. Earlier Proposed/pending
entries and exact-head runtime results remain historical evidence.

The combined workflow preserves normal push/PR/manual/reusable caller semantics,
same-run routing liveness, dependency/security provisioning and both native
installer gates. Optional artifact-derived package consumers retain their own
selection/co-installation contracts and independent package inputs. Current normal
CI and affected installer/archive gates must complete on this combined candidate;
previous outer-workflow results do not certify its changed workflow.

The Linux helper bytes and both literal pins remain unchanged, with durable
journal cleanup and refusal of all ten receiptless resource paths preserved.
The real native gate and staged-to-uploaded archive contract remain mandatory.
The imported macOS receipt gate retains native install-location, full ownership
and content equality, explicit liveness and default-full exact-three semantics.
Anamorph's real TSan environment fixture remains present and accurately described.

Only the relevant conflict hunks were resolved; independent platform sections and
Accepted ADR rows were combined. No whole workflow/document was selected with
ours/theirs. Shared workflow/documentation overlap is now resolved against actual
main. Product versions, JUCE pins, identities, approved art and DSP/state/GUI are
unchanged. No GitHub PR merge, tag/release or deployment is performed here.

## Actual combined-main reconciliation (2026-10-26)

ADR-0065 and its helper amendment are effective through actual PR #175 merge
`14bde706e2d121c9970cf00c757cb12d3178b9a5`; ADR-0066 was already effective
through #174. Owner acceptance confirmation remains 2026-10-25. Earlier dated
pending statements are historical. The actual main Build 40221042187 failed
x86_64 Rosetta DSP Test 61 (940 checks, one failure); cause is unconfirmed and
no check is waived. Native gate results and the separate old AU teardown keep
their own scopes. See `worklogs/2026-10-25-normal-validation.md` for evidence.


## Separate Rosetta scope diagnostic (2026-10-26)

`scripts/diagnose-rosetta-scope.py --self-test` exercises the production
selection/parser with inert command records in private directories. It compiles
or executes no fixture and uses no installer, network or synthetic native-host
guard. Controls reject a failed AVX2 execution after basic Rosetta success,
probe compile failure, direct timeout, missing/invalid/duplicate completion,
false assertions and mismatch evidence despite exit zero. Valid completion is
a positive control; no-op and old marker-only verifiers fail the negative
controls. Direct completion plus LLDB timeout remains an incomplete result.
These controls run in the normal source gate and are not native evidence.

The dispatch-only native route requires a genuine disposable hosted Apple
Silicon Mac and exact retained failing source. The ordinary-run count is zero;
the previous three invocations are consumed. The normal Build AVX2 program,
compiler selection, Haswell flags and AVX advertisement must succeed before
any focused executable. One direct focused run precedes a separately recorded
LLDB session, within 60/120-second per-stage caps and one shared 600-second
post-setup deadline including build and diagnostics. Missing prerequisites stop
later execution. Partial reports retain failures, signals, launch errors,
cleanup errors and observed surviving processes; no SIGKILL checkpoint is promised.

The unchanged single-threaded Test 61 variant captures each operand once and
records exact bits, comparison booleans, indices, addresses and FP state at its
first mismatch. Exact assertions, FP policy, ScopeBuffer, original tests and
shipping CMake targets remain unchanged. The requested debugger asks whether
translated launch now completes compared with direct execution, or captures a
mismatch trace; a timeout is not optional success or an established permission
denial. Original main 14bde706 run 40221042187/job 121252472086 remains 940
checks/one failure, before Rosetta StateTests. Bounded nonreproduction is not a
causal repair, original executable recovery or proof of complete symbols.


## Modern Linux capability measurement (2026-10-26)

The actual modern ordinary-user Bubblewrap probe failed to set its UID map.
Do not change host restrictions or report that capability as working. Pure
source checks and ordinary capture/plan fixtures run on `ubuntu-latest`; all
eight existing user reliability methods remain required in the existing real-UID
staged native gate, with its protected mount/PID/network roots. The shared legacy
selector is also checked against the real NativeCase suite. The same native
invocation proves an empty/omitted suite is rejected before running any case;
ordinary plan fixtures additionally reject a disabled/no-op coverage verifier.
These data-only plan controls do not certify root ownership or installation.

The first TSan probe did not reach the runtime because metadata needed Python
before setup installed it. The candidate fixes ordering, preserves complete
provisioning and records actual entropy/kernel/userspace before the pinned-runtime
seeded-race canary. A canary without a real race report fails before all four
probes x5, the full state suite and suppression liveness. No host security change,
compiler/JUCE pin change, assertion reduction or skipped success is permitted.
Native final-head and modern runtime outcomes remain separately required.


## Measured modern TSan result (2026-10-25)

The current command table requires the real pinned-runtime canary and forbids
host security changes. Run 40238250380/job 121304339740 at
771c42d90d07338245be0850bb6a5c48c0e5f7bc completed the canary, 20 probes,
5942-check suite and all four suppression entries on the observed latest 24.04 host. Exact image/runtime/artifact provenance and
limits are in `worklogs/2026-10-25-normal-validation.md`; this is not future 26.04,
32-bit entropy or Rosetta diagnosis evidence. Native/archive gates remain separate.


## Diagnostic process cleanup correction (2026-10-26)

`scripts/diagnose-rosetta-scope.py::cleanup_process` uses the PGID captured from
its own `Popen(start_new_session=True)`. TERM does not depend on a successful
census. An unconfirmed group/direct child after the bounded grace requires a
best-effort KILL even if another census fails. Reaping the leader alone cannot
prove the group empty. Signals, waits and each observation have isolated error
records; a disappeared target does not skip bounded reaping or final reporting.
A single cleanup deadline is reserved before launch and clamped to the existing
execution deadline. No observation can consume the time reserved for escalation.
Unknown group state or inspection/signal/reaping errors remain visible and
conservatively fail verification, even when the direct child was reaped.

The existing inert `--self-test` includes the real production command/cleanup
path with fake dependencies and a rejecting no-op cleanup control. The separate
`python3 tests/rosetta_cleanup_process_tests.py --report <private-report-path>`
runs at most three harmless standard-Python fixture cases under an ordinary
Linux UID, within 20 seconds total. Only the fixture's owned new-session PGID
is eligible for group signals. A process-local subreaper role in the
fixture harness adopts/reaps its own same-group orphan child and is restored; no
host security/permission setting changes. Independent bounded finally cleanup
protects against a broken tested implementation. Source-lint retains both
inert and process reports as Anamorph-POSIX-cleanup-validation. These tests
establish measured Linux same-group behavior, not complete macOS LLDB cleanup. The fixture's
child publishes readiness only after its parent has finished writing its identity.
`tests/rosetta_cleanup_handshake_tests.py` holds publication until the observer
acknowledges the old readiness boundary or the fixed child's gate; both a paused
observer and bounded missing-acknowledgement and observer-timeout paths are tested.
`tests/rosetta_cleanup_fault_tests.py` exercises absent, malformed, unreadable and
failed identity publication, leader exit before identity adoption, readiness and
observer timeouts, and failures of signal, reaping and observation. It demonstrates
the former identity-dependent finalizer's false-success condition before using the
corrected finalizer. That finalizer proves a live/unreaped owned leader or adopted
same-group child before signaling, reaps only its group, and reports unknown or
failed cleanup as failure. These controls use isolated fixture sessions, bounded
cleanup and a restored process-local subreaper, not process-name termination.

Recorded native run 40285821331/job 121449104663 at de31f2c0 remains failed:
direct focused completion, then a 120-second LLDB timeout. Its driver reported
an empty invocation group, but runner cleanup terminated orphan debugserver
PID 4809. No ps failure was recorded; the census-error defect does not establish
that orphan's cause. Its PGID/ancestry are unknown. Do not add process-name
killing, host-policy changes or claim escaped-service cleanup from these tests.
The workflow stays dispatch-only with ordinary-runs zero; this correction
performs no new Rosetta/AVX2/DSP/focused/LLDB diagnostic session. Normal automatic
Build remains separate and unchanged except these source-gate regressions.


## Minimal debugger launch controls (2026-10-26)

The existing dispatch-only `rosetta-scope.yml` accepts an explicit `mode`.
Its default `scope` preserves the original pinned-source reconstruction and
zero-ordinary contract. `launch-control` selects only the new tiny control job;
publication, wrong repository/ref/event or an invalid mode selects no native
route. The modes are mutually exclusive. Normal Build/Release semantics and
all shipping gates remain unchanged. `scripts/diagnose-rosetta-launch.py
--self-test` evaluates production job selection, rejects a seeded missing route
and a no-op verifier, and checks real parser/control order using inert results.
Source-lint retains its report with the existing cleanup validation artifact.
No additional local live cleanup suite is needed for this routing extension.

The separately authorized launch session uses a genuine disposable Apple Silicon
host. An existing named Xcode 26.6 bundle is preferred through command-scoped
DEVELOPER_DIR; otherwise the runner current selection is measured as a variant.
Actual tool output is authoritative; no global selector or installation changes.
One 120-second driver deadline includes selected-tool/SDK metadata, tiny C
compilation, all controls, observations and cleanup. The job has a ten-minute
outer limit for checkout/artifact handling. Baseline thin arm64 and x86_64 hello
binaries use the same selected compiler with `-g -O0` and the measured SDK
passed through `-isysroot`, no JUCE or Haswell/AVX2 flags. They are not product binaries or an AVX2 prerequisite test. The ordered
maximum is one direct x86_64 invocation (10 seconds), one arm64 LLDB session
(30 seconds), then one x86_64 LLDB session (30 seconds). A failure, timeout,
denial, exhausted deadline or incomplete cleanup withholds later controls.
There are no ordinary/focused DSP runs or automatic native triggers.

Both debugger controls use identical minimal commands, `--no-lldbinit`, and
`target.disable-aslr false`, with actual help/setting output retained. This init
choice differs from the historical scope invocation. Success requires the real
inferior marker and zero inferior exit as well as debugger completion; echoed
commands or wrapper zero alone are insufficient. Source/binary/command hashes,
UUIDs, raw logs and the selected compiler/LLDB and on-disk debugserver candidates
are recorded. Candidate presence is not proof of an executing debugserver image.
See https://lldb.llvm.org/man/lldb.html and https://lldb.llvm.org/use/settings.html .

Bounded read-only observations retain only the invocation group, observed owned
descendants or matching previously observed identities, plus the controller's
prelaunch record. PID/PPID/PGID, platform session field, start label and executable
label are retained when supported. The repaired group cleanup is reused unchanged;
no fixture subreaper, process-name kill, outside-group signal or host-policy
workaround is introduced. Unseen/reparented services remain an explicit limit;
compare the runner's final cleanup log with captured identities. Empty group
census or absent runner orphan messages do not certify every service or host.

The source change prepares one minimal session, not a completed native result.
Exact consumer/run/tool/binary outcomes belong to the external handoff and PR
record. Historical de31f2c0/run 40285821331 remains direct completion followed
by LLDB timeout and an unconfirmed orphan debugserver. The original single-thread
Test 61 cause and original executable remain unresolved. A tiny control pass
would not certify the old focused binary, symbols or breakpoint command path.
No shipping assertion, FP policy, helper/pin, product identity or artwork changes.

## Retained-input handshake trace (2026-10-26)

The explicit `handshake-trace` choice in `rosetta-scope.yml` is mutually exclusive
with `scope` and `launch-control`; their meanings and the default remain intact.
It retrieves artifact 12657441997/run 40338130238 at producer
04d2dd431a980073e572cfb3855ff53f3edf55e8. The already-pinned download-artifact
action extracts it with job-local contents/actions read permissions. Run/head/ID
metadata and literal hashes of the exact executables, all dSYM members, original
C/command file and report are checked before use. ZIP-byte verification is not
claimed for direct action extraction. Only fresh private copies receive 0700
executable modes; bytes/signatures/security controls are unchanged. No compiler,
project reconstruction, DSP or focused target is selected.

`python3 scripts/diagnose-rosetta-handshake.py --self-test --report <report.json>`
is entirely inert. It evaluates production selection for all modes/defaults,
wrong branch/repository/event and seeded missing-job/no-op rejection. It checks
actual logging selection and command construction, retained provenance/hashes,
markers/inferior exits, later timeout after earlier completion, unknown backend
identity and the production runner with mocked clock/process/inspection/cleanup.
It checks cleanup reservation in the fixed deadline, refusal to spawn without
time, output-budget failure, later live samples and the six-snapshot maximum.
Normal source-lint retains its report; the native job repeats these controls
before use. No real process or target is spawned by the fixtures.

The actual Apple LLDB's `log list` and `help log enable` must support minimal
lldb process/host and gdb-remote packets categories plus append/timestamp/file
options. Unsupported metadata withholds all targets. Packet timeout is recorded
without changing it. Both debugger controls preserve `--no-lldbinit`, client
architecture selection and `target.disable-aslr false`; their command files
differ only in output paths. See https://lldb.llvm.org/resources/debugging.html
and https://lldb.llvm.org/use/troubleshooting.html .

After verified transfer/preparation, one fixed 120-second driver budget covers
metadata, execution, observation and cleanup inside a ten-minute job. At most
one same-host direct x86_64 hello (5 seconds), one arm64 LLDB hello (20 seconds)
and one x86_64 LLDB hello (30 seconds) run, in order. Failure, missing marker or
inferior completion, timeout, explicit denial, output limit, unknown cleanup or
deadline exhaustion withholds later controls. One shared append trace per
debugger has a 2 MiB hard child-only file-size limit plus bounded polling; raw
launch output is separate. No output is silently truncated into a pass.

At most six bounded identity snapshots per debugger cover spawn, elapsed
2/8/18 seconds while live, immediately before termination and after cleanup.
Observations request only the remaining assigned budget; late returns are
detected and enter cleanup without another execution-phase census. PID/PPID/PGID/session/start
and ps-observed executable paths are retained, with current on-disk hashes where
available; these are not kernel/memory-image digests. Verified ancestry/current
identity may associate a backend. A name-only unmatched candidate stays unknown
and is never signalled. The unchanged group cleanup remains independent of ps
success; no outside-group killing, subreaper or debugger/host-policy workaround
is introduced. Compare final runner orphan cleanup with captured identities;
the raw report's scoped cleanup flag does not certify all services.

The SDK-bound producer's native ARM debugger/direct x86 controls completed while
translated LLDB timed out and runner orphan PID 1372 lacked captured ancestry.
This trace adds a discriminating observation, not a product repair, Haswell/AVX2
certification or another ordinary/full scope campaign. Matching binary/dSYM
UUIDs do not establish complete symbols. Its actual result belongs to the
exact-head external handoff and PR record. A tiny trace does not certify the
original focused debugger route or explain single-threaded Test 61. No shipping
gate, query target, sanitizer strictness, installer/archive contract or budget
changes. Existing Linux process tests remain distinct from native macOS evidence.

The production-runner fixture also rejects live/pre-termination observations
whose deadline exceeds the target execution deadline. It fails on traced consumer
919c7bd3's extra cleanup-phase snapshot and passes after pre-deadline scheduling
and the per-snapshot 0.35-second clamp. Final cleanup observation stays within the
single driver deadline. A consumed native allowance is not renewed by this repair;
the corrected sampling path remains without another native run.

### Observation completion accounting (2026-10-27)

The unchanged handshake `--self-test --report <report.json>` command now also
exercises production `Driver.run`/`Driver.observe`, real row parsing/hash logic
and the existing cleanup primitive. Only clocks, OS/process handles and controlled
file operations are mocked; no process, ps, signal, sleep or target executes.
Nonzero phase time, insufficient optional hash budget, late successful empty ps,
parse/hash/final-completion expiry, exact deadline boundaries, inspection timeout/
error, pre-termination omission and separate post-cleanup budget are covered.
TERM/KILL and bounded reaping are asserted through the real cleanup path despite
observer errors. Known separate-group survivors and unmatched backends remain
incomplete without any new signal authority. Existing output/denial/mode controls
remain in the same invocation. Removing the completion check or replacing expiry
with a clean empty census in memory must fail the same assertions; these mutation
controls run in source-lint with the regression, not in a different job.

Each sample records assigned deadline, actual start/finish, elapsed seconds,
completion status and expiry on the driver's monotonic time base. A time at or
after the deadline is expired. Optional hashing requires at least 50 ms remaining
to start; post-cleanup sampling uses remaining driver time, not the target's
expired execution budget. Python scheduling/process creation/filesystem latency
can return late: bounded requested work and detected late results are the contract,
not absolute realtime completion. New native timing remains unverified. Historical
919c7bd3 packets/backend evidence and the earlier late-start regression retain
their original provenance; no new Rosetta/LLDB campaign follows from this fix.

### Optional observer hash I/O boundary (2026-10-27)

The same handshake self-test exercises real observer/digest/runner/controller
code with controlled open/read PermissionError, disappearing files and OSError.
It requires a row warning with identity retained and no invented hash, a later
readable row's hash, natural completion or the allotted timeout without early
cleanup, and eligibility of later otherwise-valid controls. Read errors at/after
expiry still fail through the budget check outside the OSError handler. Genuine
ps/observation TimeoutError and digest deadline RuntimeError remain incomplete;
mandatory hashes still raise. Separate/unknown services remain visible and make
final service cleanup incomplete even with unavailable hashes. Only test-owned
file/OS/process/clock boundaries are mocked; no target, ps or signal executes.
An in-memory removal of the optional OSError handler must fail the same assertion
in this source-lint invocation. Prior completion mutants and timing controls remain.
## Nonshipping NR-006 architecture experiments (2026-11-01)

`tests/experiments/nr006_scope_protocol.cpp` compares atomic samples, packed
stereo, owned snapshots and generation-validated atomics without changing a
product target. `nr006_memory_model.py` supplies bounded read-from/coherence and
weakening controls. Commands, source digests, results and limits are in the
[research packet](../../worklogs/NR006_SCOPE_PUBLICATION_REVIEW.md#7-nonshipping-experiments-and-reproducibility).
These are optional standalone research checks, not replacements for Test 61,
production-path regressions, same-invocation sanitizer canaries, native CI or
the human Architecture Review gate. No production threading fix is claimed.


## JUCE 9.0.5 source identity check

`tests/juce_cache_tests.py` also exercises the actual FetchContent boundary with genuine local
git fixtures. A mismatched immutable checkout must fail in `cmake/VerifyJuceSource.cmake`; a
matching custom SHA must be reported before the deliberately minimal fixture reaches the later
missing-JUCE-function error. Bypassing the real check fails the mismatch test. No framework
download or product build is required for these controls. Normal CI configuration records actual
source HEAD; explicit product local-path overrides retain intentional old/new comparisons.

The effective JUCE preparation driver checks the exact Custom helper import
with a disposable CMake project. Its synthetic export fixture accepts the
canonical juceaide executable and rejects a sibling `juceaide-old` path that
shares the expected prefix. On POSIX it also rejects a helper link out of the
configured tools directory and a redirected tools directory. Native receipts
require the resolved helper to be inside its actual configured tools directory
before hashing. Linux CI runs `--configured-build-only build` after the real
product configure. Git hook overrides apply to disposable
fixtures, so the inherited-routing controls still exercise the actual
dependency check. [Preparation driver](../../worklogs/save-preset-return/verify-effective-juce.py)


JUCE metadata review (ADR-0071): the current 28-test suite includes dangling links,
unreadable metadata files/directories, invalid links, valid metadata links/worktrees, no-Git
checkout refusal, literal source paths and an executed post-configuration boundary marker.
Symlink/permission fixture limitations are explicit unittest skips; POSIX chmod does not prove
Windows ACL behavior. Original and IS_SYMLINK-only failures are retained in `metadata-review.json`.
Owner Level-5/native/manual acceptance for 9.0.5 is **PASS — owner-attested**, recorded 2026-11-04
Asia/Shanghai; exact tested payload/environment and individual observations are not supplied.
No repeat acceptance is requested. Source-bound automated CI remains independently mandatory.


Post-B2 combined-source verification at `6dcf93f0`: Linux GCC14 executes 945 DSP / 16,074 State checks, including all 166 B2 lifecycle observations and the unchanged State isolation controls. The actual fuzz entry passes repeated/concurrent/EOF/ownership/failure controls with five calls per positive process in the local direct driver. This is not libFuzzer or sanitizer execution. [Separate combined record](../../worklogs/engineering-review/post-b2-isolation-combined.json) retains binaries, source hashes, commands and raw streams; final-head real fuzz/platform/sanitizer CI remains separate.

## Multiband Enable interior arithmetic (N2-09)

`enable_interior_tests::test` compares both polarities, ordinary finite
values, extreme opposing operands and the exact endpoints. It observes
the aligned Dry stage during Enable and Disable at 48 kHz with OS Off
and 4x. The Enable fixture covers the interpolation arithmetic.
The H4 suite integrated by PR #263 checks isolated invalid-delay replacement
and recurring Dry faults. The previous slot test remains
review evidence at `ee9f01c89788460c2ec7052f63817590dd263fb0`.
The extreme processor witness still logs zeros from the distinct
downstream Mix dry-source expression. The shared-kernel test exercises
the Wet and aligned Dry arithmetic without asserting a natural Wet trigger.

## Dimensional timing (KI-039)

`dimensional_clock_tests::test` checks the carried phase against an
independent elapsed-time formula and compares the finite output across
fixed and variable partitions. It covers all four modes and the full
sample-rate and oversampling matrix, with eight periods at 1.536 MHz.
Prepare and Reset clear the clock independently of the Amount smoother.
The parked gate keeps the original comparison and tests the actual
candidate against the immutable approved unoptimized source with the
recorded ADR-0082 clock patch. All existing mutation controls remain.
The Dimensional partition fixture rejects NaN and infinity independently in
each of the four rendered lanes and tests exact zero phase after reset and
re-prepare. Its four fixed render arrays live in test-owned heap storage.

## H4 Dry history and consuming arithmetic

The delayed test supplies finite opposing clean and aligned samples in the
actual ring, at the offset consumed by the 4x path. It exercises both
polarities on settled partial Mix and on the first sample of the Mix ramp.
The exceptional cases use a wider reference. Ordinary interior and
endpoint rounding is checked separately. An isolated bad slot is replaced
from its matching finite clean sample while adjacent and peer data remain
valid. The recurrent Dry-bank witness is separate from the slot test.

## LR4 exceptional arithmetic (N2-08)

Run the production DSP suite, State suite and fuzzer with their default
source selection. The H4 repaired-block checks exercise the integrated
approved crossover in that profile. Configure a separate build with
`-DANAMORPH_LR4_DIAGNOSTIC_TESTS=ON` to run the diagnostic DSP and State
suites, the optional fuzzer and the focused `--lr4-exceptional` command.
The production suite rejects that diagnostic command. Both profiles run
`--h4-warm-dry` and return failure when an assertion fails. The H4 fixture
uses a test-only copy of the approved LR4 leaf for its independent
reference. Reversing the four reference class names restores the approved
source byte for byte. The fixture retains its original stimuli, tolerances,
history comparisons, and repaired-block return.

The offline Build and Release routing check verifies the active configure
commands for `build-san`, `build-vg` and `build-fuzz`. It checks the profile
suffix in each cache key, restore prefix and evidence name. Inert controls
exercise selector omissions, overrides and inactive decoys. For each selected
profile the checker requires both sanitizer targets and launches, the
unsanitized build of both suites, the Memcheck self-test before execution,
and fuzz lifecycle controls before the fixed-seed, time-bounded run.
The controls check each active compiler, C and C++ flag list, executable
link flags, frame pointers and the suite ignorelist (including its ccache
input). The suite adds vptr to C++ and the link. Fuzzing keeps the
libFuzzer flags on the target. The separate Memcheck build uses no
sanitizer flags. The suite requires leak detection. Both fuzz launches
deliberately set `detect_leaks=0`. Each sanitized launch must retain its
ASan settings and `halt_on_error=1` for UBSan. Duplicate flags, conflicting
overrides and success-exit substitutions must fail the offline controls.
The checker also rejects Clang driver overrides and confines
`ANAMORPH_TESTS_NO_FTZ=1` to the Memcheck step.
Run with Python assertions enabled.

It checks ordered direct commands under the default fail-fast shell. A
profile filter, ignored failure, commented command or echo must fail the
fixture. Review new shell or workflow syntax outside that subset before
relying on it. Hosted configure and run logs establish actual execution.

`lr4_exceptional_tests::test` replays the 48 kHz, 17,851.238 Hz
finite-state trigger for split and allpass. It compares committed
state to an independent extended-precision calculation and distinguishes
output overflow, state overflow and already invalid state. The peer
lane and the next finite sample are checked separately. The ordinary-path
checks compare raw output bits against the pinned JUCE filter in both lanes
across three cutoffs. They cover default split and allpass calls, the Wet
split and the Dry split and allpass. All calls must report valid status.
Twin-dump equivalence remains in force.
Multiband glide checks hold all settled cutoffs, move a changed highest
split within its block and resume a retarget in the block where a fade lands.
The x86 SIMD and ARM64 NEON diagnostic paths compare paired split and
allpass output and integrator words against the scalar calls. They check
rejected pairs with a finite exponent collision, a lost continuation and
an invalid upstream input. The invalid-input test checks the architecture's
invalid-operation flag and restores the saved floating-point environment.
The cross-alias control checks the settled Dry left write before the right
input read. The scalar fallback remains active where SIMD is unavailable.
The Wet split and allpass fixtures also carry independent paired, scalar
and pinned JUCE histories through deterministic sequences and re-prepare
at 44.1, 96 and 192 kHz. Comparing outputs to JUCE and integrator words to
the scalar leaf covers close cutoff updates, signed zero and subnormal
input in the prevailing mode and with JUCE's no-denormals guard.
Owner-rate checks inject a mismatched rate into both bank owners. They
verify preserved state on metadata repair, first-sample results on an
exceptional restart, and the coefficient sets before a retired bank is
reused. The oracle compares against a bank at the correct rate.
Direct re-prepare also compares retained targets at 96 kHz and 44.1 kHz
against the public target setters. It verifies both banks before audio and
the first rendered block, with both in-range and out-of-range high splits.

## H4 claim boundary (N2-01 / V2-01)

Test 25 retains both original RMS assertions and its default noise/crossover
configuration. The separate `h4_warm_dry_tests::test` compares repeated Mix
re-entry against an independently maintained bank at 44.1, 48, 96 and
192 kHz and Off, 2x, 4x and 8x, using two to four bands and fixed or varying
blocks. Compare exact Wet and the clean measurement tap independently.
The injected invalid-Dry controls verify lane recovery and retained Wet,
opposite aligned, raw and conditioned histories. Run the focused gate with
`AnamorphTests --h4-warm-dry`. The [historical probes](../../worklogs/H4_DRY_RECONSTRUCTION_0.10.2.md)
retain their original baseline and scope.

## H4 extreme-input diagnostic follow-up (2026-11-14)

The nonshipping `worklogs/h4-review-followup-0102/engine_cause.cpp` records wet
and dry crossover-state observations and applies separately selected state-family
reset controls after the recorded extreme-input stimulus. Its accompanying
committed specification identifies the historical combined production source.
The corrected execution and instrumented stage trace identify Multiband as the
first observed invalid output stage in this stimulus, followed by existing
self-heal. See the follow-up worklog for the fresh-build receipt,
independent resets and the superseded preliminary observer. This is a
nonshipping causal probe, not a mandatory regression or H4 fix.

The later copied-state LR4 control localizes N2-08 to an extreme-finite wet
numerator overflow and compares one diagnostic widened step. An active-Velvet
reset does not prevent the observed block; the earlier Haas reset was inactive.
The arithmetic control is scoped to the recorded first sample and does not
validate a production correction or the complete subsequent tail.

DSP Test 77 and State Test 159 (`--n2-controls`) discriminate independently crossfaded Bypass/Multiband Enable adoption from ordinary and forced ducks. They assert next-block targets and smoother progression in addition to readback and audible differences. See `worklogs/ORDINARY_DSP_CORRECTIONS_0.10.2.md`.

## Multiband Enable stage endpoints (N2-03, Test 23 extension)

`AnamorphTests --multiband-endpoints` selects 392 checks also run by the complete
suite. The private production kernel is exercised with independently specified
endpoint bits, including signed zero, and unchanged interior arithmetic. Engine
legs copy only the production filter state before processing, then independently
compute unblended wet/A(dry) destinations from the actual pre-Multiband input.
The kernel is checked directly; the actual aligned-dry and Level-Match reference
buffers are checked separately. Both Match-off and Match-on compare the actual
engine output against independently reconstructed wet/dry boundaries followed by
Mix rounding. For Match-on, a copy of the pre-block gain smoother uses the actual
post-measure target; its final state is checked against the engine. This does not
independently validate the measurement algorithm. A counterfactual confirms that
some legacy wet errors survive downstream rounding and some are legitimately
masked, so the final output is not a direct bitwise stage observation for every
sample. A wet-only call-site mutation must fail output checks even when every
aligned-dry check passes; a dry-only mutation must fail the dry/reference checks. The numbered inventory remains 76 (an extension to
existing transition coverage, as with the R-01 Test 76 extension).

44.1/48/96 kHz, blocks 64/127/256, 2/3/4 bands, Mix 1/.4 and Match off/on cover
both terminal endpoints, subsequent samples within the terminal block, repeated
and reversed transitions and non-neutral unequal stereo. Source identity,
negative controls and replay commands: [worklog](../../worklogs/MULTIBAND_ENDPOINTS_0.10.2.md).

## Numerical audit replay provenance controls (2026-11-14)

`python3 worklogs/dsp-numerical-audit-0102/test_replay_provenance.py` exercises
synthetic source-tree, patch, dependency and fresh-build controls, including
assume-unchanged, skip-worktree, staged edits, ignored inputs, type/mode and
recorded compiler-environment mismatches. These checks do not themselves execute product DSP. The separate
fresh baseline and archived diagnostic replay and its identities are recorded
under `worklogs/dsp-numerical-audit-0102/replay-followup-2026-11-14/`.
The shared reviewed-specification runner records newly built objects and results;
unmigrated historical relinkers retain their stated provenance limitations.


The guarded replay follow-up also rebuilt the archived baseline and recorded
`live_toggle` variant against verified source and JUCE trees. Both produced
byte-identical 16-row outputs compared with the preserved logs; the new receipt
and build log are under `worklogs/dsp-numerical-audit-0102/replay-final-2026-11-14/`.
A separate full diagnostic build checked the endpoint clamp mutation against
combined source `f2686cb5`, preserving the N2-02 selector. The LR4 witness
runner uses a committed minimal stub and is not a full JUCE or engine run.
See the worklog inventory for the unverified historical H4 experiments and
reproduction premises.

### Replay provenance path and generated-input controls (2026-11-15)

The synthetic replay guard suite additionally rejects diagnostic path/mode
changes, altered or newly shadowing generated include files, changed packet
inputs and missing required result artifacts. It inspects compiler dependency
files and deliberately rejects unsupported forced-include/response-file forms.
The combined-control parser also accepts the actual `failure(s)` full-State
summary and DSP/selector `failure` and `failures`; malformed summaries fail.
A real integrated run exposed the old omission after State itself passed; its
failed runner result and raw stream are preserved in the independent record.
The `source-lint` job executes these lightweight Git/CMake controls; it does
not build the product or replay historical H4 benchmarks. Controlled relinking
requires a fresh receipt with the generated-input manifest. Actual Anamorph
relink and isolated mutation controls are separate product evidence, and an
exit-only run is not an oracle or proof of undeclared side artifacts.


## Retired review relinkers (2026-11-14)

The old N2-02 relinker is intentionally disabled before any output is created; normal and `python -O` invocations are checked in `worklogs/n2-controls-0102/retired-relinker-controls.json`. Current isolated N2-02 and forced-adoption mutations use the reviewed shared fresh-build procedure in `worklogs/combined-isolated-controls-0102/README.md`.

The old endpoint probe builder and mutation relinker are intentionally disabled before output creation. Normal and `python -O` rejection controls are recorded in `worklogs/n2-endpoints-0102/retired-relinker-controls.json`; use the shared reviewed endpoint mutations and fresh-build procedure in `worklogs/combined-isolated-controls-0102/README.md`.

The three old H4 probe/recovery/endpoint relink entry points are intentionally disabled before output creation; normal and `python -O` rejection controls are recorded in `worklogs/h4-review-followup-0102/retired-relinker-controls.json`. Committed specifications and shared fresh-build or receipt-checked runners cover the stated follow-up witnesses; other historical experiments remain separately scoped and are not automatically reproducible.


A new source-bound nonshipping H4 recovery repeat exercises four left-channel
guard activations and compares the untouched right dry integrators with an
independent reference. A reset-both mutation changes 4/4 right-state matches to
0/4. The [decision packet](../../worklogs/H4_DRY_RECONSTRUCTION_0.10.2.md)
links the inputs and limits. This does not establish complete A2 recovery or
make the failing-on-main low-frequency oracle mandatory.

## Nonshipping H4 consumption-aware checkpoint (2026-11-15)

The [candidate checkpoint](../../worklogs/h4-decision-checkpoint-0102/README.md) records 40 scoped checks, actual fade-bank and wrapped-latency premises, and the still-unverified first-consumption/history contract. This is diagnostic evidence, not a new mandatory test, production correction, complete recovery claim, or performance result. Test 25 remains unchanged.

A [later nonshipping follow-up](https://github.com/skyRolly/Anamorph/tree/a26d0a4a50f25a80a8bb57b2a92cf8fe16e4adb8/worklogs/h4-decision-checkpoint-0102/followup) records the expanded oracle, recovery controls and matched instruction artifacts; it does not establish complete exceptional recovery or native real-time performance.




## H4 first-consumption and N2-09 follow-up (2026-11-15)

The [nonshipping history trace](https://github.com/skyRolly/Anamorph/blob/6982e81bd2c4e6f08bb56a40bc8b86bbb0dc9db6/worklogs/h4-decision-checkpoint-0102/followup/history-step-70bb-results/README.md) observes actual aligned history writes and latency-offset Mix reads after injected invalid dry state. The [independent production trace](https://github.com/skyRolly/Anamorph/blob/6982e81bd2c4e6f08bb56a40bc8b86bbb0dc9db6/worklogs/h4-decision-checkpoint-0102/followup/shipping-trace-70bb-results/README.md) establishes N2-09: an extreme finite input causes an interior Enable overflow, aligned-history write/read and self-heal. The 216-case [unpatched secondary search](https://github.com/skyRolly/Anamorph/blob/6982e81bd2c4e6f08bb56a40bc8b86bbb0dc9db6/worklogs/h4-decision-checkpoint-0102/followup/shipping-secondary-search-70bb-results/README.md) did not find the separate dry-source interpolation failure exposed by a diagnostic fallback; this is a bounded negative result. These do not establish a complete H4 policy or change Test 25.

## Nonshipping N2-05 combined-engine boundary (2026-11-17)

A [receipt-controlled comparison](https://github.com/skyRolly/Anamorph/tree/e48de7dc5e67b4ed10583693a978accdbbd721dc/worklogs/staged-integration-maintenance-0102/review-20261117/n205-combined-boundary/results)
checks deliberate invalid Wet-state injection at Mix=0 with the independent
N2-04 correction present, at zero and actual x4 latency. The selected contract
fails for the combined engine and naive Dry-only control, and passes for the
reset-indication diagnostic. This is not a natural-reachability or complete
recovery-policy claim; Proposed ADR-0075 describes its limits.

## Conditioned dry self-heal history (N2-04, Test 59 extension)

`AnamorphTests --n204-conditioned-history` runs the same focused checks as the
full DSP suite. Two production engines compare the unaffected conditioned dry
response through actual x2/x4/x8 modulation wrapping and through the latency
stand-in; the test observes the output guard, actual wrapper state and later
delay reads. Separate injected ring poison and actual non-finite input controls
require invalid slots to be scrubbed while finite opposite-channel history and
signed zero survive. A separate delayed second-spike control exercises repeated
self-healing in both the latency stand-in and actual wrapped paths. The live
allocation guard is armed around exceptional processing when supported. The [record](../../worklogs/N2_04_CONDITIONED_HISTORY_0.10.2.md)
separates the original-clear and unsafe-retention negative controls from
provisional results, exact-source replay and hosted validation. It does not
claim an H4 or N2-05 correction.

## Finite Mix=1 Wet endpoint (N2-06)

`AnamorphTests --mix-wet-endpoint` exercises actual engine output with an
independently calculated Wet, historical interior arithmetic, a Mix ramp
ending inside a block, the smoother clock and the extreme cancellation witness.
Selected non-finite dry and Wet controls check that the existing final-output
self-heal remains observable; a selected x4 stand-in and actual nonlinear x4
wrap exercise the latency and smoother premises separately. The wrapped
terminal comparison checks that the subject and the one-band H4 Wet twin each
select a JUCE oversampler whose factor is 4. The Wet twin supplies the terminal
output comparison and a legacy-expression sensitivity premise. The existing
`--multiband-endpoints` oracle models the corrected Mix=1 boundary while still
checking actual Match-on and Match-off Enable output. It does not independently
verify the complete Level-Match algorithm. Existing Test 25 is unchanged.
The test's private-state access uses explicitly typed friend declarations so
the same regression compiles under MSVC as well as GCC and Clang. The wrapped
comparison uses distinct local names so the GCC and Clang warning gates remain
active without a baseline exception.

## LRV2-G50 nonshipping research regression

[The experimental worklog](../../worklogs/CHORUS_LRV2_G50_EXPERIMENT.md)
records the replacement topology-specific fixture, reference/model comparison,
mutation controls and pre-install gates. The historical REF8 centre fixture
remains in the tree but does not assert the intentionally different LRV2
topology. A passing leaf fixture or research authorization is not native
format, host, compatibility, production or Level 5 acceptance.

### Mix-zero Wet recovery and oversampling isolation (N2-05)

`AnamorphTests --mix-zero-h4` also runs in the full DSP suite. It drives
the integrated H4 owner at 48 kHz with a 4 kHz two-band crossover. A
test-owned Left buffer supplies eight samples each of `+2e38` and `-2e38`
at Mix zero, followed by finite audio. The test requires bit-exact selected
Dry for all 1,424 samples, finite aligned and Measure-reference tails,
resumed Measure, exact peer and history comparisons, and zero lost blocks
when Mix rises to 50%. The pre-H4 candidate retained 1,280 invalid reference
samples and lost a block. In the production profile, a separate injected
Mono Maker state fault reaches the structural final-output guard with a
finite Dry reference. The diagnostic leaf can contain the same loss before
the output guard. Its test verifies the contained loss independently and
requires that it reaches the Measure owner while later finite frames remain
audible. The common assertions check that each path clears the invalid
Match observation and its accumulated evidence. Diagnostic tests distinguish
actual Wet history loss from a valid wider recovery, Dry-only loss and a
contained Solo Monitor fault downstream of Measure. In both lanes at OS Off
and 4x, the old target differs from the
current gain. Subsequent consumed Chorus delay faults, a continuous
parameter edit and a rejected silence-to-audio edge must preserve the
held gain and exact selected audio. Separate controls observe quiet Dry
below the Measure gate and boosted Wet above it. The predictor-only
silence leg checks publication, the presentation hold and applied target.
After Measure progresses, the tests compare the per-sample gain and output
against an independent ungained render through the first release and later
provisional audible edges. The crossover control restores a valid target
after invalid direct engine preparation and during an incoming-bank fade.
The recovered engine then reaches full Wet with Match off and is compared
against a healthy Wet control on both lanes. A separate fixture demonstrates
hidden Wet integrator overflow with a finite last sample and tests the
active and incoming split and allpass audit.
The joined H4 test also compares the actual Measure reference against
reconstructed Dry in both lanes.
A downstream Output Balance fault with valid Measure inputs compares
analysis, result, gain and following silence with the fault-free reference.
`AnamorphTests --match-burst-test65` runs the original sustained-burst oracle
with its existing less-than-3-dB threshold. Native host checks are separate.
`AnamorphStateTests --match-recovery-apply` exercises actual Apply
admission during reset, predictor-only and provisional publication.
It checks parameter and gesture counts, Undo and Redo availability,
saved sound, metadata, deferred-command admission, an intervening fault
and a successful explicit Apply after fresh measurement. Refusal checks
compare the raw parameter bits before and after exactly. A separate check
validates the requested 3 dB setup. The successful Apply check compares
Output Gain to the clamped result within 0.02 dB. The refusal trace records
gain and recovery bits, notifications, gestures, commands, Undo and Redo,
and whether the saved bytes match.
The A/B cases exercise both slot roles, confirmed and unconfirmed destinations,
silence, post-predictor eligibility, evidence and rate validity, Copy,
superseded switches, host reset and project recall. The protected Wet state
uses three distinct nonzero finite histories before the split and allpass
audit. State test 129 injects the non-finite value into the same decisive
local gain that Apply validates and uses. Its finite counterpart exercises
successful admission.

The focused Apply runner and full State suite exercise destination adoption
in both source profiles. They check refusal before the first take and while
an admitted request is fading toward its destination, then require a fresh
eligible click after actual adoption. The tests inspect raw bits, gestures,
Undo ownership and deferred work without draining a live restore to observe
it. Controls exercise the scoped stale native End, supported deeper edits,
A/B and Forget custody, and final outer-buffer publication. The production
and diagnostic builds use their respective fault premises with common
Apply assertions.

The review follow-up separates rejected Measure from structural invalidation
in the outer-buffer controls. An oversized callback can preserve a valid
staged pass through a later rejected slice when its retained result survives.
The complementary controls require a fresh valid pass after fault
invalidation and before authority after a rejected initial pass. The
gain-only test injects a production Mono Maker fault at the actual duck
bottom and checks the applied gain separately from the scrubbed output.
The malformed Amount fixture requires exact Mix-zero output, unchanged
Measure accumulators during rejection and independent progress on the
healthy twin. Restoring Amount retains Wet history and resumes Measure.

`tests/apply_restore_install_tests.h` exercises two serialized restore calls.
The newer restore changes Width within the same selected slot. Audio must
reject the older tail's visit with the newer sound and recover after the
winning tail and a fresh valid pass. The fixture can move the restore
fence around the processor snapshot and distinguishes malformed decode
from installation. The interrupted-preset fixture in
`tests/apply_adoption_authority_tests.h` checks final callbacks,
proven and unproved settled sound, fresh visit adoption and immediate
no-effect refusal. A second preset load in a real completion callback
exercises distinct visits and DSP completions. An unsettled inner load
retires its own visit, and an older failure preserves a newer settled load.
The host-entry fixture parks restore until its reader
finishes and checks both parameter value notification counts on refusal.

The phase-alignment audit compares exact Mix-zero output after extreme
finite inputs invalidate Wet arithmetic. The oversampler fixture injects
invalid state in one prepared filter and observes both histories in the
next blocks. Both Dry channels remain exact. The repaired lane becomes
finite and both peer histories match the independent twin when fed the
same signal. The fixture covers both lanes at 2x, 4x and 8x. The existing
sustained fault and invalid-Dry re-prepare assertions remain active.

### LR4 cutoff repair and explicit exceptional outcomes

`-DANAMORPH_LR4_DIAGNOSTIC_TESTS=ON` selects the deferred LR4 implementation
for the DSP, State and fuzz test executables. `AnamorphTests --lr4-exceptional`
is the focused entry point in this profile. Default test builds and all plugin
formats use the approved implementation. The bank and lane checks are
diagnostic evidence for ADR-0009 HD-37.

The diagnostic Dry controls isolate finite-current next-state loss in
both lanes and both LR4 leaf forms. A separate fade control establishes
finite endpoint outputs and healthy recursive state before triggering
an overflowing blend and checking the same-index clean fallback.

The direct three-band Dry owner test injects finite history into the paired
split and compensation allpass. The approved reference identifies a
finite reconstruction with lost allpass continuation on frame zero.
For either lane, the test checks the retained frame, matching clean
Dry for the rest of the block, and the start of the 12 ms return on the
following block. Wet, the peer Dry lane, and both independently
reachable splits keep their histories.

After 16 return frames the direct test injects a second live allpass loss in
a seven-frame block. The last good frame still follows the first ramp. The
remaining samples use clean Dry. A full 576-frame return for the repaired
lane starts at the next block. The test follows it across unequal blocks
through the first frame beyond the return.

The separate diagnostic engine test drives each lane through
`AnamorphEngine::process` with oversampling off and at 4x. It checks the
three-band cutoffs, the active bank, the last finite reconstruction,
same-index clean fallback and repaired history. It compares the unaffected
peer and Wet output with a paired engine, checks the delayed Measure
reference and follows all 576 return frames at 48 kHz. The injected filter
state is a controlled test premise.

A second engine sequence interrupts the first return after 13 frames.
The next block contains only the last valid reconstruction. There is no
fallback frame to hide a missing restart at the block boundary. The test
checks the old ramp on that frame, the repaired state and a fresh 576-frame
return. Short blocks straddle the endpoint. The first frame beyond it,
both split histories, peer Dry, Wet, the ring position and the delayed
Measure reference must agree with the paired control or independent oracle.

The four-band owner test warms a settled 4/8/16 kHz bank at 48 kHz for
four blocks of 16 frames. On each lane separately, finite injected
history makes `dax[1]` report `stateLostAfterOutput`. Its last valid
sample still feeds `dax[2]`. With a one-frame block the downstream
allpass receives every input and must retain its updated history. In
blocks of 2, 7 or 16 frames, that allpass misses an input starting at
frame one. The affected output then uses same-index clean Dry. Clear
only the consumed section of each allpass that lost its continuation.

An independent ladder follows the three splits from sample zero. It
uses the approved float reference and checks representable wide retries
at the highest crossover. Compare the boundary histories and first
following sample, then the full 576-frame return and the frame beyond
it. The unused slots, Wet and peer Dry must remain intact. Clearing the
downstream history too soon fails the two one-frame cases. Keeping stale
history fails the other six.

The bank retirement test isolates the final frame of a three-band cutoff
fade in a one-frame block. At 48 kHz it checks both lanes, oversampling off
and 4x, with the fault in either the outgoing or incoming bank. Two
independent reference ladders follow the fade. The consumed compensation
allpass (`dax[1]`) must produce a finite current sample and lose its next
state. Even at unit weight the expected sample uses `from + (to - from)`
in that order. The outgoing fault makes the rounding difference observable.

An outgoing loss must leave the promoted bank continuously aligned.
An incoming loss must start a full 576-frame return on the next block.
Check the ownership decision at retirement, the following frame and the
entire trajectory through frame 577, including filter history, peer Dry,
Wet, delayed Measure and latency. A restart for either fault and a
restart for neither fault each fail four of the eight cases.

The exceptional LR4 tests identify an otherwise representable wide retry,
an unrepresentable output with representable next state, and an
unrepresentable next state with representable output. The latter two use
controlled state injection. A poisoned active or incoming Multiband
coefficient set is restored from finite cutoffs without clearing valid
integrators. The incoming-bank test asserts that a cutoff fade is actually
active before injecting the fault. A separate fixture corrupts the target
after the setter has accepted a request and before any samples consume it.
It compares the completed partial request and exact fade with an equivalent
complete request, including after a lower-rate re-prepare. All-invalid
updates, surviving banks, simultaneous bank loss and inactive split state
are checked independently. Production activation remains subject to the
combined recovery and instruction budget recorded in ADR-0074.
