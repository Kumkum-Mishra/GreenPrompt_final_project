# Legacy re-analysis report: the leftover checks on the round 1–2 runs (R1.3, R2.3, R2.4, R2.5)

Date: 17 Dec 2026. No new runs: these checks read the saved logs of the old experiments. Scripts: `legacy/r23_r24_prompts_and_pilot.py`, `legacy/r25_exp2_reanalysis.py`. Outputs: `runs_legacy/r23_r24/`, `runs_legacy/r25/`.

Old energy values are not reused as measurements anywhere here (they were CodeCarbon process-mode values; see R2.2). These checks are about prompts, outputs, accuracy and statistics.

---

## 1. R2.3: what the deployed pipeline did to the prompts

### 1.1 Token counts of the 30 gold prompts under all four methods (Exp 6)

Mean per prompt (n = 30). The Llama-3.2 counts are identical to cl100k_base on these short English prompts; Llama 3's tokenizer extends cl100k's merges.

| Method | Characters | cl100k_base tokens | Longer than original | Shorter than original |
|---|---|---|---|---|
| Original | 73.2 | 18.2 | – | – |
| Simple filler stripping | 70.2 | 17.6 | 0 | 5 |
| LLMLingua-2 | 45.9 | 9.9 | 0 | 30 |
| **CAPEF (deployed pipeline)** | **134.5** | **33.5 (+84%)** | **26** | 3 |

The increase holds for every task type (classification 15 → 33, coding 16 → 34, QA 18 → 32, reasoning 19 → 38, summarisation 26 → 28 tokens).

### 1.2 The pipeline adds text of its own: confirmed, not denied

Reviewer 2 asked us to "confirm the pipeline adds no text of its own". It does:
- **All 30 CAPEF prompts contain at least one sentence that is not in the original** (median 11 added words, range 1–18).
- The added sentences are the output-constraint suffixes of the rule engine (`backend/optimizer/constraint_rules.py`, enabled by `ENABLE_CONSTRAINT_RULES=true`).

| Added sentence | Gold-30 prompts | GSM8K prompts (of 50) |
|---|---|---|
| "Be direct; no preamble." | 14 | 38 |
| "No fluff." | 14 | 38 |
| "Respond in at most 60 words." | 13 | 40 |
| "No preamble." | 6 | – |
| "Answer in at most 100 words." | 4 | 3 |
| "Use at most 5 short bullet points." | 4 | 3 |
| "Use simple language a beginner can understand." | 4 | – |
| "Return code only; no prose explanation." | 4 | – |

This is the undisclosed constraint engine that the response letter must admit. It explains Reviewer 2's observation that CAPEF lengthened the downstream prompts by 35–74%: the extra tokens are these suffixes, not the rewriter. Example pairs for the appendix are in `runs_legacy/r23_r24/example_pairs.md`; per-prompt added text is in `added_text.csv`.

### 1.3 Pilot prompts (GSM8K, HumanEval) and the 128-token limit

| Benchmark | n | Original tokens (cl100k) | CAPEF tokens | CAPEF longer | Over the rewriter's 128-token input limit | CAPEF changed the text |
|---|---|---|---|---|---|---|
| GSM8K | 50 | 56.7 | 73.1 | 50 of 50 | 0 | yes: constraint suffixes added to all 50 |
| HumanEval | 20 | 118.9 | 118.0 | 0 | **11 of 20** | **no**: only 1–3 characters of leading and trailing whitespace were stripped |

**How HumanEval prompts over 128 tokens were handled:** the pipeline did not rewrite *any* HumanEval prompt, long or short. Its output equals the input with surrounding whitespace removed: a leading newline and the final newline after the docstring, 1–3 characters. So the HumanEval "CAPEF vs original" comparison is not a rewriting test. It measures how sensitive the models are to a stripped trailing newline, which changed 95–100% of the outputs even at temperature 0.

### 1.4 Output caps: how often answers were cut off

`num_predict` was 64 in Exp 6 and 256 in the pilot (the "no restriction on output tokens" sentence in §4.5 and §4.7 was wrong and is corrected). Share of outputs that hit the cap:

