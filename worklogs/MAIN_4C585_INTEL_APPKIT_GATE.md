# Integrated main native Intel AppKit gate

Current release preparation (2026-12-14 UTC): the owner authorized the
0.11.0 draft process after applicable gates and directly attested the
applicable manual and Architecture Review scope. Later main `e5a88531` passed
[Build & Validate](https://github.com/skyRolly/Anamorph/actions/runs/49227370196),
including the native Intel AppKit replay. This is validation of that later
source, not a diagnosis or repair of the historical failure. The issue remains
OPEN under [RISK-022](../docs/FUTURE_RISKS.md#risk-022---native-intel-appkit-callback-completion-failure),
and the final versioned main and tag-triggered workflow still need their own
unchanged validation. The [PR #277 run 49256800917](https://github.com/skyRolly/Anamorph/actions/runs/49256800917)
subsequently failed the same check in [native Intel job 151540756816](https://github.com/skyRolly/Anamorph/actions/runs/49256800917/job/151540756816),
after 7,621 DSP and 17,207 State checks passed. The recurrence reopened active
investigation; neither the earlier nonreproduction nor the later failure proves
its cause. On 2026-12-14 UTC the owner concluded this diagnostic campaign and
accepted the unresolved residual risk for continued 0.11.0 preparation,
conditional on all mandatory gates passing. This does not accept the failed
PR-head gate, establish a repair or waive any test. Further active investigation
is deferred unless the RISK-022 reopening criteria are met. The following
observations and then-current hold are historical and retain their original
execution identities.

The reopened investigation's first [pump observer](https://github.com/skyRolly/Anamorph/actions/runs/49270665029)
at diagnostic commit `d23652ce1a6a04a0d30f8921bcd7bd8bc807f873` passed all
635 checks without reproducing check 23. The first fixture setup marker to
the text post took 2,502.110 ms; the separate text wait took 1,643.427 ms.
Its first callback entered 1,642.984 ms after posting; two earlier CF pump
calls took 638.617 and 964.855 ms. The
handled-source return does not identify the source. Insertion took 0.276 ms.
The [25-payload artifact](https://github.com/skyRolly/Anamorph/actions/runs/49270665029/artifacts/16742878982)
was independently checked against its manifest and ZIP CRCs; its SHA-256 is
`dff369c9dbf699855226b298bd2704cd5eb4bcdb20cc65095afedfa47fa66d46`.
Its instrumented executable SHA-256 is
`ac710c291d5eb6ec2bb23156ad297f01d000afa230832e38e19a6c849cbb2f06`;
its x86_64 Mach-O UUID `B16C8FCD-16E0-3FAB-88AA-71523059B1B1` was
independently checked from the retained binary. It is not the unavailable
failed binary. The second and final authorized
[follow-up](https://github.com/skyRolly/Anamorph/actions/runs/49275518725),
diagnostic commit `964ec1cda916694311a00ca31067ae5ebfe0a21c`, also passed
635 checks. Its first fixture setup marker to the text post took 2,479.517 ms;
its first callback entered 1,620.843 ms after posting, and the separate text
wait took 1,622.648 ms. One preceding CF call took 1,040.203 ms
elapsed and 0.107 ms of test-thread CPU. The observer recorded the gap after
its before-sources marker and before its exit marker, but did not identify
the handled source or distinguish blocking from descheduling. A second CF
call took 556.743 ms elapsed and 57.277 ms of test-thread CPU. Its
[25-payload artifact](https://github.com/skyRolly/Anamorph/actions/runs/49275518725/artifacts/16747921100)
passed manifest, ZIP CRC and independent Mach-O UUID checks; SHA-256 is
`424ec89d83570981a16dc7c98b52226f3b04198b64d674cd11cdd6e84e4acab9`.
The separately built executable SHA-256 is
`4c1c1d92006fc481950fbfb204d112add07a58bfd83ec4775658261ac650a056`,
with x86_64 UUID `50433648-8240-3890-8CF7-5403C242858F`. Both replays are
inconclusive nonreproduction. Their observer and phase hooks can alter timing;
neither identifies the source or establishes a cause or a justified production
or test-harness correction for either failed run. The two-replay authorization
is exhausted. The failed historical PR head remains blocked; a revised
candidate must pass all unchanged required gates under the owner disposition.

The prior unpushed documentation commit `1ab7a881b8745e4f23882c8497eb1524c2be30c4`
is represented by the preserved documentation-only equivalent
[`aad5ac5921646b3bc46af53a665591bc27682451`](https://github.com/skyRolly/Anamorph/commit/aad5ac5921646b3bc46af53a665591bc27682451).
That equivalent's five-file change was applied to the release branch and
updated for the subsequent owner disposition; the diagnostic branch and its
historical source and execution identities remain unchanged.

Observed: 2026-12-14 04:04 UTC.

- Source commit: 4c585246ba0812ba76e3c0d9692d40d7ab9733db.
- Source tree: 42d64a3bbd494dc2644deced42b33405c535d397.
- Run: https://github.com/skyRolly/Anamorph/actions/runs/49202352620
- Failed job: https://github.com/skyRolly/Anamorph/actions/runs/49202352620/job/151362620151
- Failed step: DSP + state self-tests, native Intel; exit code 1.
- The DSP suite passed 7,621 checks, including its Test 61. The State suite
  passed 17,207 checks and its filesystem isolation controls. The later
  test-owned AppKit peer replay failed at check 23, labelled `same-window text
  input reached its native receiver`. The test used constructed NSEvent replay
  in a test-owned window, not physical keyboard input or named-host validation.
- The executed AnamorphStateTests path and SHA-256 were printed by the job;
  SHA-256: 9051cc48b16d9b1f4b35834c9efd96e900648639cec0ab67f2b9c057ec6f8de4.
  No copy of that executable was identified in the retained Intel icon artifact.
- Source inspection at tests/editor_darwin_return_key_tests.mm:661-666 shows
  that the failed check waits up to 3,000 ms for a `callAsync` callback to set
  its completion flag after optionally calling native insertText. The observed
  failure does not establish why the flag was not observed or whether the
  native receiver or product Save behavior is defective.
- The connector-decoded complete job log is preserved losslessly as
  [base64-encoded gzip](intel-appkit-20261214/main4c-intel-job-151362620151.log.gz.b64).
  Its reconstructed SHA-256 is
  7d71f54530467fbbbe8bd9ccbd37f5dc76acba1fdb04ce7bbc129f2be2326645.
  Its bytes are the decoded log returned by the GitHub connector, not a claim
  that the original runner filesystem or binary was retained.
- The job's separately uploaded icon artifact 16714993765 was downloaded and
  verified against Actions SHA-256
  a432cd8d58feeb435343676d999d7107b886c43d0ebde01c5ce963a1f902e600 and ZIP
  CRCs. It contains icon evidence, not the failing AppKit probe executable.

Historical disposition at 06:44 UTC: BLOCKED. Do not advance release finalization, infer an
infrastructure-only cause, or retry until green. Inspect this bounded native
callback-completion failure and retain any further evidence under an authorized
follow-up. This failure is not a Test 61 recurrence; RISK-021 remains OPEN for
its earlier failures and its stated triggers.

## Focused observer result

The one authorized [observer run](https://github.com/skyRolly/Anamorph/actions/runs/49226663363)
completed on native Intel at diagnostic commit
`80a404c5d360eefc84cdca147577a7572bbb4ede`, tree
`ec909b64b8d51a432b908d623d58931de0cd0af1`, whose parent is the original
`4c585246` main. The focused AppKit replay exited 0 without timeout and passed
635 checks. All four text deliveries recorded accepted posts, callback entry,
valid SafePointers, entry and return from `insertText`, publication and the
waiting observation. The original three-second assertion was unchanged.
The result is **INCONCLUSIVE NONREPRODUCTION**, not a repair or a successful
rerun of the original binary.

One new observer result warrants attention: its first heartbeat was accepted
but had not entered when its 250 ms check ended, about 695 ms after posting.
It entered about 1,509 ms after posting, after the text callback had been
queued. The first text callback entered about 814 ms after its own post;
the observed insertion took about 0.244 ms and completed within the original
deadline. The other three heartbeats completed
before their heartbeat checks ended. The 250 ms deadline is checked between
pump iterations, so a blocking iteration can exceed it. The observer does not
separately time `CFRunLoopRunInMode` and AppKit event dispatch; it does not
locate the delay. Stage logging and the added heartbeat also change timing.
The original failure has no stage trace, so its callback or run-loop boundary
remains unknown.

The independently verified [diagnostic artifact](https://github.com/skyRolly/Anamorph/actions/runs/49226663363/artifacts/16724586615)
contains the raw trace, executable, source diff, cache, compiler/link commands,
configuration, environment, process outcome and dependency receipts. The ZIP
SHA-256 is `d2bcead14c58a055615ed7751cc9d867e0352c740dbe33e2928af4496ba53530`.
The newly built executable SHA-256 is
`85c002a3b2d97983c76e12d553d62fd2591184a0132b4990eb7bd60f37ba509e`, with
x86_64 Mach-O UUID `F1F466AC-E1A3-33AC-8E17-66983D08DB4C`. The executable
is instrumented and is not the unavailable original failing binary.
The exact pinned JUCE commit, Darwin overlay and prepared inventory are
`ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a`,
`e07e6e2783c3d13dfc132a4dc4cb46fd2eec4943f3f0d7a56322db05633f1015` and
`dc97aa206262f70be97351c019b889dc943df09b728e6baa4a5f2a679945edab`.
No further native run was executed under this investigation's one-run limit.

The pinned JUCE message queue posts `callAsync` work through a common-modes
Core Foundation source. It has conditional C++ exception wrappers whose JUCE
default is disabled; their effective build setting must be verified separately.
The fixture itself starts from an AppKit timer and pumps the default run-loop
mode while waiting. These facts leave dispatch starvation, an interrupted or
caught callback, and observation/thread-state problems as hypotheses; the
original log does not discriminate them. Return/keypad confirmation occurs
later in the fixture and is not the demonstrated failing boundary.

The previous passing Intel job used source `0b0a0290004f62c34b33bf05d801d81e8ecf36c5`
and reported probe executable SHA-256
`af149defc65b5d95c80ae8443c72e842bfee66201b9035fa82523df53351c6ca`.
Both Intel jobs reported macOS 15.8.3 build `24H241`, an Intel Core i7-8700B,
AppleClang `17.0.0.17000013` and image version `20261207.0896.2`; the
executable hashes differ. The failed build used `ANAMORPH_BUILD_NUMBER=3173`
and the earlier build used `3149`; the source configuration applies that
number to `PluginEditor.cpp`. This alone does not establish the cause. The replay source,
State source, Darwin overlay, launcher, test driver and build workflow have
no diff between the two source identities. The image label and shared source
are not proof of identical runner state or binary identity. The same integrated
main's separate Apple Silicon replay passed 635 checks; that is not a native
Intel result.

GitHub's run list labels the dispatched workflow with the default-branch
name `Bounded Rosetta scope characterization` because the diagnostic reused
that registered workflow path. The branch-specific workflow contains only
portable observer controls and one `macos-15-intel` AppKit job; it does not
execute a Rosetta diagnostic or LLDB. The branch is not for merging.

Source-level boundary: in JUCE 9.0.7, `MessageBase::post()` returns true
when `postMessageToSystemQueue()` accepts the message. On macOS this appends
to `MessageQueue` and signals/wakes its Core Foundation run-loop source; the
return value does not witness callback entry or completion. The queue uses
JUCE's conditional exception macros, which are empty when
`JUCE_CATCH_UNHANDLED_EXCEPTIONS` is zero. The diagnostic therefore records
stages on both sides of `insertText` and the subsequent flag write, without
assuming that a successful post proves delivery.

PR #276 was merged by the owner as
`e5a8853125af78ab33071d97aaccfc3335b19354` after this investigation began.
The merge triggered its own normal workflows, separate from the authorized
focused diagnostic on `4c585246`. A later result does not retroactively change
the failed `4c585246` job or establish its cause.
The `4c585246` to `e5a88531` comparison has no changes under `src/`, `tests/`,
`cmake/`, `CMakeLists.txt` or `.github/workflows/`. That preserves the relevant
source identity but does not make either job's runtime or executable identical.

The pinned upstream macOS peer's `insertText:replacementRange:` handler calls
`findCurrentTextInputTarget()` and then `insertTextAtCaret()` when a target is
available. The Darwin patch contains no `insertText` hunk. This source finding
does not prove whether the queued callback reached either operation in the
failed run.
