# Anamorph 0.11.0 owner validation checklist

## Current owner attestation - 2026-12-14 UTC

The owner explicitly confirms **PASS** for all applicable 0.11.0
compatibility and Level-5 audio/visual acceptance, and for the applicable human
Architecture Review including PRs #265, #261 and #268. This is the owner's
human attestation of the release scope. No individual host, device, format,
measurement, observation, execution date or human-tested binary hash was
supplied; none is inferred. It does not turn the historical prospective rows
below into individually documented executions or fabricate a GitHub review.

The [release-readiness record](RELEASE_READINESS_0.11.0.md) records verification
of the versioned source, its automated gates and the tag-triggered Draft assets.
The owner authorizes the version PR, guarded merge, tag and unpublished Draft
only after the required
gates; public publication and commercial/legal decisions remain separate.

On 2026-12-14 UTC the owner also deferred further active RISK-022 investigation
and accepted its unresolved residual risk for continued 0.11.0 preparation,
conditional on all mandatory gates passing. This does not accept the failed
PR-head job, establish a causal repair or waive a test. RISK-021 remains open
and separate. A new mandatory failure stops release progression.

## Historical prospective checklist - earlier 2026-12-14 UTC

The following unexecuted handoff is preserved as the earlier planning record.
Its OPEN labels describe that checkpoint, before the owner attestation above.

Status: **NOT EXECUTED**. This is a handoff for the final 0.11.0 candidate,
not an attestation. As of 2026-12-14 UTC, integrated main is
`4c585246ba0812ba76e3c0d9692d40d7ab9733db` (tree
`42d64a3bbd494dc2644deced42b33405c535d397`), still version 0.10.1. Its
Build & Validate and CodeQL runs are not yet complete. A versioned release
candidate and its exact loaded binaries do not yet exist; no historical
binary below is designated as that candidate.

Before each case record: source commit and tree; JUCE pin and effective
platform overlay/inventory; artifact and loaded binary SHA-256; plugin format
and build configuration; host and version; OS and CPU/architecture; audio
device and driver; sample rate, oversampling, buffer size and instance count;
UTC execution time; procedure, observations and result. Use owned sessions,
presets and test storage. Record unsupported or unavailable environments as
such. Do not send extreme numerical fault stimuli to physical audio hardware.

| Area and applicable platform / format | Procedure and expected result | Requirement and current acceptance |
| --- | --- | --- |
| Physical Save: Linux x86_64 VST3 in a named X11 DAW | Open Save Preset with main Return and keypad Enter in both orders; hold, overlap, repeat and release each. Include queued text, shared/remapped aliases, focus loss and a later fresh press. Held, stale or unproved events must not save; the fresh press saves once with the complete preceding text. Check the named preset's bytes and metadata before and after. | ADR-0083; actual named-host physical input **OPEN**. Private Xvfb is separate. |
| Physical Save: Windows x86_64 VST3 in a named DAW | Exercise both physical Return keys, held repeat, both overlap orders, queued text, focus transfer, host transport and a later fresh press. Confirm one Save only after the required releases; a rejected event leaves the existing file and metadata unchanged. Include same-window multiple editors where supported. | ADR-0083 Windows custody; physical and named-host acceptance **OPEN**. Controlled native injection is separate. |
| Physical Save: macOS arm64 and x86_64, AU and VST3 in named hosts | For both physical keys and overlap orders, hold one while releasing the other, repeat, then release both and press fresh. Exercise IME/fallback, key-equivalent redispatch and same-window multiple editors where supported. Rejected input must not save; the fresh confirmation saves the full queued name exactly once. | ADR-0083 Darwin and ADR-0084; physical and named-host acceptance **OPEN**. Controlled AppKit replay is separate. |
| Focus, lifetime and accessibility: all supported platforms and applicable AU/VST3 formats | Navigate the editor and Save field with keyboard and available assistive technology; test focus loss/re-entry, multiple instances/editors, scaling, close/reopen, mouse Save and Escape. Focus and controls remain usable, the correct editor owns the operation, and no stale callback or unintended file/metadata change occurs. | Release compatibility checklist and Level 5; final-candidate acceptance **OPEN**. Record screen reader and host limitations. |
| Session and parameter compatibility: Linux/Windows x86_64 VST3; macOS arm64/x86_64 AU and VST3 | In each applicable named host, load prior-version sessions and presets with explicit settings, automation, A/B state and Undo/Redo. Check plugin identity, parameter IDs/ranges, default and missing-Depth behavior, recalled values, and saving/reopening. Existing explicit values and automation remain addressable; ADR-0081's 10% fallback applies only where specified. | Compatibility policy, ADR-0080/0081/0084; final-candidate host acceptance **OPEN**. Prior approvals retain their stated scopes. |
| H4, Mix and Match: all applicable platform/host formats | With ordinary finite test signals, sustain full Wet then transition Mix down and back; test low-frequency reconstruction and normal bypass/Enable transitions. Exercise Mix zero, Measure, Apply Gain, A/B, preset restore and Undo/Redo after adoption. Audio is continuous within the established contract and Apply affects only the eligible selected sound. Exceptional fault injection remains offline. | ADR-0074/0075 and the compatibility checklist; actual host behavior **OPEN**. |
| Dimensional and Chorus: all applicable platform/host formats | Exercise the four Dimensional modes, long tones, modulation transitions and algorithm changes; audition the final candidate's applicable musical and visual behavior. Confirm ordinary automation and settings work. | ADR-0080/0082 and Level 5; final-candidate acceptance **OPEN**. The owner's LRV2-G50 audio attestation remains accepted within its original scope; no new blind A/B is requested. |
| PDC: all applicable platform/host formats | In a named DAW, compare aligned reference and processed paths through oversampling Off/2x/4x/8x, Bypass and algorithm transitions as supported. Check reported latency and actual alignment after each transition and restore. | Latency model, compatibility checklist and ADR-0074/0084; native PDC **OPEN**. |
| Callback performance: each available platform/format | At 192 kHz and 8x, use 64- and 128-frame buffers with one, two, four and eight instances where supported. Record host deadline/xrun or callback measurements, processor load and unavailable combinations; check ordinary interactive transitions. | Realtime policy, ADR-0074 and release checklist; named-host final-candidate performance **OPEN**. Offline instruction counts are not a host deadline result. |
| Installation and release materials: Linux x86_64, Windows x86_64, macOS arm64/x86_64 | On owned systems verify applicable installation, discovery, upgrade, removal, plugin format/identity and the exact selected artifacts. Review distribution notices, Microsoft runtime availability, JUCE licensing tier, the product's own licence/EULA and VST3 trademark/terms with the owner or counsel. | Release policy and packaging procedure; legal/distribution and final-candidate acceptance **OPEN**. No release is authorized here. |

The owner previously accepted the measured ADR-0070 cost for its documented
physical Intel Mac and workloads and attested the then-applicable 0.10.1 manual
scope. Those approvals are not erased, expanded to other machines, or repeated
without a material scope change. The owner also attested LRV2-G50 audio quality
and waived further blind A/B for that decision. The 9.0.7 and final-candidate
checks above are separate where their behavior, build or host scope changed.

After the final versioned candidate passes its unchanged normal CI and the
applicable manual checks above, record the owner's explicit Level-5 and
compatibility disposition. A test receipt is not permission to merge, tag,
create a draft release or publish; each remains subject to separate authority.
