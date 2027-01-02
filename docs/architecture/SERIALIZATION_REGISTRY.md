# SERIALIZATION_REGISTRY.md

Field-level ledger of everything written to session state. Companion to
`STATE_SERIALIZATION.md`.

## INVARIANT (binding)

> **Serialization fields are immutable.** Removal is prohibited. Deprecation requires
> migration support (a read path for the old field). Adding a field is allowed only if absence
> is handled (a default), so older sessions still load.

Evidence [Verified]: backward-compat paths at src/PluginProcessor.cpp:3185-3188 (pre-0.8.4, `resolveLegacy`), :1287-1360 (pre-0.6.4 `readSlot`), :1388-1410 (0.2 bare APVTS);
src/InternalState.h:205-440.

## Numeric XML formatting (0.9.10)

Session root, each separately serialized A/B slot and preset files use `SerializedXml.h` to spell
numeric NaN on a private tree copy before JUCE's XML writer. This avoids JUCE 9.0.4's undefined
NaN-to-int conversion in `serialiseDouble`, while retaining the same XML text and existing readers.
Finite values and fields are unchanged; live APVTS and cached slot trees are not sanitized.
This chooses no new invalid-parameter policy. Evidence: State test 142 and
`worklogs/STATE_HOST_HARDENING_0.9.10.md`.

## Invalid-value restore window (0.10.0 / ADR-0067)

The existing usable-`raw` > usable-`value` > default resolution is unchanged. The private
restore copy now also replaces an unusable `value` when `raw` is usable, before JUCE can
notify that unusable number. Final exact-raw reassertion remains authoritative. Only malformed
value spellings are repaired on the next save; fields, valid finite bytes and parser
acceptance remain unchanged. State test 147 guards notifications, final readback and saves.

## `AnamorphRoot` properties

