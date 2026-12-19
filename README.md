# Exact Phase IV ARM64 finalist experiment

Use this on a disposable branch named phase4/native-arm64-finalist. Add
the full reviewed source commit to .github/phase4/arm64-finalist.tsv as
one line, finalist followed by the 40-character SHA. It must be reachable
by the public runner. Baseline is b44cc32f756e47fdd008c7d2b3e05d0a4d7b8eb9,
tree 29a487b843a6fce38d86fd014112cb50fdc58a5f. Preserve both exact identities.

macos-latest compares both native ARM64 diagnostic binaries using exact
same-host dump bytes, focused and full DSP/State checks, then rotating
five-repetition, ten-second-audio 192 kHz/8x serial engine groups at
4 instances/64 frames and 8 instances/128 frames. Stdout retains exact
counts, hashes, timing metrics and crossing counts per repetition. The
artifact retains raw records, outputs, compile commands, assembly, source,
machine scope and a payload manifest. No performance threshold is a CI gate.

ubuntu-24.04-arm uses the repository headless dependency installer, then
compares the two exact commits using the runner's native GCC. It builds
no benchmark and produces no cross-host timing claim. This is exploratory
Linux AArch64 evidence, distinct from supported product platforms.

Both lanes leave the normal CI, production target routing and existing
dependency pin intact. A focused, full or exact-output difference fails
the diagnostic job. Packaging, named-host, physical keyboard and owner
acceptance remain outside this experiment.
