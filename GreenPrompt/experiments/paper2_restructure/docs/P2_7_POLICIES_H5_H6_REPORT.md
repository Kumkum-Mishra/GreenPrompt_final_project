# P2-7 report: cascade threshold (H5) and model-selection policies (H6)

Date: 19 Dec 2026. Inputs: P2-5 measured per-item energy and correctness (pass 1, 800 items × 14 models).
Analysis: frozen `analysis/p2_analyze.py`, run once (`outputs/p2/p2_7_cascade.csv`, `p2_7_policies.csv`,
`summary.json`). Split: 400 calibration and 400 test items, stratified by task (seed 42), fixed before any data.
Every policy was fitted on the calibration half and evaluated only on the test half.

## Question

Can a selection policy save energy against always using the most accurate model, without losing more than 5 pp of
accuracy? And does the break-even rule q* = 1 − (E_s1 + E_s2)/E_large predict when an agreement cascade pays?

## Who the policies picked (calibration half)

- **Always-large** (highest calibration accuracy): gemma4:26b. It is also the 5th cheapest model per correct answer
  (P2-5), so it is a strong baseline that is hard to beat.
- **Catalogue-GMES** (top catalogue score): also gemma4:26b, so it equals always-large.
- **Always-small**: ministral-3:3b.
- **Task-aware smallest-adequate** (the lowest-energy model within 5 pp of the best):
  - GSM8K, SQuAD and MBPP: qwen3:30b-a3b;
  - MMLU: gemma4:26b.
- **DGMES** (production prompt-feature weights on measured speed, latency, context and price): llama3.2:3b for 609 of
  800 prompts and gemma4:26b for 191. The weights favour speed and latency, and llama3.2:3b is the fastest model.

## Results on the test half (400 items)

| Policy | J per item | Saving vs always-large (95% CI) | Accuracy | Δ accuracy, pp (95% CI) | Guard (> −5 pp) |
|---|---|---|---|---|---|
| Always-large (gemma4:26b) | 192 | — | 0.908 | — | — |
| Catalogue-GMES (= always-large) | 192 | 0 | 0.908 | 0 | Pass |
| Task-aware smallest-adequate | 169 | **12.0% (8.6 to 15.2)** | 0.878 | −3.0 (−5.25 to −1.0) | **Fail (by 0.25 pp)** |
| DGMES | 98 | 48.9% (44.5 to 52.9) | 0.735 | −17.3 (−21.0 to −13.5) | Fail |
| Always-small (ministral-3:3b) | 132 | 31.5% (24.7 to 37.9) | 0.758 | −15.0 (−19.0 to −11.0) | Fail |
| Agreement cascade (preregistered) | 529 | −175% (−187 to −164) | 0.908 | 0.0 | Pass |
| Cascade, two cheapest models (exploratory) | 270 | −41% (−51 to −30) | 0.895 | −1.3 (−2.8 to 0.3) | Pass |
| Oracle (cheapest correct model per item) | 85 | 55.9% (50.5 to 60.9) | 0.975 | +6.8 | (reference only) |

## H5: the break-even rule predicts the cascade's sign. Supported (4 of 4 tasks)

| Task | s1, s2 | q* (cal) | q (test) | Predicted | Observed saving (test) |
|---|---|---|---|---|---|
| GSM8K | qwen3:30b-a3b, gemma4:26b | −0.93 | 0.03 | no saving | −89% |
| MMLU | gemma4:26b, mistral-small3.2:24b | −2.29 | 0.19 | no saving | −257% |
| SQuAD | qwen3:30b-a3b, gemma3:4b | 0.09 | 0.33 | no saving | −32% |
| MBPP | qwen3:30b-a3b, gemma4:26b | −0.79 | 1.00 | no saving | −181% |

- The preregistered cascade runs the two cheapest adequate models on every item, and runs the large model as well when
  they disagree. Here the large model is itself one of the cheapest adequate models. So E_s1 + E_s2 > E_large, and q* is
  negative in three tasks: no escalation rate can make the cascade pay. The rule predicted a loss in all four tasks,
  and all four lost.
