# Disposable native installer controls

A read-only Actions experiment. No release branch, tag, deployment, additional service, artifact upload or product build. No actual terms or rights are offered. The only input is a small text marker. All outputs are temporary. No real installer is distributed.

- Windows exercises the original Inno Setup license page in its own empty test wizard. Only the fixture's controls are addressed. It closes before installation. Negative cases include a missing page, changed source text and silent switches.
- macOS checks an inert distribution with the native productbuild and pkgutil tools. A metadata query and an expanded resource do not demonstrate that a user saw or accepted the native dialog.
- Preserve the stock product CI and installed-receipt checks. These controls cannot stand in for those gates, a person accepting a license or authorization to distribute a build.
