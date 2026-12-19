# P2-5 report: measured energy and accuracy of 14 models on four tasks

Date: 19 Dec 2026. Card: the Step 0 card (P2-3). Run: 18 Dec 08:21 UTC to 19 Dec 01:04 UTC, one model at a time.
Analysis: frozen `analysis/p2_analyze.py`, run once (`outputs/p2/p2_5_model_task.csv`, `p2_5_icc.csv`).
Grading: frozen `gpu/grade.py`, run on the GPU instance (`runs_gpu/p2/graded.csv`, SHA-256 7c9dd550…).

## Question

For each model and task, how accurate is the model, and how much GPU-board energy does it spend per request and
per correct answer? How repeatable are these energy values? These measured values are the inputs to H1–H6.

## Design (as preregistered, §3–§4, with deviation D2)

- 800 frozen items, 200 each of GSM8K, MMLU, SQuAD and MBPP, with no Paper 1 questions. Every model saw the same items
  in the same order.
- Each item is one block: a warm-up, then requests repeated until at least 3 s have passed (D2: at most 200 requests,
  instead of 5). Every request carries a unique ID, so no prompt cache is reused.
- Output caps: GSM8K 1,024, MMLU 512, SQuAD 256, MBPP 768 tokens.
- Retest: a frozen 10% of items (80) were measured a second time at the end of each model's run.
- E_req = mean net energy per request. E_correct = Σ E_req ÷ number correct.

**Completeness.** All 14 models × 880 blocks (800 + 80 retest) were measured: 12,320 blocks, none shorter than 3 s,
no failed requests. The longest block used 74 requests, far below the cap of 200.

## Results

### Pooled over the four tasks (800 items per model)

| Model | Accuracy | E_req (J) | E_correct (J) | Mean output tokens | Decode tok/s |
|---|---|---|---|---|---|
| llama3.2:3b | 0.705 | 82 | **117** | 93 | 216 |
| qwen3:30b-a3b (MoE) | 0.868 | 127 | **146** | 130 | 153 |
| ministral-3:3b | 0.736 | 135 | 184 | 143 | 191 |
| mistral-nemo:12b | 0.709 | 148 | 209 | 74 | 108 |
| gemma4:26b (MoE) | **0.896** | 194 | **217** | 221 | 205 |
| llama3.1:8b | 0.784 | 181 | 231 | 116 | 131 |
| gemma3:4b | 0.751 | 190 | 252 | 174 | 160 |
| gemma3:12b | 0.845 | 385 | 456 | 149 | 78 |
| granite4.2:8b | 0.786 | 415 | 528 | 240 | 114 |
| qwen3.5:9b | 0.835 | 472 | 565 | 237 | 96 |
| mistral-small3.2:24b | 0.852 | 574 | 674 | 146 | 53 |
| phi4:14b | 0.802 | 543 | 676 | 220 | 84 |
| qwen3:32b | 0.876 | 668 | 762 | 118 | 37 |
| gemma3:27b | 0.876 | 761 | 869 | 154 | 42 |

Sorted by E_correct. Per-task values are in `outputs/p2/p2_5_model_task.csv`.

### Accuracy per task

| Model | GSM8K | MMLU | SQuAD | MBPP |
|---|---|---|---|---|
| gemma4:26b | 0.955 | 0.825 | 0.930 | 0.875 |
| qwen3:32b | 0.955 | 0.835 | 0.895 | 0.820 |
| gemma3:27b | 0.960 | 0.790 | 0.920 | 0.835 |
| qwen3:30b-a3b | 0.955 | 0.810 | 0.890 | 0.815 |
| mistral-small3.2:24b | 0.965 | 0.820 | 0.895 | 0.730 |
| gemma3:12b | 0.930 | 0.765 | 0.925 | 0.760 |
| qwen3.5:9b | 0.920 | 0.745 | 0.910 | 0.765 |
| phi4:14b | 0.955 | 0.820 | 0.680 | 0.755 |
| granite4.2:8b | 0.855 | 0.705 | 0.795 | 0.790 |
| llama3.1:8b | 0.835 | 0.730 | 0.890 | 0.680 |
| gemma3:4b | 0.840 | 0.600 | 0.895 | 0.670 |
| ministral-3:3b | 0.895 | 0.660 | 0.835 | 0.555 |
| mistral-nemo:12b | 0.810 | 0.655 | 0.860 | 0.510 |
| llama3.2:3b | 0.775 | 0.605 | 0.870 | 0.570 |

These values are from pass 1 (200 items per cell) and differ slightly from the grading summary printed on the GPU, which
also counted retest items.

### Repeatability (retest, 80 items per model)

| | Range over the 14 models |
|---|---|
| ICC(2,1) of per-request energy | 0.87 (gemma3:4b) to 0.99 (gemma3:27b); 10 of 14 ≥ 0.95, the four below are the three smallest models and qwen3:30b-a3b |
| Median relative difference between passes | 1.8% to 4.9% |
| Mean relative difference between passes | 4.1% to 17.2% (ministral-3:3b) |

