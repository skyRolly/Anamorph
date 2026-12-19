# Anamorph Phase V execution graph

Base fdfad503bacb8ca7c3553fcbcf4f934abbff5cd4, tree
86501163543510ecb0a8738e420f5b594345fd01. All changes start from
independently fetched exact source. Private tmpfs checkouts carry
separate Git indices and build outputs. The existing checkout and
73 listed worktrees remain read-only. Each evidence path is relative
to this directory unless specified. User directive SHA-256
2315db0c42f44b3bc78e79ab3c7674ed16addcc5370c54e2aba7f82b7a8844ae.

| ID | Priority | Owner | Depends on | Branch and files | Policies / ADRs | Required evidence and acceptance | State |
| --- | --- | --- | --- | --- | --- | --- | --- |
| V00 | P0 | integrated | Live origin | Read-only main, phase4/engineering-records | AGENTS, source, release, Architecture Review | Raw exact-head CI, #289/#290 merge/tree proof, release asset inventory and starting custody | Complete |
| V10 | P0 | risk_observer | V00 exact tree | phase5/risk022-observation; test fixture only, private worktree | ADR-0083, TESTING, THREADING, RISK-022, documentation | Historical actual replay binary and log. Bounded original replay observer, live missing/completion controls, independent review, exact-head native and ordinary CI | Complete, exact PR 291 validated |
| V11 | P0 | risk_review | V00, V10 | No shared worktree edits | ADR-0083, Architecture Review, source and TESTING | Independent exact-stage observer review, preservation of semantics and diagnostic liveness | Complete |
| V20 | P1 | integrated_lr4 | V00 | Read-only main and native suites; private measurement if provenance differs | ADR-0009 HD-15/37, ADR-0074/75, DSP | Verify Phase IV archives and binding to entire registered workload; numerical and exceptional coverage on exact integrated source | Complete |
| V30 | P1 | host_qualification | V00 and actual isolation | Private authorized production plugin and test-owned host project | LATENCY_MODEL, ADR-0074/0075, compatibility and native isolation #287 | Real production wrapper/PDC and KI-009 observations with verified actual binary, no candidate wrapper or unapproved writes | Baseline PDC and A-B-C-B complete; paced/candidate evidence blocked |
| V31 | P2 | activation | V00, V20; timing slot after V30 if needed | Read-only source and existing evidence | Architecture Review, ADR-0009 HD-37, realtime and compatibility | Analyze tail dispersion and architecture boundary, assemble precise research request and host criteria. No selector change | Active |
| V32 | P2 | integrated_lr4 | V20 and local timing slot released by V30 | Private exact main bench driver | realtime policy; test-owned timing only | One 192 kHz/64/8x stress cell with paired wall and thread CPU observation, scope/latency/output controls, bounded setup | Complete |
| V40 | P2 | root | V10, V11 | phase5/risk022-observation, owned integration | documentation and citation | Repaired/observed results lead to focused commit and draft/ready PR with applicable exact-head CI. No merge | Complete, ready for owner review |
| V50 | P3 | root | V00, V20, V30, V31, V32, V40 | Phase V engineering record branch only | all applicable | A-J owner report, preservation, checksummed durable archive, readiness and explicit blockers | Pending |

The host qualification agent owns the local sensitive timing slot.
Read-only archive and CI work proceed concurrently. Reserve any
separate offline timing before execution. ARC and HD-37 remain in force.
