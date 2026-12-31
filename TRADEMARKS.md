# Anamorph — Trademark and name-usage notes

**Anamorph** · © 2026 RollyTech · Closed-source commercial audio software.

This is a factual record of the names used by and around Anamorph, and of the name-usage
obligations the project's own dependency licences impose. **No trademark claim, registration
status or legal determination is asserted here.** Nothing in this document is legal advice.

---

## 1. Anamorph and RollyTech

| Name | Where it appears | Status |
|---|---|---|
| **Anamorph** | product name in `CMakeLists.txt:14, 439`, About, artifacts and installers | No registration status is asserted. |
| **RollyTech** | brand and manufacturer string in `CMakeLists.txt:434`, the copyright line and preset directory | No registration status is asserted. |
| **`www.rolly.tech`** | About-screen link — `src/PluginEditor.h:1491` | Domain, not a mark. |

Until the owner records a registration status, documentation must describe these as *names*, and
must not print a ™ or ® symbol next to them — an unfounded registration symbol is itself a
misrepresentation risk.

### Use of the Anamorph name by others — not decided

The repository's recorded position is that no terms are declared and all rights are reserved by
default ([`docs/COMMERCIAL_STATUS.md`](docs/COMMERCIAL_STATUS.md) §1), so no right to use the
product or company name is granted with a copy of the software. Nothing in this repository
restricts referring to Anamorph by name in a review, a tutorial, a compatibility list or a bug
report, and no brand-usage policy exists (§4 item 3). Using the name or any Anamorph branding
**as your own**, on your own product, or in a way that suggests endorsement or origin, does not
follow from possessing a copy.

*`[OWNER/LEGAL DECISION]` — no position on third-party use of the Anamorph or RollyTech names is
recorded, and none is determined here.*

*`[OWNER/LEGAL DECISION]` — a formal brand-usage/press-kit policy (logo files, permitted variants,
minimum clear space, colour) does not exist. None is needed for the internal-testing phase.*

## 2. Third-party marks appearing in Anamorph and its documentation

All of the following belong to their respective owners. They appear here, in the user manual and
in the installation guide **descriptively** — to say which format Anamorph builds, which operating
system a step applies to, or which host a setting lives in.

| Mark | Owner | Why it appears | Where the mark is used in this repo |
|---|---|---|---|
| **VST**, **VST 3** | Steinberg Media Technologies GmbH | Anamorph builds a VST3 plug-in | `THIRD_PARTY_LICENSES.md` §3 |
| **Audio Units** / **AU**, **macOS**, **GarageBand**, **Apple Silicon**, **Rosetta**, **Gatekeeper** | Apple Inc. | the macOS AU build, install steps and the notarization notes | `docs/user/INSTALLATION.md`, `docs/architecture/COMPATIBILITY_MATRIX.md` |
| **Windows**, **SmartScreen** | Microsoft Corporation | the Windows build and its unsigned-installer warning | `docs/user/INSTALLATION.md`, `packaging/windows/INSTALL.txt` |
| **JUCE** | Raw Material Software Limited | the framework Anamorph is built with | `THIRD_PARTY_LICENSES.md` §1 |
| **AAX**, **Pro Tools** | Avid Technology, Inc. | AAX is named to state it is **Not Supported**; Pro Tools is named in the list of hosts with no in-repo test evidence | `docs/policies/COMPATIBILITY_POLICY.md`; `docs/architecture/COMPATIBILITY_MATRIX.md:55,132` |
| **ASIO** | Steinberg Media Technologies GmbH | named only to state it is not enabled | `THIRD_PARTY_LICENSES.md` §4 |
| **REAPER**, **Ableton Live**, **Cubase**, **Nuendo**, **FL Studio**, **Bitwig Studio**, **Ardour** | Cockos Inc.; Ableton AG; Steinberg Media Technologies GmbH; Image-Line; Bitwig GmbH; the Ardour project | host-specific rescan and troubleshooting instructions | `docs/user/USER_MANUAL.md:102-108`, `docs/user/INSTALLATION.md` |
| **Linux** | Linus Torvalds | the Linux build target | throughout |
| **OpenGL** | Khronos Group | the GPU compositing path on macOS/Windows | `THIRD_PARTY_LICENSES.md` §2 |
| **Inno Setup**, **pluginval** | jrsoftware; Tracktion Corporation | build/CI tooling, never redistributed | `THIRD_PARTY_LICENSES.md` §6 |

