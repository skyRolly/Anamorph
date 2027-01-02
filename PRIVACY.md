# Anamorph — Privacy statement

**Anamorph** · © 2027 RollyTech · Closed-source commercial audio software.

**Anamorph collects nothing, sends nothing and contacts no server.** It has no telemetry, no
analytics, no usage reporting, no crash reporting, no licence check and no update check. It works
fully offline and behaves identically with the network disconnected.

The technical sections describe the application in this repository.
Section 4 separates current testing channels from a planned private support
service. This document is not legal advice.

---

## 1. What leaves your machine

**Nothing.** The plug-in and the Standalone application open no network connection of their own.

| Fact | Evidence |
|---|---|
| The embedded web browser is disabled and libcurl is not linked, for every target — the plug-in, both test binaries, and the three off-by-default developer executables (benchmark, DSP dump, fuzz harness) | `CMakeLists.txt:510-511` (`JUCE_WEB_BROWSER=0`, `JUCE_USE_CURL=0`), `CMakeLists.txt:560, 564`, `CMakeLists.txt:612, 616`, `CMakeLists.txt:654, 658`, `CMakeLists.txt:697, 701`, `CMakeLists.txt:740, 744` |
| The release linker can discard unused code. This setting alone does not establish network behavior. | `CMakeLists.txt:329` (`-Wl,--gc-sections`), `CMakeLists.txt:325` (`-Wl,-dead_strip`, Apple), `CMakeLists.txt:141` (`/OPT:REF`, MSVC) |
| JUCE's own usage reporting and splash screen are disabled | `CMakeLists.txt:532-533` (`JUCE_DISPLAY_SPLASH_SCREEN=0`, `JUCE_REPORT_APP_USAGE=0`) |
| No analytics, telemetry, crash-reporting or update-check code exists in `src/` | no such symbol appears anywhere under `src/` |

### The one link in the interface

The About screen shows a clickable link to `https://www.rolly.tech`
(`src/PluginEditor.h:1491`). It is an ordinary hyperlink: **Anamorph never opens it by itself.** If
you click it, your operating system opens the address in your default web browser, and from that
point the ordinary privacy behaviour of your browser and that website applies — outside Anamorph's
control and outside this document's scope.

## 2. What is written to your disk

The following local files can contain settings, names or paths:

