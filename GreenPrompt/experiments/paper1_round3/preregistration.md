# Pre-registration: E4 factorial and E5/E6 analysis (Paper 1, round 3)

Status: **FROZEN** on 17 Dec 2026 (UTC), after E1 on card 3 and before any E4 run. SHA-256 hashes of this file's §1–§6 and of the E4 scripts are listed in §7. Nothing in §1–§6 may change after the freeze. Any later change is reported as a deviation in the paper.

What is already known when this is frozen: Step 0 (meter validation, all three cards), E3 (rewriter rebuild, guard, human audit) and E1 (energy coefficients and compressor cost lines). E4 energy and accuracy have not been seen.

---

## 1. Platform

- One vast.ai A100-PCIE-40GB (250 W cap, driver 615.78.08), host CPU AMD EPYC 7F52 (card 3, instance 66359112). Step 0, E1, E2 and E4 all run on this instance. If it is lost before E4 finishes, E4 restarts from scratch on one new card after a fresh Step 0 and E1; cards are never mixed in one table.
- Ollama 0.40.22, `num_ctx` 16384, temperature 0, seed 42, models pinned by digest: llama3.2 3B `dde5aa3fc5ff…`, mistral 7B instruct v0.3 q4_0 `ff82381e2bea…`.
- Energy: NVML board energy counter (GPU board boundary). Net energy = gross − loaded-idle power × window seconds.

## 2. Workloads and items

**A, input-heavy (SQuAD v1.1 dev).** n base questions whose gold paragraph has 100–150 Llama-3.2 tokens, at most two per article (seed 42). Each base question appears at four context levels: 150 (gold paragraph alone), 500, 1000 and 2000 tokens. Padding uses distractor paragraphs from other articles, to within 5% of the level. The gold position is random (seed 42). `num_predict = 64`. Scored by answer-contained (primary: a normalised gold answer appears in the output), with exact match and token F1 on the first line as secondary measures; standard SQuAD normalisation, all gold answers. Exact match was the draft's primary measure; the n = 3 smoke test showed that llama3.2 answers I0 prompts in full sentences ("An example of a pump component is an injector…"), which exact match scores as wrong, so exact match would credit I4 with accuracy gains that are only a format change. The switch was made on that harness check, before any E4 run.

**B, output-heavy (GSM8K test).** n test questions, each with k ∈ {0, 2, 8, 16} demonstrations drawn per item from GSM8K train (nested). `num_predict = 384`. Scored by final-number match (primary): the number after the last "answer is", else the last number in the output, commas removed. The cap-hit rate (output = 384 tokens) is reported.

Prompt templates are fixed in `gpu/e4_prepare.py` (`HEAD_A`, `OC_A`, `HEAD_B`, `HEAD_B_OC`). Measured item sets: `runs_gpu/e4/e4_items.csv`.

**n = 100 base items per workload**, so 400 items per workload and 800 per model. Chosen from E1 throughput (about 10–11 GPU hours in total) and for power: with 100 clusters the accuracy-guard CI is about ±4–5 pp, while 60 would give about ±6 pp, wider than the −5 pp margin.

## 3. Interventions

