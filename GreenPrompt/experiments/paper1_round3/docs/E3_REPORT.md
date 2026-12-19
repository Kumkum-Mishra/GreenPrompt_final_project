# E3 report: rewriter rebuild (data leakage and limited data)

**Date:** 16 Dec 2026
**Status:** done, including the two-rater human audit (§4.6).
**Raw data:** `experiments/paper1_round3/runs_gpu/e3/`
**Scripts:** `experiments/paper1_round3/e3_rewriter/`
**Answers:** Reviewer 1 comment 7 (source re-split), Reviewer 2 comment 3 (CAPEF lengthened prompts, rewriter quality) and comment 6 (26.93% vs 13.30%, similarity measure named).

---

## 1. The problem

The FLAN-T5 rewriter reported BLEU 94.0, ROUGE-L 0.987 and exact match 0.85. Those figures came from 40 of 1,000 test rows. Two issues lay behind them.

1. **Leakage.** The 10,000 training pairs are 1,031 base prompts, each wrapped in 10 fixed polite-filler templates ("Can you please…", "…Thanks in advance"), with the base prompt as the target (`build_optimization_dataset.py`). The split was random by row, so sibling variants of the same base fell into both train and test. **99.7% of test targets appear verbatim as targets in the training split.**
2. **Limited and artificial data.** Only 1,031 distinct targets exist, and the only "verbosity" is 10 templates. The model can learn to strip those templates without learning to compress real prompts.

## 2. What we did

| Step | What | Script |
|---|---|---|
| Leakage ablation `v1_regroup` | Old 10k pairs, split by base prompt (825 train bases, no base in two splits), old recipe: input 128, target 96, 3 epochs, lr 3e-4, batch 16, best epoch by validation loss | `train_rewriter.py --mode v1_regroup` |
| New prompt pool | 20,412 human-written prompts: Dolly-15k `instruction` (CC BY-SA 3.0) and OpenAssistant oasst2 English first turns (Apache 2.0). After length filter (3–300 words) and exact dedup: 20,008. Near-duplicates (all-mpnet-base-v2 cosine ≥ 0.92) joined into 19,622 groups. Groups within cosine 0.92 of any test-tier item removed (4 groups). Split 80/10/10 by group, seed 42; **0 groups cross splits.** | `build_pool.py` |
| Teacher targets | Qwen2.5-14B-Instruct-AWQ under vLLM 0.35, greedy, fixed instruction plus 3 examples: keep every requirement, number, name and format request; copy code, data, quotes and URLs verbatim; remove only filler; do not answer; return unchanged if already concise. 21,731 prompts in about 6.5 min on the A100. The teacher is a different family from the two measured models. | `teacher.py` |
| Filters | A pair is kept only if: teacher finished normally, output not empty, not an answer, not longer (Llama-3.2 tokens), every number kept, every code span, URL and quote kept, cosine ≥ 0.80. Pass rate 83.7%. The main failure was "longer" (13.3%), mostly added punctuation or grammar fixes. Unchanged pairs capped at 25% of train and of validation. **Result: 9,448 training pairs from 9,341 distinct groups, 1,204 validation pairs.** | `filter_pairs.py` |
| Students | `v2`: FLAN-T5 Small, input 512 (was 128), target 384, lr 3e-4, batch 32, early stopping on validation loss (best epoch 2 of 4, val loss 0.354). lr 1e-4 was also tried and tied (0.354), so 3e-4 was kept; the choice used validation loss only. `v2_base`: FLAN-T5 Base, same data and recipe (best epoch 2, val loss 0.278). | `train_rewriter.py` |
| Evaluation | All models on all tiers with the same measures (§3). Decoding "common" = 5 beams, no n-gram blocking (main comparison). v1 models also run with the deployed decoding (no_repeat_ngram_size 3); results barely change. | `eval_rewriter.py` |
| Guard | Accept a rewrite only if it is strictly shorter and keeps every number, code span, URL and quote; otherwise send the original. Regex and token count on the CPU. Same rules as the teacher filter. | `guard_analysis.py` |

**Test tiers**

