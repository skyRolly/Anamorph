# LR4 wrapper research decision required

## Present boundary

Main `fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4` has tree
`86501163543510ecb0a8738e420f5b594345fd01`. The ordinary `Anamorph` target links
`AnamorphDSP`. VST3, AU and Standalone inherit its three crossover translation
units from `src/dsp/lr4_production/`. The default-off test and tool selectors in
`cmake/LR4Diagnostic.cmake` supply `AnamorphLR4DiagnosticDSP`, which selects the
three diagnostic translation units and their diagnostic headers together.
Neither selector routes a wrapper to the candidate. [CMake target graph](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/CMakeLists.txt#L407-L431) [Wrapper link](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/CMakeLists.txt#L537-L542) [Diagnostic selectors](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/cmake/LR4Diagnostic.cmake)

Representatives of #288, #289 and #290 expressly preserved source selection.
ADR-0009 HD-37 remains binding. Accepted ADR-0078 and ADR-0079 cover the named
Chorus research candidates. ADR-0080 covers a specific production Chorus
decision. Their topology and hosting authorizations do not extend to LR4.
The 2026-12-14 owner attestation covers the recorded 0.11.0 release scope.
The reviewed baseline already supports production wrapper observations within
the Phase V scope. The proposed diagnostic wrapper introduces a build-system
decision and requires Human Architecture Review and an Accepted, specifically
bounded amendment before implementation. [#288](https://github.com/skyRolly/Anamorph/pull/288) [#289](https://github.com/skyRolly/Anamorph/pull/289) [#290](https://github.com/skyRolly/Anamorph/pull/290) [HD-37](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md#L401-L419) [Architecture Review Gate](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/docs/policies/ARCHITECTURE_REVIEW_GATE.md) [Compatibility policy](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/docs/policies/COMPATIBILITY_POLICY.md#controlled-nonshipping-dsp-research)

## Bounded scope proposed for review

1. Approve one private comparison at exact integrated main on supported Linux
   x86-64 VST3. Use a dedicated prospective experimental worktree and separate
   build directories for a normal reference and an identified research VST3.
   In the research source copy, substitute the existing
   `AnamorphLR4DiagnosticDSP` interface for the single `AnamorphDSP` dependency
   of the `Anamorph` target at CMakeLists.txt:539. Materialize the existing
   diagnostic interface with its existing diagnostic option. Build only the
   VST3 in that copy. The approved production tree, normal build and release
   routing remain intact. Compile command inventory must show exactly one
   profile, its matched headers and source list and the corresponding
   definition state. A mixed object or unknown compiler receipt invalidates
   the comparison.
2. Keep the integrated DSP graph, order, JUCE pin and platform overlay, compiler
   settings, plugin IDs, parameter registry, format, state schema, preset
   format, tempo and automation contracts and ADR-0034 report values. Preserve
   ADR-0074 and ADR-0075 recovery timing, histories and protective boundaries.
   The request grants no semantic or latency carve-out. Every candidate
   deviation beyond the reviewed profile requires review.
3. Execute within a dedicated test host account with a single intended scan
   root. Use a verified supported named REAPER configuration and #287
   isolation preflight on Linux. Record OS, CPU, device, native audio driver,
   host/version, VST3 identity and exact loaded binary SHA-256 before every
   group. Use disposable projects and fixtures. Retain a digest-verified
   production backup outside the scan paths. Isolate the two binaries into
   separate host launches to avoid their identical identity colliding.
   After the test, clean the owned scan paths and verify the production scan
   and original persistent metadata before opening ordinary sessions.
4. Supply only a private, plainly marked research payload and signed or
   checksummed provenance to the named operator. Initial requested audience
   is the owner and whoever the owner names to perform this one study.
   Require source review, matching profile checks, registered HD-15, exact
   within-profile output and exceptional recovery, native State, pluginval
   and relevant realtime/analysis checks before installing a research artifact.
   Preserve failure receipts. Leave the existing installation and release
   inputs out of this process.
5. Exercise 48 kHz/128 frames and the existing 192 kHz stress cells at 64 and
   128 frames with 8x oversampling where actually supported. Start with
   four instances at 64 and eight at 128 using the same working audio and
   actual buffer/device settings. Check three/four bands, editor visible and
   hidden, partial Mix, control/structural transitions, bypass, restore and
   transport at validated settings. Use five ten-second alternating,
   matched repetitions per measured cell, record the negotiated settings,
   host realtime metrics, actual offered buffer periods, under-runs and
   timestamped spans. Keep fixture input and output hashes, RAM and code-size
   receipts and raw timing. Keep the measured notion of a callback distinct
   from a nominal period and an offline serial engine group.
6. Use only supported host/device telemetry or external scheduling
   observation on the owned process. Preserve a clean paired timing pass
   and measure any trace overhead independently. Put no logging, CPU sampling
   syscall, new atomic path, allocation, locks or I/O in a plugin audio
   callback. Use bounded deterministic audio for PDC and wrapper tests. Run
   extreme fault tests only in their offline test buffers.

The primary decision is a qualified human review of this one source-selector
exception and its containment. Confirm the exact reviewed research patch
and approved platform, host, audience, installation plan, test matrix and
acceptance policy in an Accepted research ADR or amendment before any
implementation. No approved research wrapper was found at the inspected
head. A broader platform experiment, public Actions research package,
new format or side-by-side identity, release, or removing HD-37 would
require separate authorization. Current evidence remains adequate for
continued production-binary testing and offline diagnostic measurement.
