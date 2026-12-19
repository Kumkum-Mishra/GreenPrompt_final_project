# Paper 1, Round 3: master restructure plan

Manuscript 261354938.R2, Engineering Management Journal. Revision due **9 January 2027**.
Written 16 December 2026. Updated 16 December after Step 0 (see `docs/STEP0_REPORT.md`).

**Decisions confirmed by the author (16 Dec):** title A; no extension request; drop HumanEval, Llama 2 and the Windows host for new runs.

**Platform change (16 Dec):** the author's laptop cannot carry the load, so **all new runs use one rented NVIDIA A100-PCIE-40GB (vast.ai) with the NVML board energy counter as the meter**. The Mac powermetrics route was set up but not run (scripts kept in `meter/`). The earlier CPU runs stay in the paper only as the measurement-boundary audit. Old E7 (GPU replication) is now the main study.

This file replaces `revision_2/share_round3_for_friend/ROUND3_RESTRUCTURE_PLAN.md` and every older writing guide. If anything below conflicts with an older note, this file wins.

---

## 0. Why we are stuck in a revision loop

Four causes, each checked against the files.

1. **The framing never changed, only the hedges did.** Every round added caveats ("heuristic", "not significant", "model-dependent") but kept the title, the CAPEF name, GCS as a contribution, and "sustainable inference" as the promise. The reviewers keep reading claims that the paper's own tables refute. Reviewer 1 says this directly.
2. **Planned fixes did not reach the PDF.** The Round 2 sheet listed R3.1 (remove introduction subheadings), R3.2 (merge §2.2 and §2.4) and R3.3 (map contributions to literature). The submitted PDF still has §1.1–1.3, separate §2.2 and §2.4, and a results-restating contribution list. §7.1 still says GCS beat token count, which the tables contradict. Reviewer 3's "the authors have not responded" is literally true.
3. **The energy meter was never validated, so every new experiment inherited the same flaw.** Dividing each downstream batch kWh by its total client latency gives **9.7–10.8 W for all 12 model × method cells** (checked from `downstream_v3_rows.csv`). That is idle-level power. CodeCarbon ran in `process` mode, which covers the Python client and its children, not the separate Ollama server. Every Ollama "energy" number in the paper is client wait time × a constant. In Experiment 2 the local-LLM half of the 40 rows averages **8.5 W, below idle**. Even the later machine-mode repeat (`r7_whole_machine_*`) is a flat ~15 W in every cell, so on this Intel Mac CodeCarbon is estimating power from CPU load, not reading a hardware counter.
4. **The system we evaluated is not the system we described.** The deployed pipeline has a rule-based output-constraint engine (`backend/optimizer/constraint_rules.py`, `ENABLE_CONSTRAINT_RULES=true` by default). It appends directives such as "Respond in at most 60 words. Be direct; no preamble. No fluff." and "Return code only; no prose explanation." On GSM8K it appended "Compare in a short table or at most 5 bullets. Keep the whole answer under 100 words. Focus only on the key differences." to math word problems. The manuscript never mentions this engine. It explains almost every anomaly the reviewers raised:
   - CAPEF lengthened the 30 short prompts (73.2 → 134.5 characters) because suffixes were added (Reviewer 2, comment 3).
   - GSM8K outputs fell from about 200 to about 106 tokens, which lowered batch time for Mistral and Llama 2 (the "mixed" public energy result).
   - Mistral GSM8K accuracy fell 0.42 → 0.22 (McNemar p = 0.031). Truncation is not the cause: CAPEF reduced 256-cap hits from 16/50 to 1/50.
   - Experiment 3 (FLAN-T5 alone) cut 26.93%; Experiment 4 (deployed pipeline) cut 13.30% (Reviewer 2, comment 6). **Checked in E3 (`docs/E3_REPORT.md` §4.4): the cause is the candidate ranking, not the constraint engine.** On the same 200 prompts the pipeline picked a longer candidate than the top beam in 96 cases; suffixes appear in only 3 extra outputs. The two figures also use different definitions (mean per-prompt % vs pooled %).
   - The rewriter also corrupts content: "Compute" → "Compliment", "razzles" → "rascazzles", and the syllogism in item `math4` lost a term.

   This must be disclosed as a correction in the response letter. It is also the strongest material the paper has (§2).

Further problems found while checking:

