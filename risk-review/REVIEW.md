# Independent source review of PR 291

Reviewed 788fc1bcf4c70bbb92df21e0b42a54d8030ade8b, tree
c05ca81d9d67c5a7354b0cff3ecf1907bcce459a, sole parent
fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4. Verified the exact changed
blobs and scope from GitHub. The author patch SHA-256 is
43720788ed318902c359265ce064cfa306378eb98b23b5ce6f78097389ec7c60.

| Implementation file | Reviewed blob |
| --- | --- |
| scripts/run-darwin-key-probe.py | f2021551fd9c703b617eccb309bf37bfa61a85c6 |
| tests/appkit_pump_trace.h | 145ac90705a509f6d6bbce24ccf228a8a55aff96 |
| tests/editor_darwin_return_key_tests.mm | 9ca1c6eaae8570cacac0a66d3e479ad7ebc60f8d |

## Findings and disposition

- An initial patch could let an optional trace hash error abort mandatory
  receipt generation. The reviewed revision reports that error separately
  and keeps the original required manifest and replay status. Its launcher
  self-test injects an OSError only for the trace. It preserves the successful
  process outcome and required receipt. Timeout capture still retains any
  available trace without changing the watchdog status.
- An initial marker recorded the receiver lookup with the preceding
  case number. The revised marker reports captured view presence after
  each case begins. The callback's own SafePointer guard is a separate
  stage. Actual NSTextInputClient target resolution inside JUCE remains
  outside the observer.
- Initial sparse allocation could leave the mmap's first store exposed
  to an out-of-space fault. The reviewed implementation checks bounded
  backing writes and fsync before mapping and reports a setup exception
  as unavailable observation. The original replay continues when setup
  throws. A partial initialization without a valid header remains
  observation unavailable.
- Release/commit order writes each complete mapped record before publishing
  its count. The existing launcher reaps the process before reading its
  files. It can retain committed records after the watchdog kills a writer.
  The prefix is bounded at 16,384 records. The dropped count discloses
  incomplete coverage. Standalone review verifies the on-disk header,
  bounds, points, case keys, monotonicity, and open/closed pairs before
  interpreting the prefix. Synthetic readback controls exercised missed
  entry, unfinished insertion, completed publication before a final wait
  observation, and truncated or malformed evidence.
- Original conditions and side effects remain in order. Post failure
  keeps its original assertion. The same captured view receives the
  same insertText behind the same SafePointer guard. The flag is stored
  unconditionally afterward. The 3,000 ms deadline calculation, original
  readiness checks, original CF/default-mode order, dequeuing and sending,
  distinct text validation, Return routing and two Save fence checks
  remain intact. The original readiness predicate has one final call
  after the loop. Observer overhead can affect that schedule. CPU and
  elapsed clocks supply evidence while leaving source and cause unknown.
- The trace is test-owned. The original AppKit/JUCE message thread writes
  it. Recorded thread IDs and missing CPU sentinel allow a partial
  observation. A shared owner keeps it live across the queued callback.
  The normal launcher opts in through the existing evidence-directory
  invocation. The test, launcher and four documentation changes are
  the entire PR. Architecture, accepted ADR, dependency, workflow, and
  production paths remain unchanged.

The source review finds no remaining corrective issue in this exact
revision. Native CI is independent validation of the new executable,
and this approval is AI technical review. RISK-022 remains OPEN.
[Exact reviewed change](https://github.com/skyRolly/Anamorph/pull/291/files)

Hosted exact-head source-lint job 155888062587 executed the citation
self-test and matched all 893 cases. Its direct integrated-base check
preserved all 702 anchors. This is the actual source-lint workload on
the candidate. [Source-lint job](https://github.com/skyRolly/Anamorph/actions/runs/50521623984/job/155888062587)

## Exact PR analyzer evidence

GitHub PR preview db32e45505ce4c8847a13a40f1b0b31e6b1c7c20
has parents fdfad503 and 788fc1bc and the reviewed tree c05ca81d.
The PR merge check, dependency review, both CodeQL language jobs and
MSVC analysis all succeeded on attempt 1. Verified the preview-bound
SARIF ZIPs by SHA-256 and CRC and checked primary paths against all
seven PR files.

| Analysis | Artifact | ZIP SHA-256 | Results / primary results / changed-file primary findings |
| --- | --- | --- | --- |
| CodeQL Actions | 17322838964 | 9e89e4719ee48c95a51adca7ac0eda31b674f8c0257ba7afaf361276f87253e0 | 0 / 0 / 0 |
| CodeQL C/C++ | 17324447099 | 5f1a878156a58420aa0ee9032f64f84f98936ca2ab18c9123233df131015cd80 | 71 / 71 / 0 |
| MSVC PREfast | 17323434625 | e5351a02a958a7ebf98e292dad96a93bb9e9fe4ca06ac1d19d664d8768ea780d | 572 / 572 / 0 |

The analyzer attribution applies to their build routes. The actual
Darwin test code also passed its own native build and replay.
[CodeQL](https://github.com/skyRolly/Anamorph/actions/runs/50521636199)
[PREfast](https://github.com/skyRolly/Anamorph/actions/runs/50521636156)
