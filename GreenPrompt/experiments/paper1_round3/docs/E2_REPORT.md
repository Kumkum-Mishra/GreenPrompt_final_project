# E2 report: does the Green Carbon Score, or prompt style, predict measured energy? (H2)

Date: 17 Dec 2026. Card 3 (same instance as E1; `STEP0_REPORT.md` addendum 2). Scripts: `gpu/e2_proxy.py` (GPU), `gpu/e2_analyze.py` (local). Data: `runs_gpu/e2/`.

## 1. Question and why it matters

Rounds 1–2 proposed the Green Carbon Score:

```
GCS = input tokens × style weight × task weight × k
```

The weights are fixed by hand (for example 1.0 for zero-shot, 1.7 for tree-of-thought). The old proxy analysis rested on 40 prompts and an invalid meter.

Reviewer 1 (comment 3) asked for a test on "a few hundred" prompts with appropriate statistics. Reviewer 2 (comment 5) asked whether the score adds anything beyond token counts.

H2, as pre-registered in the plan: style and task weights add no explained variance in measured energy beyond input tokens; output length does.

## 2. What was run

- **Prompts.** 300 prompts from `prompts_dataset.csv`, stratified as 10 style strata × 10 task types × 3 prompts (seed 42). The strata are the 9 large styles plus "Other", which pools the 10 small styles that the GCS maps to weight 1.00. Each style has 30 prompts and each task 30.
- **Models.** llama3.2 3B (primary) and mistral 7B (replication). Each prompt is sent as written: temperature 0, `num_predict` 256, `num_ctx` 16384 (the same settings as E1).
- **Measurement.** Step 0 protocol: model checked fully on the GPU; a warm-up before every prompt; blocks of at least 5 requests and 3 s; a random ID at the start of every request (no prompt cache); random order. Net energy uses the settled loaded idle at the start and end of each session (first window dropped).
- **GCS.** Computed exactly as in the round 1–2 code (`backend/carbon`): the dataset's token count × the YAML style and task weights × 10⁻⁵, with the same label mapping as the old Experiment 1.
- **Statistics.**
  - OLS models: M1 E ~ T_in; M2 + style + task; M3 E ~ GCS; M4 E ~ T_in + T_out; M5 M4 + style + task; M6 E ~ T_out.
  - R², adjusted R² and 10-fold cross-validated R².
  - ΔR² with item-bootstrap CIs (10,000 resamples).
  - Spearman ρ with bootstrap CIs, and the paired bootstrap difference ρ(GCS) − ρ(T_in), which replaces the Williams and Steiger tests.
  - E1's coefficients used to predict E2 energy out of sample.

## 3. Results

### 3.1 What explains energy

R² (10-fold cross-validated R² in brackets):

| Model | llama3.2 3B | mistral 7B |
|---|---|---|
| M1: input tokens | 0.005 (−0.010) | 0.019 (0.008) |
| M3: GCS | 0.060 (0.048) | 0.081 (0.065) |
| M2: input tokens + style + task | 0.439 (0.348) | 0.507 (0.429) |
| M6: output tokens | 0.9987 | 0.9991 |
| M4: input + output tokens | 0.9989 | 0.9993 |
| M5: input + output tokens + style + task | 0.9990 | 0.9994 |

ΔR² with 95% bootstrap CI:

| Comparison | llama3.2 | mistral |
|---|---|---|
| Style + task over input tokens (M2 − M1) | 0.435 (0.386–0.547) | 0.487 (0.431–0.596) |
| Output tokens over input tokens (M4 − M1) | 0.994 (0.967–0.999) | 0.980 (0.942–0.998) |
| Style + task over input + output tokens (M5 − M4) | 0.0001 (0.0001–0.0002) | 0.0000 (0.0000–0.0001) |
| GCS vs input tokens (M3 − M1) | 0.056 (0.020–0.093) | 0.061 (0.031–0.094) |

Spearman ρ with net energy per request:

