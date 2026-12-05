# KI-019 X11 foreground-latch evidence

The source under test is Anamorph `e1607daff23bdd2bb9840cd1c63a4dd5655d9d15`
with JUCE `654bdbc7a9db0dae90849b44abe91f339e9f0768` (9.0.6).
JUCE's [FocusOut handler](https://github.com/juce-framework/JUCE/blob/654bdbc7a9db0dae90849b44abe91f339e9f0768/modules/juce_gui_basics/native/juce_XWindowSystem_linux.cpp#L4032-L4052)
clears the latch on peer focus loss. Anamorph's existing popup watcher uses
that foreground state for parented menus. This witness uses an Xvfb native
peer and a second X11 client.

## Retained observation

The [original probe](original/GuiFocus.cpp), [executed arguments](original/gui-focus.commands.json),
[link helper](original/link_probe.py), [configure log](original/logs/baseline-configure.log),
[build log](original/logs/gui-focus-build.log) and [execution log](original/logs/gui-focus-external-focus.log)
are unchanged files from the independent audit archive with SHA-256
`6c7925b53a4a61d7186ae4273a2d8c9c9a3bca4302aaa940c32a03740402d8f2`.
The path names in those records describe the original disposable checkout
and its local tool directories. The original log read back a cleared latch
and closed popup before teardown. Its final assertion was after teardown,
and the printed pointer check used an intended destination.
The historical helper's optional donor-object mode did not authenticate
the donor's build flags or source state. Use the replay below for new
evidence with a single configured build and a recorded cleanliness check.

## Strengthened execution

The [follow-up probe](followup/FocusedPopup.cpp) reads the actual pointer
through X11 after the motion request has completed. It confirms server and
JUCE foreground focus while the actual Preset menu is open. An independent
client takes focus. The probe then asserts that the latch clears and the
popup closes while a lifetime witness still points to the live editor.
A separately reopened popup is used for the editor-destruction control.

The [normal execution](followup/focus-strengthened.log) at
`2026-12-05T23:14:48Z` passed 23 assertions. The [stale-latch control](followup/focus-stale.log)
at `2026-12-05T23:14:49Z` used a synthetic FocusIn notification sent after
the genuine focus handoff. The server continued to report external focus.
The latch stayed set and the menu stayed open. Both pre-teardown assertions
failed. The subsequent editor-destruction control still passed.
The control runs only on an isolated test display and changes no source,
dependency, or production event handling. Assertion counts include polling
steps and may vary with the server schedule.

This tests the original foreground-latch mechanism in the recorded X11
route. Native DAW and window-manager combinations require separate evidence.

## Replay

The recorded build used Debian 13 x86-64, GCC 14.2.0, CMake 4.5.1 and
Ninja 1.13.2. Build the State test using the existing Linux development
dependencies and the audited release configuration. Set `evidence` to
this evidence directory, `juce` to the clean checkout at the SHA above,
and `scratch` to a writable directory outside the source tree.
Run these commands from the exact clean Anamorph baseline.

```sh
cmake -S . -B "$scratch/build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DANAMORPH_BUILD_TESTS=ON \
  -DANAMORPH_JUCE_PATH="$juce"
(cd "$evidence" && sha256sum -c SHA256SUMS)
python3 "$evidence/replay.py" "$scratch/build" "$scratch/focus"
xvfb-run -a -s '-screen 0 2200x1200x24' "$scratch/focus"
xvfb-run -a -s '-screen 0 2200x1200x24' "$scratch/focus" --stale-foreground-control
```

The first run exits 0. The second exits 1 with the two named failures.
Use a fresh CMake build directory configured from the clean, pinned
checkouts. The helper rejects tracked edits in either checkout and
successfully builds the State target with Ninja before extracting its link
command. This refreshes stale objects after an ordinary tracked edit is
restored. Build objects must come from this configured build.
The helper records arguments using the full executable name, so outputs
named `focus.normal` and `focus.original` use separate records and objects.
Pass `--original` to compile the historical probe instead and invoke that
executable with `external-focus`.
