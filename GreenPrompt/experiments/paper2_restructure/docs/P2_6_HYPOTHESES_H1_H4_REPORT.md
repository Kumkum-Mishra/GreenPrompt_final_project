# P2-6 report: catalogue scores, prices and size against measured energy (H1–H4), and MCDM on measured data

Date: 19 Dec 2026. Inputs: P2-4 coefficients, P2-5 measured table, the frozen OpenRouter snapshot 20261218T0643Z
(prices and context, P2-1). Analysis: frozen `analysis/p2_analyze.py`, run once (`outputs/p2/summary.json`,
`p2_6_attributes.csv`, `p2_6_h4_pairs.csv`, `p2_mcdm_*.csv`). Tests and decision rules as preregistered (§5–§6).

## Question

Do the quantities that model catalogues and MCDM rankings use (price, context, size, a composite score) tell a user
which model spends the least energy per correct answer?

## Results against the preregistered rules

| | Hypothesis | Estimate (95% CI) | Rule | Verdict | Holm p |
|---|---|---|---|---|---|
| H1 | Catalogue score ranks models like −E_correct | τ = 0.21 (0.19–0.23) | CI lower > 0 | Supported, weak | < 0.001 |
| H1b | Measured composite ranks models like −E_correct | τ = 0.65 (0.60–0.67) | CI lower > 0 | Supported | < 0.001 |
| H2 | Output price rises with c_d | ρ = 0.15, one-sided p = 0.30 | p < 0.05 | **Not supported** | 0.30 |
| H3 | Ranking by c_d differs from ranking by E_correct | τ = 0.69 (0.69–0.74) | CI upper < 0.8 | Supported | < 0.001 |
| H4a | c_d rises with active parameters | ρ = 0.94, one-sided p < 0.001 | p < 0.05 | Supported | < 0.001 |
| H4b | A smaller model has the higher E_correct (CI excludes 0) in ≥ 2 tasks | reversed pairs in all 4 tasks | ≥ 2 of 4 | Supported | — |

H4 is supported because both parts pass.

## Findings

### H1: a catalogue score barely tracks measured energy

- The GMES-form catalogue score (context and price only) agrees with energy per correct answer at τ = 0.21. The rule
  passes because the item bootstrap CI (0.19–0.23) is above 0.
- That CI only covers measurement uncertainty in E_correct. It does not cover the choice of 14 models. **Exploratory
  check (not preregistered):** a model-level permutation test of the same τ gives p = 0.17. So the agreement is
  small and cannot be told apart from chance across 14 models.
- Examples:
  - The cheapest model per correct answer, llama3.2:3b, is ranked 12th of 14 by the catalogue score.
  - qwen3.5:9b is ranked 2nd by the catalogue, because it lists a 262k context and a low price, but it is 10th by
    measured energy.
  - The catalogue's top pick, gemma4:26b, is 5th by energy but also the most accurate model. It is a good choice for
    reasons the catalogue score does not contain.
- **H1b:** a composite built from locally measured speed and latency, with the same context and price terms, reaches
  τ = 0.65 (model-level permutation p < 0.001). Measuring speed and latency on the deployment hardware recovers much of
  the energy ranking. Public catalogue attributes alone do not.

### H2: public price does not reflect energy

- Listed output price per token and measured decode energy per token are unrelated: ρ = 0.15 (p = 0.30).
- Input price vs c_p gives ρ = 0.20, and output price vs E_correct gives ρ = 0.08.
- Prices reflect provider, hosting and market choices, not the energy of the model on a given GPU. For example,
  llama3.2:3b lists the highest output price in the pool ($0.33 per 1M) and is the cheapest model per correct answer.
  qwen3:32b's price is similar ($0.28), and it spends 6.5 times as much.

### H3: per-token efficiency is not answer efficiency

- Ranking models by c_d (J per output token) and by E_correct agree only at τ = 0.69. The upper CI bound, 0.74, is
  below the preregistered 0.8.
- The gap comes from verbosity and accuracy, not per-token cost:
  - granite4.2:8b and llama3.1:8b have nearly the same c_d, but granite spends 2.3 times as much energy per correct
    answer because it writes twice as many tokens.
  - gemma4:26b has the lowest c_d in the pool (0.74 J) but is only 5th by E_correct, because it writes long answers
    (221 tokens on average).
- A per-token energy label, of the kind proposed for energy leaderboards, would mis-rank models for a user who pays per
  answer.

