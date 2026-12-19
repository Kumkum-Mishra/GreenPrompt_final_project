# Paper 2 preregistration: measured energy, catalogue scores and model-selection policies

Frozen: 18 Dec 2026, before any GPU data for Paper 2 exist. File hashes are in §8.
Deviations will be reported in a "Deviations" section of the P2-5 report and in the paper.

## 1. Platform

- One rented NVIDIA A100 (PCIe 40 GB preferred, the same class as Paper 1) and Ollama 0.40.22.
- Settings: temperature 0, seed 42, num_ctx 8192. Thinking is switched off (`think: false`) for every model that reports the "thinking" capability.
- Energy is read from the cumulative board counter (NVML). The boundary is the GPU board only.
- **Step 0 (P2-3)** reuses the Paper 1 scripts `g0_validate.py` and `g0b_supplement.py` unchanged. P2-4 and P2-5 run only if Step 0 passes on this card.
- **Net energy of a block** = joules − (settled loaded-idle watts of that model × block seconds).
  - "Settled" means that within each idle period the first 20 s window is dropped.
  - Per request = net block energy ÷ number of requests.

## 2. Models (frozen pool, from P2-1)

ministral-3:3b, llama3.2:3b, gemma3:4b, llama3.1:8b, granite4.2:8b, qwen3.5:9b, gemma3:12b, mistral-nemo:12b, phi4:14b, mistral-small3.2:24b, gemma3:27b, qwen3:30b-a3b-instruct-2507-q4_K_M (MoE, 3B active), gemma4:26b (MoE, 4B active), qwen3:32b.
Digests are recorded at pull time. If a model fails to load fully on the GPU, it is dropped and reported; it is not replaced.

## 3. Measurements

- **P2-4 calibration.** 18 cells per model: L ∈ {64, 1024, 4096} × output cap ∈ {16, 128, 512} × 2 filler texts. Each block has ≥ 5 requests and lasts ≥ 3 s.
  - Fitted model: E = e0 + c_p·T_in + c_d·T_out + c_x·T_in·T_out, with block-bootstrap CIs (2,000 resamples).
- **P2-5 benchmark.** 800 frozen items (`gpu/items/items.csv`): 200 each of GSM8K, MMLU, SQuAD and MBPP, with no Paper 1 questions.
  - Each item is one block: requests are repeated until ≥ 3 s have passed, with a minimum of 1 and a maximum of 5 requests.
  - The output caps are GSM8K 1,024, MMLU 512, SQuAD 256 and MBPP 768 tokens.
  - Retest: a second pass over a frozen 10% of items.
- **Grading** (`gpu/grade.py`, the same for every model):
  - GSM8K: exact number.
  - MMLU: exact letter.
  - SQuAD: token F1 ≥ 0.5.
  - MBPP: all asserts pass, run in an isolated process with a 10 s timeout.

  The harness passes 200 of 200 MBPP reference solutions and fails empty answers.
- **Split.** Items are split 50/50 into a calibration half and a test half, stratified by task (seed 42), before any data are seen. Policies are fitted on the calibration half and evaluated only on the test half.

## 4. Derived quantities per model

- Accuracy per task.
- E_req: mean net energy per request, per task.
- **E_correct = Σ E_req ÷ number correct**, per task and pooled.
- c_p and c_d from P2-4.
- Measured speed: output tokens per second of decode.
- Measured latency: median prefill time on the benchmark prompts.
- Mean output tokens per task.
- Catalogue attributes come from the frozen OpenRouter snapshot 20261218T0643Z: listed input and output price per 1M tokens, and context length.

## 5. Hypotheses and tests

| | Hypothesis | Test | Supported if |
|---|---|---|---|
| H1 | A catalogue composite score (SAW with min–max over price in, price out and context; GMES form) ranks the 14 models in the same direction as measured energy per correct answer (pooled) | Kendall τ between the catalogue score and −E_correct; 95% CI by item bootstrap (2,000 resamples, items resampled within task) | CI lower bound > 0 |
| H1b | The same, for a composite built from the locally measured speed, latency, context and price (the best a catalogue could do) | Same | Same |
| H2 | Public output price per token rises with measured decode energy per token | Spearman ρ(price_out, c_d) across models; one-sided permutation p | p < 0.05 |
| H3 | Per-token efficiency is not answer efficiency: ranking by c_d and ranking by E_correct disagree | Kendall τ(c_d, E_correct) with item-bootstrap CI | CI upper bound < 0.8 |
| H4 | c_d rises with active parameters, but E_correct is not monotone in size | (a) Spearman ρ(active params, c_d), one-sided; (b) count model pairs where the smaller model has the higher E_correct with a CI excluding 0, per task | (a) p < 0.05 and (b) ≥ 1 such pair in ≥ 2 of 4 tasks |
| H5 | A two-model agreement cascade saves energy against always-large only when its escalation rate q < q* = 1 − (E_s1 + E_s2)/E_large | q* from the calibration half; on the test half, compare the sign of the observed saving with the sign predicted by q_test < q*_cal, per task | Sign predicted correctly in ≥ 3 of 4 tasks |
| H6 | The task-aware smallest-adequate policy saves energy against always-large while passing the accuracy guard; the prompt-keyword DGMES policy does not save more | Test-half energy ratio and accuracy difference with item-bootstrap CI; guard = lower 95% bound of the accuracy difference > −5 pp | Task policy: saving CI > 0 and guard passed. DGMES: its saving is not larger than the task policy's (CI of the difference includes or is below 0) |

Policies (fitted on the calibration half, evaluated on the test half):
- **Always-large**: the model with the highest pooled calibration accuracy.
- **Always-small**: ministral-3:3b.
- **Catalogue-GMES**: always the top model by the H1 catalogue score.
- **DGMES**: the production prompt-feature weights (`backend/recommendation`), applied per prompt to the measured attributes.
- **Task-aware smallest-adequate**: per task, the lowest-E_req model whose calibration accuracy is within 5 pp of the best.
- **Agreement cascade**: per task, the two lowest-E_req adequate models. Accept if their final answers agree; otherwise use always-large.
- **Oracle**: per item, the cheapest correct model. This is a lower bound, reported for reference only.

Reliability: ICC(2,1) of per-request energy between pass 1 and pass 2 on the retest items, reported per model.
Multiplicity: Holm correction across H1–H6 for the reported p-values. The CI criteria above are the decision rules.

## 6. Also re-run on measured data (from P2-2)

The SMAA-2 rank acceptability, weight-stability intervals and method agreement are re-run with the measured criteria (energy per correct answer, accuracy, speed, latency, price, context).

## 7. Analysis code

The analysis script (`analysis/p2_analyze.py`) will be written and its SHA-256 added to §8 **before the GPU results are copied to the local machine**. Until then, only the smoke-test outputs (3 items per task, 2 models) are inspected, to check that the scripts work.

## 8. Frozen files (SHA-256)

See `preregistration_hashes.txt`, generated at freeze time.
