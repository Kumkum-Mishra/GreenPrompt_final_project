# Final pre-submission fixes (18 Dec 2026)

Files changed in place: `paper1/CAPEF_REVISED_PAPER.R1.docx`, `paper1/Response_Sheet.R1.docx`.
Copies from before the fixes: `experiments/paper1_round3/backup_before_final_fixes/`.
New supplementary analysis: `gpu/supp_final_checks.py` → `runs_gpu/supp/`. The frozen scripts are unchanged.
Reproducibility bundle: `RELEASE_R2/Paper1_R2_reproducibility_bundle.zip`, SHA-256 `151b9c53…c3a6`.

| # | Issue | Fix | Evidence |
|---|---|---|---|
| 1 | Abstract said "six preregistered hypotheses" | "six hypotheses, three of them preregistered". The contribution paragraph now separates E2 evidence (not preregistered) from E4 evidence (preregistered) | Section 3.5 |
| 2 | Break-even lengths inconsistent (450 and 1,300–3,200 against Table 12) | Section 4.2 now gives the E1 predictions with r = 0.51: 370–480 and 1,280–3,200 tokens, depending on T_out. It notes that the preregistration quoted superseded card-2 values (about 400 and 1,400–7,300) and points to Table 12 | `runs_gpu/e1/e1_breakeven.csv`, `e1_card2_superseded/` |
| 2b | **New finding:** the frozen `e4_analyze.py` computed L* with κ = c_p, but the preregistration specifies κ = c_p + c_x·T_out | Table 12 now shows both: 2,878 / 3,254 and 2,665 / 8,302 tokens for Llama; 420 / 434 and 425 / 501 tokens for Mistral. H4 holds under both. Section 3.5 reports the discrepancy, replacing the earlier "no deviations" claim. Figure 2 was regenerated with the κ values | `runs_gpu/supp/table12_lstar_kappa.csv` |
| 3 | Equations (6) and (7) ignored c_x | Rewritten as exact forms using κ_out = c_d + c_x·T_in,k, with the derivation in the text. Table 12's R values are now exact; they differ from the simplified ones by ≤ 1.4% on SQuAD and ≤ 11% on GSM8K. N* assumes unchanged output, as before | `runs_gpu/supp/table12_rebound_exact.csv` |
| 4 | Table 7 mixed in-sample and cross-validated R² | Every predictor now has in-sample R², cross-validated R² (10-fold × 5, seed 42) and a 95% item-bootstrap CI. A new row gives ΔR² of the score once output length is known | `runs_gpu/supp/table7_cv_r2.csv`, `gcs_over_tout.csv` |
| 5 | GCS wording | Section 4.3 says the score beats raw input tokens on its own (R² 0.06–0.08 against 0.005–0.02) but adds ΔR² = 0.0002 once output length is known. The response to R2-C1 is corrected to match | same |
| 6 | 5,696 against 3,696 | 5,696 = 3,696 (the Table 9 tiers) + 1,000 old random-split pairs + 1,000 old base prompts. Explained in Table 5 and Appendix C | `runs_gpu/e3/eval_items.csv` |
| 7 | "end-to-end energy" | Introduction, abstract and conclusion now state the GPU-board boundary | |
| 8 | Is the decision rule pre-inference? | Yes. E6 uses calibration-half cell means of ΔT_in, ΔT_out and C, never the test item's output. H6 (R² 0.99) is stated as retrospective | `gpu/e4_analyze.py` lines 279–296 |
| – | Table 4 "Cod / e" | First column widened from 600 to 800 dxa | |
| – | "roughly doubles" | Replaced with the per-tier safe-compression rates: 26% vs 16%, 42% vs 15%, and 13–41% vs 2–35% | `runs_gpu/e3/eval_summary.csv` |
| – | Response sheet | Fixed: "re-measured everything", the CI claims (R1-C10 and Table A), the Section 2 reorganisation (R3), the L* numbers (R1-C5) and the bundle file name | |

After the fixes:
- Both documents pass schema validation.
- No stale values remain, checked by grep for 3,250, 8,300, 450 tokens, "7 to 17", "0.4–2.4", "no deviations" and "end-to-end".
