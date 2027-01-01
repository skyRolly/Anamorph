# Disposable native installer controls

A read-only Actions experiment. No release branch, tag, deployment, additional service, artifact upload or product build. No actual terms or rights are offered. The only agreement text is an inert marker. All outputs are temporary. No real installer is distributed.

- Windows exercises the original Inno Setup license page in its own empty test wizard. Only the fixture's controls are addressed. It closes before installation. Negative cases include a missing page, changed source text and silent switches.
- macOS checks an inert distribution with the native productbuild and pkgutil tools. A metadata query and an expanded resource do not demonstrate that a user saw or accepted the native dialog.
- Preserve the stock product CI and installed-receipt checks. These controls cannot stand in for those gates, a person accepting a license or authorization to distribute a build.

## Component layout follow-up

This comparison asks whether the proposed native mechanisms fit the
existing component selectors. Source blobs are pinned to 555518104f02.
Only the temporary directory receives changes. Test text and payloads
are inert. No customer binary, licence or installer is uploaded.

- Windows first compiles the scripts with their original privilege and
  product identity and the proposed agreement mechanism. It never runs
  that output. An additional lowest-privilege, alternate-ID comparison
  observes the existing component and destination callbacks and exits
  before installing. Only its own controls are exercised.
- Apple runs the packaging script, including its component assertions,
  with inert stand-ins for the three bundles and checks the embedded text.
  It does not exercise Installer.app or install anything.

Windows comparison 540fd624 read UTF-8 as cp1252 in the driver. Reproduce
its digest, require identical non-comment lines, then compile the exact
UTF-8 source bytes, checking both scripts against independent full hashes.
The macOS inputs are unaffected. The earlier observations are retained.
