# Installing Anamorph

This guide is for **users and testers** — how to install a build you were given.
Maintainers building the project: [`docs/procedures/BUILD.md`](../procedures/BUILD.md).

Use the files for your platform from the same build. Verify the download
against `SHA256SUMS.txt` before installing. Extract the ZIP into its own folder
because the archive has no wrapper directory.

The release page supplies `Anamorph-<version>-NOTICE.txt` and
`Anamorph-<version>-THIRD_PARTY_LICENSES.md` as separate downloads. Keep
both with the matching binaries. An authorized handoff outside the release
page must include both files. This guide grants no redistribution rights.

| You use… | Installer | Manual archive |
|---|---|---|
| Linux | `install.sh` inside the `.zip` | `Anamorph-<version>-Linux.zip` |
| Windows | `Anamorph-<version>-Windows-Installer.exe` | `Anamorph-<version>-Windows.zip` |
| macOS | `Anamorph-<version>-macOS.pkg` | `Anamorph-<version>-macOS.zip` |

Formats per platform: Linux and Windows ship VST3 + Standalone; macOS ships
VST3 + AU + Standalone. The plug-in is 64-bit only. macOS builds are universal
(Apple Silicon + Intel).

**Check compatibility before installation**

- **Windows, Linux and Intel Macs** require a Haswell-class Intel or
  Excavator-class AMD CPU or compatible successor with AVX2. Check the
  processor features even on a newer computer. Unsupported instructions
  can crash a plug-in scan.
- **Windows** VST3 and Standalone both require the x64
  [Microsoft Visual C++ v14 Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist).
  Neither installation route supplies it. If a loader reports a missing
  `MSVCP140.dll`, `VCRUNTIME140.dll` or `VCRUNTIME140_1.dll`, install or
  repair the latest supported x64 package from Microsoft, then reopen the
  host and rescan. Do not download individual DLLs.
- **macOS** deployment targets are 10.13 for Intel and 11.0 for native Apple
  Silicon. The host chooses the slice. A translated Intel host needs AVX2
  support under Rosetta.
- **Linux** VST3 and Standalone in 0.11.1 import GLIBC 2.38, GLIBCXX 3.4.31
  and CXXABI 1.3.9 symbols. Both link to `libasound.so.2`. The Standalone
  also references the `ALSA_1.2.10` version node. Use compatible distribution
  packages, such as those in Ubuntu 24.04. Stock Ubuntu 22.04 libraries are
  too old.
  If a host bundles its own C++ runtime, check that runtime too.

**On Windows and macOS both routes install system-wide** (for all users of the machine),
into the standard locations DAWs scan by default, so both need an administrator step.
**On Linux the installer asks you** — the default is a **per-user** install into `~/.vst3`,
which needs no root at all; a system-wide install is offered as the second choice.

> **Check the source before installing.** The 0.11.1 Windows binaries are
> unsigned and the macOS packages are unnotarized. System and host policy
> can affect installation, scanning and launch. If you cannot verify the
> source, the checksum differs or policy blocks installation, stop and
> contact your administrator or the person who supplied the build.

---

## Linux

### Installer installation (VST3 only)

Extract the corrected Linux ZIP and run `sh ./install.sh`. Choose **1** (the
default) for `~/.vst3/Anamorph.vst3`, with no root/password, or **2** for
`/usr/lib/vst3/Anamorph.vst3`; the script invokes sudo for system operations.
To answer up front:

```sh
sh ./install.sh --user
sh ./install.sh --system
```

Read the licence in the same terminal. The location flags only select
where to install. Answer **y** or **yes** to install or update. Press
Enter or answer **n** to cancel. To review the text without installing,
run `sh ./install.sh --license`. Removing the plug-in needs no agreement.
The R2 installation route covers only the Linux VST3 in an identified US
release. It does not authorize unattended installation or portable use.

Root selects system-wide mode; do not run `--user` through sudo. The installer
sets the installed module's executable permissions itself. No separate chmod/chown
or icon-directory permission repair is required. Linked/foreign plugin destinations
are preserved with a diagnostic.

### Portable Standalone

The ZIP retains `Anamorph`, which runs from the extracted directory. Scripts do
not copy it to a bin directory or install desktop launchers, icons or AppStream
metadata. Windows/macOS installation choices are unchanged.

### Uninstall, updates and old desktop resources

Use `sh ./uninstall.sh --user` or `sh ./uninstall.sh --system`. Modes are independent;
removing one leaves the other copy. Reinstall uses a staged VST3 replacement and
recovers a parked old bundle after interruption. Uninstall keeps parked copies
unless `--discard-parked` is explicit. Settings and presets remain.

For an earlier 0.10.0 install, use the corrected scripts in the original mode
to update or remove VST3. Legacy desktop launchers, icons, ownership receipts
and previously installed Standalone applications (including staging copies)
are left untouched. Remove any unwanted legacy files manually.

Restart or rescan VST3 plugins in your DAW. Both plugin directories above are
standard scan locations. If two copies appear, remove the unwanted mode's copy.
The portable app needs a working ALSA/JACK/PipeWire audio setup. Run the scripts
through `sh` if archive transport dropped their executable bits.

## Windows

### Installer installation