| Tier | Items | Seen in training by |
|---|---|---|
| T0_old_random | the old random-split test rows (1,000) | v1_old (siblings) |
| T0_old_group | old pairs whose base is held out (973) | nobody |
| T1_test | held-out groups of the new pool (1,993) | nobody |
| T2a_awesome | 500 awesome-chatgpt-prompts (CC0), 3–300 words: a corpus never used | nobody |
| T2b_oldbase | the 1,000 base prompts behind the old data | v1 models |
| T3 | 30 gold prompts, 100 GSM8K test questions, 100 SQuAD dev questions | nobody |

## 3. Measures

- **Token change:** Llama-3.2 tokenizer, mean per-prompt % with an item-bootstrap 95% CI (2,000 resamples).
- **Change categories:** share shortened, unchanged and lengthened.
- **Content checks:**
  - cosine similarity (all-mpnet-base-v2);
  - bidirectional entailment (cross-encoder/nli-deberta-v3-base, both directions predicted "entailment");
  - numbers kept;
  - verbatim spans kept;
  - input truncated by the rewriter's length limit.
- **Safe compression:** shortened AND cosine ≥ 0.80 AND numbers kept AND verbatim kept AND bidirectional entailment.
- **Reference scores:** BLEU, ROUGE-L and exact match, where a reference exists (old targets for T0; teacher outputs for T1).

**Naming the old similarity measure (Reviewer 2, comment 6):** the deployed pipeline's "semantic similarity" is **lexical**. It is the maximum of three scores: 0.65·SequenceMatcher + 0.35·Jaccard, 0.92 × the original's content-word coverage, and 0.6 × the candidate's coverage (`backend/optimizer/ranking_engine.py`). There is no embedding model and no NLI. The 0.50 rejection floor applies to that lexical score.

## 4. Results

### 4.1 Leakage alone did not inflate the old score; the task was too easy

| Model | Tier | Exact match to old target | BLEU | Mean token change |
|---|---|---|---|---|
| v1_old | T0_old_random (leaky) | 0.90 | 97.7 | −26.8% |
| v1_regroup | T0_old_group (bases held out) | 0.88 | 97.2 | −27.6% |

Removing the leakage lowers exact match by only 2 points. The model does not need to have seen a base prompt, because the 10 wrapper templates are the same in train and test, and stripping them is enough. The old metric measured template removal on synthetic data. It said nothing about real prompts.

### 4.2 Transfer to prompts that were never seen (common decoding)

| Tier | Model | Mean token change [95% CI] | Shortened | Unchanged | Lengthened | Numbers kept | Input truncated | Safe compression |
|---|---|---|---|---|---|---|---|---|
| T1 held-out natural | v1_old | −5.4% [−6.0, −4.8] | 0.26 | 0.71 | 0.04 | 0.99 | 0.01 | 0.16 |
| | v1_regroup | −3.0% [−3.6, −2.5] | 0.20 | 0.67 | 0.12 | 0.99 | 0.01 | 0.13 |
| | v2 | −6.2% [−6.9, −5.5] | 0.38 | 0.46 | 0.10 | 0.99 | 0.00 | 0.26 |
| | v2_base | −7.6% [−8.2, −6.9] | 0.41 | 0.42 | 0.10 | 0.99 | 0.00 | 0.27 |
| T2a unseen corpus | v1_old | −40.6% [−43.2, −38.0] | 0.87 | 0.13 | 0.01 | **0.67** | **0.65** | 0.15 |
| | v2 | −19.8% [−21.8, −17.6] | 0.90 | 0.06 | 0.04 | 0.88 | 0.05 | 0.42 |
| | v2_base | −23.0% | 0.92 | 0.04 | 0.03 | 0.90 | 0.05 | 0.45 |
| T3 gold-30 | v1_old | −3.4% [−8.8, 0.0] | 0.10 | 0.90 | 0.00 | 1.00 | 0.00 | 0.07 |
| | v2 | −13.1% [−20.1, −6.8] | 0.43 | 0.50 | 0.03 | 0.97 | 0.00 | 0.17 |
| | v2_base | −16.9% | 0.57 | 0.40 | 0.03 | 1.00 | 0.00 | 0.20 |
| T3 GSM8K | v1_old | −2.5% [−3.4, −1.7] | 0.43 | 0.83 | 0.00 | 0.98 | 0.00 | 0.35 |
| | v2 | −10.7% [−23.9, +9.0] | 0.86 | 0.16 | 0.03 | **0.71** | 0.00 | 0.41 |
| | v2_base | −19.4% | 0.93 | 0.05 | 0.00 | 0.80 | 0.00 | 0.46 |
| T3 SQuAD questions | v1_old | −0.3% | 0.02 | 0.98 | 0.00 | 1.00 | 0.00 | 0.02 |
| | v2 | −2.1% | 0.19 | 0.74 | 0.02 | 1.00 | 0.00 | 0.13 |
| | v2_base | −2.7% | 0.24 | 0.71 | 0.02 | 1.00 | 0.00 | 0.19 |

