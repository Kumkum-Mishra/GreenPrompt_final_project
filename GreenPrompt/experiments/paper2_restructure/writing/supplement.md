Reproducibility bundle provided to reviewers: Paper2_reproducibility_bundle.zip, SHA-256 [[BUNDLE_SHA]]. Its README lists the contents and the commands that reproduce every table and figure, and MANIFEST.sha256 lists the hash of every file.

# Appendix A. Audit of the earlier catalogue and ranking robustness

## A.1 The earlier catalogue

The earlier version of this work scored models from a catalogue of 770 category records (SHA-256 1246f048…0473) obtained from a third-party model platform that has since shut down. The platform's collection date and method were not recorded. An independent re-implementation of the parsing, min–max normalisation (within each category; missing values set to 50; constant criteria set to 100), cost-efficiency transform, GMES and the production tie-break reproduced the published GMES values exactly (maximum difference 0.00) in all six category pools. The audit then examined duplication, missing values, the effective weight of each criterion and the sensitivity of the ranking.

CAPTION Table A1: Duplication between categories of the earlier catalogue
| Category pair | Model names shared | Records fully identical |
|---|---|---|
| Text–Coding | 263 (of 291 and 286) | 263 |
| Text–Vision | 84 (of 85) | 84 |
| Coding–Vision | 84 | 84 |
| Any pair with Search or Image | 0 | 0 |

The 770 records contain 422 distinct models; the "1,056 scored rows" of the earlier manuscript counted 286 Math rows that copied the Coding category. Text, Coding and Vision are effectively one pool of 314 distinct models. All 73 Image records lacked speed, context and input price, so Image scores rested on latency and output price.

CAPTION Table A2: Effective weights of the four criteria under nominally equal weights (share of the summed standard deviations of the min–max scores)
| Category | Speed | Latency | Context | Cost efficiency | Models with cost efficiency ≥ 95 |
|---|---|---|---|---|---|
| Text | 0.25 | 0.21 | 0.42 | 0.13 | 98.6% |
| Coding | 0.25 | 0.21 | 0.41 | 0.13 | 99.0% |
| Vision | 0.22 | 0.18 | 0.32 | 0.28 | 27.1% |
| Image | 0.00 | 0.75 | 0.00 | 0.25 | 0% |
| Search | 0.17 | 0.26 | 0.27 | 0.30 | 31.4% |

One extreme price (US$150 and US$600 per million input and output tokens) pushed 98.6% of Text models to a cost score of 95 or more, and a few 2M-token models stretched the context scale, so the "equal-weight" score was in effect led by context in Text and Coding and by latency in Image.

CAPTION Table A3: Sensitivity of the earlier rankings to outliers and normalisation
| Category | Variant | New top model | Top-5 models kept (of 5) | Spearman ρ with original |
|---|---|---|---|---|
| Text | Drop the most expensive model (ranked 291 of 291) | Grok 4.1 Fast Non-Reasoning | 5 | 0.950 |
| Text | Drop top 1% of prices | Grok 4.1 Fast Non-Reasoning | 5 | 0.843 |
| Text | Drop 2M-context models | Gemini 2.5 Flash Lite | 0 | 0.950 |
| Text | Log, then min–max | Nemotron 3 Nano (Thinking) | 1 | 0.806 |
| Text | Percentile rank | Nemotron 3 Nano (Thinking) | 1 | 0.755 |
| Coding | Percentile rank | GPT-4.1 nano | 1 | 0.738 |
| Vision | Drop 2M-context models | Gemini 2.5 Flash Lite | 2 | 0.955 |
| Vision | Percentile rank | GPT-4.1 nano | 4 | 0.870 |
| Search | Log, then min–max | Gemini 2.0 Flash Online | 5 | 0.896 |

The Text and Coding top model changed under every variant, and removing the last-ranked model changed the recommended model (rank reversal). In the earlier prototype's own records, DGMES changed the top model on all 200 evaluation prompts, almost always to the fastest model; only six distinct weight vectors occurred, and urgency and cost cues appeared in 2.5% and 0.5% of prompts.

## A.2 Method dependence and weight robustness on the earlier catalogue

The same five methods used in Section 4.6 of the main text were applied to the earlier catalogue with equal weights: SAW with min–max normalisation (the GMES form), SAW with log-then-min–max normalisation, SAW with percentile ranks, TOPSIS and VIKOR. SMAA-2 used 10,000 weight vectors drawn uniformly from the simplex (seed 42).

CAPTION Table A4: Winners of five methods with equal weights on the earlier catalogue
| Category | SAW min–max (GMES) | SAW log | SAW rank | TOPSIS | VIKOR |
|---|---|---|---|---|---|
| Text | Grok 4.20 Beta Non-reasoning | Nemotron 3 Nano (Thinking) | Nemotron 3 Nano (Thinking) | Llama 3.1 8B Turbo | Gemini 2.5 Flash Lite |
| Vision | Grok 4.1 Fast Non-Reasoning | Grok 4.1 Fast Non-Reasoning | GPT-4.1 nano | Grok 4.20 Beta Non-reasoning | Grok 4.20 Beta Non-reasoning |
| Search | Grok 4 Fast Reasoning Online | Gemini 2.0 Flash Online | Gemini 2.5 Flash Lite Online | Compound Beta Mini | Gemini 2.5 Flash Lite Online |