Owner names are the commonly stated proprietors of each mark. Only Steinberg Media Technologies
GmbH (`NOTICE:170`), the Khronos Group (`NOTICE:489`) and Raw Material Software Limited
(`NOTICE:23`) are independently recorded elsewhere in this repository; the rest are stated for
identification only. *`[OWNER/LEGAL DECISION]` — verify each proprietor before any commercial use
of these names.*

## 3. Name-usage obligations that the dependency licences actually impose

These are **binding conditions of licences Anamorph relies on**, not courtesy. They are already
reproduced in [`NOTICE`](NOTICE) and inventoried in
[`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md); they are restated here because each is a
*naming* restriction rather than an attribution one.

1. **Independent JPEG Group (libjpeg)** — the IJG licence forbids using an IJG author's or
   company name in advertising or publicity relating to the software without prior written
   permission. Anamorph does not. The separate mandatory acknowledgement — *"this software is
   based in part on the work of the Independent JPEG Group"* — is carried in `NOTICE`,
   published as a release asset next to every download.
2. **Xiph.Org Foundation (FLAC, Ogg Vorbis)** — the BSD 3-clause third clause forbids using the
   Foundation's name, or its contributors' names, to endorse or promote Anamorph without prior
   written permission. Anamorph does not.
3. **zlib** — condition 1 forbids misrepresenting the origin of the software; Anamorph does not
   claim authorship of any third-party component.

## 4. Open review items

The JUCE 9.0.7 SDK [introduction](https://github.com/juce-framework/JUCE/blob/ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a/modules/juce_audio_processors_headless/format_types/VST3_SDK/README.md#L25-L28)
mentions a signing requirement. Its later [licensing section](https://github.com/juce-framework/JUCE/blob/ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a/modules/juce_audio_processors_headless/format_types/VST3_SDK/README.md#L244-L258)
describes MIT terms, says proprietary licensing is no longer offered and
treats branding separately. Review both passages with the current Steinberg
terms before drawing a conclusion about any agreement.

The bundled [usage guidelines](https://github.com/juce-framework/JUCE/blob/ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a/modules/juce_audio_processors_headless/format_types/VST3_SDK/VST3_Usage_Guidelines.pdf)
address product materials and compatibility claims in sections 1-5 and
first use and credits in section 15. The 0.11.1 manual and the three ZIP
installation texts refer to VST3 without the section 15 credit. Review
the intended distribution, marks, credits and any permitted artwork before
public use. The MIT copyright notice covers the SDK code.

| # | Item | Why it is here | Tracked as |
|---|---|---|---|
| 1 | **Steinberg VST 3.** Owner confirmed applicable conditions for planned freeware. Check credit placement on final materials. | Preparation | RH-R10 / RH-F2 |
| 2 | **Anamorph and RollyTech.** Owner confirmed intended name and logo use. No registration claim. | Check before adding registration symbols | RH-F1 |
| 3 | **Brand-usage policy for third parties** — does not exist; not needed for internal testing. | post-release | — |

The owner confirmations are dated 2026-12-31 UTC. For product terms and the
commercial JUCE licence, see [commercial status](docs/COMMERCIAL_STATUS.md) for the
consolidated list.

---

All other product names, company names and marks mentioned in Anamorph's documentation are the
property of their respective owners and are used for identification purposes only.
