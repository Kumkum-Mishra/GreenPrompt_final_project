# E4 report: factorial test of prompt and output interventions (H4, H5, H6, E6)

Run on card 3 (NVIDIA A100-PCIE-40GB, driver 615.78.08, 250 W limit), 17 Dec 2026.
Preparation ran 08:10–09:22 UTC, and the measured run 09:22–18:30 UTC.
The analysis ran 18 Dec on the local machine with the frozen `gpu/e4_analyze.py`.

All three E4 scripts match the SHA-256 hashes recorded in `preregistration.md` §7:
- `e4_prepare` 6ed4e1f3…
- `e4_run` 5e9babb1…
- `e4_analyze` 8620ecca…

There were no deviations from the preregistration.

Data: `runs_gpu/e4/` (checksums verified against the GPU copy). Logs: `runs_gpu/e4/logs/`.

---

## 1. What was run

**Models.** Two models, served by Ollama 0.40.22 with `num_ctx` 16384:
- llama3.2:latest (ID a80c4f17acd5)
- mistral:7b-instruct-v0.3-q4_0 (ID 3944fe81ec14)

**Workloads.** Two workloads, each a ladder of lengths over the same base items:

| Workload | Items | Ladder | Output cap |
|---|---|---|---|
| A: SQuAD with distractor paragraphs | 96 base questions | context of 150, 500, 1,000, 2,000 tokens | 64 |
| B: GSM8K with worked examples | 100 base problems | k = 0, 2, 8, 16 demonstrations | 384 |

**Interventions.** Each prompt ran as I0, plus every intervention that changes it:

| Code | Intervention |
|---|---|
| I0 | original prompt |
| I1 | filler-word removal (rule-based) |
| I2 | FLAN-T5 rewriter v2 with the fact guard, on the question |
| I3 | LLMLingua-2 at rate 0.5, on the context or demonstrations |
| I4 | output-control instruction ("shortest span" / "solve briefly") |
| I5 | the round-1/2 prototype rewriter, shortest level only |

A condition whose prompt is identical to I0 reuses the I0 measurement and is not rerun.

**Volume.**
- 1,960 item × model × pass units, giving 7,168 measured blocks.
- Every block had at least 5 requests and lasted at least 3 s.
- Each request had a random prefix to defeat the prompt cache.
- 25% of items were measured twice to check repeatability.
- Idle power was measured at the start, at the end and every 100 items, and interpolated in time.
- Compressor energy (C) was measured separately on the same card and charged to every request.

**Metrics.**
- Net saving S = E(I0) − E(k) − C, per item.
- Accuracy on SQuAD = gold answer contained in the reply (frozen before the run; see the preregistration).
- Accuracy on GSM8K = the number after the last "The answer is" matches the gold answer.

## 2. Data quality

- **Completeness.** Every planned unit is present: 784 + 196 per model.
- **Repeatability.** Test–retest ICC(2,1) is **0.984 (llama, 716 pairs)** and **0.990 (mistral)**. The mean absolute difference between the two measurements of the same block is 5.1% and 4.6%.
- **Scoring check.** Mistral's low GSM8K score with no demonstrations (0.27, against 0.53 with k = 2) is real, not a scoring fault. Without demonstrations mistral often starts with "The answer is …", reasons afterwards, and does not correct the first number. The scorer takes the last "The answer is" number, so it reads these replies correctly.

## 3. Results

### 3.1 Energy and accuracy per cell

Each cell shows the mean net saving S in joules per request, with its 95% CI. In brackets: S as % of E(I0), and accuracy change in percentage points.

**llama3.2, SQuAD (A)**

