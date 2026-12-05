# ADR-0081 — Unified 10% Chorus Depth default

**Status:** Accepted — explicit owner Architecture Review. Release compatibility verification remains open.

**Date:** 2026-12-05 (Asia/Shanghai)

## Context and decision

[ADR-0080](ADR-0080-chorus-production-compatibility-proposal.md) approved the conventional
Chorus replacement at its existing 50% Depth default. The new owner decision independently
changes that default to 10%. The depth control, host registration, editor resets, factory
loader, live non-finite reads and stored-sound recovery already derive their defaults from
the registered parameter. Changing the declaration changes those outcomes together.

- **Option 1 — accepted.** Declare 10% once for `chorusDepth`. Use it for fresh instances,
  the host-advertised default, editor reset, inherited factory values and every existing
  fallback to the registered default. The owner explicitly accepts that readable partial
  or damaged persisted sounds that previously recovered to 50% now recover to 10%.
- **Option 2 — historical proposal, rejected.** Use 10% for new or reset instances and
  retain 50% for persisted recovery. This was initially proposed to preserve the result of
  old partial states. It would require two defaults and a restore-specific branch. The owner
  requested a unified default and rejected that branch, migration, and any version field.

The same dispatch and data rules continue to apply. Sessions, A/B and undo/redo resolve a
usable normalized `raw` first, then a usable plain `value`, then the registered default.
Readable user presets use plain `value` and the same registered default as their fallback.
A missing parameter node can fall back. A file that fails structural validation, such as
a preset `PARAM` with no required `value` attribute, remains refused. Invalid A/B slot payloads
retain their existing reseed from live sound. Out-of-range finite numbers still clamp,
and all usable explicitly stored settings, including 50%, keep their existing meaning.

## Compatibility and scope

The [Compatibility Policy](../../policies/COMPATIBILITY_POLICY.md) records this specific owner
exception to same-sound recovery for a missing or unusable Depth in readable older sound data.
It retains every legacy read path and the original recovery rule. Only the value supplied by
that rule moves. ADR-0080's adoption exception does not cover this decision. Validation of
actual state loading, host restore and the Release Compatibility Checklist remains required.

The parameter remains `chorusDepth` with version hint 1, a linear 0–1 range, a 0.001 step, and
its existing automation flags and mapping. Serialized fields, public identities, DSP,
oversampling and reported latency are unchanged. The factory table is unchanged. Vocal Air
and Tape Chorus retain 28% and 50% respectively. The other eight factory presets inherit the
new Depth, which is inactive in their selected algorithms.

## Verification

The registry snapshot records only the revised default. The State suite exercises new
construction, the real editor value and two reset gestures, all ten factory loads and
repeats, preset identity and clean signatures, A/B and undo/redo, modern and legacy
state, user files, malformed numbers, exact usable values, repair on resave, and notification
counts. The processor witness compares unaffected voices and switches with a 50% control.

Host default display may depend on DAW caching. Validate the current binary's metadata and
the actual saved-session, preset and automation workflow in the named hosts. Observe that a
configuration with a persisted usable 50% stays at 50% and a readable state with no usable
Depth resolves to 10%. The owner's earlier Chorus audio acceptance retains its scope.
No further general Chorus audition follows from the new default.

## Related code and evidence

- **Source verified:** `src/PluginParameters.cpp:272-277` declares the host default.
  `src/PluginParameters.h:183-196` supplies the shared session resolver.
  `src/PluginProcessor.cpp:1251-1274,1405-1415` applies private-tree repair and reassertion.
  `src/PresetManager.cpp:276-284,580-594,702-722` applies and signs user-preset and session state.
- **Tested:** `tests/chorus_depth_default_tests.h` uses the real processor and editor.
  JUCE 9.0.6 derives its AU and VST3 default metadata from `getDefaultValue()`. The tests check this
  registered value. Native host metadata and recall verification remain separate.
- **Historical evidence:** [ADR-0080 integration](ADR-0080-chorus-production-compatibility-proposal.md#main-integration--2026-12-05-asiashanghai)
  records the owner-approved Chorus baseline, merged as `2e47cdc6`. The 10% default is a
  follow-up under this ADR, with independent review and CI.
