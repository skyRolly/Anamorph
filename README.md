# Apple LTO path qualification

Disposable Apple Silicon comparison against 555518104f02. The sole change in
the clean product checkout is candidate.patch. No release, installer,
test substitution, customer artifact or symbol archive is produced.
The job keeps a machine-readable measurement receipt. The product PR has
its own mandatory CI.

Check concurrent Release links and an AU-only incremental relink. Compare
code sections on identical inputs and two deterministic arm64 DSP dumps
against separate shared-path relinks. Verify post-strip source lookups
from the gate under review. Omit or swap a retained object only in the
disposable tree. Also check tiny links from other generator working
directories, including commas and spaces. Earlier experiments retain
their own commands and revisions in history.
