# Chorus Phase IV evidence package

The [Phase IV worklog](../CHORUS_PHASE_IV_INVESTIGATION.md) explains the
results and the [proposed policy text](PROPOSED_POLICY_TEXT.md) contains the
exact human-review wording. [ADR-0078](https://github.com/skyRolly/Anamorph/blob/4a9a9fa9f8351fadc564aee501319d0347567f18/docs/architecture/design-decisions/ADR-0078-nonshipping-dsp-experiment-governance.md)
is Proposed and has no authority to change a current policy. The earlier
[Phase III evidence](../chorus-phase-iii/README.md) and its checksums are
preserved. No Phase IV plugin or release has been made. The
[SIDE8/4-200 signal and state proposal](EXPERIMENT_DESIGN.md) is a reviewable,
at-risk experimental topology, not implemented product behavior. The exact
proposed wording also generates [governance review diffs](proposed-governance-review.patch)
and an [optional ADR-0003 deviation diff](proposed-optional-adr0003-review.patch);
neither patch has been applied.

## Evidence and limitations

- `owner-listening-decoded.csv`, `diagnostic-note-windows.csv` and
  `owner-evidence-provenance.json` are generated directly from the original
  [Phase III blind key](../chorus-phase-iii/review-blind-key.csv) and
  [full-Amount diagnostic WAV archive](../chorus-phase-iii/PhaseIII-Full-Amount-Bass-Diagnostic.zip).
  The script verifies both original SHA-256 fingerprints before decoding or
  reading WAV samples. Ambiguous answers remain ambiguous.
- `environment-provenance.json` identifies the Python libraries, research
  baseline and prior 14/9/8 ms Linux VST3 module hashes. No new candidate
  build provenance exists.
- `frozen-bass-grid.csv` contains 116,400 static transfer rows for 24
  designs, mono and stereo input, five Amounts, five Depths, 97 frequencies,
  and 128 LFO phases per row. `pitch-slope-model.csv` covers four Rates.
  Static phase extrema do not establish complete time-varying behavior.
- `cycle-bass-grid.csv` contains 22,400 ideal time-varying sine controls:
  14 designs, five Amounts, five Depths, four Rates, eight tones and two
  inputs, one complete LFO cycle after warmup. `cycle-crosscheck-summary.json`
  and `cycle-48k-crosscheck.csv` retain 384 48 kHz model comparisons against
  the 12 kHz model. The models do not implement a ring buffer, interpolation,
  plugin oscillator, actual oversampling, automation, or a host.
- `dense-cycle-bass.csv` adds 11,640 full-cycle controls at 97 frequencies
  for five selected designs, two Rates, three Depths, two Amounts and both
  inputs. It complements rather than replaces the wider sparse parameter sweep.
- `highband-width.csv` supplements bass analysis at 500–2000 Hz, while
  `pitch-matched-comparison.csv` separately compares equal physical excursion
  and Rate. Neither Side/Mid nor pitch equality proves perceptually matched
  width or modulation. `width-match-screen.csv` retains both matched and
  unmatched single-tone Side/Mid proxies within Amount 0–100%.
- `impulse-screen.csv` contains 2,560 isolated impulse controls; the modeled
  delay and filter can create attacks or tails that are not equivalent to an
  actual hosted plugin. `mechanism-controls.json` includes first-order
  complementary equivalence, a naive LR4 crossfade negative control and a
  deliberately constructed stereo Side-cancellation counterexample.
- [phase-iv-screen.png](phase-iv-screen.png) separates the actual-host-plus-
  offline-filter diagnostic from the mathematical controls. The proposed
  thresholds and ranking in the worklog are research detectors and priorities,
  not user-approved production acceptance limits.

## Reproduce

Run from the Phase II investigation worktree root. Python 3.12.14, NumPy
2.3.5, SciPy 1.17.0 and Matplotlib in the existing Linux environment were used.
The preserved Phase III directory and its named archive/key must be present.
No network access or plugin binary is required to regenerate Phase IV models;
the verifier does read the retained Phase III actual-host CSV as a control.

```bash
export PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1
python3 worklogs/chorus-phase-iv/analyze_owner_evidence.py
python3 worklogs/chorus-phase-iv/environment_provenance.py
python3 worklogs/chorus-phase-iv/frozen_screen.py
python3 worklogs/chorus-phase-iv/cycle_screen.py
python3 worklogs/chorus-phase-iv/dense_cycle_screen.py
python3 worklogs/chorus-phase-iv/crosscheck_cycles.py
python3 worklogs/chorus-phase-iv/highband_screen.py
python3 worklogs/chorus-phase-iv/pitch_matched_control.py
python3 worklogs/chorus-phase-iv/width_match_screen.py
python3 worklogs/chorus-phase-iv/impulse_screen.py
python3 worklogs/chorus-phase-iv/mechanism_controls.py
python3 worklogs/chorus-phase-iv/generate_policy_diffs.py
python3 worklogs/chorus-phase-iv/plot_results.py
python3 worklogs/chorus-phase-iv/verify_phase4.py
git apply --check worklogs/chorus-phase-iv/proposed-governance-review.patch
git apply --check worklogs/chorus-phase-iv/proposed-optional-adr0003-review.patch
(cd worklogs/chorus-phase-iv && sha256sum -c SHA256SUMS.txt)
```

Rerunning scripts that include elapsed times, image metadata or library-
dependent floating-point values may change bytes. The manifest identifies the
retained execution; make a separate scratch copy before rerunning if bytewise
historical preservation is needed. The verifier checks numeric tolerances and
negative controls rather than claiming cross-machine bit identity.

## Artifact status

There is no new LF-REVISED, SHORT, SHORT-LF or DYN plugin artifact. The
previously built [8 ms macOS control](https://github.com/skyRolly/Anamorph/pull/252)
is an existing reference, not a Phase IV build. Its SHA-256 is
`e934f44aa72511767cdf25d1b1884976c51c4abe24348992de00090f69a872e4`;
the prior [installation instructions](https://github.com/skyRolly/Anamorph/blob/74058de9bee5425a916348e8d7a0a2838a5cb29f/worklogs/chorus-centre-audition/INSTALL-AND-LISTEN.md)
cover one candidate at a time, same-identity scanning, disposable projects,
backup and restoration. This link identifies a historical research commit,
not a production release or an endorsement of its old binaries.

After a human approves and the required governance decision is effective,
build only within that reviewed scope, satisfy its pre-install checks, and
retain fresh source/build/artifact provenance. Actual DAW testing, full
production compatibility, production Architecture Review, release and Level 5
are separate and remain pending.
