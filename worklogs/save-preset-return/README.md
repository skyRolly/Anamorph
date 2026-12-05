# Save Preset X11 confirmation handoff

The production editor under test is the PR #261 head
`32cc15519edee2aef178e5ebe41746242516d263` with pinned JUCE 9.0.6
(`654bdbc7a9db0dae90849b44abe91f339e9f0768`). The normal X11 test
continues to verify sustained physical repeat, ordinary release and a later
fresh confirmation. The main baseline's unintended held-key submission and
the candidate's passing witness remain in the independent audit archive
with SHA-256 `6c7925b53a4a61d7186ae4273a2d8c9c9a3bca4302aaa940c32a03740402d8f2`.
The separate [Carla Linux/X11 Verify result](https://github.com/skyRolly/Anamorph/pull/261#issuecomment-7446680585)
passed all eight criteria for the tested Debug VST3, including both held
keys, later confirmation, mouse Save, saved-value recall and Escape.

## Queued physical release and press

Use the existing Linux Release build with the dependencies and Xvfb
procedure in [Testing](../../docs/procedures/TESTING.md#editor-return-and-keypad-enter).

```sh
cmake --build build --target AnamorphStateTests
xvfb-run -a -s '-screen 0 1600x1200x24' \
  build/AnamorphStateTests_artefacts/Release/AnamorphStateTests --editor-return-key-probe
xvfb-run -a -s '-screen 0 1900x1200x24' \
  build/AnamorphStateTests_artefacts/Release/AnamorphStateTests --editor-return-key-queue-probe
```

The second command is an opt-in failure witness. XTest opens Save from the
real menu and leaves the opener physically held. The fixture confirms focus
and then releases the opening key and presses the confirmation key during a
single JUCE callback. A server keymap round trip verifies the up state
between these events. XTest gives the next press a distinct server timestamp.
Another round trip confirms the new down state before JUCE can dispatch
either event. The field's listener observes one release and one press.
Both same-key cases and both alternating cases lose the confirmation on
this PR. No file, metadata change or unrelated edit occurs in those cases.

The suite also exercises actual continuous repeat, later physical
confirmation, Space inside the name field, Escape, a two-instance focus
handoff, mouse Save and teardown while a dialog owns focus. The overlapping
held-key control records the current conservative behavior until both keys
are released. This does not specify a new simultaneous-key product contract.

## Split repeat negative control

The [standalone driver](SplitRepeat.cpp) opens the real Save name field using
a physical XTest press. On the private display it delivers a synthetic
legacy release and press in separate JUCE dispatch groups, while the
physical key remains down. This models the split-delivery condition when
the pairing check cannot see the next queued press. Both key notifications
are observed at the field. This control is separate from the server's real
auto-repeat exercised by the ordinary suite.

Build the driver by replacing the State entry-point object
`tests/state_tests.cpp.o` with this file, reusing that translation unit's
`compile_commands.json` arguments and the State link command reported by
`ninja -C build -t commands AnamorphStateTests`. Use separate object and
executable paths. Run the resulting driver twice on the private display,
with `return` and `keypad`. The retained implementation suppresses both
synthetic pairs. The driver uses the display's existing repeat interval.
Add `--abort-held` after either key argument to force an exit while the key
is held and verify that teardown releases it. Removing only
`&& ! isReturnHeld()` from the release check
in a diagnostic copy of the editor causes each split pair to write one
preset and publish one metadata update. No shipping file contains that
mutation.

## Decision boundary

JUCE's X11 key-release handler pairs a release with a queued press only
when its timestamp and keycode match. See the
[pinned handler](https://github.com/juce-framework/JUCE/blob/654bdbc7a9db0dae90849b44abe91f339e9f0768/modules/juce_gui_basics/native/juce_XWindowSystem_linux.cpp#L3852-L3888).
The save field receives a boolean key-state callback and a normalized Return
press. Both a separated repeat pair and a backlogged genuine pair present
a release, a press and an already-down physical state at dispatch. The
current X11 query reports the present keymap. It cannot recover earlier
event provenance. A delay or removal of the physical guard would not
establish freshness for both sequences.

The existing helper opens its own display only when the dialog arms. It
loads the existing X11 runtime dynamically. Missing entry points or a
failed display open fall back to JUCE's cache. Unmapped keycodes are ignored.
A hypothetical return without populated data would look like all-up in the
current zero-initialized buffer. The tested Debian Xlib binary returns 1
after copying the server reply. No ordinary returned failure was reproduced.
The dialog owns the state on the message thread. Closing the
dialog, releasing the guard or destroying the editor tears down the display;
the library outlives its close call. The helper does not own the host
connection. The follow-up changes no production key path.

The remaining review decision is whether to retain the held-key correction
with this bounded missed-press limitation or authorize a separate,
component-scoped source of ordered native key events. Any new source must
demonstrate causal matching at focus, repeat and teardown boundaries while
retaining the existing host connection, dependencies and normal submission
routes. Named-host Windows and macOS, rapid sequences in an actual DAW,
REAPER focus and assistive-device behavior remain separate checks.
