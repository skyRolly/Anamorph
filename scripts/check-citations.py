#!/usr/bin/env python3
# ============================================================================
#  check-citations.py — keep `file:line` evidence citations pointing at the code
#  they were written about.
#
#  PROVENANCE: adopted from the sibling product Anabasis
#  (`scripts/check-citations.py`). The mechanism is unchanged; `TRACKED` is
#  re-derived against this repository's source layout and `DELIBERATE_REAIMS`
#  starts empty, because every entry in such a list names one document and one
#  line number in the tree it was written for.
#
#  WHY THIS EXISTS. The documents of record cite their evidence as
#  `src/PluginProcessor.cpp:695-752` — 184 such anchors across `docs/` when this
#  gate landed. A line anchor is exact and therefore fragile: any edit ABOVE it
#  silently re-aims it at unrelated code, and the document keeps reading as
#  though it were still correct. `DOCUMENTATION_LIFECYCLE_POLICY.md` already
#  requires anchors to be re-anchored in the SAME change set that moves them;
#  this makes that rule checkable instead of remembered. In the sibling, the rule
#  did not survive being remembered — 42 of 71 anchors were stale before anyone
#  noticed — and nothing about this repository makes it likelier to.
#
#  It is worth being precise about what this can and cannot do:
#
#    * It CAN tell you that a citation no longer points at the same TEXT it
#      pointed at in a base revision, and move it back onto that text. That
#      catches the whole class of "an edit above shifted it".
#    * It CANNOT tell you a citation was aimed at the wrong code to begin with.
#      Preserving content identity faithfully preserves a pre-existing mistake —
#      and it does so INVISIBLY, in a DRIFTED line that reads like a repair. The
#      anchors in this tree are therefore ADOPTED, not audited: a clean run does
#      not mean every citation is correct, it means none of them MOVED. Spelling
#      the SYMBOL beside the line number is what makes the other half checkable
#      by a reader, and is the convention to write new citations in.
#
#  WHAT IT WILL NOT TOUCH, and why that list is the important part. This tool
#  rewrites line numbers, so every citation it misclassifies as ours is a
#  citation it CORRUPTS — it replaces a correct anchor with a wrong one and
#  reports success. It has done exactly that once already (see `classify()`), so
#  the ownership test is now deliberately narrow: a citation is ours only when
#  it names its path from THIS repository's root, with no revision or checkout
#  qualifier in front of it, and that path is one of `TRACKED` verbatim.
#  Everything else — a bare file name, a sibling-product path, a `<rev>:`-pinned
#  anchor — is left alone. Under-checking costs coverage; misclassifying costs
#  the truth of the document, which is the thing being protected.
#
#  PROSE EXAMPLES MUST NOT USE A TRACKED PATH. This tool cannot tell an
#  illustration of a citation from a citation — `DOCUMENTATION_COVERAGE.md`'s
#  own worked example of a substitution bug was silently re-anchored, changing
#  the numbers the sentence depended on. Write examples against a path outside
#  `TRACKED` (`some/file.cpp:107`) and they are left alone.
#
#  Usage:  --check (the default) reports drift · --fix re-anchors it.
#  Exit codes follow the sibling scripts: 0 clean · 1 drift found (--check only)
#  · 2 the run could not reach a trustworthy answer (nothing to check against,
#  or --fix left anchors that need a human).
# ============================================================================

import argparse
import ast
import errno
import hashlib
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

# The sources whose line anchors are worth tracking, spelled EXACTLY as a
# citation must spell them to be checked. A file absent here is not checked; a
# path that differs from the spelling here — including the SIBLING product's
# `src/gui/PluginEditor.cpp` against our `src/PluginEditor.cpp`, which is the
# same trap in the other direction — is not ours.
#
# This is EVERY root-spelled source path the documents currently cite with a line
# anchor, and each one was confirmed to exist in the tree when the list was
# written. The sibling ships a deliberately shorter list because most of its
# citations land on a handful of files; here they are spread across the DSP
# stages, so a partial list would leave most of the surface unguarded — which for
# this gate means "silently unchecked", the one outcome worse than a red build.
#
# A file added to `src/` is NOT tracked until it is added here. That is the
# correct default (under-checking costs coverage; misclassifying costs the truth
# of the document) but it does mean the list needs a line when a new source file
# starts being cited.
#
# THE GOVERNED SCRIPTS ARE IN SCOPE, and were the gate's largest hole while they
# were not. Anchors into `run-pluginval.sh`, `run-tests.sh`, `setup-linux.sh` and
# `build.sh` drift exactly like the ones into `src/` -- more, in fact, because a
# script gets rewritten wholesale more often than a DSP stage does. They were held
# out of the first round only because that round was itself rewriting them, which
# would have reported every one of their anchors as drift.
#
# ONLY FIRST-PARTY, VERSIONED SCRIPTS. What makes a path safe to list is that this
# repository authors it and `git` tracks it: a generated or fetched file could
# otherwise become a rewrite target, and this tool rewrites. `_deps/`, `build*/`
# and the fetched JUCE tree are none of this list's business, and a bare
# `run-pluginval.sh:154` still does not classify as ours -- the path must carry
# its directory, which is what tells a citation in this repository apart from the
# same file name in another checkout.
#
# THE BUILD DEFINITION AND THE CI WORKFLOW ARE IN SCOPE, for the same reason the
# scripts are and after the same lesson, learned the same way. `CMakeLists.txt`
# carries 90 anchors across the documents and `.github/workflows/build.yml` six;
# both are first-party, both are `git`-tracked, and both are cited as
# `Evidence [Verified]` by the policies. They were outside the gate until a CI
# round inserted 22 lines into one and several hundred into the other, at which
# point `docs/procedures/BUILD.md` pointed `ANAMORPH_BUILD_TESTS` at
# `JUCE_REPORT_APP_USAGE=0`, `RELEASE_POLICY.md` pointed the build-number
# evidence at a comment block and three unrelated workflow lines, and
# `KNOWN_ISSUES.md` pointed the ad-hoc-codesign evidence at a job header -- and
# this gate reported the tree clean through all of it, because it was never
# looking. That is the drift class this file exists to close, arriving in the
# two files that change most.
#
# Adding them is what makes `--fix` able to touch them, so the guard rails
# matter more here, not less: `build/_deps/juce-src/CMakeLists.txt` is a FETCHED
# file with the same basename and must never become a rewrite target, and the
# sibling product has a root `CMakeLists.txt` too. Both are declined -- the
# first because its path is not `TRACKED` verbatim, the second because a
# citation qualified by a checkout or a revision is declined outright -- and
# both are asserted in the self-test rather than left to be reasoned about.
#
# STILL OUTSIDE, and named so the gap is a decision rather than an oversight:
# `packaging/macos/INSTALL.txt` (4 anchors), `NOTICE` (3) and
# `packaging/linux/INSTALL.txt` (1). They are first-party and versioned, so
# nothing disqualifies them; they are simply not what this round measured, and a
# path is not added here until someone has confirmed its anchors are worth
# rewriting.
#
# ONE CAVEAT FOR WHOEVER ADDS THE NEXT ROOT-LEVEL PATH, because `NOTICE` above is
# exactly that shape. A path with directories has a bare escape spelling: prose
# that must NOT be rewritten can write `build.yml:288` and the parser declines
# it, which is how this document's own history sentences stay safe. A root-level
# path has no such escape -- its tracked spelling IS its bare one -- so listing
# `NOTICE` here makes `NOTICE:12` claimable from ANY prose that mentions it with
# a line number, including a sentence whose whole point is the old number. The
# remedy is the one `DOCUMENTATION_COVERAGE.md`'s history table uses: separate
# the path from the anchor (`` `NOTICE` `:12` ``) so no citation is matched.
# Weigh that against the coverage before adding one. The documents citing `.md` files by line are deliberately not
# candidates: `TRACKED` names sources, and a document is edited by prose rules
# rather than by code movement.
TRACKED = (
    "src/InternalState.h",
    "src/PluginEditor.cpp",
    "src/PluginEditor.h",
    "src/PluginParameters.cpp",
    "src/PluginParameters.h",
    "src/PluginProcessor.cpp",
    "src/PluginProcessor.h",
    "src/PresetManager.cpp",
    "src/PresetManager.h",
    "src/dsp/AnamorphEngine.cpp",
    "src/dsp/AnamorphEngine.h",
    "src/dsp/ChorusEngine.cpp",
    "src/dsp/Correlation.h",
    "src/dsp/EngineParameters.h",
    "src/dsp/HaasProcessor.cpp",
    "src/dsp/LevelMeters.h",
    "src/dsp/LoudnessMatch.cpp",
    "src/dsp/lr4_production/LR4Xover.h",
    "src/dsp/lr4_production/MonoMaker.h",
    "src/dsp/lr4_production/MultibandWidth.cpp",
    "src/dsp/lr4_production/MultibandWidth.h",
    "src/dsp/lr4_production/SoloMonitor.cpp",
    "src/dsp/lr4_production/SoloMonitor.h",
    "src/dsp/MonoMaker.h",
    "src/dsp/MultibandWidth.cpp",
    "src/dsp/MultibandWidth.h",
    "src/dsp/ScopeBuffer.h",
    "src/dsp/SoloMonitor.cpp",
    "src/dsp/SoloMonitor.h",
    "src/dsp/VelvetNoise.cpp",
    "src/gui/LookAndFeel.cpp",
    "src/gui/SpectrumImager.cpp",
    "src/gui/Vectorscope.h",
    "tests/state_tests.cpp",
    "tests/dsp_tests.cpp",
    "scripts/build.sh",
    "scripts/run-pluginval.sh",
    "scripts/run-tests.sh",
    "scripts/setup-linux.sh",
    "CMakeLists.txt",
    ".github/workflows/build.yml",
)

# A citation is `<path>:<line>`, `<path>:<start>-<end>`, or a COMPOUND list that
# names the path once and then several anchors: `<path>:708-709, 851, 1208`. The
# trailing group is what an early version of this file missed — it re-anchored
# the first anchor and left the bare numbers behind it untouched, which produced
# `:1040, 1039, 1053` in this repository: out of order and internally
# contradictory, from a tool whose whole job is keeping anchors true.
#
# Two parts of this pattern exist ONLY to stop the tool rewriting somebody
# else's line numbers, and both are load-bearing:
#
#   * The leading lookbehind refuses to start a match in the middle of a token.
#     Without it, `<checkout>:src/PluginProcessor.cpp:485-491` simply matched
#     from `src/…` — the qualifier never reached the ownership test — and the
#     anchor was rewritten by THIS tree's code movement onto lines of another
#     product that contain something else entirely. Rejecting the match is not
#     enough on its own either: the scan would just retry one character later
#     and match `rc/PluginProcessor.cpp`. The lookbehind blocks every one of
#     those restarts, because each is preceded by a path or word character.
#   * `<prefix>` therefore CAPTURES the qualifier — a checkout name, or a pinned
#     revision such as `7686204:` — so `classify()` can see it and decline.
#
# THE DIRECTORY SEPARATOR IS NO LONGER REQUIRED BY THE PATTERN, and the reason
# it once was is worth keeping straight, because the protection it provided has
# not been given up — it has moved one step later.
#
# The original rule read "a path must contain a separator", and its stated
# purpose was to decline a bare `PluginProcessor.cpp:7`: the architecture
# documents use a bare name as shorthand for "the file I have been quoting",
# which inside a paragraph about another product means that product's file.
# That reasoning is sound and still holds. But the rule was a PROXY for the real
# test, and the proxy had a hole exactly where this repository's build lives:
# `CMakeLists.txt` sits at the root, so its root-spelled path IS its bare name
# and no separator exists to require. The pattern could therefore never match
# it, and adding it to `TRACKED` would have been inert — a listed file that is
# silently never checked, which is the one outcome this gate must not produce.
# That is not hypothetical: 90 anchors into `CMakeLists.txt` across the
# documents went unchecked the whole time, and a round that moved 22 lines of it
# left three documents pointing at unrelated code with the gate reporting clean.
#
# So the pattern now admits a bare name and `classify()` declines it, which is
# where ownership was always decided anyway: `TRACKED` spells every path from
# the repository root, so a bare `PluginProcessor.cpp` still fails to match
# `src/PluginProcessor.cpp` and is still left alone — as is a bare
# `run-pluginval.sh` and a bare `build.yml`, each asserted in the self-test.
# The only names this newly claims are root-level files that `TRACKED` lists
# verbatim. Under-checking still costs coverage and misclassifying still costs
# the truth of the document; this moves one specific file out of the first
# column without moving anything into the second.
CITATION = re.compile(
    r"(?<![\w./\\:-])"
    r"(?:(?P<prefix>[\w.@-]+):)?"
    r"(?P<path>[\w.-]+(?:[/\\][\w.-]+)*):"
    r"(?P<anchors>\d+(?:-\d+)?(?:\s*,\s*\d+(?:-\d+)?)*)")
ANCHOR = re.compile(r"(\d+)(?:-(\d+))?")

# THE GLOSS: the half of a citation a READER checks, made checkable by the tool.
#
# This file's header already prescribes the convention -- "Spelling the SYMBOL
# beside the line number is what makes the other half checkable by a reader, and
# is the convention to write new citations in". Every citation in the documents
# below already follows it. Nothing was reading it.
#
# The cost of not reading it was measured rather than argued: nine fully
# qualified anchors in this repository point at unrelated code RIGHT NOW, and all
# nine are green, because the drift test compares an anchor against a BASE and an
# anchor that was already wrong at the base stays wrong and stays green. That
# limit is stated at the top of this file. This closes it for the anchors that
# say, in the document, what they are supposed to be pointing at.
#
# A MATCH, NOT A PARSE, deliberately -- the constraint this file is written under
# is that it must not become a parser. Exactly two shapes are claimed, both
# unambiguous: one backticked identifier, or one double-quoted source string,
# alone inside the parentheses immediately after the anchor. Everything else is
# declined, which is most of what the documents actually write: `(24 Hz timer)`,
# `(VBlank)`, `(gate + rationale comment)` and `(mono->stereo upmix)` are prose
# ABOUT the reference, not a claim about the text at it, and a tool that treated
# them as one would be inventing an assertion the author did not make.
GLOSS = re.compile(r"""\A[`]?\s*\((?:`([^`]+)`|"([^"]+)")\)""")

