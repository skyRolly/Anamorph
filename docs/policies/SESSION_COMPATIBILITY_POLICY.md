# SESSION_COMPATIBILITY_POLICY.md

Subset of `COMPATIBILITY_POLICY.md`. Governs state serialization
(`getStateInformation`/`setStateInformation`). Ledger: `docs/architecture/SERIALIZATION_REGISTRY.md`.

## Rules

1. **Serialization fields are immutable.** No field in `AnamorphRoot`, `ANAMORPH` (APVTS),
   `ANAMORPH_INTERNAL`, or `AB` may be removed or have its meaning changed without an ADR +
   migration.
2. **Additions must tolerate absence.** A new field must have a default applied when an older
   session lacks it, so old sessions still load.
3. **Every legacy read path stays.** The 0.2, pre-0.6.4, and pre-0.8.4 read paths must remain
   (see `SERIALIZATION_REGISTRY.md` → "Legacy root formats").
4. **A save→load round-trip must reproduce** the sound, preset name, dirty-star, both A/B slots,
   the active slot, and — since 0.9.2 (ADR-0024 as amended) — the **preset indicator identity**,
   which is metadata: the sound must restore identically even when the identity does not resolve.
5. **View params are preserved on restore.** `applyStatePreservingView` keeps the current
   `pid::viewParams` (Bypass) across an A/B/undo/preset apply.
6. **`presetBaseline` is a comparison key, not a value the plug-in must reproduce.** It carries a
   signature of the sound a state set was clean at, so `isDirty()` can answer "has the sound moved
   since". Rule 1 governs the FIELD — it is still written, still read, still tolerates absence — and
   nothing about the sound, the name or the identity depends on it. What it is compared against may
   therefore change when the definition of "the same sound" is corrected, and the only consequence
   is which way a modified-marker points. **Recorded change (0.9.7, ADR-0036 §17):** the signature is
   now taken on the grid the plug-in actually renders and stores
   (`anamorph::normalisedAsRendered` = `convertTo0to1(convertFrom0to1(v))`), which is a no-op for
   every stock parameter and snaps the custom `RawChoice`/`RawBool` values. A session saved by an
   older build can therefore restore showing a modified-marker it did not show before, in **two**
   cases: a host-automated sub-step value on a discrete parameter (always), and any of the four
   custom-mapped frequency parameters at a value where the float round trip crosses a 5-decimal
   boundary (roughly 1 value in 500). Cosmetic, no sound change, no field change, and self-correcting
   on the next save or preset load — both recompute the baseline under the new definition. The
   corrected definition is the point: the old one marked a preset clean against a sound its own file
   could not hold. **Recorded change (0.9.7, ADR-0037):** a per-slot baseline the session does not
   carry (a pre-0.6.4 slot, or an emptied `slotABase`) is derived at decode from the slot's own
   stored values, so a re-saved legacy session records it; it was resolved by a live read on the
   first switch-in. Same field, same meaning, no format change — the read paths of rule 3 all stay.

7. **A chunk is bounded before it is parsed (0.9.9, ADR-0056).** Both documents a host chunk carries
   — the session document and **each** A/B slot payload, which is parsed separately and nests
   separately — must be at most **256 KB**, nested at most **8** deep, and carry no `DOCTYPE`, before
   `juce::parseXML` sees them. **An opening tag that reaches the end of the text with a quote still
   open is refused on the same rule (2026-09-21, ADR-0056 §"Correction"):** the scan cannot bound the
   depth of text it stopped reading, and the parser does not stop where that premise assumed. That is
   an implementation repair of this rule rather than a further narrowing of it — every shape it newly
   refuses is one `juce::parseXML` answers with null or does not answer at all, so the set of chunks
   that RESTORE is unchanged. This NARROWS what `setStateInformation` accepts, which rule 1 governs
   and the Architecture Review Gate gates; the owner ruled it on 2026-09-19 against measured crash,
   hang and unbounded-read behaviour reachable on both paths. It is compatible with every session
   this product has written by a wide margin — measured chunks include 10 629 bytes at depth 3
   and the 12 157-byte 9.0.3 capture used by the 9.0.4 audit (also depth 3); its largest slot is
   2 632 bytes at depth 2 (`worklogs/JUCE904_UPGRADE_0.9.9.md`). None carries a `DOCTYPE`, and the three legacy root formats rule 3
   keeps alive are 268 / 590 / 740 bytes at depth 2–3. A refusal is the outcome each path already
   had: `decodeRestore` returns false and touches nothing; a refused payload leaves the slot invalid
   for `abEnsureInit()` to re-seed. Nothing else about acceptance changed — see
   `SERIALIZATION_REGISTRY.md` for the shapes host state still takes and the reason.

### Chorus Depth recovery (ADR-0081)

The registered default is 10% for recovered Chorus Depth in readable states that
lack a usable value. This specific owner decision preserves the previous restore
rules, including session `raw` precedence, preset plain-value interpretation and
refusal of invalid documents. A usable explicit 50% still restores as 50%. See the
scope and release verification in [ADR-0081](../architecture/design-decisions/ADR-0081-chorus-depth-default.md).

## Required verification before release

- `[ ] Session reload verified` (save in version N−1, load in version N — sound identical).
- `[ ] Presets migrated` (factory + a user `.anamorph` still load).

These same checks are enforced at release time via the release compatibility checklist
(`docs/procedures/RELEASE_COMPATIBILITY_CHECKLIST.md`).

Evidence [Verified]:

- src/PluginProcessor.cpp:2981-3030 writes the `AnamorphRoot`, APVTS, Settings,
  both A/B slots and the final XML binary. `getStateInformation` selects the
  program snapshot used for that write at src/PluginProcessor.cpp:3032-3121.
- src/PluginProcessor.cpp:3123-3367 decodes the binary and its current and
  legacy state forms.
- src/PluginProcessor.cpp:2610-2626 contains the preset and slot identity
  helpers. src/InternalState.h:204-328 covers Settings migration and restore.

## Enforcement

A serialization schema change is an **Architecture Review Gate** item and an **AI Agent Hard
Stop** (`AI_AGENT_POLICY.md`). Changing this policy requires an ADR.
