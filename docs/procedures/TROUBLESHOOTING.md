# TROUBLESHOOTING.md

Diagnosing build, validation, and runtime problems. For the validation workflow see `TESTING.md`.

## Build / configure

| Symptom | Cause | Fix |
|---|---|---|
| FetchContent fails to clone JUCE | No network to `github.com` | Use a local checkout: `-DANAMORPH_JUCE_PATH=/path/to/JUCE` (BUILD.md). |
| An ordered-key JUCE receipt rejects the prepared source | A cached effective tree differs from its pinned base and platform patch | Retain the rejected identity directory for inspection. Reconfigure in a clean build directory or set aside that complete identity directory. Use the clean pinned checkout with either dependency route. |
| Missing X11/ALSA/GTK headers on Linux | Build deps not installed | Run `scripts/setup-linux.sh`. |
| `libwebkit2gtk-4.1-dev` not found | Newer/older Ubuntu | Try `libwebkit2gtk-4.0-dev` (scripts/setup-linux.sh:73 installs 4.1; :110 documents the fallback). |
| `EGL/egl.h` not found on Linux | `libegl-dev` missing — JUCE 9 builds its Linux GL context on EGL | `scripts/setup-linux.sh` installs it (scripts/setup-linux.sh:18-20,72); on a hand-rolled dep list add `libegl-dev`. |
| `search did not complete` in `run-pluginval.sh` | Bundle enumeration failed, even if `find` printed a match. | Resolve the reported search error or name the intended existing bundle in `ANAMORPH_PLUGINVAL_BUNDLE`. The wrapper stops before preparing pluginval. |
| `AnamorphTests not found` when testing | Not built, or tests disabled | `scripts/build.sh`; ensure `ANAMORPH_BUILD_TESTS=ON`. |
| Wrong/old JUCE behaviour | Stale fetched JUCE | Confirm the pinned commit `ae9ad0d…` — CMakeLists.txt:71 (`ae9ad0d`) — = JUCE 9.0.7 — CMakeLists.txt:70-72 (`9.0.7`); a JUCE bump is a Build System change (ARCHITECTURE_REVIEW_GATE, ADR-0022 / ADR-0026 / ADR-0054 / ADR-0060 / ADR-0061). |
| Configure fails with `stale JUCE cache` | The cached `ANAMORPH_JUCE_TAG` or `ANAMORPH_JUCE_VERSION` still selects 9.0.2, 9.0.3, 9.0.4, 9.0.5 or 9.0.6; configuration stops before fetching | Run the directory-specific reset command printed by the error, resetting both values, then build that same directory. For example, from the repository root, use `cmake -S . -B build-bench -UANAMORPH_JUCE_TAG -UANAMORPH_JUCE_VERSION` followed by `cmake --build build-bench` (add `--config` for a multi-config build). For an intentional older-JUCE comparison use `-DANAMORPH_JUCE_PATH=/path/to/JUCE`. Evidence: `cmake/CheckJuceCache.cmake`. |
| Linker errors mixing JUCE modules | DSP compiled as a STATIC lib | The DSP core uses an **INTERFACE** library (CMakeLists.txt:407-419). Compile its sources into the final consuming target. |

## Validation (pluginval)

| Symptom | Cause | Fix |
|---|---|---|
| pluginval crashes on editor open/close (Linux) | Known host-side JUCE X11 `XEmbedComponent` use-after-free (not the plugin) | Handled by the crash-only retry in `scripts/run-pluginval.sh:155-228`; the plugin already drops its OpenGL child window on Linux (ADR-0011). |
| The step says `FAILED … real validation failure` | A genuine validation defect (or a pluginval timeout, which also exits 1) | Read the log line; do **not** retry. |
| The step says `CRASHED …` on macOS, exit 9 | pluginval trapped the signal itself and exited 9 — read the `pluginval received <signal>, exiting immediately` line just above it | A crash, not a validation failure, and macOS does not retry. Symbolicate from the log; `std::_Exit` leaves no crash report. |
| Editor tests fail "no display" | Headless without xvfb | The script uses `xvfb-run -a` when available (scripts/run-pluginval.sh:476-478); install `xvfb`. |

## Runtime / DAW

| Symptom | Cause | Fix |
|---|---|---|
| macOS plug-in missing after a ZIP install | Format, path, scan error or system policy (KI-002) | Verify the source, archive checksum and bundle location. Check the scan log. If blocked, stop, retain the warning and consult the administrator or supplier. |
| The native macOS AU host doesn't see the plugin | The native macOS AU host loads **AU only** | Install the `.component`; verify with `auval -v aufx Anmr RTec`. |
| Return is ignored in the macOS Save Preset field | The physical release barrier is still active or the event has no native dispatch authority | Release both confirmation keys before a distinct press. If the release went to a different app, cycle the pending key in the editor. Use mouse Save or Escape in an unpatched comparison. |
| Return is ignored in the Windows Save Preset field | The focused peer did not observe an ordered confirmation press and its release custody | Release the held confirmation keys before a distinct press. If opening custody is uncertain, close and reopen the dialog with the confirmation keys released. Use mouse Save or Escape in an unpatched comparison. |
| Linux VST3 is missing even though Standalone opens | The host can load its own older C++ library (KI-023) | Check the host scan log for `GLIBCXX_3.4.31` and the actual library path. Use a supported host runtime. Do not replace system libraries or copy them into the host. |
| Two Anamorph entries appear after an upgrade | The host can scan both a user copy and a system copy, or a moved bundle (KI-021, KI-022) | Record both paths and About build numbers. Back up sessions and presets. Identify the intended copy and use the corresponding removal procedure before rescanning. |
| The Linux Standalone window stays open after a close request with a menu showing | JUCE ignores a window-manager close while another modal component blocks the window | Dismiss the menu with Escape, then close the window. If it still hangs, record the host, display server and steps. |
| Plugin not offered on a mono track | Expected | mono→stereo is the headline layout; **mono→mono is Not Supported** (output is always stereo, PluginProcessor.cpp:81-82). |
| Vectorscope looks different on Linux vs macOS/Windows | By design | Linux/BSD render CPU-side (no OpenGL attach); macOS/Windows GPU-composite (ADR-0011). Visually identical. |
| DSP suddenly resets / brief glitch under extreme automation | NaN/Inf self-heal fired | A non-finite sample was produced upstream; the engine self-heals (AnamorphEngine.cpp:1256-1300). Crossovers are Nyquist-clamped (ADR-0009) — if it recurs, capture the parameter automation that triggered it. |
| A control click/pops on toggle | Should not happen | All discrete switches duck; Bypass/Multiband-Enable/Solo crossfade (ADR-0004). If reproducible, add a regression test (TESTING.md) and check the relevant click-free test. |
| Meters stuck / bar vanished | Was a NaN-latch (fixed 0.8.2) | Meters self-heal non-finite envelopes (LevelMeters.h:117-125, with `sanitize` at :204). If it recurs, the source is upstream non-finite audio. |

## "What cannot be verified headlessly"

Audio quality and GUI appearance need a DAW with audio + display. A green build + pluginval pass
is "ready to audition," not final (`docs/policies/TESTING_POLICY.md` Level 5).
