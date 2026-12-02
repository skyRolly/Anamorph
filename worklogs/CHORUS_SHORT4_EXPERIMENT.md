# SHORT4 — nonshipping experimental Chorus

This branch implements the owner's [bounded research authorization](CHORUS_RESEARCH_AUTHORIZATION.md).
It changes only conventional Chorus to a 4 ms centre and ±(0.3 + 1.7·Depth) ms
excursion. The existing linear Amount law, 90° LFO, interpolation, delay-line
state and zero-Amount fast path remain as in 8 ms reference
`4f1b15cd683561e8a76e58191abe8a46c080441e`. The centre/trajectory regression
is adapted to the new expected values, including the fractional impulse split;
its precision and delay-bound tolerances are unchanged.

This deliberately changes saved-session sound and Depth meaning. It is an
owner-authorized nonshipping experiment, not a production compatibility
exception, released fix, musical acceptance or Level 5. Engineering tests,
native artifacts, pre-install gates and audition remain pending until recorded.

## Candidate-aware test fixtures

The prior full-suite run failed two DSP and three state assertions because
its reference Depth glide stalls short of target, its 175 Hz Level Match
stimulus did not settle, and its 256-frame state witness extended past the
shorter tap. The failures and raw logs are retained in the separate
[execution record](https://github.com/skyRolly/Anamorph/blob/experiment/chorus-owner-evidence/worklogs/CHORUS_OWNER_EXPERIMENTS.md).
The wet-snap reference now snaps Depth exactly before independently settling
wet on silence; the Level Match witness uses a measured 125 Hz near-mono
stimulus while retaining the same stale and settling thresholds. The state
witness checks both channels for the first 64 arrival-free frames; the unchanged
full reset-versus-fresh comparison continues over 47,616 samples. A deliberate
missing-snap control is rejected. No production DSP or test tolerance changed.
The updated local DSP and state suites passed 5,831 and 16,556 checks; platform,
full sanitizer and real-time gates remain independently required for this head.
