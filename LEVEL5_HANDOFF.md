# Exact-binary native acceptance worksheet

The owner-attested 0.11.0 compatibility, Level-5 audio/visual and human
Architecture Review passes retain their recorded scope. Individual hosts and
tested binary hashes were unrecorded. Phase V seeks separately bound evidence
for the integrated production reference and any future, separately approved
activation candidate. Automated scopes are tracked in HD37_READINESS.md.
[Release scope](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/docs/procedures/RELEASE_COMPATIBILITY_CHECKLIST.md#L3-L13) [Level-5 scope](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/docs/procedures/LEVEL5_AUDITION.md#L299-L315)

## Run receipt

Fill one record per exact binary and host. Record UTC and operator, outcome
and preserved failure evidence. Record source commit and tree, CMake profile,
compiler, JUCE pin and platform-overlay identity, artifact digest, format and
architecture, installer or loose-file provenance, module path and actual loaded
module SHA-256, host name/version and project hash, mode and transport state,
sample rate, negotiated buffer, device/driver, CPU and virtualization status,
channel layout, selected oversampling, active band count and instance count,
editor/focus/accessibility state, automated and listening results. State which
scenarios were unsupported or unexecuted. Hash the audio and reports where
persisted. Use test-owned sessions and storage, and an approved profile.
Linux writable tests require the successful same-account isolation preflight.
An activation candidate requires the separate wrapper study gate.

## Latency and timing measurement

1. Confirm reported latency Off=0, 2x=4, 4x=6, 8x=6 samples for the pinned
   integer-latency JUCE oversamplers. At fixed selected factor, verify no report
   change with Drive, Algorithm, Multiband, Solo, Mix, bypass or transport.
   At a factor change or asynchronous restore, record actual host-latency
   notification and settled value, with the documented timer interval and
   host activation path. Include a positive 0-to-4/6 report change and 4x to 8x
   equal-report control. Drive and Algorithm automation are distinct from the
   internal oversampling setting.
2. Use aligned bounded stereo impulses or markers in a disposable parallel
   track fixture. First measure the actual wrapper delay in an uncompensated
   render or capture. Witness the exact delayed raw path with the plugin's
   own bypass or selected factor with its wrap skipped. Use the existing 300 Hz
   phase-delay comparison for the engaged IIR path. Read the plugin-reported
   and the host-observed cumulative delay as separate fields. Confirm the
   compensated output alignment with a dry reference when the host enables
   compensation. Verify fixture liveness using a test-owned known delay or
   an intentionally uncompensated rendering arm. Record exact frame indices
   or measured phase delay and all captures. Record host bypass semantics and
   distinguish the plugin's raw bypass from host effect exclusion.
3. Repeat relevant cells with Multiband off and on, 3 and 4 bands, Mix=0 and
   partial Mix, filter re-prepare, factory/user preset and session restore,
   safe automation transitions and start/stop/seek. Record trigger and steady
   windows separately. End-to-end live alignment requires paced device
   playback and actual audio copies per capture. Mark offline render,
   engine-only, wrapper-only and actual live host results separately.
4. Measure actual paced callback intervals, P95/P99/max, deadline exceedances,
   dropouts, host CPU and run variability using host/device telemetry and
   matched baseline/candidate trials where authorized. Include 48 kHz/128 and
   supported 192 kHz/64 and 128, 8x oversampling, three/four bands, fixed and
   moving cutoffs, editor hidden and shown, 1/2/4/8 supported instances.
   Compare each case to its negotiated period and governing native deadline
   requirement. Record period crossings, audio dropout observations and source
   conditions without replacing any failed trials.

[Latency model and validated scope](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/docs/architecture/LATENCY_MODEL.md#L17-L74) [Notification ownership and bounds](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/docs/architecture/LATENCY_MODEL.md#L77-L175)

## Production reference executed in Phase V

At the exact integrated Linux Release VST3 module SHA-256
`9a41dd40adb6dbec8a389c7562700e5e5b9f00921d743c7f033059cda84c2dd8`,
REAPER 7.86 rendered at 48 kHz with steady Mix=0. The REAPER executable
SHA-256 was `5a3e7719e21f1f29c18aabae13ea683108e1ffdfbbbbbe70f39590b340d44482`.
A copied genuine VST3 state chunk cycled factors 1x -> 2x -> 8x -> 4x in
both the host's default and ignore-PDC modes. State readbacks preserved
each requested factor before and after rendering. Unrounded host-indicated
latency and uncompensated frame differences agreed after render prepare.
Source, input, per-render and readback digests are retained in the host
observation receipt.

| Factor | Finished render host report | Default PDC relative frame offset | Ignore PDC relative frame offset |
| --- | ---: | ---: | ---: |
| 1x | 0 | 0 | 0 |
| 2x | 4 | 0 | 4 |
| 4x | 6 | 0 | 6 |
| 8x | 6 | 0 | 6 |

The three reference pulses at frames 12000, 24000 and 36000 align in every
compensated render. Ignore-PDC shifts every right-channel pulse by the
raw offset. The earlier live premise observed a stopped, unavailable
device and no prepared nonzero latency. This positive control establishes
offline host compensation for the stated production fixture. Live audio
device timing, moving controls, broader Mix/bypass/restore/session tests,
hardware PDC, other supported hosts and the candidate wrapper remain
outstanding. [Production artifact](https://github.com/skyRolly/Anamorph/actions/runs/50517253295/artifacts/17322136921)

The same production plugin and identified REAPER executable completed the
controlled KI-009 synthetic input trial with Dummy Audio 44.1 kHz/512.
Focus and caret recovery, typed Space, physical-key symbols delivered by
X11 synthetic input, exactly-once file promotions for both Enter keys and
Escape with unchanged files were observed. A screenshot-count check failed
after capture. The retained trace was independently rechecked. The visual
payloads were not retained. Physical-keyboard and visual acceptance
remain outstanding.

## Listening, compatibility, GUI and input

| Scenario | Required observation on the recorded binary |
| --- | --- |
| Musical continuity | Play representative bass-rich, transient and stereo material. Hear settled, gliding and overlapping transitions, Mix=0/partial/full, Drive threshold, band count handoff, solo return and bypass. Record peaks, clicks, dips, modulation/phase continuity and relevant mono compatibility. Keep the actual audio evidence with the operator verdict. |
| Presets and A/B | Load factory and user presets, save a new user preset in disposable storage, recall A/B, apply Undo/Redo and restore an older saved state. Verify exact names, intended values, one save, prior format readability and continuity. Repeat A -> B -> C -> B to demonstrate readoption and unchanged prior state. |
| Session/automation compatibility | Save and reopen copied sessions from the recorded earlier release. Compare identity, session and preset fields and audio under the approved compatibility contract. Run automation playback over add/remove band, split/width, Mix, Drive and Bypass, including touch/Undo and re-prepare. Exercise malformed cases only in existing test-owned offline fixtures with Valid -> Invalid -> Valid -> Invalid and retain the stage evidence. |
| GUI and device | Open and close editors while playing, move focus, drag/scroll, resize, use menus and accessible controls, and check transport/meters. Test native displays and supported device choices in the applicable format. Verify loaded plugin against the run receipt, including differing native slices. |
| Physical Save input / KI-009 | On supported Linux X11 REAPER and the applicable reported device, open Save Preset with transport stopped and running. Try physical Space, click-to-refocus and prior text selection/caret placement, Return, keypad Enter and Escape. Verify exactly one preset promotion and untouched files on cancel. Record focus ownership, transport and physical vs synthetic input origin. |
| Native AppKit replay scope | On the applicable macOS Intel and ARM64 format/host, independently verify native Save text reaches the intended window and completes before key confirmation, with focus changes and both Enter keys. A delayed completion belongs in the RISK-022 trace. Keep real-host results separate from mandatory AppKit replay and KI-009. |
| Host coverage | Use named supported hosts and appropriate formats. VST3 on Linux, Windows and macOS, plus a real AU host on macOS, remain separate cases. Include native Intel and Apple Silicon where applicable. Standalone audio-device behavior is a separate case. Record versions and actual settings instead of inferring support from pluginval. |

Mark audio/visual Level-5 PASS only from the recorded human audition verdict.
Lineage from shipping 0.11.0, a green CI result or an unattended replay supplies
a different scope. Preserve owner approvals already recorded for the named
historical build. [Audition cases](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/docs/procedures/LEVEL5_AUDITION.md#L180-L242) [Compatibility checklist](https://github.com/skyRolly/Anamorph/blob/fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4/docs/procedures/RELEASE_COMPATIBILITY_CHECKLIST.md#L367-L413)

The production-only REAPER fixture also saved and reopened its private
.rpp through A to B to C to B. B restored 2x oversampling, Mix .25,
four samples in the host report, an identical serialized VST3 chunk,
and identical aligned rendered audio. This exercises one owned
session and the exact integrated Linux VST3. Legacy sessions, DAW
automation, live audio and candidate-wrapper checks retain their
separate requirements. [Host report](HOST_QUALIFICATION.md)
