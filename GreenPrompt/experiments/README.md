# Experiments

| Folder | Study | Contents |
|---|---|---|
| `paper1_round3/` | Paper 1 | Experiments E1–E6 on Llama 3.2 3B and Mistral 7B |
| `paper2_restructure/` | Paper 2 | 14 models on 800 benchmark items, the analysis and the writing pipeline |
| `earlier_rounds/` | Both | Small input files from earlier study rounds that the final scripts still read |

## paper1_round3/

| Path | What it holds |
|---|---|
| `preregistration.md`, `MASTER_PLAN.md` | Frozen study plan and the plan of work |
| `meter/` | Validation of the GPU energy counter (Step 0) |
| `gpu/` | Scripts run on the A100: calibration (E1), prompt features (E2), factorial study (E4), decision rule (E6) |
| `e3_rewriter/` | Rebuilding and evaluating the fine-tuned rewriter (E3) |
| `runs_gpu/` | Raw measurements from the GPU, one folder per experiment (`e1_card2_superseded` is a run on another card, kept for transparency) |
| `runs/`, `runs_legacy/`, `legacy/` | Local analyses and re-analyses of the earlier prototype |
| `audit sheets/` | The two raters' blinded audit sheets (Table 10) |
| `figures/` | Figure scripts and figures |
| `manuscript/` | Scripts that produce the revised manuscript and response sheet |
| `backup_R2_submitted/` | The submitted R2 Word files, which are the input to `manuscript/` |
| `docs/` | One report per experiment |
| `RELEASE_R2/` | Reproducibility bundle given to reviewers |

## paper2_restructure/

| Path | What it holds |
|---|---|
| `preregistration.md`, `preregistration_addendum_analysis.md`, `preregistration_hashes.txt` | Frozen hypotheses and analysis plan, and SHA-256 hashes of every frozen file |
| `p2_0_legacy_audit/` | Audit of the earlier GMES/DGMES prototype and its catalogue |
| `p2_1_catalogue/` | Dated public catalogue snapshot (OpenRouter) and the candidate model pool |
| `p2_2_robustness/` | Multi-criteria methods, SMAA and weight-stability code |
| `gpu/` | GPU scripts: item preparation, energy meter, benchmark runner, grading |
| `runs_gpu/` | Raw measurements: calibration and benchmark blocks for each model, graded answers |
| `analysis/` | Frozen analysis (`p2_analyze.py`) plus the three exploratory analyses added in revision |
| `outputs/` | All result tables (`p2/` preregistered, `p2_9/` exploratory) |
| `writing/` | Manuscript and supplement sources, references, figures and build scripts |
| `docs/` | One report per step (P2-0 to P2-9) |
| `RELEASE/` | Reproducibility bundle and its checksum |

Folder names are kept from the studies because the preregistration hashes and the bundles refer to them. Do not edit files listed in `preregistration_hashes.txt`. Check them with:

```bash
cd experiments/paper2_restructure
grep -E "^[0-9a-f]{64}  " preregistration_hashes.txt | shasum -a 256 -c
```
