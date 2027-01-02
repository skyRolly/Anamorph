# RELEASE_PROCESS.md

Step-by-step release procedure. Binding preconditions are in `docs/policies/RELEASE_POLICY.md`;
the hard compatibility gate is `RELEASE_COMPATIBILITY_CHECKLIST.md`.

The Chorus integration restores the ordinary build-artifact inputs to this
procedure, but does not authorize a release, tag, version bump or publication.
Final-source packaging, compatibility and manual gates still apply.

## Pre-release checklist

**Verified 0.11.1 Draft.** See the [post-tag record](../../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md#verified-0111-unpublished-draft)
for the annotated tag, integrated checks, human attestations and release-run
assets. The maintainer has not authorized public distribution.

**Verified 0.11.0 Draft.** The annotated tag points to `0b7ff30d`. The
tag-triggered workflow created the Draft, and the
[readiness record](../../worklogs/RELEASE_READINESS_0.11.0.md) records
source, workflow and asset verification. Public publication awaits
separate owner authorization.

**Historical 0.10.1 draft:** the annotated `0.10.1` tag and unpublished draft were created from
`8a0bdbc0`; the [roadmap](../../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md) records
the release workflow, asset identities and verification. This post-tag record is not
included in that tagged tree, and does not authorize publication.

**Historical 0.10.1 preparation:** the owner attests Level-5 and all applicable manual validation
complete and explicitly approves ADR-0070 item 5 for the measured native cost; see
`LEVEL5_AUDITION.md`, the candidate checklist and `worklogs/NATIVE_VALIDATION_PACKAGE.md`.
The evidence record is integrated. Final-source automated gates remain separate. The
Changelog date remains provisional until the actual UTC tag date is known.

1. **Version bump** — update `project(Anamorph VERSION x.y.z ...)` in `CMakeLists.txt:14`.
   The citation gate does not treat this as drift: that line is declared in
   `VERSIONED_LINES` (`scripts/check-citations.py`), which replaces the base comparison
   with a permanent check that the line still contains `project(Anamorph VERSION`. If the
   line ever MOVES, the run fails and the declaration's line number must be re-derived —
   `--fix` cannot do it, because the declaration is what turned the comparison off.
2. **CHANGELOG** — add a dated, evidence-cited entry per `docs/policies/CHANGELOG_POLICY.md`
   (commit/PR reference; mark reconstructions), and the version's link definition at the foot of the
   file (rule 8; the exact line is under §Tagging below). That policy's §The structural grammar
   states the restricted Markdown subset both `check-docs.py` and the notes extractor enforce, and
   why each restriction exists. `check-docs.py` gates the *structure* of
   both — the heading grammar and its ISO date, newest-first order, the category names and their
   order, and a link definition of exactly the form the version calls for — and rejects the file
   until each is right. What it cannot judge is the content: whether a bullet is in the right
   category, whether the evidence citation is true, and whether the change was worth recording stay
   with the author (policy rules 2, 3 and 6).
3. **Tests green** — `scripts/run-tests.sh` passes; `scripts/run-pluginval.sh 10` passes on Linux in
   **both modes** (`deterministic` and `randomise` ×3) (`TESTING.md`).
4. **Compatibility gate** — complete every item in `RELEASE_COMPATIBILITY_CHECKLIST.md`.
5. **Architecture Review** — if the release contains any
   `docs/policies/ARCHITECTURE_REVIEW_GATE.md` change, confirm human sign-off + an ADR.
6. **Docs synced** — apply `docs/policies/DOCUMENTATION_LIFECYCLE_POLICY.md` triggers; refresh
   `docs/HANDOVER.md` status fields.
7. **Manual audition** — Level 5 is the required human sign-off. For **0.10.0 / JUCE 9.0.4**, the
   owner states that Human Level-5 listening and all other required manual validations are
   completed and approved (recorded **2026-10-29, Asia/Shanghai**). See `LEVEL5_AUDITION.md`,
   `RELEASE_COMPATIBILITY_CHECKLIST.md` and `worklogs/RELEASE_READINESS_0.10.0.md`.
   Actual test dates, exact artifacts, environments and individual observations were not supplied.
   Record the approval without requesting redundant testing; automated gates remain required.
   The execution authorization is **DRAFT ONLY**. Earlier approval records remain historical.
   That attestation covers the original 0.10.0 candidate. A P1 replacement needs targeted
   reapproval of newly changed invalid-input audio and restore/callback behavior; retain the
   original unrelated installation/icon/manual approval instead of repeating it without cause.
   **Targeted P1 reapproval is now complete:** the owner attested completion on 2026-10-30
   for the requested PR #187 / `9f9a76e` candidate scope. Exact environments/individual
   observations were not supplied. See the dated records in those same documents.

## Build the release artifacts

Installer product titles use **Anamorph**, with the real version retained in
metadata and download filenames (`PACKAGING.md` section "Installers"). Source
checks of that presentation contract do not certify wizard/uninstaller appearance.

Releases publish flat zips archived by `release.yml` from the `Anamorph-<OS>` staging
trees built per push (`CI_CD.md`) — the Linux one carries the install scripts — plus the
installers `Anamorph-Windows-installer` and `Anamorph-macOS-installer` (`PACKAGING.md`
§Installers). Those same `Anamorph-<OS>` artifacts are the loose-file per-push downloads;
the artifact transport drops Unix executable bits on that route, and `release.yml`
restores them before archiving (fail-closed). Push the release commit and use that run's
artifacts, or build locally per
`BUILD.md`. The CI build number is `${{ github.run_number }}`
(`-DANAMORPH_BUILD_NUMBER=...`), shown in the About box.

## macOS signing / notarization

The ADR-0062 icon fallback runs before resource copying/signing, using the unchanged approved
PNGs and native iconutil. Built and staged macOS icon gates now include application-bundle
rendering; retain their PNG/metric evidence separately. This does not certify Launchpad's
cache or untested OS versions, and does not authorize replacing a user's installed app.

CI ad-hoc signs the macOS bundles. The installer is unsigned and neither
route includes Apple notarization. Review `packaging/macos/INSTALL.txt`
against [the installation guide](../user/INSTALLATION.md#macos).
If policy blocks a download, installation or launch, record the warning
and stop that path. Preserve system protections and report the limitation.
`TODO: notarization is not configured in the repository; document the workflow here if/when added.`

## Versioning

`MAJOR.MINOR.PATCH`, pre-1.0 (< 1.0.0 = pre-release line); the version lives in
`CMakeLists.txt` and the About box. Evidence [Verified]: CMakeLists.txt:14 (`project VERSION`),
:467-469 (the versioning comment and `ANAMORPH_BUILD_NUMBER`), :492 and :495 (the two version
compile definitions).

## Tagging + release pipeline (RH-PR-8)

**Tag convention:** an **annotated** tag on the release commit on `main`, named with the **bare
version** `MAJOR.MINOR.PATCH` — no prefix (ADR-0059) — created AFTER pre-release steps 1–7 above
are complete. The tag must equal the `CMakeLists.txt` `project VERSION` exactly — `release.yml`
triggers only on a bare `x.y.z` tag and fails closed on any mismatch; a prefixed tag starts no
release at all. **The line's first official tag is `0.9.9`** (ADR-0058: none of 0.9.0
through 0.9.8 was tagged; each was written up and closed before a tag was cut, and none is tagged
retroactively):

```bash
git tag -a 0.9.9 -m "Anamorph 0.9.9"
git push origin 0.9.9
```

**The release commit carries the version's link definition; the tag follows it.** Keep a
Changelog 1.1.0 asks for linkable versions, and `CHANGELOG.md` writes every heading as `## [x.y.z]`,
a link reference. A tag can only point at a commit that already exists, so the definition cannot
wait for the tag — it is written **in the release commit**, naming the tag that commit is about to
carry, and the tag is pushed straight after. The name is not a guess: `release.yml` refuses any tag
that is not exactly the CMake `project VERSION`, so the tag `x.y.z` is fixed before it exists. The
sequence, literally:

1. In the release commit (the one **pre-release step 2** dates): the `## [x.y.z] — YYYY-MM-DD` heading, the
   CMake version bump, and one line among the definitions at the foot of `CHANGELOG.md` —

   ```markdown
   [0.9.9]: https://github.com/skyRolly/Anamorph/releases/tag/0.9.9
   ```

   for the line's first tag (already in `CHANGELOG.md`); from the second tag onward a comparison
   against the most recent earlier **tagged** version, `[0.9.10]: https://github.com/skyRolly/Anamorph/compare/0.9.9...0.9.10`
   for a hypothetical next version — the form the
   specification's own example uses. "The release commit" means the commit the tag will point at:
   what is binding is that the tagged tree carries the dated heading and the definition, so work
   that landed earlier on the branch already satisfies this and needs no re-commit.
2. `check-docs.py` (every push) checks the definitions against the repository's **git tags**, not
   against what `CHANGELOG.md` declares. It counts a tag as a release of this line when it is a bare
   `x.y.z` (no leading zero) not older than the first tag and this repository's `main` holds its commit
   — every release in `main`'s history but those cut after `HEAD`, so a release tagged on `main` after a
   branch forked binds the branch before it merges `main`. A tag `main` does not hold — cut on a branch
   never merged, even the checked-out one, or on a fork's `main` — is no release and is ignored here;
   `main` is the `main` of the remote whose URL is this repository (a fork clone's `upstream`, never also
   the fork's `origin`), else `origin/main` when `origin` is the only remote. Every such release tag has its
   `## [x.y.z]` entry — one without is reported, so no link can compare past a release the file
   omits — and a definition naming its own tag, compared against the most recent earlier release tag
   (the first tag points at its own tag page); no other past version has one; no version older than
   the first tag has one. The newest version entry is the release in preparation and must carry its definition before
   its tag exists, because this commit writes it. That link is unresolvable only between this commit
   and the tag push in step 3, which is the same interval in which the dated heading names a release
   that does not exist yet.
3. Tag that commit and push the tag (the `git tag -a` / `git push` pair above). The definition
   resolves the moment GitHub sees the tag; nothing is moved, amended or rewritten afterwards.

### One-time unpublished 0.10.0 candidate supersession

The owner's 2026-10-30 instruction explicitly authorizes deleting original draft **428196589**
and annotated tag object `769d52fb09116b787184d119ff1db6075187e36d` (source `cd70a0b`), then
recreating an annotated **0.10.0** and a new draft through the normal tag pipeline. This is a
one-time exception to the ordinary no-rewrite convention, not permission to force-move a tag
or rewrite an established public release. Complete approved P1 fixes, all required validation,
targeted human sign-off and final main integration **before deleting either object**.
Immediately revalidate exact draft/tag identity and unpublished/no-known-external-reliance
conditions; archive original metadata/artifact provenance; verify deletion before creating
anything. Never retry deletion against a new replacement identity. The complete state-aware
resume table and original archival evidence are in `worklogs/RELEASE_READINESS_0.10.0.md`.
The replacement must remain `draft=true`, `published_at=null`. No public publication is authorized.

**Execution complete (2026-10-30):** PR #187 merged at `b085c87`; final-main Build 1956 and
normal tag-triggered Release 5 / run 41001157732 passed. New annotated tag object `7229ec12472649a0d9be0cd563a94e713bc206be`
peels to that release commit. New draft ID 428664381 has 11 downloaded/verified
fresh assets; the original draft/tag were removed under the guarded exception. The new tag
is immutable and the release remains unpublished. The readiness worklog and
`worklogs/release-0.10.0-p1/draft-replacement.json` preserve actual identities and hashes.

**A version that closes without a tag** (written up, then superseded by the next version before
it is tagged, as 0.9.7 and 0.9.8 were) keeps its entry and loses its definition: the commit that
adds the newer version's entry also deletes the older one's `[x.y.z]:` line. Git has no tag for it,
so `check-docs.py` skips it as a comparison base, and the next tagged version compares against the
most recent earlier release tag (`CHANGELOG_POLICY.md` rule 8). The checker enforces both directions:
a definition left on it names a tag that was never cut, and a tagged version without a definition is
missing its link. Never tag such a version retroactively.

(Steps 1–3 immediately above are this section's own. Everywhere else — including the
"pre-release step *n*" references `release.yml` prints in its error messages — a bare step number
means the **Pre-release checklist** at the top of this file.)

If an `## [Unreleased]` section is kept between releases, its definition is
`[Unreleased]: https://github.com/skyRolly/Anamorph/compare/<last tag>...HEAD`, and the release
commit renames the section to the version heading and re-points it. The section needs a tag to
compare from, so it exists only after the first tag, `0.9.9`, has been pushed. `check-docs.py`
refuses it, whatever its definition names, while this line has no release tag — including
throughout the cycle that prepares 0.9.9, when the 0.9.9 entry is in the file but its tag is not.
Add the section in a commit after the tag push, and first fetch the tags and `main` from this
repository's remote, as the checker names it (`git fetch --tags --refmap= origin
+refs/heads/main:refs/remotes/origin/main` in an ordinary clone; in a fork clone the remote that is this repository,
not the fork): the checker reads the tag refs of the checkout it runs in, with no network access, so a
clone that has not fetched the new tag refuses the section. It compares from the newest release tag on the line, so
tag the release commit on `main` itself: every later `main` commit, and every branch made from one,
then has the tag in its history. A branch made before the tag, or not merged with `main` since, is
bound by the release all the same — CI checks a same-repo pull request at its tip, so the checker reads
`main`'s tags for any branch headed there, and reports the release's missing entry as one on `main`
the branch's history does not hold — so merge `main` into it before adding the section; and a tag cut on a
branch other than `main` is no release, not even on that branch, until `main` holds its commit. CI's `docs` job fetches
the full history, every branch and every tag. Where the tags cannot be read at all (a directory that is
not the root of a git checkout), the checkout is a shallow clone, which cannot tell which tags are in
`HEAD`'s history (run `git fetch --unshallow --tags`), or it has no `main` of this repository (run the
command the checker prints: `git fetch --refmap= origin +refs/heads/main:refs/remotes/origin/main` in an ordinary
clone, or, where no remote is recognisably this repository, adding it as one), the checker refuses the
links that depend on them and says why.

**Date the CHANGELOG heading before tagging — the pipeline now enforces it.** `release.yml`
extracts the `## [x.y.z]` section **verbatim, heading included**, as the release **notes body**
(the release *title* is set separately to `Anamorph <version>`), so a heading still reading
`— Unreleased` would appear at the top of the published notes. Validation therefore **fails
closed unless the heading carries an ISO date** — which covers a bare `## [x.y.z]` with no date at
all, not only the literal word `Unreleased`.

Two practical consequences:

- Date the heading **in the commit the tag points at**, not afterwards — the check reads the
  tagged tree.
- A `workflow_dispatch` rehearsal only *warns* about an undated heading, so rehearsals stay green
  while the real tag does not.

Pushing the tag triggers `.github/workflows/release.yml`, which:

1. **Validates release metadata fail-closed** — the tag must be annotated, must equal the
   `CMakeLists.txt` `project VERSION`, `CHANGELOG.md` must already carry the `## [x.y.z]`
   section **carrying an ISO release date**, and that section must actually EXTRACT — the notes
   extractor itself runs here (`scripts/changelog-section.awk`, the same file the notes step runs,
   not a second implementation of it), so a `## [x.y.z]` line that only appears inside a fenced
   example fails now rather than after the build matrix (i.e. **pre-release steps 1–2** are
   enforced, not assumed). The date is then read off the **extracted** heading, so a dated example
   elsewhere in the file cannot vouch for an undated real entry; an undated heading — `— Unreleased`
   or bare — is rejected. The link definition is not re-checked here: `check-docs.py` has already
   gated it on every push.
2. **Runs the full existing gate exactly once** by *calling* `build.yml` (`workflow_call`) —
   the same 3-OS matrix, DSP + state suites, pluginval strictness 10 both modes ×3, symbol
   retain-then-strip, fail-closed artifact gating. Tag pushes do not trigger `build.yml`
   directly (its `branches` filter excludes tag events), so nothing builds twice.
3. **Creates a DRAFT GitHub Release** with the **exact per-platform payloads CI built and
   validated** (the `Anamorph-<OS>` staging trees) — archived as
   `Anamorph-<version>-<OS>.zip` with the executable bits the artifact transport drops
   restored on the known payload paths and then verified fail-closed inside the zip —
   plus the two installers (`Anamorph-<version>-Windows-Installer.exe`,
   `Anamorph-<version>-macOS.pkg`; already version-named at build time, fail-closed on
   absence or version skew, moved unmodified — the Linux installer is `install.sh` inside
   the Linux zip),
   the user manual (`Anamorph-<version>-UserManual.md`), the third-party attribution and the
   internal testing guide (`Anamorph-<version>-NOTICE.txt`, `Anamorph-<version>-THIRD_PARTY_LICENSES.md`,
   `Anamorph-<version>-SUPPORT.md` — the packages themselves are lean, so these accompany
   every download route from the release page), `SHA256SUMS.txt`
   over all assets, and a `RELEASE_MANIFEST.txt` (version / tag / commit / CI build number /
   hashes / run link), with the CHANGELOG section as the release notes. Debug-symbol artifacts stay
   internal (ADR-0021). Excluding them from the Draft asset list does not
   restrict access to Actions artifacts. See [packaging and symbol checks](PACKAGING.md#developer-symbols-and-artifact-access)
   and the [macOS coverage limits](CI_CD.md#debug-symbol-coverage).

**Publishing the draft is a manual maintainer action** — after the Level-5 audition
(RELEASE_POLICY precondition 7). Publishing makes the binaries publicly downloadable. The open
owner/legal decisions (`docs/COMMERCIAL_STATUS.md` §4; KI-015, the licence) are not a tag
precondition, but they are the owner's to settle before public or commercial distribution. No
signing/notarization yet (RH-PR-3/5); the installers ship unsigned, with the user-facing
consequences documented in `docs/user/INSTALLATION.md`.
Before public distribution, verify the [installer decision](PACKAGING.md#installer-agreement-review)
on every offered route. A complete internal Draft also contains manual
downloads that bypass the Linux R2 prompt. Compare `sh ./install.sh --license`
with the R2 block in the candidate's `EULA.md` and exercise acceptance and
refusal on its ZIP. Leave the current Draft unpublished.

A pipeline **rehearsal** without a tag: run `release.yml` via `workflow_dispatch`
(validate + full build; no release is created). That holds from any ref, a tag included: `validate`
takes the release path only for a tag **push**, so a rehearsal started from an existing tag writes
`is-release=false` and `draft-release` does not run (ADR-0059). A release is cut only by pushing the
annotated tag.

The owner authorizes the first annotated tag **`0.9.9`** and its **draft-only** release execution
(2026-10-21 UTC), after the sign-off records are integrated on final `main` and mandatory gates
pass. No version from 0.9.0 through 0.9.8 was tagged (ADR-0058). The remote tag and release manifest
record execution; historical CHANGELOG entries retain commit-SHA evidence permanently.
Publishing remains a separate maintainer action and is not authorized by this execution request.
Evidence [Verified]: .github/workflows/release.yml; .github/workflows/build.yml (`workflow_call`).

## After release

- Update `CHANGELOG.md` (repository root) if any post-tag fixes land.
- Refresh `docs/HANDOVER.md` (Current Version, Build/Test/Release Status).
- Re-run the compatibility checklist on the next version against the just-shipped one.

## Current package namespace (ADR-0063)

Base `tech.rolly.anamorph`; macOS receipts below it use `.vst3/.au/.app`. Expanded metadata
is checked by `build-pkg.sh`. Exact named component-to-receipt, choice and payload ownership must agree; a correct ID set alone does not pass. Windows AppId stays `{D1E3D8F8-C9CE-415C-AC73-A6AA842987BD}`.
The owner accepts the pre-release receipt break; there is no old-receipt alias or fallback.
ADR-0063 is Accepted; architecture review and the owner decision are approved, and #171 is merged.
At that namespace-merge checkpoint, actual receipt installation and DAW recall were
unverified. Later default-full receipt evidence at `f8e4e7f000db68b40cdea5e1a5c2d43fb4b983ac`
is recorded in [PR #174](https://github.com/skyRolly/Anamorph/pull/174). DAW recall
remains manual, and this evidence grants no release approval.
Current default-full receipt validation uses the guarded native smoke on main;
optional selections/co-installation retain their own package/consumer provenance.

Windows bundle and installer eligibility use the public staging checkpoint
after complete product selection. See [Packaging](PACKAGING.md).

The Windows installer icon gate (Accepted ADR-0064) verifies the exact checked-in B0 ICO before
ISCC and the generated Setup MAINICON afterward. Installer artifact upload also requires the
isolated component/install/reinstall/uninstall tests. No icon download or generic fallback
is allowed; normal signing/release authorization remains unchanged.

## Linux 0.10.0 correction and replacement boundary

The Linux scripts install only VST3. Standalone remains portable. The ZIP
contains no desktop helper/assets, desktop entries or AppStream metadata. Mandatory
source/staged package checks and real-UID/sudo native installation,
interruption/retry and preservation tests must pass before customer upload. See
PACKAGING, TESTING and Accepted ADR-0069 for the legacy resource preservation contract.
The staged package checker requires mode `0755` on both shell scripts, portable
Standalone and the VST3 module before upload; release ZIP permission restoration
does not substitute for this check.

For the next candidate, verify that a damaged staged module leaves the old
plug-in intact. Exercise a system install from a privately extracted ZIP
and preserve occupied probe files. The [installer tests](TESTING.md) cover
both installation modes. The hosted native result remains mandatory.

**Completed history:** PR #193 merged as `4c136881f245470577d66a7603f15b177ddcf3dc`.
The annotated `0.10.0` tag already points to that source; normal
[Release run 41173229942](https://github.com/skyRolly/Anamorph/actions/runs/41173229942)
(build 7) rebuilt the artifacts in unpublished draft **429760301**. ADR-0069 is
Accepted and ADR-0065 Superseded. The owner's separate real-machine completion
attestation closes NR-002; unsupplied test metadata and detailed NR-003 cases remain
NOT RECORDED/Deferred. See [release readiness](../../worklogs/RELEASE_READINESS_0.10.0.md)
and the [execution register](../../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md).
The merge, rebuild and draft replacement above are historical operations, not
outstanding instructions to repeat them.

**Current verification:** before owner release consideration, refresh the exact
tag/source/draft/asset identities, source-applicable automated release/native gates
and recorded manual-attestation scope against those records. Do not infer that a
later development PR's CI validates the existing draft's bytes, or invent missing
per-host results. The current review task leaves the tag, draft and assets unchanged.

**Future release or replacement:** obtain new owner authorization for the intended
release operations. For an authorized new candidate, build from the exact approved
source, run the normal mandatory release/native gates and applicable targeted manual
checks, and verify its manifest and asset hashes. Earlier approvals do not certify
changed binaries or authorize a new tag/draft replacement or publication. Publication
requires its own explicit owner authorization under RELEASE_POLICY.

## Native installed-receipt smoke test

`scripts/test-macos-receipts.py --self-test` exercises the installed-metadata parser,
payload comparison, receipt ownership, separation and environment guards. The macOS
packaging job runs it before `--package <actual.pkg> --staged-dir <validated tree>`.
Only this repository's disposable GitHub-hosted macOS VM may install. Existing product
receipts or system bundles cause refusal; no receipt is forgotten and no plug-in folder
is deleted. The real installer targets `/`; VM disposal is cleanup.

The gate reads real `pkgutil --pkgs`, `--pkg-info`, `--pkg-info-plist` and `--files`, checks
the three canonical `.vst3`/`.au`/`.app` IDs, versions, volume, installation locations,
component-owned file paths, installed bundle IDs/AU codes, and exact installed versus
staged payload bytes. Pre-existing receipts and any sibling receipts/payloads must be
unchanged. An empty sibling snapshot does not prove both products were co-installed.
The installed-receipts artifact retains JSON, installer log and raw receipt metadata.
PKG upload requires this gate. The smoke test covers default full installation; choice
combinations, broader upgrades, Finder/Dock and real DAW recall remain separate tests.
Linux self-tests are parser evidence, never a native installation pass.


Installed-receipt review closure: PKG CI artifacts require successful named liveness
and real installed-receipt verification, including every payload file/symlink. The
macOS bundle ZIP retains its independent gate; its availability is not evidence of
registered receipts or permission to publish a release. No release-policy change.


## Customer installation text maintenance (2026-10-26)

The shipped installation instructions are user guidance. Keep mode/destination,
permission, recovery/uninstall, component-retention, signing and attribution
information; internal project codes and development chronology add no install
step. This maintenance preserves existing translations and synchronizes changed
wording. It does not alter a command, payload, identity, signing policy or
installer behavior. Normal applicable native/archive gates remain required for
each newly produced CI artifact; older artifacts retain their own source hashes.

## Historical original 0.10.0 draft recovery (2026-10-30)

The original tag run failed before jobs on nested Actions read permissions (INC-018). PR #185
repairs the caller and passes a full native rehearsal. The original tag `0.10.0` pointed at `cd70a0b`; its exact
main-push validation run 40915335616 passed all gates and produced source build 1940. Recovery
used that run's validated staging trees/untouched installers and the original tagged metadata
validator/asset assembler. A local upload-host authentication failure required the repository-scoped
upload-only workflow on operational branch `recovery/0.10.0-draft-assets` (run 40926100598).
It checks the existing unpublished draft, original annotated tag and successful source run;
it has no release-creation/publication step. All 11 uploaded assets were independently downloaded
and verified, and source build 1940 is retained in the manifest. Full provenance and limitations:
`worklogs/RELEASE_READINESS_0.10.0.md`. Required human approval remains complete.
This recovery describes the superseded original candidate. The completed P1 replacement
used normal Release 5, new draft 428664381 and annotated tag object `7229ec12` on `b085c87`,
as recorded under "One-time unpublished 0.10.0 candidate supersession" above.


JUCE 9.0.5 review reconciliation (recorded 2026-11-04 Asia/Shanghai): owner Level-5 listening
and native/manual acceptance are **PASS — owner-attested** for the integrated upgrade. Exact tested
payload/source, execution date and environment details were not supplied. This acceptance is
separate from historical releases. PR #213 has since merged; no publication is authorized. Current records:
`worklogs/JUCE905_UPGRADE_REVIEW.md`. No release object, product version or commercial decision changes.
