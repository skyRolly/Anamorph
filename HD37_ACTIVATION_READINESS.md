# HD-37 activation readiness after source review

The x86 and ARM64 optimizations are diagnostic-only candidates.
Production activation still requires exact shipping-build evidence,
named-host performance and PDC measurements, Human Architecture Review
and explicit owner authorization. The approved production selection stays
in force under ADR-0009 HD-37.

Reviewed identities as of 2026-12-19 UTC:

- Integrated main `1a07921358982a4a945c17932f3fc235de6c9bcf`, tree
  `3931025022b5f258700d9fe16d2801000d6bd56f`.
- x86 draft #289 `b44cc32f756e47fdd008c7d2b3e05d0a4d7b8eb9`, tree
  `29a487b843a6fce38d86fd014112cb50fdc58a5f`.
- Stacked ARM64 draft #290 `9c58f251708abd49a262b51d95ded3d3328a1cd4`, tree
  `86501163543510ecb0a8738e420f5b594345fd01`, based on #289.
- Earlier direct ARM64 native candidate `f635cac1dc619838b157e3ab19ffbcc5f35f0d09`,
  tree `fee869bc0efe97fd7db9f4b55ae3d10eb0d64cd0`. The selected ARM64 leaf
  and runtime routing match its tested scope. The composed #290 Wet test
  uses the corrected setup from #289.

The status column applies to the evidence scope in the same row. Normal
exact-head CI and the native finalist evidence register should be refreshed
at any later integration decision.

