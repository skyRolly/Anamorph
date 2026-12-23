#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$RUNNER_TEMP/phase11-rtsan"
cert="$GITHUB_WORKSPACE/phase11-control/recipient.pem"
for payload in evidence binaries; do
    if [[ ! -d "$payload" ]]; then continue; fi
    (
        cd "$payload"
        find . -type f ! -name SHA256SUMS -print0 |
            LC_ALL=C sort -z | xargs -0 -r sha256sum > SHA256SUMS
        sha256sum -c SHA256SUMS >/dev/null
    )
    tar -cf - "$payload" | gzip -1 |
        openssl cms -encrypt -stream -binary -aes256 -outform DER \
            -out "$payload.tar.gz.cms" "$cert"
    test -s "$payload.tar.gz.cms"
    sha256sum "$payload.tar.gz.cms" > "$payload.tar.gz.cms.sha256"
done