- MBPP's q = 1.00 comes from the agreement check: two programs agree only if they are identical after removing comments
  and blank lines, which two different models almost never produce (q = 0.89–0.94 in the exploratory variant). On code,
  an agreement cascade nearly always escalates.
- **Exploratory variant** (the two cheapest models overall, adequate or not): the rule again had the sign right in
  4 of 4 tasks.
  - It predicted the only saving: MMLU, with ministral-3:3b and mistral-nemo:12b, q* = 0.62 against q = 0.31. The
    observed saving was 18.6%, at −3 pp accuracy.
  - It predicted losses in the other three tasks, and all three lost.
- So the threshold works in both directions. The verdict is formally supported, but the preregistered test is weak,
  because only the "no saving" side was tested. The exploratory variant provides the one positive case.

## H6: not supported

The preregistered rule had two parts, and both fail:

1. **The task-aware policy saves energy (12.0%, CI 8.6–15.2%) but misses the accuracy guard narrowly.** The lower bound
   of its accuracy change is −5.25 pp against a guard of −5 pp. The loss comes from MBPP: qwen3:30b-a3b was within
   5 pp of gemma4:26b on the calibration half (82% vs 87%), but 7 pp behind on the test half. GSM8K lost 2 pp, SQuAD
   3 pp and MMLU none. Per task, the savings were 15% on GSM8K, 58% on SQuAD and 19% on MBPP.
2. **DGMES saves more energy than the task policy (48.9% vs 12.0%), the opposite of the prediction.** It does so by
   sending 76% of prompts to llama3.2:3b and giving up 17 pp of accuracy. Its weights have no accuracy term, so its
   saving is the saving of choosing a weaker model. The preregistered comparison looked only at savings; under the
   accuracy guard that both policies were meant to meet, DGMES fails by a wide margin.

**Exploratory (not preregistered): tighter adequacy margins do not help.** With a margin of 1–3 pp on the calibration
half, the policy picks qwen3:32b for MMLU. That loses 0.8–2.0 pp and spends about 80% more than always-large. The 5 pp
margin was the only one that saved energy.

## Findings

1. **No policy beat a single efficient model.** Once the most accurate model is also an efficient one (an MoE model with
   4B active parameters), the realistic policies either lose accuracy (DGMES, always-small, and narrowly the task
   policy) or spend more (both cascades).
2. **Per-prompt routing has large headroom that the tested policies do not reach.** The oracle saves 56% and gains
   7 pp. Some model is cheaper and correct for most items, but the policies cannot tell which in advance.
3. **The break-even rule is a useful planning tool.** From calibration-half energies alone, it tells an operator whether
   a cascade can pay before deploying it. In this pool the answer was mostly "no", and the rule was right every time.
4. **Agreement cascades do not suit code.** Two programs from different models almost never match textually, so the
   cascade nearly always escalates.
5. **The earlier DGMES method mostly trades accuracy for energy.** This is a negative result about the method of the
   rejected paper, and it should be stated plainly: its prompt-keyword weights ignore accuracy.

## Limitations

- 100 test items per task, so a single task's accuracy difference has an SE of about 4 pp. The MBPP calibration/test
  gap is within that noise.
- The pool contains two strong MoE models. With a pool of dense models only, always-large would be far more expensive
  and the policies would have more to save. This is a property of the frozen pool, not a tuning choice.
- The cascade uses exact answer agreement, as preregistered. Semantic agreement for SQuAD or test-based agreement for
  MBPP could escalate less and is left to future work.

## Deviations

None. The two-cheapest cascade and the margin sensitivity are exploratory and labelled as such. The two-cheapest
cascade was declared as exploratory in the analysis addendum (item 8) before the data; the margin sensitivity was added after.

## Decision

H5 and H6 are evaluated. All preregistered experiments of Paper 2 (P2-0 to P2-7) are complete. The next step is
writing.