| Study | Model | Original | CAPEF | LLMLingua-2 | Filler strip |
|---|---|---|---|---|---|
| Exp 6 gold-30 (cap 64) | llama3.2 | 0.04 | 0.19 | 0.37 | 0.07 |
| | mistral | 0.11 | 0.26 | 0.43 | 0.10 |
| | llama2 | 0.13 | 0.17 | 0.37 | 0.10 |
| Pilot GSM8K (cap 256) | llama3.2 | 0.10 | 0.00 | – | – |
| | mistral | **0.32** | 0.02 | – | – |
| | llama2 | 0.10 | 0.00 | – | – |
| Pilot HumanEval (cap 256) | llama3.2 | 0.30 | 0.35 | – | – |
| | mistral | 0.60 | 0.40 | – | – |
| | llama2 | **0.95** | 0.70 | – | – |

---

## 2. R2.4: the public-benchmark pilot

### 2.1 Mistral's GSM8K result: energy and accuracy together

| Model | Accuracy original → CAPEF | McNemar (exact) | Mean output tokens original → CAPEF | Cap-hit original → CAPEF |
|---|---|---|---|---|
| llama3.2 | 0.64 → 0.70 | p = 0.61 (6 vs 9 discordant) | 169 → 77 | 0.10 → 0.00 |
| **mistral** | **0.42 → 0.22** | **p = 0.031** (14 vs 4) | 204 → 64 | 0.32 → 0.02 |
| llama2 | 0.08 → 0.10 | p = 1.0 (3 vs 4) | 179 → 57 | 0.10 → 0.00 |

Mistral's lower energy in the pilot came from the "Respond in at most 60 words" suffix. It cut its reasoning from 204 to 64 tokens, and its accuracy fell by 20 points (significant). This is output control without a task match, exactly the trade-off H5 now tests properly as I4 in E4. The paper reports energy and accuracy together wherever either appears, including the abstract and the decision table.

### 2.2 HumanEval: the harness was faulty; corrected pass rates

