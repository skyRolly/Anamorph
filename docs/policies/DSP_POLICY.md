# DSP_POLICY.md

**Priority: 3.** System Policy — system-level DSP invariants extracted from the code, the
architecture docs, and the ADRs. These must hold across releases.

## Invariants (binding)

1. **The signal chain is strictly serial, in this fixed order** (see `SIGNAL_FLOW.md`):
   Input conditioning → Effect engine (Drive → algorithm → global Width → Multiband) →
   Dry/Wet Mix → Mono Maker → Output stage → Band Solo monitor → metering.
   Evidence [Verified]: src/dsp/AnamorphEngine.cpp:1931-2579 (conditioning through output), src/dsp/AnamorphEngine.cpp:2599, 2728-2737 (Solo and metering).

2. **Mono Maker runs post-Mix, in place.** It collapses the lows of the *mixed* signal so the
   low end is mono at any Mix amount. (ADR-0006) Evidence: AnamorphEngine.cpp:761-766; test
   `testMonoMakerPostMix`.

3. **Band Solo is post-everything and monitoring-only.** It never changes any effect stage;
   `mask==0` → bit-exact true output; it is **called every block**, and its click-free
   crossfade advances on every block in which any gain is unsettled. Once fully settled at
   passthrough, the per-sample work is skipped and the filter bank goes cold; re-entry resets
   the filters and snaps the cutoffs to their targets under the ~12 ms crossfade (settled fast
   path, 0.8.9 / H1; since 0.8.10 cutoff changes track via a slew-limited smoother — a ~20 ms
   one-pole demand clamped to a frequency-proportional cap R(f) = 4·max(1, f/300) oct/s —
   with a single bank crossfade for discrete multi-octave target steps). (ADR-0004/0006) Evidence: AnamorphEngine.cpp:878-894 (call site + invariant
   comment); SoloMonitor.h:22-38 (crossfade + settled fast path); SoloMonitor.cpp (gate +
   cold re-entry); tests `testSoloMonitor`, `testSoloNoGhostInSilence`,
   `testMultibandSplitDragNoPitchShift`.

4. **The effect engine is solo-agnostic** — the Multiband always sums every active band.
   Evidence: MultibandWidth.h:29-32.

5. **Oversampling wraps only the nonlinear/modulation stages** (Drive, Chorus, Dimensional);
   linear stages stay outside; OS off ⇒ 0 latency. **Reported latency is a function of the
   SELECTED FACTOR alone** — with a factor selected but the wrap skipped for want of nonlinear
   work, `osCompDelayBuffer` supplies the wrap's group delay, so no parameter can move the number
   and the chain always carries what it reports. **Engaging or disengaging the wrap is a click-free
   CROSSFADE between the two paths, not a ducked switch** — a duck cannot mask it, its gain being
   applied downstream of the wideners' delay lines. (ADR-0003, amended by ADR-0034 and ADR-0035)
   The blend is settled, never carried, across a duck bottom that changed the factor, and it can
   only weight a wrapped path that exists.
   Evidence: AnamorphEngine.cpp `osActiveFor` / `osLatencyFor` / `osBlend`; Tests 52, 53 and 54.

   **Bounded research only:** Accepted ADR-0078 permits the reviewed SIDE8-200
   and SIDE4-200 nonshipping experiments to use one shared 200 Hz first-order
   Side high-pass at the Chorus working rate, under its containment and
   validation restrictions. This does not
   change the production linear-stage, oversampling or latency rule above.

   **Bounded research only:** Accepted ADR-0079 permits the LRV2-G50
   conventional-Chorus experiment to evaluate its reviewed centered
   three-point wet operation at the existing Chorus working rate, within
   the ADR's source, state, guard, OS, validation and artifact restrictions.
   This is limited to that nonshipping artifact and does not change the
   production linear-stage, oversampling, latency or signal-order rules.

   **Production amendment — ADR-0080:** The selected conventional Chorus may
   perform its centered three-point wet reconstruction inside the existing
   Chorus oversampling region at the working rate. Existing oversampling
   ownership, engagement, filters, other linear-stage placement, graph order,
   latency, dry-path reconstruction and transition ownership remain unchanged.
   This is not a general exemption for linear stages within oversampling.

6. **Mono compatibility by construction.** Width/decorrelation modify only the Side; `L+R = 2·Mid`
   always. Band-split stages are Linkwitz-Riley applied identically to L and R (allpass-flat Mid).
   Evidence: MidSide.h:38-40; VelvetNoise.h:14-19; MultibandWidth.h:24-27.

   **Bounded research only:** For the single nonshipping LRV2-G50
   conventional-Chorus experiment, the reviewed independent-channel modulated
   delay and linear Amount blend may produce changes to Mid, mono-fold-down
   and frequency-dependent energy. Strict input-Mid preservation is not an
   acceptance requirement for this explicitly bounded experiment. This
   exception does not change the production Mid-preservation policy, authorize
   other algorithms to depart from that policy, or resolve the pre-existing
   production Chorus discrepancy.

   **Production amendment — ADR-0080:** Independently modulated conventional
   Chorus channel delays and the linear Amount blend may change Mid,
   mono-fold-down and frequency-dependent energy. Amount-zero identity remains
   required at the module boundary. The existing input Mid and Side preservation
   rules for other algorithms remain unchanged. This records, rather than
   silently reinterprets, the prior discrepancy between the documented policy
   and conventional Chorus behavior.

7. **The dry path is delay-compensated and phase-matched** to the wet (A(dry)); `Mix=0` is a
   bit-exact null. (ADR-0005) Evidence: AnamorphEngine.cpp:726-759; test `testMultibandMonoCompat`.

8. **Identity at zero.** Every widening algorithm is identity at `amount = 0`; global `Width = 1`,
   `Drive = 0 dB`, and `Mix` neutrality are identities (transparent on load). Evidence:
   HaasProcessor/VelvetNoise/ChorusEngine headers; test `testTransparentDefault`.

9. **Crossovers are Nyquist-clamped + ordered top-down; no output clipper; NaN/Inf self-heals.**
   (ADR-0009) Evidence: MultibandWidth.cpp:55-71; AnamorphEngine.cpp:1269-1313; tests
   `testCrossoverAutomationSafe`, `testNoBadSamples`.

10. **Level Match measures the post-Mono-Maker output against A(dry)**, and is an absolute
    Measure+Predict (never a continuous AGC). (ADR-0007) Evidence: AnamorphEngine.cpp:768-785.

## Enforcement

- Any change to stage order, stage placement (esp. invariants 1–6), oversampling scope, or the
  crossover safety clamps is a **DSP signal-flow change** → Architecture Review Gate + ADR + an
  **AI Agent Hard Stop**.
- A change must keep the relevant self-tests green (`docs/policies/TESTING_POLICY.md`).
- Changing this policy requires an ADR.