| Context | E(I0) J | I1 filler | I2 FT rewriter | I3 LLMLingua-2 | I4 output control |
|---|---|---|---|---|---|
| 150 | 17.7 | −0.05 (0%, 0) | −1.4 (−2.3 to −0.7) [−8%, −2.1] | −5.5 (−7.6 to −3.6) [−31%, −18.8] | **+7.1 (5.7 to 8.6)** [40%, +2.1] |
| 500 | 28.6 | −0.1 | −1.6 [−6%] | −8.1 [−28%, −26.0] | **+8.9 (6.8 to 11.1)** [31%, −8.3] |
| 1,000 | 37.4 | 0.0 | −1.8 [−5%] | −10.9 [−29%, −19.8] | **+9.5 (7.5 to 11.6)** [25%, −3.1] |
| 2,000 | 59.3 | −0.1 | −1.5 [−3%] | −5.7 (−8.2 to −3.2) [−10%, −18.8] | **+10.1 (8.0 to 12.4)** [17%, −8.3] |

I5 (the old prototype) at 150 tokens: **−26.8 J (−151%)**. Accuracy fell from 0.84 to 0.10.

**mistral 7B, SQuAD (A)**

| Context | E(I0) J | I1 | I2 | I3 | I4 |
|---|---|---|---|---|---|
| 150 | 41.0 | 0.0 | −2.3 [−6%] | −12.6 [−31%, −19.8] | **+16.6 (13.4 to 20.1)** [40%, −4.2] |
| 500 | 61.4 | 0.0 | −3.0 [−5%] | −10.6 [−17%, −25.0] | **+16.9 (12.9 to 21.1)** [28%, −6.3] |
| 1,000 | 88.2 | +0.1 | −2.9 [−3%] | +2.5 (−0.9 to 5.9) [3%, −17.7] | **+17.1 (12.8 to 21.6)** [19%, −8.3] |
| 2,000 | 136.8 | 0.0 | −2.9 [−2%] | **+12.6 (8.2 to 17.0)** [9%, −14.6] | **+18.7 (14.3 to 23.4)** [14%, −3.1] |

I5 at 150 tokens: **−44.3 J (−108%)**. Accuracy fell from 0.90 to 0.47.

**llama3.2, GSM8K (B)**

| Demos k | E(I0) J | I1 | I2 | I3 | I4 |
|---|---|---|---|---|---|
| 0 | 124.0 | −0.3 | −3.1 (−9.2 to 2.9) [acc −14.0] | n/a (no demos) | **+33.9 (28.2 to 40.3)** [27%, −11.0] |
| 2 | 125.4 | −0.3 | −2.2 [−8.0] | −5.5 (−12.0 to 0.6) [+3.0] | **+15.7 (11.2 to 20.1)** [13%, +5.0] |
| 8 | 140.0 | +0.3 | +0.7 (−7.4 to 10.0) [−11.0] | −7.2 (−16.7 to 2.3) [+5.0] | **+20.7 (10.4 to 31.5)** [15%, −11.0] |
| 16 | 179.8 | +2.5 (−0.6 to 5.9) | +4.6 (−3.8 to 13.9) [−10.0] | +7.8 (−3.2 to 19.8) [+9.0] | −8.2 (−25.6 to 8.6) [−5%, −17.0] |

I5 at k = 0: −9.4 J (−8%). Accuracy fell from 0.80 to 0.66.

**mistral 7B, GSM8K (B)**

| Demos k | E(I0) J | I1 | I2 | I3 | I4 |
|---|---|---|---|---|---|
| 0 | 233.9 | **+6.6 (0.04 to 13.9)** [3%] | −2.0 | n/a | **+81.7 (63.7 to 100.4)** [35%, +7.0] |
| 2 | 194.7 | −1.5 | −17.0 [−9%] | −16.3 (−33.6 to 1.5) | **+16.9 (5.7 to 28.0)** [9%, −2.0] |
| 8 | 220.3 | −0.9 | −8.9 | −22.3 (−39.7 to −5.7) | +6.1 (−4.8 to 16.5) [3%, +1.0] |
| 16 | 290.3 | −0.9 | +3.0 | +5.4 (−9.6 to 20.0) | **+10.7 (1.7 to 19.8)** [4%, −5.0] |