# Citations this repository RE-AIMED on purpose: the anchor was pointing at the
# wrong code and was moved onto the right code, which is indistinguishable from
# drift by the base-text test and would otherwise fail the gate forever.
# Declaring one here is a reviewable act — it appears in the diff, beside the
# document it exempts, and it is the only way to make this tool accept a
# re-aim. An entry whose citation no longer differs from the base has done its
# job (the base has caught up) and is reported as removable on the next run.
#
# A DICT, and `{}` is its correct empty state. This paragraph used to say the
# opposite -- that the structure was spelled `set([...])` rather than `{...}` on
# purpose, because emptying a brace literal would leave a dict and the set
# difference below would then raise `TypeError`. That was true when it was
# written (2026-08-15) and stopped being true on 2026-08-18, when each entry
# gained the expectation described just below: the same change turned `set([`
# into `{` and routed both set operations through `.keys()` --
# `used_reaims & DELIBERATE_REAIMS.keys()` and
# `DELIBERATE_REAIMS.keys() - used_reaims`. `dict_keys` supports set algebra, so
# both work empty and non-empty alike; only a RAW `dict - set` raises, and that
# form appears nowhere in this file. What the paragraph was protecting still
# holds -- this list going empty is the expected end state of every entry in it,
# so it must be the boring case -- it is simply no longer the spelling that
# protects it.
# EACH ENTRY IS `(document, BASE anchor, CURRENT anchor) -> what a reader should
# FIND there`. The key is the TRANSITION, not the anchor, and that is the whole
# lifecycle: a declaration authorises one deliberate movement, from one spelling
# to one other spelling, and stops matching the moment either end differs.
#
# IT WAS KEYED ON A SINGLE SPELLING UNTIL 2026-08-30, matched against EITHER side
# of the change, and that made every entry a permanent exemption for its anchor
# rather than for its transition. Demonstrated on this repository's own table
# before the change: `docs/REPOSITORY_MAP.md` declared `CMakeLists.txt:114-384`
# for a transition that had long since merged, and
# `is_declared_reaim(doc, "CMakeLists.txt:114-384", "CMakeLists.txt:120-390")`
# still returned True -- a later, undeclared movement of that anchor, silenced.
# The `verify_reaim_targets` aim-check did NOT catch it either, because the
# declared span is 270 lines wide and still contained its token. Silent
# suppression of real drift, by a declaration written for something else.
#
# The `base == current` guard that used to be the only lifecycle rule stays, but
# it is now a belt-and-braces refusal rather than the mechanism: a key naming the
# same spelling twice is a declaration that nothing moved, which is not a re-aim.
#
# The VALUE is not documentation: `verify_reaim_targets()` resolves the CURRENT
# anchor against the current file on every run and fails when the substring is
# absent. It resolves the current one because that is the spelling the document
# now carries; the base spelling names a revision, not this tree, and asking this
# tree to contain it would fail every well-formed declaration.
#
# The value exists because a declaration here is the one construct in this file
# that turns a check OFF. Until 2026-08-18 nothing checked the aim at all -- the
# run printed "verify the aim by hand" and section 9 of the self-test asserted
# only that the declared STRING appeared somewhere in its document, which is a
# fact about the document rather than about the code it points at. Four anchors
# declared in one round were computed before the workflow file settled; every one
# of them pointed at unrelated lines, and every one was green, because the
# declaration is precisely what stopped the comparison that would have caught it.
# Two more were found within a minute of this check existing.
#
# Choose a substring a READER would recognise as the thing the sentence is
# about -- `codesign --force --deep --sign -`, `macos-intel:`,
# `ANAMORPH_BUILD_NUMBER` -- not a line's incidental characters. It survives
# reformatting, which is the whole reason it is a substring and not a range.
# `""` means "no stable token to name"; the run reports those as unverified
# rather than accepting them silently, so they stay countable.
DELIBERATE_REAIMS = {
    ("docs/architecture/API_REFERENCE.md", "src/PresetManager.h:33-104", "src/PresetManager.h:34-98"): "struct SelectionFields",
    ("docs/architecture/SERIALIZATION_REGISTRY.md", "src/PresetManager.h:57-79", "src/PresetManager.h:58-79"): "file.getFullPathName() == o.file.getFullPathName()",
    # Keep the full path when the parent differs, including by case.
    ("PRIVACY.md", "src/PresetManager.cpp:1378-1398", "src/PresetManager.cpp:1365-1385"): "getParentDirectory().getFullPathName() == presetDirectory().getFullPathName()",
    ("PRIVACY.md", "src/PresetManager.cpp:1347-1367", "src/PresetManager.cpp:1365-1385"): "getParentDirectory().getFullPathName() == presetDirectory().getFullPathName()",
    ("docs/architecture/STATE_SERIALIZATION.md", "src/PresetManager.cpp:1371-1424", "src/PresetManager.cpp:1358-1411"): "getParentDirectory().getFullPathName() == presetDirectory().getFullPathName()",
    ("docs/architecture/STATE_SERIALIZATION.md", "src/PresetManager.cpp:1340-1393", "src/PresetManager.cpp:1358-1411"): "getParentDirectory().getFullPathName() == presetDirectory().getFullPathName()",
    ("docs/architecture/SERIALIZATION_REGISTRY.md", "src/PresetManager.cpp:1371-1424", "src/PresetManager.cpp:1358-1411"): "getParentDirectory().getFullPathName() == presetDirectory().getFullPathName()",
    ("docs/architecture/SERIALIZATION_REGISTRY.md", "src/PresetManager.cpp:1340-1393", "src/PresetManager.cpp:1358-1411"): "getParentDirectory().getFullPathName() == presetDirectory().getFullPathName()",
    # The menu compares exact rows. The hook separates adoption from a verified save.
    ("PRIVACY.md", "src/PresetManager.cpp:1244-1308", "src/PresetManager.cpp:1251-1315"): "stage.commit",
    ("docs/architecture/API_REFERENCE.md", "src/PresetManager.h:34-105", "src/PresetManager.h:34-98"): "struct SelectionFields",
    ("docs/architecture/SERIALIZATION_REGISTRY.md", "src/PresetManager.h:58-80", "src/PresetManager.h:58-79"): "file.getFullPathName() == o.file.getFullPathName()",
    ("docs/architecture/SERIALIZATION_REGISTRY.md", "src/PresetManager.h:164-172", "src/PresetManager.h:164-171"): "MetaChange::adopted",
    ("docs/architecture/design-decisions/ADR-0024-preset-identity.md", "src/PluginProcessor.cpp:110-160", "src/PluginProcessor.cpp:110-154"): "presets.onMetaChanged",
    # The successful write, metadata adoption and save hook have different roles.
    ("PRIVACY.md", "src/PresetManager.cpp:1244-1334", "src/PresetManager.cpp:1251-1315"): "stage.commit",
    ("docs/architecture/SERIALIZATION_REGISTRY.md", "src/PresetManager.h:144-170", "src/PresetManager.h:164-171"): "void setMeta",
    ("docs/architecture/SERIALIZATION_REGISTRY.md", "src/PresetManager.h:145-171", "src/PresetManager.h:164-171"): "void setMeta",
    ("docs/architecture/design-decisions/ADR-0024-preset-identity.md", "src/PluginProcessor.cpp:94-154", "src/PluginProcessor.cpp:110-154"): "presets.onMetaChanged",
    ("PRIVACY.md", "src/PresetManager.cpp:1275-1365", "src/PresetManager.cpp:1251-1315"): "stage.commit",
    ("docs/KNOWN_ISSUES.md", "src/PluginEditor.cpp:2557-2565", "src/PluginEditor.cpp:2806-2814"): "attemptsLeft - 1",
    ("docs/KNOWN_ISSUES.md", "src/PluginEditor.cpp:459-467", "src/PluginEditor.cpp:2711-2724"): "focusSaveNameField (4)",
    ("docs/KNOWN_ISSUES.md", "src/PluginEditor.cpp:400-410", "src/PluginEditor.cpp:572-586"): "saveNameEditor.onReturnKey",
    ("docs/KNOWN_ISSUES.md", "src/PluginEditor.cpp:2487-2515", "src/PluginEditor.cpp:2728-2758"): "showSavePreset (bool",
    # The coverage record links the original span and cites the live definition separately.
    ("docs/DOCUMENTATION_COVERAGE.md", "CMakeLists.txt:115-385", "CMakeLists.txt:126"): "add_library(AnamorphHardening INTERFACE)",
    ("docs/DOCUMENTATION_COVERAGE.md", "CMakeLists.txt:126-396", "CMakeLists.txt:126"): "add_library(AnamorphHardening INTERFACE)",
    # Forward reconciliation preserves the re-aim from each integrated predecessor.
    ('docs/DOCUMENTATION_COVERAGE.md', 'CMakeLists.txt:556-559', 'CMakeLists.txt:567-570'): 'target_link_libraries(AnamorphTests',
    ('docs/DOCUMENTATION_COVERAGE.md', 'CMakeLists.txt:631-651', 'CMakeLists.txt:649-669'): 'juce_add_console_app(AnamorphBench',
    ('docs/REPOSITORY_MAP.md', 'CMakeLists.txt:407-418', 'CMakeLists.txt:407-419'): 'add_library(AnamorphDSP INTERFACE)',
    ('docs/architecture/ARCHITECTURE.md', 'CMakeLists.txt:396-408', 'CMakeLists.txt:407-419'): 'add_library(AnamorphDSP INTERFACE)',
    ('docs/architecture/ARCHITECTURE.md', 'CMakeLists.txt:407-418', 'CMakeLists.txt:407-419'): 'add_library(AnamorphDSP INTERFACE)',
    ('docs/architecture/design-decisions/ADR-0001-format-agnostic-dsp-core.md', 'CMakeLists.txt:396-408', 'CMakeLists.txt:407-419'): 'add_library(AnamorphDSP INTERFACE)',
    ('docs/architecture/design-decisions/ADR-0001-format-agnostic-dsp-core.md', 'CMakeLists.txt:407-418', 'CMakeLists.txt:407-419'): 'add_library(AnamorphDSP INTERFACE)',
    ('docs/procedures/TROUBLESHOOTING.md', 'CMakeLists.txt:396-408', 'CMakeLists.txt:407-419'): 'add_library(AnamorphDSP INTERFACE)',
    ('docs/procedures/TROUBLESHOOTING.md', 'CMakeLists.txt:407-418', 'CMakeLists.txt:407-419'): 'add_library(AnamorphDSP INTERFACE)',
    # Semantic audit targets for the transition predicate and parameter stages.
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:991-1000", 'src/dsp/AnamorphEngine.cpp:1367-1369'): "multiband.setBandCount",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/AnamorphEngine.cpp:393-420", "src/dsp/AnamorphEngine.cpp:452-514"): "discreteDiffers",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/AnamorphEngine.cpp:394-421", "src/dsp/AnamorphEngine.cpp:452-514"): "discreteDiffers",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/AnamorphEngine.cpp:396-423, 1691-1917", 'src/dsp/AnamorphEngine.cpp:452-515, 1673-1844'): "discreteDiffers",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/AnamorphEngine.cpp:393-420, 1684-1910", 'src/dsp/AnamorphEngine.cpp:452-515, 1673-1844'): "discreteDiffers",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:955-1063", 'src/dsp/AnamorphEngine.cpp:1331-1379'): "widthSmooth",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:994-1003", 'src/dsp/AnamorphEngine.cpp:1367-1369'): "multiband.setBandCount",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/AnamorphEngine.cpp:396-423", "src/dsp/AnamorphEngine.cpp:452-514"): "discreteDiffers",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/AnamorphEngine.cpp:396-423, 1694-1920", 'src/dsp/AnamorphEngine.cpp:452-515, 1673-1844'): "discreteDiffers",
    # A/B recovery update and reviewed Mix/Mono Maker/output stage correction.
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:952-1060", 'src/dsp/AnamorphEngine.cpp:1331-1379'): "widthSmooth",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:449-512", "src/dsp/AnamorphEngine.cpp:452-515"): "discreteDiffers",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1629-1707", 'src/dsp/AnamorphEngine.cpp:2299-2581'): "mixSample",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1622-1700", 'src/dsp/AnamorphEngine.cpp:2299-2581'): "mixSample",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1598-1676", 'src/dsp/AnamorphEngine.cpp:2299-2581'): "mixSample",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:728-789", 'src/dsp/AnamorphEngine.cpp:893-959'): "startTakenRequests",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:729-790", 'src/dsp/AnamorphEngine.cpp:893-959'): "startTakenRequests",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:731-792", 'src/dsp/AnamorphEngine.cpp:893-959'): "startTakenRequests",
    # Match recovery authority and the consumed Wet audit.
    ("docs/DOCUMENTATION_COVERAGE.md", "src/dsp/AnamorphEngine.cpp:2390-2462", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/API_REFERENCE.md", "src/dsp/AnamorphEngine.h:46-265", "src/dsp/AnamorphEngine.h:48-281"): "getMatchGainDb",
    ("docs/architecture/API_REFERENCE.md", "src/dsp/AnamorphEngine.h:47-266", "src/dsp/AnamorphEngine.h:48-281"): "getMatchGainDb",
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1428-2521", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:2048-2068", 'src/dsp/AnamorphEngine.cpp:2261-2282'): "hasNonFiniteWet",
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:2055-2075", 'src/dsp/AnamorphEngine.cpp:2261-2282'): "hasNonFiniteWet",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/PluginProcessor.cpp:507-573", 'src/PluginProcessor.cpp:546-643'): "applyAutoGain",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:2390-2462", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1428-2521", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2048-2068", 'src/dsp/AnamorphEngine.cpp:2261-2282'): "hasNonFiniteWet",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2055-2075", 'src/dsp/AnamorphEngine.cpp:2261-2282'): "hasNonFiniteWet",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2209-2370", 'src/dsp/AnamorphEngine.cpp:2415-2581'): "loudness.process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2390-2462", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2424-2439", 'src/dsp/AnamorphEngine.cpp:2669-2680'): 'loudness.resetAfterInvalidObservation',
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/PluginProcessor.cpp:521", 'src/PluginProcessor.cpp:577-581'): 'std::isfinite (matchDb)',
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2222-2229, 2275-2292", 'src/dsp/AnamorphEngine.cpp:2428-2435, 2486-2503'): "loudness.process",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2229-2243", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "matchPresentationHeld",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/LoudnessMatch.cpp:16-290", "src/dsp/LoudnessMatch.cpp:16-333"): "displayedGainDb",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2229-2243", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "matchPresentationHeld",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2390-2462", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1727-2370", 'src/dsp/AnamorphEngine.cpp:1933-2581'): "applyInputConditioning",
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1428-2522", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1049-1127", 'src/dsp/AnamorphEngine.cpp:1395-1457'): "applyInputConditioning",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1050-1128", 'src/dsp/AnamorphEngine.cpp:1395-1457'): "applyInputConditioning",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1053-1131", 'src/dsp/AnamorphEngine.cpp:1395-1457'): "applyInputConditioning",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:614-617", 'src/dsp/AnamorphEngine.cpp:1932-1941'): "p.solo",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1428-2522", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2208-2370", 'src/dsp/AnamorphEngine.cpp:2415-2581'): "loudness.process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2218-2229", 'src/dsp/AnamorphEngine.cpp:2428-2435'): "loudness.process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2211-2222", 'src/dsp/AnamorphEngine.cpp:2428-2435'): "loudness.process",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/MultibandWidth.cpp:266-291", "src/dsp/lr4_production/MultibandWidth.cpp:288-313"): "runDry",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/MultibandWidth.cpp:380-387, 395-400", "src/dsp/lr4_production/MultibandWidth.cpp:402-409, 417-422"): "runDry",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2221-2229, 2275-2293", 'src/dsp/AnamorphEngine.cpp:2428-2435, 2486-2503'): "loudness.process",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2233-2243", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "matchTarget",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/LoudnessMatch.cpp:16-289", "src/dsp/LoudnessMatch.cpp:16-333"): "displayedGainDb",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2233-2243", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "matchTarget",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1726-2370", 'src/dsp/AnamorphEngine.cpp:1933-2581'): "applyInputConditioning",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/MultibandWidth.cpp:113-132", "src/dsp/lr4_production/MultibandWidth.cpp:122-141"): "0.45f",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/MultibandWidth.cpp:60-76", "src/dsp/lr4_production/MultibandWidth.cpp:122-141"): "0.45f",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2228-2234", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "matchTarget",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2225-2231", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "matchTarget",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2228-2234", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "matchTarget",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2225-2231", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "matchTarget",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:446-509", "src/dsp/AnamorphEngine.cpp:452-515"): "discreteDiffers",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:948-1056", 'src/dsp/AnamorphEngine.cpp:1331-1379'): "widthSmooth",
    ("docs/DOCUMENTATION_COVERAGE.md", "src/dsp/AnamorphEngine.cpp:2379-2443", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1421-2503", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/PERFORMANCE_BUDGET.md", "src/dsp/AnamorphEngine.cpp:41-165", "src/dsp/AnamorphEngine.cpp:43-167"): "AnamorphEngine::prepare",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:2379-2443", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:43-212", "src/dsp/AnamorphEngine.cpp:43-214"): "AnamorphEngine::prepare",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1421-2503", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2201-2359", 'src/dsp/AnamorphEngine.cpp:2415-2581'): "loudness.process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2379-2443", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2413-2420", 'src/dsp/AnamorphEngine.cpp:2669-2680'): 'loudness.resetAfterInvalidObservation',
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2214-2222, 2264-2282", 'src/dsp/AnamorphEngine.cpp:2428-2435, 2486-2503'): "loudness.process",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2226-2232", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "matchTarget",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:778-788, 791-810, 824-827", 'src/dsp/AnamorphEngine.cpp:944-957, 961-991, 1006-1009'): "adoptRememberedMatch",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2226-2232", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "matchTarget",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2379-2443", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1719-2359", 'src/dsp/AnamorphEngine.cpp:1933-2581'): "applyInputConditioning",
    ("docs/policies/REALTIME_AUDIO_POLICY.md", "src/dsp/AnamorphEngine.cpp:43-212", "src/dsp/AnamorphEngine.cpp:43-214"): "AnamorphEngine::prepare",
    ("docs/DOCUMENTATION_COVERAGE.md", "src/dsp/AnamorphEngine.cpp:2378-2442", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/DOCUMENTATION_COVERAGE.md", "src/dsp/AnamorphEngine.cpp:2381-2448", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1421-2502", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:2378-2442", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:2381-2448", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1421-2502", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2201-2358", 'src/dsp/AnamorphEngine.cpp:2415-2581'): "loudness.process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2378-2442", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2211-2221", 'src/dsp/AnamorphEngine.cpp:2428-2435'): "loudness.process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2412-2419", 'src/dsp/AnamorphEngine.cpp:2669-2680'): 'loudness.resetAfterInvalidObservation',
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2214-2221, 2263-2281", 'src/dsp/AnamorphEngine.cpp:2428-2435, 2486-2503'): "loudness.process",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2217-2224, 2266-2284", 'src/dsp/AnamorphEngine.cpp:2428-2435, 2486-2503'): "loudness.process",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2378-2442", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2381-2448", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1719-2358", 'src/dsp/AnamorphEngine.cpp:1933-2581'): "loudness.process",
    ("docs/DOCUMENTATION_COVERAGE.md", "src/dsp/AnamorphEngine.cpp:2378-2445", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1421-2505", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:2378-2445", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1421-2505", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2378-2445", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2412-2422", 'src/dsp/AnamorphEngine.cpp:2669-2680'): 'loudness.resetAfterInvalidObservation',
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2378-2445", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    # Follow the integrated H4 source into the joined Mix-zero candidate.
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/AnamorphEngine.cpp:1894-1962",
     'src/dsp/AnamorphEngine.cpp:2198-2206'): "dryAlignScratch",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/AnamorphEngine.cpp:1894-2014",
     'src/dsp/AnamorphEngine.cpp:2198-2206'): "dryAlignScratch",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/AnamorphEngine.cpp:2072-2133",
     'src/dsp/AnamorphEngine.cpp:2339-2406'): "kAlignMix",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/MultibandWidth.cpp:58-74",
     "src/dsp/lr4_production/MultibandWidth.cpp:122-141"): "0.45f",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1695-2277",
     'src/dsp/AnamorphEngine.cpp:1933-2581'): "applyInputConditioning",
    # ADR-0074: reviewed warm Dry, aligned ring and Mix consumers.
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/AnamorphEngine.cpp:1894-2013", 'src/dsp/AnamorphEngine.cpp:2198-2206'): "dryAlignScratch",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/AnamorphEngine.cpp:1379-1476", 'src/dsp/AnamorphEngine.cpp:2198-2206'): "dryAlignScratch",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/AnamorphEngine.cpp:726-759", 'src/dsp/AnamorphEngine.cpp:2339-2406'): "kAlignMix",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1894-2013", 'src/dsp/AnamorphEngine.cpp:2153-2206'): "multiband.processBlock",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2015-2133", 'src/dsp/AnamorphEngine.cpp:2325-2406'): "dryDelayWrite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2020-2038", 'src/dsp/AnamorphEngine.cpp:2284-2406'): "blendDryWetSample",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2020-2038", 'src/dsp/AnamorphEngine.cpp:2325-2406'): "dryDelayWrite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1909-2013", 'src/dsp/AnamorphEngine.cpp:2246-2252'): "mbEnableBlend",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1957-1960", 'src/dsp/AnamorphEngine.cpp:2153-2206'): "multiband.processBlock",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2015-2133", 'src/dsp/AnamorphEngine.cpp:2284-2406'): "blendDryWetSample",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2040-2133", 'src/dsp/AnamorphEngine.cpp:2325-2406'): "dryDelayWrite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1894-2013, 2015-2133", 'src/dsp/AnamorphEngine.cpp:2140-2259, 2284-2406'): "dryAlignScratch",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2038, 2072-2092", 'src/dsp/AnamorphEngine.cpp:2311, 2345-2365'): "kAlignMix",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1994-2006", 'src/dsp/AnamorphEngine.cpp:2246-2252'): "mbEnableBlend",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/AnamorphEngine.cpp:2070-2133", 'src/dsp/AnamorphEngine.cpp:2339-2406'): "kAlignMix",

    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:948-1045",
     'src/dsp/AnamorphEngine.cpp:1331-1379'): "widthSmooth",

    # Wet history observation and the invalid-measurement landing changed
    # these spans since the previous pushed recovery candidate.
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1420-2499", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1420-2499", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1738-1908",
     'src/dsp/AnamorphEngine.cpp:1952-2118'): "processNonlinearRegion",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2207-2352", 'src/dsp/AnamorphEngine.cpp:2415-2581'): "loudness.process",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md",
     "src/dsp/AnamorphEngine.cpp:393-420, 1683-1913",
     'src/dsp/AnamorphEngine.cpp:452-515, 1673-1844'): "discreteDiffers",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1718-2368", 'src/dsp/AnamorphEngine.cpp:1933-2581'): "applyInputConditioning",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:950-1047",
     'src/dsp/AnamorphEngine.cpp:1331-1379'): "widthSmooth",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:447-510",
     "src/dsp/AnamorphEngine.cpp:452-515"): "discreteDiffers",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/MultibandWidth.cpp:55-71", "src/dsp/lr4_production/MultibandWidth.cpp:122-141"): "0.45f",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/MultibandWidth.cpp:66-82", "src/dsp/lr4_production/MultibandWidth.cpp:122-141"): "0.45f",
    # ADR-0075: matched Dry, lane filters, and invalid measurement recovery.
    ("docs/DOCUMENTATION_COVERAGE.md", "src/dsp/AnamorphEngine.cpp:2366-2432", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1420-2492", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:2366-2432", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1420-2492", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2207-2346", 'src/dsp/AnamorphEngine.cpp:2415-2581'): "loudness.process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2366-2432", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2233", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "landMatchAfterMeasure",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2228-2232", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "matchTarget",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2366-2432", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1718-2362", 'src/dsp/AnamorphEngine.cpp:1933-2581'): "applyInputConditioning",
    ("docs/DOCUMENTATION_COVERAGE.md", "src/dsp/AnamorphEngine.cpp:2294-2356", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1397-2416", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/LATENCY_MODEL.md", "src/dsp/AnamorphEngine.cpp:79-93",
     'src/dsp/AnamorphEngine.cpp:81-94'): "getLatencyInSamples",
    ("docs/architecture/PERFORMANCE_BUDGET.md", "src/dsp/AnamorphEngine.cpp:41-166",
     "src/dsp/AnamorphEngine.cpp:43-167"): "initProcessing",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:2294-2356", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:43-213",
     "src/dsp/AnamorphEngine.cpp:43-214"): "initProcessing",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1397-2416", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1715-1872",
     'src/dsp/AnamorphEngine.cpp:1952-2118'): "processNonlinearRegion",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2142-2274", 'src/dsp/AnamorphEngine.cpp:2415-2581'): "loudness.process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2152-2157", 'src/dsp/AnamorphEngine.cpp:2428-2435'): "loudness.process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2294-2356", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/design-decisions/ADR-0003-oversampling-strategy.md", "src/dsp/AnamorphEngine.cpp:29-40, 79-93, 905-948",
     'src/dsp/AnamorphEngine.cpp:29-40, 81-94, 1090-1135'): "getLatencyInSamples",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/AnamorphEngine.cpp:394-421, 1660-1877",
     'src/dsp/AnamorphEngine.cpp:452-515, 1673-1844'): "discreteDiffers",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2161", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "landMatchAfterMeasure",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2158-2159", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "matchTarget",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2294-2356", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1695-2290", 'src/dsp/AnamorphEngine.cpp:1933-2581'): "applyInputConditioning",
    ("docs/policies/REALTIME_AUDIO_POLICY.md", "src/dsp/AnamorphEngine.cpp:43-213",
     "src/dsp/AnamorphEngine.cpp:43-214"): "initProcessing",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/MultibandWidth.cpp:333-381", 'src/dsp/MultibandWidth.cpp:395-479'): "auto runDry",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/MultibandWidth.cpp:322-347", 'src/dsp/MultibandWidth.cpp:395-479'): "auto runDry",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/MultibandWidth.cpp:159-173", 'src/dsp/MultibandWidth.cpp:539-546'): "bk.dx[i].copyCoefficientsFrom",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/MultibandWidth.cpp:159-173", 'src/dsp/MultibandWidth.cpp:395-479'): "auto runDry",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/SoloMonitor.cpp:61-111", "src/dsp/SoloMonitor.cpp:99-152"): "passGain.setTargetValue",
    # ADR-0074: reviewed warm Dry, aligned ring and Mix consumers.
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1397-1405",
     "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1397-2415",
     "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",

    ("docs/DOCUMENTATION_COVERAGE.md", "CMakeLists.txt:631-652", 'CMakeLists.txt:649-669'): "juce_add_console_app(AnamorphBench",
    ("docs/DOCUMENTATION_COVERAGE.md", "CMakeLists.txt:556-565", "CMakeLists.txt:567-570"): "target_link_libraries(AnamorphTests",
    ("docs/DOCUMENTATION_COVERAGE.md", "CMakeLists.txt:556-566", "CMakeLists.txt:567-570"): "target_link_libraries(AnamorphTests",
    ("docs/architecture/ARCHITECTURE.md", "CMakeLists.txt:396-407", "CMakeLists.txt:407-419"): "add_library(AnamorphDSP INTERFACE)",
    ("docs/architecture/design-decisions/ADR-0001-format-agnostic-dsp-core.md", "CMakeLists.txt:396-407", "CMakeLists.txt:407-419"): "add_library(AnamorphDSP INTERFACE)",
    ("docs/procedures/TROUBLESHOOTING.md", "CMakeLists.txt:396-407", "CMakeLists.txt:407-419"): "add_library(AnamorphDSP INTERFACE)",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/MultibandWidth.cpp:154-168", 'src/dsp/MultibandWidth.cpp:395-479'): "auto runDry",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/MultibandWidth.cpp:188-202", 'src/dsp/MultibandWidth.cpp:395-479'): "auto runDry",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/MultibandWidth.cpp:157-171", 'src/dsp/MultibandWidth.cpp:395-479'): "auto runDry",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/MultibandWidth.cpp:157-171", 'src/dsp/MultibandWidth.cpp:539-546'): "bk.dx[i].copyCoefficientsFrom",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/MultibandWidth.cpp:361-409", "src/dsp/MultibandWidth.cpp:395-479"): "auto runDry",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/MultibandWidth.cpp:469-475", "src/dsp/MultibandWidth.cpp:539-546"): "bk.dx[i].copyCoefficientsFrom",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/SoloMonitor.cpp:59-109", "src/dsp/SoloMonitor.cpp:99-152"): "passGain.setTargetValue",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/MultibandWidth.cpp:55-71", 'src/dsp/MultibandWidth.cpp:160-182'): "0.45f",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/MultibandWidth.cpp:121-153", 'src/dsp/MultibandWidth.cpp:160-182'): "0.45f",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/MultibandWidth.cpp:124-160", 'src/dsp/MultibandWidth.cpp:160-182'): "0.45f",
    ("PRIVACY.md", "CMakeLists.txt:325", "CMakeLists.txt:298"): "-Wl,-dead_strip",
    ("docs/REPOSITORY_MAP.md", "CMakeLists.txt:126-396", "CMakeLists.txt:126"): "add_library(AnamorphHardening INTERFACE)",
    ("docs/DOCUMENTATION_COVERAGE.md", "CMakeLists.txt:318-343", "CMakeLists.txt:483"): "set(ANAMORPH_BUILD_NUMBER",
    # ADR-0021 now expands the per-slice object path separately from dead_strip.
    ("docs/DOCUMENTATION_COVERAGE.md", "CMakeLists.txt:139-141, 324-326, 328-330", "CMakeLists.txt:139-141, 298, 328-330"): "-Wl,-dead_strip",
    ("docs/procedures/CI_CD.md", "CMakeLists.txt:311-316", "CMakeLists.txt:297-321"): "set(_lto_name",
    ("docs/DOCUMENTATION_COVERAGE.md", "CMakeLists.txt:499-500, 549-553, 594-598", "CMakeLists.txt:139-141, 298, 328-330"): "-Wl,-dead_strip",
    ("docs/DOCUMENTATION_COVERAGE.md", "CMakeLists.txt:510-511, 560-564, 605-609", "CMakeLists.txt:139-141, 298, 328-330"): "-Wl,-dead_strip",
    # Keep both predecessor citations bound to the resolved JUCE dependency.
    (".github/workflows/build.yml", "CMakeLists.txt:89-101", "CMakeLists.txt:89-96"): "GIT_TAG",
    ("docs/procedures/CI_CD.md", "CMakeLists.txt:89-101", "CMakeLists.txt:89-96"): "GIT_TAG",
    ("docs/procedures/BUILD.md", "CMakeLists.txt:66, 78-81", "CMakeLists.txt:64-66, 78-81"): "ANAMORPH_JUCE_PATH",
    ("docs/policies/DEPENDENCY_POLICY.md", "CMakeLists.txt:70-72, 83-101", "CMakeLists.txt:70-72, 89-96"): "ANAMORPH_JUCE_TAG",
    ("docs/architecture/design-decisions/ADR-0022-juce-9.0.0-upgrade-sha-pin.md", "CMakeLists.txt:70-72, 83-101", "CMakeLists.txt:70-72, 84-96"): "ANAMORPH_JUCE_TAG",
    ("docs/architecture/design-decisions/ADR-0026-juce-9.0.1-upgrade.md", "CMakeLists.txt:70-72, 83-101", "CMakeLists.txt:70-72, 84-96"): "ANAMORPH_JUCE_TAG",
    ("docs/architecture/design-decisions/ADR-0054-juce-9.0.2-upgrade.md", "CMakeLists.txt:67-72, 83-101", "CMakeLists.txt:67-72, 84"): "requested JUCE ${ANAMORPH_JUCE_VERSION} (${ANAMORPH_JUCE_TAG})",
    # ADR-0083: pinned and effective JUCE source configuration.
    ("docs/DOCUMENTATION_COVERAGE.md", "src/PluginEditor.cpp:246",
     "src/PluginEditor.cpp:246-247"): "bRect",
    ("docs/DOCUMENTATION_COVERAGE.md", "src/PluginEditor.cpp:247",
     "src/PluginEditor.cpp:246-247"): "bRect",
    ("docs/DOCUMENTATION_COVERAGE.md", "src/PluginEditor.cpp:251",
     "src/PluginEditor.cpp:246-247"): "bRect",
    ("docs/DOCUMENTATION_COVERAGE.md", "src/PluginEditor.cpp:252",
     "src/PluginEditor.cpp:246-247"): "bRect",
    (".github/workflows/build.yml", "CMakeLists.txt:83-89", "CMakeLists.txt:89-96"): "GIT_TAG",
    ("docs/procedures/CI_CD.md", "CMakeLists.txt:83-89", "CMakeLists.txt:89-96"): "GIT_TAG",
    ("docs/procedures/BUILD.md", "CMakeLists.txt:66, 77-79", "CMakeLists.txt:64-66, 78-81"): "ANAMORPH_JUCE_PATH",
    ("docs/procedures/BUILD.md", "CMakeLists.txt:66, 78-82", "CMakeLists.txt:64-66, 78-81"): "ANAMORPH_JUCE_PATH",
    ("docs/architecture/design-decisions/ADR-0022-juce-9.0.0-upgrade-sha-pin.md", "CMakeLists.txt:70-72, 81-89", "CMakeLists.txt:70-72, 84-96"): "ANAMORPH_JUCE_TAG",
    ("docs/architecture/design-decisions/ADR-0026-juce-9.0.1-upgrade.md", "CMakeLists.txt:70-72, 81-89", "CMakeLists.txt:70-72, 84-96"): "ANAMORPH_JUCE_TAG",
    ("docs/architecture/design-decisions/ADR-0054-juce-9.0.2-upgrade.md", "CMakeLists.txt:67-72, 81-89", "CMakeLists.txt:67-72, 84"): "requested JUCE ${ANAMORPH_JUCE_VERSION} (${ANAMORPH_JUCE_TAG})",
    ("docs/architecture/design-decisions/ADR-0054-juce-9.0.2-upgrade.md", "CMakeLists.txt:67-72, 89-96", "CMakeLists.txt:67-72, 84"): "requested JUCE ${ANAMORPH_JUCE_VERSION} (${ANAMORPH_JUCE_TAG})",
    ("docs/policies/DEPENDENCY_POLICY.md", "CMakeLists.txt:70-72, 81-89", "CMakeLists.txt:70-72, 89-96"): "ANAMORPH_JUCE_TAG",
    # The Save Preset dialog now tracks release of the key that opened it.
    # The earlier OpenGL citation described popup code.
    ("docs/architecture/ARCHITECTURE.md", "src/PluginEditor.cpp:279-293", "src/PluginEditor.cpp:478-492"): "openGLContext.attachTo",
    ("docs/architecture/ARCHITECTURE.md", "src/PluginEditor.cpp:284-298", "src/PluginEditor.cpp:478-492"): "openGLContext.attachTo",
    # Follow the level meter's publication path after the RMS recovery edit.
    ("docs/policies/THREADING_POLICY.md", "src/dsp/LevelMeters.h:150-241", "src/dsp/LevelMeters.h:157-269"): "void publishAll() noexcept",
    ("docs/policies/THREADING_POLICY.md", "src/dsp/LevelMeters.h:157-270", "src/dsp/LevelMeters.h:157-269"): "void publishAll() noexcept",
    # The About link now uses an editor-local action control. Its URL is unchanged.
    ('EULA.md', "src/PluginEditor.h:1455", "src/PluginEditor.h:1491"): "aboutLink {",
    ('PRIVACY.md', "src/PluginEditor.h:1455", "src/PluginEditor.h:1491"): "aboutLink {",
    ('TRADEMARKS.md', "src/PluginEditor.h:1455", "src/PluginEditor.h:1491"): "aboutLink {",
    ('docs/DOCUMENTATION_COVERAGE.md', "src/PluginEditor.h:1455", "src/PluginEditor.h:1491"): "aboutLink {",
    # ADR-0079 research passes the host rate at the Chorus call inside these
    # formerly broad spans. The re-aimed ranges identify input conditioning and
    # the actual signal-chain body; the policy itself remains unchanged.
    ("docs/SOURCE_OF_TRUTH.md", "src/dsp/AnamorphEngine.cpp:1157-1888", 'src/dsp/AnamorphEngine.cpp:1932-1938'): "applyInputConditioning",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1268-1885", 'src/dsp/AnamorphEngine.cpp:1933-2581'): "applyInputConditioning",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1696-2291, 2292, 2406-2415", 'src/dsp/AnamorphEngine.cpp:1933-2581'): "applyInputConditioning",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1696-2291", 'src/dsp/AnamorphEngine.cpp:1933-2581'): "applyInputConditioning",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2020-2133", 'src/dsp/AnamorphEngine.cpp:2284-2406'): "blendDryWetSample",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2020-2133", 'src/dsp/AnamorphEngine.cpp:2325-2406'): "dryDelayWrite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1894-2013, 2020-2133", 'src/dsp/AnamorphEngine.cpp:2140-2259, 2284-2406'): "dryAlignScratch",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2038, 2073-2132", 'src/dsp/AnamorphEngine.cpp:2311, 2345-2365'): "kAlignMix",

    # Follow the integrated Enable-only source citations into the Mix candidate.
    # JUCE 9.0.6 citation-only edits change comments within the cited processor
    # span. Re-aim the API evidence to the class declaration through A/B API.
    ("docs/architecture/API_REFERENCE.md", "src/PluginProcessor.h:25-592", 'src/PluginProcessor.h:24-632'): "class AnamorphAudioProcessor",
    # The old selection citation included unrelated parser code and stopped
    # inside readSelection. Point at both complete selection helpers instead.
    ("docs/architecture/SERIALIZATION_REGISTRY.md", "src/PluginProcessor.cpp:2338-2443", 'src/PluginProcessor.cpp:2621-2637'): "writeSelection",
    # 2026-09-07 (Code Scanning audit): THE TABLE IS EMPTY AGAIN, for the fourth
    # time and for the reason the lifecycle note above gives. All six entries it
    # held -- the pluginval crash-classification round -- were reported by this
    # tool as "not needed against origin/main, which already carries the re-aimed
    # spelling", against a base that IS this branch's merge base (PR #142 merged
    # them as 2ed512c6). Under the transition key a completed transition can
    # never match again, and leaving it would silence a later undeclared movement
    # of the same anchor.
    #
    # Nothing refills it. This change's only source movement is
    # src/gui/SpectrumImager.cpp gaining 13 comment lines above
    # `projectFromOrig`'s pin validation; the one document that cites into that
    # file below the edit (`docs/architecture/THREAD_MODEL.md`, the imager's ring
    # read) was re-aimed by hand from :626 to :639, and it is a PLAIN MOVE with
    # the cited statement unchanged, not an edited span -- so it needs no
    # declaration. It needed the hand, not `--fix`, because that cell used to
    # cite BARE filenames, which this parser declines: both paths are now written
    # in full and `src/gui/SpectrumImager.cpp` joins `TRACKED`, so the next such
    # move is the gate's to catch rather than a reader's.
    #
    # 2026-09-07 (ADR-0040, write ownership): ONE entry, and it needs the table
    # rather than `--fix` for the reason the table exists. `dragCrossoverTo`'s
    # SIGNATURE changed -- `void` -> `bool`, so the burst can tell its caller the
    # gesture stopped owning what it was writing -- and the line the coverage
    # entry anchored is inside that edited span, which maps to `None` and is
    # reported UNMAPPABLE rather than being given an invented number. The
    # sentence's claim ("both consumers re-read a live bandCount()") is unchanged
    # and still true, so the anchor is re-aimed at the function's new line and the
    # transition declared here; the token is checked at the new spelling, so a
    # later undeclared movement of the same anchor is still the gate's to catch.
    #
    # 2026-09-07 (ADR-0042, committed stores): the TARGET is re-derived, not a new
    # entry. `spreadSplits` is inserted above `dragCrossoverTo`, which moves the
    # function :471 -> :493. That move is a pure insertion, so the ordinary mapping
    # handles it and NO second declaration is warranted -- but this entry's target
    # must follow, because `verify_reaim_targets()` checks the token at the spelling
    # named here and a target left at :471 would silently switch the check off.
    #
    # 2026-09-08 (ADR-0043, W1/W2): the same target re-derived again, :509 -> :518.
    # `writeCrossovers` gains one line and `spreadSplits` eight (the pin re-proof),
    # both above the function: a pure insertion again, so still one entry and still
    # no second declaration -- only the spelling `verify_reaim_targets()` reads.
    # This is the third re-derivation of this one target, which is the cost of a
    # declaration and the reason not to write one for a plain move.
    #
    # 2026-09-08 (ADR-0046, one topology reading per handler): the same target
    # re-derived a FOURTH time, :530 -> :541. `bandAtX`/`handleNearX` gain their
    # eleven-line header and `setParam` its six, all above the function -- a pure
    # insertion again, so still one entry and still no second declaration. The
    # count of re-derivations is left visible on purpose: it is the running cost
    # of the one declaration in this table, and the argument against adding more.
    # Re-derived once more inside the SAME round (:541 -> :547) when the audit's own
    # W4 finding put a six-line header on this function: the first re-derivation of
    # a round is not always the last, which is exactly why the check exists.
    # And twice more in the split-snapshot round (:547 -> :587 -> :591), both times
    # caught HERE rather than by a reader. Four re-derivations in one PR is the
    # argument for citing a FUNCTION where the line adds nothing -- which is what
    # the two `cancelActiveDrag()` citations now do, after drifting three times with
    # nothing to catch them (a NEW anchor has no origin/main counterpart, so the
    # drift check cannot see it). This one keeps its line because the declaration
    # makes the drift visible; a bare anchor would not.
    #
    # 2026-09-10 (ADR-0046 completed, the press hit-test): the target re-derived a
    # sixth time, :629 -> :657. Six hit-test helpers gain defaulted arguments and
    # the reasoning above `dragCrossoverTo` grows with them; a pure insertion again,
    # so still one entry, still by hand, and the document's own anchor moves with it.
    #
    # 2026-09-12 (ADR-0053, the wheel): a SEVENTH re-derivation, :657 -> :665. Three
    # wheel-step constants join the file header above every function in it. A pure
    # insertion once more -- and the seventh consecutive one, which is the running
    # cost this entry was kept visible to show. The entry is still one line by hand
    # and the aim check is still what caught the drift: the declaration's target is
    # resolved against the current file on every run, so leaving it at :657 would
    # have silenced the drift of everything else in this document rather than only
    # its own.
    #
    # 2026-09-13 (ADR-0053 round 12): an EIGHTH re-derivation, :657 -> :704, and the first that
    # does not simply follow the declaration. `dragCrossoverTo` gained a defaulted `float* landedX`
    # out-parameter, so the DECLARATION line is the one this change rewrote -- and the sentence in
    # the document is not about the declaration, it is about the live `bandCount()` read. The aim
    # moves to that line (`const int M = (n >= 0 ? ... : bandCount()) - 1;`), which is what the
    # citation was always claiming and which this change did not touch. Re-aiming onto the thing a
    # citation is actually about is cheaper than declaring the declaration volatile, and it leaves
    # the ordinary drift check watching it.
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/gui/SpectrumImager.cpp:657",
     "src/gui/SpectrumImager.cpp:752"): "bandCount",
    # 2026-11-03 (NR-029, PR #212 follow-up): the push-event citation gate
    # compares against the previous pushed commit. These historical statements
    # need statement-level re-aims, not the nearby lines a mechanical offset
    # chooses after callback code is inserted into edited functions. Each target
    # is checked against the live source on every run. The first five transitions
    # are from the merge base; the next five are from the pushed predecessor.
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/gui/SpectrumImager.cpp:679",
     "src/gui/SpectrumImager.cpp:724"): "Validate ONCE",
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/gui/SpectrumImager.cpp:1422",
     "src/gui/SpectrumImager.cpp:1796"): "dropX",
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/gui/SpectrumImager.cpp:1738",
     "src/gui/SpectrumImager.cpp:2300"): "binHz",
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/gui/SpectrumImager.cpp:944",
     "src/gui/SpectrumImager.cpp:1082"): "stored && bandCount() == want",
    ("docs/architecture/THREAD_MODEL.md",
     "src/gui/SpectrumImager.cpp:1752",
     "src/gui/SpectrumImager.cpp:2493"): "animOnP",
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/gui/SpectrumImager.cpp:708",
     "src/gui/SpectrumImager.cpp:724"): "Validate ONCE",
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/gui/SpectrumImager.cpp:1754",
     "src/gui/SpectrumImager.cpp:1796"): "dropX",
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/gui/SpectrumImager.cpp:2179",
     "src/gui/SpectrumImager.cpp:2300"): "binHz",
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/gui/SpectrumImager.cpp:1014",
     "src/gui/SpectrumImager.cpp:1082"): "stored && bandCount() == want",
    ("docs/architecture/THREAD_MODEL.md",
     "src/gui/SpectrumImager.cpp:2193",
     "src/gui/SpectrumImager.cpp:2493"): "animOnP",
    #
    # 2026-09-13 (ADR-0053 round 12), SIX AT ONCE AND ALL ONE CAUSE, which is why they are listed
    # together rather than argued one by one. The round's own hunks -- one seam, the poll's edge
    # sample, and a comment block that grew -- shifted `PluginProcessor.h` and `.cpp` under six
    # `FUTURE_RISKS.md` anchors that were re-derived in the SAME change set. Against `origin/main`
    # the line map carries them and no declaration is needed; against the PUSH PREDECESSOR it
    # cannot, because that commit already holds this round's source and only the DOCUMENT moved.
    # That is the case this table exists for: a re-aim is textually indistinguishable from drift,
    # and these are re-aims. Each one's target symbol is named below and `verify_reaim_targets`
    # resolves it against the current file on every run, so a number computed before the file
    # settled fails here rather than going quiet.
    ("docs/FUTURE_RISKS.md",
     "src/PluginProcessor.h:246-249",
     'src/PluginProcessor.h:649-652'): "parameterValueChanged",
    ("docs/FUTURE_RISKS.md",
     "src/PluginProcessor.h:390",
     'src/PluginProcessor.h:857'): "parameterValueChanged",
    ("docs/FUTURE_RISKS.md",
     "src/PluginProcessor.h:325",
     'src/PluginProcessor.h:766'): "UndoStacks",

    # 2026-09-13 (round 14, ADR-0008 as amended): THREE ENTRIES, all for spans this change EDITED
    # rather than moved, which is exactly the case a declaration is for -- the line map returns
    # `None` for an edited span and reports it UNMAPPABLE instead of inventing a number.
    #   * `parameterGestureChanged` gains the per-batch ownership record, so its whole body is an
    #     edited span and the three citations into it (`docs/FUTURE_RISKS.md` twice, the coverage
    #     record once) are re-aimed by hand. The claims are unchanged -- the counter, the two ints,
    #     the zero-crossing latch -- and the token is checked at the new spelling.
    #   * `UndoStacks` itself: the line's TEXT changed (`std::vector<StateSet>` ->
    #     `std::vector<UndoEntry>`), which is why the entry above could no longer carry it.
    # The BASE spelling is origin/main's, not this branch's: the key is the transition the drift
    # check actually sees, and the check runs against `origin/main`.
    ("docs/FUTURE_RISKS.md",
     "src/PluginProcessor.cpp:812-825",
     'src/PluginProcessor.cpp:1530-1718'): "parameterGestureChanged",
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/PluginProcessor.cpp:812-825",
     'src/PluginProcessor.cpp:1530-1718'): "parameterGestureChanged",
    ("docs/FUTURE_RISKS.md",
     "src/PluginProcessor.cpp:812-826",
     'src/PluginProcessor.cpp:1530-1719'): "parameterGestureChanged",
    ("docs/FUTURE_RISKS.md",
     "src/PluginProcessor.h:250",
     'src/PluginProcessor.h:766'): "UndoStacks",
    ("docs/FUTURE_RISKS.md",
     "src/PluginProcessor.cpp:1869-1968",
     'src/PluginProcessor.cpp:3451-3585'): "setStateInformation",
    ("docs/FUTURE_RISKS.md",
     "src/PluginProcessor.cpp:1869",
     'src/PluginProcessor.cpp:3451'): "setStateInformation",
    ("docs/FUTURE_RISKS.md",
     "src/PluginProcessor.cpp:1405",
     'src/PluginProcessor.cpp:2914'): "abActive",

    # 2026-09-15 (round 21, ADR-0036 §26): ONE ENTRY, for a span this change EDITED rather than
    # moved. ADR-0008's "Source:" line brackets the whole custom-undo block, from its banner comment
    # to `syncCommitted`, and round 21 changed `syncCommitted` itself -- it takes `mayBlock` now, so
    # that the adoption reached from a TIMER can try the replacement lock instead of waiting on it.
    # An edited span is what the line map returns `None` for, so it is UNMAPPABLE rather than
    # drifted and no `--fix` can carry it: the two ends were re-derived by hand from the banner and
    # from the function they name, and `verify_reaim_targets` re-resolves the token below against
    # the current file on every run.
    # 2026-09-15 (round 24, ADR-0008 R1092): ONE ENTRY, for a span this change EDITED rather than
    # moved. ADR-0010's "Related code" cites the undo poll's gesture guard, and the guard grew a
    # second term (`|| userTransactionDepth > 0`), so the cited lines no longer read as they did and
    # the ordinary mapping reports UNMAPPABLE rather than inventing a number. The sentence the
    # citation supports -- that the host-hidden Settings controls are not APVTS parameters and so are
    # not what the poll is looking at -- is unchanged and still true, so the anchor is re-aimed by
    # hand onto the same guard at its new spelling and the transition declared here. `922 -> 943` in
    # the same anchor is a plain move that came along with it.
    ("docs/architecture/design-decisions/ADR-0010-host-hidden-internalstate.md",
     "src/PluginProcessor.cpp:922, 1251-1254",
     'src/PluginProcessor.cpp:1455, 1912-1916'): "openGestures",
    # ...and the SAME transition declared from the branch's OTHER base. `preflight.sh` runs the gate
    # against `origin/main`, the merge base and `HEAD~1`, and a declaration is keyed on the
    # TRANSITION, so the entry above answers only for the `HEAD~1` base this round pushes from. The
    # origin/main spelling is a different pair for the same anchor and the same edit, and leaving it
    # undeclared is what let an anchor ship stale once already (see the header): one base went green
    # while another did not, and the green one was the one that got read.
    ("docs/architecture/design-decisions/ADR-0010-host-hidden-internalstate.md",
     "src/PluginProcessor.cpp:737, 870-873",
     'src/PluginProcessor.cpp:1455, 1912-1916'): "openGestures",
    # 2026-09-15 (round 26): THE SAME ENTRY, RE-AIMED, not a second one. Round 26 inserted comment
    # lines above `syncCommitted` in `PluginProcessor.cpp`, so the ADR's span end moved 713 -> 810
    # while its two ends kept naming the same banner and the same function. That is ordinary drift
    # for the DOCUMENT -- every base in play maps it, which is why no base reports it -- but it is
    # fatal for the DECLARATION, whose new spelling is a literal string the document must still
    # carry. It stopped carrying `469-713` and section 9 of the self-test failed on it, exactly as
    # the header says it should: an entry naming a string no document contains is excusing nothing.
    # The entry is re-aimed rather than deleted because the base it was written for (an earlier push
    # on this branch, which is what CI's `github.event.before` can still be) carries `426-565` and
    # neither spelling of the pair is behind it -- the run's own note says "keep it".
    ("docs/architecture/design-decisions/ADR-0008-custom-per-ab-undo.md",
     "src/PluginProcessor.cpp:426-565",
     'src/PluginProcessor.cpp:646-1106'): "syncCommitted",

    # 2026-11-02 (NR-029): the PluginEditor.cpp and SpectrumImager.cpp target
    # spellings below follow this change's callback captures and lifetime guards.
    # The cited behavior did not change; targets were checked in the current tree.
    #
    # ROUND 30 (d75a4c8 -> this push), and the same shape as the round-28 entries above: the SOURCE
    # did not move within this push, so every re-anchor below is indistinguishable from drift to the
    # push-predecessor check. Rounds 29 and 30 moved `PluginEditor.cpp`, `PluginEditor.h` and
    # `LookAndFeel.cpp` without re-deriving the documents in the same commit; this change set does
    # the re-derivation, and `d75a4c8` is what `github.event.before` names when it runs. Each target
    # is checked against the CURRENT file by `verify_reaim_targets` on every run, so a number that is
    # wrong here fails rather than going quiet.

    # ROUND 28, SECOND PUSH (71d3614), and the entries below exist because a re-anchor is
    # INDISTINGUISHABLE FROM DRIFT when the SOURCE did not move. `a6773cd` shipped the round-28
    # source with eight document anchors still aimed at the pre-round-28 lines; CI's push-predecessor
    # check caught them and they were re-derived in `71d3614`, which touches documents ONLY. From
    # `a6773cd` as the base the source is byte-identical, so every one of those re-derivations reads
    # as a document that moved its anchor for no reason -- which is exactly what this table is for.
    # Each target below is checked against the CURRENT file by `verify_reaim_targets` on every run,
    # so a number that was wrong when it was written fails here rather than going quiet.
    ("docs/FUTURE_RISKS.md",
     "src/PluginProcessor.cpp:1247-1424",
     'src/PluginProcessor.cpp:1530-1719'): "parameterGestureChanged",
    ("docs/FUTURE_RISKS.md",
     "src/PluginProcessor.cpp:1247-1423",
     'src/PluginProcessor.cpp:1530-1718'): "parameterGestureChanged",
    ("docs/architecture/design-decisions/ADR-0008-custom-per-ab-undo.md",
     "src/PluginProcessor.cpp:470-847",
     'src/PluginProcessor.cpp:646-1106'): "syncCommitted",
    #
    # 2026-09-13 (round 13) declared a re-aim of RISK-012's poll citation, `:963-1035` ->
    # `:980-1039`, onto the `sig != committedSig` gate. ROUND 14 DELETED IT, because round 14
    # deleted the citation: RISK-012 is RESOLVED and its rewritten entry points at ADR-0008's
    # amendment rather than at a line of the poll. A declaration whose new spelling the document no
    # longer contains is dead, and this file's own rule -- an entry that matches nothing silently
    # widens what a future report can be absorbed by -- says delete it rather than re-aim it at
    # something the sentence is not about. The self-test caught it, which is what that test is for.
    #
    # 2026-09-15 (round 27): FOUR OF THE ENTRIES ABOVE ARE RE-AIMED, not replaced and not joined by
    # new ones. `1210-1386` / `1210-1387` (three entries, `parameterGestureChanged`) and `469-810`
    # (ADR-0008's `Source:` bracket) are spellings their documents stopped carrying when this
    # round's source growth moved them on -- and an entry naming a string no document contains
    # excuses nothing, which is exactly what section 9 of the self-test says out loud. Their bases
    # are unchanged; only the far end moved.
    #
    # 2026-09-15 (round 27, ADR-0036 section 30): THREE ENTRIES, ONE CAUSE, and the cause is the
    # bracket itself. Round 27 rewrote every raw `p->setValueNotifyingHost (v)` /
    # `p->beginChangeGesture()` / `p->endChangeGesture()` into the `anamorph::param::` wrapper that
    # raises the dispatch depth `flushDeferredCommands` reads. Three citations aim AT those exact
    # lines, so for them this is an EDITED span, not a moved one: the line map returns `None` and
    # the run reports UNMAPPABLE rather than inventing a number, which is precisely the case a
    # declaration is for. Each sentence is unchanged and still true -- PREfast's `C6001` on the
    # view-param restore loop, the imager's owned-store shape, and ADR-0010's point that the
    # host-hidden Settings controls are not what the undo poll's gesture guard is looking at -- so
    # each anchor is re-aimed by hand onto the same statement at its new spelling. The target
    # symbols below are resolved against the current file on every run, so a number computed before
    # the file settled fails here rather than going quiet.
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/PluginProcessor.cpp:923",
     'src/PluginProcessor.cpp:1238'): "viewParams",
    # ...and the SAME transition from the branch's OTHER two bases, which both carry `:526`. A
    # declaration is keyed on the PAIR, so the entry above answers only for the base that carries
    # `:923`; leaving the older spelling undeclared is what let an anchor ship stale once already
    # (see the header) -- one base goes green while another does not, and the green one is the one
    # that gets read. `origin/main` and the merge base are the same commit for this anchor, so one
    # entry covers both.
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/PluginProcessor.cpp:526",
     'src/PluginProcessor.cpp:1238'): "viewParams",
    ("docs/FUTURE_RISKS.md",
     "src/gui/SpectrumImager.cpp:898-913",
     "src/gui/SpectrumImager.cpp:942-963"): "beginChangeGesture",
    # ...and ADR-0010's, whose anchor is a PAIR: the notifying write the wrapper replaced, and the
    # poll's gesture guard, which merely moved. One end edited is enough to make the whole anchor
    # unmappable, so the entry carries both ends at their re-derived spellings. The two entries
    # above it in this table declare the SAME final spelling from the branch's two older bases; this
    # one answers for the base CI compares against when the push predecessor is this round's own
    # first commit.
    ("docs/architecture/design-decisions/ADR-0010-host-hidden-internalstate.md",
     "src/PluginProcessor.cpp:1135, 1483-1487",
     'src/PluginProcessor.cpp:1455, 1912-1916'): "openGestures",
    #
    # 2026-09-23 (PR #155, the host reset inside a forced swap): FOUR ENTRIES -- two documents, two
    # old spellings each -- for ONE EDIT, and each needs the table for the reason it exists. Both documents cite `reset()`'s duck flush for the
    # same unchanged claim -- "`reset()` flushes an in-flight duck straight to its target" -- and
    # that flush was MOVED to the top of `reset()` (so the node resets snap onto the adopted
    # targets) and given a snap for a forced swap. The cited span was itself edited, so the line
    # map returns `None` and the run reports UNMAPPABLE. The claim is still true, so each anchor is
    # re-aimed by hand onto the adoption block at the top of the function, which is what the
    # sentence describes. The token is resolved at the new spelling. The merge base and
    # `origin/main` carry `:208-215` for the same sentence; that transition is declared too, since
    # a declaration answers only for the base that carries its old spelling. (PR #156's O4g round
    # moved the same block down one line, to `:206-212`; its F13(2) round, which added the Level-Match
    # keep decision to prepare(), sixteen more, and its fix for the Devin review's quiet-resume finding
    # seven more, so the target spelling was `:229-235`; its fix for the live-edit finding put eight more
    # lines above the block and two inside it, so it is now `:237-245`.)
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/dsp/AnamorphEngine.cpp:282-289",
     'src/dsp/AnamorphEngine.cpp:241-250'): "pendingP",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md",
     "src/dsp/AnamorphEngine.cpp:282-289",
     'src/dsp/AnamorphEngine.cpp:241-250'): "pendingP",
    ("docs/DOCUMENTATION_COVERAGE.md",
     "src/dsp/AnamorphEngine.cpp:208-215",
     'src/dsp/AnamorphEngine.cpp:241-250'): "pendingP",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md",
     "src/dsp/AnamorphEngine.cpp:208-215",
     'src/dsp/AnamorphEngine.cpp:241-250'): "pendingP",
    #
    # 2026-09-24 (PR #156, F13(2)): ADR-0007's *Related code* list was stale before this PR -- its
    # own Note of 2026-09-24 reported it -- and the line map carried the stale spellings along
    # faithfully, still aimed at the wrong code: `:15-43` stopped short of the K-weighting's last
    # coefficient, the engine span landed on the injection fallback and the bypass capture, and
    # `:402-424` is no longer `applyAutoGain`. Each is re-aimed by hand onto what its line says it
    # cites. The two bases (the branch's previous head and the merge base) spell the engine span
    # differently, so that one is declared twice; the other three spell the same on both.
    # 2026-09-25 (the Devin review's A/B finding, "A/B provenance"): FOUR NEW entries, each a span this
    # change EDITED, so the line map gives it no target. API_REFERENCE's engine range grows by the A/B
    # API; DSP_ALGORITHMS' predict span now holds the floor's un-measure. ADR-0005's and ADR-0006's
    # Source anchors had been ADOPTED pointing at the forced bottom and the defensive injection (the
    # code this change edits), not at what their sentences name, so each is re-derived from its own
    # symbol: the A(dry) production (SIGNAL_FLOW.md's phase-matched range) and `monoMaker.process`.
    ("docs/architecture/API_REFERENCE.md",
     "src/dsp/AnamorphEngine.h:46-176",
     "src/dsp/AnamorphEngine.h:48-281"): "requestAbSwitch",
    ("docs/architecture/DSP_ALGORITHMS.md",
     "src/dsp/LoudnessMatch.cpp:140-165",
     'src/dsp/LoudnessMatch.cpp:198-238'): "predictDelta",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/AnamorphEngine.cpp:1256-1318", 'src/dsp/AnamorphEngine.cpp:2198-2206'): "dryAlignScratch",
    ("docs/architecture/design-decisions/ADR-0006-strict-serial-signal-chain.md", "src/dsp/AnamorphEngine.cpp:1320-1326", 'src/dsp/AnamorphEngine.cpp:2412'): "monoMaker.process",
    # The same four transitions from the older bases this branch is checked against (0fbce03 and
    # 043c7e3, a7d2b88, 659ca0a), which spell those anchors at their own lines; and the `:15-156`
    # entry's target, which follows the re-anchored `:16-267` (a pure move of its end).
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/AnamorphEngine.cpp:1242-1304", 'src/dsp/AnamorphEngine.cpp:2198-2206'): "dryAlignScratch",
    ("docs/architecture/design-decisions/ADR-0006-strict-serial-signal-chain.md", "src/dsp/AnamorphEngine.cpp:1306-1312", 'src/dsp/AnamorphEngine.cpp:2412'): "monoMaker.process",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/AnamorphEngine.cpp:1235-1297", 'src/dsp/AnamorphEngine.cpp:2198-2206'): "dryAlignScratch",
    ("docs/architecture/design-decisions/ADR-0006-strict-serial-signal-chain.md", "src/dsp/AnamorphEngine.cpp:1299-1305", 'src/dsp/AnamorphEngine.cpp:2412'): "monoMaker.process",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/AnamorphEngine.cpp:1139-1192", 'src/dsp/AnamorphEngine.cpp:2198-2206'): "dryAlignScratch",
    ("docs/architecture/design-decisions/ADR-0006-strict-serial-signal-chain.md", "src/dsp/AnamorphEngine.cpp:1194-1199", 'src/dsp/AnamorphEngine.cpp:2412'): "monoMaker.process",
    ("docs/architecture/API_REFERENCE.md",
     "src/dsp/AnamorphEngine.h:46-167",
     "src/dsp/AnamorphEngine.h:48-281"): "requestAbSwitch",
    #
    # 2026-09-26 (the Devin review's Velvet finding, "the non-finite Velvet Density"): the targets of the
    # `dryAlignScratch`, `monoMaker.process`, `loudnessRefScratch`, `landMatchAfterMeasure`,
    # `measurementInputsDiffer` and `measChangedAtBottom` entries are RE-DERIVED, none is new. `measurementInputsDiffer`'s comment gains four
    # lines; `measurementChangeFrom` after it and the restore's comment and condition add twelve more above the
    # bottom's decision, the A(dry) reference, `monoMaker.process` and the landing.
    #
    # 2026-09-26 (the A/B record's evidence, O8(1)/(2)): the targets of the `dryAlignScratch`,
    # `monoMaker.process`, `loudnessRefScratch`, `landMatchAfterMeasure` and `measChangedAtBottom` entries are RE-DERIVED,
    # none is new. The A/B record's capture, restore and adoption gain ten lines above the bottom; in
    # LoudnessMatch.cpp `restoreUnmeasured` and the evidence move the predict to `:158-198` and the end of
    # `process()` to `:289` (the `predictDelta` and `displayedGainDb` entries).
    #
    # 2026-09-26 (the Devin review's re-prepare finding, "the duckMeasDirty lifecycle"): the targets of
    # the `dryAlignScratch`, `monoMaker.process`, `loudnessRefScratch` and `landMatchAfterMeasure`
    # entries are RE-DERIVED, none is new. The bottom retires the flag it reports: six lines below
    # `measChangedAtBottom`.
    #
    # 2026-09-25 (the Devin review's A/B finding, "A/B provenance"): the targets of FIVE entries below
    # and of FUTURE_RISKS.md's `abActive` entry above are RE-DERIVED, none is new. The engine gains the
    # A/B record's functions after `measurementInputsDiffer` and the request word's comment in
    # `setParameters` (95 lines above the bottom's decision, 92 above the A(dry) reference and the
    # landing), and `adoptRestoreTail` two lines above `abActive = d.abActive`.
    #
    # 2026-09-25 (the Devin review's live-edit finding): every target below is RE-DERIVED, none is new.
    # The result's currency adds ten lines above `measurementInputsDiffer`, thirteen above the bottom's
    # decision and fourteen above the A(dry) reference and the landing, and its bookkeeping grows
    # `LoudnessMatch::process()` to `:16-245`.
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md",
     "src/dsp/LoudnessMatch.cpp:15-43",
     "src/dsp/LoudnessMatch.cpp:16-46"): "setSampleRate",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md",
     "src/dsp/AnamorphEngine.cpp:1272-1305",
     'src/dsp/AnamorphEngine.cpp:2295-2296'): "loudnessRefScratch",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md",
     "src/dsp/AnamorphEngine.cpp:1201-1234",
     'src/dsp/AnamorphEngine.cpp:2295-2296'): "loudnessRefScratch",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md",
     "src/PluginProcessor.cpp:402-424",
     'src/PluginProcessor.cpp:546'): "applyAutoGain",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md",
     "src/dsp/LoudnessMatch.cpp:15-156",
     "src/dsp/LoudnessMatch.cpp:16-333"): "displayedGainDb",
    #
    # The same round's second engine commit added two comment lines to prepare() and was pushed
    # with four of ADR-0007's engine anchors still on the pre-comment lines, so against that head
    # they name the line two above what their text cites (the NaN-reading target, a comment, a
    # brace, the dry-alignment delay). Re-aimed onto the landing, the function, the bottom's
    # decision and the A(dry) reference they name.
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:1844", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "landMatchAfterMeasure",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md",
     "src/dsp/AnamorphEngine.cpp:545",
     'src/dsp/AnamorphEngine.cpp:573'): "measurementInputsDiffer",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md",
     "src/dsp/AnamorphEngine.cpp:1146",
     "src/dsp/AnamorphEngine.cpp:1678-1692"): "measChangedAtBottom",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md",
     "src/dsp/AnamorphEngine.cpp:1719-1720",
     'src/dsp/AnamorphEngine.cpp:2295-2296'): "loudnessRefScratch",
    #
    # 2026-09-27 (ADR-0057, the bulk-swap handshake): two spans whose cited lines were themselves
    # rewritten, so the mapping reports them UNMAPPABLE and they are re-aimed by hand. The engine's
    # public API section grew (`setParametersFrom`, `primeParametersFrom`, `prepareFrom`,
    # `completeBulkApply`, the observers), so API_REFERENCE's evidence span now ends at the
    # `private:` line; and the prime ADR-0007 cites became `primeParameters` / `primeParametersFrom`
    # over `primeSnapshot`, which still records `primeMeasChanged`. Every OTHER anchor this change moved
    # was a plain move and was re-anchored by `--fix`; the 25 declarations above whose current
    # spelling moved were re-derived through the same line map (their base spellings unchanged).
    ("docs/architecture/API_REFERENCE.md",
     "src/dsp/AnamorphEngine.h:46-198",
     "src/dsp/AnamorphEngine.h:48-281"): "requestAbSwitch",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md",
     "src/dsp/AnamorphEngine.h:123-129",
     'src/dsp/AnamorphEngine.h:132-141'): "primeParameters",
    # ARCHITECTURE's per-block anchor was ALREADY stale at the base (`:436-441` held the seek
    # detector, not the snapshot), so `--fix` preserved the wrong text faithfully. It is re-aimed onto
    # the call its sentence names -- the read inside `engine.setParametersFrom`, then `engine.process`.
    ("docs/architecture/ARCHITECTURE.md",
     "src/PluginProcessor.cpp:436-441",
     'src/PluginProcessor.cpp:535-542'): "setParametersFrom",
    # 2026-09-28 (ADR-0059, bare version references): the legacy-root table's anchor into
    # `decodeRestore`'s bare-APVTS branch covers five COMMENT lines that named the 0.2 format with
    # the retired prefix, and rewriting them made the span an edited one, which maps to `None`.
    # Nothing moved and no code changed; the claim (detection by `apvtsStateType`, the branch that
    # hands the legacy tree on) was re-read and still holds. A same-numbers spelling cannot be
    # declared (`is_declared_reaim` refuses base == current), so the anchor drops the branch's
    # closing brace -- the span now ends at the last line of the branch body.
    ("docs/architecture/SERIALIZATION_REGISTRY.md",
     "src/PluginProcessor.cpp:3067-3090",
     'src/PluginProcessor.cpp:3331-3353'): "apvtsStateType",
    # 2026-10-30 (Accepted ADR-0067, PR #187): snapshot loads now call the
    # finite-default reader, so these edited spans cannot be line-mapped. The
    # multiband reads remain ten independent seq_cst loads, and Simple-mode
    # gating/defaults are unchanged. Re-aim those claims at the inspected new
    # bodies, including two previously misaimed layout/bind spans that said
    # toEngine. Existing declaration targets also follow the processor shifts.
    ('docs/FUTURE_RISKS.md',
     'src/PluginParameters.cpp:369-378',
     'src/PluginParameters.cpp:434-443'): 'e.mbEnable',
    ('docs/FUTURE_RISKS.md',
     'src/PluginParameters.cpp:369',
     'src/PluginParameters.cpp:434'): 'e.mbEnable',
    ('docs/architecture/PARAMETER_REFERENCE.md',
     'src/PluginParameters.cpp:246-297',
     'src/PluginParameters.cpp:388-475'): 'ParamPointers::toEngine',
    ('docs/architecture/PARAMETER_REGISTRY.md',
     'src/PluginParameters.cpp:147,263-294',
     'src/PluginParameters.cpp:281,421-471'): 'mbEnable',
    ('docs/architecture/design-decisions/ADR-0001-format-agnostic-dsp-core.md',
     'src/PluginParameters.cpp:241-300',
     'src/PluginParameters.cpp:388-475'): 'ParamPointers::toEngine',
    ('docs/architecture/design-decisions/ADR-0044-a-transaction-owns-everything-it-has-written.md',
     'src/PluginParameters.cpp:369-378',
     'src/PluginParameters.cpp:434-443'): 'e.mbEnable',
    # Preserve the integrated #209/#210 transitions on this combined source.
    # 2026-11-08: Multiband parser changes remove the old khzFrom span.
    # Re-aim its pre-existing rationale citation, and nearby version/rename
    # evidence that a mechanical offset still leaves on unrelated statements.
    ('docs/architecture/design-decisions/ADR-0010-host-hidden-internalstate.md',
     'src/PluginParameters.cpp:197-204',
     'src/PluginParameters.cpp:314-322'): 'InternalState',
    ('docs/architecture/design-decisions/ADR-0002-parameter-id-versioning.md',
     'src/PluginParameters.cpp:14',
     'src/PluginParameters.cpp:133'): 'kVersion = 1',
    ('docs/architecture/design-decisions/ADR-0002-parameter-id-versioning.md',
     'src/PluginParameters.cpp:14, 144-145',
     'src/PluginParameters.cpp:133, 212'): 'ParameterID',
    ('docs/architecture/PARAMETER_REGISTRY.md',
     'src/PluginParameters.cpp:144-145',
     'src/PluginParameters.cpp:270'): 'Haas Focus',
    ('docs/policies/PARAMETER_COMPATIBILITY_POLICY.md',
     'src/PluginParameters.cpp:14, 123-212',
     'src/PluginParameters.cpp:133, 192-337'): 'ParameterID',
    # ADR-0081 changes the declared default inside these registry spans.
    ('docs/architecture/PARAMETER_REFERENCE.md', "src/PluginParameters.cpp:192-336", "src/PluginParameters.cpp:192-337"): "createAnamorphLayout",
    ('docs/architecture/PARAMETER_REGISTRY.md', "src/PluginParameters.cpp:192-336", "src/PluginParameters.cpp:192-337"): "createAnamorphLayout",
    ("docs/policies/PARAMETER_COMPATIBILITY_POLICY.md", "src/PluginParameters.cpp:133, 180-336",
     "src/PluginParameters.cpp:133, 192-337"): "ParameterID",
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1421-2508", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1421-2508", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1927-2046", 'src/dsp/AnamorphEngine.cpp:2153-2206'): "multiband.processBlock",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1927-2046, 2070-2195", 'src/dsp/AnamorphEngine.cpp:2140-2259, 2284-2406'): "dryAlignScratch",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1942-2046", 'src/dsp/AnamorphEngine.cpp:2246-2252'): "mbEnableBlend",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2070-2195", 'src/dsp/AnamorphEngine.cpp:2284-2406'): "blendDryWetSample",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2070-2195", 'src/dsp/AnamorphEngine.cpp:2325-2406'): "dryDelayWrite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2100, 2134-2154", 'src/dsp/AnamorphEngine.cpp:2311, 2345-2365'): "kAlignMix",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/AnamorphEngine.cpp:1927-2046", 'src/dsp/AnamorphEngine.cpp:2198-2206'): "dryAlignScratch",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2144-2148, 2166-2178", 'src/dsp/AnamorphEngine.cpp:2344-2358, 2378-2393'): "lrL[i] = alignL",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/MultibandWidth.cpp:116-126", "src/dsp/lr4_production/MultibandWidth.cpp:122-141"): "0.45f",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1719-2377", 'src/dsp/AnamorphEngine.cpp:1933-2581'): "applyInputConditioning",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:449-511", "src/dsp/AnamorphEngine.cpp:452-515"): "discreteDiffers",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/AnamorphEngine.cpp:449-512", "src/dsp/AnamorphEngine.cpp:452-514"): "discreteDiffers",
    # PR #265 adoption authority and post-#268 recovery routing.
    ("docs/DOCUMENTATION_COVERAGE.md", "src/PluginProcessor.cpp:1466-1642", 'src/PluginProcessor.cpp:1530-1718'): "parameterGestureChanged",
    ("docs/DOCUMENTATION_COVERAGE.md", "src/dsp/AnamorphEngine.cpp:1474-1615", 'src/dsp/AnamorphEngine.cpp:1675-1818'): "measChangedAtBottom",
    ("docs/DOCUMENTATION_COVERAGE.md", "src/dsp/AnamorphEngine.cpp:239-247", "src/dsp/AnamorphEngine.cpp:241-250"): "switchState",
    ("docs/DOCUMENTATION_COVERAGE.md", "src/dsp/AnamorphEngine.cpp:2396-2468", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/FUTURE_RISKS.md", "src/PluginProcessor.cpp:1466-1642", 'src/PluginProcessor.cpp:1530-1718'): "parameterGestureChanged",
    ("docs/FUTURE_RISKS.md", "src/PluginProcessor.cpp:1466-1643", 'src/PluginProcessor.cpp:1530-1719'): "parameterGestureChanged",
    ("docs/FUTURE_RISKS.md", "src/PluginProcessor.cpp:3187-3289", 'src/PluginProcessor.cpp:3451-3585'): "setStateInformation",
    ("docs/architecture/API_REFERENCE.md", "src/PluginProcessor.h:23-605", 'src/PluginProcessor.h:24-632'): "class AnamorphAudioProcessor",
    ("docs/architecture/API_REFERENCE.md", "src/dsp/AnamorphEngine.h:47-267", "src/dsp/AnamorphEngine.h:48-281"): "AnamorphEngine() = default",
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1431-2527", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/PluginProcessor.cpp:507-579", 'src/PluginProcessor.cpp:546-643'): "applyAutoGain",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:2096-2376", 'src/dsp/AnamorphEngine.cpp:2299-2581'): "blendDryWetSample",
    ("docs/architecture/PERFORMANCE_BUDGET.md", "src/dsp/AnamorphEngine.cpp:43-166", "src/dsp/AnamorphEngine.cpp:43-167"): "AnamorphEngine::prepare",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:1431-2528", "src/dsp/AnamorphEngine.cpp:1602-2740"): "AnamorphEngine::process",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:1474-1615", 'src/dsp/AnamorphEngine.cpp:1675-1818'): "measChangedAtBottom",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:239-247", "src/dsp/AnamorphEngine.cpp:241-250"): "switchState",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:2396-2468", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:43-211", "src/dsp/AnamorphEngine.cpp:43-214"): "AnamorphEngine::prepare",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1431-2527", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1937-2056, 2081-2203", 'src/dsp/AnamorphEngine.cpp:2140-2259, 2284-2406'): "dryAlignScratch",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1950-2003", 'src/dsp/AnamorphEngine.cpp:2153-2206'): "multiband.processBlock",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2210", 'src/dsp/AnamorphEngine.cpp:2412'): "monoMaker.process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2213-2376", 'src/dsp/AnamorphEngine.cpp:2415-2581'): "matchGainSmooth",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2226-2233", 'src/dsp/AnamorphEngine.cpp:2428-2435'): "loudness.process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2396-2468", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2430-2445", 'src/dsp/AnamorphEngine.cpp:2669-2680'): "loudness.resetAfterInvalidObservation",
    ("docs/architecture/design-decisions/ADR-0003-oversampling-strategy.md", "src/dsp/AnamorphEngine.cpp:29-40, 80-93, 911-954", 'src/dsp/AnamorphEngine.cpp:29-40, 81-94, 1090-1135'): "os8->getLatencyInSamples",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/AnamorphEngine.cpp:449-512, 1472-1650", 'src/dsp/AnamorphEngine.cpp:452-515, 1673-1844'): "discreteDiffers",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/AnamorphEngine.cpp:452-515, 1673-1853", "src/dsp/AnamorphEngine.cpp:452-515, 1673-1844"): "switchPhase <= 0.0f",
    ("docs/architecture/design-decisions/ADR-0005-phase-matched-dry-reconstruction.md", "src/dsp/AnamorphEngine.cpp:1995-2003", 'src/dsp/AnamorphEngine.cpp:2198-2206'): "dryAlignScratch",
    ("docs/architecture/design-decisions/ADR-0006-strict-serial-signal-chain.md", "src/dsp/AnamorphEngine.cpp:2210", 'src/dsp/AnamorphEngine.cpp:2412'): "monoMaker.process",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/PluginProcessor.cpp:517-529", 'src/PluginProcessor.cpp:577-581'): "std::isfinite (matchDb)",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2226-2233, 2281-2298", 'src/dsp/AnamorphEngine.cpp:2428-2435, 2486-2503'): "loudness.process",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:2233-2249", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "landMatchAfterMeasure",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:61-64, 239-247, 870-872, 947, 968, 1057-1059, 1476-1478", 'src/dsp/AnamorphEngine.cpp:62-65, 241-250, 1045-1048, 1128, 1149, 1241-1243, 1677-1679'): "loudness.inputsChanged()",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:741-747, 753-762, 1595-1596, 1633-1634", 'src/dsp/AnamorphEngine.cpp:903-910, 916-925, 1798-1799, 1836-1837'): "restoreAbSlot",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:781-793, 796-816", 'src/dsp/AnamorphEngine.cpp:944-957, 961-991'): "measurementInputsDiffer",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:781-793, 796-816, 831-834", 'src/dsp/AnamorphEngine.cpp:944-957, 961-991, 1006-1009'): "adoptRememberedMatch",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.cpp:781-834", 'src/dsp/AnamorphEngine.cpp:944-1009'): "restoreAbSlot",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/LoudnessMatch.cpp:16-322", "src/dsp/LoudnessMatch.cpp:16-333"): "LoudnessMatch::process",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2233-2249", 'src/dsp/AnamorphEngine.cpp:2435-2454'): "landMatchAfterMeasure",
    ("docs/architecture/design-decisions/ADR-0009-nan-selfheal-nyquist-clamp.md", "src/dsp/AnamorphEngine.cpp:2396-2468", 'src/dsp/AnamorphEngine.cpp:2603-2680'): "nonFinite",
    ("docs/architecture/design-decisions/ADR-0024-preset-identity.md", "src/PluginProcessor.cpp:70-116", 'src/PluginProcessor.cpp:110-154'): "presets.onAboutToLoad",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2123-2135", 'src/PluginProcessor.cpp:2205-2312'): "beginBulkApply",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2137-2178", 'src/PluginProcessor.cpp:2314-2359'): "void AnamorphAudioProcessor::undo()",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2180-2205", 'src/PluginProcessor.cpp:2361-2388'): "void AnamorphAudioProcessor::redo()",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2262-2285", 'src/PluginProcessor.cpp:2445-2469'): "abSwitchToAdopted",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:86-87", 'src/PluginProcessor.cpp:110-125'): "presets.onAboutToLoad",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.h:972-1003", 'src/PluginProcessor.h:1000-1063'): "~BulkApply",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:613-633", "src/dsp/AnamorphEngine.cpp:616-645"): "requestAbSwitch",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:635-660", "src/dsp/AnamorphEngine.cpp:647-679"): "completeBulkApply",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:674-729", 'src/dsp/AnamorphEngine.cpp:691-891'): "takeRequestWord",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:731-794", 'src/dsp/AnamorphEngine.cpp:893-959'): "startTakenRequests",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:860-884", 'src/dsp/AnamorphEngine.cpp:1035-1062'): "primeSnapshot",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.h:131-173", 'src/dsp/AnamorphEngine.h:132-177'): "setParametersFrom",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.h:484-531", 'src/dsp/AnamorphEngine.h:500-607'): "kReqDoneShift",
    ("docs/policies/COMPATIBILITY_POLICY.md", "src/PluginProcessor.cpp:3187-3289", 'src/PluginProcessor.cpp:3451-3585'): "setStateInformation",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1730-2376", 'src/dsp/AnamorphEngine.cpp:1933-2581'): "applyInputConditioning",
    ("docs/policies/REALTIME_AUDIO_POLICY.md", "src/dsp/AnamorphEngine.cpp:43-211", "src/dsp/AnamorphEngine.cpp:43-214"): "AnamorphEngine::prepare",
    ("docs/policies/SESSION_COMPATIBILITY_POLICY.md", "src/PluginProcessor.cpp:2441-2827", 'src/PluginProcessor.cpp:2993-3042'): "copyXmlToBinary",
    ("docs/policies/THREADING_POLICY.md", "src/PluginProcessor.cpp:166-188, 421", 'src/PluginProcessor.cpp:204-227, 460'): "startTimerHz",
    # Reconciliation against integrated post-#268 main.
    ("docs/DOCUMENTATION_COVERAGE.md", "src/PluginProcessor.cpp:1460-1636", 'src/PluginProcessor.cpp:1530-1718'): "parameterGestureChanged",
    ("docs/DOCUMENTATION_COVERAGE.md", "src/dsp/AnamorphEngine.cpp:1440-1581", 'src/dsp/AnamorphEngine.cpp:1675-1818'): "measChangedAtBottom",
    ("docs/DOCUMENTATION_COVERAGE.md", "src/dsp/AnamorphEngine.cpp:237-245", "src/dsp/AnamorphEngine.cpp:241-250"): "switchState",
    ("docs/FUTURE_RISKS.md", "src/PluginProcessor.cpp:1460-1636", 'src/PluginProcessor.cpp:1530-1718'): "parameterGestureChanged",
    ("docs/FUTURE_RISKS.md", "src/PluginProcessor.cpp:1460-1637", 'src/PluginProcessor.cpp:1530-1719'): "parameterGestureChanged",
    ("docs/FUTURE_RISKS.md", "src/PluginProcessor.cpp:3181-3283", 'src/PluginProcessor.cpp:3451-3585'): "setStateInformation",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/SoloMonitor.cpp:99-151", "src/dsp/SoloMonitor.cpp:99-152"): "SoloMonitor::process",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/lr4_production/SoloMonitor.cpp:61-111", "src/dsp/lr4_production/SoloMonitor.cpp:85-137"): "SoloMonitor::process",
    ("docs/architecture/design-decisions/ADR-0006-strict-serial-signal-chain.md", "src/dsp/AnamorphEngine.cpp:2140", 'src/dsp/AnamorphEngine.cpp:2412'): "monoMaker.process",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2117-2129", 'src/PluginProcessor.cpp:2205-2312'): "beginBulkApply",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2131-2172", 'src/PluginProcessor.cpp:2314-2359'): "void AnamorphAudioProcessor::undo()",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2174-2199", 'src/PluginProcessor.cpp:2361-2388'): "void AnamorphAudioProcessor::redo()",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2256-2279", 'src/PluginProcessor.cpp:2445-2469'): "abSwitchToAdopted",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:611-631", "src/dsp/AnamorphEngine.cpp:616-645"): "requestAbSwitch",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:633-658", "src/dsp/AnamorphEngine.cpp:647-679"): "completeBulkApply",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:672-727", 'src/dsp/AnamorphEngine.cpp:691-891'): "takeRequestWord",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:854-878", 'src/dsp/AnamorphEngine.cpp:1035-1062'): "primeSnapshot",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.h:130-172", 'src/dsp/AnamorphEngine.h:132-177'): "setParametersFrom",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.h:482-529", 'src/dsp/AnamorphEngine.h:500-607'): "kReqDoneShift",
    ("docs/policies/COMPATIBILITY_POLICY.md", "src/PluginProcessor.cpp:3181-3283", 'src/PluginProcessor.cpp:3451-3585'): "setStateInformation",
    ("docs/policies/SESSION_COMPATIBILITY_POLICY.md", "src/PluginProcessor.cpp:2435-2821", 'src/PluginProcessor.cpp:2993-3042'): "copyXmlToBinary",
    # Post-adoption review corrections against the published head and main.
    ("docs/FUTURE_RISKS.md", "src/PluginProcessor.cpp:3330-3449", 'src/PluginProcessor.cpp:3451-3585'): "setStateInformation",
    ("docs/architecture/API_REFERENCE.md", "src/InternalState.h:165-435", "src/InternalState.h:165-442"): "oversampleIndexForSnapshot",
    ("docs/architecture/API_REFERENCE.md", "src/PluginProcessor.h:24-631", "src/PluginProcessor.h:24-632"): "class AnamorphAudioProcessor",
    ("docs/architecture/API_REFERENCE.md", "src/dsp/AnamorphEngine.h:48-271", "src/dsp/AnamorphEngine.h:48-281"): "AnamorphEngine() = default",
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1538-2656", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/PluginProcessor.cpp:536-633", 'src/PluginProcessor.cpp:546-643'): "applyAutoGain",
    ("docs/architecture/PARAMETER_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:2216-2498", 'src/dsp/AnamorphEngine.cpp:2299-2581'): "blendDryWetSample",
    ("docs/architecture/PERFORMANCE_BUDGET.md", "src/PluginProcessor.cpp:275", 'src/PluginProcessor.cpp:449-451'): "ScopedNoDenormals",
    ("docs/architecture/PERFORMANCE_BUDGET.md", "src/PluginProcessor.cpp:304", 'src/PluginProcessor.cpp:449-451'): "ScopedNoDenormals",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:1538-2657", "src/dsp/AnamorphEngine.cpp:1602-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1538-2656", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::process",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:2332-2498", 'src/dsp/AnamorphEngine.cpp:2415-2581'): "matchGainSmooth",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:452-514", "src/dsp/AnamorphEngine.cpp:452-515"): "discreteDiffers",
    ("docs/architecture/design-decisions/ADR-0004-clickfree-transition-strategy.md", "src/dsp/AnamorphEngine.cpp:452-515", "src/dsp/AnamorphEngine.cpp:452-514"): "discreteDiffers",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.h:130-138", "src/dsp/AnamorphEngine.h:132-141"): "primeParameters",
    ("docs/architecture/design-decisions/ADR-0007-levelmatch-measure-predict.md", "src/dsp/AnamorphEngine.h:132-140", "src/dsp/AnamorphEngine.h:132-141"): "primeParameters",
    ("docs/architecture/design-decisions/ADR-0010-host-hidden-internalstate.md", "src/InternalState.h:13-539", "src/InternalState.h:13-546"): "class InternalState",
    ("docs/architecture/design-decisions/ADR-0024-preset-identity.md", "src/PluginProcessor.cpp:93-144", 'src/PluginProcessor.cpp:110-154'): "presets.onAboutToLoad",
    ("docs/architecture/design-decisions/ADR-0024-preset-identity.md", "src/PresetManager.cpp:24-84", "src/PresetManager.cpp:25-96"): "SoundAppliedGuard",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:109-115", 'src/PluginProcessor.cpp:110-125'): "presets.onSoundApplied",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2195-2210", 'src/PluginProcessor.cpp:2205-2312'): "endBulkApply",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2212-2253", 'src/PluginProcessor.cpp:2314-2359'): "AnamorphAudioProcessor::undo",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2255-2280", 'src/PluginProcessor.cpp:2361-2388'): "AnamorphAudioProcessor::redo",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2337-2360", 'src/PluginProcessor.cpp:2445-2469'): "abSwitchToAdopted",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.h:185", "src/PluginProcessor.h:183-186"): "readEngineSnapshot",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.h:186", "src/PluginProcessor.h:183-186"): "readEngineSnapshot",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.h:998-1035", 'src/PluginProcessor.h:1000-1063'): "~BulkApply",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PresetManager.cpp:64-84", "src/PresetManager.cpp:65-96"): "SoundAppliedGuard",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:691-814", 'src/dsp/AnamorphEngine.cpp:691-891'): "takeRequestWord",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.cpp:958-985", 'src/dsp/AnamorphEngine.cpp:1035-1062'): "primeSnapshot",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.h:132-175", "src/dsp/AnamorphEngine.h:132-177"): "setParametersFrom",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/dsp/AnamorphEngine.h:488-579", "src/dsp/AnamorphEngine.h:500-607"): "kReqDoneShift",
    ("docs/policies/DSP_POLICY.md", "src/dsp/AnamorphEngine.cpp:1850-2498", 'src/dsp/AnamorphEngine.cpp:1933-2581'): "applyInputConditioning",
    # Follow-up transitions from the second published Match review.
    ("docs/architecture/API_REFERENCE.md", "src/dsp/AnamorphEngine.h:48-283", "src/dsp/AnamorphEngine.h:48-281"): "getMatchPublication",
    ("docs/architecture/DSP_GRAPH_REFERENCE.md", "src/dsp/AnamorphEngine.cpp:1615-2739", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::processSlice",
    ("docs/architecture/REALTIME_SAFETY_AUDIT.md", "src/dsp/AnamorphEngine.cpp:1615-2740", "src/dsp/AnamorphEngine.cpp:1602-2740"): "AnamorphEngine::processSlice",
    ("docs/architecture/SIGNAL_FLOW.md", "src/dsp/AnamorphEngine.cpp:1615-2739", "src/dsp/AnamorphEngine.cpp:1615-2740"): "AnamorphEngine::processSlice",
    ("docs/architecture/design-decisions/ADR-0024-preset-identity.md", "src/PluginProcessor.cpp:94-146", "src/PluginProcessor.cpp:110-154"): "presets.onLoadFinished",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:110-117", "src/PluginProcessor.cpp:110-125"): "presets.onLoadFinished",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2197-2304", "src/PluginProcessor.cpp:2205-2312"): "endBulkApply",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2306-2350", "src/PluginProcessor.cpp:2314-2359"): "AnamorphAudioProcessor::undo",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2352-2378", "src/PluginProcessor.cpp:2361-2388"): "AnamorphAudioProcessor::redo",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.h:999-1062", "src/PluginProcessor.h:1000-1063"): "~BulkApply",
    # Nested preset settlement preserves the operation anchors across the new guard.
    ("docs/architecture/design-decisions/ADR-0024-preset-identity.md", "src/PresetManager.cpp:24-92", "src/PresetManager.cpp:25-96"): "SoundAppliedGuard",
    ("docs/architecture/design-decisions/ADR-0024-preset-identity.md", "src/PluginProcessor.cpp:94-151", "src/PluginProcessor.cpp:110-154"): "presets.onLoadFinished",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:2202-2310", "src/PluginProcessor.cpp:2205-2312"): "beginBulkApply",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.cpp:110-122", "src/PluginProcessor.cpp:110-125"): "presets.onLoadFinished",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PluginProcessor.h:1000-1064", "src/PluginProcessor.h:1000-1063"): "~BulkApply",
    ("docs/architecture/design-decisions/ADR-0057-a-bulk-swap-adopts-only-a-completely-applied-destination.md", "src/PresetManager.cpp:64-92", "src/PresetManager.cpp:65-96"): "SoundAppliedGuard",
    ("docs/architecture/LATENCY_MODEL.md", "src/dsp/AnamorphEngine.cpp:432-437", "src/dsp/AnamorphEngine.cpp:1306-1329"): "predictLatency",
    ("docs/architecture/LATENCY_MODEL.md", "src/dsp/AnamorphEngine.cpp:437-442", "src/dsp/AnamorphEngine.cpp:1306-1329"): "predictLatency",
    # Save Preset review evidence against the integrated base and previous push.
    ("docs/architecture/design-decisions/ADR-0022-juce-9.0.0-upgrade-sha-pin.md", "CMakeLists.txt:70-72, 89-96", "CMakeLists.txt:70-72, 84-96"): "resolving via FetchContent",
    ("docs/architecture/design-decisions/ADR-0026-juce-9.0.1-upgrade.md", "CMakeLists.txt:70-72, 89-96", "CMakeLists.txt:70-72, 84-96"): "resolving via FetchContent",
    ("docs/POSTMORTEMS.md", "src/PluginEditor.cpp:276", "src/PluginEditor.cpp:478-492"): "openGLContext.attachTo",
    ("docs/POSTMORTEMS.md", "src/PluginEditor.cpp:277", "src/PluginEditor.cpp:478-492"): "openGLContext.attachTo",
}

