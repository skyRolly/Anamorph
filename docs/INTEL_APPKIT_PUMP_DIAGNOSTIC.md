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

The callback-context bit mask is: 0 = live SafePointer, 1 = AppKit main
thread, 2 = JUCE message thread. The setup mask is: 0 = main thread, 1 = JUCE
message thread, 2 = NSApp running, 3 = NSApp active, 4 = target window key,
5 = target native first responder, 6 = focused JUCE text field, 7 = default
run-loop mode, 8 = NSApp key window is the target. CF exit values are the
original CFRunLoopRunInMode return values; next-event exit reports whether an
event was obtained. Raw event values and timestamps are retained.
