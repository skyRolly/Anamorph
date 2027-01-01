# ADR-0085: Confirm replacement of an existing user preset

**Status:** Proposed, 2027-01-01 UTC. Submitted for Human Architecture Review.
The owner authorized review of this proposal. Implementation, new user-facing
wording and any synchronization mechanism still require a decision. No change
to the shipping Save contract takes effect here.

## Context

[Save Preset](../../user/USER_MANUAL.md) currently allows a trimmed name
to overwrite an existing user file without asking. That is intentional today.
A mix engineer who wants a variation can lose the original by saving with the
old name. A factory row and a user file can legitimately share a label.

## Problem

The editor can be dismissed and reopened while an earlier Save is pending.
Another instance can create, replace or edit the destination between entry of
the name and the actual write. An approval bound only to a string, a menu
index, an earlier focus event or the editor's lifetime cannot distinguish these
cases. An existence check followed by a replacing rename also leaves a race.

## Options

1. Keep the current interaction and explicit overwrite warning. Lowest cost.
   This is the fallback while review or implementation is incomplete.
2. Confirm only an actual user-file collision in the existing overlay. Preserve
   the one-step path for a new name. This is the recommended option.
3. Auto-rename or create permanent backup copies. Both add surprising files
   and introduce new cleanup and selection rules. Defer both.

## Decision requested

### Interaction

Keep one Save owner and the two posted stages from field Return to Save.
Keep the same validation and trimming before resolving the actual user-file
destination. Never turn rejected input into another legal filename. Respect
case and Unicode aliases according to the volume. A factory label alone
never prompts. When a user file exists, show the following in the same overlay.

| Element | Proposed English |
|---|---|
| Question | Replace existing preset? |
| Target | The full validated user preset name in a separate plain-text field |
| Explanation | Replacing this user preset with your current settings cannot be undone. |
| Initial focus and safe action | Keep Editing |
| Destructive action | Replace |
| Target changed | The preset changed. Check the name and try again. |
| Cannot verify | This preset could not be checked. Choose another name or try again. |

Opening the question runs no Save callback, command admission, state capture,
file write or metadata publication. Preserve text and selection. Keep Editing
or Escape from the question returns to the field. Dismissal closes the overlay.
None of these authorizes a write. Announce the question, actual name and both
actions for accessibility, with predictable focus order in both directions.

Require a distinct intentional activation of Replace in this dialog. The
opening key, key repeat, queued text, a stale click, focus alone or a
redispatched command must not activate it. Keep the accepted focused-field
Return / keypad Enter rules under ADR-0083. Do not reuse an ordinary button's
Return handling as proof of confirmation. Exercise the documented focused
button command, mouse and accessibility activation separately. Do not add a
second event loop, a global listener or another native window.

### File identity and completion

1. Resolve a direct child of the current user preset directory. Bind the
   proposed operation to that directory, actual leaf and either absence or a
   verified revision of an existing regular file. A revision needs stable file
   identity and exact bounded contents. Equal timestamps and sizes are
   insufficient. Follow ADR-0055 bounds. Refuse uncertain identity, substituted
   parents, links, unsupported storage or unreadable targets. Do not parse
   untrusted XML just to display a collision.
2. Before admission, tie the choice to this dialog and name. Editing, cancelling
   or reopening invalidates an unsubmitted choice. A valid action submits once.
   Carry its immutable destination expectation through every deferred
   re-admission. A changed or missing replacement target never becomes a create.
   A late collision never turns a create into permission to replace.
3. Recheck the expectation on actual admission. Keep the existing single
   sound snapshot at Save time and verified closed temporary file. Revalidate
   immediately before committing. Use a proven exclusive no-replace commit for
   creation. For replacement, require a demonstrated way to serialize the
   final check and commit across cooperating instances sharing a directory,
   including different host processes. Prove nonblocking contention handling
   and lock ordering before implementation. Do not hold new synchronization
   across callbacks, state capture or metadata refresh. No audio-thread work,
   waits for another writer, queued automatic overwrite or new thread.
4. A cooperative guard cannot exclude an arbitrary external editor. Do not
   claim atomic conditional replacement against such writers. Document that
   boundary explicitly. If the supported guarantee cannot be met, refuse the
   operation and offer a different name. No blind replacement fallback.
5. Keep ADR-0036. Dismissing an already submitted Save ends its UI association
   but does not cancel the queued operation. On completion, publish internal
   success once only after a successful write. Preserve the dirty mark and
   existing target on refusal or write failure. A late conflict can follow a
   capture and must still prevent publication. Only the matching live dialog
   may be updated. Keep the existing `SafePointer` and `saveAttempt` checks,
   exact `SAVING...` and `SAVE FAILED` states and failure retry focus.

### Human review boundary

Decide the interaction and text, the permitted replacement guarantee on
supported local storage, and the narrower refuse-on-uncertainty behavior.
Require a concrete platform and lock-order proof before approving any new
file coordination. No approval of a new lock, input route, file format,
parameter, Undo transaction, host state, latency or DSP change is implied.

## Consequences and acceptance tests

- Seed known bytes and selection, edit Width, and witness actual input and both
  posted stages before counting effects. Opening, refusing, holding either
  Return, overlapping keys, replay and stale delivery leave the file unchanged
  with zero Save callbacks, captures, writes and publications. A later valid
  action produces exactly one of each. Reload and check the saved parameter bits.
- Exercise new, invalid, trimmed, factory-only, shared display name, case and
  normalization aliases, plus inaccessible, malformed and oversized targets.
  Include wrong receiver, focus transfer, keyboard-only and screen-reader use.
- Force deferred admission, re-entry, teardown and reopen. Interpose another
  writer before admission and before commit. Check replacement by identical
  bytes, an in-place edit with equal length and time, removal, busy storage,
  permission failure and short writes. Verify a dismissed queued Save can
  complete without touching a new dialog. Test two editors and two hosts.
- Omit the no-replace commit, the late check or the action identity in disposable
  controls. Require the corresponding file or callback assertion to fail.
  Keep all existing State and native keyboard assertions. Exercise supported
  Windows, macOS and Linux formats before claiming native coverage.
- If implemented, synchronize the manual, keyboard and accessibility guidance,
  compatibility and testing records, known limitations and Changelog. Until
  then the existing overwrite warning remains accurate.

## Related code

At `555518104f02cfb8a5a0090a048792ba24354c81`:

- [Editor Save and completion](../../../src/PluginEditor.cpp), lines 405-470
  and 2487-2495.
- [PresetManager](../../../src/PresetManager.cpp), lines 1157-1202 and
  1254-1370, for naming, admission, capture, verified write and selection.
- [State tests](../../../tests/state_tests.cpp), test 102 leg K, lines
  35655-35676, and test 104 starting at line 30961.
- [ADR index](ADR_INDEX.md), particularly ADR-0024, ADR-0036 (the
  R405-406 ruling), ADR-0055 and ADR-0083.

## Evidence and confidence

High confidence in today's contract from the manual, code and existing
regressions. Synthetic local Linux file probes on 2027-01-01 UTC showed that
an intervening file can be overwritten after a successful check. A new file
can reuse the same contents and timestamps, and an in-place rewrite can
preserve identity, length and timestamps. These are filesystem observations.
Cross-platform synchronization, native UI behavior and user acceptance of
this proposal remain unverified.