I5 at k = 0: −27.1 J (−12%). Accuracy went from 0.27 to 0.30.

Full table: `e4_cells.csv`, which also has Wilcoxon and McNemar p-values, both raw and Holm-adjusted.

### 3.2 Accuracy guard (pooled over levels; pass = lower 95% CI of Δaccuracy > −5 points)

| | llama A | llama B | mistral A | mistral B |
|---|---|---|---|---|
| I1 filler | pass (0.0) | pass (−1.0) | pass (0.0) | pass (−0.3) |
| I2 FT rewriter | pass (−1.6; CI −4.2 to 0) | **fail** (−10.8) | pass (−1.3) | fail (−3.8; CI −9.0 to 0.8) |
| I3 LLMLingua-2 | **fail** (−20.8) | pass (+4.3; CI −0.5 to 9.0) | **fail** (−19.3) | fail (−1.3; CI −6.3 to 4.0) |
| I4 output control | fail (−4.4; CI −8.3 to −1.0) | **fail** (−8.5) | fail (−5.5) | pass (+0.3; CI −4.8 to 4.8) |
| I5 old prototype | **fail** (−74.0) | **fail** (−14.0) | **fail** (−42.7) | fail (+3.0; CI −8.0 to 13.0) |

Mean change in brackets, in percentage points. File: `e4_guard.csv`.

### 3.3 H4: break-even of prompt compression

The predicted L* uses the E1 coefficients for each compressor, from `e1_compressor_fit.csv`:

| Compressor | a (J per call) | b (J per input token) |
|---|---|---|
| LLMLingua-2 | 5.88 | 0.0097 |
| FT rewriter | −7.18 | 0.356 |

It also uses the compression ratio r observed in E4.

| Model × compressor | Observed r | Predicted L* (tokens) | Levels with saving CI > 0 | Verdict |
|---|---|---|---|---|
| llama, I2 (SQuAD / GSM8K) | 0.03 / 0.09 | ∞ (c_p·r < b) | none | as predicted: never pays |
| mistral, I2 | 0.03 / 0.10 | ∞ | none | as predicted: never pays |
| llama, I3 SQuAD | 0.51 | 3,254 | none (ladder ends at 2,000) | as predicted: no saving below L* |
| llama, I3 GSM8K | 0.46 | 8,302 | none (longest rung about 2,250) | as predicted |
| mistral, I3 SQuAD | 0.54 | 434 | **2,000 only** (+12.6 J; 1,000: +2.5 J, CI −0.9 to 5.9) | saving appears later than predicted |
| mistral, I3 GSM8K | 0.50 | 501 | none (16 demos: +5.4 J, CI −9.6 to 20.0) | later than predicted |

**H4 criterion 1: no saving below L*.** Met in every row. No cell shows a saving at a level below its predicted L*.

**H4 criterion 2: L*(mistral) < L*(llama).** Met: about 430–500 tokens against 3,250–8,300.

**Why mistral's observed break-even is later than predicted.**
- The preregistered L* uses k = c_p, i.e. prompt-side savings only.
- In E4, LLMLingua-2 also made the answers longer (ΔT_out > 0 in 13 of 14 compressed cells):

| Model | Workload | ΔT_out (tokens) |
|---|---|---|
| mistral | SQuAD | +3.4 to +8.2 |
| mistral | GSM8K | +12.6 to +27.3 |

- At c_d = 1.17 J per output token, mistral's SQuAD increase costs 4–10 J per request. That is about the size of the prompt-side saving at 500–1,000 tokens.
- This is the E5 rebound term R = c_d·ΔT_out / (c_p·|ΔT_in|):

| Setting | R |
|---|---|
| mistral SQuAD, 150 tokens | 3.3 |
| mistral SQuAD, 500 tokens | 0.78 |
| mistral SQuAD, 1,000 tokens | 0.17 |
| mistral GSM8K | 0.4–2.4 |

  R > 1 means the output growth cancels the whole input saving.