# Lines whose CONTENT is expected to change on its own schedule, keyed by the
# exact `(tracked path, line)` the citation names.
#
# WHY THIS EXISTS, and it was found the way these things are found: the first
# version bump after `CMakeLists.txt` came under this gate FAILED it. Six
# documents cite `CMakeLists.txt:14` -- the `project(Anamorph VERSION x.y.z ...)`
# line -- and its text changes by definition on every release, so the base
# comparison reports six drifted citations for a change that moved nothing. The
# release procedure this repository documents (`RELEASE_PROCESS.md` step 1) was
# therefore un-runnable while the gate was green on every other kind of change.
#
# WHY `DELIBERATE_REAIMS` CANNOT COVER IT. That table excuses a citation whose
# SPELLING changed, and `is_declared_reaim` returns False when the base and
# current spellings agree -- deliberately, so an entry cannot outlive its one
# transition. This is the opposite case: the spelling is right, unchanged, and
# will stay right; it is the cited LINE that was rewritten. There is no
# transition for an entry to outlive, which is also why the mechanism has to be
# separate rather than a loosened guard on the other one.
#
# WHAT IT COSTS, stated because it is not free. For a declared line the base
# comparison -- "does this still say what it said?" -- is REPLACED by a
# permanent content assertion: does the line still contain the stable token
# named here. On `CMakeLists.txt:14` that token is the part a citation is really
# about (`project(Anamorph VERSION`), and the part it is not about is exactly
# the version. So the gate stops watching the version and keeps watching that
# line 14 is still the project declaration. That is weaker than the base
# comparison and stronger than an exemption, and unlike an exemption it is
# checked on EVERY run by `verify_versioned_lines`, against the current file,
# with no base revision involved.
#
# THREE THINGS KEEP IT NARROW. It is keyed by one exact line, not a file and not
# a document, so it cannot spread. It applies only when the anchor did NOT move
# -- a re-aimed anchor still goes through the ordinary drift path and still
# needs a `DELIBERATE_REAIMS` declaration. And an entry whose token has gone
# missing is a hard failure, not a warning, so a line that stops being what it
# claims takes the build with it.
#
# ---------------------------------------------------------------------------
# AND A FOURTH, ADDED 2026-09-17 AFTER THE JUCE PIN EXPOSED THE GAP: THE VALUE
# THE TOKEN DELIBERATELY STOPS WATCHING MUST BE WATCHED BY SOMETHING ELSE, AND
# THE ENTRY HAS TO NAME WHAT.
#
# The defect, stated plainly, because it was real and it was ours: the entry for
# `CMakeLists.txt:70` names `ANAMORPH_JUCE_VERSION`, and that token is present at
# 9.0.1, at 9.0.2 and at every version after. The paragraph above already says
# what that costs -- "the gate stops watching the version" -- but for line 14 the
# cost was paid somewhere else and for the JUCE pin it was paid nowhere. A later
# bump to 9.0.3 would therefore leave `BUILD.md`, `DEPENDENCY_POLICY.md`,
# `TROUBLESHOOTING.md`, `COMPATIBILITY_MATRIX.md`, `THIRD_PARTY_LICENSES.md` and
# `HANDOVER.md` all still saying 9.0.2, with this gate green, because the only
# thing it was still asserting is that line 70 mentions a variable name.
#
# THE SECOND ELEMENT OF EACH VALUE IS THAT ANSWER. It is either:
#
#   * `GLOSS_GUARD` -- the value is watched by the document's OWN GLOSS. A
#     citation written `CMakeLists.txt:70-72` (`9.0.2`) is the author saying what
#     a reader should find there, and `verify_glossed_anchors` resolves it
#     against the CURRENT file on every run. Update the pin without updating the
#     document and the gloss stops resolving: that is exactly "documentation
#     still describing the previous version", detected. `verify_versioned_lines`
#     REFUSES an entry declaring this guard with no such gloss covering the line
#     (`versioned_line_claims` below), so the suppression cannot be added without
#     its compensating check -- which is the defect above, made unrepeatable.
#
#   * any other non-empty string -- the value is guarded ELSEWHERE, and the
#     string says where. Reported and counted on every run rather than accepted
#     silently, the same way `DELIBERATE_REAIMS` keeps its unverifiable entries
#     countable. A delegation nobody can see is how this gap opened.
#
# WHY THE GLOSS AND NOT A VERSION LITERAL IN THIS FILE. A literal here would be a
# second copy of a fact `CMakeLists.txt` already states, and it would have to be
# hand-edited on every routine bump -- the "arbitrary manual edit per dependency
# bump" that makes a gate something contributors route around. The gloss lives in
# the document that makes the claim, is derived from the source on every run, and
# a bump that updates the documents (which is the point of a bump) updates it as
# a side effect. Nothing in this script changes when JUCE moves.
#
# WHY NOT "every document citing this line must contain the live version". It is
# the obvious rule and it is wrong here: ADR-0022 and ADR-0026 both cite
# `CMakeLists.txt:70-72` and both CORRECTLY name 9.0.0 and 9.0.1, because a
# historical record of a past bump is not stale documentation. The gloss
# distinguishes them for free -- a record of the past does not claim the present,
# so it carries no gloss and is asked for nothing.
GLOSS_GUARD = "gloss"

# HOW A DOCUMENTATION CLAIM IS COMPARED WITH THE VALUE READ FROM THE SOURCE.
#
# ADDED 2026-09-18, and the defect that forced it was a false NEGATIVE in the
# guard this file added the day before: the claim was tested with `in`, so
# `9.0.2` "matched" a source reading `9.0.20`, and the guard was keyed to ONE
# line, so a pin whose VERSION was current and whose TAG was stale passed with
# nothing reported. Substring containment is not value equality, and one line's
# value is not another line's.
#
#   EXACT       string equality. `9.0.2` and `9.0.20` are different values, and
#               that is the whole point.
#   ABBREV_HEX  a git object id, which this repository's documents ABBREVIATE by
#               long-standing convention (`7278278…`). The claim must be
#               hexadecimal, at least `MIN_ABBREV` characters, and a PREFIX of
#               the source value. That is syntax normalisation, not value
#               weakening: a wrong object id is not a prefix of the right one,
#               and 7 characters is git's own default abbreviation.
EXACT = "exact"
ABBREV_HEX = "abbrev-hex"
MIN_ABBREV = 7


