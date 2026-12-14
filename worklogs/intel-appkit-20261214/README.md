# Native Intel AppKit evidence

The raw decoded GitHub job log is stored without changing its bytes, as
`main4c-intel-job-151362620151.log.gz.b64`. It can be reconstructed with:

```sh
base64 -d main4c-intel-job-151362620151.log.gz.b64 | gzip -d | sha256sum
```

The reconstructed log's SHA-256 is
`7d71f54530467fbbbe8bd9ccbd37f5dc76acba1fdb04ce7bbc129f2be2326645`.
It is a connector-decoded GitHub job log, not the runner's original filesystem.
The failing executable was not retained. The log printed its SHA-256 as
`9051cc48b16d9b1f4b35834c9efd96e900648639cec0ab67f2b9c057ec6f8de4`.

The other files retain the unmodified output and selected receipts from the
single [focused diagnostic run](https://github.com/skyRolly/Anamorph/actions/runs/49226663363).
The separately built executable has SHA-256
`85c002a3b2d97983c76e12d553d62fd2591184a0132b4990eb7bd60f37ba509e`
and x86_64 Mach-O UUID `F1F466AC-E1A3-33AC-8E17-66983D08DB4C`. It is not the
original failing executable. The complete
[hosted artifact 16724586615](https://github.com/skyRolly/Anamorph/actions/runs/49226663363/artifacts/16724586615)
contains that executable, build inputs and full receipts; its ZIP SHA-256 is
`d2bcead14c58a055615ed7751cc9d867e0352c740dbe33e2928af4496ba53530`.
Its reported expiry is 2027-03-14 UTC. The prior local complete investigation
archive SHA-256 is
`9b031c3b636f94dd5db7bed661ab6cabf49d2847b894272cd6cab3b29258c408`.
The full archive is not committed here.

`SHA256SUMS` covers every evidence file in this directory, including this
README; verify with `sha256sum -c SHA256SUMS`. The original decoded job log,
new observer output and source and binary identities remain distinct. See
[the investigation](../MAIN_4C585_INTEL_APPKIT_GATE.md) for the outcome,
heartbeat limitation and release-gate context. No observation proves a fix.