- The paper should report L* both with and without the output-side term.

**I5 has no E1 calibration,** so it has no prediction. It lost energy in every cell.

### 3.4 H5: output control on GSM8K (I4 vs I0)

| | k = 0 | k = 2 | k = 8 | k = 16 |
|---|---|---|---|---|
| llama, saving (J) | **33.9** (28.2 to 40.3) | **15.7** (11.2 to 20.1) | **20.7** (10.4 to 31.5) | −8.2 (−25.6 to 8.6) |
| llama, Δaccuracy (points) | −11 | +5 | −11 | −17 |
| mistral, saving (J) | **81.7** (63.7 to 100.4) | **16.9** (5.7 to 28.0) | 6.1 (−4.8 to 16.5) | **10.7** (1.7 to 19.8) |
| mistral, Δaccuracy (points) | +7 | −2 | +1 | −5 |

**H5 (saving CI > 0 at every k): partly supported, in 6 of 8 cells.**
- **The two misses:**
  - llama k = 16: the instruction was ignored. Output grew by 8.5 tokens, and 17% of replies hit the 384 cap.
  - mistral k = 8: the saving was positive, but its CI included 0.
- **Accuracy:** no Holm-adjusted McNemar test is significant. The smallest is llama k = 16, p = 0.053.
- **On SQuAD,** output control saved in all 8 cells: 7.1–18.7 J, i.e. 14–40%.

### 3.5 H6: does the E1 model predict the savings? (preregistered 50/50 split)

| Model | Test items changed | R² of predicted vs measured S | Correct sign | Binomial p |
|---|---|---|---|---|
| llama3.2 | 995 | **0.994** | **92.5%** | < 10⁻¹⁸⁵ |
| mistral | 995 | **0.996** | **91.7%** | < 10⁻¹⁷⁶ |

**H6 is supported by a wide margin.** The model was refit on E1 plus the calibration half and tested on the other half. Its coefficients (e0, c_p, c_d, c_x) are:

| Model | e0 | c_p | c_d | c_x |
|---|---|---|---|---|
| llama | −1.36 | 0.0207 | 0.773 | 2.4e-5 |
| mistral | 0.17 | 0.0414 | 1.161 | 2.7e-5 |

These are within a few percent of E1 (c_p 0.0227 / 0.0432, c_d 0.780 / 1.166).

**Why R² is so high.** Once the measured T_in and T_out are known, the saving follows from token counts alone. What the model cannot know in advance is the output change; §3.3 and §3.4 show that is where the uncertainty lies.

### 3.6 E6: decision rule on the test half

**The rule:** apply intervention k to an item only if the predicted S > 0 and k passed the accuracy guard on the calibration half.

| Model, workload | Never (J) | Rule (J) | Change | Accuracy never → rule | What the rule applied |
|---|---|---|---|---|---|
| llama, SQuAD | 7,240 | 7,240 | 0% | 0.801 → 0.801 | nothing useful: only I1, which changes almost nothing |
| llama, GSM8K | 27,844 | 27,928–27,930 | +0.3% | 0.770 → 0.755 (I1) / 0.770 (I3) | I1 on 75% and I3 on 25% of items; both cost slightly more |
| mistral, SQuAD | 15,975 | 15,975 | 0% | 0.857 → 0.857 | I1 only |
| mistral, GSM8K | 46,530 | **40,381** | **−13.2%** | 0.444 → 0.449 | **I4 output control on every item** |

**"Always" baselines, for comparison:**
- I4 everywhere would have saved 25% on llama SQuAD (7,240 → 5,412 J), but cost 4.6 points of accuracy.
- I3 everywhere raised energy for all four model and workload combinations.

**Bottom line for E6.**
- The rule avoided every intervention that lost energy or failed the guard.
- Where an intervention was both cheaper and accurate (mistral GSM8K, I4), the rule found it: 13% less energy at equal accuracy.
- **Its one cost:** llama GSM8K, where the I1 and I3 predictions were marginal (+0.3% energy, −1.5 points of accuracy with I1). The paper must report this honestly.

