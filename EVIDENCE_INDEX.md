# Phase IV evidence index

The compact Phase IV archive has an internal SHA256SUMS and an external
SHA-256. It carries the source and timing summaries, independent review,
controlled replay receipt, normal CI jobs, comparison harness and
focused patches listed in its manifest. The large timing payloads and
executables have their own identities below. They are separate files.

| Evidence | Identity and access |
| --- | --- |
| x86 performance and raw sample receipts | Anamorph-Phase-IV-x86-receipts.zip, 2,778,748 bytes, 284 verified payloads, SHA-256 4ebe5547c51f9b194850a4e2d751d8a0ae68c6a6fbee6a64118aa275bf9a1d45. Task copy under /run/codex-docker/user/phase4-x86/. |
| Timed x86 ELF bytes and matched group JSON | /dev/shm/anamorph-phase4/x86-native-timing/. The two compressed executable streams reproduce the executed hashes; see NATIVE_X86.md and binary-retention.json. |
| x86 combined head registered HD-15 | Anamorph-Phase-IV-ARM-stack-HD15.zip, 126,699 bytes, 29 verified payloads, SHA-256 d4f2af8fb21d675b778eb334d66fe3234a2a096b2bb50fdfc42a6f749c7493b5. Task copy under /run/codex-docker/user/phase4-x86/arm-stack-hd15/. |
| Original Apple Silicon tournament | Artifact 17316649191 of run 50503933488, attempt 1. Exact archived ZIP SHA-256 21c28049770c8f932b1cd85775f87f84a26168ff9098834efc97531c7072ffbb, 3,244,326 bytes. All 765 payload hashes checked. Readback wrote no new benchmark data. |
| Diagnostic x86 platform comparisons and RTSan | Run 50506094032. Individual SHA-256 and hosted identities in evidence/x86-hosted/. The stored archives and inner manifests were verified independently. |
| Exact ARM finalist | Run 50507264926 compares 9c58f251 to b44cc32f. Use its own platform/job receipts. |
| Exact KI-009 run | Test owned state and raw captures under /run/codex-docker/user/anamorph-phase4/native-host. See the separately verified 58-entry SHA256SUMS, executable hash, scopes and initial ENOSPC. |
| Full Phase IV directive | 45,536 bytes SHA-256 d45019455b29c3ea7468b91aba21f0ca3bc2e46254039b15c1e4a4e4ac74bf76. |
| Exact commits and source | Read PR 289/290 and their test-only branch commits. Every selected release and dependency comparison uses exact SHA identities. |

This task ran with a full workspace volume. Private tmpfs builds and
compact task-local receipts preserved the existing worktrees and files.
Large local receipts under /run or /dev/shm are task-lifetime files.
Hosted artifact expiry remains in effect; final reports and checksums
are also retained on the dedicated engineering record branch.

RISK-022 is tracked in RISK022_RECURRENCE.md with the actual failed
normal process receipt. The original Actions artifact 17317174390 is
retained by GitHub through 2027-03-19T15:29:07Z. The other hosted
diagnostic ZIPs have separate retention periods. The engineering
record contains technical reports, hashes and selected raw text
receipts. Test and product binaries stay in their original locations.
