# Archived PR #256 description before the split

This is the original description as inspected before retargeting. Its status language is historical; later owner decisions and the current PR govern current status.

## Nonshipping research — do not merge or install

This owner-reviewed experiment evaluates one independently implemented Reference-inspired conventional Chorus (Accepted research-only ADR-0079). It uses complementary triangle modulation, a separate ±0.5-sample read guard, cubic interpolation and the causal centered wet filter. Parameter IDs, plugin identity, global Mix and latency contracts remain unchanged; Depth and audible session behavior intentionally differ. This is not production compatibility approval, release authorization or Level 5 acceptance.

The source reference is REF8 `4f1b15cd683561e8a76e58191abe8a46c080441e`; this branch independently targets `main` and carries shared investigation/governance history. The governance decision was recorded in `3e0237e5`, DSP/test source in `50bb3ae1`, and hosted evidence in `4a9a9fa9`; the evidence commit does not alter production source. ADR-0077 remains Proposed. #251–#253 remain historical references; owner-rejected #254/#255 remain closed.

## Evidence

- Local Release DSP suite: 5,786 checks, 0 failures. Full state suite and filesystem-isolation wrapper: 16,559 checks, 0 failures. The original 8 ms fixture is retained; a new independent recurrence/FIR/bounds/guard fixture covers the changed topology, and six faults are rejected by mutation controls.
- The initial CI state run failed because State test 126 assumed no wet could arrive anywhere in a 256-frame block. At the new 110-sample base that premise is false. The revised research witness keeps the same tolerance for the first 64 pre-arrival frames, proves the later wet arrives, retains the full Dimensional, reset/fresh, tail and AU-order checks, and has a missing-snap negative control. The original failure is retained in the worklog.
- Actual Linux VST3 OS-Off captures against the guarded model and owner recordings are recorded under `worklogs/chorus-lrv2-g50/`. Reading the exact stored 0.4999999702 Hz host value gives −142 to −146 dB model residual on the eight tested S/V cases. Controlled-origin external reference residuals range from −36.17 dB (S07) to −94.14 dB (V03); unaligned comparisons remain documented. This does not identify Apple's proprietary implementation.
- 64 same-toolchain Dimensional and 8 same-toolchain Haas/Velvet leaf comparisons match REF8 bitwise. Hosted automation was finite across four sample rates and four settled OS factors. The local host's live OS-state trace reported a delayed latency update in both REF8 and LRV2; it is not a passing PDC-transition witness. Native host behavior remains to be verified.
- The guard reaches ±0.5 samples/sample and can yield very large pitch movement during abrupt automation. The warm zero-Amount path has materially greater preliminary CPU cost than REF8. Neither result establishes musical acceptability.

## Gates and containment

The exact-head CI matrix, including native macOS AU/VST3, pluginval, ASan/UBSan, Valgrind, RTSan, TSan and Windows/Linux jobs, must pass independently. Any failed or missing mandatory pre-install gate blocks installation. CI builds and validates platform installers internally, but their upload is quarantined; only marked unsupported loose-plugin archives may be exported, and an `UNVALIDATED` artifact is not permission to install.

Diagnostic actual-VST3 WAVs and checksums are retained in the research workspace; they are not Level 5 acceptance. **Do not merge, auto-merge, tag, release, or use valuable original DAW sessions.** Final owner selection, production compatibility and Architecture Review, and Level 5 listening are separate decisions.

## Follow-up hosted checks

A later Pedalboard 0.9.22 test used a visible editor on a virtual X server to service the JUCE message loop while a second thread restored oversampling state and processed audio. At 48 kHz/128 frames, all 12 ordered transitions among Off/2x/4x/8x eventually reported the expected 0/4/6/6-sample latencies for both REF8 and LRV2. The earlier unpumped result is retained as a negative observation. The virtual-X11 harness suppressed two X errors in each run; this is a diagnostic, not a substitute for native AU/VST3 validation or a real-world PDC timing bound. Supplementary reproducibility bundle SHA-256: `db0c789827509f4f0ae408c440be76d91f2551b252ba59e1ba27ad1d5a7b04aa` (local message-loop-only bundle; subsequent captures retained separately).

