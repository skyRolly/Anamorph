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
