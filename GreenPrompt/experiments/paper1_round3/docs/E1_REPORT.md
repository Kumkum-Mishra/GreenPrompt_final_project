# E1 report: energy coefficients and break-even lengths (H1)

Date: 17 Dec 2026. Card 3: vast.ai 66359112, A100-PCIE-40GB, driver 615.78.08, AMD EPYC 7F52 host (Step 0 addendum 2 in `STEP0_REPORT.md`). Every later experiment (E2, E4) runs on this same instance. Scripts: `gpu/e1_calibrate.py` (GPU), `gpu/e1_analyze.py` (local). Data: `runs_gpu/e1/`.

An earlier full E1 run on card 2 (Xeon host) is kept as `runs_gpu/e1_card2_superseded/` and serves as a replication (§6). The pre-registered FT-Rewriter choice was made on card 2, where both students were metered (§3.4).

## 1. Question

How much GPU board energy does one input (prefill) token cost, and one output (decode) token, for each target model? How much does each compressor cost? From these: when can a compressor pay for itself at a single use (break-even length L\*), and how many reuses does it need otherwise (N\*)?

## 2. What was run

**Part A, target models** (llama3.2 3B and mistral 7B, Ollama 0.40.22, `num_ctx` 16384, temperature 0):

- Grid: input length L ∈ {50, 250, 500, 1000, 2000, 4000, 8000} tokens × output cap ∈ {1, 16, 64, 256, 512} × 3 independent filler texts (SQuAD paragraphs from disjoint article sets). 105 cells per model.
- The prompt asks the model to count upward in words, which fills the output cap (mean output 512 tokens for llama and 508 for mistral at the 512 cap).
- Each cell is one block: an unmeasured warm-up, then back-to-back requests until at least 5 requests and 3 s (Step 0 rule). Each request starts with a random ID, so Ollama cannot reuse its prompt cache. Cell order is random (seed 42).
- Before each model: a check that it is fully on the GPU.

**Part B, compressors** (one at a time, Ollama models unloaded):

- FT-Rewriter v2 (FLAN-T5 Small, 5 beams, input up to 512, up to 384 new tokens, guard applied) on 80 real prompts: 40 T1 held-out, 20 awesome-prompts, 10 GSM8K and 10 SQuAD questions.
- LLMLingua-2 (xlm-roberta-large-meetingbank, rate 0.5) on the 21 Part A filler texts.

**Net energy** = block energy − settled loaded-idle power × seconds, divided by requests. "Settled" means the first 20 s idle window after activity is dropped (it reads 1–4 W high while the card cools; §5).

**Fit** per model: E = e0 + c_p·T_in + c_d·T_out (+ c_x·T_in·T_out). The interaction is kept only if it lowers the leave-one-text-out RMSE by more than 5%. CIs come from a block bootstrap (2,000 resamples).

## 3. Results

### 3.1 Target models (H1)

| | llama3.2 3B | mistral 7B |
|---|---|---|
| c_p, J per input token | 0.0227 (0.0220–0.0231) | 0.0432 (0.0427–0.0436) |
| c_d, J per output token | 0.780 (0.770–0.789) | 1.166 (1.158–1.175) |
| c_x, J per input × output token | 2.1 × 10⁻⁵ (1.8–2.3) | 2.7 × 10⁻⁵ (2.5–3.0) |
| e0, J per request | −3.2 (−4.4 to −2.1) | −1.1 (−2.3 to 0.1) |
| **c_d / c_p at mean context** | **36.5 (35.8–37.7)** | **28.5 (28.1–28.9)** |
| R² (105 blocks) | 0.9990 | 0.9996 |
| Leave-one-text-out RMSE, without / with interaction (J) | 12.5 / 5.7 | 15.4 / 5.5 |
| Prefill speed at L = 1000 (tokens/s) | about 11,000 | about 5,000 |
| Decode speed, L = 50 → 8000 (tokens/s) | 226 → 190 | 161 → 145 |
| Mean board power while serving (W) | 175 | 199 |

**H1 is supported.** One output token costs as much as 37 input tokens on llama3.2 and 28 on mistral, with tight CIs far from 1. The 7B model costs 1.9 times as much per input token as the 3B model, but only 1.5 times as much per output token.

**The interaction matters.** A decode token costs more as the context grows: 0.78 → 0.95 J on llama at 8,000 tokens of context (+22%), and 1.17 → 1.38 J on mistral (+19%). Decode speed falls in step. Consequence: removing an input token saves c_p plus c_x for every output token generated afterwards.