def source_value(path, line, token):
    """The value ASSIGNED on a declared line, read exactly — or None.

    One shape, deliberately: a CMake `set(TOKEN "value" ...)`, from which this
    takes the first double-quoted string AFTER the token. That is the assignment
    the pin actually is, and reading it here is what keeps the source
    authoritative — there is no copy of the version or the object id in this
    file, and a bump therefore edits nothing here.

    Returns None when the line is not an assignment of that token, which the
    caller reports rather than treats as "no claim needed".
    """
    try:
        lines = read(path).split("\n")
    except OSError:
        return None
    if not 1 <= line <= len(lines):
        return None
    text = lines[line - 1]
    at = text.find(token)
    if at < 0:
        return None
    m = re.search(r'"([^"]*)"', text[at + len(token):])
    return m.group(1) if m else None


def claim_matches(claim, value, compare):
    """Does a documentation claim name THIS value? No substring containment."""
    if not claim or value is None:
        return False
    if compare == EXACT:
        return claim == value
    if compare == ABBREV_HEX:
        low = claim.lower()
        return (len(low) >= MIN_ABBREV
                and all(c in "0123456789abcdef" for c in low)
                and value.lower().startswith(low))
    return False


def restated_ok(line_text, value):
    """Does a comment restate `value` as a WHOLE value, not as a prefix of one?

    `9.0.2` must not be satisfied by a line reading `9.0.20`, which is the same
    mistake one level down from `claim_matches`.
    """
    return re.search(rf"(?<![\w.]){re.escape(value)}(?![\w.])", line_text) is not None


VERSIONED_LINES = {
    # The project version's value is guarded by the RELEASE GATE, not by a gloss:
    # `release.yml:65-66` parses `project(Anamorph VERSION x.y.z ...)` out of this
    # exact line, `:115-118` refuses a tag that disagrees with it, and `:119-122`
    # refuses a tag whose version has no `## [x.y.z]` CHANGELOG section. A stale
    # version claim about line 14 therefore cannot reach a release.
    ("CMakeLists.txt", 14): ("project(Anamorph VERSION",
                             "release.yml:65-66, 115-122 (tag == project VERSION == CHANGELOG entry)",
                             None),
    # The JUCE pin, added 2026-09-17 by the 9.0.1 -> 9.0.2 bump (ADR-0054), for
    # exactly the reason line 14 is here: these two lines CARRY a version, so
    # every bump edits them, and thirteen documents cite the block by a span
    # whose endpoint lands on one of them. Without this the bump that is
    # supposed to be routine reports thirteen UNMAPPABLE citations that a human
    # must "re-aim by hand" onto the line numbers they already have -- and the
    # only spelling that would satisfy `DELIBERATE_REAIMS` is the one it
    # refuses, because a key naming the same spelling twice declares that
    # nothing moved. (This paragraph originally declared only the two lines an
    # anchor ENDS on and said :71 needed none, "because it is compared by no
    # endpoint". True about the DRIFT comparison and exactly the blind spot the
    # next paragraph closes: a line nothing compares is a line nothing checks.)
    # THE PIN IS TWO INDEPENDENTLY ASSERTED VALUES, AND EACH IS GUARDED ON ITS
    # OWN LINE (2026-09-18). One gloss on a span covering both used to pay for
    # both, so a bump that moved the version and the object id together, with a
    # document that updated only the version, passed. `:70` and `:71` are now
    # separate entries with separate comparisons, and a document asserting the
    # current pin has to make BOTH claims.
    #
    # `:67` is the odd one and is modelled as what it is: a COMMENT that restates
    # `:70`'s version. It asserts no value of its own, so it carries no claim
    # requirement — but the restatement is checked against `:70`'s extracted
    # value, so the comment cannot go stale silently either.
    ("CMakeLists.txt", 67): ("pinned by the tag's IMMUTABLE commit SHA",
                             ("restates", ("CMakeLists.txt", 70)), None),
    ("CMakeLists.txt", 70): ("ANAMORPH_JUCE_VERSION", GLOSS_GUARD, EXACT),
    ("CMakeLists.txt", 71): ("ANAMORPH_JUCE_TAG", GLOSS_GUARD, ABBREV_HEX),
}


def anchor_still_right(tracked, base_src, now_src, a, b, a2, b2):
    """Is this citation still pointing at what it pointed at? ONE decision.

    BOTH check paths ask this question and they used to answer it separately.
    The paired path (base and current spell the citation the same number of
    times) grew the `VERSIONED_LINES` substitution; the count-mismatch path --
    reached when a document changes HOW MANY times it cites a file -- kept a
    bare text comparison, so a version bump landing in the same change set as a
    new citation of `CMakeLists.txt` reported line 14 as drifted and re-blocked
    the release the substitution exists to unblock. Reproduced before the fix:
    one added citation in `RELEASE_PROCESS.md` turned `--check` red with
    "UNMAPPABLE CMakeLists.txt:14".

    The two paths differ only in what they compare against: the count-mismatch
    path reaches citations whose SPELLING is unchanged, so it passes `a2 == a`.
    Everything else -- including which lines are allowed to change content -- is
    the same question and is now answered in one place, which is the property
    that stops the two drifting apart again.

    A `VERSIONED_LINES` entry substitutes "still contains its stable token" for
    the base comparison, and only for an anchor that did NOT move; a re-aimed
    anchor falls through to the ordinary drift path and still needs a
    `DELIBERATE_REAIMS` declaration.
    """
    if a < 1 or a2 < 1 or (b is None) != (b2 is None):
        return False
    if b is not None and (b < a or b2 < a2 or b - a != b2 - a2):
        return False
    count = 1 if b is None else b - a + 1
    for offset in range(count):
        lo, hi = a + offset, a2 + offset
        old_line = line_of(base_src[tracked], lo)
        new_line = line_of(now_src[tracked], hi)
        if old_line is None or new_line is None:
            return False
        if lo == hi and (tracked, lo) in VERSIONED_LINES:
            # [0] is the token; [1] is the guard that watches the value the token
            # deliberately does not, [2] how a claim about it is compared. Both
            # are verified by `verify_versioned_lines`.
            if VERSIONED_LINES[(tracked, lo)][0] in new_line:
                continue
            return False
        if old_line != new_line:
            return False
    return True


def gloss_match(text, span):
    """Match the existing gloss grammar immediately after a citation."""
    return GLOSS.match(text[span[1]:span[1] + 200])


def gloss_after(text, span):
    """The gloss a citation carries, or None. ONE spelling of the extraction.

    Both the pairing side (`versioned_line_claims`) and the per-citation side
    (`glossed_problems_in`) need the same parenthetical, and a second spelling of
    it is a second set of citation semantics waiting to disagree with the first.
    """
    m = gloss_match(text, span)
    return (m.group(1) or m.group(2)) if m else None


def guarded_claim_targets(tracked, anchors):
    """The `GLOSS_GUARD` lines this citation's anchors COVER, with live values.

    `[(line, token, value, compare), ...]`, empty for a citation that touches no
    guarded line. It is the join between "which suppression is live here" and
    "what is this document claiming", and it exists so that BOTH sides of the
    guard ask it the same way.

    ADDED 2026-09-18 for a false negative that survived the previous round: the
    pairing side already compared exactly, but it only ever asked whether SOME
    document named the live value, and the per-citation side
    (`glossed_problems_in`) still resolved a gloss by substring containment
    against the cited lines. So one updated document supplied the watcher while
    another current-pin document kept a stale claim -- `9.0.2` against a source
    reading `9.0.20`, which containment calls a match -- and the tree was green
    with documentation that was wrong. Existence of a watcher is not correctness
    of a claim, and this function is what lets both be required.
    """
    out = []
    for (path, line), (token, guard, compare) in VERSIONED_LINES.items():
        if path != tracked or guard != GLOSS_GUARD:
            continue
        if any(lo <= line <= (hi if hi else lo) for lo, hi in anchors):
            out.append((line, token, source_value(path, line, token), compare))
    return sorted(out)


def versioned_line_claims():
    """Which glossed citations WATCH the value on each `GLOSS_GUARD` line.

    `{(path, line): [(doc, anchor, gloss), ...]}`, one key per gloss-guarded
    entry, and an EMPTY list is the finding -- it means the suppression is
    unpaired and nothing would notice that line's value changing.

    A gloss only counts when it is VALUE-BEARING, which is two conditions and
    both are needed:

      * the citation's anchor COVERS the declared line, so it is a claim about
        the line whose comparison was switched off, not about a neighbour that
        happens to share the span; and
      * the gloss EQUALS the value assigned on that line, under the entry's own
        comparison (`claim_matches`). Equality, not containment: the predicate
        used to be `gloss in line_text and gloss not in token`, under which
        `9.0.2` "matched" a source reading `9.0.20`, and a claim about the
        version paid for the object id on the next line. Both are false
        negatives in a guard whose only job is to catch a stale claim.
        `(`ANAMORPH_JUCE_VERSION`)` is still refused, now for the plain reason
        that a variable name is not the value assigned to it.

    EXISTENCE, NOT CORRECTNESS -- and the difference is a finding, not a nuance.
    This function answers "is this line watched by someone", which is what makes
    an unpaired suppression visible. It cannot answer "is each document right",
    because a document with a stale claim simply does not appear in the list, and
    a second, updated document puts something there anyway. That is exactly how a
    stale pin document survived a green run until 2026-09-18. The per-citation
    half lives in `glossed_problems_in`, over the same `guarded_claim_targets`
    join, so the two ask their different questions with one set of semantics.

    READS THE CURRENT TREE ONLY, no base revision, like its two siblings.
    """
    claims = {(path, line): []
              for (path, line), (_token, guard, _cmp) in VERSIONED_LINES.items()
              if guard == GLOSS_GUARD}
    for doc in GLOSS_CHECKED_DOCS:
        try:
            text = read(doc)
        except OSError:
            continue
        for whole, tracked, span, anchors in citations(text):
            gloss = gloss_after(text, span)
            if gloss is None:
                continue
            for line, _token, value, compare in guarded_claim_targets(tracked, anchors):
                if claim_matches(gloss, value, compare):
                    claims[(tracked, line)].append((doc, whole, gloss))
    return claims


def delegated_versioned_lines():
    """The entries whose value is guarded somewhere other than a gloss.

    Returned so the run can PRINT them. A delegation that nobody reads is
    indistinguishable from no guard at all, which is how the JUCE pin's value
    went unwatched for a whole round.
    """
    def spell(guard):
        if isinstance(guard, tuple) and guard and guard[0] == "restates":
            other = guard[1]
            return f"it restates {other[0]}:{other[1]}, which carries the guard"
        return guard

    return sorted((path, line, spell(guard))
                  for (path, line), (_token, guard, _cmp) in VERSIONED_LINES.items()
                  if guard != GLOSS_GUARD)


def verify_versioned_lines():
    """Every declared line still contains its token, AND its value is still
    watched by whatever the entry says watches it.

    The sibling of `verify_reaim_targets` and built from the same parts, for the
    same reason: a declaration that turns a comparison off is only safe while
    something else says it still names what it claims to name.

    THE SECOND HALF WAS ADDED 2026-09-17 and is the whole of the fix for a real
    defect: the token half alone is version-INDEPENDENT by construction -- that
    is what makes a bump stop failing -- so on its own it lets documentation keep
    claiming the previous version with this gate green. An entry declaring
    `GLOSS_GUARD` with no value-bearing gloss covering its line is reported here
    exactly like a token that has gone missing, and for the same reason: the
    suppression is live and nothing is compensating for it.
    """
    problems = []
    claims = versioned_line_claims()
    for (path, line), (token, guard, compare) in sorted(VERSIONED_LINES.items()):
        try:
            text = read(path)
        except OSError as exc:
            problems.append((path, line, token, f"the file could not be read ({exc.strerror})"))
            continue
        lines = text.split("\n")
        if line < 1 or line > len(lines):
            problems.append((path, line, token, f"the file has only {len(lines)} lines"))
            continue
        if token not in lines[line - 1]:
            problems.append((path, line, token,
                             f"the line reads: {lines[line - 1].strip()[:70]!r}"))
            continue

        # A RESTATING LINE asserts no value of its own, so it needs no claim --
        # but it must still agree with the line it restates, as a WHOLE value.
        if isinstance(guard, tuple) and guard and guard[0] == "restates":
            other = guard[1]
            other_entry = VERSIONED_LINES.get(other)
            if other_entry is None:
                problems.append((path, line, token,
                                 f"it restates {other[0]}:{other[1]}, which is not declared"))
                continue
            value = source_value(other[0], other[1], other_entry[0])
            if value is None:
                problems.append((path, line, token,
                                 f"{other[0]}:{other[1]} assigns no readable value to "
                                 f"{other_entry[0]!r}, so the restatement cannot be checked"))
            elif not restated_ok(lines[line - 1], value):
                problems.append((path, line, token,
                                 f"it restates {other[0]}:{other[1]}, which now assigns "
                                 f"{value!r} — this line does not say that"))
            continue

        if guard != GLOSS_GUARD:
            continue

        value = source_value(path, line, token)
        if value is None:
            problems.append((path, line, token,
                             "the line assigns no readable value, so no claim about it can be "
                             "compared — a gloss-guarded entry must name an assignment"))
            continue
        if not claims.get((path, line)):
            problems.append((path, line, token,
                             f"UNPAIRED SUPPRESSION — the source assigns {value!r}, and no "
                             f"glossed citation in GLOSS_CHECKED_DOCS covering this line names "
                             f"that value under {compare} comparison. Either no document asserts "
                             f"it, or the ones that do are STALE"))
    return problems


# Documents whose GLOSSED citations are checked against the text they name.
#
# BESIDE `DELIBERATE_REAIMS` ON PURPOSE: that table turns a check OFF for one
# anchor, this one turns a check ON for a document, and the two belong where a
# reader meets them together.
#
# IT NAMES DOCUMENTS, NOT ANCHORS, and that is the whole reason it is safe to
# keep. An anchor-keyed table would hold a copy of the line number `--fix`
# rewrites -- the disease built into the cure, and not hypothetically:
# `invalidated_reaims` below exists because exactly that happened twice in one
# change set. A document name cannot go stale when code moves.
#
# WHY THESE EIGHT. They are the architecture set -- the documents whose evidence
# lines a reader follows to check a claim about the system rather than about a
# procedure. They carry 43 glossed citations between them, and the tree is clean.
# THE MEASUREMENT THAT PUT THEM HERE, over the seven listed when this was written:
# 20 glossed citations, 5 firing, all 5 genuine defects, 0 false positives -- and
# those 5 were corrected in the same change set, which is why the count of firing
# anchors is 0 now and says nothing about whether the check works.
# Repo-wide the same extraction fires 10 times, 9
# genuine and 1 false -- `RELEASE_PROCESS.md:45` cites `CMakeLists.txt:14`
# (`project VERSION`), a prose gloss that happens to be backticked. That one
# false positive is the reason this is an opt-in tuple and not the whole scan:
# the noise rate is a property of how a given document writes its parentheticals,
# so a document joins this list when someone has read its citations.
#
# `SIGNAL_FLOW.md` JOINED ON 2026-08-22, and how it got here is the argument for
# the whole mechanism. It carried two qualified anchors and 33 BARE ones, all
# invisible for the reason bare anchors always are -- `CITATION` requires a path --
# in the document that records DSP signal order, a `CLAUDE.md` hard-stop class.
# Sixteen of them sat inside an ASCII diagram where a full path would have
# destroyed the alignment the diagram exists for, so the numbers moved OUT of the
# diagram into a table beside it and came back qualified: 40 anchors the gate can
# see, 23 of them glossed and content-checked. The diagram kept the order and the
# symbol, which is what it is for and what does not rot.
#
# SIX MORE JOINED ON 2026-09-17, and for a different reason from the first eight:
# not "a reader follows these lines to check a claim about the system" but "these
# are the documents that ASSERT THE CURRENT DEPENDENCY PIN". They are the other
# half of `VERSIONED_LINES`' gloss guard -- the suppression on `CMakeLists.txt:70`
# stops the gate watching the JUCE version, and a gloss in each of these is what
# picks it back up. Without them the guard has nowhere to live.
#
# THE ADMISSION MEASUREMENT, run before adding them, because the comment above
# says the noise rate is a property of how a document writes its parentheticals
# and must be read rather than assumed: across all six, 63 citations, exactly 1
# already glossed (`BUILD.md` -> `CMakeLists.txt:1` (`cmake_minimum_required(VERSION 3.22)`)),
# and 0 firing. So admitting them costs no false positive today and the only
# claims they make are the ones added deliberately with this change.
#
# RE-MEASURED 2026-09-18, after each of the six gained a second claim (the object
# id, which used to ride on the version's gloss and is now asserted on its own
# line): 54 citations, 14 glossed, 0 firing. Still no false positive.
#
# AND MEASURED AGAIN the same day, when the per-citation comparison on a guarded
# line stopped being containment -- the change that can only ADD findings, so the
# number that matters is how many it adds to a correct tree. Across all fourteen
# documents: 166 citations, 60 glossed, 13 of them landing on a guarded line and
# therefore compared by value, 0 firing. The other 47 glosses are ordinary symbol
# claims and keep the containment test, which is the right one for them.
# ADR-0006 joins for the two directly reviewed serial-chain call-site claims.
GLOSS_CHECKED_DOCS = (
    "docs/architecture/ARCHITECTURE.md",
    "docs/architecture/LATENCY_MODEL.md",
    "docs/architecture/PARAMETER_REFERENCE.md",
    "docs/architecture/PARAMETER_REGISTRY.md",
    "docs/architecture/SERIALIZATION_REGISTRY.md",
    "docs/architecture/SIGNAL_FLOW.md",
    "docs/architecture/STATE_SERIALIZATION.md",
    "docs/architecture/THREAD_MODEL.md",
    "docs/architecture/design-decisions/ADR-0006-strict-serial-signal-chain.md",
    # The dependency-pin set (2026-09-17, ADR-0054).
    "THIRD_PARTY_LICENSES.md",
    "docs/HANDOVER.md",
    "docs/architecture/COMPATIBILITY_MATRIX.md",
    "docs/policies/DEPENDENCY_POLICY.md",
    "docs/procedures/BUILD.md",
    "docs/procedures/TROUBLESHOOTING.md",
)



def reaim_target_text(whole):
    """The source lines a declared anchor actually points at, joined.

    `whole` is the anchor as the document spells it (`path:12, 30-40`), so this
    resolves exactly what a reader following the reference would land on --
    which is the thing the declaration is making a claim about.
    """
    m = CITATION.match(whole)
    if m is None:
        return None
    path = m.group("path")
    try:
        lines = read(path).split("\n")
    except OSError:
        return None
    picked = []
    for a, b in ANCHOR.findall(m.group("anchors")):
        lo = int(a)
        hi = int(b) if b else lo
        for n in range(lo, hi + 1):
            if 1 <= n <= len(lines):
                picked.append(lines[n - 1])
    return "\n".join(picked)


def reaim_stops_the_run(problems, fixing: bool) -> bool:
    """Is a misaimed declaration fatal HERE, or reported and carried past?

    This is the whole of the repair-mode / verification-mode distinction, kept
    as one testable expression because the shape of the bug it encodes is a
    one-character regression: an unconditional `return 2`.

    `--check` VERIFIES, so it stops -- a declaration switches the drift check
    OFF for its anchor, and a wrong one is invisible in every other way. The CI
    step runs `--check`, so that is where the release-blocking failure lives.

    `--fix` REPAIRS, so it must NOT stop. Declared anchors drift for the most
    ordinary of reasons -- two of them are single lines in `build.yml`, so any
    insertion above one moves them -- and stopping the whole run over that left
    the operator a "could not run" and no automated way out for the OTHER
    documents, whose drift `--fix` repairs perfectly well. Measured on a worktree
    at 33333fe: one line inserted into `build.yml` misaimed three declared
    entries, two of them single-line anchors, and `--fix` exited 2 having
    rewritten nothing at all; carrying past it re-anchors the unrelated drift and
    still exits 2, because `fix_exit_code` below keeps the run failing.

    WHAT IT DOES NOT DO, stated because the first version of this comment claimed
    otherwise: `--fix` cannot re-anchor the misaimed anchor ITSELF while its
    declaration is live, because `is_declared_reaim` excuses exactly that anchor
    from the comparison. The replacement spelling is computed only for a
    declaration whose base and current spellings already agree. So the value here
    is the rest of the run, not the anchor that caused it -- and the document
    that OWNS a misaimed declaration is skipped entirely, see the interlock in
    the rewrite branch below.
    """
    return bool(problems) and not fixing


def fix_exit_code(unmappable: int, reaim_problems, gloss_problems=()) -> int:
    """`--fix` exits non-zero when it leaves work behind -- including a misaimed
    declaration it CANNOT repair, because a declaration lives in this script and
    no rewrite of a document reaches it. Letting `--fix` proceed past one must
    not turn into `--fix` reporting success over one.

    Remaining gloss problems are checked after repair: a moved source line may
    have caused the initial warning, while an actually wrong claim stays fatal."""
    return 2 if (unmappable or reaim_problems or gloss_problems) else 0


def verify_reaim_targets():
    """Check every declared re-aim still lands on what it claims to.

    WHY THIS EXISTS. A `DELIBERATE_REAIMS` entry switches the drift comparison
    OFF for one anchor -- that is its whole function, and it has to be, because
    a deliberate re-aim is textually indistinguishable from drift. The cost was
    that nothing then checked the aim at all: the tool printed "verify the aim by
    hand, not by this tool" and moved on, and section 9 only asserted the
    declared STRING appeared somewhere in its document. Four anchors were
    declared in one round with line numbers computed before the file settled;
    all four pointed at unrelated lines, and all four were green, because the
    declaration is exactly what stopped anyone looking.

    So a declaration now carries what the reader is supposed to FIND there, and
    that claim is checked on every run against the current file. It is a
    substring rather than a range comparison on purpose: the aim is "this
    reference identifies the codesign calls", not "these are bytes 3-40", and a
    substring survives the reformatting that line numbers do not.

    An entry may declare `""` when there is genuinely no stable token to name --
    a single line of ordinary code. That is reported, not silently accepted, so
    the unverifiable ones stay countable.
    """
    problems, unverifiable = [], []
    # THE CURRENT SPELLING IS THE ONE RESOLVED. The base spelling in the key
    # names a revision this tree is not; resolving it here would fail every
    # well-formed declaration, since a re-aim exists precisely because the two
    # differ.
    for (doc, _whole_base, whole), expect in sorted(DELIBERATE_REAIMS.items()):
        if not expect:
            unverifiable.append((doc, whole))
            continue
        target = reaim_target_text(whole)
        if target is None:
            problems.append((doc, whole, expect, "the cited file could not be read"))
        elif expect not in target:
            first = target.split("\n")[0].strip()[:70]
            problems.append((doc, whole, expect,
                             f"the cited lines start with: {first!r}"))
    return problems, unverifiable


def verify_glossed_anchors():
    """Check every GLOSSED citation in an opted-in document lands on what it names.

    The sibling of `verify_reaim_targets`, and deliberately built from the same
    parts: the same `reaim_target_text` resolver, the same
    `(doc, whole, expect, why)` problem tuple, the same "reads no base revision"
    property. The difference is where the expectation comes from -- a declaration
    in this file for that one, the DOCUMENT'S OWN PROSE for this one.

    WHY THE DOCUMENT'S PROSE IS THE RIGHT SOURCE. An expectation written here
    would be a second copy of a claim the document already makes, and the two
    would drift from each other exactly as documents drift from code. The
    parenthetical is not restating the anchor; it is the author saying what a
    reader should find there. Reading it costs nothing and asserts precisely the
    thing the line number is for.

    THE `::` FALLBACK IS REQUIRED, not a convenience. A gloss written as a
    qualified name (`StateSet::isValid`) will not appear in the source, which
    spells only the last component at the definition site -- measured on three
    citations, all of which fired falsely without this and none of which is
    wrong. Testing the full gloss OR its last `::` component removed all three
    and cost no true positive.

    IT WEAKENS THE CLAIM AND THAT IS SAID OUT LOUD: this proves the token is
    somewhere in the cited span, not that the span is the right span. On a wide
    anchor that is a weak claim. It is still strictly stronger than the nothing
    that was there before, and it is the strongest claim available without
    turning a substring test into a parser.

    EXCEPT ON A GUARDED LINE, WHERE THE WEAK FORM IS NOT GOOD ENOUGH (2026-09-18).
    A gloss covering a `GLOSS_GUARD` line is a claim about a value the gate is
    deliberately no longer comparing, and containment accepts a stale one:
    `9.0.2` IS somewhere in a source reading `9.0.20`, as is any truncated or
    interior piece of an object id. `glossed_problems_in` therefore compares
    those glosses with the entry's own matcher against the value the line
    assigns. The line-level check next door (`verify_versioned_lines`) asks a
    DIFFERENT question -- does anything still watch this line at all -- and
    neither answer substitutes for the other: with two documents citing the pin,
    the updated one supplied the watcher while the stale one resolved by
    containment, and the run was green with documentation that was wrong.
    """
    problems = []
    for doc in GLOSS_CHECKED_DOCS:
        # `read()` returns the contents or RAISES -- it has no None path, so the
        # guard this replaced was dead and a document deleted from the tree while
        # still listed here would have come out as an uncaught traceback rather
        # than as a finding. Caught the way `reaim_target_text` catches it, and
        # reported in the same 4-tuple every other problem here uses.
        try:
            text = read(doc)
        except OSError as exc:
            problems.append((doc, "-", "-", f"the document could not be read ({exc.strerror})"))
            continue
        problems += glossed_problems_in(doc, text)
    return problems


def glossed_problems_in(doc, text):
    """The per-document half, split out so the self-test can drive it.

    Taking the TEXT rather than reading it is what lets section 8e exercise both
    directions on synthetic input, the way every other section here does. A
    self-test that could only run over the real tree would go quiet the day the
    tree is clean -- which is the state this check is supposed to hold it in, so
    that is exactly when it would stop proving anything.
    """
    problems = []
    for whole, tracked, span, anchors in citations(text):
        expect = gloss_after(text, span)
        if expect is None:
            continue

        # A GLOSS THAT COVERS A GUARDED LINE IS A CLAIM ABOUT THAT LINE'S VALUE,
        # and is compared as one -- by the entry's own matcher, against the value
        # the line ASSIGNS, not by containment against the cited text.
        #
        # Containment is right for the ordinary case below (is this token
        # somewhere in the span the anchor names) and WRONG here, which is the
        # 2026-09-18 finding: with the source reading `9.0.20`, a document
        # claiming `9.0.2` "resolved", so a second, updated document could supply
        # the line's watcher while this one stayed stale and the run went green.
        # The same hole swallowed a truncated or interior piece of an object id.
        # Existence of a watcher somewhere is not correctness of a claim here.
        #
        # A citation spanning BOTH guarded lines carries one gloss and cannot
        # name two values, so the requirement is that it match one of the lines
        # it covers -- and a stale claim matches neither, which is the case that
        # has to fail.
        targets = guarded_claim_targets(tracked, anchors)
        if targets:
            if any(claim_matches(expect, value, compare)
                   for _line, _token, value, compare in targets):
                continue
            problems.append((doc, whole, expect, "; ".join(
                f"{tracked}:{line} assigns {value!r} to {token}"
                + (f" (compared {compare})" if compare else "")
                for line, token, value, compare in targets)))
            continue

        target = reaim_target_text(whole)
        if target is None:
            problems.append((doc, whole, expect, "the cited file could not be read"))
            continue
        tail = expect.rsplit("::", 1)[-1]
        if expect in target or tail in target:
            continue
        first = target.split("\n")[0].strip()[:70]
        problems.append((doc, whole, expect,
                         f"the cited lines start with: {first!r}"))
    return problems


def is_declared_reaim(doc, whole_base, whole_cur):
    """Does a declaration excuse this citation's mismatch?

    THE DECLARATION NAMES A TRANSITION, so this is one lookup of the pair. A
    declaration written for `A -> B` excuses `A -> B` and nothing else: not
    `B -> C`, not `C -> B`, not the same anchor moving again next year for an
    unrelated reason.

    WHY THAT IS THE RULE AND NOT "either spelling is declared", which is what
    this function did until 2026-08-30. Keying on one spelling and matching it
    against either side made the entry a permanent exemption for its ANCHOR. Once
    the base revision caught up and carried the declared spelling, every
    subsequent movement of that anchor arrived as `declared -> something new` and
    was excused by an entry written for a transition that had already merged.
    Reproduced on the live table before the change (see the header): a 270-line
    declared span was still excusing movements years after its own transition,
    and the aim-check could not see it because the token had not left the span.

    The `base == current` refusal is kept even though a well-formed transition
    key can no longer trip it. A key naming one spelling twice would be a
    declaration that nothing moved, which is not a re-aim but ordinary drift, and
    the cheapest place to say so is here rather than in review.
    """
    if whole_base == whole_cur:
        return False
    if not whole_base or not whole_cur:
        return False
    return (doc, whole_base, whole_cur) in DELIBERATE_REAIMS


def invalidated_reaims(doc, text, rewritten, edits):
    """Which DELIBERATE_REAIMS entries for `doc` this rewrite is about to kill.

    Returns [(declared spelling, suggested replacement or None)].

    A declaration is a claim about a SPELLING, and a re-anchor can invalidate it:
    the anchor an entry names drifts for an unrelated reason -- an edit to the
    CITED file -- `--fix` re-anchors it correctly, and the entry is left naming a
    string the document no longer contains. Section 9 of the self-test calls that
    a defect and fails on it, correctly. The problem is WHERE it fires: in CI,
    minutes later, in another job, saying only that an entry is dead -- while the
    tool that killed it knows the replacement.

    Observed twice in one change set (2026-08-18), from edits to
    `run-pluginval.sh` and `CMakeLists.txt`.

    The replacement is matched by SPAN, not by index and not by tracked path.
    Both weaker forms were tried and both suggest the wrong string:

      * by index -- `edits` is in span order and has no positional relationship
        to the sorted declaration list at all;
      * by tracked path -- correct only while a document rewrites that path
        ONCE. `docs/procedures/BUILD.md` carries two `CMakeLists.txt` anchors,
        and the path form confidently offered the first one's replacement for
        the second. Caught by this warning firing on real drift the same day it
        was added, which is the argument for the warning as much as for the fix.

    The span is exact: the declared spelling occupies a known offset range in
    `text`, and the edit that replaced it is the one whose own range overlaps it.

    EVERY occurrence is tried, not just the first. A document may spell the same
    anchor twice -- `check-citations` itself records that case ("spelled 2x in
    this document; all move together") -- and a rewrite can touch the second
    while leaving the first alone. Stopping at `text.index(whole)` then found no
    overlapping edit and printed the warning with no replacement, which is the
    one thing this warning exists to provide. Weaker than suggesting the wrong
    string, but the guarantee is supposed to be unconditional.
    """
    out = []
    # The CURRENT spelling of each of this document's declared transitions --
    # the one the document actually contains and the rewrite can therefore
    # invalidate.
    for whole in sorted(cur for (d, _base, cur) in DELIBERATE_REAIMS if d == doc):
        if whole not in text or whole in rewritten:
            continue
        replacement = None
        at = text.find(whole)
        while at != -1 and replacement is None:
            end = at + len(whole)
            replacement = next((new for (a, b, new) in edits if a < end and at < b), None)
            at = text.find(whole, at + 1)
        out.append((whole, replacement))
    return out


def classify(prefix, path):
    """The tracked path this citation names, or None if it is not ours.

    A citation qualified by anything — another checkout, or a pinned revision
    such as `7686204:` — is NOT about this working tree's current line numbers,
    and rewriting it is destroying evidence rather than maintaining it. That is
    not a hypothetical: it happened, to 27 anchors across `DESIGN.md`, five ADRs
    and `OPEN_QUESTIONS.md`, including the ADR-0016 table whose heading says in
    as many words that it was read from the pre-change tree.

    Requiring the path to be `TRACKED` verbatim is what makes an explicit
    foreign-root test unnecessary: a path from another checkout does not match
    this repository's own layout, so it is declined for the same reason a typo
    would be — this tool only ever rewrites the files listed in `TRACKED`, and
    nothing else in the repository or outside it.
    """
    if prefix:
        return None
    if path.startswith(("/", "\\")):
        return None
    norm = path.replace("\\", "/")
    return norm if norm in TRACKED else None


def filesystem_path(path):
    """Pass UTF-8 Git paths to POSIX even under an ASCII filesystem locale."""
    value = os.fspath(path)
    if os.name == "nt" or isinstance(value, bytes):
        return value
    return os.fsdecode(value.encode("utf-8", errors="surrogateescape"))


def git_process(*arguments, env=None, cwd=None):
    """Capture bytes; callers convert Git paths, not native temporary paths."""
    return subprocess.run(["git", *arguments],
                          capture_output=True, env=env, cwd=cwd)


def fixture_environment(inherited):
    """Isolate self-test children without changing the caller's environment."""
    environment = {key: value for key, value in inherited.items()
                   if not key.startswith("GIT_") and key not in
                   ("PYTHONPATH", "PYTHONHOME", "ANAMORPH_CITATION_ASCII_DEFAULT",
                    "ANAMORPH_CITATION_GIT_FAULT", "ANAMORPH_CITATION_GIT_TRACE")}
    environment["GIT_CONFIG_NOSYSTEM"] = "1"
    environment["GIT_CONFIG_GLOBAL"] = os.devnull
    environment["PYTHONIOENCODING"] = "utf-8:strict"
    return environment


def git_bytes(result):
    if result.returncode:
        # Diagnostics are not repository content. Preserve unknown bytes as
        # explicit escapes rather than replacing them or guessing a locale.
        diagnostic = result.stderr.decode("utf-8", errors="backslashreplace")
        raise subprocess.CalledProcessError(result.returncode, result.args,
                                            output=result.stdout, stderr=diagnostic)
    return result.stdout


def decode_git_text(payload):
    """Strict UTF-8 with the universal-newline behavior of text-mode pipes."""
    return payload.decode("utf-8", errors="strict").replace("\r\n", "\n").replace("\r", "\n")


def git_text(*arguments, env=None):
    return decode_git_text(git_bytes(git_process(*arguments, env=env)))


def has_bare_cr(payload):
    return b"\r" in payload.replace(b"\r\n", b"")


def git_show(ref, path, *, with_newline_kind=False, env=None):
    r = git_process("show", filesystem_path(f"{ref}:{path}"), env=env)
    if r.returncode == 0:
        lines = decode_git_text(r.stdout).split("\n")
        return (lines, has_bare_cr(r.stdout)) if with_newline_kind else lines
    # A newly added path has no baseline. Do not mistake a bad revision or a
    # failed read of an existing path for that normal case.
    # Inherited pathspec modes can reinterpret magic or conflict with each
    # other. Isolate only these modes for this exact, literal lookup.
    pathspec_env = dict(os.environ if env is None else env)
    for key in ("GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS",
                "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS"):
        pathspec_env.pop(key, None)
    pathspec_env["GIT_LITERAL_PATHSPECS"] = "1"
    paths = git_bytes(git_process("ls-tree", "-z", "--full-tree", "--name-only",
                                  ref, "--", filesystem_path(path), env=pathspec_env))
    if path.encode("utf-8", errors="surrogateescape") in paths.split(b"\0"):
        git_bytes(r)
    return None


def checked_file_path(path):
    """Reject links and non-regular selected files, including parent links.

    This check prevents accidental traversal of a static tree. It is not a
    defense against concurrent replacement between the check and the open.
    """
    value = os.fspath(path)
    if not os.path.isabs(value):
        value = filesystem_path(value)
    root = os.getcwd()
    target = os.path.abspath(value)
    try:
        inside = os.path.commonpath((root, target)) == root
    except ValueError:
        inside = False
    if not inside:
        raise OSError(errno.EPERM, "selected path is outside the repository", value)
    current = root
    parts = os.path.relpath(target, root).split(os.sep)
    for index, part in enumerate(parts):
        current = os.path.join(current, part)
        info = os.lstat(current)
        reparse = getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        if stat.S_ISLNK(info.st_mode) or reparse:
            raise OSError(errno.ELOOP, "selected path traverses a link", value)
        if index < len(parts) - 1:
            if not stat.S_ISDIR(info.st_mode):
                raise OSError(errno.ENOTDIR, "selected parent is not a directory", value)
        elif not stat.S_ISREG(info.st_mode):
            raise OSError(errno.EINVAL, "selected path is not a regular file", value)
    return target


def read_bytes(path):
    with open(checked_file_path(path), "rb") as fh:
        return fh.read()


def read(path):
    return decode_git_text(read_bytes(path))


def copy_fixture_sources(destination, names, *, source_root=None):
    """Copy only safely opened working-tree files into an isolated fixture."""
    source_root = Path(source_root or os.getcwd())
    for name in sorted(names):
        try:
            content = read_bytes(str(source_root / name))
        except FileNotFoundError:
            continue
        target = Path(destination) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)


def line_of(lines, n):
    return lines[n - 1] if lines is not None and 1 <= n <= len(lines) else None


# A cross-product ATTRIBUTION line, which `ADR-0009` mandates in exactly this
# spelling at the head of every adapted file. It carries an anchor into the
# SIBLING product spelled with a path this repository also owns:
#
#     // Provenance (ADR-0009): adapted from <the sibling product> src/gui/LookAndFeel.cpp:1-912 @ <sha>.
#
# The ownership test cannot see the difference. `<prefix>` catches a `rev:`
# qualifier and the lookbehind catches a path glued to another token, but here
# the product name is a separate word followed by a space, so the citation
# classifies as OURS and a re-anchor would rewrite the sibling's line range using
# THIS tree's code movement — the exact corruption this file's header says is the
# one it must never commit. Harmless while only `docs/` was scanned, and live the
# moment source files joined the scan, which is why the two changes are one
# change.
PROVENANCE_MARKER = "Provenance (ADR-0009)"