## Findings

1. **Energy per correct answer varies 7.4-fold across the pool** (117 to 869 J), and energy per request 9-fold
   (82 to 761 J). Accuracy varies much less, from 0.705 to 0.896.
2. **The two MoE models dominate.** gemma4:26b is the most accurate model in the pool and qwen3:30b-a3b the fourth, yet
   they are the 5th and 2nd cheapest per correct answer. The pooled accuracy-energy Pareto front has only three
   models: llama3.2:3b (cheapest), qwen3:30b-a3b, gemma4:26b (most accurate). Every other dense model is
   dominated. One of the two MoE models is on the front in every task.
3. **Verbosity matters as much as per-token cost.** llama3.1:8b and granite4.2:8b are the same size, and granite costs
   only 15% more per output token (c_d 1.66 vs 1.45 J), but it writes twice as many tokens (240 vs 116) and spends
   2.3 times as much energy per request. phi4:14b answers SQuAD with 143 tokens on average, gemma3:12b with 8.
4. **The cheapest model depends on the task.** SQuAD costs 21–367 J per request and GSM8K 154–1,148 J. On SQuAD a 4B
   model is within 3.5 pp of the best for 31 J; on MBPP the 3B models lose 30 pp. This is the condition that the
   task-aware policy of H6 exploits (P2-7).
5. **Large dense models buy little accuracy at high cost.** qwen3:32b and gemma3:27b are 2 pp less accurate than
   gemma4:26b and spend 3.5–4 times as much per correct answer.
6. **The energy values are repeatable.** Median differences between passes are under 5%. Larger differences come from
   answers of a different length in the second pass: the change in energy correlates with the change in output tokens
   at r = 0.94–1.00 in every model. When the output length was identical (30–71% of pairs), the median difference was
   1.0–3.4%. This variation is real: the same prompt, with a different request ID, can produce a different answer.

## Grading notes

- **Format following.** The grader takes the text after the last "Answer:" line (code: the last fenced block), and
  otherwise falls back to the last line or the whole response. Failures that also lost the item range from 0.4%
  (mistral-small3.2:24b) to 12% (llama3.2:3b) of items. The same frozen rule applies to every model; these failures
  are part of each model's measured accuracy.
- **phi4:14b on SQuAD (0.680).** phi4 often answers in full sentences or paragraphs. 27 of its 64 failures have no
  "Answer:" line, so the grader scores the last line of a long answer. When it did give an "Answer:" line, it scored
  0.786. The preregistered rule (token F1 ≥ 0.5) is kept. A looser rule would raise phi4's SQuAD accuracy but would
  not move phi4 onto the Pareto front, since its E_correct on SQuAD is 539 J against 24–57 J for the front.
- **MBPP without fences.** llama3.2:3b put code in a fenced block in only 5% of answers, llama3.1:8b in 62%. Unfenced
  answers are executed as a whole, so prose around the code fails. This is a format failure under the same rule.

## Notes from the run (also in `docs/P2_RUN_NOTES.md`)

- Thinking was off for the five models that report it (granite4.2, qwen3.5, qwen3:30b-a3b, gemma4, qwen3:32b).
- ministral-3:3b and mistral-small3.2:24b add about 500 template tokens to every prompt (mean T_in 693 and 647 tokens,
  against 141–155 for the other models). This raises their prefill cost slightly; with c_d / c_p of about 31, 500
  input tokens cost about 16 output tokens.
- Ollama misreports gemma4:26b's memory size (1.37 GB); it ran 100% on the GPU (19.5 GB in use).

## Deviations

- **D1** (P2-3): models stored on the RAM disk, one at a time. No effect on measurement.
- **D2** (P2-3): benchmark block cap raised from 5 to 200 requests before the full run, after the smoke test showed that
  blocks of 0.5 s or less read about 19% low. Every block in this run lasted at least 3 s.
- No other deviations. No item, model, setting or grading rule was changed after data were seen.

## Files

| File | Contents |
|---|---|
| `runs_gpu/p2/<model>/bench_blocks.csv` | 880 blocks per model: energy, seconds, requests, tokens, response |
| `runs_gpu/p2/<model>/bench_requests.csv` | Per-request timings and token counts |
| `runs_gpu/p2/graded.csv` | Grading of every block (12,320 rows) |
| `runs_gpu/status/` | Pipeline and step logs; Ollama server log (compressed) |
| `outputs/p2/p2_5_model_task.csv` | Accuracy, E_req, E_correct, tokens, speed, latency per model and task |
| `outputs/p2/p2_5_icc.csv` | Retest ICC per model |

## Decision

The measured table is complete and repeatable. P2-6 (hypotheses H1–H4 and the measured MCDM re-run) proceeds.
