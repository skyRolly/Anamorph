# ADR-0085: Confirm replacement of an existing user preset

**Status:** Accepted for implementation by the owner on 2027-01-01 UTC,
independently of 0.11.2. The reviewed proposal was PR #357. The final
button labels and order below incorporate the subsequent owner direction.
This approval does not establish release or native host acceptance.

## Context

[Save Preset](../../user/USER_MANUAL.md) in 0.11.1 allows a trimmed name
to overwrite an existing user file without asking.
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
   Rejected because it leaves the risk of unintentional replacement.
2. Confirm only an actual user-file collision in the existing overlay. Preserve
   the one-step path for a new name. Selected.
3. Auto-rename or create permanent backup copies. Both add surprising files
   and introduce new cleanup and selection rules. Defer both.

## Decision

### Interaction

Keep one Save owner and the two posted stages from field Return to Save.
Keep the same validation and trimming before resolving the actual user-file
destination. Never turn rejected input into another legal filename. Respect
case and Unicode aliases according to the volume. A factory label alone
never prompts. When a user file exists, show the following in the same overlay.

| Element | Approved interaction |
|---|---|
| Question | Replace existing preset |
| Target | The full validated user preset name in a separate plain-text field |
| Explanation | This can't be undone. |
| Left button and initial focus | Replace |
| Right button | Cancel |
| Target changed | Preset changed. Check the name and try again. |
| Cannot verify | Can't check this preset. Try a different name. |

Opening the question runs no Save callback, command admission, state capture,
file write or metadata publication. Preserve text and selection. Cancel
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

### Implementation boundary

The 2027-01-01 review selected the same-overlay design and cooperative
file guarantee. The proposal's "Keep Editing" became **Cancel**. Each
question owns new buttons. The original Save hit box, including the retry
layout, cannot overlap Replace. The first implementation focused Cancel and
blocked Return on both buttons. The owner subsequently amended only that
question's input and presentation as recorded below. No extra event loop runs.

The approved implementation uses the temporary file itself for exclusive
access. No new lock, callback, worker or audio path is involved. Ordering:

1. Inspect the trimmed leaf and pin the directory and any single-link
   regular file before displaying a choice. Compare the immutable plan
   again on admission. Preserve ADR-0036 ownership through any deferral.
2. Drain and capture once under the existing command. Only after the last
   callout and serialization, create a same-directory sibling with
   `O_EXCL` or `CREATE_NEW`. For a replacement, derive the sibling name
   from the pinned volume and file identity, including for aliases.
   Two processes holding the same revision cannot both own the sibling.
   A busy or abandoned sibling causes refusal without waiting or cleanup
   of another writer's file. No callback occurs under this ownership.
3. Flush, close and read back the exact bytes. Recheck the destination and
   stage identity. For creation, `linkat` or a no-replace Windows move
   refuses even a late arrival. For replacement, use `renameat` or an
   extended NTFS rename with replacement and POSIX semantics. A subsequent
   claimant of the old sibling name must fail the revision check because
   the new file differs from the still-pinned old object. Refresh selection,
   dirty state and Undo only after publication and release of the sibling.
4. Support verified local storage only. Check the product-owned directories
   below the OS data root and refuse reparse points or links. The file
   predicates use fixed NTFS, local APFS/HFS, or the enumerated Linux
   filesystem types in [PresetStorage.h](../../../src/PresetStorage.h).
   This is a capability boundary, not detection of arbitrary mount changes.
   Refuse if the required operation is unavailable. A crash may leave a
   hidden sibling. An external writer or an older version ignoring this
   protocol can still race after the last check. The cooperative guarantee
   does not cover those writers.

The storage decision leaves parameters, state schema, signal flow, latency,
Undo scope and threading model unchanged. The amendment below extends
native key validation to the two new buttons.

### Owner amendment for PR #360 (2027-01-01 UTC)

