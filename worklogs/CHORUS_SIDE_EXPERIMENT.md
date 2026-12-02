# SIDE4-200 — nonshipping experimental Chorus

This branch implements the owner's [bounded research authorization](CHORUS_RESEARCH_AUTHORIZATION.md)
and [single-state design](chorus-phase-iv/EXPERIMENT_DESIGN.md). Conventional
Chorus uses 4 ms / ±(0.3 + 1.7·Depth) ms 90° delay trajectories,
but reads each trajectory from input Mid, high-pass filters their difference
at 200 Hz with one state, and applies the same smoothed effect with opposite
signs to L and R. The filter remains warm at Amount zero while output is
bit-identical in the existing parked/tiny-wet case. Dimensional processing,
other algorithms, the LFO and interpolation remain outside the change.

This deliberately changes Amount sound and saved-session playback. Its wet
effect cancels under ideal mono and can cancel existing stereo Side; it is a
research control, not a production fix or a claim of superior Chorus. The
former dry/wet-centre regression remains unchanged in the REF8 parent; this
branch's replacement tests the new delay/filter oracle across rates, phases
and depths, Mid residual, non-vacuity, zero-Amount warming/re-entry,
non-finite recovery and Side-dominant input. The oracle keeps the original
0.00005 summed absolute impulse-error tolerance (combined L/R) and the original one-sample delay
headroom; negative controls must prove the new checks are live.

Full DSP/state, allocation, sanitizer, pluginval, platform, latency and owner
audition gates remain pending until recorded. ADR-0077 remains Proposed;
research ADR-0078 is not production compatibility or Level 5 acceptance.

## Candidate-aware test fixtures

The original full suites retained and reported a Level Match stimulus that did
not meet its stale-result premise, a depth reference that stalled short of its
target, and state assertions that expected the old crossfade. The new Level
Match witness uses a measured near-mono 450 Hz signal at Amount 100%,
preserving the same asserted stale/settled thresholds and the Depth 50% to 0%
edit. The wet-snap reference snaps Depth before independently settling wet on
silence. State test 126 compares the actual 4-block reset and fresh-prepare
step responses with an independent 200 Hz Side-filter and fractional-delay
oracle, including a nonzero-effect assertion, at the original `1e-6` tolerance.
The Dimensional checks and full reset-vs-fresh comparisons remain in place. A
missing-snap negative control is rejected. Original failed runs remain in the
separate [execution record](https://github.com/skyRolly/Anamorph/blob/experiment/chorus-owner-evidence/worklogs/CHORUS_OWNER_EXPERIMENTS.md).
No production DSP behavior or test tolerance changed in this fixture repair.
Platform, full sanitizer and real-time gates remain independently required.