### H4: active size sets per-token cost, but size does not set energy per answer

- **(a)** c_d rises with active parameters:
  - ρ = 0.94 with all 14 models, and 0.96 without gemma4:26b, whose c_d is the least precise (P2-4).
  - With total parameters, ρ is only 0.50, because the two MoE models (25–30B total, 3–4B active) cost as much per
    token as the 3–4B dense models.
- **(b)** Smaller models often cost more per correct answer. Among pairs where the smaller model has the higher
  E_correct with a CI excluding 0:
  - by active size: 9 to 15 of 87 pairs per task;
  - by total size: 23 to 32 of 89 pairs per task;
  - in all four tasks under both definitions.
- Examples:
  - Pooled, gemma3:4b costs more per correct answer than llama3.1:8b and mistral-nemo:12b.
  - qwen3.5:9b costs more than gemma3:12b in all four tasks, and granite4.2:8b in three.
  - Pooled, every dense model costs more than gemma4:26b, which has 26B total parameters, except llama3.2:3b, ministral-3:3b
    and mistral-nemo:12b, which are less accurate.
- "Pick the smallest model" is therefore not an energy rule. The useful quantities are active parameters (per-token
  cost) together with measured answer length and accuracy.

### MCDM re-run on measured criteria (§6, descriptive)

- **Inputs:** six criteria (E_correct, accuracy, speed, latency, price, context) and five methods (SAW min–max, SAW-log,
  SAW-rank, TOPSIS, VIKOR), with SMAA-2 over 10,000 uniform weight vectors.
- **Same winner under all five methods with equal weights:** gemma4:26b. In P2-2, on catalogue data, five methods
  gave four different winners.
- **Robust winner (SMAA-2):** gemma4:26b ranks first under 47% (TOPSIS) to 84% (SAW min–max) of weightings, and in the
  top three under 70–96%. In the legacy catalogue pools (P2-2), the GMES winner ranked first under only 34–52%.
- **Wide stability intervals.** With each base weight at 1/6, gemma4:26b stays first when any single criterion's weight
  is lowered to 0. It also stays first when a weight is raised up to:

  | Criterion | Raised to |
  |---|---|
  | accuracy | 1.00 |
  | context | 1.00 |
  | speed | 0.84 |
  | E_correct | 0.68 |
  | price | 0.58 |
  | latency | 0.49 |

  In P2-2, by contrast, a change of 0.03–0.04 in one weight changed the winner.
- **Below the winner, the methods still disagree:**
  - Kendall τ between full rankings is 0.54–0.95, with VIKOR the outlier (0.54–0.67).
  - qwen3:30b-a3b is 2nd under the three SAW variants, but 6th under TOPSIS and 7th under VIKOR.
- **Interpretation:** measured criteria make the MCDM ranking far more stable than catalogue criteria. Most of the
  instability in P2-2 came from the inputs, not from the method. But a full ranking from one method is still not
  reliable; the robust outputs are the top model and the SMAA acceptability.

## What this means for the paper

1. Catalogue attributes (price, context, size) are poor proxies for inference energy. This is the central negative
   result: H1 is weak and not distinguishable from chance at the model level, H2 fails, and H4b shows reversals in
   every task.
2. Measuring speed and latency locally recovers much of the ranking (H1b, τ = 0.65), and the MCDM result becomes
   stable once its inputs are measured.
3. The right energy label is energy per correct answer on the user's task, not energy per token (H3).
4. Mixture-of-experts models change the size-energy relationship: total size is the wrong axis (H4a).

## Limitations

- One GPU type, one runtime (Ollama 0.40.22), Q4 quantisation; 14 open models. Prices are from one public snapshot.
- The H1/H1b/H3 CIs reflect item-level measurement uncertainty only, as preregistered. With 14 models, model-level
  uncertainty is larger; the exploratory permutation p-values are reported for that reason and will be labelled as such
  in the paper.
- The catalogue score is the GMES form on public attributes. It is not a reconstruction of the Yupp catalogue, which
  is no longer available (P2-0).

## Deviations

None for this analysis. The exploratory checks above (model-level permutation p, H4a without gemma4, price_in vs
c_p, price_out vs E_correct) are additions and are labelled as exploratory; they do not change any verdict.

## Decision

H1–H4 are evaluated. P2-7 (H5 cascade threshold and H6 policies) proceeds.
