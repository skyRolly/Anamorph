# RISK-022 recurrence on the Phase IV x86 head

The mandatory native Intel replay in Build & Validate 50505049007
attempt 1, job 155836639798, failed on b44cc32f756e47fdd008c7d2b3e05d0a4d7b8eb9
(tree 29a487b843a6fce38d86fd014112cb50fdc58a5f). The retained log reports
AppKit Save replay check 23, "same-window text input reached its native
receiver." DSP passed 7,642 checks and State passed 17,207 before the replay.
The probe ran 2026-12-19T16:03:10.581223Z to
2026-12-19T16:03:20.301914Z, exit 1, timed_out=false, no evidence errors.

The original native Intel macOS 15.8.3 executable SHA-256 is
b9e62bee5615c7c7176b1280b300fb6e37d1f928331aa8f50ae02792663bb061.
Mach-O UUID 828CB22B-8D09-34D3-929D-2F81728903D3. Artifact 17317174390
is 4,423,950 bytes, SHA-256
2577b41b298aeb46822a1b8a66db63b456fc8f324dc71c90c5cd9da8279ed245.
The artifact and all four manifest payloads verified independently.
The raw log, process record, source/runner/build/dependency receipt
and manifest are included in the compact handoff. The original binary
bytes remain in the hosted artifact.

The posting assertion passed and the test failed while awaiting the
completion flag, before routing the confirmation key. A missing field
would skip insertion and publish the flag if the callback returned
normally. The retained log does not identify callback entry, an
unfinished AppKit operation, completion publication, or the exact
event-pump boundary. The normal retention route captures the actual
binary and log and has no callback-stage observer. The replay fixture,
State source, AppKit overlay, launcher, workflow and production DSP
source files match main. This recurrence establishes a failed gate.
It does not localize a cause or establish product impact.

RISK-022 remains OPEN and its required-CI recurrence rule is active.
Both Phase IV PRs remain held. RISK-021 remains separate and unchanged.

For decision, reuse the existing focused pump observer as a small
test-only observation at this wait in the normal replay, with a
monotonic posting/entry/insertion/publication trace and separate
begin/end markers for CF drain, dequeue and send. Emit the bounded
snapshot into the existing retained log on assertion failure. Compare
missing callback and deliberately delayed observation controls.
Keep the same wait, asynchronous delivery, actual receiver, Save
stages, assertions and failure result. A later normal pass alone
cannot determine what happened in this failure. Do not retry it or
change native behavior to clear the recorded result.

[Exact failing job](https://github.com/skyRolly/Anamorph/actions/runs/50505049007/job/155836639798)
[Retained original artifact](https://github.com/skyRolly/Anamorph/actions/runs/50505049007/artifacts/17317174390)
