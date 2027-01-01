# COMMERCIAL_STATUS.md

**Internal record — developer documentation, not a user-facing or legal document.**

The single place that states what Anamorph *is* commercially, what phase it is in, and which
owner/legal decisions are still open. It **indexes** the authoritative records rather than
restating them; where this file and the record it cites disagree, the cited record wins
(`SOURCE_OF_TRUTH.md`).

The latest verified unpublished Draft is [0.11.1](../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md#verified-0111-unpublished-draft).
The [0.11.0 readiness record](../worklogs/RELEASE_READINESS_0.11.0.md)
and earlier drafts retain their historical scope.

**Owner decisions, 2026-12-29 and 2026-12-31 UTC.** RollyTech is the
product brand. The owner selected the free tier of the commercial JUCE 9
licence and subsequently confirmed the applicable JUCE, Steinberg and brand
conditions for the planned free binary release. Use RollyTech throughout
the proposed terms. This wording does not assert registration or establish
signing eligibility. Verify required disclosures before any public offer.

Prepare a no-charge US launch for mixing engineers on Linux, Windows and
macOS. The intended licence permits personal and commercial audio work,
sharing the official link and managed internal installation. It would not
permit public mirroring or distribution of modified builds. Source terms
and end-user terms require separate adoption. These instructions change no
current rights, repository access, release assets or publication status.

The 2026-09-27 review narrowed decision 6 to the trademark status of the
product and company names when the fourth widening algorithm became Dimensional.

---

## 1. Product model

| | |
|---|---|
| **Model** | Proprietary. The 2026-07-26 commercial model remains historical context. The first public offering in preparation is freeware. |
| **Source availability** | The repository is publicly readable. No product source licence is declared. See section 4, items 2 and 5. |
| **Own licence terms** | **None declared.** There is no `LICENSE` file at the repository root and no EULA is presented by any installer. Absent a grant, all rights are reserved by default. Tracked as **KI-015** / **RISK-006** / **RH-R11**. |
| **Draft terms that exist** | [EULA](../EULA.md) for review only. It has no effect and does not ship. |
| **Price / sale channel** | No sale in the planned first offering. No purchase, activation, key or entitlement mechanism exists. A paid model remains out of scope. |

## 2. Current phase — internal testing

The **0.11.1** pre-1.0 Draft is unpublished and remains in the
**internal / beta testing** phase (see [Handover](HANDOVER.md)).

- Builds reach testers as per-push CI artifacts today. The **GitHub Release**
  route produced the 0.11.1 Draft from an annotated tag. The owner
  confirmed Level 5 for this scope. Publication still requires separate
  authorization and a manual maintainer action.
- **No Anamorph EULA is in force** (`EULA.md` §0, and §1 above). Testers hold builds by the owner's
  direct permission, for evaluation and reporting only; `EULA.md` §2.1 is the **draft** wording
  intended to cover that phase, not its source. The tester-facing statement is
  [`SUPPORT.md`](../SUPPORT.md) §1.
- Feedback runs through the project's testing channel, defined in `SUPPORT.md`.
- Public distribution requires separate authorization and completion of the applicable items in section 4.

## 3. Distribution model

| Channel | What ships | Status |
|---|---|---|
| **GitHub Releases** (manual publication from a draft) | flat permission-preserving zips per platform, Windows Inno Setup installer, macOS `.pkg`, user manual, `NOTICE`, `THIRD_PARTY_LICENSES.md`, `SUPPORT.md`, `SHA256SUMS.txt`, `RELEASE_MANIFEST.txt` | implemented. The 0.11.1 and 0.11.0 unpublished Drafts were verified. The 2026-10-31 snapshot recorded unpublished drafts for 0.9.9 and 0.10.0. |
| **Per-push CI artifacts** | loose-file payloads for testers; the same trees are archived into the release zips | implemented |
| **Commercial storefront** | — | does not exist; not designed |

Packages themselves are deliberately **lean** — payload + `INSTALL.txt` only, and since
2026-07-26 `INSTALL.txt` carries installation instructions plus a copyright line and nothing
else. Legal and support documents accompany a download as release-page assets, which are
therefore the sole carrier of the mandatory IJG acknowledgement
(`RELEASE_POLICY.md` §"Third-party attribution"). The product model is stated **once for a general audience** — `README.md`
§Licensing — and is otherwise kept only where it is operative: §1 above, the legal class
(`NOTICE`, `EULA.md`, `PRIVACY.md`, `TRADEMARKS.md`, `THIRD_PARTY_LICENSES.md`), the
internal/testing class (`SUPPORT.md` §1 and the bug-report form) and the developer documents where
it drives the JUCE-tier consequence (`KI-015`, `RISK-006`, `RH-R11`). User-facing documents are
deliberately **not** repeat-labelled (owner instruction, 2026-07-26).

**Which documents are published as release assets — a deliberate split.** `EULA.md` is **not**
published, because it is an unapproved draft: shipping it would present it as terms in force,
which `EULA.md` §0 explicitly denies. `TRADEMARKS.md` and this file are internal-facing and are
not published either. `PRIVACY.md` is currently repo-only as well; the repository is public
(§4 item 5), so testers reach `EULA.md`, `PRIVACY.md` and this file by the absolute GitHub URLs
`SUPPORT.md` links, while `TRADEMARKS.md` is reachable only from `README.md` and `EULA.md` §4.
None of them travels with an offline download. *Adding `PRIVACY.md` to the release assets is a
two-line `release.yml` change (a staging `cp` plus an asset argument to `gh release create`) and a
reasonable next step — it is a packaging-behaviour change and therefore an owner call, not one
this documentation pass makes.*

**Signing status:** macOS bundles are ad-hoc signed and **not notarized**; Windows installers are
**not** Authenticode-signed (`KI-002`, `RH-PR-3`/`RH-PR-5`). Both are user-visible on first launch
and are documented in `docs/user/INSTALLATION.md`.

## 4. Open owner / legal decisions

Owner confirmations are scoped to the intended distribution. No terms
revision, account details, financial records or registration identifiers
were supplied. Reassess material changes to the licence, use or parties.

| # | Decision | Blocks | Authoritative record |
|---|---|---|---|
| 1 | **Commercial JUCE 9 licence.** Eligibility and applicable conditions confirmed by the owner for the planned free release. | Reassess if scope changes | [Dependency record](../THIRD_PARTY_LICENSES.md#open-licensing-decisions), RH-F1 |
| 2 | **Anamorph rights.** Verify licensing authority, required disclosures, source notice and permissions under the RollyTech name. | Public distribution | KI-015, RISK-006, RH-R11 |
| 3 | **End-user terms.** Prepare [one decision in the existing installer](procedures/PACKAGING.md#installer-agreement-review). Current packages do not present the agreement. Keep manual, portable and unattended delivery on hold. | Public distribution | [Draft](../EULA.md), RH-F1 |
| 4 | **Steinberg.** Owner confirmed applicable conditions. Check final materials against those conditions separately from the SDK code licence. | Final presentation | [Mark review](../TRADEMARKS.md), RH-F2 |
| 5 | **Access.** The repository is public with forking enabled. A private source and public distribution split is a proposal only. Preserve existing evidence and check links, notices and artifact readership before any change. | Channel readiness | [Packaging](procedures/PACKAGING.md) |
| 6 | **Product and brand.** Owner confirmed intended use. No registration is asserted. | Any later registration claim | [Names](../TRADEMARKS.md) |
| 7 | **Support privacy.** Verify required disclosures, contact, access, provider copies and the selected 90/30-day deletion schedule before opening private support. | Public support | [Privacy](../PRIVACY.md) |
| 8 | **Feedback.** Review the proposed permission for future suggestions separately from access to reports and attachments. Contributors retain ownership. | Public terms | [Draft](../EULA.md#6-feedback) |

## 5. What engineering has already discharged

So that these are not re-opened as if outstanding:

- **Third-party attribution.** `NOTICE` and `THIRD_PARTY_LICENSES.md` include
  the verified selected JUCE 9.0.7 texts. The [0.11.0 engineering assessment](../worklogs/JUCE907_0110_ATTRIBUTION_FINALIZATION.md)
  records representative Linux, Windows and macOS linked-code evidence and
  explicit LTO and unobserved-component limits. The release workflow attaches
  both files as assets, the sole carrier of the IJG line since `INSTALL.txt`
  became installation-only. Both files match their respective 0.11.0 and 0.11.1 tags.
  Product rights and distribution remain separate decisions under section 4.
- **Build/supply-chain hardening.** `ADR-0021`; JUCE pinned to an immutable commit (`ADR-0022`).
- **Release pipeline.** Tag-triggered, fail-closed, draft-only (`RH-PR-8`).
- **Installers** for Windows and macOS, plus Linux install scripts (`RH-PR-5b`/`RH-PR-6`) — built
  in CI from the same validated staging directories as the zips.
- **User and tester documentation.** `docs/user/` (manual + installation guide), `SUPPORT.md`.
- **Legal/product documents.** `EULA.md` (draft), `PRIVACY.md`, `TRADEMARKS.md`, this record.

## 6. Preconditions for a commercial release

The free binary plan does not approve a paid offering. A sale requires its
own review. For public freeware, close the outstanding product, delivery and
support items in section 4 and check applicable notices for every channel.

**Engineering / process for 0.11.1.** The [release record](../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md#verified-0111-unpublished-draft)
describes the tagged build. Existing testing permission applies to invited
testers. The unmodified Draft has no approved public binary licence.

**Historical engineering / process status for 0.9.9.** The owner completed the Level-5 audition
and attested checklist items 5 and 7, so `RELEASE_POLICY.md` preconditions 1–7 are recorded as met (`docs/HANDOVER.md`
Release Status). The first tag is decided: **0.9.9**, written bare (ADR-0058, ADR-0059).

**Historical scope discussion for the 0.9.9 tag.** The seven preconditions in
`RELEASE_POLICY.md` did not include section 4, and a tag push only drafts
a GitHub Release, so §4 is not a code, CI or tag blocker. Items 1–4 block **commercial** distribution and sale.
Publishing the draft makes the binaries publicly downloadable; whether that distribution itself needs item 1 or 2
settled first is the owner's legal/commercial decision, and this repository does not answer it (`KI-015`). No item
here is declared cleared.

The rest of this paragraph is the record as of 2026-09-03, when the one item was **the Level-5 audition, reopened
for 0.9.7.**
`RELEASE_POLICY.md` precondition 2, the
compatibility gate, is satisfied: `RELEASE_COMPATIBILITY_CHECKLIST.md` stands at **eight of eight boxes** —
six with measured evidence (that file's §Completion record and §Evidence name what was run for each; box 6,
latency reporting, was **re-run for 0.9.7** because ADR-0034 changed the reported value), and
**Host matrix** and **Automation playback** on the **maintainer's attestation** of 2026-09-01, recorded the way
precondition 7 was: verdict, date and performer, with the hosts, operating systems, plug-in formats and
automation lanes exercised marked NOT RECORDED because they were not supplied. The **Level-5 manual audition
is OPEN for 0.9.7**: the 2026-08-15 audition covered the
then-shipping 0.9.4 / JUCE 9.0.1 build and did not carry over (the machine code changed on every
x86-64 platform under ADR-0031/0032, and the engine gained the 0.9.6 fixes — ER-DOC-01), so it was
re-run, and **the maintainer performed it against the final 0.9.6 build and it PASSED** (recorded
2026-09-01; `docs/procedures/LEVEL5_AUDITION.md` §Recorded auditions, where the fields the report
did not supply are marked NOT RECORDED rather than inferred) — and **that verdict likewise does not carry
to 0.9.7**, which changes what the plug-in reports to the host and changes one audible behaviour beyond
latency (a forced swap crossing the Drive engagement threshold with oversampling selected now dry-fills
instead of dipping to silence). So the tag is blocked by two things, not one: KI-015 (§4), an owner/legal
action, and this audition. Every ADR remains `Accepted`. Signing and notarization
(`RH-PR-3`/`RH-PR-5`) are not release-blocking but are user-visible.

---

**Maintenance rule.** When any §4 decision is made, update the authoritative record first
(`KNOWN_ISSUES.md` / `FUTURE_RISKS.md` / `RELEASE_HARDENING_PLAN.md` / `THIRD_PARTY_LICENSES.md`),
then this index, then `DOCUMENTATION_COVERAGE.md`
(`docs/policies/DOCUMENTATION_LIFECYCLE_POLICY.md`).
