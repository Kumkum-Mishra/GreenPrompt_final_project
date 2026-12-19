# Paper 2: restructure and reframing master plan

Status: plan only, nothing executed. Written 18 Dec 2026.
Source read: "Multi-Criteria Ranking of Large Language Models for Prompt-Aware Inference Efficiency" (31 pages). It was rejected by 2–3 journals for lack of novelty.
Working rule, carried over from Paper 1: run one experiment at a time, and write a report document after each one before starting the next.

---

## 1. Diagnosis: why it keeps getting rejected

| # | Problem | Where it shows | Why a reviewer rejects it |
|---|---|---|---|
| D1 | **The method is not new.** GMES is min–max normalisation followed by an equal-weight average of four attributes. That is simple additive weighting (SAW) from the 1980s [Hwang & Yoon]. DGMES is SAW with weights that come from keyword rules. | §3.3–3.5 | Nothing on the method side is new. |
| D2 | **The evaluation is circular.** "GMES picks models with higher mean GMES than Fastest/Cheapest/Random" is true by construction. The "100% expected-priority match" in DGMES only shows that scenarios written to trigger rules do trigger them. The paper admits both points (§4.4, §5.4). | Exp 07, Exp 09 | The headline results cannot fail, so they are not evidence. |
| D3 | **"Green" with no energy and no quality.** No energy, carbon or answer quality is measured, yet the score is called "Green". | Title, §6.5, §7.6 | The paper claims a Green AI contribution and then disclaims it. |
| D4 | **The data cannot be checked.** The 770-record catalogue came from the Yupp platform, which has since shut down. Collection date, method, units and licence are not stated. Text and Coding give identical statistics and the same Top-1 model. Missing values are set to 50. | §4.2, Table 5.1 | It cannot be reproduced or verified, and it is now impossible to re-collect. |
| D5 | **The dynamic test is tiny.** It uses six hand-made scenarios and keyword detectors, and the expected output length is guessed rather than measured. | §4.5, §7.3, §7.7 | Too small to support any general claim. |
| D6 | **No comparison with routing work.** RouteLLM, FrugalGPT, AutoMix and cascades are cited but never compared against. | §2.2 | The contribution is not placed against the work it competes with. |
| D7 | **Errors in the manuscript.** In-text citation numbers do not match the reference list ([37,38] cited for MLPerf, which is listed as [35,36]; [39]–[41] cited for Orca/vLLM/AlpaServe, listed as [13]–[15]; HELM cited as [26]). §4.4 appears twice. Table 5.2 disagrees with Figure 5.2 on speed and cost. §2.6 has a garbled sentence ("the problem is that there is no LLM routing…"). An email address is missing its "@". | Throughout | Signals a careless manuscript and invites desk rejection. |
| D8 | **It contradicts the revised Paper 1.** It builds on Paper 1's Green Carbon Score and on prompts from Paper 1's old Experiment 03. The revised Paper 1 withdraws that score and the old energy values. | §6.5, §7.6, §8.7, §4.3 | Two papers by the same authors would disagree in print. |

### 1.1 What the code and data show (checked 18 Dec 2026)

Code: `backend/recommendation/` (scorer, priority_engine, feature_extractor, ranking). Old experiments: `experiments/paper2_model_recommendation/06–09`, plus `10_additional_experiments`, which is not in the paper. Catalogue: `model_data.csv` (770 rows). Git does not track it and its source is not documented. The user reports it came from the Yupp platform.

| Finding | Number | Consequence |
|---|---|---|
| Text, Coding and Vision are mostly copies of each other | 263 of 291 text models appear in coding with identical values; 84 of 85 vision rows copy text rows; Math is a third copy of coding | The "1,056 scored rows" counts the same models three times. Text and Coding give the same Top-1 because they are the same data. |
| Image category is mostly filled in | All 73 image rows lack speed, context and input cost, which are set to 50 | Image rankings rest on 2 of 5 attributes. Its Table 5.1 statistics carry little information. |
| One price outlier flattens cost | o1-pro at $150/$600 per 1M tokens; 98.6% of text models score cost efficiency ≥ 95 | The cost criterion barely affects Text or Coding rankings, so the cost-ablation result there is driven by the outlier. |
| Context is skewed | Maximum 2M tokens (Grok), text median 131K | 2M-context models win GMES largely on context. |
| Baseline rules break ties with GMES | Cheapest = max(cost, then GMES); Fastest = max(speed, then GMES) | The baselines are partly GMES themselves, which adds to the circularity. |
| The 200 evaluation prompts are synthetic | Sampled (seed 42) from `prompt_optimization_dataset.csv`: base prompts wrapped in polite templates; no reference answers; 0 Vision or Image prompts; urgency cues in 2.5% and cost cues in 0.5% | They cannot measure quality, and they barely exercise DGMES. |
| DGMES mostly follows speed | On the 200 prompts (exp05), DGMES changes the Top-1 for 100% of prompts, mostly to the fastest model (Llama 3.1 8B Turbo, 649 tps) | The "prompt-aware" weighting mostly reduces to "pick the fastest". |
| Paper text disagrees with the code | "three factors" but four are listed; "training on a frozen subset" though nothing is trained; "Top-5 accuracy" for what is Top-5 overlap | Corrections needed. |