Full table: `eval_summary.csv` and `eval_summary_v2_base.csv`.

What this shows:

- **The old rewriter barely touches real prompts.** It leaves 71% of natural prompts, 90% of the gold prompts and 98% of SQuAD questions unchanged.
- **Its large reductions on long prompts are truncation, not compression.** On T2a, 65% of inputs exceed its 128-token limit. The rest of the prompt is silently dropped, so a third of the outputs lose numbers and only 33% pass the entailment check (64% for v2 on the same items). The old 128-token limit is a finding to report.
- **The new data roughly doubles the safe-compression rate** on natural and unseen prompts (0.16 → 0.26 on T1, 0.15 → 0.42 on T2a) and triples it on the gold set (0.07 → 0.17).
- **But the raw v2 student is not safe on math word problems.** It dropped a number or condition in 29% of GSM8K questions; for example, "If her shoes cost $80" disappeared. A few outputs fell into repetition loops ("in 14 days, in 14 days, …"); these give the +9% upper CI bound. FLAN-T5 Base reduces both problems but does not remove them (number loss 20%).

### 4.3 The guard makes the rewriter safe to deploy

| Tier | Model | Unsafe raw outputs | Accepted after guard | Mean token change after guard [95% CI] |
|---|---|---|---|---|
| T1 held-out natural | v2 | 0.11 | 0.37 | −7.0% [−7.5, −6.4] |
| | v2_base | 0.11 | 0.40 | −8.4% [−9.0, −7.8] |
| T2a unseen corpus | v2 | 0.27 | 0.68 | −12.9% [−14.3, −11.5] |
| | v2_base | 0.24 | 0.71 | −15.1% [−16.6, −13.6] |
| T3 gold-30 | v2 | 0.07 | 0.40 | −12.1% [−19.1, −6.0] |
| | v2_base | 0.03 | 0.57 | −17.0% [−24.1, −10.4] |
| T3 GSM8K | v2 | 0.31 | 0.58 | −8.8% [−11.5, −6.3] |
| | v2_base | 0.20 | 0.73 | −11.2% [−13.5, −9.1] |
| T3 SQuAD | v2 | 0.02 | 0.19 | −2.5% [−3.6, −1.4] |
| | v2_base | 0.02 | 0.24 | −2.8% [−4.0, −1.8] |

"Unsafe" means the output is longer, or a number or verbatim span was lost. After the guard, no output is longer and none loses a number or verbatim span, by construction. Lengthening falls from about 10% to 0, which directly fixes the problem Reviewer 2 raised (CAPEF lengthened prompts). Savings stay positive with CIs that exclude zero on every tier.

The guard cannot catch meaning changes that keep every number, such as a reordered condition or a dropped clause without digits. That is what the human audit is for (§4.6).

### 4.4 Why Experiment 3 said 26.93% and Experiment 4 said 13.30%

From the logged outputs (`exp4_gap_check.py`, output `exp4_gap_check.json`):

- **Same inputs.** Both experiments used the same 200 prompts with identical token counts.
- **Different outputs.** FLAN-T5's top beam alone cut 26.93% (mean per prompt; 25.36% pooled). The deployed pipeline cut 16.35% (mean per prompt; 13.30% pooled). Only 41.5% of outputs are identical.
- **The ranking caused the gap.** In 96 of 200 prompts the pipeline returned a *longer* candidate than the top beam; in 15 it returned a shorter one. The ranking score weights lexical similarity at 0.35 and token reduction at 0.30, with 0.17 for GCS reduction, which tracks token reduction. So candidates that keep more of the original wording win.
- **The constraint engine was not the main cause here.** Constraint suffixes appear in 7 pipeline outputs, against 4 in the original prompts and 4 in the top-beam outputs.