| Variable | llama3.2 | mistral |
|---|---|---|
| Input tokens (model's own count) | 0.24 (0.13–0.35) | 0.29 (0.18–0.40) |
| GCS | 0.34 (0.24–0.45) | 0.40 (0.30–0.50) |
| Output tokens | **0.98 (0.97–0.99)** | **0.97 (0.95–0.98)** |
| ρ(GCS) − ρ(input tokens) | +0.11 (0.06–0.16) | +0.11 (0.06–0.16) |

### 3.2 By style

| Style (GCS weight) | llama3.2: T_in / T_out / J per request | mistral: T_in / T_out / J per request |
|---|---|---|
| zero-shot (1.00) | 60 / 156 / 122 | 48 / 160 / 189 |
| one-shot (1.10) | 85 / 104 / 84 | 77 / 130 / 156 |
| few-shot (1.20) | 129 / 116 / 94 | 124 / 138 / 168 |
| chain-of-thought (1.50) | 63 / 186 / 147 | 51 / 193 / 228 |
| tree-of-thought (1.70) | 59 / 216 / 169 | 49 / 228 / 270 |
| ReAct (1.60) | 67 / 184 / 146 | 57 / 169 / 201 |
| role (1.15) | 64 / 162 / 128 | 53 / 163 / 194 |
| persona (1.20) | 66 / 168 / 132 | 55 / 161 / 191 |
| structured (1.25) | 65 / 145 / 115 | 55 / 141 / 169 |
| Other (1.00) | 56 / 171 / 134 | 44 / 174 / 206 |

Few-shot prompts have the most input tokens (about twice zero-shot), yet they are among the *cheapest* to run, because the examples make the answers shorter. Tree-of-thought and chain-of-thought prompts are about as long as zero-shot ones but cost 20–40% more, because the answers are longer. This is also why 23–77% of requests per style reached the 256-token cap.

### 3.3 Out-of-sample check of the E1 accounting model (H6 preview)

E1's coefficients (fitted on counting prompts) predict the energy of these 300 natural prompts from their token counts:
- R² = 0.997 for llama3.2 (mean absolute error 5.8%);
- R² = 0.999 for mistral (2.7%).

Mean predicted vs observed: 124.0 vs 127.1 J, and 195.1 vs 197.1 J. The small under-prediction matches the slightly warmer idle in this session (§5).

Of the token-driven energy, **98.7% is decode** (output) and **1.3% is prefill** (input), for both models.

## 4. Verdict on H2

**Output length explains energy; input length, style and task do not, except as stand-ins for output length.**

- **Second half of H2, supported, strongly.** Output tokens alone explain 99.9% of the variance in per-request energy on both models. Input tokens explain 0.5–2%.
- **First half of H2, not supported as worded.** Style and task *do* add explained variance over input tokens (ΔR² 0.43–0.49), but they add nothing once output length is in the model (ΔR² ≤ 0.0001). Style matters only because it changes how long the answer is.
- **The GCS ranks energy slightly better than raw input tokens** (ρ 0.34–0.40 vs 0.24–0.29, difference +0.11 with a CI above 0). Its style weights happen to point the same way as answer length: the high-weight styles (tree-of-thought 1.7, ReAct 1.6, chain-of-thought 1.5) produce the longest answers. But GCS explains only 6–8% of the variance, against 99.9% for output tokens. Its input-token core points the wrong way for few-shot prompts.

**What goes into the paper.**
- GCS is withdrawn as a contribution (Reviewer 1, comment 2).
- This experiment is the evidence: a score built on input tokens cannot track inference energy, because on a GPU-served model energy is set by output length. One output token costs as much as 28–37 input tokens (E1).
- The useful kernel of the old idea, that prompt style changes energy, survives only through output length. This motivates output control (I4) as an intervention, tested in E4 (H5).

## 5. Notes and limitations

- **Short inputs.** The prompts have 25–198 input tokens (median 53–64), the natural range of this dataset. Input effects grow with context length. E4's 2,000-token levels address that regime, and the E1 coefficients quantify it.
- **Output cap.** `num_predict` 256 truncates 23–77% of answers per style. Without a cap the output share would be larger still, so the cap makes the result conservative.
- **Idle drift.** Settled loaded idle was 37.1 W (llama start), 37.7 W (llama end), 36.5 W and 37.9 W (mistral start and end). That is 1–3 W above E1's values earlier on the same card, as the card warmed up. The effect on net energy is about 2% and does not touch any conclusion. E4 therefore records idle every 100 items and interpolates it in time (pre-registered).
- **Old analysis.** The round 1–2 Williams and Steiger tests and r(tokens, GCS) = 0.756 go to the appendix. The bootstrap ρ difference above replaces them (Reviewer 2, comment 5).

## 6. Files

| File | Content |
|---|---|
| `runs_gpu/e2/e2_items.csv` | The 300 prompts with style, task and dataset token count |
| `runs_gpu/e2/e2_blocks.csv`, `e2_requests.csv` | 600 blocks, every request, the first output of each block |
| `runs_gpu/e2/idle.csv`, `meta.json` | Idle windows; GPU, Ollama version and digests |
| `runs_gpu/e2/e2_models.csv`, `e2_delta_r2.csv`, `e2_spearman.csv` | §3.1 |
| `runs_gpu/e2/e2_by_style.csv` | §3.2 |
| `runs_gpu/e2/e2_e1_check.csv` | §3.3 |
