# P1 report: science core

Date: 19 Dec 2026. Branch: `platform/rebuild`.

## What was built

A new backend package, `backend/research/`, serving a `/v2` API from the measured results of both papers. The legacy pipeline (`/process`, GCS, FLAN-T5, GMES/DGMES) still works but is no longer used by the new UI.

| Part | Content |
|---|---|
| Research registry | `build_registry.py` reads the frozen outputs in `experiments/paper1_round3` and `experiments/paper2_restructure` and writes one JSON registry (186 KiB): 14 models with energy coefficients and CIs, per-task accuracy, energy and answer length; Paper 2 hypotheses, policies, cascades and MCDM results; Paper 1 compressor fits, E4 intervention cells, output-control effects, predictor comparison and the GCS-vs-energy scatter (600 requests); 12 dataset cards; 10 paper figures. 9 CSVs are copied to `frontend/public/downloads/` with SHA-256 hashes. |
| Energy model | `energy.py`: E = e0 + c_p·T_in + c_d·T_out + c_x·T_in·T_out with a conservative coefficient interval, floored at 0 J; calibrated-range flag (input 105–4,300, output 16–512 tokens); E_correct; output-control saving; compression break-even L* with the rebound term; rebound R; cascade q*; Wh and g CO2e. |
| Task detection | `task_profile.py`: additive signal scores instead of first-match; maps to the measured benchmark (maths→GSM8K, knowledge→MMLU, reading→SQuAD, code→MBPP); open writing and image tasks are marked "not measured"; detects requested length ("300 words"). |
| Safe trim | `compression.py`: filler rules applied one by one, each kept only if a meaning guard passes (numbers and expressions, code, quotes, links, names, negations, question words). |
| Recommender | `recommender.py`: lowest energy per correct answer among models within 5 pp of the best (or above a chosen accuracy), Pareto front, catalogue pick for comparison, cascade q* check. |
| Levers | `service.py`: ranked list per prompt: output control (measured effect for reading and maths, model estimate otherwise), LLMLingua-2 with its break-even length, neural rewrite (marked "avoid"), filler trim. |
| API | `GET /v2/health, /v2/meta, /v2/models, /v2/models/{id}, /v2/recommend, /v2/q-star, /v2/research, /v2/datasets`; `POST /v2/analyze, /v2/estimate, /v2/cascade, /v2/break-even`. |

## Checks

| Check | Result |
|---|---|
| Energy model vs measured energy, 56 model × task cells | median error **2.3%**, worst −22% (qwen3:30b-a3b on SQuAD) |
| Paper 1 L* for LLMLingua-2 (llama, r = 0.51) | 3,254 tokens: reproduced |
| Paper 1 L* (mistral, r = 0.54) | 434 tokens: reproduced within 3% |
| FT rewriter | never pays for all 14 models |
| Paper 2 headline values | c_d/c_p 22–41×, 7.4-fold E_correct spread, llama3.2 c_d = 0.78 J, MMLU cascade q* ≈ 0.58 with observed saving: reproduced |
| The §2 broken examples of the master plan | all fixed: "3x + 7 = 22" and "What is 17 times 23?" are untouched and detected as maths; photo and image prompts are detected and get no invented estimate; the recommendation now changes with the task (qwen3:30b-a3b for maths, knowledge, reading; gemma4:26b for code) |
| Tests | 70 new tests; full backend suite **333 / 333 pass** |
| Speed | `/v2/analyze` ≈ 8–15 ms; no model weights loaded |

## Other changes

- `LLM_PROVIDER` was defined twice; the root copy is removed (Guide bug L1). `MAX_PROMPT_LENGTH` is now enforced by `/v2/analyze` (L2).
- `/v2/health` really runs an analysis (M5).
- `requirements.txt` no longer needs torch/transformers; they moved to `requirements-optimizer.txt` for the optional FLAN-T5 rewriter. `.env.example` defaults to `rule_based`. Your own `.env` still says `trained_model`; that only matters for the legacy endpoints.

## Decisions made

- Grid intensity default 480 g CO2e/kWh (world average) and editable; CO2e is labelled as a conversion of GPU board energy, not a footprint.
- For tasks that were not measured, the expected answer length is the model's pooled mean, and the UI must say so.
- MBPP: on all 200 items gemma4:26b is the pick; Paper 2's policy (calibration half only) chose qwen3:30b-a3b. The page will say which data the recommendation uses.
