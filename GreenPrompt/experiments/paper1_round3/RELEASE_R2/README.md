# Reproducibility bundle: "When Does Prompt Compression Save Inference Energy?" (EMJ manuscript 261354938.R2)

This bundle contains the item sets, raw energy measurements, per-request logs, analysis outputs, the frozen
preregistration and the scripts that produce every table and figure in the manuscript.

## Layout

| Folder | Contents | Manuscript |
|---|---|---|
| `preregistration.md` | Frozen E4 preregistration (17 Dec 2026), with SHA-256 hashes of the scripts in §7 | Section 3.5 |
| `scripts/gpu/` | GPU meter (`gpumeter.py`), Step 0 validation (`g0_validate.py`, `g0b_supplement.py`), E1 (`e1_calibrate.py`, `e1_analyze.py`), E2 (`e2_proxy.py`, `e2_analyze.py`), E4/E6 (`e4_prepare.py`, `e4_run.py`, `e4_analyze.py`), pipeline (`run_pipeline.sh`), supplementary checks (`supp_final_checks.py`) | Sections 3–4 |
| `scripts/meter/` | Meter check on the earlier laptop set-up | Appendix D.1 |
| `scripts/e3_rewriter/` | Rewriter rebuild: pool, teacher, filters, training, evaluation, guard, audit | Section 4.4, Appendix C |
| `scripts/legacy/` | Re-analysis of the earlier experiments | Appendices A and D |
| `scripts/figures/` | Figure scripts (`make_overview.py`, `make_figures.py`) | Figures 1–5 |
| `data/runs_gpu/g0*` | Step 0 meter validation on three cards | Section 3.2 |
| `data/runs_gpu/e1/` | E1 calibration blocks, requests, idle windows and fitted coefficients (final card) | Table 6 |
| `data/runs_gpu/e1_card2_superseded/` | Earlier E1 calibration on a second card (superseded; source of the break-even values recorded in the preregistration) | Section 4.2 |
| `data/runs_gpu/e2/` | E2 items, blocks, requests and model fits | Tables 7–8 |
| `data/runs_gpu/e3/` | E3 pool, teacher pairs, splits, evaluation items and summaries, audit files | Tables 9–10 |
| `data/runs_gpu/e4/` | E4 items, blocks, requests, idle, cells, guard, break-even, H6, E6, ICC | Tables 11–14, Figures 2–5 |
| `data/runs_gpu/supp/` | Table 7 with cross-validated R² and CIs for every predictor; Table 12 break-even with and without the output term; exact rebound ratios; ΔR² of the score once output length is known | Tables 7 and 12 |
| `data/runs/m0/` | Laptop power trace for the meter check | Appendix D.1 |
| `data/audit_sheets/` | The two raters' blinded audit sheets | Table 10 |
| `figures/` | Figures as PNG and PDF | Figures 1–5 |
| `SHA256SUMS.txt` | SHA-256 of every file in the bundle | |

## Not included

- The fine-tuned FT-Rewriter checkpoint (FLAN-T5 Small, about 300 MB; SHA-256 in `preregistration.md` §7) is
  available from the corresponding author on request.
- Public datasets are not redistributed: SQuAD v1.1, GSM8K, Databricks Dolly-15k, OpenAssistant oasst2 and
  awesome-chatgpt-prompts. The item files list the exact items used.

## Reproducing the analysis

```
python scripts/gpu/e1_analyze.py data/runs_gpu/e1
python scripts/gpu/e2_analyze.py data/runs_gpu/e2 data/runs_gpu/e1
python scripts/gpu/e4_analyze.py data/runs_gpu/e4 data/runs_gpu/e1
python scripts/gpu/supp_final_checks.py data/runs_gpu          # Tables 7 and 12 (supplementary checks)
python scripts/gpu/supp_final_checks.py data/runs_gpu gcs      # ΔR² of the score once output length is known
```

The scripts expect Python 3.10+ with numpy, pandas, scipy and pyyaml. `e2_analyze.py` also reads the
earlier prototype's weight files (`prompt_weights.yaml`, `task_weights.yaml`) and its style mapping
(`mappings.py`), which are included under `scripts/legacy/prototype_config/`. In the original repository they
live at other paths: before running, point `W` and the `sys.path` line at the top of `e2_analyze.py` to that folder.

## Measurement boundary

All energies are GPU-board energy from the NVML cumulative energy counter of one NVIDIA A100-PCIE-40GB, net of
loaded idle power. Host CPU, DRAM, power-supply losses and cooling are outside the boundary.