def citations(text):
    """(whole matched string, tracked path, span, [(start, end|None), ...])"""
    out = []
    # Byte offsets of every provenance BLOCK, so a match can be tested against
    # the block it sits in without re-splitting the text per match.
    #
    # THE BLOCK, NOT THE LINE, and the difference is a live corruption hazard
    # rather than tidiness. This exclusion was line-scoped, which happens to
    # cover `LookAndFeel.h:1` and `LookAndFeel.cpp:1` — marker and anchor share
    # a line there. It does NOT cover `src/gui/PluginEditor.h`, where the marker
    # sits on one line and the sibling's anchor (`src/PluginEditor.h:36-175 /
    # .cpp:672-800`) wraps onto the line two below. That file is safe today only
    # by ACCIDENT of ownership: `src/PluginEditor.h` is the sibling's spelling
    # and is not in `TRACKED`, this tree's editor being `src/gui/PluginEditor.h`.
    # The day a provenance sentence wraps a path this repo also owns, a re-anchor
    # would rewrite the SIBLING's range using this tree's movement — the one
    # corruption this file's header says it must never commit, reached by a
    # line break.
    #
    # A block is the marker's line plus every following CONTINUATION line: one
    # whose body, after a leading `//`, `#`, `*` or `>` and whitespace, is not
    # empty. That ends the block at the `//` separator below the sentence in
    # `PluginEditor.h`, at a blank line in Markdown, and at the first line of
    # real content anywhere else — without this function needing to know which
    # comment syntax it is reading.
    provenance_spans = []
    lines = text.splitlines(keepends=True)
    offsets, pos = [], 0
    for line in lines:
        offsets.append(pos)
        pos += len(line)

    # A continuation must wear the SAME comment prefix as the marker line, and
    # that requirement is the fix for a boundary that was merely heuristic. The
    # first form stripped `//`, `#`, `*` and `>` interchangeably, so in
    # `src/gui/LookAndFeel.h` — marker on line 1, `#pragma once` on line 2 —
    # `#pragma once` stripped to `pragma once`, read as a continuation, and the
    # block silently swallowed a line of real code. Under-checking rather than
    # corruption, since the effect is to DECLINE citations, but a block that can
    # extend over arbitrary following content is not a boundary.
    def _prefix_of(line):
        s = line.lstrip()
        for p in ("//", "#", "*", ">"):
            if s.startswith(p):
                return p
        return ""                      # Markdown prose: no comment marker

    def _is_continuation(line, prefix):
        s = line.lstrip()
        if prefix == "":
            return s != ""             # a wrapped sentence; a blank line ends it
        if not s.startswith(prefix):
            return False
        return s[len(prefix):].strip() != ""

    i = 0
    while i < len(lines):
        if PROVENANCE_MARKER in lines[i]:
            prefix = _prefix_of(lines[i])
            j = i + 1
            while j < len(lines) and _is_continuation(lines[j], prefix):
                j += 1
            provenance_spans.append((offsets[i], offsets[j - 1] + len(lines[j - 1])))
            i = j
            continue
        i += 1

    for m in CITATION.finditer(text):
        tracked = classify(m.group("prefix"), m.group("path"))
        if tracked is None:
            continue
        s, _e = m.span()
        if any(a <= s < b for a, b in provenance_spans):
            continue        # the sibling product's anchor — never ours to move
        anchors = [(int(a.group(1)), int(a.group(2)) if a.group(2) else None)
                   for a in ANCHOR.finditer(m.group("anchors"))]
        out.append((m.group(0), tracked, m.span(), anchors))
    return out


# Each entry is an explicitly reviewed directed content transition, separate
# from a citation re-aim. No entry is created by --fix or by this checker.
REVIEWED_CONTENT_TRANSITIONS = ()


def fixture_checker_source(source, entries=()):
    """Copy checker code with only its reviewed-content table substituted."""
    tree = ast.parse(source)
    assignments = [node for node in tree.body if isinstance(node, ast.Assign)
                   and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                   and node.targets[0].id == "REVIEWED_CONTENT_TRANSITIONS"]
    if len(assignments) != 1:
        raise ValueError("fixture checker requires exactly one reviewed-content assignment")
    value = assignments[0].value
    raw = source.encode("utf-8")
    lines = raw.splitlines(keepends=True)
    start = sum(map(len, lines[:value.lineno - 1])) + value.col_offset
    end = sum(map(len, lines[:value.end_lineno - 1])) + value.end_col_offset
    return (raw[:start] + repr(tuple(entries)).encode("utf-8") + raw[end:]).decode("utf-8")


def no_replacement_environment():
    """Pin an immutable Git view without changing the caller's environment."""
    env = dict(os.environ)
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    return env


def cited_content_sha256(lines, anchors):
    """Fingerprint complete ordered logical ranges, or reject incomplete ranges.

    Git and working-tree text use the same strict UTF-8 universal-newline decode
    before reaching here. Fixed-width length framing includes range boundaries,
    line numbers, and empty lines; no source bytes are rewritten by this hash.
    """
    if lines is None or not anchors:
        return None
    digest = hashlib.sha256(b"anamorph-reviewed-citation-content-v1\0")
    digest.update(len(anchors).to_bytes(8, "big"))
    for start, end in anchors:
        last = start if end is None else end
        if (type(start) is not int or type(last) is not int or start < 1
                or last < start or last > len(lines)):
            return None
        digest.update(b"\x00" if end is None else b"\x01")
        digest.update(start.to_bytes(8, "big"))
        digest.update(last.to_bytes(8, "big"))
        digest.update((last - start + 1).to_bytes(8, "big"))
        for line in lines[start - 1:last]:
            encoded = line.encode("utf-8", errors="strict")
            digest.update(len(encoded).to_bytes(8, "big"))
            digest.update(encoded)
    return digest.hexdigest()


def reviewed_content_problems():
    """Validate declarations and their immutable old-content provenance."""
    required = {"document", "citation", "source", "anchors", "base_revision",
                "old_sha256", "new_sha256", "rationale"}
    problems, seen = [], set()
    immutable_env = no_replacement_environment()
    for index, record in enumerate(REVIEWED_CONTENT_TRANSITIONS):
        if not isinstance(record, dict) or set(record) != required:
            problems.append((index, "expected exactly the documented fields"))
            continue
        doc, whole, source = record["document"], record["citation"], record["source"]
        revision = record["base_revision"]
        old, new, rationale = record["old_sha256"], record["new_sha256"], record["rationale"]
        anchors = record["anchors"]
        if (not all(isinstance(value, str) and value for value in (doc, whole, source, revision, old, new, rationale))
                or not rationale.strip() or source not in TRACKED
                or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", revision)
                or not re.fullmatch(r"[0-9a-f]{64}", old)
                or not re.fullmatch(r"[0-9a-f]{64}", new) or old == new
                or not isinstance(anchors, (list, tuple))):
            problems.append((index, "invalid identity, provenance, digest, or rationale"))
            continue
        parsed = citations(whole)
        if (len(parsed) != 1 or parsed[0][0] != whole or parsed[0][1] != source
                or parsed[0][2] != (0, len(whole))
                or list(parsed[0][3]) != list(anchors)):
            problems.append((index, "citation, source, and ordered anchors disagree"))
            continue
        key = (doc, whole, source, tuple(tuple(a) for a in anchors), old)
        if key in seen:
            problems.append((index, "duplicate or conflicting transition"))
            continue
        seen.add(key)
        resolved = git_text("rev-parse", "--verify", f"{revision}^{{commit}}", env=immutable_env).strip()
        if resolved != revision:
            problems.append((index, "provenance must be a full immutable commit identity"))
            continue
        base_lines = git_show(revision, source, env=immutable_env)
        base_document = git_show(revision, doc, env=immutable_env)
        if cited_content_sha256(base_lines, anchors) != old:
            problems.append((index, "old digest does not match complete provenance content"))
        elif base_document is None or not any(c[0] == whole and c[1] == source and c[3] == list(anchors)
                                              for c in citations("\n".join(base_document))):
            problems.append((index, "provenance document does not contain the exact citation"))
    return problems


def reviewed_base_problem(revision, doc, whole, tracked, anchors, visible_lines):
    """Return a classified failure, or None for a complete immutable baseline."""
    env = no_replacement_environment()
    source = git_show(revision, tracked, env=env)
    document = git_show(revision, doc, env=env)
    if visible_lines is None or source is None:
        views = [name for name, lines in (("ordinary", visible_lines), ("unreplaced", source))
                 if lines is None]
        return "missing_source", f"reviewed citation baseline source is missing in {' and '.join(views)} Git view(s)"
    if document is None:
        return "missing_document", "reviewed citation baseline document is missing in unreplaced Git view"
    if not any(c[0] == whole and c[1] == tracked and c[3] == list(anchors)
               for c in citations("\n".join(document))):
        return "missing_citation", "reviewed citation is missing from unreplaced baseline document"
    visible = cited_content_sha256(visible_lines, anchors)
    immutable = cited_content_sha256(source, anchors)
    if visible is None or immutable is None:
        views = [name for name, digest in (("ordinary", visible), ("unreplaced", immutable))
                 if digest is None]
        detail = f"reviewed citation baseline range is incomplete or invalid in {' and '.join(views)} Git view(s)"
        if visible is None and immutable is None:
            # Compare only available cited lines, not two absent fingerprints.
            def available(lines):
                return tuple(tuple(lines[start - 1:(start if end is None else end)])
                             for start, end in anchors)
            if available(visible_lines) != available(source):
                detail += "; available cited content differs between Git views"
        return "incomplete_range", detail
    if visible != immutable:
        return "replacement_mismatch", "reviewed citation baseline differs from unreplaced Git objects"
    return None


def reviewed_content_match(doc, whole, tracked, anchors, base_lines, current_lines):
    """Match only the exact directed, complete, reviewed content transition."""
    old = cited_content_sha256(base_lines, anchors)
    new = cited_content_sha256(current_lines, anchors)
    mismatched = set()
    for index, record in enumerate(REVIEWED_CONTENT_TRANSITIONS):
        if (record["document"] == doc and record["citation"] == whole
                and record["source"] == tracked and list(record["anchors"]) == list(anchors)
                and old is not None and record["old_sha256"] == old):
            if new is not None and record["new_sha256"] == new:
                return index, mismatched
            mismatched.add(index)
    return None, mismatched


def line_map_from_diff(diff):
    """old line -> new line, from the hunk headers of a `-U0` unified diff.

    SPLIT OUT FROM `build_line_map` SO IT CAN BE TESTED. The arithmetic here is
    the whole tool: every re-anchor this script writes is this function's answer,
    and it has been wrong once already in a way no tree-level run would have
    shown (the pure-insertion case below). Feeding it hunk headers directly needs
    no repository, no commits and no `git`, which is what lets the self-test run
    in the same job as the check.
    """
    edits = [(int(h.group(1)), int(h.group(2) or 1), int(h.group(4) or 1))
             for h in re.finditer(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@",
                                  diff, re.M)]

    def m(n):
        off = 0
        for start, old_count, new_count in edits:
            if old_count == 0:
                # A PURE INSERTION (`@@ -9,0 +10,2 @@`) sits AFTER old line
                # `start`; that line does not move. `start + old_count - 1` is
                # `start - 1` here, so the general test below would treat line
                # `start` as shifted — one line too far.
                if start < n:
                    off += new_count
                continue
            if start + old_count - 1 < n:
                off += new_count - old_count
            elif start <= n:
                return None
            else:
                break
        return n + off
    return m


def mapped_anchor(mapping, start, end, base_lines):
    """Map only unchanged, contiguous lines, including the interior of a range."""
    last = start if end is None else end
    if start < 1 or last < start or last > len(base_lines):
        return None
    first = mapping(start)
    if first is None:
        return None
    if end is None:
        return first, None
    for line in range(start, end + 1):
        if mapping(line) != first + line - start:
            return None
    return first, first + end - start


def build_line_map(base, path):
    """old line -> new line for `path` between `base` and the working tree."""
    diff = git_text("diff", "-U0", base, "--", filesystem_path(path))
    return line_map_from_diff(diff)


