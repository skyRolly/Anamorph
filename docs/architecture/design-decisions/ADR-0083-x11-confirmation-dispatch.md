# ADR-0083 - Ordered X11 Save Preset confirmation

**Status:** Accepted engineering scope under owner decision HD-12 (2026-12-06 UTC). Qualified review and native acceptance remain open.

## Context and problem

The pinned JUCE component receives a normalized Return press and a separate
boolean key-state notification. A live X11 keymap query cannot establish the
ordering or origin of those notifications. The queued physical re-press
fixture loses four genuine confirmations. A second X11 observer also sees
events ahead of the name editor's preceding text input.

## Options

Keep the conservative snapshot guard, submit from a secondary observer, or
classify confirmation events in the existing JUCE dispatch that delivers the
editor key. The first leaves the functional failure. The second would give a
different event queue ownership of the save transaction.

## Decision

Keep JUCE 9.0.6 upstream commit `654bdbc7a9db0dae90849b44abe91f339e9f0768`.
Authorize a reproducibly applied X11-only extension for ordered Return and
keypad Enter metadata on the existing focused-component dispatch. An
unclassifiable native event cannot submit a preset. Preserve unrelated
components, the existing submission transaction and the host's connection
and repeat settings. No thread or input interception is introduced. This
narrowly amends the earlier restriction in HD-01. HD-02 and HD-03 retain
their fail-closed and private-test-display requirements.

## Consequences

Distinguish the upstream base from the patched effective dependency in
builds and evidence. Retain the physical and synthetic repeat controls, both
key identities, pre-dispatch text, focus and transaction checks. Remove the
extra production Xlib connection if ordered dispatch covers its role.

## Related code

`src/PluginEditor.cpp`, `tests/editor_return_key_tests.h` and
`worklogs/save-preset-return/SplitRepeat.cpp`.

## Evidence + confidence

The original native-peer fixtures verify the four missed physical presses
and establish the observer ordering limitation. The approved extension still
requires final-head review and verification in supported hosts.
