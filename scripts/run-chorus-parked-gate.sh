#!/usr/bin/env bash
# Keep the pre-optimization oracle reachable after squash/rebase and branch deletion.
set -euo pipefail

python3 scripts/test-chorus-review-regressions.py
reference_ref='archive/chorus-production-pre-parked-df4bcb8'
git fetch --no-tags origin "+refs/heads/${reference_ref}:refs/remotes/origin/${reference_ref}"
if [[ "$(git rev-parse "refs/remotes/origin/${reference_ref}")" != 'df4bcb869ae0e920fdd64f1628eb794e7634b74a' ]]; then
  printf '%s\n' 'Chorus reference branch does not point to the approved commit' >&2
  exit 1
fi
python3 scripts/verify-chorus-parked.py