def normalized_line_map(old_lines, new_lines, *, env=None):
    """Use Git's hunk mapping on universal-newline text for bare-CR files."""
    with tempfile.TemporaryDirectory(prefix="anamorph-citation-lines-") as temporary:
        old = Path(temporary) / "old"
        new = Path(temporary) / "new"
        # Each logical element is a complete diff record, including a final
        # empty element. The real source and document bytes are untouched.
        old.write_bytes("".join(line + "\n" for line in old_lines).encode("utf-8"))
        new.write_bytes("".join(line + "\n" for line in new_lines).encode("utf-8"))
        git_environment = dict(env) if env is not None else None
        if git_environment is not None:
            # A caller's TMPDIR may be inside a Git repository, and a path-list
            # separator in its name cannot be represented in a Git ceiling.
            git_environment["GIT_DIR"] = str(Path(temporary) / ".git")
            git_environment["GIT_WORK_TREE"] = temporary
            git_bytes(git_process("init", "-q", env=git_environment, cwd=temporary))
        result = git_process("diff", "--no-index", "--no-ext-diff", "--no-color",
                             "--text", "-U0", "--", str(old), str(new), env=git_environment,
                             cwd=temporary if env is not None else None)
        # Unlike the repository diff, --no-index returns 1 for a real diff.
        if result.returncode not in (0, 1):
            git_bytes(result)
        diff = decode_git_text(result.stdout)
        if result.returncode == 1 and not re.search(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@", diff, re.M):
            diagnostic = result.stderr.decode("utf-8", errors="backslashreplace")
            raise subprocess.CalledProcessError(result.returncode, result.args,
                                                output=result.stdout,
                                                stderr=diagnostic or "normalized diff has no hunks")
        return line_map_from_diff(diff)


# `worklogs/` is deliberately OUT of scope. Those files are research records
# about the SIBLING product, and they cite it both fully qualified (an absolute
# path into that checkout, `…/src/PluginEditor.cpp:797-800`) and, in the same
# bullet, by bare file name as shorthand for the same file. The ownership test
# above now declines both shapes anyway; the exclusion stays as the cheap,
# explicit statement of intent, so a future loosening of that test cannot reach
# these files by accident.
EXCLUDED_PREFIXES = ("worklogs/",)


def doc_files():
    """Every file whose citations are checked — Markdown AND the tracked SOURCE.

    THE SOURCE HALF WAS ADDED AFTER A COMMENT DRIFTED 24 LINES INSIDE THE ROUND
    THAT BUILT THIS TOOL. `closePresetUndoBracket`'s argument named `:1482` and
    `:1538` as the two sites that seed `presetBaseline`; a comment block inserted
    above them moved both by 24, and because this scan covered only `docs/` and
    the root Markdown, the gate could not see it. A tool that keeps documents
    honest about the code while the code lies about itself is checking the
    smaller half: these anchors are read by whoever is editing the function, at
    the moment they are deciding whether the argument still holds.

    The files in `TRACKED` are exactly the ones already treated as citable
    targets, so this makes the set self-checking rather than widening it. A
    source file citing ITSELF is fine: a re-anchor rewrites digits inside one
    line and never changes a line COUNT, so the numbering the citation is
    measured against survives its own repair.
    """
    # NUL-delimited paths avoid Git's quoted spelling and preserve spaces,
    # newlines and UTF-8 names without treating them as content line endings.
    tracked = git_bytes(git_process("ls-files", "-z")).split(b"\0")
    tracked_sources = {path.encode("utf-8") for path in TRACKED}
    excluded = tuple(prefix.encode("ascii") for prefix in EXCLUDED_PREFIXES)
    out = []
    for p in tracked:
        if p.startswith(excluded):
            continue
        if p in tracked_sources or (p.endswith(b".md") and
                                    (p.startswith(b"docs/") or b"/" not in p)):
            out.append(p.decode("utf-8", errors="strict"))
    return out


def apply_edits(text, edits):
    """Substitute by SPAN, right to left.

    Never by string. `str.replace` matches a prefix: with `src/PluginProcessor.cpp:107`
    drifted to `:130` and `src/PluginProcessor.cpp:1076` still correct, replacing
    the first by text turns the second into `src/PluginProcessor.cpp:1306` —
    corrupting a citation that had nothing wrong with it. Spans come from the
    match that produced them, so each rewrite lands on exactly its own citation.

    DEDUPED AND CHECKED FOR OVERLAP, because a span is only safe once. The
    count-mismatch branch pairs a base citation against ALL current spans
    carrying its spelling, so a document that spells one citation twice queued
    that span-list once per base occurrence — and applying an identical
    `(start, end, new)` twice does not repeat a rewrite, it destroys one: the
    first pass changes the text's length, so `end` no longer bounds what it
    bounded and the second splices the replacement into the middle of itself
    (`…cpp:2000` became `…cpp:20000`). A set fixes the duplicate; the overlap
    check is there because any FUTURE way of generating two different rewrites
    for one region fails the same way, and this function must not corrupt a
    governed document in silence when that happens.
    """
    uniq = sorted(set(edits), key=lambda e: -e[0])
    for (a_start, a_end, _), (b_start, b_end, _) in zip(uniq, uniq[1:]):
        if b_end > a_start:
            raise ValueError(
                f"check-citations: refusing to rewrite overlapping spans "
                f"[{b_start},{b_end}) and [{a_start},{a_end}) — this would corrupt the "
                f"document rather than re-anchor it")
    for start, end, new in uniq:
        text = text[:start] + new + text[end:]
    return text


def apply_edits_to_bytes(payload, edits):
    """Apply logical-text spans to the original UTF-8 and newline spelling."""
    original = payload.decode("utf-8", errors="strict")
    positions = [0]
    index = 0
    while index < len(original):
        if original[index:index + 2] == "\r\n":
            index += 2
        else:
            index += 1
        positions.append(index)
    mapped = [(positions[start], positions[end], replacement)
              for start, end, replacement in edits]
    return apply_edits(original, mapped).encode("utf-8")


def rebuild_citation(whole, anchors):
    """Replace anchor numbers while retaining the citation's own spacing."""
    match = CITATION.fullmatch(whole)
    if match is None:
        raise ValueError("citation span no longer matches the citation grammar")
    numbers = list(ANCHOR.finditer(match.group("anchors")))
    if len(numbers) != len(anchors):
        raise ValueError("citation anchor count changed during repair")
    edits = []
    for number, (start, end) in zip(numbers, anchors):
        replacement = f"{start}-{end}" if end is not None else str(start)
        edits.append((match.start("anchors") + number.start(),
                      match.start("anchors") + number.end(), replacement))
    return apply_edits(whole, edits)


def citation_number_edits(text, edits):
    """Expand citation edits to number spans, preserving embedded newlines."""
    numbers = []
    for start, end, replacement in edits:
        old = CITATION.fullmatch(text[start:end])
        new = CITATION.fullmatch(replacement)
        if old is None or new is None or old.group("path") != new.group("path"):
            raise ValueError("citation path changed during repair")
        old_numbers = list(ANCHOR.finditer(old.group("anchors")))
        new_numbers = list(ANCHOR.finditer(new.group("anchors")))
        if len(old_numbers) != len(new_numbers):
            raise ValueError("citation anchor count changed during repair")
        for before, after in zip(old_numbers, new_numbers):
            numbers.append((start + old.start("anchors") + before.start(),
                            start + old.start("anchors") + before.end(), after.group()))
    return numbers


def self_test():
    """Assert this tool still recognises, declines, maps and rewrites correctly.

    WHY THIS IS NOT OPTIONAL HERE, of all the lints. The other three REPORT; this
    one also REWRITES governed documents, so a defect does not merely fail to
    catch drift — it replaces a correct anchor with a wrong one and prints
    success. The header lists four occasions on which it did exactly that: 27
    anchors rewritten across five ADRs because a `rev:` qualifier reached the
    ownership test, a compound citation left `:1040, 1039, 1053` behind, one
    span applied twice turning `:2000` into `:20000`, and a provenance sentence
    that wraps a line carrying the sibling product's range. Every one of those is
    a case below, in the direction it failed.

    The function tests use synthetic input. The CLI integration controls create
    a temporary local Git baseline, so they need no existing revision or network.
    """
    failures = checked = 0

    def check(label, got, want):
        nonlocal failures, checked
        checked += 1
        if got != want:
            failures += 1
            print(f"self-test FAIL: {label}: got {got!r}, want {want!r}", file=sys.stderr)

    template = ("prefix = '\u2502'\nREVIEWED_CONTENT_TRANSITIONS = (\n"
                "    {'document': 'synthetic'},\n)\nafter = 7\n")
    isolated = fixture_checker_source(template)
    check("fixture checker clears a multiline live table without changing other text",
          isolated, "prefix = '\u2502'\nREVIEWED_CONTENT_TRANSITIONS = ()\nafter = 7\n")
    check("fixture checker can inject its own synthetic records",
          "({'synthetic': 1},)" in fixture_checker_source(template, ({"synthetic": 1},)), True)
    for label, source in (("missing", "x = 1\n"),
                          ("duplicate", "REVIEWED_CONTENT_TRANSITIONS = ()\n"
                                        "REVIEWED_CONTENT_TRANSITIONS = ()\n")):
        try:
            fixture_checker_source(source)
        except ValueError:
            check(f"fixture checker rejects a {label} table assignment", True, True)
        else:
            check(f"fixture checker rejects a {label} table assignment", False, True)
    check("live reviewed-content declarations have valid provenance", reviewed_content_problems(), [])

    check("Git UTF-8 text retains universal newline semantics",
          decode_git_text(b"a\r\nb\rc\n"), "a\nb\nc\n")
    check("Git UTF-8 text retains a final empty line",
          decode_git_text(b"a\r\n").split("\n"), ["a", ""])
    check("bare CR detection ignores CRLF", has_bare_cr(b"a\r\nb\n"), False)
    check("bare CR detection finds mixed line endings", has_bare_cr(b"a\r\nb\rc\n"), True)
    isolation_failures = failures
    poisoned = fixture_environment(os.environ)
    poisoned.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="diff.algorithm",
                    GIT_CONFIG_VALUE_0="invalid-for-citation-control")
    try:
        normalized_line_map(["a", ""], ["new", "a", ""], env=poisoned)
    except subprocess.CalledProcessError as error:
        check("poisoned Git configuration reaches Git", error.returncode, 128)
        check("poisoned Git configuration identifies its value",
              "invalid-for-citation-control" in error.stderr, True)
    else:
        check("poisoned Git configuration reaches Git", False, True)
    isolated = fixture_environment(poisoned)
    try:
        normalized_map = normalized_line_map(["a", "b", "c", ""], ["new", "a", "b", "c", ""], env=isolated)
        removed_map = normalized_line_map(["a", "b", "c", ""], ["a", "c", ""], env=isolated)
        unchanged_map = normalized_line_map(["a", "b", ""], ["a", "b", ""], env=isolated)
    except subprocess.CalledProcessError:
        check("normalized mapping isolates inherited Git configuration", False, True)
    else:
        check("normalized mapping isolates inherited Git configuration", True, True)
        check("normalized Git diff maps an insertion", normalized_map(2), 3)
        check("normalized Git diff retains the final empty line", normalized_map(4), 5)
        check("normalized Git diff marks a removed line unmappable", removed_map(2), None)
        check("normalized Git diff maps after a deletion", removed_map(3), 2)
        check("normalized Git diff preserves identical lines", unchanged_map(2), 2)
    if failures == isolation_failures:
        print("check-citations: isolated Git configuration controls passed.")
    try:
        decode_git_text(b"\xff")
    except UnicodeDecodeError:
        malformed_rejected = True
    else:
        malformed_rejected = False
    check("Git successful payload rejects malformed UTF-8", malformed_rejected, True)

    # --- 1. OWNERSHIP: what this tool may rewrite, and what it must not -----
    # `citations()` returns only the ones it claims, so an empty list IS the
    # "declined" verdict. Each declined case below is a spelling that, once
    # rewritten, corrupts something this tool does not own.
    def cited(text):
        return [(w, t, [a for a in anchors]) for (w, t, _s, anchors) in citations(text)]

    check("plain anchor is ours",
          cited("see src/PluginProcessor.cpp:695-752 for the mixer"),
          [("src/PluginProcessor.cpp:695-752", "src/PluginProcessor.cpp", [(695, 752)])])
    check("single-line anchor is ours",
          cited("src/dsp/AnamorphEngine.h:38"),
          [("src/dsp/AnamorphEngine.h:38", "src/dsp/AnamorphEngine.h", [(38, None)])])
    # THE COMPOUND FORM. An early version rewrote the first anchor and left the
    # bare trailing numbers alone, producing an internally contradictory citation
    # from the tool whose job is keeping them true.
    check("compound anchor list is one citation with three anchors",
          cited("src/PluginProcessor.cpp:708-709, 851, 1208"),
          [("src/PluginProcessor.cpp:708-709, 851, 1208", "src/PluginProcessor.cpp",
            [(708, 709), (851, None), (1208, None)])])
    # A PINNED REVISION IS NOT ABOUT THIS WORKING TREE. This is the shape that
    # rewrote 27 anchors across five ADRs.
    check("revision-qualified anchor is declined",
          cited("7686204:src/PluginProcessor.cpp:485-491"), [])
    check("checkout-qualified anchor is declined by the prefix capture",
          cited("othertree:src/PluginProcessor.cpp:485-491"), [])
    # THE LOOKBEHIND, and it is a SEPARATE guard from the prefix capture — this
    # is the exact spelling that rewrote 27 anchors. `<checkout>:` cannot be
    # captured as a prefix (`<` and `>` are outside that class), so without the
    # lookbehind the match simply starts at `src/…`, classifies as OURS because
    # `prefix` is None, and the sibling's line numbers are rewritten using this
    # tree's code movement. Blocking the start is not enough on its own either:
    # the scan would retry at `rc/PluginProcessor.cpp`, which the lookbehind also
    # refuses because a word character precedes it.
    check("an angle-bracketed checkout qualifier is declined by the lookbehind",
          cited("<checkout>:src/PluginProcessor.cpp:485-491"), [])
    # ...while the punctuation the documents ACTUALLY put in front of a citation
    # must NOT block it. A lookbehind wide enough to catch every qualifier
    # catches the gate itself, and the loss is silent — the anchors simply stop
    # being checked, and a run over a document full of them still prints a
    # confident count. The two below are the spellings that sit DIRECTLY against
    # the path in `docs/` (a backtick, 18 occurrences; a bare `(`, 1) and are
    # therefore the ones a widened lookbehind would swallow; the commoner `; `
    # and `| ` forms put a space in between and are not at risk.
    for lead, label in (("`", "backtick"), ("(", "bare parenthesis"),
                        ("; ", "semicolon and space"), ("| ", "table cell")):
        check(f"a citation preceded by a {label} is still ours",
              [c[1] for c in cited(f"{lead}src/PluginProcessor.cpp:485")],
              ["src/PluginProcessor.cpp"])
    check("a foreign root is declined",
          cited("other/checkout/src/PluginProcessor.cpp:12"), [])
    check("the sibling product's editor path is declined",
          cited("src/gui/PluginEditor.cpp:1-912"), [])
    check("a bare file name is declined (ambiguous across checkouts)",
          cited("PluginProcessor.cpp:7"), [])
    check("an untracked path is declined",
          cited("src/NotTracked.cpp:7"), [])
    # The documented spelling for a PROSE EXAMPLE of a citation. If this ever
    # starts being claimed, `DOCUMENTATION_COVERAGE.md`'s worked examples get
    # rewritten and the sentences stop meaning what they say — which happened.
    check("the prose-example path is declined",
          cited("write examples as some/file.cpp:107"), [])
    check("an absolute path is declined",
          cited("/abs/src/PluginProcessor.cpp:7"), [])

    # --- 2. PROVENANCE BLOCKS: the sibling's anchors, never ours ------------
    check("a tracked anchor on the provenance line is declined",
          cited("// Provenance (ADR-0009): adapted from Anabasis src/PluginProcessor.cpp:1-912 @ abc."),
          [])
    # THE WRAP IS THE POINT. Line-scoped exclusion covered the marker's own line
    # and nothing else; a sentence that wraps onto the next line put the
    # sibling's range outside the exclusion.
    check("a tracked anchor on a wrapped continuation line is declined",
          cited("// Provenance (ADR-0009): adapted from the sibling product\n"
                "// src/PluginProcessor.cpp:36-175 @ abc123.\n"),
          [])
    check("markdown provenance wraps without a comment marker",
          cited("Provenance (ADR-0009): adapted from the sibling\n"
                "src/PluginProcessor.cpp:36-175 @ abc123.\n"),
          [])
    # ...AND THE BLOCK MUST END. `#pragma once` under a `//` marker stripped to
    # `pragma once`, read as a continuation, and swallowed real content — so a
    # genuine citation below it went unchecked.
    check("a differently-prefixed line ends the block, so the next citation is ours",
          [c[1] for c in cited("// Provenance (ADR-0009): adapted from the sibling.\n"
                               "#pragma once\n"
                               "// see src/PluginProcessor.cpp:42\n")],
          ["src/PluginProcessor.cpp"])
    # ...AND SO DOES AN EMPTY-BODIED LINE WEARING THE SAME PREFIX. That is the
    # `//` separator under the sentence in the sibling's editor header, and it is
    # the boundary a same-prefix block relies on; without it the block runs to
    # the end of the file and every citation below goes silently unchecked.
    check("a bare `//` separator ends a same-prefix block",
          [c[1] for c in cited("// Provenance (ADR-0009): adapted from the sibling.\n"
                               "//\n"
                               "// see src/PluginProcessor.cpp:42\n")],
          ["src/PluginProcessor.cpp"])
    check("a blank line ends a markdown provenance block",
          [c[1] for c in cited("Provenance (ADR-0009): adapted from the sibling.\n"
                               "\n"
                               "see src/PluginProcessor.cpp:42\n")],
          ["src/PluginProcessor.cpp"])

    # --- 3. THE LINE MAP: every re-anchor this tool writes is its answer -----
    def hunks(*hs):
        return line_map_from_diff("".join(f"@@ -{h} @@\n" for h in hs))

    # A PURE INSERTION SITS AFTER `start`, so `start` itself does not move. The
    # general test read `start + 0 - 1 < n` and shifted it one line too far.
    m = hunks("9,0 +10,2")
    check("pure insertion: the line above it does not move", m(9), 9)
    check("pure insertion: the line below it moves by the inserted count", m(10), 12)
    # A PREPEND IS SPELLED `-0,0`, not `-1,0` — git counts the insertion as
    # sitting after old line ZERO. The hunk shapes here are the ones `git diff
    # -U0` actually emits, verified against it; a self-test written against a
    # plausible-looking spelling proves the parser handles input it never sees.
    m = hunks("0,0 +1,3")
    check("prepend shifts the whole file", m(1), 4)
    # The OMITTED-COUNT form: `+3` with no `,n` means exactly one line, and the
    # regex has to default it rather than read None.
    m = hunks("2,0 +3")
    check("single-line insertion: the line above does not move", m(2), 2)
    check("single-line insertion: the line below moves by one", m(3), 4)
    # A line INSIDE an edited hunk has no honest answer — the text it named may
    # not exist any more — and `None` is what makes the caller report UNMAPPABLE
    # instead of inventing a number.
    m = hunks("10,5 +10,7")
    check("a line inside an edited hunk is unmappable", m(12), None)
    check("a line above an edited hunk is unchanged", m(9), 9)
    check("a line below an edited hunk shifts by the delta", m(20), 22)
    m = hunks("10,5 +10,2")
    check("a shrinking hunk shifts later lines back", m(20), 17)
    m = hunks("5,0 +6,1", "50,0 +52,10")
    check("multiple hunks accumulate", m(60), 71)
    check("only hunks above the line count", m(10), 11)
    check("an empty diff is the identity map", line_map_from_diff("")(42), 42)

    # --- 4. THE REWRITE: spans, not strings ---------------------------------
    # `str.replace` matches a PREFIX: repairing `:107` also mangles `:1076`.
    check("edits apply right-to-left by span",
          apply_edits("a:1 b:2", [(1, 3, ":10"), (5, 7, ":20")]), "a:10 b:20")
    # ONE SPAN IS SAFE ONCE. The same edit queued twice spliced the replacement
    # into the middle of itself: `…cpp:2000` became `…cpp:20000`.
    check("a duplicate edit is applied once, not twice",
          apply_edits("x:2000", [(1, 6, ":3000"), (1, 6, ":3000")]), "x:3000")
    try:
        apply_edits("abcdefgh", [(1, 5, "X"), (3, 7, "Y")])
        check("overlapping spans are refused", "no exception", "ValueError")
    except ValueError:
        check("overlapping spans are refused", "ValueError", "ValueError")

    # SPANS ARE NOT CITATIONS, which is the pair of units the `--fix` summary
    # used to subtract one from the other. A document that spells ONE citation
    # twice yields one spelling with TWO spans, so the count-mismatch branch
    # queues one edit per occurrence while counting one drifted citation -- and
    # the withheld branch's `fixable -= len(edits)` then took 2 off a total that
    # had gained 1, driving the closing "re-anchored N citation(s)" line
    # NEGATIVE and over-reporting `withheld`. Built through the real parser
    # rather than asserted about it, because the divergence is a property of
    # what `citations()` returns for a repeated spelling, not of the arithmetic
    # that consumes it.
    twice = ("see `src/PluginProcessor.cpp:10-20` and again "
             "`src/PluginProcessor.cpp:10-20` here.")
    by_spelling = {}
    for (whole, _t, span, _a) in citations(twice):
        by_spelling.setdefault(whole, []).append(span)
    check("one citation spelled twice is ONE spelling with TWO spans",
          [(w, len(sp)) for w, sp in by_spelling.items()],
          [("src/PluginProcessor.cpp:10-20", 2)])
    # ...and both spans really do carry the same rewrite, which is WHY the
    # branch queues one edit each rather than one for the citation.
    rebuilt = "src/PluginProcessor.cpp:30-40"
    moved = apply_edits(twice, [(a, b, rebuilt)
                                for (a, b) in by_spelling["src/PluginProcessor.cpp:10-20"]])
    check("both occurrences move together", moved.count(rebuilt), 2)

    # --- 5. DECLARED RE-AIMS: one transition, and ONLY that transition ------
    #
    # THE REGRESSION THIS SECTION EXISTS FOR (2026-08-30). The table was keyed on
    # a single spelling matched against EITHER side of the change, which made a
    # declaration a permanent exemption for its ANCHOR: once the base caught up,
    # every later movement arrived as `declared -> something new` and was excused
    # by an entry written for a transition that had already merged. Case 3 below
    # is that exact shape and returned True before the key became the pair.
    doc = "docs/EXAMPLE.md"
    a1, b1 = "src/PluginProcessor.cpp:100", "src/PluginProcessor.cpp:200"
    c1 = "src/PluginProcessor.cpp:300"
    other = "src/AnotherFile.cpp:10"
    saved = dict(DELIBERATE_REAIMS)
    try:
        DELIBERATE_REAIMS.clear()
        DELIBERATE_REAIMS[(doc, a1, b1)] = ""

        # 1. THE DECLARED TRANSITION IS ACCEPTED.
        check("the declared transition A -> B is honoured",
              is_declared_reaim(doc, a1, b1), True)

        # 2. THE SAME ANCHOR, MOVING AGAIN LATER, IS NOT. The declaration named
        #    A -> B; B -> C is a different movement and nobody authorised it.
        check("a later movement B -> C is NOT excused by the A -> B declaration",
              is_declared_reaim(doc, b1, c1), False)

        # 3. NOR IS THE REVERSE. A movement that lands back ON the declared
        #    spelling is still a movement the declaration does not name — the
        #    hole a "current spelling only" key would have left open.
        check("a later movement C -> B is NOT excused either",
              is_declared_reaim(doc, c1, b1), False)

        # 4. AND NOT A DIFFERENT ANCHOR IN THE SAME DOCUMENT.
        check("an unrelated anchor in the same document stays checked",
              is_declared_reaim(doc, other, "src/AnotherFile.cpp:20"), False)

        # 5. THE ENTRY MUST NOT SURVIVE ITS OWN TRANSITION. Once the base carries
        #    the re-aimed spelling there is no movement left to excuse, and the
        #    equal-spelling refusal says so before the lookup is even reached.
        check("an unchanged spelling is drift, not a re-aim, even when declared",
              is_declared_reaim(doc, b1, b1), False)

        # 6. HALF A TRANSITION IS NOT A TRANSITION. Declaring only one end used
        #    to be the whole entry; it must now match nothing on its own.
        DELIBERATE_REAIMS.clear()
        DELIBERATE_REAIMS[(doc, b1, c1)] = ""
        check("a declaration for B -> C does not excuse A -> B",
              is_declared_reaim(doc, a1, b1), False)

        DELIBERATE_REAIMS.clear()
        check("an undeclared re-spelling is drift",
              is_declared_reaim(doc, a1, b1), False)
        DELIBERATE_REAIMS[(doc, a1, b1)] = ""
        check("a declaration for another document does not apply",
              is_declared_reaim("docs/OTHER.md", a1, b1), False)
    finally:
        DELIBERATE_REAIMS.clear()
        DELIBERATE_REAIMS.update(saved)

    # --- 6. THE SCANNED SET still contains what the gate claims -------------
    # `doc_files()` shells out to `git ls-files`, so this one needs the
    # repository — but only to confirm the scan is non-empty and reaches BOTH
    # halves. A tool that scans nothing reports every anchor as verified.
    scanned = doc_files()
    check("the scan reaches the documents", any(p.endswith(".md") for p in scanned), True)
    check("the scan reaches the tracked source too",
          any(p in TRACKED for p in scanned), True)
    check("worklogs stay out of scope",
          any(p.startswith("worklogs/") for p in scanned), False)

    # --- 7. THE GOVERNED SCRIPTS ARE IN SCOPE -------------------------------
    # They were outside it once, and the documents kept citing them the whole
    # time -- 19 anchors across nine files that the gate could not see. Dropping
    # one from `TRACKED` costs nothing visible: the citations still read fine and
    # the run still prints a confident count, minus the anchors it stopped
    # checking. So each is asserted by name rather than by "at least one script".
    for script in ("scripts/run-pluginval.sh", "scripts/run-tests.sh",
                   "scripts/setup-linux.sh", "scripts/build.sh"):
        check(f"{script} is a citation target",
              classify(None, script), script)
        check(f"{script} is scanned for its own citations too",
              script in scanned, True)
    # A live anchor into one of them classifies end to end, not just in isolation.
    check("a script anchor is claimed by the parser",
          [c[1] for c in citations("see `scripts/run-pluginval.sh:154-176` for the retry")],
          ["scripts/run-pluginval.sh"])
    for filename in ("LR4Xover.h", "MonoMaker.h", "MultibandWidth.cpp",
                     "MultibandWidth.h", "SoloMonitor.cpp", "SoloMonitor.h"):
        production = f"src/dsp/lr4_production/{filename}"
        check(f"{production} is a citation target",
              [c[1] for c in citations(f"see `{production}:1` for the source")], [production])
        check(f"{production} is scanned for its own citations too", production in scanned, True)
    # ...and the guard rails that made scripts safe to add still hold: a fetched
    # or generated file must never become a rewrite target, and a bare file name
    # is still ambiguous across checkouts however governed the file is.
    for foreign in ("build/_deps/juce-src/README.md", "build-san/scripts/run-tests.sh",
                    "_deps/scripts/build.sh"):
        check(f"{foreign} is not a citation target", classify(None, foreign), None)
    check("a bare script name is still declined",
          citations("run-pluginval.sh:154-176"), [])

    # --- 8. THE BUILD DEFINITION AND THE CI WORKFLOW ARE IN SCOPE -----------
    # These joined `TRACKED` after 90 + 6 anchors sat unchecked through a round
    # that moved both files. Asserted by name for the reason section 7 gives:
    # dropping one costs nothing visible -- the citations still read fine and the
    # run still prints a confident count, minus the anchors it stopped checking.
    for governed in ("CMakeLists.txt", ".github/workflows/build.yml"):
        check(f"{governed} is a citation target", classify(None, governed), governed)
        check(f"{governed} is scanned for its own citations too",
              governed in scanned, True)
    # END TO END, not just through `classify()`. `CMakeLists.txt` is the case the
    # old separator-requiring pattern could not express at all: it is a ROOT-level
    # file, so it has no directory to carry, and the pattern rejected it before
    # ownership was ever consulted. Listing it without this assertion would put a
    # file in `TRACKED` that is never matched -- present in the list, absent from
    # the gate, and indistinguishable from working.
    check("a root-level CMakeLists anchor is claimed by the parser",
          [c[1] for c in citations("the option is `CMakeLists.txt:27,305` today")],
          ["CMakeLists.txt"])
    check("a compound CMakeLists anchor keeps every anchor",
          [c[3] for c in citations("CMakeLists.txt:14,250-252,274-275")],
          [[(14, None), (250, 252), (274, 275)]])
    check("a workflow anchor is claimed by the parser",
          [c[1] for c in citations("see `.github/workflows/build.yml:1621-1623`")],
          [".github/workflows/build.yml"])
    # The guard rails that made these two safe to add. The FETCHED CMakeLists is
    # the one that matters most: `--fix` rewrites what it claims, and the JUCE
    # tree lands inside the workspace at a path whose basename is identical.
    for foreign in ("build/_deps/juce-src/CMakeLists.txt",
                    "build-clang/_deps/juce-src/CMakeLists.txt"):
        check(f"{foreign} is not a citation target", classify(None, foreign), None)
    check("a revision-pinned CMakeLists anchor is declined",
          citations("7686204:CMakeLists.txt:14"), [])
    check("a sibling-checkout CMakeLists anchor is declined",
          citations("anabasis:CMakeLists.txt:14"), [])
    # A BARE `build.yml:` MUST STAY DECLINED, and this is load-bearing rather
    # than incidental. `DOCUMENTATION_COVERAGE.md` records past re-anchorings as
    # prose -- "`build.yml:288,758,1141` -> the three per-OS ..." -- which are
    # HISTORY, not evidence: rewriting them would change the numbers the sentence
    # is about, the exact corruption the header's "prose examples" rule exists to
    # prevent. The workflow is tracked under its full path, so the bare spelling
    # those sentences use is what keeps them out of reach.
    check("a bare workflow name is still declined",
          citations("build.yml:288,758,1141"), [])
    # THE ESCAPE HATCH FOR WORKED EXAMPLES MUST STAY AN ESCAPE HATCH. Tracking
    # the workflow made it a scanned document as well as a rewrite target, and
    # its own comment block illustrates what an evidence anchor looks like. An
    # illustration spelled with a governed path is indistinguishable from
    # evidence to this tool, so that example names a path outside `TRACKED` --
    # the remedy the header prescribes. Asserted here so the spelling those
    # examples rely on cannot quietly become claimable by a future addition.
    check("the example path used for illustrations is declined",
          classify(None, "some/file.cpp"), None)
    check("an example anchor is not claimed end to end",
          citations("Evidence anchors (`some/file.cpp:695-752`) are exact"), [])

    # --- 8b. `--fix` REPORTS THE DECLARATIONS IT IS ABOUT TO INVALIDATE ------
    # Section 9 below already fails on a dead declaration, and that gate holds.
    # What it cannot do is tell the person who caused it: it runs in CI, minutes
    # later, in a different job, and knows only that an entry is dead -- while
    # `--fix`, which killed it, is holding the replacement spelling. These cases
    # assert that half, in both directions, because a warning that fires on
    # every rewrite would be as useless as one that never fires.
    #
    # THE FIXTURE IS SYNTHETIC AND IS INSTALLED OVER AN EMPTIED TABLE, for the
    # same reason the span cases below are synthetic and one more besides. A
    # declaration reaches its terminal state by being DELETED -- the header calls
    # the list going empty "the expected end state of every entry here", and a
    # run that finds one retired prints "delete it" -- so a fixture built by
    # looking a REAL entry up stops being runnable on the day the tool's own
    # advice is followed. This block used to open with
    # `next(w for (d, w) in DELIBERATE_REAIMS if d == "docs/FUTURE_RISKS.md")`,
    # and `next()` on an exhausted generator raises `StopIteration`: the whole
    # self-test would die with a traceback rather than report a case, and the
    # checker whose job is to prove it can still fail would be unrunnable for a
    # reason that is not a defect. Emptying the table first is the second half:
    # these cases then run in exactly that retired state on every run, so the
    # coupling cannot come back unnoticed. `invalidated_reaims` is purely
    # textual -- it reads no file -- so nothing here needs to exist on disk.
    saved = dict(DELIBERATE_REAIMS)
    DELIBERATE_REAIMS.clear()

    doc = "docs/Synthetic.md"
    declared = "synthetic/One.txt:147-197"
    path = declared.split(":", 1)[0]
    moved = f"{path}:900-950"

    before = f"Evidence [Verified]: {declared} (the retry)."
    at = before.index(declared)
    edit = [(at, at + len(declared), moved)]
    after = f"Evidence [Verified]: {moved} (the retry)."

    # THE RETIRED STATE ITSELF, asserted before anything is declared: with the
    # table empty there is nothing to invalidate, and the answer is an empty
    # list rather than an exception. This is the state the block above is
    # written to survive, named here so it is a case and not an assumption.
    check("with every declaration retired, a rewrite invalidates nothing",
          invalidated_reaims(doc, before, after, edit), [])

    # A transition whose CURRENT end is the spelling this document carries --
    # that end is what a rewrite can invalidate.
    DELIBERATE_REAIMS[(doc, f"{path}:1-2", declared)] = "run_one_pass"
    check("--fix reports a declaration its rewrite invalidates, with the replacement",
          invalidated_reaims(doc, before, after, edit),
          [(declared, moved)])
    check("...and stays silent when the declared spelling survives the rewrite",
          invalidated_reaims(doc, before, before, [(0, 5, "src/PluginProcessor.cpp:1-2")]),
          [])
    check("...and stays silent for a document that declares nothing",
          invalidated_reaims("docs/NOT_DECLARED.md", before, moved, edit),
          [])

    # THE CASE THE FIRST IMPLEMENTATION GOT WRONG. It matched the replacement by
    # TRACKED PATH, which is correct only while a document rewrites that path
    # once. `docs/procedures/BUILD.md` carries two `CMakeLists.txt` anchors, and
    # the path form offered the FIRST one's replacement for the SECOND -- on real
    # drift, the same day the warning was added. Matching by span is exact.
    #
    # The strings below are SYNTHETIC on purpose -- `synthetic/Two.txt`, a path
    # this repository does not have. The first draft of this case spelled them
    # with the real `CMakeLists.txt` anchors it was modelled on, and a later
    # bulk edit of the DELIBERATE_REAIMS table rewrote the test's own literals
    # along with the table's, so the case declared one spelling and asserted
    # another. A fixture that a search-and-replace over real data can reach is
    # not a fixture.
    A_OLD, A_NEW = "synthetic/Two.txt:27, 317", "synthetic/Two.txt:27, 321"
    B_OLD, B_NEW = "synthetic/Two.txt:286-296", "synthetic/Two.txt:290-300"
    two = f"first {A_OLD} then {B_OLD} done"
    a1, a2 = two.index(A_OLD), two.index(B_OLD)
    DELIBERATE_REAIMS.clear()
    DELIBERATE_REAIMS.update({("docs/procedures/BUILD.md",
                              "synthetic/Two.txt:1", B_OLD): ""})
    check("with two same-path rewrites, the replacement is the one whose span matches",
          invalidated_reaims("docs/procedures/BUILD.md", two,
                             f"first {A_NEW} then {B_NEW} done",
                             [(a1, a1 + len(A_OLD), A_NEW),
                              (a2, a2 + len(B_OLD), B_NEW)]),
          [(B_OLD, B_NEW)])

    # THE SAME SPELLING TWICE, with only the SECOND occurrence rewritten. A
    # lookup that stops at the first occurrence finds no edit overlapping it and
    # reports the entry dead with no replacement -- the one thing this warning
    # exists to supply. `check-citations` already handles documents that spell an
    # anchor more than once ("spelled 2x in this document; all move together"),
    # so this is a shape the tree can produce, not a hypothetical.
    twice = f"see {B_OLD} and again {B_OLD} here"
    second = twice.rindex(B_OLD)
    DELIBERATE_REAIMS.clear()
    DELIBERATE_REAIMS.update({("docs/procedures/BUILD.md",
                              "synthetic/Two.txt:1", B_OLD): ""})
    check("a declaration spelled twice finds the replacement at the LATER occurrence",
          invalidated_reaims("docs/procedures/BUILD.md", twice,
                             f"see {B_NEW} and again {B_NEW} here",
                             [(second, second + len(B_OLD), B_NEW)]),
          [(B_OLD, B_NEW)])
    DELIBERATE_REAIMS.clear()
    DELIBERATE_REAIMS.update(saved)

    # --- 8c. EVERY DECLARATION STILL LANDS ON WHAT IT CLAIMS ----------------
    # A declaration switches the drift comparison OFF for its anchor. That is
    # its purpose and it cannot be otherwise -- a deliberate re-aim is textually
    # indistinguishable from drift. The consequence, until 2026-08-18, was that
    # NOTHING checked the aim: the run printed "verify the aim by hand" and
    # section 9 asserted only that the declared string appeared somewhere in its
    # document. Four anchors declared in one round with line numbers computed
    # before the file settled all pointed at unrelated lines and all stayed
    # green, because the declaration was exactly what stopped anyone looking.
    # Two MORE were found the moment this check existed.
    #
    # So the cases below drive the real resolver over the real declarations, and
    # then over a deliberately wrong one.
    real_problems, _unverifiable = verify_reaim_targets()
    check("every declared re-aim in this tree lands on what it claims",
          real_problems, [])

    saved = dict(DELIBERATE_REAIMS)
    try:
        DELIBERATE_REAIMS.clear()
        # A real file, a real line, an expectation that is NOT there.
        DELIBERATE_REAIMS[("docs/EXAMPLE.md", "CMakeLists.txt:1", "CMakeLists.txt:14")] = \
            "this-is-not-on-line-14"
        wrong, _ = verify_reaim_targets()
        check("a declaration whose expectation is absent from the cited lines is reported",
              len(wrong), 1)

        DELIBERATE_REAIMS.clear()
        DELIBERATE_REAIMS[("docs/EXAMPLE.md", "CMakeLists.txt:1", "CMakeLists.txt:14")] = \
            "project(Anamorph"
        right, _ = verify_reaim_targets()
        check("...and one whose expectation IS there is not", right, [])

        DELIBERATE_REAIMS.clear()
        DELIBERATE_REAIMS[("docs/EXAMPLE.md", "no/such/file.cpp:9", "no/such/file.cpp:1")] = \
            "anything"
        missing, _ = verify_reaim_targets()
        check("an unreadable cited file is a problem, not a pass", len(missing), 1)

        DELIBERATE_REAIMS.clear()
        DELIBERATE_REAIMS[("docs/EXAMPLE.md", "CMakeLists.txt:1", "CMakeLists.txt:14")] = ""
        none_declared, unver = verify_reaim_targets()
        check("an entry declaring no expectation is reported as unverifiable, not clean",
              (none_declared, len(unver)), ([], 1))

        # WHICH END IS RESOLVED, asserted rather than assumed. The base end names
        # a revision this tree is not, so resolving it would fail every correct
        # declaration: here the CURRENT end carries the token and the base end
        # does not, and the entry must come back clean.
        DELIBERATE_REAIMS.clear()
        # `CMakeLists.txt:1` is `cmake_minimum_required(...)` and `:14` is the
        # `project(...)` line, so the token below is on the CURRENT end only.
        DELIBERATE_REAIMS[("docs/EXAMPLE.md", "CMakeLists.txt:14", "CMakeLists.txt:1")] = \
            "cmake_minimum"
        end_choice, _ = verify_reaim_targets()
        check("verify_reaim_targets resolves the CURRENT end, not the base end",
              end_choice, [])
    finally:
        DELIBERATE_REAIMS.clear()
        DELIBERATE_REAIMS.update(saved)

    # --- 8e. A CITATION MUST CONTAIN WHAT IT SAYS IT CONTAINS ---------------
    # The check that closes the "wrong at the base" hole. Section 8c proves a
    # DECLARED expectation is verified; this proves the same for the expectation
    # a document writes inline, which is the only one most anchors have.
    #
    # DRIVEN ON SYNTHETIC TEXT against a REAL cited file, the way section 8c is.
    # A case that could only run over the real tree would go quiet the day the
    # tree is clean -- and holding the tree clean is this check's whole purpose,
    # so that is precisely when it would stop proving anything.
    check("every glossed citation in the opted-in documents lands on what it names",
          verify_glossed_anchors(), [])

    def glossed(body):
        return glossed_problems_in("docs/EXAMPLE.md", body)

    # CMakeLists.txt:14 is `project(Anamorph VERSION ... )`.
    check("a backticked gloss that IS on the cited line passes",
          glossed("see CMakeLists.txt:14 (`project`)"), [])
    check("...and one that is NOT there is reported",
          len(glossed("see CMakeLists.txt:14 (`definitelyNotOnLine14`)")), 1)
    check("a double-quoted gloss is read the same way",
          glossed('see CMakeLists.txt:14 ("Anamorph VERSION")'), [])
    check("...and fires when absent",
          len(glossed('see CMakeLists.txt:14 ("not that string at all")')), 1)

    # THE DECLINED SHAPES, which are most of what the documents write. A gloss
    # this tool does not recognise must assert NOTHING -- inventing a claim the
    # author did not make is the false-positive engine that gets a gate switched
    # off, and `(24 Hz timer)` is prose ABOUT a reference, not a claim about the
    # text at it.
    check("a prose parenthetical asserts nothing", glossed("see CMakeLists.txt:14 (24 Hz timer)"), [])
    check("...nor does a mixed one", glossed("see CMakeLists.txt:14 (`project` and more)"), [])
    check("...nor does an absent one", glossed("see CMakeLists.txt:14 and then prose"), [])

    # A qualified name is spelled with its scope in the document and without it
    # at the definition site; testing the last `::` component is what keeps three
    # correct citations from firing.
    check("a `::`-qualified gloss is satisfied by its last component",
          glossed("see CMakeLists.txt:14 (`Fictional::project`)"), [])
    # OWNERSHIP RUNS FIRST: `citations()` yields only TRACKED paths, so a gloss on
    # anything else is never looked at. Asserted as a case because "it did not
    # fire" and "it was never examined" are indistinguishable in a passing run.
    check("a gloss on an untracked path is not this tool's business",
          glossed("see no/such/file.cpp:1 (`anything`)"), [])

    # ...which is also why reaching the unreadable-file branch needs the path to
    # be TRACKED and absent -- the state a deleted-but-still-cited file leaves
    # behind. Constructed the way section 8c constructs a wrong declaration,
    # rather than by deleting a file.
    saved_tracked = TRACKED
    try:
        globals()["TRACKED"] = TRACKED + ("no/such/file.cpp",)
        check("a cited file that cannot be read is a problem, not a pass",
              len(glossed("see no/such/file.cpp:1 (`anything`)")), 1)
    finally:
        globals()["TRACKED"] = saved_tracked
    check("...and TRACKED is restored afterwards", "no/such/file.cpp" in TRACKED, False)

    # ADR-0006's source claims must remain visible to the gloss gate even when
    # another citation to the same file changes the drift check's pairing path.
    adr = "docs/architecture/design-decisions/ADR-0006-strict-serial-signal-chain.md"
    engine = "src/dsp/AnamorphEngine.cpp"
    adr_text = read(adr)

    def engine_claims(text):
        return [(whole, gloss_after(text, span))
                for whole, tracked, span, _anchors in citations(text)
                if tracked == engine and gloss_after(text, span) is not None]

    required = {"monoMaker.process", "soloMonitor.process"}
    claims = engine_claims(adr_text)
    check("ADR-0006 is opted into the gloss check", adr in GLOSS_CHECKED_DOCS, True)
    check("ADR-0006 names both call-site symbols",
          required.issubset({gloss for _whole, gloss in claims}), True)
    check("ADR-0006 call-site glosses resolve", glossed_problems_in(adr, adr_text), [])
    mono = next((whole for whole, gloss in claims if gloss == "monoMaker.process"),
                f"{engine}:1")
    solo = next((whole for whole, gloss in claims if gloss == "soloMonitor.process"),
                f"{engine}:1")
    both = f"{mono} (`monoMaker.process`), {solo} (`soloMonitor.process`)"
    wrong_mono = f"{engine}:1 (`monoMaker.process`), {solo} (`soloMonitor.process`)"
    wrong_solo = f"{mono} (`monoMaker.process`), {engine}:1 (`soloMonitor.process`)"
    absent = f"{mono} (`monoMaker.absentForCitationTest`), {solo} (`soloMonitor.process`)"
    check("serial call-site claims pass together", glossed(both), [])
    check("an unrelated Mono Maker anchor fails", [p[2] for p in glossed(wrong_mono)],
          ["monoMaker.process"])
    check("an unrelated Band Solo anchor fails", [p[2] for p in glossed(wrong_solo)],
          ["soloMonitor.process"])
    check("an absent symbol fails", [p[2] for p in glossed(absent)],
          ["monoMaker.absentForCitationTest"])
    added = f"{wrong_mono}, {engine}:2"
    check("the added same-path citation creates a count mismatch",
          len(citations(added)), len(citations(both)) + 1)
    check("an added citation cannot exempt an earlier wrong claim",
          [p[2] for p in glossed(added)], ["monoMaker.process"])
    check("a correct added same-path citation stays valid", glossed(f"{both}, {engine}:2"), [])
    def condition_lines(text):
        pattern = (r"\s*const\s+bool\s+monoMakerFault\s*=\s*p\.monoMakerEnable\s*&&\s*"
                   r"monoMaker\.process\s*\(.*\)\s*;\s*(?://.*)?")
        return [n for n, line in enumerate(text.splitlines(), 1)
                if re.fullmatch(pattern, line)]

    mono_condition = "const bool monoMakerFault = p.monoMakerEnable && monoMaker.process (L, R, n);"
    check("the Mono Maker fixture accepts ordinary spacing",
          condition_lines("    " + mono_condition), [1])
    check("the Mono Maker fixture accepts additional spacing",
          condition_lines(mono_condition.replace(" = ", "  =  ").replace("&&", "&&  ")), [1])
    check("the Mono Maker fixture accepts tabs",
          condition_lines("\t" + mono_condition.replace(" ", "\t")), [1])
    check("the Mono Maker fixture reports no match",
          condition_lines(mono_condition.replace("p.monoMakerEnable", "p.otherEnable")), [])
    check("the Mono Maker fixture reports multiple matches",
          condition_lines(mono_condition + "\n" + mono_condition), [1, 2])
    matches = condition_lines(read(engine))
    check("Mono Maker enable fixture has exactly one match", len(matches), 1)
    if len(matches) == 1:
        extra_gloss = f"{engine}:{matches[0]} (`p.monoMakerEnable`)"
        with_extra = f"{both}, {extra_gloss}"
        check("an additional gloss retains the required call-site claims",
              required.issubset({gloss for _whole, gloss in engine_claims(with_extra)}), True)
        check("an additional valid same-path gloss passes", glossed(with_extra), [])

    # A LISTED DOCUMENT THAT IS GONE is a finding, not a traceback. `read()`
    # returns contents or raises, so this branch is the only thing standing
    # between a deleted-but-still-listed entry and an uncaught FileNotFoundError.
    saved_docs = GLOSS_CHECKED_DOCS
    try:
        globals()["GLOSS_CHECKED_DOCS"] = GLOSS_CHECKED_DOCS + ("docs/NO_SUCH_DOC.md",)
        check("a listed document that cannot be read is reported, not raised",
              len(verify_glossed_anchors()), 1)
    finally:
        globals()["GLOSS_CHECKED_DOCS"] = saved_docs
    check("...and the document list is restored afterwards",
          "docs/NO_SUCH_DOC.md" in GLOSS_CHECKED_DOCS, False)

    # Exercise the actual --check entry point on a local, synthetic base. A
    # helper-only test cannot catch main() disconnecting the gloss verifier.
    try:
        with tempfile.TemporaryDirectory(prefix="anamorph-citations-") as temporary:
            fixture = Path(temporary) / ("citation-fixture" + os.pathsep + "separator")
            fixture.mkdir()
            copy_fixture_sources(fixture, set(TRACKED) | set(GLOSS_CHECKED_DOCS))
            # A deliberately invalid live-style entry makes isolation observable:
            # the unsanitized copy must fail and the fixture copy must run clean.
            poisoned_source = fixture_checker_source(read(__file__), ({"synthetic": "invalid"},))
            poisoned_checker = Path(temporary) / "poisoned-checker.py"
            fixture_checker = Path(temporary) / "fixture-checker.py"
            poisoned_checker.write_bytes(poisoned_source.encode("utf-8"))
            fixture_checker.write_bytes(fixture_checker_source(poisoned_source).encode("utf-8"))

            # Exercise both baseline source and diff decoding with real Git
            # output, without modifying the checked-out production source.
            fixture_engine = fixture / engine
            with fixture_engine.open("ab") as output:
                output.write("\r\n// citation fixture baseline \u2502\r// end\n".encode("utf-8"))
            # A non-document filename makes ls-files emit UTF-8 without asking
            # an ASCII filesystem locale to open that name as a Python string.
            fixture_name = b"citation-fixture-\xc3\xa9.bin"
            with open(os.path.join(os.fsencode(fixture), fixture_name), "wb") as output:
                output.write(b"fixture\n")
            unicode_doc = "docs/cafe-\u00e9.md"
            with open(os.path.join(os.fsencode(fixture), unicode_doc.encode("utf-8")), "wb") as output:
                output.write(f"Fixture\r\nSource: {engine}:2140\rEnd\n".encode("utf-8"))
            drift_doc = fixture / "docs/z-citation-drift.md"
            drift_original = f"Source: {engine}:2140\n"
            drift_doc.write_text(drift_original, encoding="utf-8")

            environment = fixture_environment(os.environ)

            def fixture_git(*arguments):
                result = subprocess.run(["git", *arguments],
                                        cwd=fixture, env=environment, capture_output=True)
                return decode_git_text(git_bytes(result)).strip()

            fixture_git("init", "-q")
            fixture_git("config", "core.quotepath", "true")
            fixture_git("add", "-A")
            fixture_git("-c", "user.name=Citation Test",
                        "-c", "user.email=citation-test@example.invalid",
                        "-c", "commit.gpgsign=false", "commit", "--quiet",
                        "--no-verify", "-m", "Synthetic citation baseline")
            base = fixture_git("rev-parse", "HEAD")
            command = [sys.executable, str(fixture_checker), "--check", "--base", base]
            poisoned = subprocess.run([sys.executable, str(poisoned_checker), "--check", "--base", base],
                                      cwd=fixture, env=environment, capture_output=True, text=True,
                                      encoding="utf-8", errors="strict")
            check("unsanitized fixture checker rejects the synthetic live entry", poisoned.returncode, 2)
            check("unsanitized fixture checker identifies the live entry",
                  "REVIEWED_CONTENT_TRANSITIONS entry 0" in poisoned.stderr, True)

            # The no-index unit probe must not inherit a caller repository's
            # local Git configuration either. Both probes use a disposable repo.
            local_config_repo = fixture / ("local-config-probe" + os.pathsep + "separator")
            local_config_repo.mkdir()
            fixture_git("-C", str(local_config_repo), "init", "-q")
            fixture_git("-C", str(local_config_repo), "config", "diff.algorithm",
                        "invalid-for-citation-control")
            local_probe_code = ("import importlib.util,os,subprocess,sys; "
                                "s=importlib.util.spec_from_file_location('citations',sys.argv[1]); "
                                "m=importlib.util.module_from_spec(s);s.loader.exec_module(m); "
                                "env=m.fixture_environment(os.environ) if sys.argv[2]=='isolated' else None; "
                                "exec(\"try:\\n p=m.normalized_line_map(['a','b',''],['new','a','b',''],env=env); "
                                "print('mapped',p(2))\\nexcept subprocess.CalledProcessError as e:\\n "
                                "print('git-status',e.returncode);sys.exit(1)\")")
            local_probe_environment = dict(environment, TMPDIR=str(local_config_repo),
                                           TEMP=str(local_config_repo), TMP=str(local_config_repo))
            def local_config_probe(mode):
                return subprocess.run([sys.executable, "-c", local_probe_code,
                                       str(fixture_checker), mode], cwd=local_config_repo,
                                      env=local_probe_environment, capture_output=True, text=True,
                                      encoding="utf-8", errors="strict")
            raw_local = local_config_probe("raw")
            check("local Git configuration poison reaches Git", raw_local.returncode, 1)
            check("local Git configuration poison reports its Git status", "git-status 128" in raw_local.stdout, True)
            isolated_local = local_config_probe("isolated")
            check("normalized mapping isolates repository-local Git configuration", isolated_local.returncode, 0)
            check("isolated local Git configuration preserves the mapping", "mapped 3" in isolated_local.stdout, True)
            if (raw_local.returncode == 1 and "git-status 128" in raw_local.stdout and
                    isolated_local.returncode == 0 and "mapped 3" in isolated_local.stdout):
                print("check-citations: repository-local Git isolation controls passed.")

            check("CLI baseline Git source contains UTF-8",
                  "\u2502" in fixture_git("show", f"{base}:{engine}"), True)
            architecture = "docs/architecture/ARCHITECTURE.md"
            check("CLI baseline Git documentation contains UTF-8",
                  "\u2502" in fixture_git("show", f"{base}:{architecture}"), True)
            check("CLI Git file enumeration includes the architecture document",
                  architecture in fixture_git("ls-files", "-z").split("\0"), True)
            check("CLI Git file enumeration contains a UTF-8 filename",
                  fixture_name.decode("utf-8") in fixture_git("ls-files", "-z").split("\0"), True)
            with fixture_engine.open("a", encoding="utf-8") as output:
                output.write("// citation fixture diff \u2500\n")
            check("CLI Git diff contains UTF-8",
                  "\u2500" in fixture_git("diff", "-U0", base, "--", engine), True)

            def fixture_check(env, revision=None):
                invocation = command if revision is None else command[:-1] + [revision]
                return subprocess.run(invocation, cwd=fixture, env=env,
                                      capture_output=True, text=True, encoding="utf-8",
                                      errors="strict")

            # This test-only child hook changes only implicit text-mode Popen
            # calls. It leaves explicit encodings and binary Git capture alone.
            # It can also inject raw Git diagnostics without changing Git or
            # the parent process. The delegated Git queries remain real.
            injected = fixture / "python-controls"
            injected.mkdir()
            hook = r"""
import os
import subprocess
import sys
_original_popen = subprocess.Popen

class FixturePopen(_original_popen):
    def __init__(self, args, *positional, **keywords):
        fault = os.environ.get('ANAMORPH_CITATION_GIT_FAULT', '')
        if isinstance(args, (list, tuple)) and len(args) >= 2 and \
                os.path.basename(os.fsdecode(args[0])).lower() in ('git', 'git.exe'):
            operation = args[1]
            target = os.fsencode(args[2]) if len(args) > 2 else b''
            new_doc = operation == 'show' and target.endswith(b':docs/a-new-\xc3\xa9.md')
            existing_doc = operation == 'show' and target.endswith(b':docs/cafe-\xc3\xa9.md')
            architecture = operation == 'show' and target.endswith(b':docs/architecture/ARCHITECTURE.md')
            status = None
            stderr = b'erro localizado \xe3\n'
            stdout = b''
            if new_doc and fault in ('new-ascii', 'new-localized', 'tree-failure'):
                status = 128
                if fault == 'new-ascii':
                    stderr = b'new file absent\n'
            elif existing_doc and fault == 'existing-show':
                status = 37
            elif operation == 'ls-tree' and fault == 'tree-failure':
                status = 42
            elif operation == 'diff' and fault == 'diff-failure':
                status = 42
            elif operation == 'diff' and fault == 'normalized-diff-failure' and '--no-index' in args:
                status = 42
            elif operation == 'diff' and fault == 'normalized-diff-no-hunks' and '--no-index' in args:
                status = 1
            elif operation == 'diff' and fault == 'normalized-diff-malformed' and '--no-index' in args:
                status, stdout, stderr = 0, b'\xff', b''
            elif operation == 'ls-files' and fault == 'files-failure':
                status = 42
            elif architecture and fault == 'malformed-success':
                status, stdout, stderr = 0, b'\xff', b''
            if status is not None or (architecture and fault == 'success-warning'):
                trace = os.environ.get('ANAMORPH_CITATION_GIT_TRACE')
                if trace:
                    with open(trace, 'a', encoding='ascii') as output:
                        output.write(operation + '\n')
            if status is not None:
                code = ("import os,sys;os.write(1,bytes.fromhex(sys.argv[1]));"
                        "os.write(2,bytes.fromhex(sys.argv[2]));sys.exit(int(sys.argv[3]))")
                args = [sys.executable, '-I', '-c', code, stdout.hex(), stderr.hex(), str(status)]
            elif architecture and fault == 'success-warning':
                code = ("import os,subprocess,sys;p=subprocess.run(sys.argv[1:],capture_output=True);"
                        "os.write(1,p.stdout);os.write(2,p.stderr+bytes.fromhex('e3'));sys.exit(p.returncode)")
                args = [sys.executable, '-I', '-c', code, *args]
        if (os.environ.get('ANAMORPH_CITATION_ASCII_DEFAULT') == '1' and
                (keywords.get('text') or keywords.get('universal_newlines')) and
                keywords.get('encoding') is None):
            keywords['encoding'] = 'ascii'
        super().__init__(args, *positional, **keywords)

subprocess.Popen = FixturePopen
"""
            (injected / "sitecustomize.py").write_text(hook, encoding="ascii")

            locale_env = dict(environment, LC_ALL="C", LANG="C", PYTHONUTF8="0",
                              PYTHONCOERCECLOCALE="0")
            probe_code = ("import locale, subprocess, sys; "
                          "p = subprocess.Popen(['git', '--version'], stdout=subprocess.PIPE, text=True); "
                          "encoding = p.stdout.encoding; p.communicate(); "
                          "q = subprocess.Popen(['git', '--version'], stdout=subprocess.PIPE, "
                          "text=True, encoding='utf-8'); explicit = q.stdout.encoding; q.communicate(); "
                          "b = subprocess.Popen(['git', '--version'], stdout=subprocess.PIPE); "
                          "binary = str(getattr(b.stdout, 'encoding', None)); b.communicate(); "
                          "print('|'.join((locale.getpreferredencoding(False), encoding, "
                          "str(sys.flags.utf8_mode), sys.stdout.encoding, sys.stderr.encoding, "
                          "explicit, binary)))")

            def probe_encoding(env):
                result = subprocess.run([sys.executable, "-c", probe_code], cwd=fixture, env=env,
                                        capture_output=True, text=True, encoding="utf-8",
                                        errors="strict", check=True)
                return result.stdout.strip().split("|")

            probe = probe_encoding(locale_env)
            if probe[1].lower().replace("-", "") == "utf8":
                locale_env["PYTHONPATH"] = injected.name
                locale_env["ANAMORPH_CITATION_ASCII_DEFAULT"] = "1"
                probe = probe_encoding(locale_env)
            check("CLI locale control disables Python UTF-8 mode", probe[2], "0")
            check("CLI locale control uses a non-UTF-8 subprocess default",
                  probe[1].lower().replace("-", "") != "utf8", True)
            check("CLI child stdout and stderr use UTF-8",
                  [part.lower().replace("-", "") for part in probe[3:5]], ["utf8", "utf8"])
            print(f"check-citations: CLI locale control: locale={probe[0]}, "
                  f"subprocess={probe[1]}, utf8_mode={probe[2]}, streams={probe[3]}/{probe[4]}.")

            # Exercise the fallback even on machines whose C locale is already
            # non-UTF-8. Python UTF-8 mode supplies a portable UTF-8 default if
            # C.UTF-8 is unavailable; Linux normally measures mode zero here.
            forced_env = dict(environment, LC_ALL="C.UTF-8", LANG="C.UTF-8",
                              PYTHONUTF8="0", PYTHONCOERCECLOCALE="0")
            before = probe_encoding(forced_env)
            if before[1].lower().replace("-", "") != "utf8":
                forced_env["PYTHONUTF8"] = "1"
                before = probe_encoding(forced_env)
            check("CLI fallback starts with a UTF-8 subprocess default",
                  before[1].lower().replace("-", ""), "utf8")
            forced_env["PYTHONPATH"] = injected.name
            forced_env["ANAMORPH_CITATION_ASCII_DEFAULT"] = "1"
            after = probe_encoding(forced_env)
            check("CLI fallback changes the actual implicit subprocess encoding",
                  after[1].lower(), "ascii")
            check("CLI fallback preserves explicit UTF-8 subprocess encoding",
                  after[5].lower().replace("-", ""), "utf8")
            check("CLI fallback preserves binary subprocess capture", after[6], "None")
            check("CLI fallback preserves child stdout and stderr encoding",
                  [part.lower().replace("-", "") for part in after[3:5]], ["utf8", "utf8"])
            print(f"check-citations: CLI fallback control: before={before[1]}, after={after[1]}, "
                  f"utf8_mode={after[2]}, streams={after[3]}/{after[4]}.")

            enumeration_code = ("import importlib.util, sys; "
                                "s = importlib.util.spec_from_file_location('citations', sys.argv[1]); "
                                "m = importlib.util.module_from_spec(s); s.loader.exec_module(m); "
                                "print('enumerated' if 'docs/cafe-\\u00e9.md' in m.doc_files() else 'missing')")
            enumeration = subprocess.run([sys.executable, "-c", enumeration_code,
                                          str(fixture_checker)], cwd=fixture,
                                         env=locale_env, capture_output=True, text=True,
                                         encoding="utf-8", errors="strict")
            check("CLI locale Git file enumeration exits successfully", enumeration.returncode, 0)
            check("CLI locale Git file enumeration reaches its result",
                  enumeration.stdout.strip(), "enumerated")

            fixture_adr = fixture / adr
            original = fixture_adr.read_text(encoding="utf-8")
            targets = (("monoMaker.process", mono), ("soloMonitor.process", solo))

            def selected_gloss(text, symbol, anchor):
                return next(((span, gloss_match(text, span))
                             for whole, tracked, span, _anchors in citations(text)
                             if tracked == engine and whole == anchor and
                             gloss_after(text, span) == symbol), None)

            def gloss_value_span(target):
                span, match = target
                group = 1 if match.group(1) is not None else 2
                return span[1] + match.start(group), span[1] + match.end(group)

            variants = []
            for first_quote, second_quote in (("`", "`"), ('"', '"'),
                                               ("`", '"'), ('"', "`")):
                text = original
                for (symbol, anchor), quote in zip(targets, (first_quote, second_quote)):
                    target = selected_gloss(text, symbol, anchor)
                    check(f"CLI quote fixture identifies the {symbol} citation", target is not None, True)
                    if target is None:
                        break
                    start, end = gloss_value_span(target)
                    text = text[:start - 1] + quote + text[start:end] + quote + text[end + 1:]
                else:
                    variants.append((f"ambient {first_quote}{second_quote}", environment, text))

            spaced = original
            for symbol, anchor in targets:
                target = selected_gloss(spaced, symbol, anchor)
                check(f"CLI spacing fixture identifies the {symbol} citation", target is not None, True)
                if target is None:
                    break
                start, _end = gloss_value_span(target)
                spaced = spaced[:start - 2] + " \t " + spaced[start - 2:]
            else:
                variants.append(("ambient whitespace", environment, spaced))

            # A repeated valid claim and identical earlier prose must not move
            # either mutation away from its selected citation.
            repeated = ("Earlier fixture prose (`monoMaker.process`).\n\n" + original +
                        f"\nAdditional fixture: `{mono}` (`monoMaker.process`).\n")
            variants.append(("ambient repeated", environment, repeated))
            variants.append(("non-UTF-8", locale_env, original))
            variants.append(("forced fallback", forced_env, original))
            check("CLI fixture constructs all eight variants", len(variants), 8)
            cli_passed = len(variants) == 8
            clean_runs = negative_runs = 0
            for label, env, baseline in variants:
                fixture_adr.write_text(baseline, encoding="utf-8")
                clean = fixture_check(env)
                clean_runs += 1
                reached = "anchor(s) still point at the same text" in clean.stdout
                check(f"CLI {label} clean baseline exits successfully", clean.returncode, 0)
                check(f"CLI {label} clean baseline reaches drift comparison", reached, True)
                cli_passed = cli_passed and clean.returncode == 0 and reached
                for symbol, anchor in targets:
                    # Select a recognized gloss by its own citation span. Earlier
                    # identical prose and other valid glosses cannot redirect it.
                    target = selected_gloss(baseline, symbol, anchor)
                    check(f"CLI {label} fixture identifies the {symbol} citation", target is not None, True)
                    if target is None:
                        cli_passed = False
                        continue
                    start, end = gloss_value_span(target)
                    missing = symbol + ".absentForCliControl"
                    mutated = baseline[:start] + missing + baseline[end:]
                    check(f"CLI {label} mutation preserves citation anchors",
                          [item[0] for item in citations(mutated)],
                          [item[0] for item in citations(baseline)])
                    other = required - {symbol}
                    check(f"CLI {label} mutation retains the other required claim",
                          other.issubset({gloss for _whole, gloss in engine_claims(mutated)}), True)
                    fixture_adr.write_text(mutated, encoding="utf-8")
                    result = fixture_check(env)
                    negative_runs += 1
                    diagnostic = f"::error::{adr}: the citation {anchor} names '{missing}'"
                    check(f"CLI {label} rejects the invalid {symbol} gloss", result.returncode, 2)
                    check(f"CLI {label} identifies the invalid {symbol} gloss",
                          diagnostic in result.stderr, True)
                    cli_passed = cli_passed and result.returncode == 2 and diagnostic in result.stderr
            check("CLI fixture ran every clean control", clean_runs, 8)
            check("CLI fixture ran every negative control", negative_runs, 16)
            cli_passed = cli_passed and clean_runs == 8 and negative_runs == 16
            if cli_passed:
                print("check-citations: CLI gloss controls passed (eight clean, sixteen rejected).")

            # Exercise actual CLI exits with non-UTF-8 Git diagnostics. The
            # new document is staged after the baseline; ls-tree is real and
            # must distinguish it from the quoted existing Unicode path.
            fixture_adr.write_text(original, encoding="utf-8")
            new_doc = "docs/a-new-\u00e9.md"
            with open(os.path.join(os.fsencode(fixture), new_doc.encode("utf-8")), "wb") as output:
                output.write(b"A new document.\n")
            fixture_git("add", filesystem_path(new_doc))

            def fault_check(label, expected, marker, revision=None):
                trace = fixture / "git-fault-trace"
                trace.unlink(missing_ok=True)
                fault_env = dict(locale_env, PYTHONPATH=injected.name,
                                 ANAMORPH_CITATION_GIT_FAULT=label,
                                 ANAMORPH_CITATION_GIT_TRACE=str(trace))
                result = fixture_check(fault_env, revision)
                check(f"CLI Git {label} exit", result.returncode, expected)
                check(f"CLI Git {label} diagnostic", marker in result.stdout + result.stderr, True)
                operations = {
                    "new-ascii": "show", "new-localized": "show", "existing-show": "show",
                    "tree-failure": "ls-tree", "diff-failure": "diff", "files-failure": "ls-files",
                    "success-warning": "show", "malformed-success": "show",
                    "normalized-diff-failure": "diff", "normalized-diff-no-hunks": "diff",
                    "normalized-diff-malformed": "diff",
                }
                if label in operations:
                    observed = trace.read_text(encoding="ascii").splitlines() if trace.exists() else []
                    check(f"CLI Git {label} injected the intended command",
                          operations[label] in observed, True)

            fault_check("new-ascii", 0, "anchor(s) still point at the same text")
            fault_check("new-localized", 0, "anchor(s) still point at the same text")
            fault_check("existing-show", 2, r"Git command failed (37): erro localizado \xe3")
            fault_check("tree-failure", 2, r"Git command failed (42): erro localizado \xe3")
            fault_check("diff-failure", 2, r"Git command failed (42): erro localizado \xe3")
            fault_check("files-failure", 2, r"Git command failed (42): erro localizado \xe3")
            fault_check("success-warning", 0, "anchor(s) still point at the same text")
            fault_check("malformed-success", 2, "invalid UTF-8 repository or Git text")
            fault_check("invalid-base", 2, "Git command failed", "no/such/revision")

            fixture_adr.write_bytes(original.encode("utf-8") + b"\xff")
            fault_check("malformed-working", 2, "invalid UTF-8 repository or Git text")
            fixture_adr.write_text(original, encoding="utf-8")
            new_doc_path = os.path.join(os.fsencode(fixture), new_doc.encode("utf-8"))
            with open(new_doc_path, "wb") as output:
                output.write(b"A new invalid document.\xff\n")
            fault_check("malformed-new-working", 2, "invalid UTF-8 repository or Git text")
            with open(new_doc_path, "wb") as output:
                output.write(b"A new document.\n")
            drift_doc.write_text(f"Source: {engine}:1\n", encoding="utf-8")
            fault_check("new-localized", 1, "docs/z-citation-drift.md")
            drift_doc.write_text(drift_original, encoding="utf-8")
            print("check-citations: Git stream controls executed (12 CLI cases).")

            # Git counts LF-delimited physical lines; read() also accepts lone
            # CR. Exercise an actual repair when those two line counts differ.
            scope = fixture / "src/dsp/ScopeBuffer.h"
            scope_cr = scope.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r")
            scope.write_bytes(scope_cr)
            cr_doc = fixture / "docs/CR_LINE_FIXTURE.md"
            cr_doc.write_bytes("Diagram \u2502\rSource: src/dsp/ScopeBuffer.h:10.\rEnd\r".encode("utf-8"))
            fixture_git("add", "src/dsp/ScopeBuffer.h", "docs/CR_LINE_FIXTURE.md")
            fixture_git("-c", "user.name=Citation Test", "-c", "user.email=citation-test@example.invalid",
                        "-c", "commit.gpgsign=false", "commit", "--quiet", "--no-verify",
                        "-m", "Synthetic CR-only baseline")
            cr_base = fixture_git("rev-parse", "HEAD")
            scope.write_bytes(b"// inserted CR line\r" + scope_cr)
            cr_check = fixture_check(locale_env, cr_base)
            check("CLI lone-CR source detects drift", cr_check.returncode, 1)
            check("CLI lone-CR source maps the new line",
                  "src/dsp/ScopeBuffer.h:10 -> src/dsp/ScopeBuffer.h:11" in cr_check.stdout, True)
            cr_fix = subprocess.run([sys.executable, str(fixture_checker),
                                     "--fix", "--base", cr_base], cwd=fixture, env=locale_env,
                                    capture_output=True, text=True, encoding="utf-8", errors="strict")
            check("CLI lone-CR source repair exits successfully", cr_fix.returncode, 0)
            check("CLI lone-CR repair preserves document bytes and updates the anchor",
                  cr_doc.read_bytes(), "Diagram \u2502\rSource: src/dsp/ScopeBuffer.h:11.\rEnd\r".encode("utf-8"))
            cr_after = fixture_check(locale_env, cr_base)
            check("CLI lone-CR source passes after repair", cr_after.returncode, 0)
            check("CLI lone-CR repair reaches drift comparison",
                  "anchor(s) still point at the same text" in cr_after.stdout, True)
            fault_check("normalized-diff-failure", 2, r"Git command failed (42): erro localizado \xe3", cr_base)
            fault_check("normalized-diff-no-hunks", 2, r"Git command failed (1): erro localizado \xe3", cr_base)
            fault_check("normalized-diff-malformed", 2, "invalid UTF-8 repository or Git text", cr_base)
            print("check-citations: lone-CR source repair controls executed.")
    except (OSError, UnicodeError, subprocess.CalledProcessError) as error:
        check(f"CLI integration fixture setup succeeded ({error})", False, True)

    # The separate driver invokes this exact checker in disposable Git trees;
    # it never invokes --self-test and never edits the active checkout.
    driver = checked_file_path(Path(__file__).with_name("test-citation-integrity.py"))
    try:
        # The complete disposable-Git matrix starts many processes. Native
        # Windows requires a larger bounded window; all assertions still run.
        integrity_timeout = 900 if os.name == "nt" else 300
        integrity = subprocess.run([sys.executable, str(driver), str(Path(__file__).resolve())],
                                   env=fixture_environment(os.environ), capture_output=True,
                                   text=True, encoding="utf-8", errors="strict", timeout=integrity_timeout)
    except subprocess.TimeoutExpired:
        check("citation integrity integration completes within its bound", False, True)
    else:
        print(integrity.stdout, end="")
        if integrity.returncode:
            print(integrity.stderr, end="", file=sys.stderr)
        check("citation integrity integration passes", integrity.returncode, 0)
        check("citation integrity integration reached its completion marker",
              "check-citations: integrity integration passed (" in integrity.stdout, True)

    # --- 8d. THE AIM CHECK MUST NOT DISABLE THE REPAIR PATH ------------------
    # Section 8c gave this tool a check on its own declarations. It was wired
    # in ahead of everything else and returned 2 for EVERY mode, which stopped
    # `--fix` from repairing the citations that had nothing to do with the
    # declaration. Measured on a worktree at 33333fe: inserting ONE line into
    # `build.yml` misaimed three declared entries, two of them single-line
    # anchors, and `--fix` exited 2 having rewritten nothing at all. With the
    # split below it re-anchors the unrelated drift and still exits 2.
    #
    # Three decisions come out of this, and they fail in different directions:
    # stopping `--fix` is the defect being fixed; letting `--fix` report SUCCESS
    # over a misaimed declaration would be a worse one; and rewriting a document
    # that OWNS a misaimed declaration corrupts it. The cases below pin the first
    # behaviourally and the other two at their call sites -- see the note there
    # for why, and for what that does not cover.
    P = [("docs/EXAMPLE.md", "CMakeLists.txt:14", "x", "why")]
    check("--check STOPS on a misaimed declaration", reaim_stops_the_run(P, False), True)
    check("--fix does NOT stop on one -- the rest of the run is still repairable",
          reaim_stops_the_run(P, True), False)
    check("no misaimed declaration, no stop (--check)", reaim_stops_the_run([], False), False)
    check("no misaimed declaration, no stop (--fix)", reaim_stops_the_run([], True), False)
    check("--fix that carried past a misaimed declaration still FAILS",
          fix_exit_code(0, P), 2)
    check("...and still fails when it also left unmappable citations",
          fix_exit_code(3, P), 2)
    check("a clean --fix succeeds", fix_exit_code(0, []), 0)
    check("an unmappable citation alone still fails --fix", fix_exit_code(1, []), 2)

    # --- 8g. EVERY ASSERTED PIN VALUE IS GUARDED, AND COMPARED EXACTLY --------
    # TWO DEFECTS ARE PINNED HERE, both false NEGATIVES in the guard added the
    # day before this section was rewritten:
    #
    #   1. ONE GLOSS PAID FOR TWO VALUES. The pin is two independent assignments
    #      -- a readable version and an immutable object id -- and the guard was
    #      keyed to the version's line alone. A bump that moved both, documented
    #      by a document that updated only the version, passed with nothing
    #      reported. That is the Devin regression, case (H) below.
    #   2. CONTAINMENT WAS MISTAKEN FOR EQUALITY. `gloss in line_text` made
    #      `9.0.2` "match" a source reading `9.0.20`, case (D).
    #
    # Driven over a SYNTHETIC tree through the real functions, with `read`
    # substituted the way section 8d substitutes `verify_reaim_targets`, so the
    # cases survive the next real bump unchanged.
    saved_read = globals()["read"]
    saved_vl3, saved_docs3, saved_tracked3 = (dict(VERSIONED_LINES),
                                              GLOSS_CHECKED_DOCS, TRACKED)
    try:
        tree = {}
        globals()["read"] = lambda path: tree[path] if path in tree else saved_read(path)
        globals()["TRACKED"] = TRACKED + ("PIN.cmake",)
        globals()["GLOSS_CHECKED_DOCS"] = ("PINDOC.md",)

        SHA_A = "abcdef0123456789abcdef0123456789abcdef01"
        SHA_B = "1234567890abcdef1234567890abcdef12345678"

        def declare():
            VERSIONED_LINES.clear()
            VERSIONED_LINES[("PIN.cmake", 2)] = ("PIN_VERSION", GLOSS_GUARD, EXACT)
            VERSIONED_LINES[("PIN.cmake", 3)] = ("PIN_TAG", GLOSS_GUARD, ABBREV_HEX)

        def source(v, sha):
            return ("# the pin\n"
                    f'set(PIN_VERSION "{v}" CACHE STRING "readable version")\n'
                    f'set(PIN_TAG "{sha}" CACHE STRING "commit of tag {v}")\n')

        def doc(v_claim, sha_claim):
            return (f"The pin is {v_claim} — PIN.cmake:2 (`{v_claim}`), "
                    f"commit — PIN.cmake:3 (`{sha_claim}`).\n")

        def clean():
            return not verify_versioned_lines() and not verify_glossed_anchors()

        declare()

        # (A) MATCHING VERSION AND MATCHING TAG.
        tree["PIN.cmake"], tree["PINDOC.md"] = source("9.0.2", SHA_A), doc("9.0.2", SHA_A[:7])
        check("A — a document matching both asserted values passes", clean(), True)
        check("A — and each line is watched on its own",
              (len(versioned_line_claims()[("PIN.cmake", 2)]),
               len(versioned_line_claims()[("PIN.cmake", 3)])), (1, 1))

        # (B) VERSION UPDATED, TAG STALE — the shape Devin reported. The version
        #     claim is live and must NOT pay for the object id.
        tree["PIN.cmake"] = source("9.0.3", SHA_B)
        tree["PINDOC.md"] = doc("9.0.3", SHA_A[:7])
        check("B — a stale tag fails even though the version is current", clean(), False)
        check("B — the version stays paired…",
              len(versioned_line_claims()[("PIN.cmake", 2)]), 1)
        check("B — …and the TAG is the line reported unpaired",
              [(pth, ln) for pth, ln, _t, _w in verify_versioned_lines()], [("PIN.cmake", 3)])

        # (C) TAG UPDATED, VERSION STALE — the mirror, and it must fail on the
        #     version alone.
        tree["PINDOC.md"] = doc("9.0.2", SHA_B[:7])
        check("C — a stale version fails even though the tag is current", clean(), False)
        check("C — the tag stays paired…",
              len(versioned_line_claims()[("PIN.cmake", 3)]), 1)
        check("C — …and the VERSION is the line reported unpaired",
              [(pth, ln) for pth, ln, _t, _w in verify_versioned_lines()], [("PIN.cmake", 2)])

        # (D) 9.0.2 CLAIMED, 9.0.20 ASSIGNED. Containment says yes; equality says
        #     no, and equality is the correct answer.
        tree["PIN.cmake"] = source("9.0.20", SHA_A)
        tree["PINDOC.md"] = doc("9.0.2", SHA_A[:7])
        check("D — a claim of 9.0.2 does not match a source of 9.0.20", clean(), False)
        check("D — the mismatch is on the version line",
              [(pth, ln) for pth, ln, _t, _w in verify_versioned_lines()], [("PIN.cmake", 2)])
        check("D — and the predicate itself says so",
              claim_matches("9.0.2", "9.0.20", EXACT), False)

        # (E) THE OTHER DIRECTION. Containment already rejected this one; it is
        #     asserted so a "fix" that swapped the operands cannot pass.
        tree["PIN.cmake"] = source("9.0.2", SHA_A)
        tree["PINDOC.md"] = doc("9.0.20", SHA_A[:7])
        check("E — a claim of 9.0.20 does not match a source of 9.0.2", clean(), False)
        check("E — and the predicate itself says so",
              claim_matches("9.0.20", "9.0.2", EXACT), False)

        # (F) A HISTORICAL RECORD IS NOT A CURRENT CLAIM. ADR-0022 and ADR-0026
        #     cite this block and name 9.0.0 and 9.0.1 on purpose. They are not
        #     opted in to the gloss check, so they carry no claim and are asked
        #     for nothing -- and their citations keep resolving, because the
        #     drift suppression is what `VERSIONED_LINES` is for.
        tree["PIN.cmake"] = source("9.0.2", SHA_A)
        tree["PINDOC.md"] = doc("9.0.2", SHA_A[:7])
        tree["ADR-OLD.md"] = "At the time this was written the pin was 9.0.1 — PIN.cmake:2-3.\n"
        check("F — the current documents still pass", clean(), True)
        check("F — a historical record naming 9.0.1 is asked for nothing",
              glossed_problems_in("ADR-OLD.md", tree["ADR-OLD.md"]), [])
        check("F — …and its anchor is still excused from the drift comparison",
              anchor_still_right("PIN.cmake",
                                 {"PIN.cmake": source("9.0.1", SHA_B).split("\n")},
                                 {"PIN.cmake": source("9.0.2", SHA_A).split("\n")},
                                 2, None, 2, None), True)
        check("F — and a historical record is NOT counted as a current claim",
              all(d != "ADR-OLD.md"
                  for v in versioned_line_claims().values() for d, _w, _g in v), True)

        # (G) A TOKEN-ONLY GLOSS. `(`PIN_VERSION`)` names the variable, not the
        #     value assigned to it, so it establishes no claim -- and since
        #     2026-09-18 it is also a FINDING rather than merely a non-payment.
        #     Before that the containment resolver said "the token is in the
        #     cited text" and let it through silently; a gloss that covers a
        #     guarded line is a claim about that line's value and is now compared
        #     as one. This case previously asserted the silence, and the change
        #     of expectation is the point: an opted-in current document citing a
        #     guarded line has to say what the line assigns.
        tree["PINDOC.md"] = ("The pin is PIN.cmake:2 (`PIN_VERSION`), "
                             f"commit — PIN.cmake:3 (`{SHA_A[:7]}`).\n")
        check("G — a gloss naming only the token is reported, not resolved",
              [(d, w, e) for d, w, e, _why in verify_glossed_anchors()],
              [("PINDOC.md", "PIN.cmake:2", "PIN_VERSION")])
        check("G — …and establishes no value-bearing claim",
              len(versioned_line_claims()[("PIN.cmake", 2)]), 0)
        check("G — …so the version line is reported unpaired as well",
              [(pth, ln) for pth, ln, _t, _w in verify_versioned_lines()], [("PIN.cmake", 2)])

        # (H) THE PRIMARY REGRESSION, isolated: the document's ONLY claim is the
        #     version, and it is correct. The tag must still fail.
        tree["PINDOC.md"] = "The pin is 9.0.2 — PIN.cmake:2-3 (`9.0.2`).\n"
        check("H — a correct version gloss does not pay for the object id",
              [(pth, ln) for pth, ln, _t, _w in verify_versioned_lines()], [("PIN.cmake", 3)])
        check("H — the version line is paired by it, so the failure is the tag's alone",
              len(versioned_line_claims()[("PIN.cmake", 2)]), 1)

        # ------------------------------------------------------------------
        # TWO CURRENT DOCUMENTS, AND THE HOLE BETWEEN "SOMETHING WATCHES THIS
        # LINE" AND "THIS DOCUMENT IS RIGHT" (2026-09-18).
        #
        # Everything above has ONE opted-in document, so the global watcher and
        # the individual claim were the same fact and the difference could not
        # show. Devin's case needs two: one document updated by the bump, one
        # left behind. Pre-fix, `versioned_line_claims` found the updated one and
        # `glossed_problems_in` resolved the stale one by containment -- `9.0.2`
        # IS a substring of a source reading `9.0.20` -- so the run was green
        # with a document that was wrong. These cases fail against that
        # implementation and are the reason the per-citation comparison exists.
        #
        # Each one asserts WHICH DOCUMENT is named, never a count: reporting
        # "one problem" would pass just as well if the gate blamed the innocent
        # document, and the operator has to know which file to edit.
        saved_docs4 = GLOSS_CHECKED_DOCS
        globals()["GLOSS_CHECKED_DOCS"] = ("PINDOC.md", "PINDOC2.md")
        try:
            def stale_report():
                return sorted((d, w, e) for d, w, e, _why in verify_glossed_anchors())

            # (I) BOTH CURRENT. The baseline the rest is measured against.
            tree["PIN.cmake"] = source("9.0.20", SHA_A)
            tree["PINDOC.md"] = doc("9.0.20", SHA_A[:7])
            tree["PINDOC2.md"] = doc("9.0.20", SHA_A[:7])
            check("I — two documents that both match the source pass", clean(), True)
            check("I — and both are counted as watchers of the version line",
                  sorted(d for d, _w, _g in versioned_line_claims()[("PIN.cmake", 2)]),
                  ["PINDOC.md", "PINDOC2.md"])

            # (J) THE REPORTED CASE. Source 9.0.20; one document says 9.0.20,
            #     the other still says 9.0.2. Containment called that a match.
            tree["PINDOC2.md"] = doc("9.0.2", SHA_A[:7])
            check("J — a stale prefix claim is NOT hidden by a current document",
                  stale_report(), [("PINDOC2.md", "PIN.cmake:2", "9.0.2")])
            check("J — the version line still HAS a watcher, so the line-level "
                  "check alone would have passed",
                  len(versioned_line_claims()[("PIN.cmake", 2)]), 1)
            check("J — …and the innocent document is not blamed",
                  all(d != "PINDOC.md" for d, _w, _e in stale_report()), True)

            # (K) THE OTHER DIRECTION of the prefix pair: source 9.0.2, the stale
            #     document says 9.0.20. Neither ordering may be accepted.
            tree["PIN.cmake"] = source("9.0.2", SHA_A)
            tree["PINDOC.md"] = doc("9.0.2", SHA_A[:7])
            tree["PINDOC2.md"] = doc("9.0.20", SHA_A[:7])
            check("K — 9.0.20 claimed against a source of 9.0.2 is reported",
                  stale_report(), [("PINDOC2.md", "PIN.cmake:2", "9.0.20")])

            # (L) THE SAME HOLE ON THE OBJECT ID, which has an ABBREVIATION
            #     policy and must not lose it to containment: a 6-character
            #     prefix is below `MIN_ABBREV`, and an interior slice is not a
            #     prefix at all. Both are substrings of the live id.
            tree["PINDOC2.md"] = doc("9.0.2", SHA_A[:6])
            check("L — a below-floor abbreviation is reported, not contained",
                  stale_report(), [("PINDOC2.md", "PIN.cmake:3", SHA_A[:6])])
            tree["PINDOC2.md"] = doc("9.0.2", SHA_A[8:20])
            check("L — an interior slice of the live id is reported too",
                  stale_report(), [("PINDOC2.md", "PIN.cmake:3", SHA_A[8:20])])
            check("L — …and the tag line still has its watcher from the other doc",
                  [d for d, _w, _g in versioned_line_claims()[("PIN.cmake", 3)]],
                  ["PINDOC.md"])

            # (M) A CURRENT VERSION WITH A STALE TAG, across two documents: the
            #     version claims are both right and neither pays for the id.
            tree["PIN.cmake"] = source("9.0.3", SHA_B)
            tree["PINDOC.md"] = doc("9.0.3", SHA_B[:7])
            tree["PINDOC2.md"] = doc("9.0.3", SHA_A[:7])
            check("M — a stale tag is reported against the document that holds it",
                  stale_report(), [("PINDOC2.md", "PIN.cmake:3", SHA_A[:7])])
            check("M — …and the version line is reported by nobody",
                  [e for _d, w, e in stale_report() if w == "PIN.cmake:2"], [])

            # (N) EVERY STALE DOCUMENT IS NAMED, not the first one found.
            tree["PINDOC.md"] = doc("9.0.2", SHA_A[:7])
            tree["PINDOC2.md"] = doc("9.0.2", SHA_A[:7])
            check("N — two stale documents produce two reports, one per document",
                  stale_report(),
                  [("PINDOC.md", "PIN.cmake:2", "9.0.2"),
                   ("PINDOC.md", "PIN.cmake:3", SHA_A[:7]),
                   ("PINDOC2.md", "PIN.cmake:2", "9.0.2"),
                   ("PINDOC2.md", "PIN.cmake:3", SHA_A[:7])])
            check("N — and with no watcher left, the line-level check fires too",
                  [(pth, ln) for pth, ln, _t, _w in verify_versioned_lines()],
                  [("PIN.cmake", 2), ("PIN.cmake", 3)])

            # (O) HISTORICAL RECORDS ARE UNAFFECTED BY ALL OF IT. The strictness
            #     is a property of being opted in, not of citing the line: the
            #     record below names the old version beside two current
            #     documents that are correct, and is asked for nothing.
            tree["PIN.cmake"] = source("9.0.2", SHA_A)
            tree["PINDOC.md"] = doc("9.0.2", SHA_A[:7])
            tree["PINDOC2.md"] = doc("9.0.2", SHA_A[:7])
            record = "When this was written the pin was 9.0.1 — PIN.cmake:2 (`9.0.1`).\n"
            tree["ADR-OLD.md"] = record
            check("O — the current documents pass", clean(), True)
            check("O — and the historical record is never asked: it is not opted in",
                  [d for d, _w, _e in stale_report() if d == "ADR-OLD.md"], [])
            check("O — …its anchor still resolves through the drift suppression",
                  anchor_still_right("PIN.cmake",
                                     {"PIN.cmake": source("9.0.1", SHA_B).split("\n")},
                                     {"PIN.cmake": source("9.0.2", SHA_A).split("\n")},
                                     2, None, 2, None), True)
            check("O — …and the SAME text inside an opted-in document does fail, "
                  "so the difference is the opt-in and not the words",
                  [(d, w, e) for d, w, e, _why in glossed_problems_in("PINDOC2.md", record)],
                  [("PINDOC2.md", "PIN.cmake:2", "9.0.1")])
        finally:
            globals()["GLOSS_CHECKED_DOCS"] = saved_docs4
            tree.pop("PINDOC2.md", None)
            tree.pop("ADR-OLD.md", None)
            tree["PIN.cmake"] = source("9.0.2", SHA_A)
            tree["PINDOC.md"] = doc("9.0.2", SHA_A[:7])

        # ABBREVIATION IS SYNTAX, NOT SLACK. A short prefix, a non-hex claim and a
        # wrong id are all refused; git's own 7-character abbreviation is not.
        check("an abbreviated object id is the same value",
              claim_matches(SHA_A[:7], SHA_A, ABBREV_HEX), True)
        check("…the full id too", claim_matches(SHA_A, SHA_A, ABBREV_HEX), True)
        check("…but a 6-character prefix is below git's own abbreviation",
              claim_matches(SHA_A[:6], SHA_A, ABBREV_HEX), False)
        check("…a different id is not a prefix", claim_matches(SHA_B[:7], SHA_A, ABBREV_HEX), False)
        check("…and a non-hex claim is not an object id",
              claim_matches("9.0.2xx", SHA_A, ABBREV_HEX), False)
        check("an object id is NOT compared by containment",
              claim_matches(SHA_A[8:20], SHA_A, ABBREV_HEX), False)

        # THE VALUE IS READ FROM THE ASSIGNMENT, not from the line.
        check("the extractor takes the assigned value",
              source_value("PIN.cmake", 2, "PIN_VERSION"), "9.0.2")
        check("…the tag's too", source_value("PIN.cmake", 3, "PIN_TAG"), SHA_A)
        check("…and a line that assigns nothing yields None",
              source_value("PIN.cmake", 1, "PIN_VERSION"), None)

        # A RESTATING LINE carries no claim of its own but must agree, as a WHOLE
        # value -- `9.0.2` is not satisfied by a comment reading `9.0.20`.
        VERSIONED_LINES[("PIN.cmake", 1)] = ("# the pin",
                                             ("restates", ("PIN.cmake", 2)), None)
        tree["PINDOC.md"] = doc("9.0.2", SHA_A[:7])
        tree["PIN.cmake"] = "# the pin 9.0.2\n" + source("9.0.2", SHA_A).split("\n", 1)[1]
        check("a comment that restates the version agrees", verify_versioned_lines(), [])
        tree["PIN.cmake"] = "# the pin 9.0.20\n" + source("9.0.2", SHA_A).split("\n", 1)[1]
        check("a restatement of 9.0.20 does not satisfy a value of 9.0.2",
              [(pth, ln) for pth, ln, _t, _w in verify_versioned_lines()], [("PIN.cmake", 1)])
        check("…and the delegation is printed rather than hidden",
              [g for _p, _l, g in delegated_versioned_lines() if "restates" in g] != [], True)
        del VERSIONED_LINES[("PIN.cmake", 1)]

        # A GLOSS WHOSE ANCHOR MISSES THE DECLARED LINE pays for nothing, even
        # when the value it names is the right one.
        tree["PIN.cmake"] = source("9.0.2", SHA_A)
        tree["PINDOC.md"] = "Header at PIN.cmake:1 (`9.0.2`).\n"
        check("a gloss whose anchor misses the declared line does not pair it",
              len(versioned_line_claims()[("PIN.cmake", 2)]), 0)

        # A DELEGATED GUARD IS COUNTABLE, never silent.
        VERSIONED_LINES[("PIN.cmake", 2)] = ("PIN_VERSION", "guarded by the release gate", None)
        check("a delegated guard is reported for the operator to read",
              [e for e in delegated_versioned_lines() if e[:2] == ("PIN.cmake", 2)],
              [("PIN.cmake", 2, "guarded by the release gate")])
    finally:
        globals()["read"] = saved_read
        globals()["TRACKED"] = saved_tracked3
        globals()["GLOSS_CHECKED_DOCS"] = saved_docs3
        VERSIONED_LINES.clear()
        VERSIONED_LINES.update(saved_vl3)
    check("...and the real tables are restored afterwards",
          (VERSIONED_LINES[("CMakeLists.txt", 70)][1], "PIN.cmake" in TRACKED,
           "PINDOC.md" in GLOSS_CHECKED_DOCS), (GLOSS_GUARD, False, False))

    # THE REAL TREE PAYS THE SAME RULE. Every gloss-guarded entry in the shipped
    # table must be watched right now -- asserted here as well as in `main()`, so
    # a table edit that drops the last watcher fails the self-test too.
    check("every gloss-guarded line in the real table has a live watcher",
          [k for k, v in versioned_line_claims().items() if not v], [])

    # AND EVERY ASSERTED PIN VALUE IS DECLARED, found by reading the pin block
    # rather than by listing line numbers here -- the shape that lets an entry be
    # DELETED without anything noticing, which is the whole defect this section
    # exists for. Only the variable names are named here; the values stay in
    # `CMakeLists.txt`.
    pin_assignments = sorted(
        n for n, line in enumerate(read("CMakeLists.txt").split("\n"), start=1)
        if re.match(r"\s*set\(ANAMORPH_JUCE_(VERSION|TAG)\b", line))
    check("the JUCE pin assigns two independent values", len(pin_assignments), 2)
    check("...and every one of them is declared with its own exact-value guard",
          [n for n in pin_assignments
           if VERSIONED_LINES.get(("CMakeLists.txt", n), (None, None, None))[1] != GLOSS_GUARD
           or VERSIONED_LINES[("CMakeLists.txt", n)][2] not in (EXACT, ABBREV_HEX)], [])
    check("...and the two guards are not the same comparison",
          len({VERSIONED_LINES[("CMakeLists.txt", n)][2] for n in pin_assignments}), 2)

    # ...AND THE WIRING, not only the two helpers. Pinning the helpers alone left
    # the actual defect reachable: restoring `if reaim_problems:` at the call
    # site in `main()` -- the one-character regression this section is named for
    # -- passed every case above. So the cases below drive `main()` itself,
    # through a stubbed `verify_reaim_targets`, and assert the OUTCOME: `--check`
    # stops before reading a base revision, `--fix` does not.
    #
    # The tell is which failure comes back. With no base revision reachable,
    # `--fix` reaches the invalid Git base; a run stopped at the aim check does
    # not attempt to read it. A failed Git command is no longer silently skipped.
    import io                       # local: the tool does not otherwise capture output
    import contextlib
    saved_argv = sys.argv[:]
    saved_reaims = dict(DELIBERATE_REAIMS)
    try:
        def stub_verify():
            return [("docs/EXAMPLE.md", "CMakeLists.txt:14", "x", "wrong on purpose")], []
        real_verify = globals()["verify_reaim_targets"]
        globals()["verify_reaim_targets"] = stub_verify
        for mode, must_reach_base in (("--check", False), ("--fix", True)):
            sys.argv = ["check-citations.py", mode, "--base", "no/such/revision"]
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                try:
                    rc = main()
                except subprocess.CalledProcessError as error:
                    if mode != "--fix" or "no/such/revision" not in error.cmd:
                        raise
                    rc = 2
                    print("reached the invalid Git base", file=sys.stderr)
            text = out.getvalue() + err.getvalue()
            reached = "reached the invalid Git base" in text
            check(f"{mode}: rc is 2 over a misaimed declaration", rc, 2)
            check(f"{mode}: {'reaches' if must_reach_base else 'stops before'} the base "
                  f"revision", reached, must_reach_base)
            check(f"{mode} reports the misaimed declaration as "
                  f"{'a warning' if mode == '--fix' else 'an error'}",
                  ("::warning::" in text) if mode == "--fix" else ("::error::" in text),
                  True)
    finally:
        globals()["verify_reaim_targets"] = real_verify
        sys.argv = saved_argv
        DELIBERATE_REAIMS.clear()
        DELIBERATE_REAIMS.update(saved_reaims)

    # THE OTHER TWO DECISIONS ARE PINNED AT THEIR CALL SITES, and this is a
    # weaker instrument than the cases above -- stated plainly rather than
    # dressed up. Both need a run that reaches the END of `--fix`, which needs a
    # real base revision and would REWRITE documents; `TESTING_POLICY` rule 4
    # forbids a self-test that depends on a base revision, and a self-test that
    # edits the tree would be worse than the defect. So what is asserted is that
    # each decision is still consulted where it has to be. It catches the
    # realistic regression -- someone re-simplifying the condition, which is how
    # the original defect was written -- and it deliberately does not pretend to
    # be behavioural. If a refactor renames these, this test is supposed to fail
    # and be updated with them.
    # SEARCHED IN `main()` ONLY, not in the whole file -- the strings below also
    # appear a few lines up as the literals being searched FOR, so a whole-file
    # search matches itself and passes however `main()` is mutated. (Caught by
    # mutating this file and watching all three cases stay green.)
    own_source = read(__file__).split("\ndef main(")[-1]
    for label, call in [
        ("--fix's exit code checks remaining problems after repair",
         "result = fix_exit_code(unmappable + invalidated, reaim_problems, remaining_glosses)"),
        ("the rewrite still skips a document that owns a misaimed declaration",
         "if args.fix and edits and doc in misaimed_docs:"),
        ("...and the mode split is still consulted rather than re-simplified",
         "if reaim_stops_the_run(reaim_problems, args.fix):"),
    ]:
        check(f"call site intact: {label}", call in own_source, True)

    # THE UNIT THE WITHHELD SUMMARY COUNTS IN, pinned the same way and for the
    # same reason: reaching it needs a run that gets to the END of `--fix`, with
    # a real base revision and a document to rewrite. The case above proves the
    # two units diverge; these prove the branch still spends the right one.
    # `len(edits)` is asserted ABSENT from both, because that spelling is the
    # defect and it is the one a re-simplification would reintroduce.
    for label, call in [
        ("the withheld total gives back CITATIONS, not edit spans",
         "fixable -= doc_fixable"),
        ("...and `withheld` accumulates the same unit", "withheld += doc_fixable"),
        ("...and the warning it prints counts that unit too",
         "NOT re-anchored ({doc_fixable} citation(s) left "),
    ]:
        check(f"call site intact: {label}", call in own_source, True)
    for gone in ("fixable -= len(edits)", "withheld += len(edits)",
                 "NOT re-anchored ({len(edits)} citation(s) left "):
        check(f"the span-count spelling is gone: {gone}", gone in own_source, False)
    # ...and the counter has to be FED, which the three cases above cannot see:
    # a `doc_fixable` that is never incremented subtracts nothing and reports
    # nothing withheld, which is wrong in the other direction. Both drifted
    # branches increment `fixable`, so both must increment its per-document
    # counterpart. `doc_fixable += 1` CONTAINS `fixable += 1`, hence the
    # subtraction. A third branch is expected to fail this and be added to it.
    paired = own_source.count("doc_fixable += 1")
    check("each drifted-citation increment has its per-document counterpart",
          (own_source.count("fixable += 1") - paired, paired), (2, 2))

    # --- 8f. A VERSIONED LINE IS EXCUSED, AND ONLY THAT LINE -----------------
    # `VERSIONED_LINES` turns the base comparison off for one exact line, which
    # is the only construct in this file that can make a REAL difference in a
    # tracked file invisible. So the four things that keep it narrow are checked
    # here rather than trusted to the comment that describes them.
    saved_vl = dict(VERSIONED_LINES)
    try:
        VERSIONED_LINES.clear()
        VERSIONED_LINES[("CMakeLists.txt", 14)] = ("project(Anamorph VERSION", "elsewhere", None)
        check("the declared line is live on the real tree", verify_versioned_lines(), [])

        # It must FAIL when the line stops being what it claims -- otherwise the
        # entry is an exemption rather than a substituted assertion.
        VERSIONED_LINES.clear()
        VERSIONED_LINES[("CMakeLists.txt", 14)] = ("this-token-is-not-on-line-14", "elsewhere", None)
        check("a token that is not there is reported", len(verify_versioned_lines()), 1)

        # Out-of-range and unreadable are findings, never tracebacks -- the same
        # rule section 8c applies to the gloss list.
        VERSIONED_LINES.clear()
        VERSIONED_LINES[("CMakeLists.txt", 10 ** 7)] = ("x", "elsewhere", None)
        check("a line past the end of the file is reported", len(verify_versioned_lines()), 1)
        VERSIONED_LINES.clear()
        VERSIONED_LINES[("no/such/file.txt", 1)] = ("x", "elsewhere", None)
        check("an unreadable file is reported, not raised", len(verify_versioned_lines()), 1)
    finally:
        VERSIONED_LINES.clear()
        VERSIONED_LINES.update(saved_vl)
    check("...and the table is restored afterwards",
          VERSIONED_LINES.get(("CMakeLists.txt", 14))[0], "project(Anamorph VERSION")

    # THE SUBSTITUTION IS KEYED ON `(path, line)`, so a declaration for one line
    # cannot excuse its neighbour. Asserted structurally, because the alternative
    # -- a table keyed by file -- is the mistake this shape exists to avoid.
    check("the table is keyed by a (path, line) pair, not by a path",
          all(isinstance(k, tuple) and len(k) == 2 and isinstance(k[1], int)
              for k in VERSIONED_LINES), True)

    # AND IT APPLIES ONLY TO AN ANCHOR THAT DID NOT MOVE. The substitution sits
    # behind `lo == hi` in `anchor_still_right`, so a re-aimed anchor -- the case
    # `DELIBERATE_REAIMS` is for -- still goes through the base comparison. That
    # guard is the difference between "this line's content is allowed to change"
    # and "this line is not checked", and a rewrite that drops it would be
    # invisible on a clean tree.
    # The literal is split so this line cannot match itself; a self-matching
    # source check counts its own text and passes no matter what the code does.
    check("the versioned substitution is gated on the anchor not having moved",
          read(__file__).count("if lo == hi and (tracked, lo) in " + "VERSIONED_LINES:"), 1)

    # BOTH CHECK PATHS ASK THE SAME QUESTION, and this is the case that proves
    # it. `anchor_still_right` is driven directly on synthetic sources, the way
    # section 8e drives `glossed_problems_in`, because the defect it fixes was
    # invisible from the real tree: the count-mismatch path -- reached only when
    # a document changes HOW MANY times it cites a file -- had its own bare text
    # comparison, so a version bump landing in the same change set as an added
    # citation reported `CMakeLists.txt:14` as drifted and re-blocked the
    # release. Reproduced on the real tree before the fix, green after, and a
    # drift on a NEIGHBOURING line of the same file still fails on that path.
    saved_vl2 = dict(VERSIONED_LINES)
    try:
        VERSIONED_LINES.clear()
        VERSIONED_LINES[("F", 1)] = ("VERSION", "elsewhere", None)
        # `line_of` takes a LIST of lines, which is the shape both check paths
        # hand it (`base_src`/`now_src` hold split sources).
        base = {"F": ["project(X VERSION 1.0)", "name X"]}
        now  = {"F": ["project(X VERSION 2.0)", "name X"]}
        # The version line changed and the anchor did not: excused, on the same
        # call shape the count-mismatch path uses (`a2 == a`).
        check("a versioned line is excused when the anchor did not move",
              anchor_still_right("F", base, now, 1, None, 1, None), True)
        # A different line of the same file is NOT excused.
        now2 = {"F": ["project(X VERSION 2.0)", "name Y"]}
        check("a neighbouring line of the same file is still compared",
              anchor_still_right("F", base, now2, 2, None, 2, None), False)
        # A MOVED anchor is not excused either, even on the declared line.
        base3 = {"F": ["a", "project(X VERSION 1.0)"]}
        check("a moved anchor is not excused by the declaration",
              anchor_still_right("F", base3, now, 2, None, 1, None), False)
    finally:
        VERSIONED_LINES.clear()
        VERSIONED_LINES.update(saved_vl2)

    # ONE FUNCTION, NOT TWO. The defect above existed because the two paths each
    # carried their own copy of the decision and only one of them grew the
    # substitution. Asserted structurally, because a future edit that re-inlines
    # either copy would pass every behavioural case above on the day it landed.
    own = read(__file__)
    check("both check paths call the shared decision",
          own.count("all(anchor_still" + "_right(tracked, base_src, now_src"), 2)

    # --- 9. EVERY DECLARATION NAMES A SPELLING ITS DOCUMENT REALLY CARRIES ---
    # A declaration excuses a mismatch, so it is consulted ONLY when one occurs.
    # That makes a stale entry invisible from the branch it was written on: the
    # citation it names has already been corrected, so nothing mismatches, so
    # nothing looks at the entry -- while against the MERGE BASE, which is what a
    # push to the default branch compares, the real mismatch finds no matching
    # declaration and the run exits 1. That is not hypothetical; it shipped
    # twice in one PR, both times as an anchor recomputed in a later commit
    # without its declaration following. An entry naming a string no document
    # contains cannot be excusing anything, so it is always a defect -- either
    # the anchor moved on and the entry should have moved with it, or the entry
    # outlived its transition and should be deleted.
    for doc, _whole_base, whole in sorted(DELIBERATE_REAIMS):
        try:
            body = read(doc)
        except OSError:
            check(f"DELIBERATE_REAIMS names a readable document ({doc})", False, True)
            continue
        # The CURRENT spelling is the one the document must contain; the base
        # spelling belongs to a revision, and requiring it here would fail every
        # correct declaration.
        check(f"DELIBERATE_REAIMS entry is live: {doc} :: {whole}",
              whole in body, True)

    if failures:
        print(f"\ncheck-citations: {failures} of {checked} self-test case(s) failed.",
              file=sys.stderr)
        return 1
    print(f"check-citations: self-test passed ({checked} cases).")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Verify documentation evidence anchors.")
    ap.add_argument("--base", default="origin/main",
                    help="revision the citations were last verified against")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true",
                      help="report drifted citations (the default)")
    mode.add_argument("--fix", action="store_true",
                      help="re-anchor drifted citations instead of only reporting")
    mode.add_argument("--self-test", action="store_true",
                      help="verify this tool's own recognition, mapping and rewriting")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    # EVERY DECLARED RE-AIM IS CHECKED BEFORE ANYTHING ELSE, and it needs no base
    # revision because it is not a question about drift: it asks whether each
    # entry still lands on the thing it says it lands on, in the tree as it is
    # now. This runs first so a misaimed declaration is reported as itself rather
    # than as a silence somewhere downstream -- a declaration is the one
    # construct in this file that turns a check OFF, so it is the one that most
    # needs a check of its own.
    #
    # IT MUST NOT DISABLE `--fix`, and until 2026-08-19 it did. Returning 2 here
    # for EVERY mode meant that the one thing which repairs drift refused to run
    # whenever a declaration had drifted -- and drifting is what these anchors
    # do: two are single lines in `build.yml` (`:1667` expecting `macos:`), so
    # any insertion above one moves them. The whole run then stopped, including
    # the re-anchoring of every citation that had nothing to do with the
    # declaration, and the `invalidated_reaims` warning below -- which prints a
    # replacement spelling during a rewrite -- became unreachable along with it.
    #
    # So the DISTINCTION IS BY MODE, and it is the same one the rewriter already
    # draws a few hundred lines down for invalidated declarations: `--check`
    # VERIFIES, so a misaimed declaration is an error and stops the run;
    # `--fix` REPAIRS, so it says the same thing as a warning, does its work,
    # and then still exits non-zero, because the declaration is in this script
    # and no rewrite of a document can correct it. Nothing is weakened: the CI
    # step runs `--check` (there is no `--fix` in any workflow), which is where
    # the hard failure lives and where it stays.
    reaim_problems, reaim_unverifiable = verify_reaim_targets()
    misaimed_docs = {doc for doc, _whole, _expect, _why in reaim_problems}
    for doc, whole in reaim_unverifiable:
        print(f"check-citations: note — DELIBERATE_REAIMS entry {doc}: {whole} declares no "
              f"expected content, so its aim is NOT verified. Give it a substring a reader "
              f"following the reference should find.")
    if reaim_problems:
        for doc, whole, expect, why in reaim_problems:
            if args.fix:
                print(f"::warning::{doc}: the declared re-aim {whole} does not contain "
                      f"{expect!r} — {why}")
            else:
                print(f"::error::{doc}: the declared re-aim {whole} does not contain "
                      f"{expect!r} — {why}", file=sys.stderr)
        if reaim_stops_the_run(reaim_problems, args.fix):
            print(f"\ncheck-citations: {len(reaim_problems)} declared re-aim(s) point at "
                  f"something other than what they claim. A declaration switches the drift "
                  f"check OFF for its anchor, so a wrong one is invisible in every other way — "
                  f"re-derive the line numbers against the current file and fix BOTH the "
                  f"document and the declaration.", file=sys.stderr)
            return 2
        print(f"check-citations: {len(reaim_problems)} declared re-aim(s) point at something "
              f"other than what they claim. Re-anchoring continues below — a declaration lives "
              f"in this script, not in a document, so no rewrite can repair it and this run "
              f"will still exit non-zero. Re-derive those line numbers against the current "
              f"file afterwards.")

    # THE GLOSSED ANCHORS, CHECKED THE SAME WAY AND FOR THE SAME REASON. Like a
    # declared re-aim this needs no base revision, because it is not a question
    # about drift: it asks whether an anchor lands on the thing its own document
    # says it lands on, in the tree as it is now. That is the one question the
    # drift test structurally cannot ask -- an anchor already wrong at the base
    # stays wrong and stays green, which is stated at the top of this file and
    # was true of nine anchors when this check was written.
    #
    # A moved source line can cause an initial gloss failure. Check mode stops;
    # fix mode warns, repairs only text-identity drift, and checks again.
    gloss_problems = verify_glossed_anchors()
    if gloss_problems:
        for doc, whole, expect, why in gloss_problems:
            if args.fix:
                print(f"::warning::{doc}: the citation {whole} names {expect!r}, "
                      f"which is not there — {why}")
            else:
                print(f"::error::{doc}: the citation {whole} names {expect!r}, "
                      f"which is not there — {why}", file=sys.stderr)
        if reaim_stops_the_run(gloss_problems, args.fix):
            print(f"\ncheck-citations: {len(gloss_problems)} citation(s) do not contain what "
                  f"they say they contain. Check whether the cited text moved or the claim "
                  f"was already wrong; a line map cannot repair a semantic error.",
                  file=sys.stderr)
            return 2
        print(f"check-citations: {len(gloss_problems)} citation(s) do not contain what they "
              f"say they contain. Re-anchoring continues and the claims will be checked again.")

    # A `VERSIONED_LINES` entry turns the base comparison off for one line, so
    # the thing that keeps it honest -- that the line is still what it claims to
    # be -- has to run before anything leans on it, and has to be a hard failure
    # in every mode. Unlike a gloss this is not repairable by re-anchoring: the
    # declaration names a line by number, and if that line is no longer the
    # project declaration the fix is to move the declaration, which only a human
    # reading both can do.
    versioned_problems = verify_versioned_lines()
    if versioned_problems:
        for path, line, token, why in versioned_problems:
            print(f"::error::VERSIONED_LINES {path}:{line} should contain {token!r} — {why}",
                  file=sys.stderr)
        print(f"\ncheck-citations: {len(versioned_problems)} declared versioned line(s) no "
              f"longer contain the token they name, or have lost the guard that watches the "
              f"value the token does not. That declaration turns the base comparison off for "
              f"that line, so it must not be left pointing somewhere else and must not be left "
              f"unpaired — re-derive the line number, add the missing gloss, or delete the "
              f"entry.", file=sys.stderr)
        return 2

    reviewed_problems = reviewed_content_problems()
    if reviewed_problems:
        for index, why in reviewed_problems:
            print(f"::error::REVIEWED_CONTENT_TRANSITIONS entry {index}: {why}", file=sys.stderr)
        return 2

    # THE GUARDS ARE PRINTED, not merely held. A `VERSIONED_LINES` entry is the
    # one construct here that makes a real change invisible, so what is watching
    # the value in its place is said out loud on every run -- a delegation nobody
    # reads is the state the JUCE pin was in when the gap was found.
    for path, line, guard in delegated_versioned_lines():
        print(f"check-citations: note — {path}:{line} is a versioned line whose VALUE is "
              f"guarded elsewhere: {guard}. This gate watches only that the line is still "
              f"the declaration it claims to be.")
    for (path, line), watchers in sorted(versioned_line_claims().items()):
        where = ", ".join(f"{doc} {whole} (`{gloss}`)" for doc, whole, gloss in watchers)
        print(f"check-citations: note — {path}:{line} is a versioned line whose VALUE is "
              f"watched by {len(watchers)} glossed citation(s): {where}")

    # Keep all baseline reads, mappings and the final verification on the same
    # Git object even if a symbolic branch or tag moves while repair is running.
    args.base = git_text("rev-parse", "--verify", "--end-of-options", args.base).strip()

    base_src, now_src, normalized_sources, missing_sources = {}, {}, set(), {}
    for path in TRACKED:
        try:
            current_bytes = read_bytes(path)
        except FileNotFoundError:
            missing_sources[path] = "working tree"
            continue
        b = git_show(args.base, path, with_newline_kind=True)
        if b is None:
            missing_sources[path] = "ordinary Git baseline"
            print(f"check-citations: {path} does not exist at {args.base}; skipping",
                  file=sys.stderr)
            continue
        base_src[path], baseline_has_cr = b
        now_src[path] = decode_git_text(current_bytes).split("\n")
        if baseline_has_cr or has_bare_cr(current_bytes):
            normalized_sources.add(path)

    if not base_src:
        print(f"check-citations: nothing to check against {args.base}", file=sys.stderr)
        return 2

    maps = {p: (normalized_line_map(base_src[p], now_src[p]) if p in normalized_sources
                else build_line_map(args.base, p)) for p in base_src}

    total = drifted = fixable = unmappable = unchecked = withheld = invalidated = 0
    used_reaims = set()
    used_reviewed_content = set()
    mismatched_reviewed_content = set()
    base_doc_cites = {}                # doc -> the citation spellings the BASE carries
    reviewed_base_cache = {}

    def reviewed_base_ok(doc, whole, tracked, anchors):
        key = (doc, whole, tracked, tuple(anchors))
        if key not in reviewed_base_cache:
            applicable = any(record["document"] == doc and record["citation"] == whole
                             and record["source"] == tracked and list(record["anchors"]) == list(anchors)
                             for record in REVIEWED_CONTENT_TRANSITIONS)
            reviewed_base_cache[key] = (reviewed_base_problem(
                args.base, doc, whole, tracked, anchors, base_src[tracked]) if applicable else None)
        problem = reviewed_base_cache[key]
        if problem is not None:
            _category, detail = problem
            print(f"::error::{doc}: {detail}: {whole}", file=sys.stderr)
            return False
        return True

    for doc in doc_files():
        # New documents have no drift baseline, but they must still satisfy the
        # same strict UTF-8 contract as documents already present in the base.
        try:
            original_bytes = read_bytes(doc)
        except FileNotFoundError:
            if git_show(args.base, doc) is None:
                continue
            raise
        text = decode_git_text(original_bytes)
        base_lines = git_show(args.base, doc)
        if base_lines is None and not any(record["document"] == doc
                                          for record in REVIEWED_CONTENT_TRANSITIONS):
            continue                       # new document has no drift baseline
        cur_cites = citations(text)
        # A replaced document must not hide an applicable reviewed claim, or
        # alter the same-path ordering used to pair it with the current claim.
        # Limit this extra check to records present in the current document;
        # unrelated comparisons retain the caller's Git view.
        current_claims = {(c[0], c[1]) for c in cur_cites}
        records = [record for record in REVIEWED_CONTENT_TRANSITIONS
                   if record["document"] == doc
                   and (record["citation"], record["source"]) in current_claims]
        old_cites = []
        if base_lines is not None:
            base_text = "\n".join(base_lines)
            # Equal decoded text gives the same read-only citation spans and anchors.
            old_cites = cur_cites if base_text == text else citations(base_text)
        if records:
            real_lines = git_show(args.base, doc, env=no_replacement_environment())
            real_cites = citations("\n".join(real_lines)) if real_lines is not None else []
            for record in records:
                source = record["source"]
                visible_claims = [c[0] for c in old_cites if c[1] == source]
                real_claims = [c[0] for c in real_cites if c[1] == source]
                if ((record["citation"] in visible_claims or record["citation"] in real_claims)
                        and visible_claims != real_claims):
                    missing = []
                    for name, lines, claims in (("ordinary", base_lines, visible_claims),
                                                 ("unreplaced", real_lines, real_claims)):
                        if lines is None:
                            missing.append(f"{name} baseline document missing")
                        elif record["citation"] not in claims:
                            missing.append(f"{name} baseline citation missing")
                    detail = f"; {', '.join(missing)}" if missing else ""
                    print(f"::error::{doc}: reviewed citation baseline differs from "
                          f"unreplaced Git objects: {record['citation']}{detail}", file=sys.stderr)
                    return 2
        if base_lines is None:
            continue                       # new document: nothing to drift from
        base_doc_cites[doc] = {c[0] for c in old_cites}

        # Paired PER PATH, in order of appearance. Neither global position nor
        # the citation string works on its own: a change set may add or remove
        # citations (position breaks), and once a citation has been re-anchored
        # its base spelling is gone from the file, so looking for that string
        # makes every LATER shift invisible — which is precisely how this round's
        # anchors went stale twice. Pairing the Nth `PluginProcessor.cpp`
        # reference in the base with the Nth in the current file survives both.
        by_path_old, by_path_cur = {}, {}
        for c in old_cites:
            by_path_old.setdefault(c[1], []).append(c)
        for c in cur_cites:
            by_path_cur.setdefault(c[1], []).append(c)

        # TWO UNITS, KEPT SIDE BY SIDE. `edits` counts SPANS and `doc_fixable`
        # counts CITATIONS, and they are not the same number: a document that
        # spells one citation twice queues one span per occurrence for one
        # citation (the count-mismatch branch below, which prints "spelled 2x in
        # this document; all move together"). The withheld branch has to give
        # back what the loop added, in the unit it was added in -- it subtracted
        # `len(edits)`, so a twice-spelled citation in a withheld document took 2
        # off a total that had gained 1, and the closing "re-anchored N
        # citation(s)" line could go NEGATIVE while `withheld` over-reported.
        edits, doc_fixable = [], 0
        for tracked, olds in by_path_old.items():
            if tracked not in base_src:
                for record in REVIEWED_CONTENT_TRANSITIONS:
                    if (record["document"] == doc and record["source"] == tracked
                            and any(c[0] == record["citation"] for c in olds)
                            and any(c[0] == record["citation"] for c in by_path_cur.get(tracked, []))):
                        where = missing_sources.get(tracked, "comparison")
                        print(f"::error::{doc}: reviewed citation source {tracked} is unavailable "
                              f"in {where}: {record['citation']}", file=sys.stderr)
                        return 2
                continue
            curs = by_path_cur.get(tracked, [])
            # A retained reviewed spelling remains subject to the immutable
            # source check even when document reordering changes its ordinal
            # partner. Removed claims and unrelated comparisons stay scoped as
            # before; matching results are cached by reviewed_base_ok.
            for record in records:
                if (record["source"] == tracked
                        and any(c[0] == record["citation"] for c in olds)
                        and not reviewed_base_ok(doc, record["citation"], tracked,
                                                 record["anchors"])):
                    return 2
            if len(curs) != len(olds):
                # A change set is allowed to ADD or REMOVE citations, so a count
                # change is not itself a failure. Ordinal pairing is no longer
                # meaningful, though, so fall back to the conservative check:
                # every base citation whose spelling is still present must still
                # be correct. A citation that was re-spelled or removed is beyond
                # what this can judge, and a NEW one has nothing to drift from.
                still = {}
                for (whole_c, _t, span_c, _a) in curs:
                    still.setdefault(whole_c, []).append(span_c)
                # A spelling the BASE carries more than once. `still` is keyed by
                # spelling, so every base occurrence of the same citation resolves
                # to the same span list and the same rewrite — counting each of
                # them would report more citations drifted and fixed than the
                # document contains. `apply_edits` de-duplicates the spans, so
                # this was only ever a reporting defect; it is still the class of
                # imprecision this tool exists to remove from documents.
                counted = set()
                for (whole_o, _t, _span_o, anchors_o) in olds:
                    # `total` counts every base anchor on BOTH paths, and the ones
                    # this path cannot judge are counted again into `unchecked`
                    # and reported. Counting only the judged ones here made the
                    # closing "N of M" mean a different thing per document
                    # depending on which branch it took — the summary of a tool
                    # whose subject is documents saying what they mean.
                    total += len(anchors_o)
                    spans = still.get(whole_o)
                    if not spans:
                        unchecked += len(anchors_o)
                        continue
                    if not reviewed_base_ok(doc, whole_o, tracked, anchors_o):
                        return 2
                    # The SAME decision the paired path makes below -- a
                    # version-bumped line is excused here too. This branch sees
                    # only unchanged spellings, so the anchors are their own
                    # counterparts.
                    if all(anchor_still_right(tracked, base_src, now_src, a, b, a, b)
                           for (a, b) in anchors_o):
                        continue
                    reviewed, mismatch = reviewed_content_match(doc, whole_o, tracked, anchors_o,
                                                                base_src[tracked], now_src[tracked])
                    mismatched_reviewed_content.update(mismatch)
                    if reviewed is not None:
                        used_reviewed_content.add(reviewed)
                        continue
                    # Past this point the citation is DRIFTED and will be counted
                    # and queued. A second base occurrence of the same spelling
                    # reaches here with the same spans and the same rebuild, so it
                    # contributes nothing but inflated numbers — its anchors are
                    # already in `total` above, which is the figure that must stay
                    # per-occurrence.
                    if whole_o in counted:
                        continue
                    counted.add(whole_o)
                    # No DELIBERATE_REAIMS check here on purpose: this branch
                    # only reaches citations whose spelling is UNCHANGED (that is
                    # the `still.get(whole_o)` filter above), and a re-aim always
                    # changes the spelling. Anything mismatching here is drift.
                    mapped, movable = [], True
                    for (a, b) in anchors_o:
                        anchor = mapped_anchor(maps[tracked], a, b, base_src[tracked])
                        if anchor is None:
                            movable = False
                            break
                        mapped.append(anchor)
                    drifted += 1
                    if not movable:
                        unmappable += 1
                        print(f"  UNMAPPABLE {doc}: {whole_o} "
                              f"(the cited lines were themselves edited — re-aim by hand)")
                        continue
                    rebuilt = rebuild_citation(whole_o, mapped)
                    # One citation, however many times the document spells it.
                    # Identical spellings carry identical anchors, so the same
                    # rewrite is right for each occurrence — but they are ONE
                    # drifted citation, and counting the spans inflated `fixed`
                    # past the number of citations there were to fix.
                    if len(spans) > 1:
                        print(f"    (spelled {len(spans)}× in this document; all move together)")
                    print(f"  DRIFTED {doc}: {whole_o} -> {rebuilt}")
                    edits += [(s, e, rebuilt) for (s, e) in spans]
                    fixable += 1
                    doc_fixable += 1
                print(f"check-citations: note — {doc} now has {len(curs)} `{tracked}` "
                      f"citation(s) where {args.base} had {len(olds)}; the added ones are "
                      f"not checkable against that base.")
                continue

            for (whole_o, _to, _so, anchors_o), (whole_c, _tc, span_c, anchors_c) in zip(olds, curs):
                total += len(anchors_o)
                if len(anchors_o) != len(anchors_c):
                    # COUNTS AS UNMAPPABLE, not merely drifted, and the difference
                    # is the exit code. `--check` returns 1 on any drift; `--fix`
                    # returns `2 if unmappable else 0`. This branch declines to
                    # touch the citation — a `:10` that became `:10-20` is a
                    # judgement about what the prose means, not a line shift — so
                    # counting it as drift alone made `--fix` exit 0 while
                    # promising a clean repair, and the very next `--check` (CI's)
                    # went red on what it left behind. The documented workflow is
                    # "run `--fix` in the SAME change set", so `--fix` saying 0 is
                    # the last word a contributor hears before pushing.
                    print(f"  ANCHOR COUNT {doc}: {whole_o} -> {whole_c}; review by hand")
                    drifted += 1
                    unmappable += 1
                    continue

                # Correct means: the text at the CURRENT anchors is the text the
                # BASE anchors named. `anchor_still_right` carries that rule and
                # the `VERSIONED_LINES` substitution for both check paths.
                if (whole_o == whole_c and anchors_o == anchors_c
                        and not reviewed_base_ok(doc, whole_o, tracked, anchors_o)):
                    return 2
                same = all(anchor_still_right(tracked, base_src, now_src, a, b, a2, b2)
                           for (a, b), (a2, b2) in zip(anchors_o, anchors_c))
                if same:
                    continue

                if whole_o == whole_c and anchors_o == anchors_c:
                    reviewed, mismatch = reviewed_content_match(doc, whole_o, tracked, anchors_o,
                                                                base_src[tracked], now_src[tracked])
                    mismatched_reviewed_content.update(mismatch)
                    if reviewed is not None:
                        used_reviewed_content.add(reviewed)
                        continue

                if is_declared_reaim(doc, whole_o, whole_c):
                    # THE TRANSITION, which is now literally the key. This used
                    # to add both spellings separately, to paper over a lookup
                    # that accepted either side; the report below then had to
                    # intersect with the declaration set to avoid announcing the
                    # undeclared half. Keying on the pair removes both problems
                    # at once — what is recorded here is exactly what was
                    # declared, so `used_reaims` and the table are the same shape.
                    used_reaims.add((doc, whole_o, whole_c))
                    continue

                mapped, movable = [], True
                for (a, b) in anchors_o:
                    anchor = mapped_anchor(maps[tracked], a, b, base_src[tracked])
                    if anchor is None:
                        movable = False
                        break
                    mapped.append(anchor)

                drifted += 1
                if not movable:
                    unmappable += 1
                    print(f"  UNMAPPABLE {doc}: {whole_c} "
                          f"(the cited lines were themselves edited — re-aim by hand)")
                    continue
                rebuilt = rebuild_citation(whole_c, mapped)
                print(f"  DRIFTED {doc}: {whole_c} -> {rebuilt}")
                edits.append((span_c[0], span_c[1], rebuilt))
                fixable += 1
                doc_fixable += 1

        if args.fix and edits and doc in misaimed_docs:
            # THE INTERLOCK THE HARD STOP USED TO PROVIDE, kept at DOCUMENT
            # granularity instead of run granularity.
            #
            # Letting `--fix` past a misaimed declaration is the point of the
            # mode split above, but it must not half-rewrite the one document
            # whose declaration is known wrong. A declaration EXCUSES its anchor
            # from the drift comparison, so while it is misaimed that anchor
            # stays where it is while its neighbours in the same sentence move --
            # and the cell ends up asserting two different things about one line.
            # Observed: re-anchoring `build.yml:2209-2265 -> :2210-2266` beside
            # the excused `:2266` left COMPATIBILITY_MATRIX claiming 2266 is both
            # the `macos-intel` job header and the last line of its rationale
            # block. This is the only lint in the repository that WRITES, so a
            # defect here corrupts rather than merely misses.
            #
            # Every OTHER document is still repaired, which is what makes this a
            # narrower interlock than the run-wide `return 2` it replaces.
            print(f"::warning::{doc}: NOT re-anchored ({doc_fixable} citation(s) left "
                  f"alone) because this document owns a misaimed DELIBERATE_REAIMS "
                  f"declaration. Re-deriving one anchor while its excused neighbour "
                  f"stays put is how a sentence ends up naming one line twice. Fix "
                  f"the declaration, then re-run --fix.")
            # NOT COUNTED AS RE-ANCHORED, because nothing was written. `fixable`
            # is incremented per DRIFTED citation above, which is right for
            # `--check` (where it means "repairable") and wrong here. Give back
            # CITATIONS, which is what was added -- `len(edits)` is spans, and
            # the difference is every occurrence past the first.
            fixable -= doc_fixable
            withheld += doc_fixable
        elif args.fix and edits:
            # WHAT THE REWRITE DOES TO THIS DOCUMENT'S OWN DECLARATIONS, checked
            # here rather than left to the self-test.
            #
            # A `DELIBERATE_REAIMS` entry is a claim about a SPELLING, and the
            # rewrite about to happen can invalidate that claim: the anchor an
            # entry names drifts for an unrelated reason -- an edit to the CITED
            # file -- `--fix` re-anchors it correctly, and the entry is left
            # naming a string the document no longer contains. It then excuses
            # nothing, which section 9 of the self-test calls a defect and fails
            # on. That is a real gate and it holds; the problem is WHERE it
            # fires. The self-test runs in CI, minutes later, in a different job,
            # and says only that an entry is dead -- while the tool that killed
            # it was this one, right here, and knows the replacement spelling.
            #
            # Observed twice in one change set (2026-08-18): edits to
            # `run-pluginval.sh` and `CMakeLists.txt` moved anchors that six
            # entries named. So the rewriter reports it itself, naming the new
            # spelling to paste in. A ::warning:: rather than an error --
            # `--fix`'s job is to repair drift, and refusing to do so because a
            # declaration will need an edit would leave BOTH problems in place.
            rewritten = apply_edits(text, edits)
            broken_declarations = invalidated_reaims(doc, text, rewritten, edits)
            invalidated += len(broken_declarations)
            for whole, replacement in broken_declarations:
                print(f"::warning::{doc}: this re-anchor invalidates the DELIBERATE_REAIMS "
                      f"entry naming `{whole}`"
                      + (f" -- update it to `{replacement}`" if replacement else "")
                      + ". An entry naming a string no document contains excuses nothing, and "
                        "the citation self-test fails on it.")

            repaired_bytes = apply_edits_to_bytes(original_bytes, citation_number_edits(text, edits))
            if read_bytes(doc) != original_bytes:
                raise OSError(errno.EBUSY, "selected file changed during repair", doc)
            with open(checked_file_path(doc), "wb") as fh:
                fh.write(repaired_bytes)
            # `now_src` IS THE WORKING TREE, and it stopped being so the moment a
            # TRACKED SOURCE joined the scanned set. The snapshot is taken once,
            # before this loop; a `--fix` that rewrites `src/PluginProcessor.cpp`
            # leaves the cached copy holding pre-rewrite lines, and any document
            # processed LATER that cites one of the rewritten lines is then judged
            # against text no longer on disk. Narrow — it needs a citation whose
            # own line is a citation — but it is an invariant, and an invariant
            # this tool holds about a file it just edited is exactly the kind it
            # cannot afford to be casually wrong about.
            if doc in now_src:
                now_src[doc] = decode_git_text(repaired_bytes).split("\n")
                maps[doc] = (normalized_line_map(base_src[doc], now_src[doc])
                             if doc in normalized_sources else build_line_map(args.base, doc))

                # …AND THE REFRESH IS ONLY HALF OF IT. Keeping the cache in step
                # with disk fixes what this run judges NEXT; it does nothing about
                # what the rewrite DID. Re-anchoring a citation that lives inside a
                # tracked source line changes that line's TEXT, and every anchor
                # aimed at that line is verified by text identity — so a document
                # elsewhere pointing there now compares the base's old wording
                # against the new one and reports drift, or gets re-aimed away from
                # a line that never moved. The repair is indistinguishable from the
                # damage, which is this tool's recurring shape.
                #
                # Not silently, then. The lines are named, because a human can
                # settle in seconds what the tool cannot settle at all: whether
                # anything aims at them. Narrow by construction — it needs an
                # anchor whose target line is itself a citation — but that is
                # exactly the shape of the comment in `closePresetUndoBracket`
                # that motivated scanning source in the first place.
                touched = sorted({text.count("\n", 0, a) + 1 for a, _b, _r in edits})
                print(f"check-citations: NOTE — {doc} is a tracked SOURCE file and "
                      f"line(s) {', '.join(str(n) for n in touched)} were rewritten. "
                      f"Any citation elsewhere aimed at those lines is now measured "
                      f"against changed text; re-check them by hand.")

    # A declared re-aim is never silent: it is announced when it is honoured, and
    # announced again when it has stopped being needed, so the list cannot quietly
    # become a set of permanent exemptions.
    # STILL INTERSECTED, though the reason has changed. `used_reaims` now holds
    # the same 3-tuple the table is keyed on, so the two sets cannot disagree in
    # shape; the intersection is kept because it makes that invariant explicit at
    # the one place a mismatch would print a lie. (It used to be load-bearing:
    # `used_reaims` held BOTH spellings of an honoured re-aim, and reporting it
    # raw announced the undeclared half, printing twice as many accepted re-aims
    # as the table has entries.)
    for index in sorted(used_reviewed_content):
        record = REVIEWED_CONTENT_TRANSITIONS[index]
        print(f"check-citations: ACCEPTED reviewed content {record['document']}: "
              f"{record['citation']} ({record['old_sha256']} -> {record['new_sha256']}; "
              f"provenance {record['base_revision']}; {record['rationale']})")
    for index in sorted(mismatched_reviewed_content - used_reviewed_content):
        record = REVIEWED_CONTENT_TRANSITIONS[index]
        print(f"check-citations: MISMATCH reviewed content entry {index} for "
              f"{record['document']}: {record['citation']} has different or incomplete current content.")
    for index, record in enumerate(REVIEWED_CONTENT_TRANSITIONS):
        if index not in used_reviewed_content and index not in mismatched_reviewed_content:
            print(f"check-citations: INACTIVE reviewed content entry {index} for "
                  f"{record['document']}: {record['citation']} was not matched against {args.base}.")

    for (doc, whole_o, whole_c) in sorted(used_reaims & DELIBERATE_REAIMS.keys()):
        print(f"check-citations: ACCEPTED re-aim {doc}: {whole_o} -> {whole_c} "
              f"(declared in DELIBERATE_REAIMS for THAT transition only; its aim is "
              f"checked against {DELIBERATE_REAIMS[(doc, whole_o, whole_c)]!r} by "
              f"verify_reaim_targets)")
    # "DELETE IT" IS ADVICE, so it is only given when it is SAFE, and the two
    # cases below were one message until 2026-08-14. An entry is unused against a
    # given base for two entirely different reasons:
    #
    #   * The base already CARRIES the re-aimed spelling — the transition this
    #     entry excused is behind that base, and `is_declared_reaim`'s "the
    #     spelling actually changed" test can never fire for it again from there.
    #   * The base is simply not the one that needed it, and does not carry the
    #     spelling either. It is a declaration for a DIFFERENT base.
    #
    # Neither is an instruction, and the old single message ("delete it once the
    # base carries the re-aim") read as one on both. CI compares against the
    # previous PUSH (`github.event.before`); on that base ~20 of 23 entries have
    # nothing to excuse, because they were written for the merge base. Acting on
    # that log re-breaks the gate against `origin/main` — the tool destroying what
    # it protects, in a green run. Even the first case is only safe when the base
    # in hand is the branch's MERGE BASE: an entry retired against the previous
    # push is very often still live against `main`, which is exactly how this
    # round's `PluginEditor.h:604` declaration was still doing real work.
    for (doc, whole_o, whole_c) in sorted(DELIBERATE_REAIMS.keys() - used_reaims):
        if whole_c in base_doc_cites.get(doc, set()):
            print(f"check-citations: note — DELIBERATE_REAIMS entry {doc}: "
                  f"{whole_o} -> {whole_c} was not needed against {args.base}, which "
                  f"already carries the re-aimed spelling. Its transition is behind that "
                  f"base and can never match from there again. Safe to delete ONLY if "
                  f"that base is the branch's merge base; re-run against that first.")
        else:
            print(f"check-citations: note — DELIBERATE_REAIMS entry {doc}: "
                  f"{whole_o} -> {whole_c} was not exercised against {args.base}, which "
                  f"carries neither spelling — the entry belongs to a different base. "
                  f"Keep it.")

    # Every number below counts base ANCHORS, and `unchecked` is stated rather
    # than netted off, because the difference between "17 verified" and "17
    # verified, 4 beyond what this could judge" is the whole value of the run.
    checked = total - unchecked
    tail = f" ({unchecked} re-spelled or removed, beyond what this run can judge)" if unchecked else ""

    if args.fix:
        print(f"\ncheck-citations: re-anchored {fixable} citation(s) across {checked} "
              f"checked anchor(s){tail}; {unmappable} need a human"
              + (f"; {withheld} withheld from document(s) owning a misaimed declaration"
                 if withheld else "") + ".")
        if reaim_problems:
            # The repair ran, which is the point of letting it. It is still not a
            # clean run: a misaimed declaration keeps a drift check switched off,
            # and only an edit to this script can turn it back on.
            print(f"check-citations: {len(reaim_problems)} declared re-aim(s) still point at "
                  f"something other than what they claim — fix DELIBERATE_REAIMS, then re-run "
                  f"--check.", file=sys.stderr)
        remaining_glosses = verify_glossed_anchors()
        for doc, whole, expect, why in remaining_glosses:
            print(f"::error::{doc}: the citation {whole} names {expect!r}, "
                  f"which is not there after repair - {why}", file=sys.stderr)
        result = fix_exit_code(unmappable + invalidated, reaim_problems, remaining_glosses)
        if invalidated:
            print(f"check-citations: {invalidated} re-aim declaration(s) were invalidated by "
                  f"repair and require review.", file=sys.stderr)
        if result:
            return result
        # A tracked source may have changed after an earlier document was read.
        # The same read-only CLI verification is the bounded final postcondition.
        print("check-citations: verifying the resulting tree against the same base.", flush=True)
        verification = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                                       "--check", "--base", args.base])
        if verification.returncode:
            print(f"check-citations: final verification failed ({verification.returncode}); "
                  f"repair is incomplete.", file=sys.stderr)
            return 2
        return 0

    if drifted:
        print(f"\ncheck-citations: {drifted} citation(s) across {checked} checked "
              f"anchor(s){tail} no longer point at the text they did at {args.base}. "
              f"Re-anchor them in THIS change set (scripts/check-citations.py --fix), "
              f"then re-read the ones marked UNMAPPABLE.", file=sys.stderr)
        return 1

    print(f"check-citations: {checked} anchor(s) still point at the same text as "
          f"{args.base}{tail}.")
    return 0


if __name__ == "__main__":
    # The CLI emits UTF-8 diagnostics, including when a shell's locale is not
    # UTF-8. The fixture's parent captures the same encoding strictly.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="strict")
    try:
        sys.exit(main())
    except UnicodeError as error:
        print(f"check-citations: invalid UTF-8 repository or Git text: {error}", file=sys.stderr)
        sys.exit(2)
    except subprocess.CalledProcessError as error:
        print(f"check-citations: Git command failed ({error.returncode}): "
              f"{error.stderr or error}", file=sys.stderr)
        print(f"check-citations: Git command: {error.cmd!r}", file=sys.stderr)
        sys.exit(2)
    except OSError as error:
        print(f"check-citations: cannot safely access selected path: {error}", file=sys.stderr)
        sys.exit(2)
