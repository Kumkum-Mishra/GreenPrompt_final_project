# P2-0 report: audit of the legacy catalogue and the old Paper 2 experiments

Date: 18 Dec 2026. No GPU, no network.
Script: `experiments/paper2_restructure/p2_0_legacy_audit/audit.py`
Outputs: `p2_0_legacy_audit/out/` (tables A–G and `summary.json`)
Data: `model_data.csv` (770 rows, SHA-256 `1246f048…0473`). The user reports it came from the Yupp platform, which has since shut down. The repo does not record a source or collection date, and git does not track the file.

---

## 1. Questions

1. Can the old GMES numbers be reproduced exactly?
2. How much of the 770-row catalogue is real, distinct data?
3. Under "equal weights", which criteria actually drive the ranking?
4. How sensitive is the ranking to outliers, normalisation and removing a single model?
5. Why do Table 5.2 and Figure 5.2 in the submitted paper disagree?

## 2. What was run

- An independent re-implementation of parsing, min–max normalisation (within each category, missing → 50, constant → 100), cost efficiency, GMES and the production tie-break. It was checked against the production code (`backend/recommendation/dataset_loader.py`).
- Duplication counts across categories, by model name and by identical metric rows.
- Missing values and zero prices by category.
- **Effective weights.** In a weighted sum of min–max scores, a criterion's real influence on the ranking is proportional to its spread (standard deviation), not its nominal weight. Effective weight = SD of the criterion ÷ sum of the four SDs.
- **Sensitivity variants:**
  - drop o1-pro;
  - drop the top 1% of prices;
  - drop the 2M-context models;
  - log-transform before min–max;
  - percentile-rank normalisation.

  Each variant is compared with the original on Top-1, Top-5 overlap, Spearman and Kendall.
- **Rank reversal.** Remove each model in turn, re-normalise, and count how often the relative order of the remaining models changes.
- Comparison of the two Exp 07 summary tables.

## 3. Results

### 3.1 Reproduction (Table A)

With the production rounding, the re-implementation matches the production GMES exactly (maximum difference 0.00) in all six pools.

| Category | Rows | Top-1 | GMES | Mean | Median |
|---|---|---|---|---|---|
| Text | 291 | Grok 4.20 Beta Non-reasoning | 80.35 | 55.26 | 53.75 |
| Coding | 286 | Grok 4.20 Beta Non-reasoning | 80.35 | 55.37 | 53.76* |
| Vision | 85 | Grok 4.1 Fast Non-Reasoning | 86.25 | 55.76 | 54.53 |
| Image | 73 | FLUX.1 Schnell (Fast) | 68.60 | 61.12 | 64.06 |
| Search | 35 | Grok 4 Fast Reasoning Online | 79.69 | 49.76 | 47.67 |
| Math (Coding fallback) | 286 | same as Coding | | | |

*The Coding median is 53.765 exactly. The paper rounds it to 53.77, half-even rounding gives 53.76. This has no effect on any conclusion.

### 3.2 Duplication (Table B)

| Pair | Names shared | Rows fully identical |
|---|---|---|
| Text–Coding | 263 (of 291 / 286) | 263 |
| Text–Vision | 84 (of 85) | 84 |
| Coding–Vision | 84 | 84 |
| Any pair with Search or Image | 0 | 0 |

- **There are 422 distinct models.** The paper's "1,056 scored model-category rows" counts 770 rows plus 286 Math rows that copy Coding, and the 770 themselves contain 348 duplicates.
- Text, Coding and Vision are effectively one pool of 314 distinct models with slightly different membership. The shared Top-1 of Text and Coding is a data artefact, not a finding.

### 3.3 Missing values and zero prices (Table C)

- Only Image has missing values. All 73 Image rows lack speed, context and input cost, and 2 also lack latency. Image GMES therefore rests on latency and output cost, with three constant 50s.
- Zero input and output price: 6 Text rows, 3 Coding rows.

### 3.4 Effective weights under "equal" weights (Table D)

| Category | Speed | Latency | Context | Cost efficiency | Share of models with cost efficiency ≥ 95 |
|---|---|---|---|---|---|
| Text | 0.25 | 0.21 | **0.42** | 0.13 | 98.6% |
| Coding | 0.25 | 0.21 | **0.41** | 0.13 | 99.0% |
| Vision | 0.22 | 0.18 | 0.32 | 0.28 | 27.1% |
| Image | 0.00 | **0.75** | 0.00 | 0.25 | 0% |
| Search | 0.17 | 0.26 | 0.27 | 0.30 | 31.4% |

- The nominal weights are 0.25 each, but the effective weights are not equal.
- In Text and Coding, **context carries about 42% of the influence and cost only 13%.** One extreme price (o1-pro at $150/$600 per 1M tokens) pushes 98.6% of models to a cost score of 95 or more. A few 2M-token models stretch the context scale, so 68% of Text models score ≤ 10 on context.
- In Image, latency alone carries 75% of the influence, because speed and context are a constant 50.
- So the "equal-weight" score is in practice a context-led score in Text and Coding, and a latency score in Image.

### 3.5 Sensitivity to outliers and normalisation (Table E)

