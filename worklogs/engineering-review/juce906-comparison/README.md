# JUCE 9.0.6 comparison evidence

The 2026-12-06 UTC comparison used GCC 14.2.0 Release and the first-party
source in `77a2abe0f475bba3924bb1096acbd2f8b217fdf6`. The 9.0.6 build
reused the audit checkout at `e1607daff23bdd2bb9840cd1c63a4dd5655d9d15`.
The first-party `src`, `tests`, `cmake`, and `CMakeLists.txt` paths
have identical contents across those revisions. Both builds used
`ANAMORPH_JUCE_PATH`. In that mode `ANAMORPH_JUCE_TAG` records the requested
comparison pin as a cache value. The [retained checkout readback](local-checkout-readback.json)
independently verifies these Git identities at the two paths recorded in
the generated commands.

| Local checkout | HEAD at readback | Git tree |
|---|---|---|
| 9.0.5 comparison | `d60b7a78030661574a615b586d9325ba7a7fa7dd` | `f701683c0a1a6735b65d4456c7700f22a522fc5c` |
| 9.0.6 audit | `654bdbc7a9db0dae90849b44abe91f339e9f0768` | `a8e4208cf3251f80be627198c58e9ea9e2656da2` |

Both retained checkouts had clean Git status. Their recorded checkout
entries precede the retained binaries. The readback records the actual
commands and dates, executable hashes and fresh replays of both original
binaries. All four replay outputs match their corresponding original tables
byte for byte. This is retrospective checkout and artifact verification.
The original configure recorded the local path.

| Comparison | 9.0.5 output | 9.0.6 output |
|---|---|---|
| 32 engaged cases | [Original table](juce905-steady.txt) | [Original table](juce906-steady.txt) |
| Five transitions and latency traces | [Original table](juce905-transitions.txt) | [Original table](juce906-transitions.txt) |

Each row of tables matches byte for byte. The [generated compiler and
linker commands](recovered-build-commands.json) were recovered from the
two retained build directories. They include the corresponding cache
values, source paths and replay arguments. The [retained 9.0.5
configure](juce-old-configure.log) and [build output](juce-old-build.log)
are from the original workspace.

- The [29 cache-fixture result](juce-cache-retry.log) and the [Linux State
  output](baseline-77a2-state-replay.log.gz) came from the original archive.
  The latter records 16,845 checks. The [upstream module diff summary](juce-module-diff.log)
  records the metadata-only changes in the three DSP dependency modules.
- The [Linux VST3 fingerprint](juce-vst3-artifact.sha256) and [original
  object inventory](juce906-object-inventory.txt.gz) came from the
  original archive. The [scoped codec symbol output](juce-vst3-codec-symbols.txt)
  came from the retained workspace. These describe the recorded Linux
  build and do not cover AU or Windows binaries.
- The [SPDX readback](source-inventory-readback.json) compares both pinned
  upstream objects. It is a new source-only check of 63 package names and
  the version changes. It does not replace a compiled-component inventory.

The original archive SHA-256 was
`2f20d03cbbdd68af0dc4144339350259874df2ea3d33c8970857f5947df9c24f`.
The compressed State and object evidence preserves the original
decompressed SHA-256 values
`438b8df8ec97c3e5fdd806b1c1aeccf9f336d13d75775fcd8348bb2838d0421f`
and `13c83ee6788809fea8c58ef2d0ad0d32725388abfe35b606545f7209a943ab5c`.
The [manifest](SHA256SUMS) checks the retained files. Qualified review,
native host and platform compatibility, PDC, and Level 5 remain open.