| What | Where | When |
|---|---|---|
| **User presets** (`.anamorph`, XML) — sound-parameter values and a preset name you choose | your user application-data directory, under `RollyTech/Anamorph/Presets/` (Linux `~/.config/…`, macOS `~/Library/…` — JUCE's `userApplicationDataDirectory` is `~/Library`, without an `Application Support` segment — Windows `%APPDATA%\…`) — `src/PresetManager.cpp:107-114` (`presetDirectory`), written by `writeUserPreset` at `src/PresetManager.cpp:1251-1315` | on Save, the app can create the directory and check a matching local file. It stages the preset in the same folder only after submission. A crash can leave a temporary file there. The directory is also created the first time you open the **Load Preset** dialog (`src/PluginEditor.cpp:2552`, `dir.createDirectory()` in `showLoadPreset`) |
| **Session state** — the full parameter set, A/B slots and view settings, serialised as XML, plus the name of the preset you had selected and — since 0.9.2 — a reference to *which* preset that was, so reopening the project restores the checkmark (`src/PluginProcessor.cpp`, `getStateInformation`; encoded by `PresetManager::encodeSelection`) | inside **your host's** project/session file; Anamorph hands the data to the host, which decides where to store it | whenever the host saves its session |
| **Standalone application settings** — audio-device selection, input-mute flag, last plug-in state, the window position, and the full path of the last state file you opened or saved from the Standalone's own Save/Load dialog | `Anamorph.settings`, written by JUCE's standard Standalone wrapper (Linux `~/.config/Anamorph.settings`, macOS `~/Library/Application Support/Anamorph.settings`, Windows in the user application-data folder) — `juce_audio_plugin_client_Standalone.cpp:71-82` in the pinned JUCE tree; the path entry is written at `juce_StandaloneFilterWindow.h:198` and read at `:187`, the window coordinates at `:752-753` | Standalone only; never when running as a plug-in |

**Linux preset location.** The table gives the default. The [pinned JUCE lookup](https://github.com/juce-framework/JUCE/blob/ae9ad0d7bc5f7a96d11c69b23c1560132aadb99a/modules/juce_core/native/juce_Files_linux.cpp#L88-L135)
reads `~/.config/user-dirs.dirs`. If its `XDG_CONFIG_HOME` entry points
to an existing directory, look under that directory for
`RollyTech/Anamorph/Presets`. Setting the environment variable alone
does not redirect this lookup. This note concerns user presets only.

Two entries are filesystem paths rather than settings, and both are written only as a direct result
of something you did:

- the Standalone's `lastStateFile`, written only if you use the Standalone's own Save/Load-state
  dialog;
- the session's preset references — **three** of them: one for the preset you have selected and one
  for **each A/B slot**. The rule is one condition with two halves
  (`PresetManager::encodeSelection`, `src/PresetManager.cpp:1365-1385`): a preset is recorded by its
  **file name** alone when its parent path exactly matches your preset folder and its name
  cannot be mistaken for a path. **Otherwise the full filesystem path is stored**. The file-name form is
  deliberate — it keeps the folder's location (and with it your account name) out of the saved
  project, and lets a project opened on another machine still find the preset. Three situations
  produce the path form:
  - a preset opened with **Load Preset...** from **outside** your preset folder,
    including a path with different capitalization in the parent directory;
  - one in a **sub-folder** of your preset folder, which is also only reachable through
    **Load Preset…**;
  - one sitting directly in the folder whose **file name itself looks like a path** — on macOS and
    Linux, a name beginning with `~`. This is the only one of the three that does not involve
    **Load Preset…**: such a preset is an ordinary drop-down entry, and it is the *name* alone that
    forces the path form, because a bare `~name` would not point back at the file on reload.

  An A/B slot keeps its reference until you switch into that slot again or overwrite it, so a path
  can persist in the project after the preset stops being the one you are using.

A filesystem path contains your account name on most systems. Apart from those two entries, none of
these files contains personal data beyond what you type into them (a preset name), and none is
transmitted anywhere.

### There is no log file

Anamorph writes no log and produces no diagnostic output. This is why bug reports depend on
reproduction steps and the version/build number rather than on attachments — see
[`SUPPORT.md`](SUPPORT.md).

## 3. Audio

Anamorph processes audio in real time on your machine. It does not write
your audio to disk, include audio samples in saved presets or plug-in
state, or upload audio. Your host can record or render audio separately.

The engine keeps up to 16,384 recent stereo output frames in memory for
the vectorscope and spectrum display. New frames overwrite the oldest.
Closing the editor does not clear this history. The buffer belongs to the
processor and can remain in memory while processing is stopped.
See the [output tap](src/dsp/AnamorphEngine.cpp), [display buffer](src/dsp/ScopeBuffer.h)
and [lifetime test](tests/scope_snapshot_tests.h).

## 4. What you send us, by choosing to

The only information that reaches the project is what **you** put in a test report or bug report —
version and build number, operating system, host and format, reproduction steps, and any
screenshots or recordings you attach. What is asked for and why is set out in
[`SUPPORT.md`](SUPPORT.md) and in the report form
(`.github/ISSUE_TEMPLATE/bug_report.yml`).

Reports filed on the GitHub issue tracker are **public**, and are stored and processed by GitHub
under GitHub's own terms and privacy policy — not under this document. Attach nothing you would
not publish. For a **security** problem, follow [`SUPPORT.md`](SUPPORT.md) §6 — GitHub's private
vulnerability reporting if the repository's *Security* tab offers it, otherwise ask for a private
contact without posting details. For anything else you should not post publicly, use the private
channel **if one was given to you** for this testing round ([`SUPPORT.md`](SUPPORT.md) §3); no
private address is recorded in this repository.

**Planned private support.** RollyTech has selected the following limits
for a future private channel. They do not apply to the public issue tracker
or establish a current deletion service. Restrict access to authorized
support staff. Delete private correspondence within 90 days of case closure.
Delete diagnostic attachments as soon as they are no longer needed and
within 30 days of closure. Document any legally required retention separately.
Verify provider copies, backup expiry, access controls and deletion before
opening the channel. Do not send unsanitized material.

## 5. Third-party components

Anamorph statically compiles third-party libraries (JUCE and the components it vendors). They are
inventoried in [`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md) and attributed in
[`NOTICE`](NOTICE). **None of them is a network, analytics or telemetry component** — the set is
GUI rendering, text shaping, image/audio codecs, the plug-in format SDKs and OpenGL declarations.
The [historical Linux dependency list](THIRD_PARTY_LICENSES.md#5-dynamically-linked-system-libraries)
does not include libcurl. The [excluded components](THIRD_PARTY_LICENSES.md#4-present-in-the-juce-tree-but-not-built-into-anamorph)
are documented separately. The list describes the inspected build and system.

## 6. Children / special categories

Anamorph has no account or sign-in, transmits nothing and contacts no server, so no data of any
kind — including data relating to children — reaches the project through the software. What it
writes locally is listed in §2. No determination about the application of any data-protection
regime is made here; see the `[OWNER/LEGAL DECISION]` note in §7.

## 7. Scope and changes

This statement describes Anamorph **0.11.1** as built from this repository. If a future version ever
adds a network feature — licence activation, update checking or anything else — this document must
be revised in the same change, and the revision is a
[`DOCUMENTATION_LIFECYCLE_POLICY`](docs/policies/DOCUMENTATION_LIFECYCLE_POLICY.md) obligation, not
an optional one.

*`[OWNER/LEGAL DECISION]` - Before public distribution, RollyTech must
confirm the required disclosures and a working contact for privacy queries.
See [commercial status](docs/COMMERCIAL_STATUS.md) and
[RH-F1](docs/architecture/RELEASE_HARDENING_PLAN.md).*

---

**How to check.** Inspect the build settings above and the application
code under `src/`. A stripped release binary can return no symbols for
`nm -C`. Absence of a particular symbol in that output cannot establish
whether the application uses the network. When observing a running
instance, distinguish the host and any external browser from Anamorph.