- **HumanEval as run is not valid.** The 256-token cap truncated 19/20 Llama 2 and 12/20 Mistral original completions, and Mistral wraps code in markdown fences. The 0/20 scores are a harness failure (Reviewer 2, comment 4 suspected this).
- **Filler stripping's energy "win" is mostly noise.** It changed only 5 of 30 prompts (73.2 → 70.2 characters). Its lower kWh on llama3.2 and Llama 2 is timing variation on near-identical prompts (Mistral went the other way). Reviewer 1's reading ("deleting filler words beats a fine-tuned rewriter") is directionally fair, but the correct sentence is "doing almost nothing beat CAPEF, because CAPEF added text."
- **Experiment 2's 40 rows are 20 prompts × 2 backends.** Within each backend, token count still beats GCS (FLAN-T5 ρ 0.79 vs 0.57; Ollama ρ 0.60 vs 0.34). With a bootstrap that resamples whole prompts, Δρ(tokens − GCS) has 95% CI [0.014, 0.289], p ≈ 0.026. r(tokens, GCS) = 0.756.

**Rules that break the loop**

| Rule | What it means in practice |
|---|---|
| One research question | Every experiment tests a stated hypothesis (§4). Nothing is run "because a reviewer mentioned it" unless it maps to a hypothesis or a disclosed limitation. |
| Meter first | No new energy number is collected until Step 0 passes. |
| Pre-register | Hypotheses, item sets, conditions and analysis scripts are committed to git before the main runs. |
| PDF first | A fix is done only when it is in the manuscript. The response letter quotes manuscript text with page and line. Write the letter last. |
| Claims ledger | Every number in the manuscript is a row in `claims_ledger.csv` (claim, section, source CSV, column, value). A script checks the manuscript against it before submission. This prevents the §7.1-type contradiction. |
| Rewrite, do not patch | The manuscript is rewritten from the new outline (§7). Old paragraphs are reused only after they pass the ledger check. |

---

## 1. The new paper in one paragraph

**Working title (pick one):**

- A. *When Does Prompt Compression Save Inference Energy? A Break-Even Model and Measurement Study of Input Compression and Output Control on Locally Served Language Models*
- B. Reviewer 1's version: *Does Prompt Compression Reduce Inference Energy? An Empirical Evaluation of a Prompt-Optimisation Pipeline*

A is recommended. It answers Reviewer 1's request and names the theory contribution Reviewer 3 asks for. Drop "carbon-aware" and "sustainable inference" everywhere.

**Research question.** When does changing a prompt reduce the end-to-end energy of local LLM inference, once rewriting overhead and induced changes in output length are counted? Does input compression or output control matter more?

**Expected answer.** Energy per request is a linear function of input tokens, output tokens and rewriting cost. On a GPU, prefill is parallel and decode is sequential, so an output token should cost many times an input token (E1 measures the ratio; the old CPU timings gave only 2–3×). Input compression therefore pays only above a break-even prompt length L*, and only if it does not lengthen outputs. Output control (asking for a brief answer) moves energy more than input compression at every length, but it can cost accuracy. Hand-assigned prompt-style and task weights add no predictive value beyond token count.

---

## 2. Contributions (the novelty), each tied to a literature strand

Reviewer 3's complaint is that the contributions restate results. Each contribution below states which belief in which literature it changes.

### C1. Theory: an energy-accounting and break-even model for prompt interventions, with a rebound term

