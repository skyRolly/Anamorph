# SIDE8-200 — nonshipping experimental Chorus

This branch implements the owner's [bounded research authorization](CHORUS_RESEARCH_AUTHORIZATION.md)
and [single-state design](chorus-phase-iv/EXPERIMENT_DESIGN.md). Conventional
Chorus uses the unchanged 8 ms / ±(1 + 5·Depth) ms 90° delay trajectories,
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