File: `e4_e6.csv`.

## 4. What E4 establishes for the paper and the reviewers

1. **Output length is the main lever** (supports H1 from E1).
   - Output control saved 14–40% on SQuAD and up to 35% on GSM8K in 14 of 16 cells.
   - Prompt compression (I2, I3, I5) gave a saving with CI above 0 in only 1 of 34 cells: LLMLingua-2 on mistral at 2,000 tokens.
2. **Prompt compression has a break-even prompt length, and E1 predicts its order.**
   - Compression never pays below the predicted L*.
   - L* is 7–17× lower for the larger model.
   - Output rebound pushes the observed break-even later. (R1.5, R1.6, R3 theory.)
3. **The learned rewriter (FLAN-T5) never pays at a single use.**
   - Its cost (1.3–7.4 J per call) exceeds what it removes, as E1 predicted (c_p·r < b).
   - This sets the scope of the paper's original artefact honestly.
4. **Filler stripping does almost nothing.**
   - It changed 2% of SQuAD and 28% of GSM8K prompts, and every saving is under 3%.
   - This answers R1.4: it is reported, not promoted to the abstract.
5. **The round-1/2 prototype is harmful.**
   - It used 108–151% more energy on SQuAD.
   - Accuracy fell by up to 74 points.
   - This supports withdrawing it, together with the constraint-engine disclosure (R2.3).
6. **Measurement is reliable:** ICC 0.98–0.99 (R1.10).

## 5. Files

`runs_gpu/e4/` contains:

| File | Contents |
|---|---|
| `e4_cells.csv` | per-cell energy and accuracy |
| `e4_guard.csv` | accuracy guard |
| `e4_breakeven.csv` | H4 break-even |
| `e4_h5.csv` | H5 output control |
| `e4_h6.csv` | H6 prediction test |
| `e4_e6.csv` | E6 decision rule |
| `e4_icc.csv` | test–retest ICC |
| `e4_rows.csv` | per item and condition |
| raw data | `e4_blocks.csv`, `e4_requests.csv`, `e4_variants.csv`, `compressor_blocks.csv`, idle files |
| `meta.json`, `run_meta.json`, `logs/` | run metadata and logs |

## 6. Figures (E5/E6)

`figures/make_figures.py` reads only the frozen analysis outputs above and E1's `e1_coefficients.csv`. It writes 300-dpi PNG and PDF files to `figures/`. Colours use a palette checked for colour-blind separation, and every series also has its own marker, so the figures still read in greyscale print.

| Figure | File | What it shows |
|---|---|---|
| 1 | `fig1_regime_map` | Net saving per request (95% CI) for the FT-Rewriter, LLMLingua-2 and output control, against compressible length. One panel per model × workload, with the predicted L* for LLMLingua-2 marked. This is the regime map: output control sits above 0 almost everywhere, the FT-Rewriter just below 0, and LLMLingua-2 crosses 0 only for mistral at long context. |
| 2 | `fig2_rebound_decomposition` | LLMLingua-2's saving split into prompt-side saving, compressor energy and output-length change (rebound). The split is predicted from the E1 coefficients and the measured token changes, with nothing fitted on E4, and is drawn against the measured E4 saving. It shows why mistral's break-even moves out: at 150–500 tokens on SQuAD and at every GSM8K level, the output growth is about as large as the compressor cost. The values are in `figures/fig2_decomposition.csv`. |
| 3 | `fig3_h6_prediction` | H6: predicted vs measured net saving on the held-out half (n = 995 per model). The script checks that its R² equals the frozen `e4_h6.csv` value before it saves the figure. |
| 4 | `fig4_tradeoff` | Energy saving (% of original) against accuracy change, per cell, with the 5-point margin marked. Only output control reaches the region of large savings within the margin, and only in some cells. |