| Field | Type | Introduced | Migration Required | Required | Default if absent |
|---|---|---|---|---|---|
| `presetName` | String | ≥0.6 (Unverified exact) | No | No | `PresetManager::defaultName()` — **absent ≠ empty**, see below |
| `presetBaseline` | String | 0.6.x (#6) [Partially Verified] | No | No | `baselineOfRestore` clean baseline |

Source: src/PluginProcessor.cpp:2996-3004 (write), :1268-1277 (read), :1104-1105 (adoption).

**`presetName`: absent and empty are different answers.** The property is *absent* only in a session
that predates it (< 0.6); it resolves to `PresetManager::defaultName()`, whose name-fallback tick is
the documented ADR-0024 answer for a session carrying no identity. A *present but empty* value is a
real state — "this state has no preset" — and is adopted verbatim; since 0.9.2 a session saved while
sitting on a nameless A/B slot stores exactly that, so turning it back into a name would invent one.
Neither case may fall back to `presets.currentName()`: `presets` is a processor member and a host
reuses one instance across `setStateInformation` calls, so the live name is the **previous project's**
— the same rule `readSlot` follows for the A/B slots. The adoption therefore assigns the name
unconditionally, and only `setStateInformation` (which can see `hasProperty`) resolves absence.
Source: src/PresetManager.h:121-126 (`defaultName`); src/PluginProcessor.cpp:2936
(`adoptRestoreTail`'s adoption).

**A malformed legacy Setting resolves to a valid setting, deterministically** (2026-09-01, ER-STATE-17). Pre-0.8.4 sessions carry Oversampling, UI Scale and Scope Persistence as APVTS `PARAM`s that `InternalState::migrateFromLegacyApvts` converts. Each value now passes the same usability predicate as the session and preset paths (`SerializedNumber.h`: plain decimal text, finite after float narrowing) — anything else means the field's **default**, exactly as an absent node does — and the choice indices are clamped into the ComboBox domain (`oversample` ids 1..4, `uiScale` 1..5; `scopePersist` to 0..1) in double **before** the integer conversion, so that conversion is defined for every input and the `+ 1` cannot overflow. Before this the value went straight into `(int)`, which is undefined for NaN, ±inf and out-of-range doubles, and JUCE's parser accepts "nan"/"inf": measured on x86-64 every such value became −2147483647 in the tree and was written back out on the next save; "2147483647" wrapped to INT_MIN through a second UB; AArch64 saturated the same inputs differently. Valid legacy values convert exactly as before (State tests 5 and 6 unchanged); State test 28 pins 88 synthetic cases over both legacy shapes, plus 36 on the real frozen pre-0.8.4 fixture mutated in place with its surrounding session asserted intact (round 13). Source: src/InternalState.h:261-306.

**A recognised root with no sound child is not a restore either** (2026-09-01, ER-STATE-15). An
`AnamorphRoot` whose `ANAMORPH` child is absent restores no parameter at all, so `setStateInformation`
now returns before the adoption block for it, exactly as the foreign-root case below does. Adopting
the metadata would have relabelled the sound the user already had with the incoming session's preset
name, indicator tick and dirty baseline, and handed it the incoming Settings, while nothing audible
moved — "metadata describing a session that was never loaded", which is the same failure the next
paragraph exists to prevent. `getStateInformation` appends the child unconditionally, so no session
this plug-in has ever written reaches that branch and no valid session changes behaviour; what
reaches it is a truncated, hand-edited or forward-version blob. Source:
src/PluginProcessor.cpp:3042-3153; State test 27.

**A chunk of neither recognised shape is not a restore at all.** `setStateInformation` handles two
root shapes — `AnamorphRoot` and the bare 0.2 APVTS tree. Anything else (a foreign or
forward-version root) matches neither, so no parameter, Settings value or A/B slot is touched, and
the function **returns before the adoption block**: preset name, identity, checkmark and dirty
baseline all stay exactly as they were. That is the same answer the guard at the top already gives a
blob `getXmlFromBinary` cannot parse — input we do not recognise never becomes state. Source:
src/PluginProcessor.cpp:3332-3366 (the else-branch), :607 (the unparsable-blob guard).

### The preset **indicator identity** (0.9.2, ADR-0024 as amended)

> **Architecture Review sign-off.** Adding these fields is an `ARCHITECTURE_REVIEW_GATE.md` item.
> Cleared by the maintainer on **2026-08-07**, re-confirmed **2026-08-08**; what was reviewed is
> recorded in **ADR-0024 §Amendment → Serialization sign-off**. That sign-off covers these fields
> only — the gate still applies to every future field add, removal or semantic change.

Three additive `AnamorphRoot` properties, plus three per A/B slot below. They record which preset
row the indicator should point at, so a reopened project ticks the row that produced the sound even
when a user preset shares a factory preset's NAME. **Metadata only** — the sound is restored from
the `ANAMORPH` child and is bit-identical whether or not these resolve — and **nothing is written
into a user preset FILE**: that format is unchanged.

| Field | Type | Introduced | Migration Required | Required | Default if absent |
|---|---|---|---|---|---|
| `presetSource` | String (`""` / `"factory"` / `"user"`) | 0.9.2 | No | No | `""` → identity `unknown` |
| `presetFactoryId` | String | 0.9.2 | No | No | `""` |
| `presetUserFile` | String | 0.9.2 | No | No | `""` |

`presetUserFile` holds the preset's **file name** when it sits **directly in** the user preset
folder (exact parent path) *and* that name cannot be mistaken for a path; its absolute path in every other case — a file
opened through "Load Preset…" from elsewhere, one nested in a sub-folder, or one whose name
`juce::File::isAbsolutePath` accepts (a leading `~` on POSIX). Both conditions exist to keep
`decode(encode(s)) == s` true: the direct-child test is not a descendant test, because `refresh()`
scans non-recursively and a nested file encoded by name would decode to a *different* same-named
file in the folder; and a `~`-leading bare name would decode to a literal relative path rather than
the file in the folder. Encoding and decoding live in one place —
`PresetManager::encodeSelection` / `decodeSelection`.

Resolution uses **exact catalog path strings** (`getFullPathName()`) without canonicalisation, so
a path that reaches the same file by a different spelling, or an absolute path read on a different
platform, resolves to nothing and ticks nothing. Accepted and explained in ADR-0024 §Consequences.

Absent, empty, half-written or unrecognised all decode to `unknown`, which is the pre-0.9.2 name
fallback (rule 2 of `SESSION_COMPATIBILITY_POLICY.md`). A well-formed value that no longer resolves —
a removed factory id, a deleted or moved user preset — ticks **nothing**; it never falls back to a
same-named preset. Source: src/PresetManager.h:58-79 (`Selection`), :94-98 (`SelectionFields`,
`encodeSelection` / `decodeSelection`);
src/PresetManager.cpp:1358-1411 (`encodeSelection` / `decodeSelection`);
src/PluginProcessor.cpp:2621-2637 (`writeSelection`/`readSelection`);
src/PluginProcessor.cpp:3004 (root write), src/PluginProcessor.cpp:3033, 3037 (slot writes),
src/PluginProcessor.cpp:3195 (root read), src/PluginProcessor.cpp:3281 (slot read).

## `ANAMORPH` child (APVTS)

The full APVTS tree — all 36 parameters from `PARAMETER_REGISTRY.md`. Serialized via
`apvts.copyState()`; restored via `apvts.replaceState` **then** `reassertParameters`. Each
parameter is one `PARAM` node (`id`, `value`, **`raw`**). Field stability is governed by the
**Parameter ID immutability** invariant.

| Field | Type | Introduced | Migration Required | Required | Default |
|---|---|---|---|---|---|
| `<ANAMORPH>` (36 PARAM nodes) | ValueTree | ≥0.2 | No (additive only) | Yes | per-parameter defaults — an absent node resets the parameter on a **reused live instance** too, as `applySoundTree` does for presets. Applied by `apvts.replaceState` itself: it appends an empty PARAM node for every adapter the new tree does not carry, and that append sets the parameter to its default through `setValueNotifyingHost` (measured 2026-08-31, ER-STATE-07 probe step 0b). `reassertParameters`' default branch is a redundant backstop for the same rule, not its source — the ER-STATE-01 claim that absent nodes were skipped entirely was wrong |
| `PARAM/@value` | denormalised (real) value | ≥0.2 | No | Yes | per-parameter default |
| `PARAM/@raw` | float — exact normalised `getValue()` | **post-0.8.7** | No ◊ | No | falls back to `@value` |

**◊** `@raw` is **additive and backward-compatible**: APVTS serialises the *denormalised/snapped*
value, which for **discrete** params (Bool/Choice/Int) can differ from the raw `getValue()` by more
than pluginval's `0.1` state-restoration tolerance. `getStateInformation` stamps each `PARAM` with
its exact normalised `getValue()` as `@raw`; `reassertParameters` restores from `@raw` when present,
else from `@value`. Older sessions (no `@raw`) load unchanged; older plugins ignore the unknown
attribute. No field is removed or renamed — the schema is a strict superset.
Evidence [Verified]: src/PluginProcessor.cpp (`getStateInformation` stamps `raw`;
`reassertParameters` prefers it).

**A repair is durable even when the repaired value equals the one already in force**
(2026-09-03, ER-STATE-25). `reassertParameters` repairs a malformed `PARAM` and writes the canonical
value back into the live tree, which is what the next `copyState()` serialises. That write-back used
to sit inside the "did the live value move?" branch, so the durability of a repair depended on an
unrelated fact — and the two coincide often. Unusable text reads as the denormalised **0** through
JUCE's own parser, and the repair resolves to the parameter **default**, so for every parameter whose
range starts at its default (Drive 0..24 dB default 0, Amount 0..1 default 0, Channel Mode's first
choice, …) the corrupt file resolved to the value already loaded, the branch was skipped, and the
malformed text stayed in the tree and in every later save. Measured: `value="abc"` on `channelMode`
restored correctly, left `"abc"` in the live APVTS **and** in the re-saved session, and was still
there after a second full save/reload cycle. The same held for a usable-but-out-of-range `raw="-7"`,
which clamps to the value in force.

The write-back is therefore conditioned on **the input having been repaired**, not on the value
moving: text that is not a usable number at all, or a usable number outside the field's range. Both
attributes are rewritten when the node carries them — `raw` cannot reach a *file* corrupt (it is
re-stamped from the live parameter on every save) but it can sit in the live tree, which A/B slots
and undo snapshots copy and which the next restore prefers over `value`. **Snapping is not repair**:
a stepped parameter moving a legitimate `"0.4"` to its nearest step leaves the text alone, so a
genuinely valid value that merely happens to equal the default is not rewritten. State test 36 pins
all three cases apart, and the `raw`→`value` fallback is unchanged.

Source: src/PluginProcessor.cpp `getStateInformation` / `setStateInformation` / `reassertParameters`.

**Chorus Depth (ADR-0081):** A valid session-shaped payload continues to resolve a
usable `raw`, then a usable plain `value`, then the registered default. A readable
user preset still reads plain `value`. If those rules reach the Chorus Depth default,
it is now 10%. A stored usable 50% remains 50%. This changes no field, validation rule,
repair order or A/B reseeding behavior.

### The user **preset file** carries this same tree, and its ROOT is the acceptance test

A `.anamorph` preset file is `apvts.copyState().createXml()` — an `<ANAMORPH>` root with the same
`PARAM` nodes. **A file whose root is anything else is not an Anamorph preset and is refused**, by
both loaders, exactly as an unparsable file is (2026-09-02, ER-STATE-24). `PresetManager::loadFile`
returns `false`, `PresetManager::load` is a clean no-op that never opens the undo bracket, and
neither the sound nor the preset identity is touched.

**Why the root and not the fields.** `applySoundTree` resolves each parameter with
`getChildWithProperty ("id", …)`, which searches by PROPERTY and does not care what the root is
called, so a foreign document did two wrong things at once. Every parameter it did not name took the
"absent means default" branch written for a genuinely missing `PARAM` node — and every parameter it
*did* name was **adopted**. Measured against a non-default sound with a two-child
`<SomeOtherPluginPreset>`: `drive` and `width` took the foreign file's values (0.95 and 0.05 plain),
`algorithm`, `monoMakerFreq` and `chorusRate` were reset to their defaults, and `loadFile` returned
**true**. Making the per-parameter fallback keep the current value instead would have left the
foreign file *accepted and merely inert*, which is a weaker contract than the one this registry
states, so the test is on the root and it runs before any per-parameter fallback can see the
document.

This is the same rule the `AB` child already applies to a slot payload (ER-STATE-02: `readSlot`
accepts only `apvtsStateType` (the APVTS root type, captured once at construction) and refuses a foreign-typed tree precisely as it refuses an
unparsable one). **Unchanged by it:** a valid `<ANAMORPH>` root with genuinely missing `PARAM` nodes
keeps the documented per-parameter default behaviour above, and a malformed value inside a matched
node keeps its `SerializedNumber.h` fallback. State test 34 pins all three cases apart.

### ...and since 0.9.9 it must also be ONE well-formed document (ADR-0055)

The root test above answers *is this one of ours*. It never answered *is this ONE document, and is
it safe to hand to a parser at all* — and measured on `0e32e65` against the then-pinned JUCE 9.0.2 (JUCE's `xml/` sources are
byte-identical at 9.0.3, and the State suite that pins these cases passes there — ADR-0060), it
had to. At 9.0.4 `XmlDocument` remains unchanged, while `XmlElement` rewrites formatted
whitespace; the attribute-only state/preset trees and cross-framework session probe are audited
in ADR-0061 and `worklogs/JUCE904_UPGRADE_0.9.9.md`. A file containing **two complete presets loaded and applied the first**, because
`XmlDocument::parseDocumentElement` reads one element and never looks at the rest; so did a valid
preset followed by prose, by a stray element or by raw binary. Three further shapes never reached
this function at all: ~3 000 levels of nesting (a **21 KB** file) crashed the parser on a 1 MB
thread stack, a **220-byte** file whose `DOCTYPE` defines recursive entities hung the message thread
indefinitely, and `<!DOCTYPE x SYSTEM "…">` made the parser read an arbitrary file — absolute paths
and `../` traversal alike.

A preset file must therefore now satisfy, in this order:

| Stage | Rule | Why it is where it is |
|---|---|---|
| Bytes | **valid UTF-8**, or valid UTF-16 under a byte-order mark | the decode does not fail on invalid bytes -- it reads them as Windows-1252 instead (`juce_String.cpp:2017-2021`), so a file no XML parser would accept became one that parsed. The check is the decoder's own `isValidString`, so the fallback is unreachable by construction. Valid multi-byte UTF-8 and correctly paired surrogates are untouched |
| Bytes | **no embedded NUL** — no zero byte in UTF-8, no zero code unit or trailing half unit in UTF-16 | a `juce::String` ends at the first one, so every byte after it would be read by neither this scan nor the parser; measured on `f03aa06`, a 263-byte file holding a preset, a NUL and a second complete preset decoded to 131 bytes and loaded |
| Bytes | at most **256 KB** (`PresetManager::maxPresetBytes`), measured BEFORE the read and again on what the read produced | 172× the 1525 bytes a real preset takes; the parse reads the whole file into memory first, with no cap of its own — and the pre-read check alone was decided on a file a concurrent replacement could already have changed |
| Bytes | **no `DOCTYPE`** | closes the hang and the arbitrary file read together; the writer never emits one |
| Bytes | nesting at most **8** (`PresetManager::maxPresetDepth`) | 4× the two levels a real preset has, and far below the shallowest measured crash |
| Bytes | **exactly one top-level element**, then only whitespace, comments and processing instructions | the reported case; unanswerable after the parse, which has already discarded the tail |
| Bytes | an **XML declaration only at offset zero** -- first, once, nothing before it, target matched without regard to case | `<?xml …?>` is not an ordinary instruction: XML allows it in one place only. `<ANAMORPH/>` followed by a declaration used to pass, because the rule above guards only an opening tag. The writer emits the header first, so no file this plug-in has written is affected |
| Document | every child of the root is a `PARAM`; none is a text or CDATA node | a text node never reaches a `ValueTree` at all, so this is asked on the parsed element |
| Document | a `PARAM` is a leaf, carries exactly one `id`, exactly one `value` and at most one `raw` | a `ValueTree` collapses a duplicated attribute, so this too is asked on the element |
| Document | no two `PARAM` nodes claim the same `id` | the first used to win, silently |

**`raw` is accepted, and that was measured rather than assumed.** A preset saved after an undo, a
redo or an A/B apply carries it: those install a state-set tree that carries `raw` through
`replaceState`, and `saveUser`'s `apvts.copyState()` writes the live tree as it stands. The loader
still resolves a preset through `value` alone. The claim at `soundSignatureAfterRestoring` that a
preset file never carries `raw` was false and is corrected in place.

**The NUL rule is encoding-aware, not a blanket zero-byte ban**, and that distinction is load-bearing:
every second byte of a UTF-16 preset is zero, and such a file decodes and loads (State test 114 leg G
keeps four encodings accepted). The scan reads the bytes the way `String::createStringFromData`
is about to, which is the same decoder `loadFileAsString` used before the guard existed.

**Unchanged, and each pinned by State test 114 leg E:** a valid `<ANAMORPH>` root with genuinely
missing `PARAM` nodes still takes the per-parameter default; a malformed `value` still falls back
through `SerializedNumber.h`; an `id` this build does not know still loads; `<ANAMORPH/>` with no
children at all is still a valid preset meaning *every parameter's default*; the root's own
attributes are still free; and a declaration, a comment or a processing instruction before the root
is still accepted.

**Changed, and deliberately:** a **value-less** `<PARAM id="width"/>` used to be accepted and
resolved to the default. The paragraph above describes how such a node comes to exist — *a truncated
write or a hand edit* — which is a corrupt file, and a corrupt file is now refused rather than
interpreted. The silent collapse to the range MINIMUM that made this worth a test is still
unreachable, now because the document never reaches `applySoundTree`. **The session path is
untouched**: a host session carrying the same node still resolves it to the default (State test 18
leg C).

Source: src/PresetManager.cpp `presetTextIsAdmissible`, `presetDocumentIsWellFormed`,
`parseSoundFile` (the shared acceptance test), `load`, `loadAdopted`, `loadFile`, `step`.

## `ANAMORPH_INTERNAL` child (InternalState)

| Field | Type | Introduced | Migration Required | Required | Default |
|---|---|---|---|---|---|
| `int_oversample` | int (1..4) | 0.8.4 | Yes ‡ | No | 1 ("Off/1x") |
| `int_uiScale` | int (1..5) | 0.8.4 | Yes ‡ | No | 3 ("M") |
| `int_scopePersist` | double | 0.8.4 | Yes ‡ | No | 0.5 |
| `int_metersOn` | bool | 0.8.4 | Yes ‡ | No | false |
| `int_tooltipsOn` | bool | 0.8.4 | Yes ‡ | No | false |
| `int_uiAnimations` | bool | 0.8.4 | Yes ‡ | No | true |

**"Required: No" means the Default is APPLIED, not that the field is skipped** (2026-09-01,
ER-STATE-18). `InternalState::restoreState` writes all six fields on every restore: one the node
carries is taken from it, one it omits takes the Default column above. `tree` is a processor member
and a host restores into ONE live instance repeatedly, so skipping an absent field does not mean
"leave it alone" — it means "keep the PREVIOUS project's value", which is not a state the incoming
session ever described, and which the next save then writes out as if it were. Measured before the
loop wrote unconditionally (`--partial-settings-probe`): a modern session omitting a single Setting
inherited the previous project's value in **6 cases out of 6**, while the pre-0.8.4/0.2 path —
`migrateFromLegacyApvts`, which has always written all six — inherited in **0**. A session that
carries the field is unaffected. State test 29 pins all four cases (omitted, explicitly present,
legacy, malformed). Source: src/InternalState.h:201-255.

**‡** Sessions saved **before** 0.8.4 have no `ANAMORPH_INTERNAL` child; these values are
recovered from the legacy APVTS PARAM nodes by `migrateFromLegacyApvts` (choice indices are
**A value that is PRESENT but not valid is REPAIRED on restore, and the repaired value is what gets
persisted** (maintainer decision of 2026-09-02, "Policy B"; measured and implemented rounds 16-18,
ER-STATE-21). Every field above states a Default for its ABSENCE, settled in round 14. A
present-but-invalid value used to be adopted verbatim: measured across nineteen malformed inputs
(`AnamorphStateTests --modern-settings-probe`), all nineteen survived into the next save, eight left
an out-of-domain ComboBox id in the tree and three left a non-finite `int_scopePersist`, and opening
the editor repaired only four. The ingress is bounded — the four writers of these values (the
defaults table, `restoreState`, the clamped `migrateFromLegacyApvts`, and the Settings widgets) all
produce legal values, so a malformed modern value can only come from a hand-edited or corrupted
file — but the damage was durable, and one consequence of it was a real defect: `scopePersist` is
the only setting whose read applies no clamp, and a `nan` or any NEGATIVE stored value reached
`Vectorscope::windowFrames()`'s `(int)` conversion non-finite, which is undefined (the negative case
because `applyScopePersist` raises the value to a fractional power first). That was fixed at the
consumer in round 17 and `Vectorscope::setPersistence` keeps its finiteness guard as the backstop.

Under the approved policy the value is resolved deterministically to one inside its documented
domain, the live state takes it, and it is written back into the tree — so the next save carries the
repaired value and a reload reads it back unchanged. A valid present value is preserved exactly, and
an ABSENT field keeps taking its documented default, which is a separate rule and stays separate.

| field | valid present | finite out of domain | not usable as a number |
|---|---|---|---|
| `int_oversample` | preserved | clamp to the nearest id in 1..4 | default `1` |
| `int_uiScale` | preserved | clamp to the nearest id in 1..5 | default `3` |
| `int_scopePersist` | preserved | clamp into 0..1 | default `0.5` |
| `int_metersOn` | preserved | default `false` † | default `false` |
| `int_tooltipsOn` | preserved | default `false` † | default `false` |
| `int_uiAnimations` | preserved | default `true` † | default `true` |

"Usable as a number" is the repository's existing predicate (`SerializedNumber.h`), the same one the
legacy migration asks — one copy, shared, rather than the two that had drifted apart before. A
ComboBox id is clamped in DOUBLE before the integer conversion, so that conversion is defined for
every input reaching it (the discipline ER-STATE-17 established for the same `[conv.fpint]` reason),
and a fractional id resolves by truncation after the clamp, which is what the ComboBox already did
with it. **No schema change and no property renamed** — only the value a damaged file resolves to,
and the fact that the resolution is now durable instead of re-decided on every load. Measured across
39 cases: 29 invalid values repaired and persisted, 10 valid values preserved unchanged (State test
33; **83 of its checks fail against the pre-policy build** — re-measured at the 39-case size after
round 20 extended it; the figure at its original 30-case size was 62).

**†** A boolean's domain is `{0, 1}` and nothing else — corrected 2026-09-02, round 20, ER-STATE-22.
The first implementation of this policy resolved a boolean as `v != 0.0`, which is the C coercion,
not a domain: `-1`, `-2` and `7` are all outside the two spellings this plug-in's own writer emits
(`juce::var(bool)` reaches XML as "0" or "1"), yet each of them SWITCHED THE SETTING ON, and the
policy then persisted that as a genuine `true`. The asymmetry is what gives the rule away: `0` was
the only value in the whole real line that could not turn a setting on. A value outside `{0, 1}` is
damage exactly as an out-of-domain ComboBox id is, and the policy's own words — a present-but-
invalid value is repaired to a deterministic valid value — resolve it to the field's documented
default, which is also what an ABSENT field resolves to. Booleans are the one Kind with no
"nearest valid value" to clamp toward, so the default is the whole finite-out-of-domain rule for
them; the ComboBox and unit-range fields keep their clamps unchanged. Nine cases were added to
State test 33 for this (30 → 39); **12 of its checks fail against the `v != 0.0` build.**

0-based legacy → 1-based ComboBox). Evidence [Verified]: src/InternalState.h:262-316;
[Partially Verified] introduced-0.8.4: CHANGELOG.md [0.8.4].

## `AB` child

| Field | Type | Introduced | Migration Required | Required | Default |
|---|---|---|---|---|---|
| `active` | int (0/1) | ≥0.3 (Unverified exact) | No | No | 0 |
| `slotAParams` / `slotBParams` | String (XML of APVTS tree) | 0.6.4 (#6) [Partially Verified] | Yes ◊ | No | lazily initialised from current |
| `slotAName` / `slotBName` | String | 0.6.4 (#6) | No | No | "" |
| `slotABase` / `slotBBase` | String | 0.6.4 (#6) | No | No | "" |
| `slotASource` / `slotBSource` | String (`""` / `"factory"` / `"user"`) | 0.9.2 | No | No | `""` → identity `unknown` |
| `slotAFactoryId` / `slotBFactoryId` | String | 0.9.2 | No | No | `""` |
| `slotAUserFile` / `slotBUserFile` | String | 0.9.2 | No | No | `""` |

The per-slot trio is the same indicator identity as the root one, with the same encoding, defaults
and fallbacks, so switching A/B after a reload ticks each slot's own row.

**`readSlot` resets the whole slot first, then overlays what the node carries.** `abSlot[]` are
processor members and a host may restore into one live instance repeatedly, so absent must mean the
default rather than "whatever the previous session left" — and that has to hold for the slot as a
**whole**, not field by field, or the two halves of one slot come out of two different projects.
Concretely: an `AB` node that exists but whose slot params cannot be read (no `slotAParams` *and* no
pre-0.6.4 `slotA`, a payload that fails to parse, **or — since 2026-08-31, ER-STATE-02 — a payload
that parses to a tree of the wrong type**: `readSlot` accepts only `apvtsStateType`, because
a foreign-typed tree applied via `replaceState` silently re-typed the live APVTS and every later
save then wrote a params child a fresh instance's restore skipped) would otherwise keep the previous
restore's **sound** while its name, baseline and identity were reset around it.

**A rejected slot payload does not leave its metadata behind** (checked 2026-09-01, ER-STATE-16 —
REFUTED as a defect, recorded so the question is not reopened). `readSlot` reads the name, baseline
and identity outside the params branch, so a slot whose payload is refused briefly holds that
payload's metadata. It is unreachable: `StateSet::isValid()` is `params.isValid()`, so the slot is
invalid, and `abEnsureInit()` assigns `slot = currentStateSet()` — the WHOLE struct, metadata
included, not just the params. Every reader of `abSlot[]` (`abSwitchTo`, `abCopyToOther`,
`getStateInformation`) calls `abEnsureInit` first. Gating the three reads on `params.isValid()` was
implemented and measured to change no test outcome, and was reverted; State test 27 pins the
contract that the reseeded slot's sound and label describe the same state.

The params default is not an empty tree but **"lazily initialised from current"** (the table above),
and an **invalid** tree is how this processor already spells that: `StateSet::isValid()` is
`params.isValid()`, and `abEnsureInit()` re-seeds an invalid slot from `currentStateSet()` before
anything can read it. So a slot with no usable payload comes back seeded from the state that was
just restored — sound and metadata from one project.

**A blob that carries no `AB` node at all gets the same answer, applied to the slot set as a
whole** (2026-09-01, ER-STATE-12). `readSlot`'s rule above could only reach blobs that HAVE an `AB`
node, since it is called from inside that node's branch. Two restore paths carry no A/B data —
an `AnamorphRoot` with no `AB` child (every field in the table above is "Required: No", so the node
itself is optional) and a **0.2** bare-APVTS session, which predates the feature — and both left
`abSlot[]` and `active` holding the PREVIOUS restore's values on a reused instance, so the next A/B
switch recalled the previous project's sound underneath the restored one. The restore's decode
(`decodeRestore`, since D-2; `abResetToDefaults()` before it) now yields the documented defaults
(`active` → 0, both slots → invalid, i.e. "lazily initialised from current") on those two paths,
`adoptRestoreTail` assigns the slot set as a whole, and the existing `abEnsureInit()` re-seeds from
the state that was just restored. A blob that DOES carry an `AB` node is unaffected: its slots restore as before.
Source: src/PluginProcessor.cpp:3305-3329 (the `AB`-absent branch of `decodeRestore`), :1388-1410 (the
0.2 branch) and :1063-1108 (`adoptRestoreTail`, which assigns the slot set and resets the
Level-Match memory); State test 26.

**The per-slot Level-Match gain is part of the slot, and resets with it** (2026-09-02,
ER-STATE-20). The remembered Level-Match gain is the one piece of a slot that is **never serialized** —
a runtime record of what the loudness matcher had published when that slot was last left. It was the
processor's `abMatchGain[]`, restored on the way in by `abSwitchTo`'s closing
`engine.injectMatchGainDb (abMatchGain[slot])`; since 2026-09-25 it is the engine's per-slot record
(`AnamorphEngine::abMemory`: the value, whether it was measured, the state and sample rate it was
measured for, and — since 2026-09-26 — the post-change evidence of a record not measured), taken and restored on the audio thread through `requestAbSwitch`, and a restore
forgets it with `forgetAbMatchMemory()` (ADR-0007, Amendment of 2026-09-25, A/B provenance). Still not
serialized, and still no format change. The history below describes the processor member. Because it is
absent from the format, nothing on the restore path ever overwrote it, so it survived every restore
on a reused instance and handed the NEW project's matcher the OLD project's figure. Measured on the
real restore paths: the first switch injected the previous project's remembered value verbatim —
−1.040 dB for slot B, −2.438 dB for slot A, against the 0 dB a fresh instance injects. It is now
reset alongside the slot itself in **both** places a slot is reset: the decode's defaults (the two
paths that carry no `AB` node) and `readSlot` (per slot, so an `AB` node that exists but carries no
usable payload is covered too — that path never took the defaults, and with `active` = 1
it is the only one that exposes slot A, since the first switch overwrites the slot it leaves before
reading the one it enters). 0 dB is not a chosen sentinel but the member's initialiser, which is
what makes a reused instance behave exactly like a fresh one. **Not a format change**, and nothing a
valid session carries is affected: there is no remembered match in any file, so a valid slot's own
sound, name, baseline and identity restore exactly as before and the matcher re-measures as it
always has. The *audible* consequence of the stale injection was measured separately in round 9 and
found inert (`--legacy-match-probe`: `setParameters` re-targets the smoother from the live
measurement every block); what was wrong, and is fixed here, is the state. Source:
src/PluginProcessor.cpp (`adoptRestoreTail`, which resets it for the whole set on every restore since D-2 — since 2026-09-25 by `engine.forgetAbMatchMemory()`, after which a slot restores 0 dB, not current; `readSlot`); State test 31.

**Both slots get that same answer.** Slot B used to be seeded from a *copy of slot A* instead. On the
path that runs every time — construction, where both slots are invalid — the two are
indistinguishable, since slot A has just been seeded from the same live state. They diverged only
when slot A was valid and slot B was not, i.e. an `AB` node whose `slotBParams` alone was missing or
unparsable: slot B came back as a **duplicate of slot A** rather than as the state just restored, and
a later save wrote that duplicate out. Source: src/PluginProcessor.cpp:3209-3299
(`readSlot`), :904-932 (`abEnsureInit`); src/PluginProcessor.h:696-709 (`StateSet::isValid`).

An absent or empty `slotABase` / `slotBBase` means **"no baseline was recorded"**, which is *not* the
same as "modified". Only a pre-0.6.4 slot produces it in this plug-in's own output — every in-memory
producer fills it — and it is resolved at **decode**, from the slot's own bytes, the same way the
ROOT `presetBaseline` is resolved (ADR-0036 §22): `readSlot` sets the baseline of a valid slot to
`PresetManager::soundSignatureAfterRestoring` over its parsed params, the signature of the sound
those bytes install (ADR-0037). A literal `""` would compare unequal to every possible `soundSig()`,
so such a slot would read as permanently edited and the top bar would render a bare ` *` — a
modified-marker against a preset the slot does not have (its name is empty by the same rule). Until
ADR-0037 the slot side kept a live-read fallback in `PresetManager::setMeta` (the state being applied
became its own clean baseline, read from the live parameters on the first switch-in); that fallback
is gone, `setMeta` stores what it is given, and a re-saved legacy session therefore writes the
derived baseline — it re-saved as `""` before. An **invalid** slot keeps an empty baseline only
until `abEnsureInit()` re-seeds it whole from `currentStateSet()`.
Source: src/PresetManager.h:164-171 (`setMeta`);
src/PluginProcessor.cpp:2961 (`baselineOfRestore`, the root-side rule); :3209-3299 (`readSlot`, the
derivation at its end).

**◊** Pre-0.6.4 sessions stored params-only under `slotA`/`slotB`; `readSlot` migrates them.
Evidence [Verified]: src/PluginProcessor.cpp:3262-3263 (the legacy-key fallback inside `readSlot`, :1555-1639);
the per-slot identity is written at :831 / :835 and read at :918.

## Legacy root formats (read-only compatibility)

| Format | Detection | Handling |
|---|---|---|
| 0.2 bare APVTS tree | `xml->hasTagName(apvtsStateType)` | repair on a private copy → `apvts.replaceState` → `reassertParameters` (`applySoundTree`) |

Source: src/PluginProcessor.cpp:3331-3353 (`decodeRestore`'s bare-APVTS branch).

## The HOST-STATE parser boundary (0.9.9, ADR-0056)

### Host state is not trusted because of where it enters

The rules above — the root type, and ADR-0055's document boundary — govern the **preset file**. Until
round 51 the host chunk was admitted by neither, on the reasoning that its bytes come from the host
rather than from a file the user opens. **That reasoning is false, and the correction is a statement
of fact about the call paths rather than a change of posture:**

* In the pinned VST3 SDK, `PresetFile::restoreComponentState` reads the `Comp` chunk and calls
  `component->setState (readOnlyBStream)`
  (`…/format_types/VST3_SDK/public.sdk/source/vst/vstpresetfile.cpp:470-475`), and JUCE's
  `JuceVST3Component::setState` forwards it to `pluginInstance->setStateInformation`
  (`juce_audio_plugin_client_VST3.cpp:2821`). **A `.vstpreset` the user picks in the host's preset
  browser, or drags onto the plug-in, reaches this parser** — the same door a project open uses. The
  AU (`ClassInfo`) and Standalone paths reach it the same way.
* A project file is itself an exchanged document: it travels between machines and collaborators, is
  stored and synced, and can be truncated by a crash mid-save.

What is **not** claimed: that the host is hostile, or that any field measurement has produced such a
chunk. The classification is about the *reachable byte paths*, which is what a boundary can be
justified on.

### Two independently parsed documents, bounded separately

A host chunk carries **two** documents that reach `juce::parseXML`, and they nest independently:

1. the **session document**, decoded by `AudioProcessor::getXmlFromBinary` — which validates exactly
   two things (`juce_AudioProcessor.cpp:968-980`): a chunk longer than 8 bytes, and first four bytes
   `magicXmlNumber` (`0x21324356`, ASCII `VC2!`);
2. each **A/B slot payload**, which is not framed at all: `adoptIfAnamorph` parses the attribute
   value as its own document.

Measured on `de89b1a` through the real entry point, both reached SIGSEGV between 2 500 and 3 000
levels of nesting on a 1 MB stack and between 20 000 and 30 000 on 8 MB; both SIGSEGV'd on a
~230-byte recursive-entity `DOCTYPE` and did not return from a ~150-byte one; and peak RSS tracked
input size linearly with no cap, to 521 MB and 650 MB. **The payload amplifies depth rather than
inheriting it** — 3 000 levels inside one attribute value of a session nested three deep — so a cap
on the outer document alone would have refused none of it.

Since 0.9.9 each document must therefore satisfy, before the parser sees it:

| Stage | Rule | Why |
|---|---|---|
| Size | at most **256 KB** (`anamorph::xmlBoundary::maxDocumentBytes`) | the decode copies the chunk into a `juce::String` before the parser sees a byte, with no cap of its own. ~25x the largest session ever measured |
| Text | nesting at most **8** (`maxDocumentDepth`) | `readNextElement`/`readChildElements` are mutually recursive with no bound. 2.7x the depth any session has ever had |
| Text | **no `DOCTYPE`** — no `<!` that is not `<!--` or `<![CDATA[` | the entity expansion that hangs and crashes. No session this product has written carries one: `XmlElement::TextFormat::dtd` defaults empty (`juce_XmlElement.h:207`) and neither `copyXmlToBinary` nor `ValueTree::toXmlString` sets it |

**Applied to each document separately.** Containment holds for valid UTF-8, where unescaping
shrinks and outer DOCTYPE expansion is refused. It is not unconditional: the pinned native UTF-8
String can retain invalid bytes while `getNumBytesAsUTF8()` counts U+FFFD's three bytes per invalid
byte. State test 144 reaches the inner size refusal from an under-cap outer chunk. Keep both caps.

**A refusal is the outcome each path already had.** A refused chunk is `decodeRestore` returning
`false` — *"a chunk of neither recognised shape is not a restore at all"*, above — so not one
parameter, not the Settings and not the A/B slots is touched. A refused payload leaves the slot
invalid and `abEnsureInit()` re-seeds it from `currentStateSet()`, which is what an unparsable or
foreign-typed payload already got (ER-STATE-02). No new state, no new user-facing report.

### What host state still accepts, and that is deliberate

ADR-0056's ruling named three limits. These shapes are ones a `.anamorph` file now refuses and a host
chunk still accepts, measured in ADR-0056 and covered by State tests 116 leg E and 144 so that narrowing them later has to
be a decision: **two complete documents in one chunk** (the first wins), **a document followed by
prose, a stray element or raw binary**, **a document followed by one NUL and a second complete
document** (String/XML walks see only the prefix before NUL, even when the sized UTF-8 String
retains the allocated tail), **invalid UTF-8 in a small attribute value**, and **a chunk truncated
to half its length** when its prefix remains parseable (missing fields take the existing defaults).
A positive declared length larger than the chunk is clamped to the available bytes, and a complete
document still applies; bytes beyond a shorter declared length are invisible. Refused as before:
mismatched tags, nonpositive declared lengths, UTF-16 text under the UTF-8 frame, and a foreign-typed
slot root. A partial closing tag can parse where an entirely absent closing tag or open quote does
not. Refusing an inner payload invalidates only that slot; refusing the outer document applies
nothing. The owner decision package in `worklogs/STATE_HOST_HARDENING_0.9.10.md` preserves these
semantics pending explicit approval; changing two document-rule arguments would not validate the
original bytes, embedded NUL or framing.

**Not reachable on either path, and structurally so:** the `SYSTEM`-`DOCTYPE` arbitrary file read.
`XmlDocument::getFileContents` opens nothing unless an `InputSource` is set
(`juce_XmlDocument.cpp:182-193`), and both paths reach the parser through `parseXML (const String&)`,
whose `XmlDocument (const String&)` constructor leaves it null (`:38`). Only the `File` overload —
what the preset path used to call — installs a `FileInputSource`. State test 116 leg G measures this
as a filesystem differential with a positive control rather than asserting the absence of a canary.

Changing any of this is a semantic change to this registry and therefore an Architecture Review Gate
item: [ADR-0056](design-decisions/ADR-0056-the-session-and-a-b-parser-boundary.md), **Accepted**.

## Notes

- Exact "Introduced" versions are **Unverified** where marked: no git tags exist. The 0.8.4
  introduction of `ANAMORPH_INTERNAL` is Partially Verified from README + the migration code.
- No serialization field has been **removed**. The only structural change (0.8.4) *added* a
  child and *moved* fields out of APVTS, with a read-migration — the model future changes must
  follow.