- **Strand:** prompt compression (LLMLingua, LLMLingua-2 and LongLLMLingua report token ratios and latency) and energy economics or engineering-economy decision models (break-even, total cost, rebound effect).
- **What is new:** prompt compression treated as an engineering investment with a fixed cost (rewriting) amortised over N uses, and a closed-form break-even condition. The rebound ratio carries the energy-economics idea of the rebound effect (an efficiency gain triggers extra consumption elsewhere) to prompts: a shorter input can induce a longer output. The model makes falsifiable predictions (§3), and we test them.
- **Prior work to cite honestly:** output length dominates energy ([Brevity is the soul of sustainability, arXiv 2506.08686](https://arxiv.org/abs/2506.08686)). Compression can trigger output expansion that cancels savings ([Johnson 2026, arXiv 2603.23527](https://arxiv.org/abs/2603.23527); [arXiv 2603.23528](https://arxiv.org/abs/2603.23528)). Phase-level prefill and decode energy ([TokenPowerBench, arXiv 2512.03024](https://arxiv.org/abs/2512.03024)). These papers show the phenomena on GPU and API. None gives a break-even model with the compressor's own energy and reuse, and none compares input compression and output control head to head on the same items and length ladder. We confirm their direction and add the decision model. Do not claim "output dominates" as our discovery.

### C2. Empirical: a regime map for locally served models

- Measured per-token coefficients, break-even length L* per compressor and model, and the rebound ratio across a controlled length ladder for two contrasting workloads: input-heavy QA and output-heavy reasoning.
- **Proxy result (strand: Green prompt engineering and "carbon prompting" proxies, including our own [24]).** Hand-assigned style and task weights do not predict energy beyond token count. The useful prompt-level predictor of energy is expected output length, which input-based scores ignore. GCS is reported here as a tested and rejected hypothesis, not as a proposed score.
- **Generalisation result:** a small fine-tuned rewriter shortens prompts that resemble its training sources and does not shorten unfamiliar ones (source-held-out re-split, §5 E3).

### C3. Managerial: a decision procedure and a measurement checklist

- **Strand:** engineering management, technology-adoption and cost evaluation.
- **Decision procedure:** measure three coefficients on your own hardware, compute L* and the reuse threshold N*, compress only above them, and apply output control only with an accuracy check. Evaluated against "always compress" and "never compress" on held-out items (§5 E6).
- **Measurement checklist:** the meter boundary must include the server process. Report watts beside every kWh, subtract idle, interleave conditions, repeat. We show, using our own earlier data, how process-mode tracking silently turns energy into time × a constant. Present this as a check readers can run, not as a claim about other papers.

### What happens to CAPEF and GCS

| Element | New role |
|---|---|
| "CAPEF" name | Retired as the paper's subject. The earlier system is called "the deployed prototype" in one paragraph of Method, with the constraint engine disclosed. |
| FLAN-T5 rewriter | One of four interventions, named "FT-Rewriter (fine-tuned FLAN-T5 Small)". Constraint engine off. |
| Constraint engine | Becomes the "output-control" intervention, made task-matched and tested on its own. The mismatched GSM8K template is reported as the failure mode it caused. |
| GCS | Removed from the abstract, contributions and framework figure. Tested once as hypothesis H2 and rejected. |
| Prompt Intelligence Layer classifier | Used only to label style and task for H2. The 99% figure is dropped, or footnoted as "task-category self-consistency of our own classifier". |
| Carbon | Energy only. One sentence: carbon = energy × grid intensity, plus a footnote giving the range at 50, 400 and 800 gCO₂e/kWh. No carbon rows or claims (Reviewer 1, comment 9). |

---

## 3. The model and formulas

Notation per request: input tokens T_in, output tokens T_out (target model's own tokenizer, from Ollama `prompt_eval_count` and `eval_count`). Net energy E is measured energy minus idle power × duration.

**Request energy (fitted per model and host):**

```
E_req = e0 + c_p · T_in + c_d · T_out  [ + c_x · T_in · T_out ]
```

`e0` is fixed per-request overhead. `c_p` is energy per prefill token. `c_d` is energy per decode token. The interaction `c_x` (decode cost growing with context length) is kept only if it improves held-out fit. Fit by OLS on per-item net energy; report R² and coefficient CIs.

**Energy change from an intervention k on prompt i:**

```
ΔE_ik = E_rw,k(L_i) / N  +  c_p · ΔT_in  +  c_d · ΔT_out
```

`E_rw,k(L)` is the measured rewriting or compression energy for a prompt of length L, amortised over N reuses (N = 1 is the primary case). ΔT = T_after − T_before. The saving is S = −ΔE. The intervention pays if S > 0.

**Rewriter cost as a function of length:** E_rw(L) = a + b·L, fitted per compressor.

**Break-even length** (single use, output unchanged, fraction r of input tokens removed):

```
c_p · r · L  >  a + b · L      ⇒      L* = a / (c_p · r − b)
```

L* exists only if c_p · r > b. In words: **compression can pay at a single use only if the target model's prefill cost per removed token exceeds the compressor's cost per input token.** This is the key testable prediction. It predicts that compression pays sooner for larger target models (Mistral 7B, larger c_p) than for llama3.2 3B, and that a generative rewriter (FLAN-T5, large b) may never pay where an encoder token classifier (LLMLingua-2, small b) can.

**Reuse threshold:** N* = E_rw / (c_p·|ΔT_in| − c_d·ΔT_out), defined when the denominator is positive.

**Rebound ratio:** R = (c_d · ΔT_out) / (c_p · |ΔT_in|) for interventions that shorten input. R ≥ 1 means induced output growth wipes out the input saving.

**Accuracy guard:** paired accuracy difference with exact McNemar per cell, and a pooled paired-bootstrap 95% CI per intervention. "Accuracy-preserving" means the lower bound of the 95% CI is above −5 percentage points. Fix this margin before the runs.

---

## 4. Hypotheses (commit to `preregistration.md` before Step 3)

| ID | Hypothesis | Test |
|---|---|---|
| H1 | On this GPU host, c_d > c_p for every model (expected by a large factor). | OLS coefficients, ratio CI by item bootstrap |
| H2 | Style and task weights (GCS) add no explained variance in target-inference energy beyond input tokens. Output length does. | Nested regressions, ΔR², item-cluster bootstrap; Spearman ρ table for continuity |
| H3 | FT-Rewriter's token reduction falls from in-distribution to source-held-out to external prompts, and it lengthens some external prompts. | Paired token change by tier, lengthening rate |
| H4 | Input compression saves net energy only above L*, and L* is smaller for the 7B model than for the 3B model. | Saving by length level; observed vs predicted L* |
| H5 | Output control reduces energy at every length in the output-heavy workload; its accuracy effect depends on task match. | Paired energy and McNemar |
| H6 | The accounting model predicts per-item savings on held-out items (positive R², correct sign in most items). | Fit on calibration half, predict test half |

Both outcomes of every hypothesis are publishable. Do not tune any condition after seeing energy results.

---

## 5. Experiments: what is kept, dropped and run

### Kept from earlier rounds (no rerun)

| Old item | New place |
|---|---|
| Exp 2 data (40 rows) | Appendix: within-backend and prompt-clustered re-analysis, with the boundary caveat. Main-text H2 uses the new E2. |
| 10,000-pair dataset and FLAN-T5 training recipe | Method, plus the E3 re-split. |
| Old 30-prompt and public-pilot logs | Appendix "Measurement-boundary audit" only: the 9.7–10.8 W table shows why the earlier energy numbers were withdrawn. Accuracy and McNemar from these runs go to the appendix, with the constraint-engine disclosure. |

**E4 + E5/E6 analysis (H4, H5, H6). DONE 18 Dec (`docs/E4_REPORT.md`).**
- ICC 0.984 / 0.990.
- H6 supported: R² 0.994 / 0.996, correct sign in 92%.
- H4 supported on its criteria: no saving below predicted L*; L* for mistral (about 430–500) is far below llama's (3,250–8,300). Mistral's observed break-even is later (2,000 tokens) because of output rebound.
- H5: output control saves in 6 of 8 GSM8K cells and 8 of 8 SQuAD cells (14–40%), usually costing 3–8 points of accuracy.
- E6: the rule saves 13% on mistral GSM8K at equal accuracy and otherwise mostly abstains.
- The FT rewriter never pays; the old prototype is harmful.

**Legacy re-analysis (R1.3, R2.3, R2.4, R2.5). DONE 17 Dec, no new generations (`docs/LEGACY_REANALYSIS_REPORT.md`).**
- R2.3: CAPEF added constraint text to all 30 gold prompts (33.5 vs 18.2 cl100k tokens; longer in 26 of 30) and to all 50 GSM8K prompts; 11 of 20 HumanEval prompts exceed 128 tokens and none was rewritten.
- R2.4: Mistral GSM8K 0.42 → 0.22 (McNemar p = 0.031). HumanEval harness fault confirmed; fixed-harness pass rates are llama3.2 0.65/0.70, mistral 0.30/0.45, llama2 0.10/0.10, with no original-vs-CAPEF difference.
- R1.3/R2.5: r(tokens, GCS) = 0.756. The round-2 Steiger Z = 2.14 was a code bug; correct Steiger p = 0.173, agreeing with Williams (0.171). Prompt-clustered bootstrap: tokens beat GCS, Δρ 0.143 (0.014–0.293). Ollama-backend power is 8.5 W, below idle (supports R2.2). Prompt-split refit beats token count in only 9.7% of 1,000 splits.

### Dropped

- Experiment 1 (GCS by prompt style). The score is fixed by its own formula, so the ranking is a tautology. One sentence on token counts by style can remain.
- Experiment 3 energy column (Ollama energy is client time; Groq energy is an estimate). Rewriter choice goes to an appendix with similarity, compression and latency only.
- Experiment 5 ablation and both combined scores. Appendix, one table, no "combined score" in the main text.
- HumanEval. The harness was invalid. Say so in the letter and drop it.
- LongLLMLingua and Selective-Context short-prompt rows. Appendix, labelled "outside design range" (Reviewer 1, comment 6). Selective-Context can rejoin E4 at long rungs if time allows.
- The Windows host for new energy runs. One host with a validated meter beats two hosts with an invalid one. Optional: refit E1 coefficients on Windows with a hardware package-power reader as a replication.
- Llama 2 (superseded and slow). Use llama3.2:3B and mistral:7B.

### New work

**Step 0: meter validation. DONE, PASSED (16 Dec). Full report: `docs/STEP0_REPORT.md`.**

- Meter: NVML `nvmlDeviceGetTotalEnergyConsumption`, GPU board boundary, read at window start and end, 50 ms power sampler as cross-check.
- Idle 31.6 W unloaded, 34.4 W with a model loaded (SD 0.06). Warm requests draw 197 W (llama3.2) and 234 W (mistral 7B). Net 0.73 and 1.23 J per output token.
- Counter vs integrated samples: 0.6% apart. Duty-cycle ladder monotone (34 → 236 W). The pre-registered matrix-size ladder failed because the card sits at its 250 W cap from size 1024 up; this is disclosed.
- CodeCarbon's GPU term equals NVML exactly (it reads the same counter); its CPU term is still a TDP estimate (2.7 W).

**Measurement protocol for all later runs (from Step 0):**

1. One unmeasured warm-up request right before every measured block. Never measure after more than 30 s idle without a fresh warm-up (a slow first request cost about 5× a warm one).
2. Each (item, condition) is measured as at least 5 back-to-back repeats at temperature 0, energy divided by the count; 10 repeats when the window would be under about 2 s (CV 0.27 at 1 repeat, 0.07 at 5, 0.02 at 10).
3. Net energy = gross − loaded-idle power × seconds. Loaded idle (3 × 20 s) is measured per model per session.
4. Models pinned by blob digest: llama3.2 `dde5aa3fc5ff…`, `mistral:7b-instruct-v0.3-q4_0` `ff82381e2bea…`. Log Ollama version and digests in every `meta.json`.
5. Boundary: GPU board only; host CPU, DRAM, PSU and cooling excluded. Say so in Methods.

**E1: coefficient calibration (H1). DONE 17 Dec on card 3 (`docs/E1_REPORT.md`; a full card-2 run is kept as a replication).**

- Design as run: 7 input lengths (50–8,000) × 5 output caps (1–512) × 3 filler texts per model, counting prompt, Step 0 blocks; compressors on 80 real prompts (FT) and 21 filler texts (LLMLingua-2).
- c_p = 0.023 / 0.043 J per input token, c_d = 0.78 / 1.17 J per output token (llama3.2 / mistral). c_d/c_p = 36.5 and 28.5 (tight CIs): **H1 supported**. A context × output interaction is kept (a decode token costs about 20% more at 8,000 tokens of context). Card 2 agrees within 2–6%.
- FT-Rewriter v2: b = 0.36 J per input token, far above what a removed token saves, so it never pays at a single use (N* about 276 uses on llama, 145 on mistral). The pre-registered choice (made on card 2) is **v2 Small** (−7.0 J vs −24.6 J for Base).
- LLMLingua-2: a = 5.9 J, b = 0.0097 J per token, r = 0.51. Predicted L* ≈ 450 tokens on mistral; on llama about 2,300 tokens with 64-token answers, falling to about 1,300 with 256-token answers (the interaction). These are the H4 predictions E4 tests.
- Protocol additions: the first 20 s idle window after activity reads high, so it is dropped everywhere. Compressor energy is reported gross and net, because net energy of light loads depends on the host.
- E4 sized at n = 100 base items per workload (about 10–11 GPU hours).

**E2: proxy test, replacing old Exp 1–2 (H2). DONE 17 Dec on card 3 (`docs/E2_REPORT.md`).**

- 300 prompts (10 style strata × 10 tasks × 3), llama3.2 and mistral, `num_predict` 256, Step 0 protocol.
- Output tokens explain 99.9% of per-request energy; input tokens 0.5–2%; GCS 6–8%. Style and task add ΔR² 0.43–0.49 over input tokens but ≤ 0.0001 once output length is in the model: style matters only through answer length. GCS ranks energy slightly better than input tokens (ρ +0.11), because its style weights happen to track answer length.
- E1 coefficients predict E2 energy out of sample with R² 0.997–0.999; 98.7% of token-driven energy is decode.
- H2: second half supported; first half not supported as worded (style is a proxy for output length). GCS withdrawn on this evidence.

**E3: rewriter rebuild (leakage and limited data) and generalisation (H3; Reviewer 1, comment 7; Reviewer 2, comment 3). Run before E1, because E1 meters the final rewriter. Scripts: `e3_rewriter/`.**

- Diagnosis: the old 10,000 pairs are 1,031 base prompts × 10 fixed polite-filler templates, with the base as target. The old random row split put 99.7% of test targets in training, which is why BLEU was 94 and exact match 0.85.
- Leakage ablation (`v1_regroup`): same data and recipe, split by base prompt. Shows what the old approach really generalises to.
- New data (`v2`): 20,008 unique human-written prompts (Dolly-15k instructions, OpenAssistant oasst2 English first turns), near-duplicate groups (mpnet cosine ≥ 0.92), group split 80/10/10, and groups near any test-tier item removed. Targets come from a teacher, Qwen2.5-14B-Instruct-AWQ (greedy), a different family from the measured models. A pair is kept only if it is not longer, keeps every number, code span, URL and quote, and has cosine ≥ 0.80. Identity pairs are capped at 25%.
- Student: FLAN-T5 Small (a cheap compressor is the point of C1), input limit raised from 128 to 512.
- Tiers: T0 old test (random and group), T1 held-out groups, T2a awesome-chatgpt-prompts (unseen corpus), T2b old base prompts, T3 gold-30 + GSM8K + SQuAD questions. Measures: Llama-3.2 token change with bootstrap CI, % shortened, unchanged and lengthened, mpnet cosine, bidirectional NLI entailment, numbers and verbatim spans kept, "safe compression" rate, plus BLEU, ROUGE-L and exact match against a reference where one exists. A blinded two-rater audit of 50 items (v1_old vs v2), reported with Cohen's κ.
- **Done 16 Dec (`docs/E3_REPORT.md`).** Outcome: leakage was 99.7% but barely moved the old score, because the synthetic task was template removal. The old model leaves 71% of real prompts unchanged and truncates long ones. v2 plus a guard (strictly shorter, all numbers and verbatim spans kept, else send the original) shortens unseen prompts by 7–17% with no lengthening. I2 = v2 + guard; Small vs Base is decided by E1's break-even margin. Two-rater audit done (κ = 0.77): about half of the rewrites that change a prompt lose a human-judged requirement, for old and new models alike, so input rewriting carries a fidelity cost that E4 must measure as task accuracy.

**E4: main factorial (H4, H5). About 20–25 hours of runs over 3–4 nights. Estimate only; resize after E1.**

| Factor | Levels |
|---|---|
| Workload A (input-heavy, short answers) | SQuAD v1.1 dev questions. The gold paragraph is padded with distractor paragraphs from other articles to about 150, 500, 1,000 and 2,000 tokens. Gold position is randomised with a fixed seed. Scored by exact match, F1 and answer-contained. `num_predict = 64`. |
| Workload B (output-heavy reasoning) | GSM8K test with k ∈ {0, 2, 8, 16} demonstrations (about 120 to 2,500 tokens). This is Reviewer 1's "few-shot prompts with eight to sixteen demonstrations". Final-number exact match. `num_predict = 384`. Report the cap-hit rate. |
| Interventions | I0 original. I1 filler strip. I2 FT-Rewriter, applied to the instruction or question segment only, because its input limit is 128 tokens (that limit is a finding). I3 LLMLingua-2 on context or demonstrations only, question kept verbatim, keep rate 0.5 (its design regime). I4 output control, task-matched (QA: "Answer with the shortest span only."; GSM8K: "Solve briefly. End with 'Answer: <number>'."). I5 the deployed prototype as in Rounds 1–2, on the shortest rung only, for continuity. |
| Models | llama3.2:3B and mistral:7B on all levels (the GPU makes this affordable). |
| n | 40 items per level (fewer if E1 throughput requires; decide before the run). |
| Order | Each item runs all conditions in random order, each as ≥ 5 back-to-back repeats (Step 0 protocol). Model kept loaded (`keep_alive`); a warm-up before every block. |
| Repeats | A second full pass on 25% of items for test–retest reliability (ICC). |

Recorded per request: start and end timestamps, gross and net GPU board energy, T_in, T_out, prefill and decode durations, the output text, and correctness. Rewriter energy is measured separately per prompt.

**E5: model validation and break-even (H4, H6). Analysis only.**

- Fit the §3 model on E1 plus the calibration half of E4. Predict per-item savings on the other half. Report R², the sign-agreement rate, observed vs predicted L*, N*, and the rebound ratio R per intervention and level.

**E6: decision procedure. Analysis only.**

- Rule: apply intervention k to an item only if its predicted saving S > 0 at N = 1 and k passed the accuracy guard on the calibration half.
- Compare total net energy and accuracy on the test half against "never intervene" and "always intervene" for each k.

**E7: merged into the main study.** All runs are now on the GPU. An optional CPU cross-check (E1 coefficients only, on a host with a readable package-power counter) can be added if time allows; it is not required.

**Step 0 tooling notes:**

- GPU host: vast.ai A100-PCIE-40GB, unprivileged Docker, Python at `/venv/main/bin/python`, Ollama 0.40.22 started with `OLLAMA_KEEP_ALIVE=30m`. Never copy `.env` to the rented machine.
- `mistral:latest` on a fresh Ollama is a different, newer model. Always pull the pinned tag.
- CodeCarbon 3.2.8 hangs on the Mac (sudo powermetrics probe and py-cpuinfo). `meter/m0_validate.py` patches both, in case Mac runs are ever needed.

### Statistics (one place, used everywhere)

- Per-item paired differences. Item-cluster bootstrap (10,000 resamples, seed 42) for CIs. Wilcoxon signed-rank for paired energy and tokens. Holm correction within each hypothesis family.
- Exact McNemar for accuracy. Mixed model: energy ~ intervention × length + (1 | item).
- Net energy is primary; gross energy and average watts go in the supplement beside every kWh (Reviewer 2, comment 2).
- No Williams or Steiger tests. Correlation comparisons use the item-cluster bootstrap (Reviewer 2, comment 5). If the old Williams and Steiger results are mentioned at all, put them in the appendix with r(tokens, GCS) = 0.756.

---

## 6. Reviewer coverage map (goes into the response letter)

| Comment | Request | Where it is answered |
|---|---|---|
| R1.1 | Retitle; not carbon-aware | New title; "carbon-aware" removed (§1) |
| R1.2 | Withdraw GCS | GCS removed as a contribution; tested as H2 (E2) |
| R1.3 | Williams vs Steiger; Spearman tests; n = 40 underpowered | Cluster bootstrap primary; r(tokens, GCS) reported; E2 with n = 300 |
| R1.4 | Filler stripping in the abstract | I1 in E4; abstract reports the best intervention by regime; old filler result explained (5/30 prompts changed) |
| R1.5 | Long-prompt regime | E4 length ladder and E5 break-even |
| R1.6 | Baselines outside design range | LLMLingua-2 in its regime; old LongLLMLingua and Selective-Context rows labelled out of range |
| R1.7 | Source re-split | E3 |
| R1.8 | 99% self-consistency | Removed from abstract; footnote only |
| R1.9 | Carbon is rescaled energy | Energy only; footnote range |
| R1.10 | Idle, CPU-only, repeats, intervals | Step 0 on a GPU hardware counter, net energy, per-item CIs, ≥ 5 repeats per measurement |
| R2.1 | §7.1 reversal; "ordering signal" | Section rewritten; ordering attributed to tokens |
| R2.2 | Energy = time × idle power | Confirmed (9.7–10.8 W); old numbers withdrawn; new meter |
| R2.3 | CAPEF lengthened prompts; pipeline adds text? | Yes. Constraint engine disclosed; examples in appendix; E3 tiers; cap reconciliation |
| R2.4 | Public pilot issues | Mistral accuracy reported with energy; HumanEval harness fault disclosed and dropped; both llama3.2 copies in appendix; run order and load stated |
| R2.5 | 20 prompts × 2 backends | Within-backend and cluster re-analysis (appendix); E2 independent |
| R2.6 | 26.93% vs 13.30%; δ; similarity measure; Windows vs Mac | Constraint-flag check (E3); δ = 0.50 on the named measure; single host now; model digests reported |
| R2.7 | Editorial; outdated numbers | Full rewrite, claims ledger, human read of every section |
| R3 | Round 2 not answered; theory contribution | Point-by-point letter for every Round 2 and Round 3 comment, quoting manuscript text; C1 states the theory contribution |

The response letter also needs three explicit corrections: the undisclosed constraint engine, the process-mode energy boundary, and the HumanEval harness fault. Say them plainly. Reviewers reward this, and hiding them would be found.

---

## 7. New manuscript outline

1. **Introduction** (no subheadings): problem, gap, question, three contributions with their literature strands, paper map.
2. **Background and theory:** prompt compression and output control (old §2.1–2.2 merged); energy accounting of LLM inference (prefill and decode, measurement boundaries); break-even and the rebound effect; hypotheses H1–H6.
3. **Method:** accounting model (§3 formulas); interventions, including the FT-Rewriter and a disclosure paragraph on the deployed prototype; workloads and length ladder; measurement protocol; statistics.
4. **Results:** meter validation and boundary audit; coefficients (H1); proxy (H2); rewriter generalisation (H3); factorial (H4, H5); model validation and decision procedure (H6).
5. **Discussion:** theory implications; managerial decision procedure; relation to Johnson 2026 and Brevity 2025; limitations (one GPU, small models, subset sizes, board-only boundary excludes host CPU and DRAM).
6. **Conclusion.**

**Appendix and supplement:** prompt examples, rewriter-choice table, ablation, boundary audit of earlier runs, old accuracy and McNemar, HumanEval diagnosis, carbon footnote table, claims ledger.

The journal asks for changes to be highlighted. Because this is a restructure Reviewer 1 requested, submit a clean manuscript plus a version with all new text in colour, and a one-paragraph note explaining the restructure.

---

## 8. Roadmap

Dates assume the 9 January deadline (the author chose not to ask for an extension).

| Dates | Step | Output | Done when |
|---|---|---|---|
| 16 Dec | Decisions; Step 0 meter validation on GPU | `runs_gpu/g0/`, `docs/STEP0_REPORT.md` | **Done, passed** |
| 17 Dec | Write `preregistration.md`; build ladders A and B; harness (`gpu/e4_prepare.py`, `e4_run.py`, `e4_analyze.py`) | Item CSVs, frozen preregistration (file hashes) | **Done**: smoke test passed, frozen 08:10 UTC |
| 16 Dec | E3 rewriter rebuild, then E1 calibration; size E4; constraint-flag check | Coefficients table, resized n, new checkpoint | **Done** (E3, E1 reports) |
| 17 Dec | E2 proxy run (llama3.2 and mistral); E3 evaluation and audit | H2 and H3 tables | **Done** (E2, E3 reports) |
| 17 Dec | E4 run on card 3 (both models, both workloads, 25% retest), about 7.5 h | Item-level rows | **Done** 18:30 UTC; analysed 18 Dec (`docs/E4_REPORT.md`) |
| 18 Dec | E5, E6 analysis; figures | Final tables and figures; claims ledger | **Analysis and figures done** (`docs/E4_REPORT.md` §6, `figures/`); claims ledger goes with the manuscript |
| 28 Dec – 4 Jan | Write the manuscript from the §7 outline | Draft v1 | Ledger check passes; human read of every section |
| 5–6 Jan | Response letter, point by point, quoting the manuscript | Letter | Every row of §6 answered with page and line |
| 7–8 Jan | Co-author read; coloured-changes version; submit | Submission | Submitted |

**Risks and fallbacks**

| Risk | Fallback |
|---|---|
| GPU instance lost or credit runs out | Results are copied back after every experiment; a new instance with the same card and pinned digests reruns from the last finished step. Never mix cards in one table. |
| E4 too slow even on GPU | n = 30 per level; drop to 3 repeats where CV allows |
| E4 shows no saving anywhere | Still publishable: the negative result holds in the regime compression was designed for, and L* does not exist for these compressors on this host (c_p · r ≤ b) |
| Output control hurts accuracy | Report it; the decision procedure's accuracy guard exists for this case |
| Running out of time | Drop, in this order: the Mistral long rung, I5, the repeat subset. Never drop Step 0. |

---

## 9. What not to do

- Do not collect any energy number before Step 0 passes.
- Do not keep GCS, "carbon-aware" or "sustainable inference" in the title, abstract or contributions.
- Do not claim "output length dominates energy" as our discovery. Cite the 2025–2026 work.
- Do not tune interventions after seeing energy results.
- Do not answer a comment only in the letter. The manuscript text comes first.
- Do not mix hosts, meters or batch-versus-item energy in one table.