**Correction to the master plan:** §0 guessed the constraint engine caused the 26.93% vs 13.30% gap. The logs show the candidate ranking did. The constraint engine remains the cause of the GSM8K suffixes and the lengthened 30-prompt set. The two percentages also use two definitions (mean of per-prompt % vs % of pooled tokens); the letter must say which is which.

### 4.5 Measurement caveat: NLI is not a reliable absolute meaning check for instructions

On T0, v1 outputs match the correct reference 90% of the time, yet only 27–29% pass bidirectional entailment. The NLI model does not treat "Can you please X?" → "X." as entailment. NLI scores are therefore used only to compare models on the same items, never as an absolute "meaning preserved" rate. The absolute claim will rest on the human audit.

### 4.6 Human audit (two raters, blinded)

The two raters were the author and a co-author, rating separately. They covered 97 rewrites of 50 prompts; rows appear only where a model changed the prompt after the guard. Model identity was hidden. Inputs: `audit sheets/`; outputs: `runs_gpu/e3/audit_results.csv` and `audit_merged.csv`.

**Agreement:** Cohen's κ = 0.77 for "meaning preserved" and "requirement lost" (raw agreement 0.89), and κ = 0.65 for "content added" (raw 0.96). This counts as substantial agreement.

| Rewrites that changed the prompt | n | Meaning preserved (both raters) | Requirement lost (both / either rater) | Content added (both) |
|---|---|---|---|---|
| v1_old | 22 | 0.55 | 0.36 / 0.45 | 0.00 |
| v2 (Small) | 36 | 0.50 | 0.44 / 0.50 | 0.06 |
| v2_base | 39 | 0.51 | 0.31 / 0.49 | 0.05 |
| *by tier:* T1 held-out natural | 38 | 0.58 | 0.32 / 0.42 | 0.03 |
| T2a unseen corpus (long role prompts) | 28 | 0.32 | 0.64 / 0.68 | 0.07 |
| T3 task prompts (gold, GSM8K, SQuAD) | 31 | 0.61 | 0.19 / 0.39 | 0.03 |

What the audit shows:

- **A changed prompt is a coin flip on meaning.** For every model, about half of the rewrites that change a prompt drop something a human counts as a requirement: "from the passage provided", "bulleted list", a role, a condition, or a second question. The guard catches lost numbers and verbatim spans, but not these. The new data makes the rewriter change more prompts and save more tokens; it does not make each change safer.
- **Long, multi-part prompts (T2a) are the worst case** (32% preserved). Short task prompts (T3) do best (61%).
- **The old model also cuts off its own output.** 7 of its 22 changed rewrites stop mid-sentence, at its 96-token output limit (e.g. A008, A053). That is a second truncation defect, besides the 128-token input limit.
- **For the paper (H3):** a small fine-tuned rewriter, even rebuilt with clean, larger data and a rule guard, loses a human-judged requirement in roughly 30–50% of the prompts it changes. Input compression therefore carries a task-fidelity cost that token counts do not show. E4 measures this cost directly as task accuracy, and the decision procedure's accuracy guard exists for exactly this case. Report the audit as-is; do not tune the guard on these 97 rows, because they are the evaluation set.

## 5. Decisions carried forward

1. **FT-Rewriter (I2) = the v2 student plus the guard.** The rounds 1–2 checkpoint is retired and kept only for the comparison in this report.
2. **Small or Base?** Pre-registered rule: E1 meters both students' energy as a function of input length. I2 uses the student with the larger predicted net saving (c_p·ΔT_in − E_rw) on the E1 calibration items. No E4 data is used for this choice. Base compresses more and keeps numbers better but costs more per call, so the break-even model decides.
3. **Input limit 512.** In E4 the rewriter can take a whole GSM8K question or SQuAD question. Context passages stay with LLMLingua-2 (I3).
4. **Report the old numbers beside the new ones**, with the leakage figure (99.7%) and the truncation finding.

## 6. What goes into the manuscript and letter

