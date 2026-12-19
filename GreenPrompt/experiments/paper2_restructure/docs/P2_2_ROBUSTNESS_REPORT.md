# P2-2 report: weight, normalisation and method robustness of multi-criteria LLM rankings

Date: 18 Dec 2026. No GPU.
Scripts:
- `p2_2_robustness/mcdm.py`: the toolkit, reused after P2-5;
- `p2_2_robustness/run_p2_2.py`: the run.

Outputs: `p2_2_robustness/out/`
- `equal_weight_top.csv`, `smaa.csv`, `acceptability_top10.csv`
- `stability_intervals.csv`, `rank_reversal.csv`, `method_agreement.csv`
- `meta.json`

---

## 1. Question

If an organisation ranks LLMs with a multi-criteria efficiency score, how much of the answer comes from the models, and how much from three arbitrary analyst choices: the weights, the normalisation and the aggregation method? This is contribution C2.

## 2. What was run

Datasets:

| Dataset | Models | Criteria (direction) |
|---|---|---|
| legacy_text (Yupp) | 291 | speed (↑), latency (↓), context (↑), blended price (↓) |
| legacy_vision (Yupp) | 85 | same |
| legacy_search (Yupp) | 35 | same |
| openrouter_all (snapshot 20261218T0643Z) | 342 priced base models | input price (↓), output price (↓), context (↑) |
| openrouter_open | 147 open-weight | same |

Methods:
- **GMES (production)**: the exact production columns. It is legacy-only and reproduces P2-0.
- **SAW-minmax**: GMES-type additive scoring on the raw criteria.
- **SAW-log**: log-transform, then min–max.
- **SAW-rank**: percentile ranks.
- **TOPSIS**: vector normalisation.
- **VIKOR**: v = 0.5.

Analyses:
- the winner at equal weights;
- **SMAA-2** with 10,000 weight vectors drawn uniformly from the simplex (seed 42). It gives the rank-acceptability index b¹, the share of weight vectors under which a model ranks first;
- **weight-stability intervals**: vary one criterion's weight with the others rescaled in proportion, and find the range over which the winner stays the same;
- **rank reversal**: remove each model in turn at equal weights;
- **Kendall τ** between the methods' rankings at equal weights.

## 3. Results

### 3.1 The winner depends on the method (equal weights)

| Dataset | GMES / SAW-minmax | SAW-log | SAW-rank | TOPSIS | VIKOR |
|---|---|---|---|---|---|
| legacy_text | Grok 4.20 Beta Non-reasoning | Nemotron 3 Nano (Thinking) | Nemotron 3 Nano (Thinking) | Llama 3.1 8B Turbo | Gemini 2.5 Flash Lite |
| legacy_vision | Grok 4.1 Fast Non-Reasoning | Grok 4.1 Fast Non-Reasoning | GPT-4.1 nano | Grok 4.20 Beta Non-reasoning | Grok 4.20 Beta Non-reasoning |
| legacy_search | Grok 4 Fast Reasoning Online | Gemini 2.0 Flash Online | Gemini 2.5 Flash Lite Online | Compound Beta Mini | Gemini 2.5 Flash Lite Online |
| openrouter_all | x-ai/grok-4.20 | inkling-2-mini | inkling-2-mini | x-ai/grok-4.20 | x-ai/grok-4.20 |
| openrouter_open | meta-llama/llama-4-scout | inkling-2-mini | inkling-2-mini | meta-llama/llama-4-scout | meta-llama/llama-4-scout |

- **legacy_text: five standard methods, all with the same equal weights, give four different "best" models.** Legacy Search also gives four.
- Kendall τ between methods' full rankings is as low as 0.39 (SAW-rank vs VIKOR, legacy_text). Most pairs fall between 0.5 and 0.87.
- On the public snapshot, the min–max-type methods (SAW, TOPSIS, VIKOR) choose the 2M-context model, x-ai/grok-4.20. The outlier-resistant normalisations (log, rank) choose a cheap model, inkling-2-mini. This is the context-outlier effect from P2-0, now on reproducible public data.

### 3.2 The equal-weight winner is often not the most likely winner (SMAA-2)