1. Verify `Anamorph-<version>-Windows-Installer.exe` using the instructions below.
2. Run the verified installer. Check any SmartScreen message against your
   organization's software policy.
3. Writing into `Program Files` requires administrator approval.
4. **Choose the components** — *Install VST3* and *Install Standalone* are both selected
   by default; deselect what you don't need (at least one must stay selected).
5. **Confirm the install locations** — one page sets both paths, VST3 on top:

   | What | Default location |
   |---|---|
   | VST3 plug-in | `C:\Program Files\Common Files\VST3` (the plug-in installs as `Anamorph.vst3` inside it) |
   | Standalone app | `C:\Program Files\Anamorph` (+ Start-menu entry) |

6. Rescan plug-ins in your DAW (REAPER: *Preferences → Plug-ins → VST → Re-scan*;
   Ableton: *Options → Preferences → Plug-Ins*; FL Studio: *Plugin Manager*;
   Cubase: *Studio → VST Plug-in Manager*).

**Uninstall:** *Settings → Apps → Installed apps → Anamorph → Uninstall* (or the
"Uninstall Anamorph" Start-menu entry).

### Manual installation (zip)

Extract the zip, then (administrator approval needed for both):

1. Copy the **whole `Anamorph.vst3` folder** into `C:\Program Files\Common Files\VST3\`.
2. Create `C:\Program Files\Anamorph\` and copy `Anamorph.exe` (Standalone) into it.

### Windows troubleshooting

- **Plug-in doesn't appear after a manual install** — make sure you copied the entire
  `Anamorph.vst3` *folder*, not a file from inside it, then rescan.
- **SmartScreen blocks the Standalone** - verify the archive and record the
  exact warning. Contact the supplier if Windows blocks the verified app.
- **32-bit host** — Anamorph is 64-bit only and won't show up in 32-bit DAWs.

---

## macOS

### Installer installation (.pkg)

1. Verify `Anamorph-<version>-macOS.pkg` before opening it.
2. If macOS blocks it, check the package name and the message in
   **System Settings > Privacy & Security**. Follow your system policy.
3. Follow the installer. The default is a **full installation**; click **Customize** on
   the *Installation Type* step to choose which components to install:

   | Component | Where |
   |---|---|
   | VST3 Plug-in | `/Library/Audio/Plug-Ins/VST3/Anamorph.vst3` |
   | AU Plug-in (Audio Unit) | `/Library/Audio/Plug-Ins/Components/Anamorph.component` |
   | Standalone Application | `/Applications/Anamorph.app` |

4. Rescan in the DAW. GarageBand uses the AU. Check AU validation separately
   with `auval -v aufx Anmr RTec`. A pass confirms that check. The DAW can
   still have its own scan cache, plug-in policy or format restrictions.

**Uninstall:** delete the installed items in the table above (Finder will ask for your
password for the two `/Library/...` items).

### Manual installation (zip)

Verify the archive and extract it into a new folder. Check `INSTALL.txt`
inside it and copy the complete bundles to the matching locations in the
table above. macOS can quarantine downloaded bundles. If system policy
prevents loading a verified bundle, ask your administrator or supplier
about the package installer.

### macOS troubleshooting

- **macOS reports an unidentified developer.** Record the exact warning and
  check the source and checksum before taking further action.
- **A plug-in is missing.** Confirm the bundle path, host format and CPU
  requirements. Check the host's scan report and rescan after correcting
  the issue. A missing plug-in alone does not establish a Gatekeeper block.

---

## Verify a specific package

Download `SHA256SUMS.txt` from the same trusted release as the package.
From that folder, use the exact filename shown on the release page.
The examples use 0.11.1. Substitute the version and asset you downloaded.
A checksum matches bytes against the list. It cannot authenticate the
publisher on its own.

**Linux**

```sh
file='Anamorph-0.11.1-Linux.zip'
awk -v name="$file" '$2 == name { print }' SHA256SUMS.txt | sha256sum -c -
```

**macOS**

```sh
file='Anamorph-0.11.1-macOS.pkg'
awk -v name="$file" '$2 == name { print }' SHA256SUMS.txt | shasum -a 256 -c -
```

Require `OK` for that exact filename and no errors. A different file
passing in the same folder says nothing about the package you plan to run.

**Windows**

```bat
CertUtil -hashfile "Anamorph-0.11.1-Windows-Installer.exe" SHA256
```

Compare all 64 hex digits with the line for that filename in `SHA256SUMS.txt`.
Stop if the entry is missing or the digest differs.

`RELEASE_MANIFEST.txt` on the release lists the exact version, git tag, commit and CI
build number the binaries were produced from — the same version and build number the
plug-in's About screen shows (click the ANAMORPH title in the plug-in).

---

## Next steps

Installed? The user manual's **[Quick start](USER_MANUAL.md#2-quick-start)** covers the first
launch, rescanning in your DAW and your first widened sound. If something isn't working, the
manual's **[FAQ & troubleshooting](USER_MANUAL.md#9-faq--troubleshooting)** is the fastest route;
after that, [`KNOWN_ISSUES.md`](../KNOWN_ISSUES.md) and the internal testing guide
[`SUPPORT.md`](../../SUPPORT.md).

---

*Anamorph is © 2027 RollyTech — www.rolly.tech. All rights reserved.*