- **Method:** training data (sources, licences, teacher, filters, group split, contamination check), student, guard, and named measures.
- **Results (H3):** tables §4.2 and §4.3 in compact form. Headline: "the original rewriter learned template removal on synthetic data. It left 71% of unseen natural prompts unchanged, and its larger reductions on long prompts came from truncating them at 128 tokens. Retrained on 9,448 teacher-distilled pairs from human-written prompts with a group split and a guard, it shortens unseen prompts by 7–17% without lengthening any and without losing numbers or verbatim content."
- **Response letter:**
  - R1.7: leakage quantified (99.7%), group re-split done, both results reported.
  - R2.3: why prompts lengthened (constraint suffixes) and how the guard prevents it.
  - R2.6: the 26.93% vs 13.30% explanation (§4.4), the lexical similarity named (§3), and δ = 0.50 on that lexical score.

## 7. Still open

- **Human audit:** done (§4.6).
- **Live constraint-flag check:** replaced by the logged-output analysis in §4.4, which answers the same question on the same 200 prompts. A live rerun is not needed unless a co-author wants it.

## 8. Limitations

- **Teacher style.** The targets carry the style and the mistakes of one 14B teacher. The filters catch lost numbers and verbatim spans but not every subtle change.
- **One seed per student.** Training is short (2–3 minutes), so a seed check can be added if a reviewer asks.
- **Tokenizer.** Token counts use the Llama-3.2 tokenizer. Mistral counts will differ slightly, and E4 uses each model's own counts from Ollama.
- **Short sources.** Dolly instructions are short (47% of passing teacher outputs were unchanged). The student therefore learns to leave short prompts alone, which is the safe behaviour, but it limits how much it can save on them.

---

## Addendum (16 Dec): FLAN-T5 Base retrained on the production card

The v2_base checkpoint was lost when the first instance was released. It was retrained on the production card with the same script, data, split and settings (`train_rewriter.py --mode v2 --base google/flan-t5-base --tag _base`) and re-evaluated with `eval_rewriter.py v2_base`. Files: `runs_gpu/e3/retrain_v2_base/`. The v2 (Small) checkpoint was copied intact (hash checked), so it is unchanged.

**Training reproduces.** Validation loss per epoch: 0.2955, 0.2763, 0.2932 (original: 0.2957, 0.2778, 0.2988). The best epoch is again epoch 2.

**Outputs are not bit-identical** (48.5% of 5,696 outputs match exactly), because GPU training is not deterministic across cards. Rates after the guard (mean Llama-token change, 95% CI):

| Tier | n | Original v2_base | Retrained v2_base | Accepted (orig → retrain) |
|---|---|---|---|---|
| T1 held-out groups | 1,993 | −8.4% (−9.0, −7.8) | −7.9% (−8.4, −7.3) | 0.40 → 0.39 |
| T2a awesome-prompts | 500 | −15.1% (−16.6, −13.6) | −14.7% (−16.1, −13.2) | 0.71 → 0.69 |
| T2b old base prompts | 1,000 | −17.3% (−18.4, −16.0) | −15.9% (−17.1, −14.8) | 0.70 → 0.70 |
| T3 gold-30 | 30 | −17.0% (−24.1, −10.4) | −11.4% (−18.0, −5.7) | 0.57 → 0.47 |
| T3 GSM8K questions | 100 | −11.2% (−13.5, −9.1) | −10.0% (−12.2, −8.0) | 0.73 → 0.75 |
| T3 SQuAD questions | 100 | −2.8% (−4.0, −1.8) | −2.0% (−3.1, −1.1) | 0.24 → 0.15 |

Every confidence interval overlaps the original one. The retrained model is slightly more conservative (about 0.5–1.5 points less reduction). The gold-30 gap is the largest but rests on 30 prompts. Without the guard, the retrained model's GSM8K reduction is −8.6% instead of −19.4%; the guarded figure barely moves, because the guard was already rejecting most of the original model's extra cuts. This is another reason why only guarded numbers are reported.

**Consequence.** From E1 onward, "FLAN-T5 Base" means this retrained checkpoint. The human audit (§4.6) rated v1_old and v2 (Small) outputs plus the original Base outputs. The retrained Base is close enough on every automatic measure that the audit's conclusion about Base still holds. The paper reports the retrained model's automatic numbers, and the audit as run.