CAPTION Table A5: SMAA-2 rank acceptability of the equal-weight winner (b^{1}) on the earlier catalogue
| Category | Method | Models with any chance of rank 1 | Equal-weight winner (b^{1}) | Most frequent rank-1 model (b^{1}) |
|---|---|---|---|---|
| Text | GMES | 3 | Grok 4.20 Beta (0.42) | Llama 3.1 8B Turbo (0.46) |
| Text | VIKOR | 5 | Gemini 2.5 Flash Lite (0.04) | Grok 4.20 Beta (0.46) |
| Vision | GMES | 5 | Grok 4.1 Fast (0.34) | Gemini 2.5 Flash Lite (0.46) |
| Vision | TOPSIS | 8 | Grok 4.20 Beta (0.27) | Gemini 2.5 Flash Lite (0.46) |
| Search | VIKOR | 5 | Gemini 2.5 Flash Lite Online (0.04) | Grok 4 Fast (0.52) |

CAPTION Table A6: Weight-stability intervals of the GMES winner in the Text category (base weight 0.25 each)
| Criterion | Interval of its weight that keeps the winner |
|---|---|
| Speed | 0.05–0.29 |
| Latency | 0.00–0.94 |
| Context | 0.22–1.00 |
| Price | 0.00–0.70 |

Raising the speed weight from 0.25 to 0.29, or lowering the context weight from 0.25 to 0.22, changed the recommended model. Kendall τ between the five methods' full rankings in the Text category ranged from 0.39 to 0.87.

## A.3 Measured inputs including energy per correct answer (decision analysis)

Tables A7–A9 report the preregistered analysis with six measured criteria. Because energy per correct answer is one of the inputs, these results describe a decision-maker's choice when energy is an explicit criterion; they are not evidence that measured inputs identify energy-efficient models. Appendix F repeats the analysis with energy excluded from the inputs.

CAPTION Table A7: SMAA-2 acceptability of gemma4:26b under each method, six measured criteria
[[TABLE:smaa]]

CAPTION Table A8: Weight-stability intervals of gemma4:26b with measured criteria (SAW min–max, base weight 1/6 each)
[[TABLE:stability]]

CAPTION Table A9: Kendall τ between the full rankings of the five methods, measured criteria
[[TABLE:methodtau]]

# Appendix B. Per-model and per-task results

CAPTION Table B1: Accuracy, energy and answer length by model and task (200 items per cell)
[[TABLE:modeltask]]

CAPTION Table B2: Retest repeatability (80 items measured twice per model)
[[TABLE:icc]]

# Appendix C. Grading rules and format compliance

CAPTION Table C1: Grading rules (identical for all models)
| Task | Source and split | Output cap (tokens) | Extraction | Correct if |
|---|---|---|---|---|
| GSM8K | openai/gsm8k, main, test | 1,024 | Text after the last "Answer:" line; otherwise the last line | Final number equals the reference number |
| MMLU | cais/mmlu, all, test | 512 | As GSM8K | Letter equals the reference letter |
| SQuAD | rajpurkar/squad v1.1, validation (at most 5 questions per article; 48 articles) | 256 | As GSM8K | Token F1 ≥ 0.5 against any reference answer |
| MBPP | google-research-datasets/mbpp, sanitized, test | 768 | Last fenced Python block; otherwise the whole response | All test assertions pass in an isolated process within 10 s |

Items were sampled once with seed 42 and frozen (SHA-256 21c119ad…9b26). GSM8K and SQuAD questions used in the companion study were excluded (196 questions). The MBPP harness passes all 200 reference solutions and fails empty answers. Generated code was executed only on the disposable GPU instance.

CAPTION Table C2: Format compliance on the 800 benchmark items (first pass)
[[TABLE:format]]

phi4:14b often answered SQuAD questions in full paragraphs: 27 of its 64 SQuAD failures had no "Answer:" line, so the grader scored the last line of a long answer; when it gave an "Answer:" line its SQuAD accuracy was 0.786. A looser rule would raise its SQuAD accuracy but would not move it onto the Pareto front, since its SQuAD energy per correct answer was 539 J against 24–57 J for the models on the front. On MBPP, llama3.2:3b placed code in a fenced block in 5% of answers and llama3.1:8b in 62%; unfenced answers were executed as a whole, so surrounding prose failed. ministral-3:3b and mistral-small3.2:24b add about 500 template tokens to every prompt (mean input 693 and 647 tokens against 141–155 for the other models); this cost is real for a user and is included in every energy value.

## C.1 Bound on the effect of the format rules (exploratory, added in revision)

