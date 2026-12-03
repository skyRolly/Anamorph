# LogicReferenceV1/V2 reproduction

This is an independent offline behavioral model and review packet, not an Apple
implementation or an Anamorph plugin. The research archive includes Rec_C,
the retained Rec_B and V0 data, the original measurement-input ZIP, analysis
code, fingerprints and results. The 64 MiB Rec_D archive is retained separately
to keep this package small; supply the owner-provided copy with SHA-256
`490e8ffa38ba9a25ebb82afad90d894b965d2655ded5bbb235edcea6608c37d7`.

1. Extract the research archive and the included
   `Logic-Chorus-Measurement-Inputs.zip`. Set `LOGIC_REFERENCE_INPUTS` to the
   extracted directory containing `impulses/` and `continuous/`.
2. From the extracted repository-shaped root, with Python 3, NumPy and SciPy:

   ```bash
   export LOGIC_REFERENCE_INPUTS=/path/to/measurement-inputs
   OPENBLAS_NUM_THREADS=1 python3 worklogs/logic-reference-v2/analyze_captures.py --dataset all
   OPENBLAS_NUM_THREADS=1 python3 worklogs/logic-reference-v2/analyze_d.py --archive /path/to/Rec_D.zip
   OPENBLAS_NUM_THREADS=1 python3 worklogs/logic-reference-v2/centroid_negative_controls.py
   OPENBLAS_NUM_THREADS=1 python3 worklogs/logic-reference-v2/test_reference.py
   OPENBLAS_NUM_THREADS=1 python3 worklogs/logic-reference-v2/causal_probe.py
   OPENBLAS_NUM_THREADS=1 python3 worklogs/logic-reference-v2/automation_safety.py
   OPENBLAS_NUM_THREADS=1 python3 worklogs/logic-reference-v2/guarded_control.py --rec-d /path/to/Rec_D.zip
   ```

Additional scripts regenerate signed-kernel tables, numeric precision
controls and plots. `compare_d_kernels.py` and `regenerate_spectra.py` take
Rec_D as their positional argument. The prior V0 source and outputs remain
unchanged in the sibling `logic-reference-v0/` directory. The output tables
are research data, not subjective acceptance, plugin validation or a
production compatibility decision. See the top-level investigation and
`CANDIDATE_REVIEW.md` for evidence limits and the human Architecture Review
boundary.
