# Owner authorization — controlled Chorus experiments

**Status:** The owner has reviewed and approved the narrowly scoped,
nonshipping research decision in [ADR-0078](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0078-nonshipping-dsp-experiment-governance.md).
This is not an independent second-human review, production compatibility or
release approval. The approval is effective in this isolated research worktree;
no merge into main is authorized. ADR-0077 remains Proposed.

The owner's explicit decision accepts the research-only Compatibility,
Architecture Review Gate and AI Agent policy amendments and an ADR-0003/DSP
Policy deviation only for the specified Side candidates. The owner reviewed
the Phase IV evidence and changed the design from two filter states to **one**
generated-Side high-pass state feeding the same effect sample to both channels.
This detailed owner review is the human Architecture Review for this bounded
scope; it does not imply an additional independent review by anyone else.

## Exact scope

The [updated design](chorus-phase-iv/EXPERIMENT_DESIGN.md) specifies REF8,
SHORT4, SIDE8-200 and SIDE4-200 derived from 8 ms commit
`4f1b15cd683561e8a76e58191abe8a46c080441e`. No dynamic-centre, 180° phase,
alternative interpolation, oscillator fix, new parameter, serialization,
latency, unrelated module or production graph change is included. No auto-merge,
production merge, release, tag or public artifact was authorized in the initial
decision. **Superseded for these four experiments:** the owner's 2026-12-03
amendment permits public nonshipping source, Draft PRs and explicitly labeled
GitHub Actions artifacts in the existing Anamorph repository. This changes no
pre-install safety or production condition. See ADR-0078's appended amendment.

The owner accepts **for research** that SHORT4 relocates bass cancellation and
reduces modulation; Side may cancel existing stereo Side and vanishes under
ideal mono summation. Those musical limitations are not engineering-safety
waivers or production acceptance. Preserve the negative control in
[mechanism-controls.json](chorus-phase-iv/mechanism-controls.json).

## Evidence provenance

The original Phase II, III and IV evidence and their manifests remain in the
separate `investigation/chorus-phase-ii` worktree. The Phase IV manifest passed
46 entries before this owner decision. Original SHA-256 fingerprints:

| Historical record | SHA-256 |
|---|---|
| `CHORUS_PHASE_IV_INVESTIGATION.md` | `26833dd0f90e53d9a647ced47eec9f75451df1cf821228f41f35141bb0f2cf51` |
| Prior two-state `EXPERIMENT_DESIGN.md` | `a33dd168a9d302e23476b7567fc155fd47ab90d20f155dd40f908b236a994e48` |
| `PROPOSED_POLICY_TEXT.md` | `8e3dd4199c0c2a8f343650b7826a9c0f33c59430a72bd2e15cde35e2de791430` |
| `mechanism-controls.json` | `27617a02425126669621f9cac559c4f09da609d13ecbace37a69e61b284db674` |

The unmodified historical two-state design is retained as
`chorus-phase-iv/EXPERIMENT_DESIGN_PHASE_IV_HISTORY.txt`; the full source
manifest is retained as `PHASE_IV_SOURCE_SHA256SUMS.snapshot.txt` for
provenance, not as a complete local-file manifest. The owner's
[decoded listening](chorus-phase-iv/owner-listening-decoded.csv) and
[diagnostic WAV windows](chorus-phase-iv/diagnostic-note-windows.csv) are
copied with LF line endings without converting ambiguous preferences to wins;
the original files and hashes remain in the Phase IV worktree. At the prescribed
100 Hz diagnostic window, the host-plus-external-filter reference was
−11.03 dB stereo relative to the unfiltered 8 ms full-wet recording; it is
not a measurement of a new Side plugin.

## Preconditions for installation

For each new plugin independently, run the owner-specified native build,
relevant DSP and state regressions, allocation/real-time, finite/denormal,
delay-bounds and positive-source-time, simultaneous automation, reset/snap,
algorithm/OS transitions, Amount-zero, Mix-zero, transparent-default, latency,
unaffected Haas/Velvet/four Dimensional modes, applicable sanitizer/pluginval
and AU/VST3 platform checks. A failed or unavailable mandatory check prevents
owner installation. Record exact commands, results and limitations. Existing
8/9 ms CI does not validate the new candidates.

Archives must retain identical internal plugin identity, have distinct
external names, hashes and source/build provenance, use disposable sessions,
be installed one at a time with isolated scanning, and restore the verified
original plugin before ordinary use. The requested macOS artifacts and actual
plugin renders are deliverables, not evidence already obtained. Level 5 and
every production compatibility/release condition remain pending.

## Subsequent artifact status

The authorization above was written before the builds existed. Exact candidate
CI, artifact hashes, owner-installation safeguards, retained failures and the
pending production decisions are recorded in
[the execution record](CHORUS_OWNER_EXPERIMENTS.md). This later evidence does
not alter the scope of the owner decision or grant production acceptance.