**The fault.** The old harness built `prompt + trim_completion(output)`, assuming the model continues the function body. All three are chat models: they answer with prose plus a complete function inside a ```python fence. `trim_completion` cut the reply at the first `\ndef `, which removed the function and left only prose, a syntax error. Mistral's fenced, correct solutions were therefore all scored as failures.

**The fix** (`r23_r24_prompts_and_pilot.py`). If the reply contains a function with the entry-point name (fenced or bare), run that function plus the prompt's imports against the official `check()`. Otherwise fall back to the old continuation method. The tests ran in a fresh temporary folder with `python -I` and a 10 s timeout. No completion was regenerated: these are the saved outputs.

| Model | Old harness, original / CAPEF | **Fixed harness, original / CAPEF** | Replies with a code fence | Cap-hit (256) original / CAPEF |
|---|---|---|---|---|
| llama3.2 | 0.35 / 0.35 | **0.65 / 0.70** | 35% / 45% | 0.30 / 0.35 |
| mistral | 0.00 / 0.00 | **0.30 / 0.45** | 100% / 100% | 0.60 / 0.40 |
| llama2 | 0.00 / 0.00 | **0.10 / 0.10** | 45% / 50% | 0.95 / 0.70 |

- Mistral's corrected 0.30–0.45 is in line with its published pass@1 of about 30%, as Reviewer 2 expected.
- Of the replies that still fail, the 256-token cap cut off 81% (llama2), 52% (mistral) and 31% (llama3.2).
- McNemar on the fixed scores, original vs CAPEF: llama3.2 p = 1.0 (0 vs 1), mistral p = 0.375 (1 vs 4), llama2 p = 1.0 (1 vs 1). No difference, as expected, because the two prompts differ only by whitespace (§1.3).

**Decision (unchanged from the plan):** HumanEval is dropped from the evidence. The letter states the harness fault, gives the corrected numbers above, and explains that the comparison never tested rewriting.

### 2.3 Both llama3.2 CAPEF runs

The pilot has two complete llama3.2 CAPEF runs. Outputs, token counts and correctness are identical in both (GSM8K 0.70 and 0.70; HumanEval 0.35 and 0.35 under the old harness). Only timing differs: mean latency on HumanEval was 440 s in the first run and 38 s in the second, a sign of host contention during the first run. Both are now reported (`pilot_accuracy_copies.csv`). Timing from these runs is not used as evidence.

### 2.4 Run order and model loading

From `round2_public_benchmark.py`:
- For each model (llama3.2, then mistral, then llama2), all *original* prompts ran as one CodeCarbon batch, then all *CAPEF* prompts as a second batch.
- There was no warm-up request. Ollama loads a model on its first request, so **model loading fell inside the first (original) batch of each model**, inflating the original condition.
- Tracking mode was `process`, which measures the Python client, not the Ollama server (R2.2).

All three facts go into the letter. None of this energy is used in the new paper; E4 randomises condition order within each item, warms up before every block, and uses the GPU board counter.

---

## 3. R1.3 and R2.5: the old Experiment 2 statistics (40 rows = 20 prompts × 2 backends)

The measured rows are 20 prompts, each rewritten by two backends: FLAN-T5 in-process, and a local LLM through Ollama. The outcome is the *rewriting* energy, measured in CodeCarbon process mode, so these energies inherit the R2.2 boundary problem (§3.5). This section answers the statistical questions only. The new evidence for H2 is E2 (300 prompts, GPU meter).

### 3.1 The correlation between the two predictors (R1.3, R2.5)

r(token count, GCS) = **0.756** (Spearman, the ranks used in the tests) and 0.879 (Pearson). Both go into the paper.

### 3.2 Why Williams and Steiger disagreed: a bug in our Steiger code

| Test on the n = 40 Spearman values | Statistic | p |
|---|---|---|
| Williams t (df 37) | 1.39 | 0.171 |
| Steiger (1980) Z, correct | 1.36 | 0.173 |
| Meng, Rosenthal and Rubin (1992) Z | 1.36 | 0.174 |
| *Round-2 code (reported in R2)* | *2.14* | *0.032* |

Reviewer 1 was right that the two tests should nearly agree and that one input was wrong. The round-2 function (`revision_2/.../round2_final_gcs_and_leakage.py`, `steiger_z`) used the determinant of the correlation matrix in place of Steiger's covariance term, inside a Meng-style (1 − r23) denominator. That shrinks the denominator and inflates Z. Rerunning the buggy formula reproduces 2.14 and 0.032 exactly. With the correct formula all three parametric tests agree, p ≈ 0.17. As both reviewers note, they assume Pearson correlations, so they move to the appendix and the bootstrap below is primary.

### 3.3 Prompt-clustered bootstrap (primary; R2.5)

The bootstrap resamples prompts and keeps both backend rows of a prompt together (10,000 resamples, seed 42).

| | Point | 95% CI |
|---|---|---|
| ρ(tokens, energy) | 0.453 | 0.236–0.622 |
| ρ(GCS, energy) | 0.311 | 0.056–0.533 |
| Δρ = tokens − GCS | 0.143 | **0.014–0.293** (two-sided p = 0.031) |

The round-2 row-level bootstrap treated the 40 rows as independent and gave a CI of −0.065 to 0.353. Resampling at the prompt level, as Reviewer 2 asked, keeps each prompt's two backend rows together. These rows move in step, so their dependence no longer inflates the variance, and the interval excludes zero: **on this data, token count tracks rewriting energy better than GCS.** With only 20 prompts we state it as a small-sample result.

### 3.4 Within each backend (R2.5)

| Backend | n | ρ(tokens, energy) | ρ(GCS, energy) | ρ(time, energy) | Mean power (W) |
|---|---|---|---|---|---|
| FLAN-T5 (in-process) | 20 | 0.79 (0.46–0.94) | 0.57 (0.20–0.80) | 0.57 | 13.9 (5.4–17.9) |
| Local LLM (Ollama) | 20 | 0.60 (0.17–0.88) | 0.34 (−0.19 to 0.75) | **0.81** | **8.5** (5.3–11.4) |

Token count beats GCS within both backends. For the Ollama backend, energy tracks elapsed time (ρ = 0.81), and mean power, 8.5 W, is *below* the 10.66 W idle rate. This independently confirms Reviewer 2's comment 2 diagnosis: process mode measured the Python client, not the Ollama server. Figure 5.2 mixed these two boundaries, so Experiment 2's energies are not comparable across backends either.

### 3.5 Split-half weight refit, split by prompt (R2.5)

**What was wrong before:**
- The round-2 halves were split by *row*: 15 prompts in A, 15 in B, 10 prompts in both, so the halves were not independent.
- The "refit" whose held-out ρ stayed at 0.371 only searched one global scale per weight family. A global multiplier cannot change a Spearman correlation, so it returned the published GCS by construction. That is why ρ on half B was unchanged (Reviewer 2's question).
- The per-type coordinate search reached 0.389 on the same leaky split.

**Redone by prompt** (10 prompts to fit, 10 held out; the same coordinate search over weights 0.5–2.0 for types with at least 2 rows):

| Held-out ρ with energy | Seed-42 split | Median over 1,000 random prompt splits |
|---|---|---|
| Token count | 0.377 | 0.438 |
| GCS, published weights | 0.148 | 0.299 |
| GCS, refitted weights | 0.208 | 0.293 |
| Share of splits where the refit beats token count | – | **9.7%** |
| Share of splits where the refit beats the published weights | – | 50.5% |

The refitted weights for the seed-42 split are in `runs_legacy/r25/refit_weights_seed42_prompt_split.csv`. For example, Zero-shot 1.0 → 0.7, Reasoning 1.6 → 0.9, Summarization 1.1 → 1.4. They move in no consistent direction. Refitting the weights on half the prompts does no better than the published weights (a coin flip, 50.5%) and loses to plain token count in 90% of splits. This closes Reviewer 1's comment 2 argument with a clean split.

### 3.6 How this fits with E2

Old Experiment 2 measured *rewriting* energy, which scales with the input the rewriter reads, so token count wins and the weights add noise. E2 measured *inference* energy on the target model, which scales with output length. There, GCS ranks slightly better than input tokens (ρ +0.11), because its style weights happen to point toward long-answer styles. But both are far below output length (6–8% vs 99.9% of variance). The two results agree on the conclusion: GCS adds no usable information about energy beyond what tokens, and above all output tokens, carry.

---

## 4. Status of the reviewer items covered here

| Comment | Request | Answer and file |
|---|---|---|
| R1.3 | Report r(tokens, GCS); recheck Williams and Steiger; bootstrap primary | r = 0.756; Steiger bug found and fixed (p 0.032 → 0.173); prompt-clustered bootstrap Δρ 0.143 (0.014–0.293) (§3.1–3.3) |
| R2.3 | cl100k_base counts for the 30 gold prompts under all four methods | §1.1, `gold30_token_counts.csv` |
| R2.3 | Example pairs; confirm the pipeline adds no text | It does add text: constraint suffixes on all 30 (§1.2); `example_pairs.md`, `added_text.csv` |
| R2.3 | GSM8K and HumanEval token counts; prompts over 128 tokens | §1.3: 11 of 20 HumanEval prompts exceed 128; no HumanEval prompt was rewritten, only whitespace-stripped |
| R2.3 | "No restriction" vs `num_predict` 64; cap rates | §1.4 |
| R2.4 | Mistral energy and accuracy together; McNemar | §2.1: 0.42 → 0.22, p = 0.031, caused by the 60-word suffix |
| R2.4 | HumanEval 0/20: check for harness faults | §2.2: fault confirmed (the trimmer cut off the fenced function); corrected pass rates 0.30–0.45 for mistral |
| R2.4 | Cap-hit rate for GSM8K | §1.4, §2.1 |
| R2.4 | Report both llama3.2 CAPEF runs | §2.3 |
| R2.4 | Run order; model loading inside the measurement | §2.4: original first, no warm-up, loading inside the original batch |
| R2.5 | Prompt-level bootstrap, within-backend, split by prompt, refitted weights, why 0.371 was unchanged | §3.3–3.5 |
| R2.5 | "Uniform weights" row duplicates token count | By construction (Spearman is invariant to a constant multiplier); the row is removed |

With this report, every reviewer comment that needs evidence is answered except those waiting for E4 (R1.4, R1.5, R1.6 and the R3 theory test).
