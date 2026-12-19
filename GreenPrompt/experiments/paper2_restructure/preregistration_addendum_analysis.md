# Paper 2 preregistration: analysis addendum (frozen before any GPU data)

This addendum implements preregistration §7. It adds no hypotheses and changes no test or criterion in
`preregistration.md`. It fixes details the main text left open, and it adds one variant that is labelled
exploratory. The exact rules are in the docstring of `analysis/p2_analyze.py`.

1. **Idle.** P_idle is the mean of a model's settled loaded-idle windows; the first 20 s window of each idle period
   is dropped.
2. **Model with no correct item.** E_correct = +inf for that set; Kendall τ is computed on finite values only.
3. **Size for H4.** Active parameters is the primary measure; total parameters are reported as a sensitivity.
   Pairs of equal size are skipped.
4. **Catalogue score (H1).** The public snapshot has price and context but no speed or latency, so the score uses
   these criteria only, in GMES form:
   - score = mean(context min-max × 100, cost_eff);
   - cost_eff = 100 − (price_in min-max × 100 + price_out min-max × 100)/2.
5. **Measured composite (H1b).** mean(speed, 100 − latency, context, cost_eff), each min-max × 100 over the
   14 models; speed and latency are measured on the benchmark prompts.
6. **DGMES.** Weights are computed for every item from the prompt text alone, with the unchanged production code,
   and frozen in `analysis/dgmes_weights.csv` before any GPU data. They are applied to the measured attributes of
   the calibration half.
7. **Agreement in the cascade:**
   - GSM8K: numeric equality;
   - MMLU: same letter;
   - SQuAD: same normalised answer;
   - MBPP: same code after removing comments and blank lines.

   If fewer than two models are adequate for a task, that task counts as a failed sign prediction for H5.
8. **Exploratory, not preregistered:** a cascade of the two lowest-energy models overall, regardless of adequacy.
   It is reported separately and never used to decide H5 or H6. Reason: under the preregistered rule, the
   "adequate" set can include the always-large model itself.
9. **Testing.** The script was tested only on synthetic data that copy the runner's output format.

Frozen files: see the "analysis freeze" block in `preregistration_hashes.txt`.
