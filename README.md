# Apple symbol custody experiment only

This standalone history is a measurement tool. It has no product or release workflow and must never be merged. The only product checkout is 555518104f02cfb8a5a0090a048792ba24354c81, with the verified upstream and effective Darwin JUCE identities. The owner's 2027-01-01 UTC approval is limited to the nonshipping investigation described here. Separate human review is needed before a shipping build or symbol gate change.

## Procedure

The isolated push route checks an Apple Silicon runner, fail-closed measurement controls and a clean product input. The runner supplies its normal Xcode and Ninja. The original configuration uses the same Release CMake configuration, arm64 and x86_64, 10.13 deployment setting, LTO, floating-point and instruction options as the recorded main run. The historical build number is used only to control this independent reconstruction. No earlier build has been recovered by rebuilding.

1. Invoke the actual three CMake format targets in a deterministic sequence, VST3, AU and Standalone. Each universal link is unchanged. Inspect the retained objects before and after each format, read the actual N_OSO entries, compare the generated and executed driver line, and record the two dry-run ld argument routes. Observe immediate and end-of-sequence dsymutil output. The immediate check is after a complete universal link, never a claim of observing the exact instant inside a linker.
2. Relink only the same compiled inputs into scratch output, routing each format and architecture to its own retained object via the Apple driver. There is no CMake edit. Compare the six main code sections, independently of changes to signatures, debug maps or UUIDs. These relinks are never installed, signed for distribution or uploaded.
3. Bind the six dSYM slices by UUID and require nonempty debug data, an appropriate wrapper compilation unit and source lines for format entry points and product functions. A UUID match or aggregate count does not suffice.
4. Temporarily withhold the experimental VST3 arm64 object and substitute the wrong x86_64 format object on the disposable runner. Re-extract for the unchanged image. The adverse result must be detected. Restore both original objects and verify all six records.
5. The only diagnostic artifact is a bounded JSON lines receipt of the source, options, paths, timing, identities and results. No product, debug material, underlying object or private support evidence is distributed.

## Limits

Native facts are specific to the recorded runner. The serial schedule is diagnostic. Equal code sections alone do not establish identity of the packages, all sections, DSP behavior, session compatibility, or a real crash cause. This is not a normal validation run. No product, acceptance criteria, host privacy requirements or historical defect disposition is changed.
