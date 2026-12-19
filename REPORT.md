# Anamorph Phase V engineering report

## A. Integrated main

Main fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4, tree
86501163543510ecb0a8738e420f5b594345fd01. The owner integrated #290 as
05e96c6285aed66d08f3a6954b4801eeb7195b87 at 17:16:00 UTC and then
#289 into main at 17:26:56 UTC. The combined branch's push, CodeQL
and MSVC runs completed after the merge. The separate integrated
main Build & Validate 50517253295 passed 19 jobs with three configured
skips. CodeQL 50517253287 and MSVC 50517253288 passed. Both sanitizer,
Memcheck and fuzz profiles, TSan, RTSan, their canaries, native
platform suites and actual translated suites passed on the exact
integrated source. INTEGRATED_CI.md has the scope and receipts.
[Build & Validate](https://github.com/skyRolly/Anamorph/actions/runs/50517253295)

## B. RISK-022

The original #289 Intel job passed 7,642 DSP and 17,207 State checks
before failing AppKit check 23. The original executable, Mach-O UUID,
log, manifest and receipt verified from artifact 17317174390. The
replay returned 1 without a process timeout. The completion flag
was unobserved before keyboard routing. The log contains no stages.
Three prior instrumented nonreproductions remain distinct. One CF
interval measured about 1,040.203 ms elapsed and 0.107 ms thread CPU.
Blocking, descheduling and source handling remain unresolved.
Integrated main passed its own 635 AppKit checks.

PR 291 adds bounded trace evidence to the normal Intel replay.
It preserves the actual asynchronous and Save checks, three-second
wait, launcher watchdog and verdict. Portable controls distinguished
missing entry, incomplete insertion/publication, delayed entry,
delayed observation and a missing field. A SIGKILL control retained
the committed prefix. An omitted publication failed its intended
oracle. The launcher preserves its response to failed replay and
optional trace errors. Independent review verified corrected trace
readback, case attribution and backing allocation before publishing.
[Original failure](https://github.com/skyRolly/Anamorph/actions/runs/50505049007/job/155836639798) [Integrated Intel](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/job/155874441740)


The exact #291 normal Intel replay passed 635 checks. Original artifact
17324300879 verified all five manifest payloads and the x86_64
executable. The raw trace has 192 complete records, no drops, four
complete cases and matching nonzero post, wait and callback thread
identity. In the first case, post to callback entry was 975.412 ms,
insertion 0.412 ms, and the longest CF handled-source interval
515.080 ms elapsed with 0.227 ms thread CPU. The next three entries
followed the post in 0.011, 1.503 and 0.008 ms. The observed stages
prove live capture in that run. They leave the original failure
and callback source attribution unresolved.
[Observed replay](https://github.com/skyRolly/Anamorph/actions/runs/50521623984/job/155888063124) [Verified artifact](https://github.com/skyRolly/Anamorph/actions/runs/50521623984/artifacts/17324300879)

## C. LR4 numerical and performance qualification

| Bands | Production reference | Phase IV | Applicable Phase V | Ceiling | Margin |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 20,760,784 | 20,467,152 | 20,467,152 | 23,185,324 | 2,718,172 (11.72%) |
| 3 | 28,958,793 | 32,557,385 | 32,557,385 | 33,693,474 | 1,136,089 (3.37%) |
| 4 | 36,334,067 | 40,988,403 | 40,988,403 | 43,314,639 | 2,326,236 (5.37%) |

The integrated tree is identical to the measured Phase IV stack.
The six registered runs, frozen build and driver closure, and exact
runtime/compiler identities reverified. No new repeat was needed.
Three bands remain the tightest proportional constraint. The
paired-bank kernels and owner account for 59.82% of measured
three-band instructions. No further improvement was demonstrated.

Independent scopes cover same-platform MSVC, native Intel, Rosetta,
Apple arm64 and Linux AArch64 GCC diagnostic comparisons. The latter
is nonshipping research. The final two ARM comparisons ran the
identical integrated tree. Current integrated DSP/State, fault,
sanitizer and fuzz results preserve the established contracts.
HD15_VALIDATION.md and LR4_NUMERICAL_VALIDATION.md bind exact builds
and tested profiles.

## D. Native performance and tail latency

The retained KVM x86 eight-engine 192 kHz/64/8x candidate crossed
the 333.333 us period in 141,334 of 150,000 groups. Its median was
373.406 us, P95 1,423.651 us, P99 2,489.662 us and maximum
91,051.901 us. It exceeded the period at the median in all five
repetitions. This is a sustained offline stress result.

The Apple M1 Virtual tournaments had mixed rare crossings. Exact
finalist Apple Silicon medians improved 113.666 to 94.250 us at
four instances and 469.688 to 397.167 us at eight. P95/P99 were
131.708/164.500 to 111.333/138.500 us and 516.709/591.000 to
447.458/520.667 us. Crossings changed 269 to 23 and 317 to 441.
The comparisons reversed their rare-tail directions between
campaigns. No candidate crossing ordinal repeated across the
same stress cells in both campaigns. These observations leave
execution and scheduling attribution open. Actual paced callback
deadline evidence remains unavailable. See TAIL_LATENCY_ATTRIBUTION.md.


The new exact integrated x86 diagnostic experiment repeated that
single cell in six matched fresh processes with the timing observer
off and on. Audio, latency and scope matched all previous records.
With the observer on, guest-thread CPU medians were 372 to 376 us
against a 333.333 us period. Wall crossings were 84,886 of 90,000
without the observer and 85,906 of 90,000 with it. All of the latter
also exceeded the nominal period in the wider CPU bracket. The
longest repeat-two span was about 53 ms on both clocks. A different
span took 24.432 ms wall and 4.463 ms CPU. Bracket differences and
guest accounting limit attribution. These data distinguish sustained
offline processing work from some large residual wall spans.
TAIL_LATENCY_CPU_WALL.md records all metrics and binary identities.

## E. Wrapper latency and host PDC

The exact integrated Release Linux VST3 at SHA-256
9a41dd40adb6dbec8a389c7562700e5e5b9f00921d743c7f033059cda84c2dd8
was mapped by test-owned REAPER 7.86 inside verified #287 isolation.
The 48 kHz stereo offline renders measured 0, 4, 6 and 6 samples
at 1x, 2x, 4x and 8x. The unrounded host report and the raw
ignore-PDC audio offset agreed. Normal compensation aligned all
three reference and DUT pulse pairs per factor. A stopped-behavior
attempt lacked a prepared device. Its earlier cached report stays
in the evidence and does not establish latency behavior. The
experiment covers production wrapper and offline host compensation.
A prepared live device and diagnostic wrapper remain unqualified.

## F. Compatibility and native acceptance

Integrated State suites cover applicable state/parameter/preset
contracts and the normal regression cycles. The exact production
REAPER fixture additionally completed a private .rpp save/reopen
A to B to C to saved B. Reopened B recovered 2x oversampling,
Mix .25 and four samples of latency, with byte-identical VST3
state and rendered output. Physical input, automation, named-device
transport and audio/visual Level-5 acceptance remain
scoped separately. The earlier human 0.11.0 attestation remains
specific to its recorded release.

KI-009 did not reproduce in the controlled current shipping-binary
replay. The authenticated private X11/REAPER test verified transport,
focus and caret, each confirmation key's single file promotion,
Escape and unchanged external preset metadata. The post-run screenshot
inventory mismatch is preserved. The host observations were checked
from the raw rows. This evidence uses controlled native input.
KI-009 remains open. See host and LEVEL5_HANDOFF.md.

## G. Pull requests

Open #291, ready for owner review, head 788fc1bcf4c70bbb92df21e0b42a54d8030ade8b, tree
c05ca81d9d67c5a7354b0cff3ecf1907bcce459a, parent fdfad503.
Normal push 50521623984 passed 19 jobs with three configured skips.
The PR merge check, CodeQL, MSVC and dependency review passed.
Both hosted Memcheck profiles reported zero errors. The local citation
integration child exceeded its existing deadline. The separate hosted
citation self-test and direct anchor checks passed. PR_REGISTER.md
and risk-review/PR291-CI.md bind exact results and review.
[PR 291](https://github.com/skyRolly/Anamorph/pull/291)

## H. HD-37 decision

NOT READY - INCOMPLETE EVIDENCE. HD37_READINESS.md gives each scoped
decision. Native candidate callback and PDC evidence, physical
compatibility and Level 5, Human Architecture Review and owner
activation authorization remain separate outstanding requirements.
The proposed one-wrapper private research scope is in
LR4_RESEARCH_AUTHORIZATION.md. Current shipping routing is unchanged.

## I. Release custody

Draft 482511893 remains unpublished. Release receipts compare the
annotated tag target and all 11 asset records at both boundaries.
The development main commit is separate from the tagged source.
RISK-017 and RISK-021 retain their existing governance. RISK-022
remains open with renewed evidence collection.

## J. Recommended Phase VI

1. Review the exact hosted observation on PR 291. Use the committed
   trace from a verified actual failure if check 23 recurs. Retain its
   cause as unresolved until discriminating evidence establishes it.
2. Review the proposed controlled candidate VST3 study under HD-37.
   Obtain the approved research scope and suitable actual host/device
   evidence before using a candidate wrapper.
3. Complete exact-binary session, automation, accessibility, physical
   input and Level-5 acceptance for any approved shipping candidate.
4. Consider additional three-band work after specific, repeatable
   code generation or native evidence supports a bounded hypothesis.