**Fit quality.** The small negative intercept comes from fitting a line through 1-token outputs. The median absolute relative error is 11% (llama) and 4% (mistral) for 1-token outputs, 4% and 2% at 64 tokens, and about 1% at 256–512 tokens. The model is accurate where the energy is.

### 3.2 Compressors

| | FT v2 (Small) | LLMLingua-2 |
|---|---|---|
| Inputs metered | 80 real prompts | 21 filler texts (46–8,480 tokens) |
| Mean time per call (s) | 0.67 | 0.16 |
| Net / gross energy per call, mean (J) | 14.6 / 38.9 | length-driven, below |
| b, J per input token | 0.36 (0.28–0.44) | 0.0097 (0.0094–0.0105) |
| a, J per call | −7.2 (poor fit, see text) | 5.9 (4.9–6.8) |
| r, input tokens removed (guard applied) | 3.8% | 51% |

- **The FT-Rewriter's cost follows its output, not its input.** Net energy per call by tier:
  - 51.5 J on the 171-token awesome-prompts (beam search writes a 145-token rewrite);
  - 5.6 J on GSM8K questions;
  - 1.3–1.8 J on short questions.

  It is a light, launch-bound GPU load: gross power is only 44–56 W against about 36 W idle, so its net energy is a small difference of two large numbers (§6). The line a + b·L is used only for its slope, which is decisive.
- **LLMLingua-2 is cheap and nearly linear.** Net energy per call:

  | Input (tokens) | ≤270 | 500 | 1,000 | 2,000 | 4,000 | 8,000 |
  |---|---|---|---|---|---|---|
  | Energy (J) | 5.5–6.1 (flat) | 11.7 | 16.5 | 25.5 | 47.6 | 84.3 |

  The steps follow its 512-token chunks. It always removes half the tokens, as designed.

### 3.3 Break-even (the H4 prediction for E4)

The single-use saving per removed input token is k = c_p + c_x·T_out. A compressor that removes a fraction r of an L-token input pays at a single use only if k·r·L > a + b·L, that is, L > L\* = a / (k·r − b), which requires k·r > b.

| Compressor | Target | k·r − b (T_out = 0) | L\* at T_out = 0 | L\* at T_out = 64 | L\* at T_out = 256 |
|---|---|---|---|---|---|
| FT v2 | llama3.2 / mistral | −0.355 / −0.355 | never | never | never |
| LLMLingua-2 | llama3.2 | +0.0018 | 3,201 (2,664–4,914) | 2,327 (2,008–3,006) | 1,279 (1,112–1,497) |
| LLMLingua-2 | mistral 7B | +0.0123 | 478 (410–544) | 446 (382–506) | 371 (315–423) |

Predictions for E4:

1. **The generative rewriter never pays at a single use.** FLAN-T5 Small spends 0.36 J per input token and removes about 4% of tokens, each worth only 0.02–0.04 J. Its reuse threshold N\* is about 276 uses on llama (135–526) and 145 on mistral (70–278).
2. **The token-classifier compressor pays above a length threshold, and the threshold is much lower for the larger model.** For mistral, LLMLingua-2 pays above about 450 input tokens. For llama3.2 it pays above about 2,300 tokens with short answers, or 1,300 tokens with 256-token answers. In E4 terms:
   - SQuAD with 64-token answers: mistral should save from the 500 level on, and llama only at 2,000, where the margin is small.
   - GSM8K with long outputs: llama's threshold falls to about 1,300, so the k = 8 and k = 16 levels (about 1,100–2,300 tokens of demonstrations) straddle it.
3. **Longer outputs lower the break-even length**, through the context × output interaction. Input compression and output length are therefore not independent levers.

Worked example (2,000-token context, 20-token answer, LLMLingua-2 removes 1,000 tokens):
- **llama3.2:** saves 1,000 × (0.0227 + 0.000021 × 20) = 23.1 J at a cost of 5.9 + 0.0097 × 2,000 = 25.3 J, a **net loss** of 2.2 J.
- **mistral:** saves 1,000 × (0.0432 + 0.000027 × 20) = 43.7 J, a **net gain** of 18.4 J per request.

### 3.4 Pre-registered FT-Rewriter choice

