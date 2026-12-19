# Phase V HD-37 activation readiness

**NOT READY - INCOMPLETE EVIDENCE.** The candidate's measured offline headroom
and recovery coverage are established for their recorded profiles. The
candidate wrapper, actual host deadlines and PDC, artifact-specific host
compatibility and physical acceptance remain outstanding. The test-only
RISK-022 investigation follows its own mandatory replay and recurrence rules.

## Identity and source boundary

This assessment uses integrated main `fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4`,
tree `86501163543510ecb0a8738e420f5b594345fd01`. Its source tree matches the
exact Phase IV ARM finalist. #290 merged to the #289 branch through
`05e96c6285aed66d08f3a6954b4801eeb7195b87`. #289 subsequently integrated
that branch into main. `Anamorph` links the approved `AnamorphDSP` selection
for VST3, AU and Standalone. The diagnostic test and tool switches default
off independently and choose matching headers and implementations. The
approved shipping crossover files, JUCE 9.0.7 pin
`ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a` and HD-37 boundary are preserved.
[CMake target graph](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/CMakeLists.txt#L407-L431) [Diagnostic options](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/cmake/LR4Diagnostic.cmake) [HD-37](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md#L401-L419)

## Evidence matrix

The status applies to the requirement and scope described in each row.
Source-bound tests, independently verified Phase IV raw timing readback and
limited production-wrapper evidence each retain their own identity.

| Requirement | Status | Evidence | Remaining requirement |
| --- | --- | --- | --- |
| Integrated main CI | PASS | Exact integrated main's Build & Validate 50517253295 attempt 1 completed at 18:04:00 UTC with 19 passes and three configured skips. CodeQL 50517253287 and MSVC 50517253288 succeeded. The historical #289 Intel failure retains its separate scope. | Preserve the actual mandatory replay result of each future exact head. RISK-022 remains open. |
| Registered HD-15 | PASS | The identical finalist tree carried the frozen measured inputs. Counts 20467152, 32557385 and 40988403 Ir versus ceilings 23185324, 33693474 and 43314639. Three bands have the tightest 3.37% margin. | Repeat if a registered runtime, driver, compiler, dependency or build input changes. |
| x86 SIMD | PASS | Phase IV counted the exact combined tree twice in each registered case and verified its generated x86 text. Verified diagnostics on native Intel, MSVC and Rosetta, including generic fallback and non-vacuity. | Preserve exact arithmetic and the supported ISA floor for the next candidate. |
| ARM64 NEON | PASS | The identical finalist tree passed full and focused Apple Silicon and exploratory Linux AArch64 diagnostic tests with paired steady/transition equality. GCC and AppleClang carry distinct evidence receipts. | Cover any later ROI or activation change on its exact source and supported wrapper. |
| Scalar fallback | PASS | SIMD-disabled and native scalar comparisons verified with preserved cutoff, bit, state and scalar-path witnesses. | Retain exceptional continuations and lane ownership in altered sources. |
| Exceptional recovery | PASS | Existing and Phase IV H4, Mix-zero, LR4 and re-prepare tests exercised paired/scalar commits, failure isolation, repaired-block timing and independently valid histories. | Preserve omission and owner-path tests on any changed build. |
| Native callback performance | EXTERNALLY BLOCKED | Hosted offline engine measurements describe diagnostic processing costs. A REAPER attempt with no prepared live audio device yielded unavailable telemetry and stopped transport. The completed production PDC render runs offline. | Approve the candidate research wrapper and obtain exact paired, paced named-host callback/driver measurements. |
| Tail-latency acceptance | PARTIAL | Verified raw group data. Typical times improved while rare threshold counts reversibly changed by cell and campaign. Same-ordinal comparisons leave the cause open. The x86 192 kHz/64 eight-engine cell stays over the group period in every repetition at its median. | Correlate real callback spans, on/off-CPU scheduling, device periods and dropouts at the supported stress cells. Preserve all repetitions. |
| Realtime safety | PARTIAL | Source rule and live integrated canaries pass in scope. Phase IV diagnostic RTSan, allocation and exact-source differential proof exercise the selected engine. | Validate the actual candidate wrapper and final supported realtime environment. No new timing instrumentation on the production audio path. |
| Wrapper latency | PARTIAL | Exact shipping production Linux VST3 in REAPER 7.86 at a 48 kHz render. After render prepare, the host read unrounded 0/4/6/6 samples at 1x/2x/4x/8x. The uncompensated output offsets matched those reports. | Capture the exact authorized candidate wrapper and extend the baseline beyond the steady Mix-zero offline case. |
| Actual host PDC | PARTIAL | On that production VST3, three pulse pairs per factor aligned at exactly equal frames in four compensated REAPER renders. Four ignore-PDC renders recovered raw 0/4/6/6-sample differences. | Actual candidate compensation, live playback/device evidence, other hosts and transitions remain unexecuted. |
| Compiler portability | PASS | The shipped build matrix is green. Within-profile x86 diagnostics verified Windows MSVC, native Intel and Rosetta. ARM diagnostic comparisons ran AppleClang and exploratory native GCC AArch64. | Keep Linux and Windows ARM64 out of shipping scope. |
| State compatibility | PARTIAL | Registry and serialized-field inputs are unchanged, integrated State and exact-candidate diagnostic State pass. The production REAPER VST3 chunk readbacks retained the requested oversampling field before and after every render in both PDC modes. | Verify the exact candidate wrapper against saved preset/session content and host automation in the target host. |
| Session compatibility | PARTIAL | Exact shipping VST3 in owned REAPER 7.86 passed private .rpp A to B to C to saved B. B recovered factor/Mix, exact VST3 state and identical aligned render. | Historical session, candidate and intended format/host matrix remain outstanding. See HOST_QUALIFICATION.md. |
| Automation compatibility | NOT EXECUTED | Parameter registry and saved-state source are preserved. | Replay recorded lanes with transitions, transport, Undo and restore on the exact named-host build. Scope any resulting exception separately. |
| Native host acceptance | PARTIAL | Controlled X11 REAPER 7.86 used the exact integrated Linux production VST3 for the KI-009 focus/transport/preset trial and the 48 kHz offline PDC test. The focus trial bounded nonreproduction and used synthetic X11 input. | Physical input, actual supported device timing, proposed candidate wrapper and applicable formats, hosts and visual/audio verdicts remain unverified. |
| Physical input acceptance | NOT EXECUTED | Owned synthetic input and AppKit test replay may give bounded evidence. | Human physical keys, focus, host transport and accessibility on the exact loaded binary. |
| Level-5 acceptance | OWNER DECISION REQUIRED | Owner's December 14 0.11.0 attestation retains its original scope. | Exact candidate human listening and GUI verdict with recorded build, session, host and device. |
| Architecture Review | OWNER DECISION REQUIRED | Existing approvals cover documented diagnostic and earlier Chorus/release scope. | Review the precise proposed LR4 wrapper experiment under HD-37 and compatibility policy before implementation. A later production selector decision requires separate review. |
| Owner activation authorization | OWNER DECISION REQUIRED | Phase V authorizes diagnostics and investigation. | Request a separate explicit production decision after the relevant native, compatibility and architecture evidence. |

[Integrated Build & Validate](https://github.com/skyRolly/Anamorph/actions/runs/50517253295) [CodeQL](https://github.com/skyRolly/Anamorph/actions/runs/50517253287) [MSVC](https://github.com/skyRolly/Anamorph/actions/runs/50517253288) [Phase IV qualification](https://github.com/skyRolly/Anamorph/tree/619201b0bd72a8959b53e2422d4f3bd07e4cc262)

The observed production module SHA-256 is
`9a41dd40adb6dbec8a389c7562700e5e5b9f00921d743c7f033059cda84c2dd8`, from
integrated Linux artifact 17322136921. The REAPER executable SHA-256 is
`5a3e7719e21f1f29c18aabae13ea683108e1ffdfbbbbbe70f39590b340d44482`.
The two named-host results preserve the #287 preflight and the actual loaded
module receipt. The raw render verifier observes pulse positions and records
per-render digests. The measured claim is about alignment. The second probe
corrected its prepare-time premise after the first stopped-device attempt;
both receipts remain in the host evidence. [Integrated Linux artifact](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/artifacts/17322136921)

## Required decisions and evidence

- Human Architecture Review of the concrete private wrapper research in
  LR4_RESEARCH_AUTHORIZATION.md. Until then, continue production-baseline and
  diagnostic-engine evidence in their authorized scopes.
- Candidate-bound actual native callback and PDC traces, with within-platform
  expected rates and comparable reference, plus preset, session, automation,
  editor and input checks in LEVEL5_HANDOFF.md.
- Platform-specific host acceptance and a recorded human listening and visual
  verdict on the proposed final artifact. Preserve current release custody.
- A separate owner activation decision after the pending evidence. The initial
  research decision does not change normal CMake routing or create a release.

The compatibility-matrix text that names A7-5E emulation as the only Linux
AArch64 execution predates the later native-ISA exploratory GCC diagnostic job.
The platform exclusion remains in effect. No compatibility-matrix change is
proposed in this scope. [Current matrix](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/docs/architecture/COMPATIBILITY_MATRIX.md#L55-L61) [Exploratory diagnostic job](https://github.com/skyRolly/Anamorph/actions/runs/50507264926/job/155843494798)
