# JUCE 9.0.6 retention authorization

The owner-delegated task authorization supplied the following binding decision
on 2026-12-06 UTC in the JUCE governance workstream for PR #266.

> Retain the immutable JUCE 9.0.6 upstream pin at
> 654bdbc7a9db0dae90849b44abe91f339e9f0768.
> Do not roll back or upgrade the dependency.
> Retain the separate qualified, native and Level-5 verification requirements.

This record preserves the decision supplied through that authorization.
[ADR-0076](../../docs/architecture/design-decisions/ADR-0076-juce-9.0.6-upgrade.md)
tracks the unpatched build evidence and outstanding qualified and native
checks. The separate HD-12 authorization applies only to Linux/X11
confirmation dispatch. Any patched build has a distinct effective source
identity and its own applicable verification.
