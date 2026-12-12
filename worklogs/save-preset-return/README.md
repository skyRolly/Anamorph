# Save Preset X11 confirmation handoff

Historical X11 testing for PR #261 used editor revision
`32cc15519edee2aef178e5ebe41746242516d263` with pinned JUCE 9.0.6
(`654bdbc7a9db0dae90849b44abe91f339e9f0768`). The normal X11 test
continues to verify sustained physical repeat, ordinary release and a later
fresh confirmation. The independent audit archive preserves the historical
main baseline's unintended held-key submission and the candidate's passing
witness. Archive SHA-256 is
`6c7925b53a4a61d7186ae4273a2d8c9c9a3bca4302aaa940c32a03740402d8f2`.
The separate historical Carla Linux/X11 Verify run passed all eight
criteria for its tested Debug VST3, including both held keys, later
confirmation, mouse Save, saved-value recall and Escape.
[Carla Linux/X11 Verify result](https://github.com/skyRolly/Anamorph/pull/261#issuecomment-7446680585)

## Queued physical release and press

Use the existing Linux Release build with the dependencies and Xvfb
procedure in [Testing](../../docs/procedures/TESTING.md#editor-return-and-keypad-enter).

```sh
cmake --build build --target AnamorphStateTests
python3 scripts/run-x11-key-probe.py \
  build/AnamorphStateTests_artefacts/Release/AnamorphStateTests --editor-return-key-probe
python3 scripts/run-x11-key-probe.py \
  build/AnamorphStateTests_artefacts/Release/AnamorphStateTests --editor-return-key-queue-probe
```

Linux CI requires both commands to pass. The queued check opens Save from the
real menu and leaves the opener physically held. The fixture confirms focus
and then releases the opening key and presses the confirmation key during a
single JUCE callback. A server keymap round trip verifies the up state
between these events. XTest gives the next press a distinct server timestamp.
Another round trip confirms the new down state before JUCE can dispatch
either event. The field's listener observes one release and one press.
Both same-key cases and both alternating cases must confirm exactly once.
With the earlier snapshot guard, all four lost the confirmation and left
the file and metadata unchanged. The ordered event implementation uses
the same assertions to verify one successful save per physical key pair.

The standalone driver also accepts `--mapping-refresh` after either key and
`--no-keypad` after `return`. These modes change mappings only on their
launcher-owned Xvfb, confirm the actual mapping notification and observe
the remapped F20 at the focused editor before queuing the genuine
confirmation. This gives the dispatcher a native event boundary after the
mapping change. With the keypad key unmapped, the earlier
ordered implementation received the fresh Return but did not save. The
corrected driver requires one Save callback, one file with the preceding
text edit, and one metadata update. The rejected-key probes also check the
Save callback directly, so an attempted write that fails cannot pass them.

Append `--shared-keycode` after the regular driver arguments to map both
confirmation keysyms to one verified physical key on the private display.
With `--observe-order`, the driver queues the genuine release and later
press behind a Space and letter edit. It requires the exact filename,
one Save callback and one metadata update. The same mapping can be used
with the split, stale-repeat and unknown-provenance controls.

The suite also exercises actual continuous repeat, later physical
confirmation, Space inside the name field, Escape, a two-instance focus
handoff, mouse Save and teardown while a dialog owns focus. The overlapping
held-key control records the current conservative behavior until both keys
are released. This does not specify a new simultaneous-key product contract.

## Additional physical aliases and release classification

Use `--held-alias` to map an extra physical key to the selected confirmation
keysym on the private display. The driver verifies both native identities,
holds the opener, and requires the other physical press to leave the field
open. It then releases both keys, types `Space x`, and requires one save of
the complete name after a separate alias press.

`--queued-remap` holds the extra physical alias, queues the principal key
and removes the held alias from the server map before the editor dispatches
the principal. `--queued-map-generation` also queues an earlier unrelated
mapping notification. It checks that a refreshed snapshot acquired from that
notification cannot classify a key generated before its request fence.
Both modes require refusal without a file or metadata change, followed by
one valid Save after both keys are released. `--queued-map-repeat` changes
the private map after queuing an actual repeat and checks for zero saves.
Run each mode with both `return` and `keypad`, using the private launcher.

The [classifier control](OrderedConfirmation.cpp) includes the actual
prepared JUCE header. To compile it, use the Release compiler and module
path from the State translation unit, or run the following command with
the path to the prepared JUCE source.

```sh
c++ -std=c++23 -DJUCE_GLOBAL_MODULE_SETTINGS_INCLUDED=1 \
  -I PREPARED_JUCE/modules -fsyntax-only worklogs/save-preset-return/OrderedConfirmation.cpp
```

The fixture records a release without a paired press in the queue, checks
same-timestamp refusal and accepts a later press from the same state.
It also checks the indeterminate physical state. This is a classifier test.
The separate native synthetic and server-repeat fixtures retain their scopes.

## Split repeat negative control

The [standalone driver](SplitRepeat.cpp) opens the real Save name field using
a physical XTest press. On the private display it delivers a synthetic
legacy release and press in separate JUCE dispatch groups, while the
physical key remains down. This models the split-delivery condition when
the pairing check cannot see the next queued press. Both key notifications
are observed at the field. This control is separate from the server's real
auto-repeat exercised by the ordinary suite.

Generate the compilation database before building the driver. Reconfigure
the documented Release Ninja build with `cmake -S . -B build -DCMAKE_EXPORT_COMPILE_COMMANDS=ON`.
Build the driver by replacing the State entry-point object
`tests/state_tests.cpp.o` with this file, reusing that translation unit's
`compile_commands.json` arguments and the State link command reported by
`ninja -C build -t commands AnamorphStateTests`. Use separate object and
executable paths. Run it with `python3 scripts/run-x11-key-probe.py BUILD/SplitRepeat return`
and repeat with `keypad`. The retained implementation suppresses both
synthetic pairs. The synthetic and physical-alias fixtures temporarily keep
native repeat outside their test window on the authenticated private display
and restore its original timing. The stale-repeat fixture retains its own
real server-repeat schedule. `--synthetic-press` checks that an `XSendEvent`
press after a genuine release cannot submit and that mouse Save still works.
Add `--abort-held` after either key argument to force an exit while the key
is held and verify that teardown releases it. Removing only
`&& ! isReturnHeld()` from the release check
in a diagnostic copy of the editor causes each split pair to write one
preset and publish one metadata update. No shipping file contains that
mutation. At the reviewed historical head that control removed the
physical-state condition from the key-release callback.

The launcher allocates an Xvfb display, sets a unique Xauthority cookie, and
owns the display process and temporary storage until the test exits. The
injectors verify the connected Unix socket's peer PID against the
launcher-provided server PID before focusing a window or injecting input.
The standalone driver verifies both its XTest connection and the separate
observer connection that sends the synthetic repeat events. It closes an
unverified observer before it can send or receive test events.
On the private display, injecting an incorrect PID into the second
socket query rejected both probes before key injection. The result is a
fault-injection control. The server and its authentication were unchanged.

## Ordered-dispatch candidate

[ADR-0083](../../docs/architecture/design-decisions/ADR-0083-x11-confirmation-dispatch.md)
records HD-12, the exact upstream and patch identities, and the build and
rollback procedures. The snapshot and observer experiments below are
historical controls. The candidate classifies ordered native events on
the existing focused-component dispatch and has no separate production
Xlib connection for Save Preset.

The private launcher owns both XDG config and data roots as well as the
Xvfb connection. The native executable also binds its own temporary preset
root explicitly. The stale-repeat replay queues an unrelated F6 release,
an authenticated server auto-repeat and the physical opening-key release
before JUCE dispatch. Use `--stale-repeat`, `--observe-order` or
`--alternate-confirm` with either key. The positive order modes require
one metadata update and the exact filename after the queued Space and
letter edit. The split replay and synthetic unknown-provenance control
require no write. Mouse Save remains available.


## Historical snapshot and observer decision boundary

Owner decisions on 2026-12-06 UTC authorize a component-scoped ordered
confirmation source (HD-01), explicit handling of indeterminate physical
state (HD-02), and launcher-owned Xvfb and preset storage (HD-03).
An ambiguous key event cannot authorize a save. Host event handling and
repeat settings, JUCE, and the dependency set retain their existing scope.

JUCE's X11 key-release handler pairs a release with a queued press only
when its timestamp and keycode match. See the
[pinned handler](https://github.com/juce-framework/JUCE/blob/654bdbc7a9db0dae90849b44abe91f339e9f0768/modules/juce_gui_basics/native/juce_XWindowSystem_linux.cpp#L3852-L3888).
The save field receives a boolean key-state callback and a normalized Return
press. Both a separated repeat pair and a backlogged genuine pair present
a release, a press and an already-down physical state at dispatch. The
current X11 query reports the present keymap. It cannot recover earlier
event provenance. A delay or removal of the physical guard would not
establish freshness for both sequences.

The original helper could treat a zero-filled query buffer as all keys up.
Under HD-02 the dialog opens its own message-thread connection and requires
the successful keymap result and usable, distinct keycodes to prove both
keys released. A missing symbol, failed open, unusable mapping or unsuccessful
query leaves the key state unavailable. JUCE's cached pressed bit can
reinforce the guard. Escape, Cancel and mouse Save retain their existing
routes. Closing the dialog, verifying release or destroying the editor
closes the display before unloading the library. The supported Xlib returns
1 after copying the reply. An ordinary return-status check provides no
recovery from a fatal Xlib transport failure.

The earlier owner choice was settled by HD-01. The queued-confirmation
assertions still require a supported source that proves a genuine press at
the field. Named-host Windows and macOS, rapid sequences in an actual DAW,
REAPER focus and assistive-device behavior remain separate checks.

Run the standalone replay with `--observe-order` after either key argument.
On the private server a setup with detectable repeat on the diagnostic
connection receives native events from only the test peer. It sees an
ordered Space press and release, a genuine confirmation release and a new
press before the focused JUCE field receives the earlier Space edit.
Submitting directly from the native stream could therefore save stale text.
Detectable repeat on that connection does not expose the identity of the
event JUCE is currently dispatching.

The pinned public `ComponentPeer::handleKeyPress` and
`handleKeyUpOrDown` routes carry a normalized key or a boolean. The X11
timestamp, keycode and repeat decision remain inside the pinned native
handler. The FD callback observes a different queue with its own dispatch
order. Counting Return events across the two routes cannot establish the
correspondence of skips, native filtering, and focus changes. The ordered
production correction remains blocked on a supported dispatch identity.
The four genuine queued probes remain failing controls, and the guard
continues to prevent speculative saves.

The historical `--unknown-state` replay expected an unavailable
production key-state result. For the failure-injection executable, change
only the query's first status check to return the unavailable branch in a
diagnostic copy of the editor (leave the probe's real server query intact).
The probe verifies a true physical release, a blocked fresh keyboard
confirmation, and exactly one mouse Save. Running that same expectation
against a working production query rejects it because the genuine press
is accepted. The returned failure was injected, rather than observed
from a naturally failing server.

### Review replay - 2026-12-06 UTC

GCC 14.2.0 Release, pinned JUCE 9.0.6, Debian 13 x86-64 and Xvfb
21.1.16. The ordinary native suite passed 94 checks. The queued suite
reported 154 checks and the same four missed confirmations. Each of
those events reached the field with one release and one press and made
no file or metadata change. The standalone split-pair test kept the
field open for both keys. Trusting the split release in a diagnostic
build wrote a preset and published one update for each key. Both forced
abort paths released the key. The private server rejected a mismatched
socket-owner PID before injection. Injected missing key-state results
blocked confirmation for both keys, and mouse Save succeeded once.

### Existing Linux build migration

Start with a disposable project checkout and configure an unpatched revision
using the pinned JUCE source. Record the nested `tools/CMakeCache.txt` path
and its `CMAKE_HOME_DIRECTORY`. Check out the patched project revision in the
same project directory and reconfigure the same binary directory. Repeat with
FetchContent and with `ANAMORPH_JUCE_PATH` pointing to a clean checkout of the
pin. A stale-cache failure in the older patch revision identifies the old
unpatched source and the new prepared source in the same nested cache.

Under HD-20, the patched build uses the `juce-build` sibling of its verified
`juce-src`. Check that the nested cache identifies that sibling source and
that a second configure reuses the pair. Build the VST3 and test targets
before replaying the isolated X11 probes. To check rollback, return the
disposable checkout to the unpatched revision and reconfigure with the
original dependency setting. The original nested cache and unrelated build
artifacts remain available.
