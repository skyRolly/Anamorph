# AI_AGENT_POLICY.md

Repository Governance Policy — the collaboration codex for AI agents (and the expectations for
humans). Read this **before** modifying any code.

## Before changing code (mandatory reading)

1. `SOURCE_OF_TRUTH.md` (authority order, confidence levels).
2. The relevant **System Policies**: `REALTIME_AUDIO_POLICY.md`, `THREADING_POLICY.md`,
   `DSP_POLICY.md`, and the **COMPATIBILITY_POLICY** family.
3. The relevant Architecture doc + any ADR governing the area you touch.

## During work

- **Report drift, never silently fix it (C6).** If documentation and code disagree, state the
  drift with an evidence reference before editing; prefer the minimal correction.
- **Update docs incrementally (C5).** Smallest change that re-syncs; preserve hand-written
  content; do not regenerate a doc wholesale unless explicitly asked. If a structural rewrite
  seems necessary, **stop and ask**.
- **Re-scan the workspace before each phase / on resume (C4).** The filesystem is the authoritative
  execution state, not chat history. Continue incrementally; never regenerate existing work.
- **User-visible text is specified, never invented (C8).** Tooltips, control labels, menu items,
  dialog strings and every other piece of UI copy are product wording owned by the maintainer.
  Do not add, extend, reword, or translate UI text unless the task explicitly requests that
  text. Implementing a behaviour change does not license announcing it in the UI — new
  behaviour is documented in `CHANGELOG.md`/docs, not in unrequested interface strings.
  (Added after PR #56 extended the Band Solo tooltip without instruction; reverted in PR #58.)

## After changing code

- Follow `DOCUMENTATION_LIFECYCLE_POLICY.md` and update the triggered docs **in the same change**.
- Keep the relevant DSP self-tests green (`TESTING_POLICY.md`); add a regression test for any bug fix.
- Update `CHANGELOG.md` per `CHANGELOG_POLICY.md` for user-visible changes.

## Hard Stop conditions (stop and request human review)

The agent must **immediately stop and request Human Review** — not proceed — when it detects any
of:

- **Parameter ID changes** (rename/removal) detected.
- **Serialization schema changes** detected.
- **Threading model changes** detected.
- **DSP signal-order changes** detected.
- **Reported-latency changes** detected.
- **An existing Accepted ADR conflict** detected (the change contradicts an ADR).

These map one-to-one to the `ARCHITECTURE_REVIEW_GATE.md` items. A passing build/test/pluginval
does **not** clear a Hard Stop — only human review does.

For controlled nonshipping research, the agent must first stop at any detected
gate or Accepted ADR conflict and obtain a human review covering the specific
proposed experiment. It may continue only after the approved ADR and any
necessary policy amendment are effective and only within the recorded scope.
An authorization limited to research does not clear a production gate; an
out-of-scope change or new conflict causes a new hard stop. A Proposed ADR,
isolated branch or automated validation alone does not clear the stop.

## Inherited operational constraints (from `AGENTS.md`)

The repository's `AGENTS.md` operational constraints (no background tasks / no PR-webhook
monitoring; output discipline) remain in force and are not overridden by this policy. `CLAUDE.md`
imports `AGENTS.md` for Claude-aware tooling; contributors should read `AGENTS.md` directly.
