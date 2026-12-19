# RISK-022 independent evidence review

## Actual failed replay

The #289 native Intel replay failed at assertion 23 while waiting for the
asynchronous text callback completion flag. The complete decoded job log
shows 7,642 DSP and 17,207 State checks with zero failures before the
AppKit exit. Step 15 failed. Step 16 retained the failure artifact.
This meets the required-CI recurrence trigger. The recorded product
impact and failure stage remain unknown. [Native Intel job, attempt 1](https://github.com/skyRolly/Anamorph/actions/runs/50505049007/job/155836639798)

| Identity | Observed |
| --- | --- |
| Commit | b44cc32f756e47fdd008c7d2b3e05d0a4d7b8eb9 |
| Source tree | 29a487b843a6fce38d86fd014112cb50fdc58a5f |
| Artifact | 17317174390, 4,423,950 bytes, expires 2027-03-19T15:29:07Z |
| Artifact SHA-256 | 2577b41b298aeb46822a1b8a66db63b456fc8f324dc71c90c5cd9da8279ed245 |
| Original binary SHA-256 | b9e62bee5615c7c7176b1280b300fb6e37d1f928331aa8f50ae02792663bb061 |
| Original Mach-O UUID | 828CB22B-8D09-34D3-929D-2F81728903D3, x86_64 |
| Environment | macOS 15.8.3 build 24H241, image 20261215.0925.1, Intel i7-8700B, AppleClang 17.0.0 clang-1700.0.13.5, SDK 15.5, Release |
| JUCE | 9.0.7 ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a |
| Darwin overlay | e07e6e2783c3d13dfc132a4dc4cb46fd2eec4943f3f0d7a56322db05633f1015 |
| Prepared inventory | dc97aa206262f70be97351c019b889dc943df09b728e6baa4a5f2a679945edab |

On 2026-12-19 UTC independently verified the ZIP SHA, CRCs, four manifest
payloads, and the executable's LC_UUID and x86_64 header. Its 90-byte
raw replay log reports check 23. The replay exited 1 and the launcher
records timed_out false, no evidence errors, and UTC 16:03:10.581223
through 16:03:20.301914. The process watchdog is 120 seconds.
This handover retains the small raw log, receipt, outcome and manifest.
The original executable survives in the hosted archive. The previously
preserved full decoded terminal log matched 695,524 bytes and SHA-256
aa40c55c817756073e201ad67157ee51bd1180bcf9e6d64065280e505500d7a3.
The task-local gzip copy was independently checked at 113,387 bytes and
SHA-256 0c3b72e59cbb69acd0c9029067527d9489b363dd881727a00801d7dc0e2694cd.
[Retained failure artifact](https://github.com/skyRolly/Anamorph/actions/runs/50505049007/artifacts/17317174390)

## Exact fixture boundary

The replay fixture blob d4af0e12d6b2bced40a45dcc922ceab5c2f246a6 matches
the 4c585246 and 09c96912 failures, b44cc32f, and Phase V integrated
fdfad503. The accepted post is checked before the wait. The captured
SafePointer gates insertText, while the completion flag is set after
that conditional operation. A null field alone permits publication
and leaves the separate text assertion to detect the missing field.
The failed wait precedes that assertion, confirmation-key routing,
and both Save queue boundaries.

The 3,000 ms wait checks its deadline between the existing CF drain,
AppKit dequeue, and AppKit send sequence. It tests readiness once more
after the loop. One operation can exceed the nominal budget before the
final observation. Check 23 establishes that the flag remained false
at that final observation. Entry, publication, exact event-pump stage,
and actual target resolution inside JUCE remain unobserved. [Exact fixture](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/tests/editor_darwin_return_key_tests.mm#L652-L689)

## Historical instrumented nonreproductions

The three earlier focused runs passed 635 checks each. Independently
verified every hosted ZIP SHA-256 and CRCs, receipt source identities,
native x86_64 Mach-O UUID, and executable SHA-256. The first ZIP has
individual identity receipts. The latter two each have a full 25-payload
manifest, independently verified.

| Run | Observer commit | Artifact | Observed |
| --- | --- | --- | --- |
| 49226663363 | 80a404c5d360eefc84cdca147577a7572bbb4ede | 16724586615 | Earlier heartbeat observer, inconclusive nonreproduction |
| 49270665029 | d23652ce1a6a04a0d30f8921bcd7bd8bc807f873 | 16742878982 | 184 committed pump records, zero dropped |
| 49275518725 | 964ec1cda916694311a00ca31067ae5ebfe0a21c | 16747921100 | 610 committed pump records, zero dropped |

The first pump trace independently decodes to 1,642.984254 ms from post to
callback entry and 0.276436 ms in insertion. The second decodes to
1,620.842757 ms and 1.741515 ms. One CF handled-source iteration before
that callback took 1,040.202574 ms elapsed and 0.106662 ms thread CPU.
The handled source and the origin of the gap remain unidentified.
CPU time leaves blocking and descheduling both plausible. The historical
killed-writer control shows an open CF operation in a committed prefix.
These traces are from distinct instrumented binaries. [Historical gate and observer record](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/worklogs/MAIN_4C585_INTEL_APPKIT_GATE.md)

## Current integrated replay

The exact integrated fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4 replay
passed 635 checks on native Intel normal run 50517253295 attempt 1,
job 155874441740. Artifact 17321799257 is 4,424,340 bytes with SHA-256
a414280b600a1f7885cc4b1a0bbcfe0b14136d6da9e767d37b77dcf88f574831.
Reverified all four payloads, binary SHA-256
b7c0ff9b468afbb8d7a387ab6942247002aa6ac926c9f578591ca12f8c89af94 and
Mach-O UUID 894B8925-5560-3E6D-A4E1-A2EF1B85CC90. This distinct
executable leaves the #289 failure and its unknown stage intact.
Risk remains OPEN. [Integrated replay artifact](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/artifacts/17321799257)

## PR 291 normal native evidence

At reviewed head 788fc1bcf4c70bbb92df21e0b42a54d8030ade8b, the normal
native Intel job passed the 635-check replay. The exact replay exited 0
on 2026-12-19 at 18:25:01.437177 UTC with no timeout or evidence errors.
Verified artifact 17324300879 at 4,430,079 bytes and SHA-256
5ab2c96d184b1b633e34965f7f9ef4f75d3db271f879a28c2cc69abf6213d789.
All five manifest payloads and ZIP CRCs matched. Its binary SHA-256 is
257e834c6650eb74d749601968421e7082106623d531dd1771fc076d5437dae4 and
native x86_64 UUID is E5B4B4B8-09A1-3EB9-8C9E-40FB350BC688.
[Normal native run artifact](https://github.com/skyRolly/Anamorph/actions/runs/50521623984/artifacts/17324300879)

The raw trace contains 192 committed records with zero dropped. All four
cases show the accepted post, valid captured view and field guard, entry,
insert begin and end, publication and successful wait observation.
Posting, waiting and callback use the same observed nonzero thread ID
73,976. Every begun operation has its end in the committed trace.

| Text case | Accepted post to entry (ms) | Insert elapsed (ms) | Wait elapsed (ms) | Longest CF drain elapsed / thread CPU (ms) |
| --- | ---: | ---: | ---: | ---: |
| Return first | 975.412296 | 0.412307 | 975.858600 | 515.080270 / 0.226726 |
| Return second | 0.011492 | 0.102475 | 0.146419 | 0.124318 / 0.124164 |
| Keypad first | 1.502742 | 0.172766 | 1.704864 | 1.425134 / 0.959023 |
| Keypad second | 0.008263 | 0.095739 | 0.123016 | 0.108704 / 0.108729 |

The first delay occurs in a successful observed replay. The CF status
reports a handled source whose identity is unknown. This validates live
capture and leaves the historical failure unlocalized. RISK-022 stays OPEN.

The five local 17324300879-prefixed files preserve the original raw log,
outcome, binary receipt, manifest and a lossless gzip trace. The
2,105-byte gzip SHA-256 is
d7c5ca9087afdfd17e1ba15fe779a703ee7ea3fde7af379ea4ba8a39363d0ea7.
Decompression reproduces the exact 524,320-byte trace and SHA-256
f430e6102039f7f45cc57fd7cace11e838e3ffdb1cafbd5eba3790d6d5260037.
