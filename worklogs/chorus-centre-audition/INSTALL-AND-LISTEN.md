# Anamorph Chorus experimental audition

The 9 ms and 8 ms builds use the same Anamorph identity as one another and as
the 14 ms reference. Each DAW project should be a disposable copy. Final
selection, release compatibility, Architecture Review and Level 5 are pending.

## Listen to the WAVs

1. Use the labeled archive for the actual 14, 9 and 8 ms hosted VST3 renders.
   The original-level folder keeps the same source, controls and gain. The
   level-matched folder uses a whole-clip K-weighted gain to match the 14 ms
   reference. The manifest records the gain for every file. There is a 14 ms
   reference for each setting.
2. Use the separate blind archive for a randomized, level-matched 9/8 ms pair
   per trial. Keep the key closed until you have recorded your impressions.
   The letter assignment can change between trials. The trial guide shows
   the source and settings.
3. Compare on headphones and speakers at a fixed monitor level. Include a
   mono fold-down pass for transient clarity and coloration. Record whether
   each clip sounds like one musical object, and score doubling, motion,
   transient clarity, stereo width, tonal balance and flanger-like coloration.
   The five primary sources run at Amount 50%, Depth 50%, Rate 0.5 Hz. The
   additional trials cover Amount 25/75% on percussion and full Depth on keys
   and pad. All sources were synthesized for the investigation.

The WAVs are 48 kHz, 24-bit stereo. The captures use the actual Linux VST3
builds through Pedalboard. Audio Unit and VST3 owner listening on macOS is
separate from these captures and the native CI runs.

## Install or swap one candidate

1. Start with a disposable duplicate of the DAW project. Save the current
   production Anamorph bundles in a backup folder outside plugin scan paths.
2. Choose one format and one candidate at a time. Close the DAW and any plugin
   scanner before copying bundles. Move any existing Anamorph copies for that
   format out of all scanned folders. Duplicate identities can leave a host
   loading a different bundle from the one you expect.
3. Verify the archive checksum in the [manifest](SHA256SUMS.txt). On macOS use
   `shasum -a 256 <archive>`. On Linux use `sha256sum <archive>`. Open the
   archive with its commit and candidate label intact. Keep the original
   bundle filename and identifier. The macOS CI archive is ad-hoc signed.
   Follow the supplied macOS INSTALL.txt for the selected, verified bundle.
4. Copy the macOS `Anamorph.component` to
   `~/Library/Audio/Plug-Ins/Components/` for AU, or `Anamorph.vst3` to
   `~/Library/Audio/Plug-Ins/VST3/` for VST3. Also check the matching
   system-wide `/Library/Audio/Plug-Ins/` locations for duplicate copies.
   On Linux, install the VST3 bundle in `~/.vst3/`. On Windows the usual
   VST3 location is `%CommonProgramFiles%\VST3`.
5. Relaunch the DAW, rescan the selected format if necessary, then open the
   disposable project. Keep the format, source, session settings and monitoring
   level consistent. For the next candidate close the DAW, remove the current
   candidate from the scan location, and repeat the checksum and copy steps.
6. After auditioning, close the DAW and restore the original bundle from
   backup. Compare and write down the candidate label, commit, host, format,
   OS, sample rate, block size and both primary and high-Depth impressions.

The archives are experimental. The supplied checksum and commit identify
the build independently of the in-plugin About text. Use the bundle archive
for a sequential swap and keep the original installation backed up.
