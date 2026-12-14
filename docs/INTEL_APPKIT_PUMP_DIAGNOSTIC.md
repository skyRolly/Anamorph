# Native Intel AppKit pump observer

This branch is nonshipping. Its product and dependency inputs are the PR #277
candidate `09c96912eba0e28cc5235232ff6d2608b159b27e`. The earlier observer at
`80a404c5d360eefc84cdca147577a7572bbb4ede` and its heartbeat result remain
historical. This revision does not add a heartbeat or another queued callback.

The normal fixture starts in an AppKit timer callback. Each target text wait
still uses the original 3,000 ms condition, actual `callAsync`, `insertText`,
focused receiver and assertions. The observer records monotonic timestamps
before and after Core Foundation pumping, AppKit dequeue and send, callback
entry, insertion and completion publication. It records the final observation
and the relevant thread, app, run-loop mode and focus booleans. Setup markers
precede the target wait. Return confirmation and both Save fences remain the
original test code. Logging changes timing and code layout; it cannot recreate
the unavailable failing executable or prove a production cause on a pass.

Events are written by the test thread to a pre-sized shared mapped file, with
each complete event published after its data. No per-event output or file
write is performed by the observer. The parent retains this file even when
its 120-second process watchdog kills a stalled replay. The trace reports
buffer overflow, unclosed operations, process status and capture errors rather
than silently interpreting incomplete data as a pass. Portable controls kill
a writer before cleanup and check that its open CF operation remains visible;
other controls reject missing stages, invalid status and truncated files.

The previous heartbeat and formatted logging changed scheduling. This observer
is also perturbing, but omits that additional prior callback. The original
failure is still unlocalized if this one replay succeeds. The diagnostic
workflow is branch-only and does not modify normal Build or Release gating.
The review candidate and observer commit, trees, compiler configuration,
dependency receipts, binary, raw trace and output have separate identities.

The first pump observer, commit `d23652ce1a6a04a0d30f8921bcd7bd8bc807f873`,
passed once with no reproduction. Its first queued text callback entered
about 1,643 ms after posting. Two earlier CF calls took about 639 ms and
965 ms, both returning the handled-source status; neither status identifies
the source. That observation justifies one follow-up that adds a CF run-loop
activity observer and paired thread CPU-clock readings around each CF call.
This can distinguish CPU consumed by the main thread from elapsed time and
show the recorded run-loop phases. It cannot by itself distinguish blocking
from descheduling, identify every CF source, or establish the earlier failed
run's cause. The extra run-loop observer and clock reads may alter scheduling;
they do not enqueue a heartbeat. The original assertion and timeout remain.
The follow-up is the second and final authorized native replay.

The callback-context bit mask is: 0 = live SafePointer, 1 = AppKit main
thread, 2 = JUCE message thread. The setup mask is: 0 = main thread, 1 = JUCE
message thread, 2 = NSApp running, 3 = NSApp active, 4 = target window key,
5 = target native first responder, 6 = focused JUCE text field, 7 = default
run-loop mode, 8 = NSApp key window is the target. CF exit values are the
original CFRunLoopRunInMode return values; next-event exit reports whether an
event was obtained. Raw event values and timestamps are retained.