| Area | Status | Evidence | Remaining requirement |
| --- | --- | --- | --- |
| Shipping source selection | PASS | VST3, AU and Standalone consume `AnamorphDSP` and the `lr4_production/` units. Diagnostic DSP/State/fuzz and bench/dump switches independently default off. Both reviewed deltas preserve all production source and routing objects. | Preserve those exact boundaries in a diagnostic merge. A later activation explicitly changes them through Human Architecture Review. |
| HD-15 compliance | PASS | Both exact review runtimes passed the registered GCC 14.2 procedure. The composed stack repeated all six counts with identical sinks and executable text. | Repeat the registered measurement if shared or x86-active code changes. |
| Two-band headroom | PASS | 20,467,152 of 23,185,324 instructions. Margin 2,718,172, or 11.724%. | Preserve the matched procedure. |
| Three-band headroom | PASS | 32,557,385 of 33,693,474 instructions. Margin 1,136,089, or 3.372%. | Preserve the matched procedure and monitor this narrowest margin. |
| Four-band headroom | PASS | 40,988,403 of 43,314,639 instructions. Margin 2,326,236, or 5.371%. | Preserve the matched procedure and original #288 result. |
| x86 SIMD correctness | PASS | Independent grouped mask, zero inactive lanes, input alias and rollback review. Composed exact source passed the 594,428-check leaf oracle. All 20 native x86 baseline/candidate output-hash pairs matched. | Close final exact-head normal platform and sanitizer checks before any integration recommendation. |
| ARM64 NEON correctness | PASS | Both exact finalist native runs passed focused/full DSP and State with equal within-platform dumps. The byte-equivalent tournament ARM leaf passed 980 focused LR4, 342 H4, 430 Mix-zero recovery, 21 re-prepare and 8,619 DSP checks plus State exit 0. 32 steady and five transition digests matched the scalar baseline. Same-toolchain GCC and Clang AArch64 QEMU also passed. | Verify any later supported ARM ABI or code-generation change on that target. |
| Scalar correctness | PASS | Selected code leaves rejected/ineligible continuations intact. Forced SIMD-disabled composed x86 header probe passed 893,244 checks with zero pair admissions, and prior exact AArch64 diagnostic leaf did likewise. | Preserve fallback order for any follow-up. |
| Cross-platform differential results | PASS | Exact local comparisons ran on MSVC, native Intel, Rosetta, native Apple arm64 and native Linux GCC AArch64.  Matched x86 and earlier native ARM64 within-toolchain output hashes, plus independent histories against pinned JUCE including subnormals, signed zero and changes in rates. | Keep equality scoped to the corresponding baseline, platform and FP mode. |
| Exceptional recovery | PASS | Exact finalist H4, LR4 and N2 passed in both native ARM compiler profiles.  Source ownership trace and earlier ARM full H4/recovery suite. Emulated omitted input guard failed four intended FP-status witnesses. Early commit failed the rollback control. | Keep original and composed evidence identities distinct. Qualified shipping paths retain their independent gate. |
| Native performance | PARTIAL | x86 guest serial engine group medians improved in all four cells. Native ARM64 tournaments improved all six compared medians. The 192 kHz four-instance ARM64 stress tail increased from 1 to 27 crossings per 150,000. The eight-instance cell improved from 182 to 3 per 75,000. The x86 oversampled candidate crossed 141,334 times per 150,000, baseline 150,000. | The exact finalist repeated 269 to 23 four-instance and 317 to 441 eight-instance crossings with improved typical timing. Require actual plugin callbacks before production activation. |
| Realtime safety | PARTIAL | Both leaves add bounded ordinary instructions only. No new allocation, synchronization, I/O, runtime dispatch, FP policy or threads. Per-branch checks precede commits and audio owners remain unchanged. | The exact x86 diagnostic RTSan canary and full suite and both normal profile sanitizers passed. Measure proposed production host wrappers, including load. |
| Code size | PARTIAL | x86 matched benchmark `.text` increased from 272,010 to 272,714 bytes. Earlier ARM64 benchmark executable increased from 283,328 to 300,864 bytes. Small ARM wrapper disassembly reports no new stack references/calls along successful paths. | Exact Apple ARM finalist benchmark text is 182,348 bytes, up 4,596. Measure the affected shipping ABI sizes during any activation proposal. |
| Compiler portability | PARTIAL | GCC x86 generic and Haswell feature variants, emulated GCC/Clang AArch64 and native Apple Clang 21.0.0. ARM32 and Windows ARM remain on the established fallback. | Linux GCC 13.3 native AArch64 and Apple Clang 21 finalist compiled and passed. Windows ARM and ARM32 fallback execution remains untested. |
| State compatibility | PARTIAL | Shipping state, presets, serialization, parameter IDs and latency are byte-identical. Earlier diagnostic ARM State exited 0. | Exact diagnostic State suites passed in both native ARM environments. A shipping selection change needs separate hosted session comparison. |
| Latency and PDC | NOT EXECUTED | The diagnostic source preserves latency paths. Neither offline engine group harness measures a plugin wrapper or host compensation. | Verify exact output offset, reported latency and host PDC across formats, re-prepare and supported oversampling settings. |
| Native host acceptance | NOT EXECUTED | P4-50 tested scoped KI-009 behavior in REAPER 7.86 on the earlier shipping VST3 using controlled XTEST. It preserved real preset-directory metadata and recorded bounded nonreproduction. | Physical/declared-device tests and named-host acceptance on actual proposed production binaries, including wrapper scheduling, transport, PDC, user workflows and listening/visual checks. |
| Architecture review | OWNER DECISION REQUIRED | ADR-0009 HD-37 keeps numerical activation deferred. ADR-0074 HD-15 and the separate native deadline condition remain active. | Review a concrete production implementation and selector with exact DSP, state, performance, PDC and compatibility evidence. Record any new decision and its scope. |
| Owner authorization | OWNER DECISION REQUIRED | Phase IV scoped diagnostic work. Production activation, integration and releases have separate authority. | Obtain explicit decisions for each applicable boundary. |

Use #289's diagnostic delta before #290's stacked review. The #290 staged
production source preservation and exact AI source review are recorded
separately. The exact native finalist passed. PR 289 remains held by recorded AppKit
RISK-022. The pass/fail history remains in CI_REGISTER.md. [#289](https://github.com/skyRolly/Anamorph/pull/289) [#290](https://github.com/skyRolly/Anamorph/pull/290) [Earlier ARM native readback](https://github.com/skyRolly/Anamorph/actions/runs/50506301724) [Exact ARM finalist qualification](https://github.com/skyRolly/Anamorph/actions/runs/50507264926)
