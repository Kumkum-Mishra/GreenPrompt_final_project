# P2-9: Multi-criteria rankings with and without the energy criterion (exploratory)

**Date:** 2026-12-19. **Type:** post hoc, not preregistered; no new GPU data.
**Script:** `analysis/p2_mcdm_decomposed.py` (reads only `outputs/p2/p2_6_attributes.csv`; the frozen `p2_analyze.py` is unchanged).
**Outputs:** `outputs/p2_9/` (sets_summary, winners, method_tau, smaa, stability, external_validity, summary.json).

## Why

A reviewer pointed out that Section 4.6 and Table 7 ranked models on six measured criteria that **included energy per correct answer (E_correct)**, which is the quantity the selection is meant to find. The agreement of five methods on an energy-efficient winner is therefore partly circular. It cannot serve as evidence that measured inputs fix the instability of multi-criteria model rankings.

## Design

Same five methods (SAW with min–max, log min–max and rank normalisation; TOPSIS; VIKOR), same Dirichlet weight sample (10,000 draws, seed 42) and same stability grid as preregistration §6. The criterion sets:

| Set | Question | Criteria | Energy an input? |
|---|---|---|---|
| catalogue | Q1 validation | price (mean of in/out), context | No |
| operational | Q1 validation | accuracy, speed, latency, context | No |
| operational_price | Q1 validation | accuracy, speed, latency, price, context | No |
| timing_only | Q1 decomposition | speed, latency | No |
| accuracy_context | Q1 decomposition | accuracy, context | No |
| full_six | Q2 decision analysis | E_correct, accuracy, speed, latency, price, context (= old Table 7) | Yes |
| outcome_pair | Q2 decision analysis | E_correct, accuracy | Yes |

For sets without energy, each method's equal-weight ranking was then compared with measured −E_correct. This is a genuine out-of-sample check, because energy was not an input. Kendall τ was computed across the 14 models, with a one-sided model-level permutation p (10,000 permutations). Also recorded: the winner's rank by E_correct, whether it lies on the accuracy–energy Pareto front (llama3.2:3b, qwen3:30b-a3b, gemma4:26b), and the share of SMAA weightings whose first-ranked model is on that front.

## Results

| Set | Distinct winners (5 methods) | τ between methods | SMAA b¹ of winner | First-ranked model on Pareto front (share of weightings) | τ with −E_correct (perm. p) |
|---|---|---|---|---|---|
| catalogue | 2 (gemma4:26b ×4; mistral-nemo:12b, SAW-log) | 0.89–0.98 | 0.64–0.68 | 0.33–0.68 | 0.18–0.24 (0.13–0.20) |
| operational | 2 (gemma4:26b ×4; qwen3:30b-a3b, TOPSIS), both on the front | 0.54–0.91 | 0.32–0.74 | 0.94–1.00 | 0.41–0.69 (≤ 0.024) |
| operational_price | 1 (gemma4:26b) | 0.63–0.93 | 0.52–0.88 | 0.66–0.92 | 0.25–0.57 (0.001–0.12; VIKOR 0.12) |
| timing_only | 1 (llama3.2:3b) | 0.87–0.98 | 1.00 | 1.00 | 0.69–0.74 (< 0.001) |
| accuracy_context | 1 (gemma4:26b) | 0.96–1.00 | 1.00 | 1.00 | −0.27 to −0.22 (0.86–0.91) |
| full_six (decision) | 1 (gemma4:26b) | 0.54–0.95 | 0.47–0.84 | 0.66–0.93 | n/a (energy is an input) |
| outcome_pair (decision) | 2 (gemma4:26b, qwen3:30b-a3b) | 0.32–0.77 | 0.41–0.63 | 1.00 | n/a |

Stability intervals (SAW min–max, one weight varied from equal weights): operational, the winner is unchanged for latency in [0, 0.44], speed in [0.04, 0.86], and accuracy and context over the full range. Full six: latency in [0, 0.49] and E_correct in [0, 0.68]; every other weight can move to 0. Catalogue: the winner changes if the context weight falls below 0.34 (base 0.5).

## Interpretation

