# P2-4 report: energy coefficients of the 14 models

Date: 19 Dec 2026. Card: the Step 0 card (A100-PCIE-40GB, 250 W, driver 615.78.08; P2-3 report).
Analysis: frozen `analysis/p2_analyze.py` (SHA-256 8cba2c29…, unchanged), run once on the downloaded data
(`outputs/p2/p2_4_coefficients.csv`).

## Question

What does one input token and one output token cost in GPU-board energy for each model of the frozen pool?
These coefficients feed H2, H3 and H4 (P2-6) and the cascade threshold of H5 (P2-7).

## Design (as preregistered, §3)

- 18 calibration cells per model: target prompt length L ∈ {64, 1,024, 4,096} × output cap ∈ {16, 128, 512} × 2 filler texts.
- Each block has a warm-up and at least 5 requests lasting at least 3 s. Net energy = counter joules − settled loaded-idle watts × seconds.
- Fit per model: E = e0 + c_p·T_in + c_d·T_out + c_x·T_in·T_out. CIs from a block bootstrap (2,000 resamples).
- All 14 models loaded fully on the GPU; none was dropped.

## Results

| Model | Active params (B) | Idle W | R² | c_p, J per input token | c_d, J per output token | c_d / c_p | Decode tok/s |
|---|---|---|---|---|---|---|---|
| ministral-3:3b | 3 | 44.2 | 0.996 | 0.021 (0.016–0.027) | 0.81 (0.73–0.91) | 31 | 188 |
| llama3.2:3b | 3 | 44.8 | 0.999 | 0.021 (0.018–0.023) | 0.78 (0.75–0.82) | 29 | 207 |
| gemma3:4b | 4 | 44.0 | 0.997 | 0.025 (0.019–0.027) | 1.02 (0.93–1.09) | 37 | 155 |
| llama3.1:8b | 8 | 44.2 | 0.999 | 0.045 (0.041–0.047) | 1.45 (1.43–1.48) | 29 | 132 |
| granite4.2:8b | 8 | 45.0 | 0.999 | 0.051 (0.043–0.057) | 1.66 (1.62–1.69) | 29 | 113 |
| qwen3.5:9b | 9 | 44.7 | 0.999 | 0.048 (0.045–0.054) | 1.89 (1.88–1.94) | 41 | 100 |
| gemma3:12b | 12 | 44.7 | 0.999 | 0.070 (0.062–0.075) | 2.49 (2.45–2.54) | 33 | 75 |
| mistral-nemo:12b | 12 | 44.5 | 1.000 | 0.069 (0.061–0.072) | 1.88 (1.83–1.91) | 26 | 103 |
| phi4:14b | 14 | 43.4 | 1.000 | 0.082 (0.080–0.084) | 2.40 (2.34–2.43) | 27 | 82 |
| mistral-small3.2:24b | 24 | 42.7 | 0.999 | 0.122 (0.117–0.128) | 3.81 (3.72–3.90) | 31 | 53 |
| gemma3:27b | 27 | 43.9 | 1.000 | 0.146 (0.143–0.151) | 4.65 (4.59–4.71) | 30 | 42 |
| qwen3:30b-a3b (MoE) | 3 of 30 | 42.3 | 0.994 | 0.034 (0.027–0.040) | 0.90 (0.78–0.97) | 23 | 145 |
| gemma4:26b (MoE) | 4 of 25 | 43.3 | 0.996 | 0.034 (0.031–0.038) | 0.74 (0.53–1.09) | 22 | 204 |
| qwen3:32b | 32 | 44.9 | 1.000 | 0.171 (0.164–0.176) | 5.42 (5.38–5.46) | 30 | 36 |

c_d / c_p is taken at the mean calibration context. Decode speed is from the 512-token cells.

## Findings

1. **The four-term model fits every model.** R² is 0.994 to 0.99993. The same form that Paper 1 validated on two models
   holds across a 10-fold range of size, for dense and mixture-of-experts (MoE) models alike.