Table C3 counts every first-pass answer that broke the format rule as correct, which is the most a lenient grader could award. Pooled energy per correct answer equals mean energy per request divided by accuracy, so the bound is exact. Accuracy rose by up to 12 pp and the accuracy ranking changed (Kendall τ = 0.72 between strict and lenient rankings), but the ranking by energy per correct answer was nearly unchanged (τ = 0.98), the accuracy–energy Pareto front (llama3.2:3b, qwen3:30b-a3b, gemma4:26b) and the smallest-adequate choice (qwen3:30b-a3b) were the same, and the spread in energy per correct answer widened from 7.4- to 8.6-fold.

CAPTION Table C3: Accuracy and energy per correct answer under the strict rules and under the lenient upper bound, sorted by strict energy per correct answer
[[TABLE:lenient]]

# Appendix D. Exploratory analyses

The analyses below were not preregistered, except the two-cheapest cascade, which was declared as exploratory in the analysis addendum before any data. None of them changes a preregistered verdict.

CAPTION Table D1: Exploratory analyses
| Analysis | Result |
|---|---|
| Model-level inference for H1, H1b and H3 | See Table D3 |
| Multi-criteria analysis with energy excluded from the inputs | See Appendix F |
| Bound on the effect of the format rules | See Table C3 |
| H4a without gemma4:26b (least precise c_{d}) | ρ = 0.96 (0.94 with all 14 models) |
| Total instead of active parameters vs c_{d} | ρ = 0.50 |
| Input price vs c_{p} | ρ = 0.20 |
| Output price vs E_{correct} | ρ = 0.08 |
| Refit of Equation (1) on the 800 benchmark blocks per model | c_{d} within 5% of the calibration value for 13 of 14 models (R^{2} ≥ 0.997); gemma4:26b 0.85 J, inside its calibration CI |
| Retest: change in energy vs change in output tokens | r = 0.94–1.00 in every model; median difference 1.0–3.4% when the output length was identical |
| Adequacy margins of 1–3 pp in the task-aware policy | qwen3:32b chosen for MMLU; accuracy −0.8 to −2.0 pp; about 80% more energy than always-large |

CAPTION Table D2: Cascades by task on the test half; q^{*} is computed from calibration-half energies (Equation 3)
[[TABLE:cascade]]

CAPTION Table D3: Model-level inference for the rank-correlation hypotheses (added in revision). The preregistered intervals resample items and describe measurement uncertainty for the 14 models; the model-level interval resamples models (2,000 resamples) and the permutation test permutes scores across models (10,000 permutations, one-sided)
[[TABLE:modellevel]]

# Appendix E. Prompt templates

Every model received the same prompt for each item through the Ollama generate interface, with no system prompt added by the authors; each model's served chat template was applied as shipped. The templates are given below; braces mark the fields filled from each item.

@CODE GSM8K: Solve the following math problem.\n\n{question}\n\nGive the final answer on the last line in the form "Answer: <number>".
@CODE MMLU: Answer the following multiple-choice question.\n\n{question}\n\nA. {a}\nB. {b}\nC. {c}\nD. {d}\n\nGive the final answer on the last line in the form "Answer: <letter>".
@CODE SQuAD: Read the passage and answer the question.\n\nPassage: {context}\n\nQuestion: {question}\n\nGive the final answer on the last line in the form "Answer: <short answer from the passage>".
@CODE MBPP: Write a Python function for the following task.\n\n{task}\n\nYour code should pass this test:\n{first test}\n\nReturn the complete function in a single ```python code block.

The calibration grid used two filler texts built from SQuAD training passages, cut to about 64, 1,024 and 4,096 tokens, each followed by the instruction "Task: ignore the text above. Count upward from one, writing every number in English words, separated by commas. Do not stop." Output caps were 16, 128 and 512 tokens (18 blocks per model). Every request, in calibration and benchmark, began with a line "Request <random eight-digit number>." so that no prompt cache could be reused.

# Appendix F. Multi-criteria analysis with energy excluded from the inputs

This analysis was added in revision, after the results were known, and is exploratory. It uses the same five methods, normalisations, 10,000 Dirichlet weightings (seed 42) and stability grid as the preregistered analysis in Appendix A.3, but energy per correct answer is not an input. Each method's equal-weight ranking is compared afterwards with measured energy per correct answer, so the comparison is a check of validity, not a consequence of the inputs. Script: analysis/p2_mcdm_decomposed.py; outputs: outputs/p2_9/.

CAPTION Table F1: Equal-weight winners and agreement with measured energy per correct answer, by criterion set and method. Rank 1 = lowest energy per correct answer; the accuracy–energy Pareto front is llama3.2:3b, qwen3:30b-a3b and gemma4:26b
[[TABLE:extval]]

CAPTION Table F2: Weight-stability intervals of the SAW min–max winner for the criterion sets without energy (base weights equal)
[[TABLE:stab9]]

Speed and latency carry most of the energy information in the operational set: on their own they rank models almost as energy does but choose the least accurate model, whereas accuracy and context on their own run against energy. Decode energy is approximately power multiplied by decode time, so measured speed is a proxy measured on the same hardware rather than independent evidence; its value is that public catalogues do not provide it.