The rule fixed in the E3 report (§5) was: the student with the larger mean single-use saving over the 80 prompts and both models.
- It was applied on card 2, where both students were metered: v2 (Small) −7.0 J vs v2_base −24.6 J.
- The Base checkpoint was lost with card 2 and was not needed again.
- On card 3, Small's mean saving is −14.6 J (share of prompts with a positive saving: 0%).

**I2 in E4 is FT-Rewriter v2 (FLAN-T5 Small) + guard.** Base costs 3.6 times as much per call on the same prompts (card 2), so the choice cannot flip on another card.

## 4. E4 sizing

Measured speeds:
- SQuAD requests at 2,000 tokens take about 0.3 s.
- GSM8K requests with 150–250 output tokens take 1–1.5 s.
- About 3.5 measured blocks per item.

At n = 100 base items per workload (800 items per model), plus a 25% retest and the compressor stage, E4 takes about 10–11 GPU hours. n = 100 also gives an accuracy-guard CI of about ±4–5 pp, while n = 60 gives about ±6 pp, wider than the −5 pp margin. Fixed in `preregistration.md`.

## 5. Protocol finding: idle settling

The first 20 s idle window after activity reads high on both cards:
- card 3: 37.3, 40.1 and 37.2 W, against 34.4–36.6 W for the following windows;
- card 2: 2–5 W high.

The card is still cooling. Rule for all experiments: measure at least 3 idle windows and drop the first. E2 and E4 apply it; E4 records 4 windows at session start and end, and 2 at mid-session checks. Effect on the coefficients (tested on card 2): under 3%, and c_d/c_p moves by less than 0.5.

## 6. Replication on card 2 and what transfers

| | Card 2 (Xeon) | Card 3 (EPYC) |
|---|---|---|
| c_p llama / mistral (J/token) | 0.0231 / 0.0461 | 0.0227 / 0.0432 |
| c_d llama / mistral (J/token) | 0.803 / 1.182 | 0.780 / 1.166 |
| c_d / c_p llama / mistral | 37.0 / 26.9 | 36.5 / 28.5 |
| LLMLingua-2 b (J/token) | 0.0111 | 0.0097 |
| LLMLingua-2 L\* at T_out = 64, llama / mistral | 3,578 / 385 | 2,327 / 446 |
| FT v2 net energy per call (J) | 7.1 | 14.6 |
| FT v2 gross energy per call (J) | 39.1 | 38.9 |

The target-model coefficients agree within 2–6% across hosts, and every qualitative prediction is the same on both cards. The FT-Rewriter's identical outputs (100% match) cost about the same gross energy on both cards but twice the net energy on card 3, where the faster host CPU drives the GPU harder (56 W vs 46 W on the long prompts) over a shorter time. For light, launch-bound loads, net GPU energy depends on the host. The paper reports gross and net side by side for compressors and states this. No conclusion depends on it, because the FT-Rewriter's slope exceeds the per-token saving 8–15-fold on either card.

## 7. Limitations

- One card and host for all final numbers. Card-to-card spread: about ±5% on target models (Step 0 addendum 2).
- GPU board only. Host CPU and DRAM are not measured, nor the compressors' tokenisation on the CPU.
- The counting prompt fills the output cap. Natural stopping is measured in E2 and E4.
- The LLMLingua-2 line is fitted on 21 inputs. Below about 500 tokens its true cost is a flat 5.5–6 J. E4 meters LLMLingua-2 on every real input, so the observed break-even does not rely on the line.

## 8. Files

| File | Content |
|---|---|
| `runs_gpu/e1/target_blocks.csv`, `target_requests.csv` | 210 blocks, every request with token counts and timings |
| `runs_gpu/e1/compressor_blocks.csv`, `compressor_outputs.csv` | Compressor energy and outputs |
| `runs_gpu/e1/idle.csv`, `samples.csv`, `meta.json` | Idle windows, 50 ms power samples, versions and digests |
| `runs_gpu/e1/e1_coefficients.csv` | §3.1 |
| `runs_gpu/e1/e1_compressor_fit.csv` | §3.2 |
| `runs_gpu/e1/e1_breakeven.csv` | §3.3 (L\*, N\* with CIs at T_out = 0, 64, 256) |
| `runs_gpu/e1/e1_ft_choice.csv`, `e1_ft_items.csv` | §3.4 (card 3, Small only) |
| `runs_gpu/e1_card2_superseded/` | Card 2 run, including the two-student choice (`e1_ft_choice.json`) |
