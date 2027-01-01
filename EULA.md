# Anamorph — End-User Licence Agreement (DRAFT)

**Anamorph** · © 2027 RollyTech · Applies to: the Anamorph plug-in and Standalone application
(VST3, Audio Unit, Standalone) and their accompanying documentation.

---

## 0. Status of this document — read first

> **This is an unapproved draft, not a licence in force.** It was prepared inside the
> repository so that the terms a closed-source commercial product needs are written down and
> reviewable. No approval of this agreement is recorded. It is
> **not** presented by any installer, and no build of Anamorph currently ships it.
> The owner has authorized preparation of a no-charge binary licence for
> personal and commercial audio work. This document preserves the earlier
> evaluation proposal. Only direct testing permissions currently apply.
> Use the existing [installer](docs/procedures/PACKAGING.md#installer-agreement-review)
> for a single explicit decision before installation. No web step is planned.
> Manual ZIP, portable and unattended distribution remain outside this plan.
> See [commercial status](docs/COMMERCIAL_STATUS.md) for current decisions.
>
> Tracking: `KI-015` ([`docs/KNOWN_ISSUES.md`](docs/KNOWN_ISSUES.md)) ·
> `RISK-006` ([`docs/FUTURE_RISKS.md`](docs/FUTURE_RISKS.md)) ·
> `RH-R11` / `RH-F1` ([`docs/architecture/RELEASE_HARDENING_PLAN.md`](docs/architecture/RELEASE_HARDENING_PLAN.md)).
>
> Nothing in this repository is legal advice.

---

## 1. Definitions

| Term | Meaning |
|---|---|
| **Software** | The Anamorph audio plug-in and Standalone application in binary form — VST3, Audio Unit and Standalone builds — together with the installers, presets and documentation distributed with them. |
| **Licensor** | RollyTech. |
| **You** | The user or organisation installing or using the Software. |
| **Pre-release build** | Any build distributed before a general commercial release, including internal-testing and beta builds. Anamorph is in this phase today. |
| **Third-Party Components** | The software listed in [`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md) and attributed in [`NOTICE`](NOTICE). |

## 2. Licence grant

### 2.1 Pre-release evaluation licence (the current phase)

Where the Licensor supplies You with a Pre-release build for testing, the Licensor grants You a
personal, non-exclusive, non-transferable, revocable licence to install and use that build **for
the sole purpose of evaluating it and reporting the results to the Licensor**, for as long as the
Licensor permits. This grant conveys no other right of any kind.

Pre-release builds are, by definition, incomplete and unvalidated. Anamorph's own release rules
state that a build passing every automated gate is *"ready to audition," not final*
([`docs/policies/RELEASE_POLICY.md`](docs/policies/RELEASE_POLICY.md) precondition 7) — do not use
a Pre-release build for production work you cannot afford to lose.

Testing conduct and reporting are covered by [`SUPPORT.md`](SUPPORT.md).

### 2.2 Commercial end-user licence

*`[OWNER/LEGAL DECISION]` — not drafted. The commercial licensing model (per-seat, per-machine,
per-user, subscription or perpetual), the number of permitted activations, whether a licence is
transferable, and how it is delivered and validated are all undecided. No commercial licence is
offered by this repository.*

## 3. Restrictions

Except to the extent that mandatory law expressly permits otherwise (see §3.1), You may not:

1. **Redistribute.** Copy, publish, upload, sell, resell, rent, lease, lend, sublicense,
   time-share, bundle, or otherwise make the Software available to any third party.
2. **Reverse engineer.** Reverse engineer, decompile or disassemble the Software, or otherwise
   attempt to derive its source code, algorithms or internal structure from the binaries.
3. **Claim source rights.** A binary licence grants no right to receive, reuse
   or redistribute the source. The repository is currently readable in public.
   This agreement does not limit separate rights under applicable law, the
   hosting platform's terms or third-party licences.
4. **Modify or create derivative works**, including patching, hooking or repackaging the shipped
   binaries.
5. **Remove or obscure notices** — copyright lines, the About screen's version/build information,
   the third-party attribution in [`NOTICE`](NOTICE) and
   [`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md), or this document.
6. **Circumvent** any licensing, activation or integrity mechanism the Software may contain.
   *(Anamorph currently contains none: no licensing, activation or entitlement code exists
   anywhere in `src/`. The protection posture is proposed but not yet decided —
   [`docs/architecture/RELEASE_HARDENING_PLAN.md`](docs/architecture/RELEASE_HARDENING_PLAN.md)
   §5 (design only) and §8, which lists ADR-0018 as an ADR still to be written.)*

### 3.1 Rights that survive these restrictions

Some jurisdictions grant users non-excludable rights — for example a statutory right to decompile
for interoperability purposes. This document does not purport to remove any right that cannot
lawfully be removed.

*`[OWNER/LEGAL DECISION]` — how the reverse-engineering restriction (§3, restriction 2) is worded
for the EU, the UK and other markets with mandatory interoperability provisions needs counsel's
review before this EULA ships.*

## 4. Ownership

The Software is **licensed, not sold**. All right, title and interest in the Software, including
all intellectual property rights in it, remain with the Licensor and its suppliers. Rights not
expressly granted are reserved.

Product and third-party name usage is addressed separately in [`TRADEMARKS.md`](TRADEMARKS.md).

## 5. Third-Party Components

The Software incorporates Third-Party Components. Those components are governed by **their own
licences**, which are reproduced or cited in [`NOTICE`](NOTICE) and inventoried in
[`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md). Where a Third-Party Component's licence
grants You rights broader than this document, that licence governs **for that component**.

Nothing in §3 is intended to restrict a right You hold under a Third-Party Component's own licence.

## 6. Feedback

*`[OWNER/LEGAL DECISION]` - proposed terms for future submissions only.*

Feedback is optional. You keep ownership of your suggestions. The proposal
would permit RollyTech to evaluate and implement suggestions and distribute
the improvements. It would not give permission to publish your name,
reports, correspondence, audio, projects, code or attachments. Review the
scope of that permission separately from the handling of support data.

## 7. Data

The application and plug-ins process audio locally and make no network
connections of their own. Sending a report separately can disclose personal
information. See [privacy](PRIVACY.md) for local files and the distinct
handling of public reports and proposed private support.

## 8. No warranty

*`[OWNER/LEGAL DECISION]` — the binding wording, and its interaction with non-excludable consumer
guarantees in each market of sale, requires counsel. The following states the project's factual
position and the disclaimer it intends to give.*

The Software is provided **"AS IS" and "AS AVAILABLE", without warranty of any kind**, express or
implied, including any implied warranty of merchantability, fitness for a particular purpose,
non-infringement, or uninterrupted or error-free operation. The Licensor does not warrant that the
Software will meet Your requirements or work with any particular host application, operating system
or hardware.

Factually, on the current build:

- The host and format coverage that has actually been verified is recorded in
  [`docs/architecture/COMPATIBILITY_MATRIX.md`](docs/architecture/COMPATIBILITY_MATRIX.md); a real
  digital-audio-workstation host matrix has **not** been completed.
- Known defects and limitations are listed openly in
  [`docs/KNOWN_ISSUES.md`](docs/KNOWN_ISSUES.md).
- macOS builds are ad-hoc signed and **not notarized**; Windows installers are **not**
  Authenticode-signed (`KI-002`, `RH-PR-3`/`RH-PR-5`).

Some jurisdictions do not allow the exclusion of implied warranties; in those jurisdictions the
exclusion applies only to the extent permitted.

## 9. Limitation of liability

*`[OWNER/LEGAL DECISION]` — the liability cap, the carve-outs required by law (death or personal
injury, fraud, gross negligence), and the wording for each market of sale require counsel. No
figure is asserted here.*

Review whether indirect losses such as lost studio time or recordings
may be excluded. Direct liability and mandatory exceptions remain open. For a no-charge licence, a cap based on
the purchase price would be zero. No such cap has been agreed.

## 10. Term and termination

For a future public offer, the approved terms would take effect only
after explicit acceptance in the installer. Downloading, extracting,
installing or using a build alone would not establish agreement. The
current draft creates no rights or obligations. Existing testing permissions
continue under their own terms.

*`[OWNER/LEGAL DECISION]` - review termination grounds, notice, remedies
and any cure period before adopting terms. The proposed testing grant in
section 2.1 would also end when the Licensor withdraws the build or ends
the testing programme, whichever comes first.*

On termination You must stop using the Software and remove all copies from Your systems
(the uninstall steps for each platform are in
[`docs/user/INSTALLATION.md`](docs/user/INSTALLATION.md)).

## 11. Governing law and jurisdiction

*`[OWNER/LEGAL DECISION]` — undecided. No governing law, venue or dispute-resolution mechanism has
been chosen, and none is asserted here.*

## 12. Contact

*`[OWNER/LEGAL DECISION]` — no legal or licensing contact address is recorded in this repository.
The only contact detail present anywhere in the product is the About screen's link to
`https://www.rolly.tech` (`src/PluginEditor.h:1491`).*

---

## Open decisions blocking approval of this EULA

The final two rows retain the related owner decisions for traceability.

| # | Decision | Section | Tracked as |
|---|---|---|---|
| 1 | Authority to license the Software and official notice details | 1 | RH-F1 |
| 2 | Freeware terms and verification of explicit acceptance before installation. A paid offer is outside this scope. | 2 and 10 | RH-F1 |
| 3 | Interoperability rights and mandatory exceptions | 3.1 | RH-F1 |
| 4 | Limited permission for suggestions, separate from support data | 6 | Commercial status, item 8 |
| 5 | Warranty disclaimer wording per market | §8 | `RH-F1` |
| 6 | Liability cap and non-excludable carve-outs | §9 | `RH-F1` |
| 7 | Governing law, venue, dispute resolution | §11 | `RH-F1` |
| 8 | Legal/licensing contact address | §12 | `RH-F1` |
| 9 | Commercial JUCE 9 free tier. Owner confirmed applicable conditions. | scoped confirmation | RH-F1 |
| 10 | Steinberg VST 3 usage and distribution. Owner confirmed applicable conditions. | scoped confirmation | RH-F2 |

Items 9 and 10 are separate from approval of this agreement. The 2026-12-31
owner confirmation covers the proposed freeware scope. See the
[licensing record](THIRD_PARTY_LICENSES.md#open-licensing-decisions).