| Dataset | Method | Models with any chance of #1 | Equal-weight winner (b¹) | Most frequent #1 (b¹) |
|---|---|---|---|---|
| legacy_text | GMES | 3 | Grok 4.20 Beta (0.42) | **Llama 3.1 8B Turbo (0.46)** |
| legacy_text | VIKOR | 5 | Gemini 2.5 Flash Lite (**0.04**) | Grok 4.20 Beta (0.46) |
| legacy_vision | GMES | 5 | Grok 4.1 Fast (0.34) | **Gemini 2.5 Flash Lite (0.46)** |
| legacy_vision | TOPSIS | 8 | Grok 4.20 Beta (0.27) | Gemini 2.5 Flash Lite (0.46) |
| legacy_search | VIKOR | 5 | Gemini 2.5 Flash Lite Online (**0.04**) | Grok 4 Fast (0.52) |
| openrouter_all | SAW-minmax | 5 | x-ai/grok-4.20 (0.87) | same |
| openrouter_open | SAW-minmax | 4 | llama-4-scout (0.81) | same |

- In the legacy pools, the paper's GMES winner is first under only 34–52% of plausible weightings. In Text and Vision, another model is first more often than the GMES winner.
- Under VIKOR, the equal-weight winner is first under only 4% of weightings. The "equal weights" point happens to lie in a small corner of the weight space.
- On the public snapshot, which has only three criteria, the min–max winner is more stable (b¹ 0.81–0.87). It wins because of the context outlier, not on price (§3.1).

### 3.3 Narrow weight-stability intervals for the GMES winner (legacy_text)

| Criterion (base weight 0.25) | Interval keeping Grok 4.20 Beta as #1 |
|---|---|
| Speed | **0.05 – 0.29** |
| Latency | 0.00 – 0.94 |
| Context | **0.22 – 1.00** |
| Price | 0.00 – 0.70 |

- **Raising the speed weight from 0.25 to 0.29, or lowering the context weight from 0.25 to 0.22, changes the recommended model.**
- Under VIKOR, the winner's intervals are 0.20–0.30 for speed and 0.21–0.29 for context.
- So the headline recommendation sits within a few hundredths of a weight from a different answer. These are exactly the "weight-stability intervals" of O'Shea et al. (2026), cited by the submitted paper but never computed.

### 3.4 Rank reversal when one model is removed (equal weights)

| Dataset | Method | Removals that change any pairwise order | Removals that change the leader | Example |
|---|---|---|---|---|
| legacy_text | GMES (production, P2-0) | 1.4% | 1 | Removing o1-pro (rank 291 of 291) changes the leader |
| legacy_text | TOPSIS | 77% | 1 | Removing the leader makes the old #3 overtake the old #2 |
| legacy_vision | SAW-rank | 100% | **6** | Removing GPT-5 Nano (rank 22) changes the leader |
| legacy_search | VIKOR | 14% | 1 | Removing Compound Beta Mini (rank 11) changes the leader |
| openrouter_all | VIKOR | 0% | 0 | — |

- **Every normalised method can let an irrelevant model change which of two other models is better.** The effect is strongest for rank-based and TOPSIS normalisation, which re-scale every time the pool changes.
- One detail: production GMES normalises input and output price separately. Its reversal (o1-pro) disappears when price is blended before normalising (SAW-minmax row in `rank_reversal.csv`). How the cost criterion is built is itself a hidden analyst choice that can change the answer.

## 4. Conclusions for the paper

1. **A multi-criteria efficiency score of LLMs is not a property of the models alone.** With the same data and equal weights:
   - four different models can be "best" depending on the method;
   - the published winner is first under fewer than half of plausible weightings;
   - a 0.04 change in one weight changes the recommendation;
   - deleting an irrelevant model can change the leader.
2. Min–max scoring of real catalogues is dominated by outliers: 2M-token context and $150–$180 per 1M-token prices. This holds on the reproducible public snapshot as well as on the legacy data.
3. Practical rule for the managerial section, to be stated with these numbers:
   - report rank acceptability (SMAA b¹), not a single winner;
   - use outlier-resistant normalisation;
   - fix the candidate pool before scoring;
   - give the weight-stability interval of any recommendation.
4. This settles C2 on catalogue data. C1, whether any of these rankings track measured energy, needs the GPU measurements (P2-3 to P2-5). The same toolkit is then re-run on the measured pool, using measured energy, accuracy, throughput and time to first token as criteria.

## 5. Limitations of this step

- The public snapshot has only price and context. Speed and latency are null without a key (P2-1, §5), so its robustness results are for three criteria.
- SMAA uses a uniform weight prior. Other priors, such as ordinal weight information, can be added if a reviewer asks.
- Legacy results are on unverifiable data, so they go to the appendix. The public snapshot and, later, the measured pool carry the main text.

## 6. Next step

The GPU part: P2-3 (meter validation on a new card), P2-4 (per-model energy calibration) and P2-5 (task benchmark). A preregistration is frozen before P2-5. The GPU requirements are in the message to the user.