2. **An output token costs 22 to 41 input tokens.** For dense models c_d / c_p lies between 26 and 41; for the two MoE
   models it is lower (22–23). Output length, not prompt length, drives the energy of a request.
3. **Per-token cost follows active parameters, not total size.**
   - Dense models span c_d = 0.78 J (3B) to 5.42 J (32B), close to linear in parameters.
   - The two MoE models have 25–30B total parameters but cost 0.74–0.90 J per output token, the same as the 3–4B dense
     models, and 5–7 times less than the dense 24–32B models.
   - The formal test (H4a) is in P2-6.
4. **The interaction term is small but positive.** c_x lies between −1.7 and 6 × 10⁻⁵ J. Its CI excludes 0 in 6 of 14 models, all positive. At 4,096
   tokens of context it adds about 4% (qwen3:32b) to 21% (llama3.2:3b) to the cost of an output token, consistent with
   Paper 1 (+22% at 8,000 tokens on llama3.2:3b).
5. **Loaded idle is 42–45 W for every model.** Idle does not depend on model size, so the subtraction treats models alike.

## Validation checks

- **Agreement with Paper 1.** llama3.2:3b is the only model in both studies. On a different A100 card, with num_ctx 8,192 instead of 16,384: c_d = 0.782 J (0.747–0.823) here against 0.780 J (0.770–0.789) in Paper 1;
  c_p = 0.021 against 0.023. The coefficients reproduce across cards.
- **Agreement with the benchmark data (exploratory, not preregistered).** Fitting E = e0 + c_p·T_in + c_d·T_out to the
  800 benchmark blocks of each model, which use real prompts and free-length answers, gives c_d within 5% of the
  calibration value for 13 of 14 models (R² ≥ 0.997). The exception is gemma4:26b (see below), whose benchmark
  value 0.85 J lies inside its calibration CI.

## Notes for the analysis and the paper

- **gemma4:26b stopped early in calibration.** It ended every calibration answer after at most 56 tokens, even with a
  512-token cap. Its c_d is therefore estimated from outputs of 16–56 tokens, and its CI (0.53–1.09) is the widest
  in the pool. The benchmark refit (0.85 J, with answers up to 1,024 tokens) agrees with it. P2-6 reports H4 with and
  without gemma4:26b.
- **Two Mistral models add a long system prompt.** ministral-3:3b and mistral-small3.2:24b served templates add about
  500 tokens, so their shortest calibration prompts are 600–650 tokens. Their intercepts are extrapolations to
  T_in = 0. mistral-small3.2:24b has e0 = −60 J (−70 to −51), which has no physical meaning and does not affect the
  per-token coefficients. The added tokens are real cost for a user and are kept in every energy figure.
- **mistral-nemo:12b is served as Q4_0**, the other 13 as Q4_K_M. This is the quantisation Ollama ships for that tag; it
  is recorded and reported, not corrected.
- **gemma4:26b memory reporting.** Ollama reports its size as 1.37 GB, although it runs 100% on the GPU and nvidia-smi
  shows 19.5 GB in use (`docs/P2_RUN_NOTES.md`). This does not affect the energy values.

## Deviations

None in P2-4 beyond D1 (models on the RAM disk) and D2 (benchmark block cap 5 → 200 requests), both recorded in the
P2-3 report. D2 affects only benchmark blocks, not the calibration blocks used here.

## Files

| File | Contents |
|---|---|
| `runs_gpu/p2/<model>/calib_blocks.csv` | 18 calibration blocks per model |
| `runs_gpu/p2/<model>/meta.json` | Digest, quantisation, capabilities, GPU, Ollama version |
| `outputs/p2/p2_4_coefficients.csv` | Fitted coefficients with CIs |

## Decision

The coefficients are well determined for all 14 models; gemma4:26b's c_d is the least precise. P2-5 (model × task
energy and accuracy) proceeds.
