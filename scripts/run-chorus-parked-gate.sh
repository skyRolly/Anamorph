#!/usr/bin/env bash
# Use the pinned oracle locally, or retrieve it from the canonical upstream.
set -euo pipefail

python3 scripts/test-chorus-review-regressions.py
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1
approved='df4bcb869ae0e920fdd64f1628eb794e7634b74a'
approved_source='c2aa81dec17b2a930b1543195ec437886d00ead4'
approved_header='860c16298583dea556346837e1d39b09136838f8'
canonical='https://github.com/skyRolly/Anamorph.git'
archive_ref='refs/heads/archive/chorus-production-pre-parked-df4bcb8'

reference_available() {
  local actual
  actual=$(git cat-file commit "${approved}" 2>/dev/null | git hash-object -t commit --stdin 2>/dev/null) || return 1
  [[ "${actual}" == "${approved}" ]] || return 1
  actual=$(git cat-file blob "${approved}:src/dsp/ChorusEngine.cpp" 2>/dev/null | git hash-object --stdin) || return 1
  [[ "${actual}" == "${approved_source}" ]] || return 1
  actual=$(git cat-file blob "${approved}:src/dsp/ChorusEngine.h" 2>/dev/null | git hash-object --stdin) || return 1
  [[ "${actual}" == "${approved_header}" ]]
}

if ! reference_available; then
  # Some servers refuse direct SHA fetches. The archive is a fallback, not an
  # oracle: its tip may move, and only the pinned commit/blobs are accepted.
  git fetch --no-tags --no-recurse-submodules --refetch "${canonical}" "${approved}" || true
  if ! reference_available; then
    git fetch --no-tags --no-recurse-submodules --refetch "${canonical}" "${archive_ref}" || true
  fi
fi
if ! reference_available; then
  printf '%s\n' 'Approved Chorus comparison commit or source objects are unavailable or invalid' >&2
  exit 1
fi
python3 scripts/verify-chorus-parked.py