These findings strengthen the case for reframing. They also give the legacy appendix a frank account of what the prototype's ranking actually did.

Bottom line: the current paper is a description of a working software feature. Its experiments test the arithmetic of the score, not whether the score is useful. Fixing the wording will not get it accepted. The question the paper answers has to change.

---

## 2. The reframing

### 2.1 New research question

Old question: "Can we rank models by a composite of catalogue attributes, and can prompt keywords change the weights?" The answer is yes, trivially.

New question: **When an organisation picks a language model by a multi-criteria efficiency score, does it actually get the energy-efficient model, and when does choosing a model per prompt save energy without losing accuracy?**

This turns GMES and DGMES from the contribution into the thing being tested, the same move that worked for Paper 1. The answer can come out either way, which is what makes the evidence meaningful.

### 2.2 Proposed title (to choose in §8)

- A. *Do Efficiency Scores Pick Efficient Language Models? Measured Energy, Weight Robustness and Escalation Break-Even in Multi-Criteria Model Selection*
- B. *Choosing a Language Model by Energy: Catalogue Scores, Prompt-Conditioned Selection and Cascades on Locally Served Models*

### 2.3 Contributions (each one can fail)

- **C1. Construct validity.** The first test of whether catalogue-level multi-criteria scores (SAW/GMES, TOPSIS, and single attributes such as price or size) rank models in the same order as their measured energy per request and energy per correct answer, on a validated hardware meter.
- **C2. Weight robustness.** A measure of how much of an LLM ranking comes from the arbitrary choice of weights, normalisation and method, using rank acceptability indices (SMAA-2), weight-stability intervals [O'Shea et al. 2026] and rank-reversal tests. This answers "equal weights are arbitrary" with numbers.
- **C3. An energy accounting and break-even model for model choice.** It extends Paper 1's accounting model across models:
  - energy per correct answer;
  - a **verbosity rebound** term (a model that is cheap per token can still cost more per answer because it writes longer answers);
  - a closed-form **escalation break-even** for cascades. Small-then-large saves energy only if the escalation rate q < q* = 1 − (E_small + E_check)/E_large.

  The model is tested on held-out prompts against fixed-model, rule-based (DGMES-style) and cascade policies under an accuracy guard.
- **C4. A decision procedure and reporting checklist for engineering managers.** It covers how to pick and verify a model for energy, what a catalogue score can and cannot tell you, and when to use a cascade.

### 2.4 How it stays separate from Paper 1

| | Paper 1 (revised) | Paper 2 (reframed) |
|---|---|---|
| What is varied | The prompt (compression, output control) | The model (which model, per prompt) |
| Model | Fixed: 2 models | 10–12 open models, 0.5B to 32B |
| Theory | Break-even prompt length L*, reuse N*, rebound R | Energy per correct answer, verbosity rebound across models, escalation break-even q* |
| Shared | Meter protocol (Step 0), NVML counter, statistics | Cited, not copied. Methods text is rewritten and refers to Paper 1. |

Paper 1 must be cited as "under review" or accepted. No text, figure or data from Paper 1 is reused without citation, to avoid any self-plagiarism or salami-slicing concern.

---

## 3. What to do with the Yupp catalogue

The Yupp platform has shut down, so its data cannot be verified, refreshed or properly licensed for release.

Solution:
1. **Retire it as primary data.** No main result rests on it.
2. **Replace it with two reproducible sources:**
   - **(a) A dated public catalogue snapshot.** Use the OpenRouter public models API, which gives price per token and context length, plus its endpoint statistics (throughput and latency) where available. Optionally add Artificial Analysis data with the attribution its terms require. Save the raw JSON with a SHA-256 hash and the download time. This becomes the "catalogue" a manager would actually use.
   - **(b) Our own measured catalogue.** The same attributes (tokens/s, time to first token, context, cost) plus energy and accuracy, measured on our GPU for the open models.
3. **Disclose the legacy data in one appendix paragraph.** State that the earlier prototype used a third-party catalogue that is no longer available, and that none of the paper's results depend on it. If the old CSV is kept on disk, re-run the old Experiments 06–09 once, only to correct the numbers and document the Text/Coding duplication (Appendix). It is not released unless its terms allow.

---

## 4. Experiments (in order, one at a time, each with a report)

GPU: one rented A100 40GB, the same class as Paper 1, with Ollama, temperature 0, fixed seed.
Model pool rule: a model enters the pool only if it is both (a) listed with price, throughput and latency in the public catalogue snapshot (hosted versions on OpenRouter) and (b) runnable locally in Ollama. This overlap is what makes C1 testable: the same models have a catalogue rank and a measured rank. The legacy Yupp catalogue is mostly closed API models (Claude, Grok, o1-pro), which can never be metered, so it cannot support this test.
Model pool (open weights, q4, all fit in 40 GB): Qwen2.5 0.5B, 1.5B, 3B, 7B, 14B, 32B; Llama 3.2 1B and 3B; Llama 3.1 8B; Mistral 7B; Gemma 2 2B and 9B. The final list is frozen in the preregistration. Llama 3.2 3B and Mistral 7B overlap with Paper 1 and serve as a replication check.
Tasks, all with objective scoring: GSM8K (math), MMLU subset (knowledge, short answer), SQuAD-style QA (reading), MBPP (code, run in a sandbox). There are 200 items per task, drawn fresh, with no reuse of Paper 1's old Experiment 03 prompts.

| ID | Experiment | GPU | Answers | Output |
|---|---|---|---|---|
| **P2-0** | **Legacy audit (no GPU).** Re-run old Exps 06–09 on the Yupp CSV with duplicate rows removed (one row per model). Fix the Table 5.2/Figure 5.2 mismatch. Reuse `10_additional_experiments` (200-prompt DGMES, 286-vector weight lattice, missing-value fills). Show how much of the ranking comes from the o1-pro price outlier and the 2M-context models. | No | D4, D7 | Report and corrected numbers for the appendix |
| **P2-1** | **Public catalogue snapshot (no GPU).** Download OpenRouter (and optionally Artificial Analysis) data, freeze it with a hash, and document units and coverage. | No | D4 | `catalogue_snapshot_YYYYMMDD.json` and report |
| **P2-2** | **Weight robustness (no GPU).** On the snapshot, compute SMAA-2 rank acceptability, weight-stability intervals, normalisation variants (min–max, log-min–max, rank, vector, z), method variants (SAW, TOPSIS, VIKOR), and rank reversal when one model is added or removed. This includes the outlier effect seen in the legacy data (one extreme price or context value reorders everything under min–max). | No | C2 | Tables and rank-acceptability figure |
| **P2-3** | **Meter validation (Step 0) on the new card.** Reuse `g0_validate.py`. | Yes, about 1 h | Measurement validity | Pass/fail report |
| **P2-4** | **Per-model energy calibration.** Use the Paper 1 E1 method with a reduced grid (5 input lengths × 4 output caps × 2 texts) for each model: c_p, c_d, e0, time to first token, tokens/s. | Yes, about 8–12 h | C3 inputs, measured catalogue | Coefficients by model size |
| **P2-5** | **Task benchmark.** Run every model on every task item (12 × 800). Record accuracy, output tokens, energy per request and energy per correct answer. Split items into calibration and test halves by a frozen seed. | Yes, about 15–20 h | C1, C3 (verbosity) | Long table, figures |
| **P2-6** | **Construct validity (no GPU).** Compute Kendall τ with bootstrap CIs between catalogue rankings (GMES/SAW, TOPSIS, price, size, public throughput) and measured rankings (energy per request, energy per correct answer). Also test whether public price per token predicts measured J/token. | No | C1, H1–H3 | Headline result |
| **P2-7** | **Selection policies on held-out items (preregistered).** Policies: always-largest, always-smallest, always-GMES-best, DGMES-style keyword weighting, task-aware smallest-adequate (fit on calibration half), cascade small→large with a self-check trigger, and an oracle upper bound. Outcomes: energy and accuracy with the −5 pp guard on the lower CI bound. Compare observed escalation rates with q*. | Small top-up only if the cascade check needs extra runs; otherwise reuse P2-5 outputs | C3, C4, H4–H6 | Decision-rule result |

Total GPU time is about 25–35 h on one A100. At typical vast.ai prices that is roughly 40–80 USD; check the live price when renting. A preregistration with SHA-256 hashes of the analysis scripts is frozen before P2-5, as in Paper 1.

### Draft hypotheses (frozen before P2-5)

- **H1.** Catalogue composite scores (GMES/SAW) rank models in the same order as measured energy per correct answer (τ > 0.5, CI excludes 0). This is expected to be only partly supported.
- **H2.** Public price per token is positively related to measured energy per token across models.
- **H3.** Ranking by energy per request and ranking by energy per correct answer differ, because of verbosity and accuracy.
- **H4.** Per-token decode energy rises with model size, but energy per correct answer is not monotone in size.
- **H5.** A cascade saves energy only when the observed escalation rate is below q*. q* predicts the sign of the saving on held-out items.
- **H6.** A task-aware smallest-adequate policy saves energy against always-largest while passing the accuracy guard. A keyword-weighted DGMES policy does not do better than this simple rule.

---

## 5. New manuscript structure

1. **Introduction.** The selection problem, the managerial stakes, contributions C1–C4 tied to literature strands, and a table of contributions (as in Paper 1).
2. **Background and model:**
   - 2.1 LLM evaluation and routing (RouteLLM, FrugalGPT, AutoMix, cascades);
   - 2.2 MCDM and weight robustness (SAW, TOPSIS, SMAA, weight-stability intervals);
   - 2.3 Energy of inference and measurement boundaries;
   - 2.4 Accounting model across models: energy per correct answer, verbosity rebound, escalation break-even q*;
   - 2.5 Hypotheses table.
3. **Method:**
   - 3.1 Origin: the earlier prototype, the Yupp catalogue and why it was replaced;
   - 3.2 Catalogue snapshot;
   - 3.3 Platform and meter (cite Paper 1);
   - 3.4 Models and tasks;
   - 3.5 Policies;
   - 3.6 Preregistration and statistics.
4. **Results:**
   - 4.1 Meter;
   - 4.2 Weight robustness;
   - 4.3 Energy coefficients by model;
   - 4.4 Construct validity;
   - 4.5 Verbosity and energy per correct answer;
   - 4.6 Selection policies and cascade break-even.
5. **Discussion:**
   - 5.1 Theory;
   - 5.2 Implications for managers (decision procedure table, checklist);
   - 5.3 Limitations.
6. **Conclusion.**
7. **Appendices:** legacy catalogue audit and corrected old results, prompt templates, full per-model tables, carbon conversion.

The main text should be about 7,000–8,000 words. The current version is about 15,000 words with heavy repetition, such as "not quality, not energy" stated more than 10 times.

---

## 6. Writing fixes, whatever framing is chosen

- Renumber all citations so every reference is cited and matches its number. Use the build-script approach from Paper 1, which numbers citations automatically.
- Remove the duplicate §4.4. Make Table 5.2 agree with Figure 5.2, and regenerate both from one CSV.
- Remove all dependence on the Green Carbon Score and on Paper 1's withdrawn energy values (§6.5, §7.6, §8.7).
- Rewrite the data availability statement to point to the frozen snapshot, our measurements and the scripts.
- Front matter: fix the missing "@" in an email address. Make the author order agree with the contributions statement, which currently credits the first-listed author with less than the second.
- Consider dropping "Green" from the score names unless the score is shown to track measured energy. The names should follow the evidence.

---

## 7. Target journals (decide before writing)

Paper 1 is at the Engineering Management Journal. To avoid splitting the same contribution, Paper 2 should go to a different journal with a different emphasis:

| Journal | Fit |
|---|---|
| Sustainable Computing: Informatics and Systems (Elsevier) | Energy measurement plus selection; good fit |
| Future Generation Computer Systems (Elsevier) | Systems and energy-efficient LLMs (cites Jareño 2026) |
| Expert Systems with Applications / Decision Support Systems | If the MCDM and weight-robustness part leads |
| IEEE Transactions on Engineering Management | If the managerial decision procedure leads; competes in style with Paper 1 |

---

## 8. Decisions needed from you

1. **Framing.** Go with the measured reframing (§2, recommended), or only a no-GPU MCDM-rigour version (P2-0 to P2-2 and P2-6 on public data only)? The no-GPU version is cheaper but likely still too thin on novelty.
2. **GPU.** Rent one A100 again for about 25–35 h?
3. **Score names.** Keep the GMES/DGMES names as the scores under test, or rename them neutrally?
4. **Target journal** (§7).
5. **Legacy Yupp CSV.** Is it still on disk, and do we know its terms of use?
6. **Title** (§2.2).

---

## 9. Order of execution after approval

P2-0 → P2-1 → P2-2 (no GPU; can start at once) → preregistration → P2-3 → P2-4 → P2-5 (GPU) → P2-6 → P2-7 → figures → manuscript and build script → final checks (citations, numbering, every number traced to a CSV).
