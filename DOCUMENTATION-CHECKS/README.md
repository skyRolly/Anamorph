# Documentation check receipts

The recurrence documentation is in local commit
`43887aa7d428fa5e939ef46f7cd43477af7c0c88`, tree
`64cfcc3338b0dfbaba3b390e61677e32f76231d8`, based on main
`98232689b7dd689b61ff3c56a1842a3d79ed9d25`.
`../DOCUMENTATION-RECURRENCE.patch` is its diff against that base, with blank context lines normalized.
The documentation commit was not pushed to the product branch or main.

- `git diff --check`: passed.
- `python3 scripts/check-citations.py --check --base 98232689b7dd689b61ff3c56a1842a3d79ed9d25`: passed; 699 anchors.
- `python3 scripts/check-citations.py --self-test`: passed; 891 cases and 1176 integrity integration checks.
- `python3 scripts/check-docs.py --self-test`: passed; 700 cases.
- `python3 scripts/check-docs.py`: the first attempt failed because the isolated checkout was shallow. After fetching its existing history and tags, the check passed for 261 files. Both logs are retained.
- `git apply --check --reverse DOCUMENTATION-RECURRENCE.patch` against the local documentation commit: passed.

These are documentation checks. No new Rosetta, DSP or State suite execution
is represented by them. The original failed Rosetta gate remains unresolved.
