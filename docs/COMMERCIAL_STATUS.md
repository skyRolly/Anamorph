# COMMERCIAL_STATUS.md

**Internal record — developer documentation, not a user-facing or legal document.**

The single place that states what Anamorph *is* commercially, what phase it is in, and which
owner/legal decisions are still open. It **indexes** the authoritative records rather than
restating them; where this file and the record it cites disagree, the cited record wins
(`SOURCE_OF_TRUTH.md`).

The latest verified unpublished Draft is [0.11.1](../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md#verified-0111-unpublished-draft).
The [0.11.0 readiness record](../worklogs/RELEASE_READINESS_0.11.0.md)
and earlier drafts retain their historical scope. The distribution decisions
below remain open.

**Owner decision, 2026-12-29 UTC.** RollyTech is the business entity for
Anamorph. The owner selected the free tier of the commercial JUCE 9 licence.
Confirm coverage under the [applicable terms](https://juce.com/legal/juce-9-licence/)
before external distribution. This selection grants no rights to redistribute
Anamorph. The proposed free public evaluation still needs separate review.

The 2026-09-27 review narrowed decision 6 to the trademark status of the
product and company names when the fourth widening algorithm became Dimensional.

---

## 1. Product model

| | |
|---|---|
| **Model** | **Closed-source commercial.** Owner statement, 2026-07-26. |
| **Source availability** | The repository is publicly readable. No product source licence is declared. See section 4, items 2 and 5. |
| **Own licence terms** | **None declared.** There is no `LICENSE` file at the repository root and no EULA is presented by any installer. Absent a grant, all rights are reserved by default. Tracked as **KI-015** / **RISK-006** / **RH-R11**. |
| **Draft terms that exist** | [`EULA.md`](../EULA.md) — an unapproved draft with every open decision marked; not in force, not shipped. |
| **Price / sale channel** | Not decided, not implemented. No purchase, activation, licence-key or entitlement mechanism exists anywhere in the code; the protection posture is an unwritten decision (`RELEASE_HARDENING_PLAN.md` §8, ADR-0018 required, not yet written). |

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
- **No commercial distribution may occur** until the items in §4 are closed.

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

None of these is an engineering task; no code change can close any of them.

| # | Decision | Blocks | Authoritative record |
|---|---|---|---|
| 1 | **Commercial JUCE 9 licence.** RollyTech selected the free tier. Verify eligibility and compliance with its terms for the intended distribution. | external distribution | `THIRD_PARTY_LICENSES.md` §"Open licensing decisions" #1; `KI-015`; `RISK-006`; `RH-R11`/`RH-F1` |
| 2 | **Anamorph's own `LICENSE`.** The repository declares no terms for its own source or binaries. | commercial release | `THIRD_PARTY_LICENSES.md` §"Open licensing decisions" #2; `KI-015`; `RISK-006`; `RH-R11`/`RH-F1` |
| 3 | **EULA** for the distributed binaries. A draft exists ([`EULA.md`](../EULA.md)) with 10 marked open decisions; no installer presents it. | commercial sale | `THIRD_PARTY_LICENSES.md` §"Open licensing decisions" #3; `EULA.md` §"Open decisions" |
| 4 | **Steinberg VST 3 review.** The SDK code bundled with JUCE 9.0.7 is MIT, but the VST name/logo and the plug-in development/distribution terms are governed separately. | commercial VST3 distribution | `THIRD_PARTY_LICENSES.md` §3; `RH-R10`/`RH-F2`; `TRADEMARKS.md` §4 |
| 5 | **Repository visibility.** The GitHub repository `skyRolly/Anamorph` is **public**, with forking enabled and no `LICENSE` file, while the product model is closed-source commercial. Whether the source stays publicly readable is an owner decision with a direct bearing on decisions 1–3. Stated as a fact; no determination is made here. | should be settled alongside 1–3 | *this document* |
| 6 | **Trademark status** of "Anamorph" and "RollyTech". | any ™/® use; commercial release | `TRADEMARKS.md` §1, §4 |
| 7 | **Privacy/controller identity** and any statutory disclosure required in a market of sale. Anamorph collects nothing, so the factual position is simple; the formal disclosure is not written. | commercial sale in regulated markets | `PRIVACY.md` §7 |
| 8 | **Ownership of tester feedback.** | tester programme | `EULA.md` §6 |

## 5. What engineering has already discharged

So that these are not re-opened as if outstanding:

- **Third-party attribution.** `NOTICE` and `THIRD_PARTY_LICENSES.md` include
  the verified selected JUCE 9.0.7 texts. The [0.11.0 engineering assessment](../worklogs/JUCE907_0110_ATTRIBUTION_FINALIZATION.md)
  records representative Linux, Windows and macOS linked-code evidence and
  explicit LTO and unobserved-component limits. The release workflow attaches
  both files as assets, the sole carrier of the IJG line since `INSTALL.txt`
  became installation-only. Both files match their respective 0.11.0 and 0.11.1 tags.
  The owner/legal decisions in section 4 remain open.
- **Build/supply-chain hardening.** `ADR-0021`; JUCE pinned to an immutable commit (`ADR-0022`).
- **Release pipeline.** Tag-triggered, fail-closed, draft-only (`RH-PR-8`).
- **Installers** for Windows and macOS, plus Linux install scripts (`RH-PR-5b`/`RH-PR-6`) — built
  in CI from the same validated staging directories as the zips.
- **User and tester documentation.** `docs/user/` (manual + installation guide), `SUPPORT.md`.
- **Legal/product documents.** `EULA.md` (draft), `PRIVACY.md`, `TRADEMARKS.md`, this record.

## 6. Preconditions for a commercial release

Both lists must be empty:

**Owner/legal** — §4 items 1, 2, 3, 4 (and 6, 7 for the markets concerned).

**Engineering / process for 0.11.1.** The [release record](../worklogs/NEXT_RELEASE_DEVELOPMENT_ROADMAP.md#verified-0111-unpublished-draft)
lists the completed tag gates and the remaining public evaluation work.
Check JUCE coverage before any external distribution, including a free
evaluation. The current support terms apply to invited testers only.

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