Additional hosted Rec_C M02–M12 and Rec_D S04/S08 comparisons were run. Using the actual serialized Rate and Depth values, the dynamic captures agree with the guarded model to approximately −142 to −151 dB relative RMS. For example the controlled-origin comparisons against external reference are −48.20 dB for M05 and −69.23 dB for M10; unaligned values are also retained. M02 uses Depth 0 and public Rate 0.5 Hz because public Rate 0 is unavailable. These recordings helped establish the model and are not pristine held-out listening evidence.

A same-compiler GCC 14.2 Release full-VST3 comparison against REF8 produced bit-identical output for Haas, Velvet Noise and all four Dimensional modes in 48 static cases at 48 kHz, OS Off/2x/4x/8x and Drive 0/6 dB, using seeded stereo input. The harness waits for restored state and asserts 0/4/6/6 reported latency before accepting each case. An initial un-waited run reported zero latency and is retained only as a negative control. This finite static comparison does not replace host-transition or cross-platform testing. The supplementary local reproducibility bundle, including raw rows, scripts and both controls, has SHA-256 `b2182c979467a553c8bc45af24c34ba0a02db552e7bf0eb5c130b5b0fac7c06c`.

An exploratory same-toolchain full-VST3 Pedalboard wall-time benchmark used three two-second stereo renders per condition (128-frame blocks) on the local Linux VM. At 192 kHz/8x, Amount 0, median wall time was 14.87% of rendered audio duration for LRV2 versus 4.94% for REF8; at Amount 50%, 15.33% versus 5.38%. This includes host and wrapper overhead and is neither a native-DAW CPU measurement nor a real-time deadline guarantee. The expanded local evidence bundle including scripts and raw CSV has SHA-256 `15cb926d520cb558ea6b9fe53771abd16965644c911424946ac4bceabf3ce6fe`.

## Exact-head validation and inspected artifacts

The [push build matrix](https://github.com/skyRolly/Anamorph/actions/runs/47159928536) completed successfully for `4a9a9fa9f8351fadc564aee501319d0347567f18`. It includes native Intel and universal macOS AU/VST3 deterministic and randomized pluginval, Linux/Windows validation, ASan/UBSan, Valgrind, RTSan, TSan, fuzz and receipt/installer-behavior gates. The separate PR merge check, CodeQL Advanced and Microsoft C++ Code Analysis passed. The separately invoked macOS selection/co-installation review jobs were skipped; no such co-installation result is claimed. CI constructed installers for required validation but did not upload them.

The following loose-bundle research artifacts were downloaded, inspected recursively for prohibited installers and symlinks, and checked against their internal SHA-256 manifests. Their names and marker still say UNVALIDATED because staging preceded completion of the matrix; the exact run above has subsequently passed. They remain unsupported, nonshipping and same-identity builds; use a disposable project, a verified backup, sequential scanning and hash-verified restoration. Native owner DAW and restoration behavior are not yet verified.

- [macOS universal AU + VST3](https://github.com/skyRolly/Anamorph/actions/runs/47159928536/artifacts/15756541827): archive SHA-256 `9dae4679b14ac22a0ae6c1279e956db8336cc8c7655fa0b3093c84e21e3c5f6e`; AU binary `0ecf8ae6da43edb52c48b8968c05995a93145fcefe4bac8a2d8b1d2ca108b1c4`; VST3 binary `adaef01497f72e0bb10dc26c34c7662830be8d07e4a0d5f7acb1155106a28e57`. Each contains x86_64 and arm64 slices.
- [Linux VST3](https://github.com/skyRolly/Anamorph/actions/runs/47159928536/artifacts/15754996449): archive SHA-256 `db23713a38539ffae124bf6380263a193da9a66d94433ed3e513617e2afba238`; binary `c6ea4a49d7a4b5425d5d8b516bf14e10e192e454840e5a95e3a5f8c83fb81462`.
- [Windows VST3](https://github.com/skyRolly/Anamorph/actions/runs/47159928536/artifacts/15754107632): archive SHA-256 `ca090724038f9529a88dbbe1dd0e58a1095b2d32d9806f2f3529afc839461e7f`; binary `f83d7aa7a445405939c0f831bd26de795d78afa0e4b1f27b10920cc60095efb4`.

No owner listening or production approval is inferred from passing CI. Do not merge, tag or release.