| Category | Variant | New Top-1 | Top-5 shared (of 5) | Spearman |
|---|---|---|---|---|
| Text | drop o1-pro (rank 291 of 291) | Grok 4.1 Fast Non-Reasoning | 5 | 0.950 |
| Text | drop top 1% prices | Grok 4.1 Fast Non-Reasoning | 5 | 0.843 |
| Text | drop 2M-context models | Gemini 2.5 Flash Lite | **0** | 0.950 |
| Text | log, then min–max | Nemotron 3 Nano (Thinking) | 1 | 0.806 |
| Text | percentile rank | Nemotron 3 Nano (Thinking) | 1 | 0.755 |
| Coding | percentile rank | GPT-4.1 nano | 1 | 0.738 |
| Vision | drop 2M-context models | Gemini 2.5 Flash Lite | 2 | 0.955 |
| Vision | percentile rank | GPT-4.1 nano | 4 | 0.870 |
| Search | log, then min–max | Gemini 2.0 Flash Online | 5 | 0.896 |

- **The Text and Coding Top-1 changes under every one of the five variants.**
- Removing the seven 2M-context models replaces the whole Text Top-5.
- Any reasonable change of normalisation (log or rank) keeps only 1 of the 5 top models.
- **The paper's headline recommendations are an artefact of min–max scaling on skewed data.** They are not a stable property of the models.

### 3.6 Rank reversal from removing one model (Table F)

| Category | Models | Removals that flip any pair | Max share of pairs flipped | Removals that change the leader |
|---|---|---|---|---|
| Text | 291 | 1.4% | 7.7% | 1 |
| Coding | 286 | 1.4% | 8.6% | 1 |
| Vision | 85 | 7.1% | 2.2% | 1 |
| Search | 35 | 5.7% | 4.3% | 0 |

- In Text and Coding, removing **OpenAI o1-pro, the last-ranked model (291st of 291)**, changes the recommended model from Grok 4.20 Beta Non-reasoning to Grok 4.1 Fast Non-Reasoning.
- In Vision, removing Gemini 2.5 Flash (rank 31 of 85) changes the leader to Gemini 2.5 Flash Lite.
- This is the classic rank-reversal flaw of min–max-normalised additive scores. Whether model A beats model B depends on a third, irrelevant model in the catalogue.

### 3.7 Table 5.2 vs Figure 5.2 (Table G)

The submitted paper's Table 5.2 uses averages over the 200 prompts (`prompt_level_summary.csv`). Figure 5.2 plots averages over the 5 categories (`category_level_summary.csv`):

| Rule | Table 5.2 (prompt level): GMES / cost / speed | Figure 5.2 (category level): GMES / cost / speed |
|---|---|---|
| GMES | 80.34 / 98.8 / 23.1 | 79.05 / 93.3 / 34.8 |
| Fastest | 76.45 / 99.9 / 100.0 | 76.55 / 94.6 / 90.0 |
| Cheapest | 65.62 / 100.0 / 18.8 | 66.46 / 95.0 / 48.3 |
| Random | 55.18 / 98.7 / 12.1 | 55.85 / 82.7 / 25.1 |

Both are correct for their own level, but the paper never says which level each uses. Also, the Cheapest and Fastest rules break ties by GMES, so they are not pure single-criterion rules.

### 3.8 Earlier checks already in the repo (`10_additional_experiments`, not in the submitted paper)

- **DGMES on the 200 prompts.**
  - The Top-1 changes on 100% of prompts, almost always to Llama 3.1 8B Turbo, the fastest model.
  - Only 6 distinct weight vectors occur.
  - Urgency cues appear in 2.5% of prompts and cost cues in 0.5%.
- **Weight lattice (286 weight vectors).** The Text and Coding Top-1 survives in only 32.2% of weight vectors.
- **Missing-value fills (25 / 50 / 75 / median).** These change nothing outside Image, and do not change the Image Top-1.
- **Answer quality.** Never measured. The catalogue models are external APIs, and the prompts have no reference answers.

## 4. What this means

1. The legacy catalogue cannot carry the paper:
   - its source is gone;
   - it holds 422 distinct models, not 1,056;
   - Image is mostly imputed;
   - its rankings change with any reasonable change of normalisation or with the removal of the last-ranked model.
2. The audit is itself evidence for contribution C2 (weight and normalisation robustness). An "equal-weight" efficiency score:
   - is not equal in effect (effective weights of 0.13 to 0.42);
   - is driven by outliers;
   - shows rank reversal.

   P2-2 will measure the same properties on a reproducible public catalogue snapshot, so the claim no longer rests on the Yupp data.
3. For the rewritten paper, the legacy results move to one appendix:
   - a reproduction statement;
   - the duplication counts;
   - the corrected row counts;
   - the effective weights;
   - the rank-reversal example (o1-pro);
   - the note that Table 5.2 and Figure 5.2 used different averaging levels.

## 5. Corrections to the submitted manuscript, kept for the record

- "1,056 scored rows" should be 422 distinct models (770 category rows, 286 of them repeated as Math).
- "three factors" should be four criteria.
- "training on a frozen subset" should be "evaluated on". Nothing is trained.
- "Top-5 accuracy 0.8857" should be mean Top-5 overlap.
- Table 5.2 and Figure 5.2 should say which averaging level each uses.
- The Text and Coding Top-1 agreement should be reported as a duplication artefact.

## 6. Next step

P2-1: build a dated, hashed public catalogue snapshot (OpenRouter models and endpoints API), document units and coverage, and identify the open-weight models that are both listed there and runnable in Ollama. That overlap becomes the model pool for the GPU experiments.