| Code | Intervention | Segment changed |
|---|---|---|
| I0 | Original prompt | none |
| I1 | Rule-based filler strip (`clean_fillers`, unchanged from rounds 1–2) | question |
| I2 | FT-Rewriter v2 + guard (FLAN-T5 Small, chosen by E1's pre-registered rule: mean single-use saving −7.0 J vs −24.6 J for Base) | question |
| I3 | LLMLingua-2 (xlm-roberta-large-meetingbank), rate 0.5, force tokens newline and "?" | context (A) or demonstrations (B, k > 0) |
| I4 | Output control: A "Answer with the shortest span from the context only."; B "Solve the math word problem briefly, in as few steps as possible." | instruction |
| I5 | Round 1–2 prototype checkpoint (v1_old, 128 in / 96 out, deployed decoding), output used only if not longer | whole prompt, shortest level only |

Guard for I2: the rewrite is used only if it has strictly fewer Llama-3.2 tokens and keeps every number, code span, URL and quoted string. Otherwise the original is sent. When an intervention leaves the prompt identical to I0, its target energy is I0's block (not re-run). Its compressor energy is still charged.

No intervention setting is changed after E4 energy or accuracy is seen.

## 4. Measurement

- Model loaded and checked fully on the GPU. Loaded idle 4 × 20 s at the start and end of each model session, and 2 × 20 s every 100 items. The first window of each idle period is dropped (it reads 2–5 W high while the card cools; E1 report §5). Net energy uses the mean of all settled loaded-idle windows of that model's session.
- Items in random order. Conditions within an item in random order (seeded).
- Each (item, condition): one unmeasured warm-up, then back-to-back requests until at least 5 requests and at least 3 s. Each request starts with a unique random ID so Ollama cannot reuse its prompt cache.
- Compressor energy (I2, I3, I5) is measured separately, per distinct input, with the same block rule and the compressor's own settled loaded idle (4 × 20 s, first dropped). I1 runs on the CPU and is charged zero GPU energy (stated as a boundary limitation).
- Retest: 25% of items (seeded) get a second full pass for test–retest ICC.
- Correctness is scored on the first request's output. The number of distinct outputs per block is recorded.

## 5. Outcomes and tests

Per item i and condition k, per model:

- Target net energy per request E_ik. Compressor net energy per call C_ik (zero for I0, I1, I4).
- Saving S_ik = E_i0 − E_ik − C_ik (N = 1). Saving at reuse N: E_i0 − E_ik − C_ik / N.
- ΔT_in, ΔT_out from Ollama's counts. Rebound ratio R = c_d·ΔT_out / (c_p·|ΔT_in|) for input-shortening conditions.
- Accuracy difference A_ik − A_i0.

**Statistics.** Item-cluster bootstrap over base items (10,000 resamples, seed 42) for every CI. Wilcoxon signed-rank for paired energy, exact McNemar for paired accuracy, Holm correction within each hypothesis family. Mixed model as a supplement: E ~ condition × level + (1 | base item).

**Accuracy guard (fixed):** an intervention is accuracy-preserving for a (model, workload) if the lower bound of the 95% CI of the paired accuracy difference, pooled over levels, is above −5 percentage points.

| Hypothesis | Pre-registered test | Supported if |
|---|---|---|
| H4 | Mean S_ik per (model, compressor, level), 95% CI; observed break-even level = the shortest level from which every longer level has a CI above 0; predicted L* = a/(k·r − b) with k = c_p + c_x·T_out, from E1, with the observed r and T_out | Saving CI > 0 only at levels ≥ predicted L*, and L* (mistral) < L* (llama). Reported for I2, I3 and I5. E1 predictions on record: I2 never pays; I3 pays above about 400 tokens on mistral and only above about 1,400–7,300 tokens on llama (shorter when outputs are longer) |
| H5 | I4 vs I0 in workload B: paired ΔE per level; accuracy McNemar | ΔE CI < 0 at every k; accuracy effect reported either way |
| H6 | Split base items 50/50 (seed 42) into calibration and test halves. Refit the §3 model on E1 + calibration half; predict S_ik on the test half | R² > 0 and correct sign in more than half of items (binomial test) |
| E6 | Decision rule: apply k to an item only if predicted S > 0 at N = 1 and k passed the accuracy guard on the calibration half | Report total net energy and accuracy on the test half vs "never" and "always" for each k |

H1 (E1), H2 (E2) and H3 (E3) are tested outside E4 and are listed here only for completeness.

## 6. Exclusions and stopping

- A block is excluded only if Ollama returns an error, or the model is not fully on the GPU. Exclusions are counted and reported.
- No item is dropped for its energy or accuracy value.
- If the instance is lost mid-run, `e4_run.py` resumes from the saved blocks on the same instance. On a new instance, E4 restarts (see §1).
- If the time budget runs out, the fallback order (fixed now) is: drop the retest pass, then I5, then mistral's 2000 and k = 16 levels. Step 0 is never dropped.

## 7. Freeze

- Frozen on: 2026-12-17 08:10 UTC, after the n = 3 smoke test (`runs_gpu/e4_smoke/`, harness check only) and before the E4 run.
- n: 100 base items per workload.
- FT-Rewriter checkpoint: v2 (FLAN-T5 Small), `runs_gpu/e3/models/v2/model.safetensors` SHA-256 `1c1d5833e11270e2eed262f848d0abdbaeb5c9650643457f422eb7fe69a367ca`.
- SHA-256 of this file's text above the §7 heading: `d04289295a146f9bfe80344627a122c4a7c1eaec234db266bfd097c4f13d1adc`
- SHA-256 of the scripts as run:
  - `gpu/e4_prepare.py`: `6ed4e1f37bf61ffd456f007861f9afb5dfe00d00d2ab3f91e11dee020d1fd9a8`
  - `gpu/e4_run.py`: `5e9babb188815189ba78e72cf27010d81997028de9a72054f555ada9a29cbbc2`
  - `gpu/e4_analyze.py`: `8620ecca66247fddafc54832d858f67f192c499b6ffe57e6c70207628bd190e8`
  - `gpu/e1_calibrate.py`: `6aee5baa6e36fea24171910e03bffc13447304fb57ca01b00e7e2a7a8262d6da`
  - `gpu/gpumeter.py`: `8e32f4866ee91344abcbd20508612ec107591feabf177012e70f32ee0ad57d6f`
  - `gpu/g0_validate.py`: `7a118f6c49cecbe0afbdb86d6ba2d12b14734300952dbf3f1205c07d69e44e26`
  - `gpu/vendor/constraint_rules.py`: `4b3b3ef24e2c0f17ea1c3096c428491c14d292f7ad181845d8ccecafb189e16e`
  - `e3_rewriter/filter_pairs.py`: `58b55514af1fac968eb98d57f26bd7c1bcd9c653f2f858829202596e998ec22e`
