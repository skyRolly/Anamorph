# Exact integrated-main validation

Source fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4, tree
86501163543510ecb0a8738e420f5b594345fd01. Normal main push evidence only.
Readback 2026-12-19T18:06:28+00:00.

| Workflow, attempt | Conclusion | Job results |
| --- | --- | --- |
| [Build & Validate](https://github.com/skyRolly/Anamorph/actions/runs/50517253295), 1 | success | 3 skipped, 19 success |
| [CodeQL Advanced](https://github.com/skyRolly/Anamorph/actions/runs/50517253287), 1 | success | 2 success |
| [Microsoft C++ Code Analysis](https://github.com/skyRolly/Anamorph/actions/runs/50517253288), 1 | success | 1 success |

| Job | ID | Conclusion | Completed UTC |
| --- | ---: | --- | --- |
| linux | [155874441306](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441306) | success | 2026-12-19T17:39:46Z |
| macos-crossslice | [155874441489](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441489) | success | 2026-12-19T17:33:13Z |
| docs | [155874441546](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441546) | success | 2026-12-19T17:27:28Z |
| fuzz (LR4 diagnostic) | [155874441563](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441563) | success | 2026-12-19T17:30:19Z |
| native-evidence-smoke (ubuntu-latest) | [155874441575](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441575) | success | 2026-12-19T17:35:53Z |
| macos-juce-preparation | [155874441597](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441597) | success | 2026-12-19T17:34:40Z |
| macos | [155874441601](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441601) | success | 2026-12-19T18:03:59Z |
| native-evidence-smoke (macos-latest) | [155874441609](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441609) | success | 2026-12-19T17:32:36Z |
| sanitizers | [155874441612](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441612) | success | 2026-12-19T17:59:41Z |
| sanitizers (LR4 diagnostic) | [155874441641](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441641) | success | 2026-12-19T17:51:23Z |
| windows-avx2-ab | [155874441648](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441648) | success | 2026-12-19T17:39:37Z |
| windows | [155874441650](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441650) | success | 2026-12-19T17:55:17Z |
| tsan | [155874441667](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441667) | success | 2026-12-19T17:36:18Z |
| source-lint | [155874441729](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441729) | success | 2026-12-19T17:35:29Z |
| realtime | [155874441731](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441731) | success | 2026-12-19T17:29:04Z |
| macos-intel | [155874441740](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441740) | success | 2026-12-19T18:01:05Z |
| linux-lto-tests | [155874441755](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441755) | success | 2026-12-19T17:41:10Z |
| native-evidence-smoke (windows-latest) | [155874441820](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441820) | success | 2026-12-19T17:41:56Z |
| fuzz | [155874441841](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441841) | success | 2026-12-19T17:38:32Z |
| macos-review-coinstallation | [155874442604](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874442604) | skipped | 2026-12-19T17:27:00Z |
| macos-review-selections | [155874443191](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874443191) | skipped | 2026-12-19T17:27:00Z |
| merge-check | [155874443579](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874443579) | skipped | 2026-12-19T17:27:00Z |
| Analyze (c-cpp) | [155874440469](https://github.com/skyRolly/Anamorph/actions/runs/50517253287/job/155874440469) | success | 2026-12-19T17:54:26Z |
| Analyze (actions) | [155874440736](https://github.com/skyRolly/Anamorph/actions/runs/50517253287/job/155874440736) | success | 2026-12-19T17:27:53Z |
| Analyze | [155874440625](https://github.com/skyRolly/Anamorph/actions/runs/50517253288/job/155874440625) | success | 2026-12-19T18:01:23Z |

## Executed scope

| Environment or profile | DSP | State | Native replay |
| --- | ---: | ---: | --- |
| Linux Release, Clang 22.1.8 | 7,667 | 17,362 | Native X11 controls in their own gated steps |
| Linux LTO suites | 7,667 | 17,362 | Suites only |
| Windows x64 Release | 7,642 | 17,197 | 116 Win32 checks |
| macOS Release, native ARM64 | 7,642 | 17,207 | 635 AppKit checks |
| macOS Release, Rosetta x86_64 | 7,642 | 17,207 | DSP then State only |
| macOS Release, native Intel | 7,642 | 17,207 | 635 AppKit checks |
| ASan + UBSan, production | 7,642 | 17,362 | Suites only |
| ASan + UBSan, LR4 diagnostic | 8,615 | 17,385 | Suites only |
| Memcheck, production | 7,614 | 17,362 | Suites only |
| Memcheck, LR4 diagnostic | 8,587 | 17,385 | Suites only |
| RealtimeSanitizer, production | 7,614 | n/a | DSP suite only |

All listed checks had zero failures. Memcheck reported zero errors
in each of its four suite executions. Its existing allocation-guard
exclusion is tool-specific. The separate armed allocation controls
ran in ordinary and sanitizer builds. The TSan and RTSan canaries
reported their seeded violations and the clean lanes passed.
Production and diagnostic fuzz recorded 6,769 and 6,688 fuzz runs
respectively. Windows blocking A/B twin dump passed its declared
comparison. Cross-slice macOS is informational. Required pluginval
and packaging stages completed, including installed macOS receipts.
Source-lint completed 893 citation liveness cases and verified 702
anchors. The earlier local citation timeout remains historical.

The raw combined Build & Validate log retrieved via gh was
13,747,328 bytes, SHA-256
fcdff09c4bba23f46bc126dfef64da6c40cb082ee0335224575249524f86380b.
Job and gate-step UTC data are in integrated-ci-receipt.json.

## Exact original artifact verification

- Native Intel 17321799257, 4,424,340 ZIP bytes, SHA-256
  a414280b600a1f7885cc4b1a0bbcfe0b14136d6da9e767d37b77dcf88f574831.
  ZIP CRCs and all four manifest payloads verified. Exact executable SHA-256
  b7c0ff9b468afbb8d7a387ab6942247002aa6ac926c9f578591ca12f8c89af94,
  UUID 894B8925-5560-3E6D-A4E1-A2EF1B85CC90. macOS 15.8.3 build 24H241,
  macos15 image 20261215.0925.1, Intel Core i7-8700B, AppleClang 17.0.0,
  SDK 15.5. The executable completed 635 AppKit checks, exit 0, with
  timed_out=false and no evidence errors. Both 0x24 and 0x4c same-window
  routing were witnessed. This is a different execution from the
  historical #289 check 23 failure.
- Native ARM64 and Rosetta 17321984134, 7,292,143 ZIP bytes, SHA-256
  349d0751adf0433974f2dc3ea1203943e6847617e638e933e4e601ec1ded5cc9.
  All 24 manifest payloads and ZIP CRCs verified. The universal DSP
  binary hash was 3a35ebd28a747718ccb41acf68b9930274867340acfdd3386d0ce68be9092db3,
  the Rosetta slice hash 94571a7260d893a6131647de2826e26c23f560fd6a943b2203caad2c60186290.
  The two complete DSP/State logs each passed 7,642 and 17,207 checks.
  Test 69 logged zero audio and publication mismatches per architecture.
- Both Mac artifacts record JUCE 9.0.7 pin ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a,
  Darwin overlay SHA-256 e07e6e2783c3d13dfc132a4dc4cb46fd2eec4943f3f0d7a56322db05633f1015
  and prepared inventory dc97aa206262f70be97351c019b889dc943df09b728e6baa4a5f2a679945edab.
- Linux distribution 17322136921, 6,167,010 ZIP bytes, SHA-256
  3d691492384bbe36a54d6d6b45c491eea5f65b141fc80a11a897b08062808e66.
  ZIP CRCs verified. The shipping-source VST3 ELF SHA-256 is
  9a41dd40adb6dbec8a389c7562700e5e5b9f00921d743c7f033059cda84c2dd8.
  Its producer is exact main, Release with Clang 22.1.8.
- Analysis ZIP hashes and CRCs verified for MSVC 17322827748 and
  CodeQL C++ 17322462792 / Actions 17321830225. Respective result counts
  572, 71 and zero. No primary location is in the five changed files.
  This is analyzer scope on the configured builds.

The original #289 Build & Validate 50505049007 remains a failed run.
Artifact 17317174390 retains that actual Intel check 23 failure and
its original executable. Neither the combined 05e96c62 pass nor
this integrated pass localizes the lost callback completion. RISK-022
and RISK-021 remain open with distinct dispositions. Main's candidate
source was confirmed against the live ref after the check readback.

[Historical Intel failure](https://github.com/skyRolly/Anamorph/actions/runs/50505049007/job/155836639798)
[Integrated Intel evidence](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/artifacts/17321799257)
[Integrated macOS evidence](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/artifacts/17321984134)
[Integrated Linux artifact](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/artifacts/17322136921)
