# ADR-0076 — JUCE 9.0.5 to 9.0.6

**Status: Proposed; HD-10 approves retaining the integrated pin (2026-12-06 UTC).** Required qualified verification, native compatibility and version-specific Level 5 remain open. The initial proposal was recorded on 2026-12-01 UTC.
This candidate selects the official JUCE 9.0.6 commit `654bdbc7a9db0dae90849b44abe91f339e9f0768` instead of
9.0.5 `d60b7a78030661574a615b586d9325ba7a7fa7dd`. It amends the previous pin only if approved.

## Decision and scope

Keep the immutable FetchContent pin, codec exclusions, local comparison path, product formats,
compiler and DSP settings. Refuse old 9.0.5 cache fields before fetching, without changing
custom pins or the local comparison path. Parameter IDs, serialization, latency and product
identity are intended to remain unchanged. A human with DSP/audio context must review the
change and its validation before integration; no release or merge is authorized by this ADR.

## Upstream and compatibility review

The [official release](https://github.com/juce-framework/JUCE/releases/tag/9.0.6) and
[breaking changes](https://github.com/juce-framework/JUCE/blob/9.0.6/BREAKING_CHANGES.md)
identify the tag and a change to deprecated `MessageBoxOptions::makeOptionsYesNo` keyboard
dismissal. No direct use was found in this project's `src/`. JUCE requires C++17 (C++20 for
Windows MIDI Services); this project retains C++23. Upstream lists Xcode 12.4, VS 2019 and
GCC 7/Clang 6 as minimum build tools, and Windows 10 1607/macOS 10.11 as deployment minima;
the product's stricter declared platform, compiler, ISA and ABI requirements still apply.

The `juce_dsp`, `juce_audio_basics`, and `juce_data_structures` module differences are version
metadata only. APVTS source is unchanged. That is source evidence, not proof of identical audio
or state across hosts. Upstream modifies VST3 Windows REAPER DPI handling and null context-menu
handling, AU parameter value-string ownership, OpenGL drawing, popup accessibility/focus, native
window ordering, and `File` path handling. Exercise editor menus, scaling and lifetime, file/preset
operations, AU/VST3 host integration, parameter lists, saved sessions, latency and PDC on real
hosts. AAX 2.10 is bundled upstream, but is not a product format. JUCE's SPDX package entries
change the AAX SDK from 2.9 to 2.10; no other package was added or removed in the normalized
9.0.5/9.0.6 inventory comparison. Licensing and compiled-component checks remain required.

Preset selection restore calls `File::isAbsolutePath` on the stored `userFile` field.
On Windows, JUCE 9.0.6 no longer treats drive-relative forms such as `C:foo` as absolute;
the subsequent `getChildFile` path also changes. Normal encoding writes a bare direct-child
name or a full path, but hand-edited or unusual legacy state can contain such a value.
Compare restore/selection behavior for those values and valid drive and UNC paths on Windows;
the source review alone does not establish cross-version equivalence.

JUCE 9.0.6 also changes synthetic mouse moves to use the live raw pointer position when not
dragging, retaining the previous state while dragging. The historical tooltip investigation in
`src/PluginEditor.h` described 9.0.5 behavior; the existing live-hit-test guard remains in place.
Test stationary and moving pointers, drag, tooltips and menu shields in native hosts before
deciding whether the changed upstream behavior affects the product.

## Required evidence and rollback

The full existing CI matrix, DSP and state suites, old/new engine comparison, pluginval at the
configured strictness in both modes ×3, compatibility checklist, native host/editor checks and
Level-5 listening remain required. No prior 9.0.5 attestation is transferred to this target.
Do not weaken test expectations, compiler/ABI requirements, or validation to accommodate the
upgrade. Validation results and outstanding checks are recorded in the PR; passing automation
does not constitute human review. Roll back by reverting this candidate and resetting both cached
JUCE fields before rebuilding the previous verified commit.

## Review fields — 2026-12-01 UTC

**Context and problem.** Main uses 9.0.5; the requested 9.0.6 update changes framework
host and file behavior, so source review and compatibility evidence must precede acceptance.

**Options.** Retain 9.0.5 until the new evidence and review are complete, or adopt the
immutable 9.0.6 pin with the existing gates. A mutable tag would weaken reproducibility and
is not proposed. This candidate proposes the second option; the human decision is pending.

**Consequences.** The cache guard requires both stale fields to be reset; explicit local
comparisons remain available. Windows path, tooltip and native host behavior require the
checks above. No parameter, format, latency or state-contract change is authorized here.

**Related code.** `CMakeLists.txt`, `cmake/CheckJuceCache.cmake`,
`tests/juce_cache_tests.py`, `src/PresetManager.cpp` and `src/PluginEditor.h`.

**Evidence and confidence.** The [PR](https://github.com/skyRolly/Anamorph/pull/250)
records tested commit identities, CI, bounded Linux VST3 comparisons and unresolved checks.
The pin and cache guard are source-verifiable; native DAW compatibility, full component
re-verification and Level-5 acceptance remain unverified.


## Owner retention decision HD-10 - 2026-12-06 UTC

The [owner-delegated decision record](../../../worklogs/engineering-review/juce906-owner-decision.md)
preserves the task authorization and its verification boundary.
The owner directs retention of JUCE 9.0.6 at
`654bdbc7a9db0dae90849b44abe91f339e9f0768`. PR #250 integrated this pin
as `cd665d1cfe2af41a6eb4d544122147be4c9f19c8`. Its reviewed head was
`a1e7fc0253b2e3833a4dfcbf838cd23bd119232a`. The previous choice
between retaining 9.0.6 and rolling back is settled. The fallback
procedure above remains historical and available if separately authorized.

At source `77a2abe0f475bba3924bb1096acbd2f8b217fdf6`, 29 real CMake
cache-fixture tests passed, including both 9.0.5 stale-cache fields and
intentional local source selection. Two GCC 14.2.0 Release DSP dumps
using that same first-party tree and local 9.0.5 and 9.0.6 checkouts
matched in all 32 engaged cases and all five transition cases, including
reported latency and transition traces. The table hashes are
`7cfcd65852cd5716d272310cd6ae77c50e8be6636e03bb42923f4ff2e0519946`
and `9a445b7980224f261d7063234c8f9ea58f85601e9c2e2930c92dbd2a5b52592e`.
The APVTS source is unchanged, matching the ADR-0057 store-order source
premise. The Linux State suite passed its automation and restore checks.
The [historical comparison evidence](../../../worklogs/engineering-review/juce906-comparison/README.md)
links the four raw tables, recovered build commands, cache and State output,
and the Linux object and upstream inventory checks. It identifies which
records came from the original archive and which were recovered separately.
A retained-checkout readback verifies the commits at both recorded local
paths and binds the matched tables to the replayed binaries.

Both upstream SPDX inventories list the same 63 package names. Apart
from JUCE and module version metadata, AAX is the changed package
version. No upstream license or copying file changed between the pins.
A local 9.0.6 Linux Release object check observed JPEG, FLAC, SheenBidi
and HarfBuzz symbols and empty WebP objects. The codec exclusion flags
and VST3/Standalone targets remain. The two AU/Windows native inventories
and platform-specific paths remain separate checks.

The owner decision authorizes retention. It does not attest a separate
qualified review or completion of Windows drive-relative/UNC preset
paths, REAPER DPI, VST3 menus, AU value strings, native mouse and tooltip
routing, accessibility and focus, lifecycle, saved-session recall, host
PDC or version-specific Level 5. The previous 9.0.5 acceptance remains
with its original binary scope.