1. **The old Table 7 claim is partly circular and must be reframed.** With E_correct as an input, agreement on an energy-efficient winner is expected. It belongs in the paper as a decision analysis, not as validation.
2. **Without energy as an input, measured operational criteria still choose energy-efficient models.** Four of five methods pick gemma4:26b and TOPSIS picks qwen3:30b-a3b. Both are on the accuracy–energy Pareto front, and a front model ranks first under 94–100% of weightings. The rankings correlate with measured E_correct (τ = 0.41–0.69, p ≤ 0.024) even though energy was never an input.
3. **On the same 14 models, catalogue inputs are not unstable. They are uninformative.** The methods agree with each other (τ = 0.89–0.98) and four of five pick gemma4:26b. Their rankings do not track energy, however (τ = 0.18–0.24, p ≥ 0.13), and a Pareto-front model ranks first under only 33–68% of weightings. The earlier statement that "most instability came from catalogue inputs" compared a flawed 770-record catalogue with a different model set and does not survive a like-for-like control. **What measurement adds is validity, not stability.**
4. **The energy information in the operational set comes from measured timing.** Speed and latency alone track energy closely (τ ≈ 0.7) but pick the cheapest, least accurate model. Accuracy and context alone run against energy and pick the most accurate model. Together they land on the front. Speed is not independent of energy, since decode energy is roughly power × decode time, so it is a cheaper proxy measured on the same hardware, not independent evidence. The practical consequence is that locally measured throughput carries information that public catalogues lack. This is consistent with H1b (τ = 0.65).
5. **Gemma4:26b as the catalogue's pick is a coincidence of this pool.** It has the longest context and a low price. It is the most accurate model, but accuracy is not in the catalogue score.

## Effect on the paper

- Contribution C3 rewritten: measured operational criteria lead multi-criteria methods to energy-efficient choices without using energy, whereas catalogue criteria give consistent but uninformative rankings. Old wording removed: "instability came mostly from catalogue inputs".
- Section 4.6 split into Q1 (validation, energy excluded) and Q2 (decision analysis, energy included); Table 7 rebuilt from `outputs/p2_9`; the earlier-catalogue comparison moved to one sentence plus Supplementary Appendix A.
- Labelled exploratory throughout; preregistered §6 results are still reported (now as the decision analysis).

---

# P2-9b: Model-level inference for H1, H1b and H3 (exploratory)

**Script:** `analysis/p2_model_level.py` → `outputs/p2_9/model_level.csv`.

**Why.** A reviewer noted that H1 is labelled "Supported" because its item-bootstrap interval excludes 0. However, resampling items only describes measurement uncertainty in E_correct for these 14 models. It does not show that the association holds across the population of available models. The same applies to every τ-based hypothesis.

**Method.** τ across the 14 models, with a percentile 95% interval from resampling models with replacement (2,000 resamples) and a one-sided permutation p (10,000 permutations; H1 and H1b only, since H3's null is τ ≥ 0.8, not 0).

| Hypothesis | τ | Measurement level: item bootstrap (preregistered) | Model level: model bootstrap | Permutation p |
|---|---|---|---|---|
| H1 catalogue score vs −E_correct | 0.21 | 0.19–0.23 → rule met | −0.27 to 0.70 → includes 0 | 0.17 |
| H1b measured composite vs −E_correct | 0.65 | 0.60–0.67 → rule met | 0.29 to 0.90 → excludes 0 | < 0.001 |
| H3 rank by c_d vs rank by E_correct | 0.69 | 0.69–0.74 → upper bound < 0.8, rule met | 0.46 to 0.90 → includes 0.8 | n/a |

**Interpretation.** H1 is a weak positive association for these models, but there is insufficient evidence that it generalises across models. H3 is the same: it holds for this pool, but the model-level interval cannot exclude agreement above the 0.8 threshold. Only H1b is supported at both levels. **Effect on the paper:** Table 6 gains a model-level column, and verdicts are stated as "Supported for this pool (measurement level); not established across models" for H1 and H3. The abstract, Results 4.4/4.5 and the Discussion are aligned with this. Preregistered verdicts are kept, not changed.

---

# P2-9c: Sensitivity to the strict answer-format rule (exploratory)

**Script:** `analysis/p2_grading_sensitivity.py` → `outputs/p2_9/grading_sensitivity.csv`, `grading_sensitivity_summary.json`.

**Why.** The reviewer asked how strict format rules affect model comparisons. **Method:** an upper bound in which every first-pass answer that failed the format rule is counted as correct, as a perfectly lenient grader would. Because pooled E_correct = mean E_req / accuracy, the bound is exact.

| Quantity | Strict (as reported) | Lenient upper bound |
|---|---|---|
| Accuracy range | 0.705–0.896 | 0.750–0.925 |
| Largest accuracy gain | — | 12.0 pp (llama3.2:3b; 26.6% of its answers broke the format rule) |
| τ of accuracy ranking, strict vs lenient | — | 0.72 |
| τ of E_correct ranking, strict vs lenient | — | 0.98 |
| E_correct spread | 7.4× | 8.6× |
| Accuracy–energy Pareto front | llama3.2:3b, qwen3:30b-a3b, gemma4:26b | unchanged |
| Smallest-adequate pick (pooled) | qwen3:30b-a3b | unchanged |

**Interpretation.** Strict grading moves accuracy rankings noticeably, mostly for the small llama models. It does not move the energy comparison, the Pareto front or the recommendation, because energy differences between models (7×) are far larger than the accuracy changes (≤ 12 pp). Reported in Section 4.3, Limitations and Supplementary Appendix C.
