# Phase IV ARM64 readback-only workflow

This recipe verifies and reports the already collected Apple Silicon
experiment. It builds and runs no binaries from the retained artifact.

Copy the three committed workflow/helper paths from this directory into a
disposable source branch named phase4/native-arm64-readback. Add the artifact
identity as .github/phase4/arm64-artifact.json after reading the original
run's artifact catalog. Use the following fields from the completed original
run 50503933488, attempt 1, at cb7c24aca8acbaaed65b0245ec39930877eb88a6.

- id (integer)
- size_in_bytes (integer)
- digest (sha256: followed by 64 hex digits)

The workflow requires terminal provenance and exact catalog identity. The
pinned GitHub downloader enforces the catalog's outer digest. The parser
also verifies every extracted payload against the original SHA256SUMS,
then prints available failure witnesses, same-architecture dump matches,
compiler and binary identities, assertion counts and timings recalculated
from the original raw groups. It handles an original candidate failure with
valid partial or baseline evidence. The ordinary repository workflows are
unmodified.