The owner approved a fresh Return / keypad Enter on the focused choice.
Open on Replace so keyboard focus, accessible action and Return
agree. Tab or Shift+Tab selects Cancel, where Return cancels. Escape still
restores the field. Use the existing ADR-0083 native dispatch evidence.
A held opener, repeat, overlapping confirmation key, translated character
or constructed Return cannot authorize the choice. Keep a distinct live
button for each question and the original transaction and posted stages.

Keep Ctrl+Shift+Space as the focused command. At a Windows choice, require
a fresh original Space down with the queued modifiers at removal, before
translation or re-entry. A later asynchronous modifier sample or WM_CHAR
cannot prove this chord. Use the existing scoped hook and JUCE pump, no new
input observer. Keep pointer and accessibility presses independent. Verify
a queued plain Space with later modifiers leaves seeded bytes and counters
unchanged, followed by a separate successful action.

Share the Save panel's typography, button animation registration and size.
Wrap the full read-only name and separate the rows vertically so even a
double-click on retry cannot grant replacement. Use the same button styling as
Save Preset, with no extra focus outline. Expose the question, target and
consequence to assistive technology. This amendment does not extend to
other controls, storage, host shortcuts or the release scope.

The held opener rule includes Space on Save. Releasing just Ctrl and Shift,
changing focus or delivering an unbound key-up cannot grant a choice. The
[platform overlays](ADR-0083-x11-confirmation-dispatch.md) keep the field
and choice checks separate. A real release rearms a later fresh command.

A successful write supplies the clean signature from the exact sound tree
used for the file. Reuse it in this instance for the matching user path
(ADR-0024), including Undo and Redo. Failed, queued and cancelled saves
do not publish a new reference. No extra disk lookup or change to the
preset reader, serialized fields or Save transaction is required.

### Accepted amendment for PR #360 (2027-01-02 UTC)

The owner approved the saved-position and spelling rules in ADR-0008
and ADR-0024. At Save only, allow directory metadata checks to bind the
original and published names to their actual entries. They supply no
additional permission to write. Keep the exact revision, single capture,
stage, final check, atomic commit and completion rules. When storage cannot
prove that two spellings refer to one entry, never update an unrelated
entry by guessing. The star still uses the in-memory reference, with no
file reads on Undo, Redo or the timer. This amendment is independent of
0.11.2 and makes no native-host or accessibility acceptance claim.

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
- Keep the [manual](../../user/USER_MANUAL.md), [test procedure](../../procedures/TESTING.md)
  and compatibility record in sync. The warning about unprompted overwrites
  still applies to earlier binaries.

## Related code

See [PresetManager](../../../src/PresetManager.cpp) for `inspectSave` and
`writeUserPreset`, [PluginEditor](../../../src/PluginEditor.cpp) for
`Replacement` and `finishReplacement` and the
[State controls](../../../tests/preset_replacement_tests.h).

Historical baseline at `555518104f02cfb8a5a0090a048792ba24354c81`:

- [Editor Save and completion](../../../src/PluginEditor.cpp), lines 405-470
  and 2487-2495.
- [PresetManager](../../../src/PresetManager.cpp), lines 1157-1202 and
  1254-1370, for naming, admission, capture, verified write and selection.
- [State tests](../../../tests/state_tests.cpp), test 102 leg K, lines
  35655-35676, and test 104 starting at line 30961.
- [ADR index](ADR_INDEX.md), particularly ADR-0024, ADR-0036 (the
  R405-406 ruling), ADR-0055 and ADR-0083.

## Evidence and confidence

PR #357 documented the overwrite hazard. A filesystem probe demonstrated
that an existence check alone does not protect a later arrival. Independent
Linux processes then exercised the exclusive sibling on 2027-01-01 UTC.
The second writer refused contention, refused the old revision after the
first commit and saved only with a new inspection. Confidence is high for
those tested schedules. See the State controls for the corresponding
deterministic same-process assertions.
Named-host, assistive-device and cross-process qualification on untested
filesystems remains separate from approval of the design.
