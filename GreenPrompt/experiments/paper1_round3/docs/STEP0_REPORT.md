# Step 0 report: GPU energy meter validation

**Date:** 16 Dec 2026
**Status:** PASS, with one pre-registered criterion amended (see §4.1). All later experiments may now collect energy numbers.
**Raw data:** `experiments/paper1_round3/runs_gpu/g0/`
**Scripts:** `experiments/paper1_round3/gpu/gpumeter.py`, `g0_validate.py`, `g0b_supplement.py`

---

## 1. Why this step exists

Reviewer 2 showed that the old energy numbers were time multiplied by a constant. Every downstream cell implied 9.7–10.8 W. CodeCarbon in process mode on the Mac did not see the Ollama server process and fell back to a CPU-load/TDP estimate.

So no new energy number is trusted until we show three things:

1. The meter sees the model's work: power under a request is clearly above idle.
2. The meter scales with load.
3. Its readings are repeatable enough to separate the interventions we plan to compare.

The Mac powermetrics route was dropped because the laptop cannot carry the load. All new runs use a rented GPU and NVIDIA's on-board energy counter (NVML).

## 2. Setup

| Item | Value |
|---|---|
| Host | vast.ai instance 66176360, unprivileged Docker container |
| GPU | NVIDIA A100-PCIE-40GB, driver 615.78.08, VBIOS 92.00.90.00.08, power limit 250 W, persistence mode on |
| CPU (host) | AMD EPYC 7F52 16-core (not metered, see §6) |
| OS | Linux 6.8.0, glibc 2.39 |
| Server | Ollama 0.40.22, `OLLAMA_KEEP_ALIVE=30m` |
| Model 1 | `llama3.2:latest` (3B), blob `dde5aa3fc5ff…`, identical to the Mac copy used in rounds 1–2 |
| Model 2 | `mistral:7b-instruct-v0.3-q4_0`, blob `ff82381e2bea…`, identical to the Mac copy. `mistral:latest` on the GPU host pointed to a newer model, so we pinned this tag. |
| Decoding | temperature 0, seed 42, `num_predict` 64 |
| Meter | `nvmlDeviceGetTotalEnergyConsumption`: a cumulative mJ counter for the whole GPU board. Read before and after each window; the difference is the energy. A 50 ms power sampler runs alongside as a cross-check. |
| Run start | 2026-12-16 08:26:36 UTC |

**How to rerun:** on the GPU host, run `python g0_validate.py ../runs/g0`, then `python g0b_supplement.py ../runs/g0` (from `gpu/`, with Ollama serving).

## 3. What was run

**Main run (`g0_validate.py`):**

1. Idle, no model loaded: 5 windows of 20 s.
2. Load ladder: a square matrix multiply loop at sizes 256, 1024, 2048, 4096 and 8192, 15 s each, run in a child process.
3. For each model:
   - warm-up request;
   - idle with the model loaded: 3 windows of 20 s;
   - a block of 10 short "Explain in about 50 words…" requests, each in its own energy window;
   - the same requests under CodeCarbon (process mode) for comparison;
   - unload.

**Supplement (`g0b_supplement.py`), added after the main run:**

4. A duty-cycle ladder: the 8192 matrix multiply switched on for 0, 25, 50, 75 or 100% of each period, 15 s per level.
5. A cold-start check: a warm request, then waits of 0, 5, 10, 20 and 40 s before the next request. Records prefill time.
6. A repeat-count check: one prompt repeated 1, 3, 5 or 10 times back to back, 8 trials per setting. Records the coefficient of variation (CV) of energy per request.

## 4. Results

### 4.1 Does the meter scale with load?

**Matrix-size ladder (pre-registered criterion): FAILED as designed.**

| Matrix size | 256 | 1024 | 2048 | 4096 | 8192 |
|---|---|---|---|---|---|
| Mean power (W) | 60.0 | 239.9 | 229.1 | 245.2 | 238.7 |

From size 1024 upward the A100 is already at its 250 W power cap. The card then throttles clocks to stay under the cap, so power stops rising and wobbles by ±8 W. The criterion "power rises with every step" was a flaw in my test design, not in the meter: a bigger matrix does not mean more power once the card is capped. The automatic verdict in `verdict.json` reads `pass: false` for this reason only, and the paper's supplementary material will say so.

**Duty-cycle ladder (replacement test): PASSED.**

| Duty cycle | 0% | 25% | 50% | 75% | 100% |
|---|---|---|---|---|---|
| Mean power (W) | 33.8 | 102.8 | 148.8 | 183.2 | 235.5 |

Power rises strictly with the share of time the GPU is busy, from idle up to the cap. This is the right test for a capped device: it varies how much work is done rather than how big each piece is.

### 4.2 Does the meter see the model's work?

| | llama3.2 (3B) | mistral 7B |
|---|---|---|
| Idle, nothing loaded (W) | 31.59 (SD 0.03) | same |
| Idle, model loaded (W) | 34.40 (SD 0.06) | 34.31 (SD 0.06) |
| Detection threshold: loaded idle + 5 SD (W) | 34.67 | 34.62 |
| Mean power during warm requests (W) | 197 | 234 |
| Energy per warm request, gross (J) | 51.6 (SD 10.8) | 87.8 (SD 14.1) |
| Energy per warm request, net of loaded idle (J) | 42.6 | 74.7 |
| Output tokens per request (mean) | 58 | 61 |
| Net energy per output token (J) | 0.73 | 1.23 |

Requests draw 5–7 times the idle power. The 7B model costs about 1.7 times as much per token as the 3B model, which is the direction we expect. Keeping a model loaded costs about 2.8 W over a bare idle card.

**Counter vs sampled power:** integrating the 50 ms power samples over the run gives the same energy as the counter within 0.60%. The counter updates every 0.12 s (median).

**Consistency check:** the 10 per-request windows sum to the block window (llama 721.5 J vs block 742.0 J, the gap being inter-request overhead; mistral 1180.3 J vs 1180.3 J).

### 4.3 Repeatability and how many repeats we need

| Back-to-back repeats per measurement | 1 | 3 | 5 | 10 |
|---|---|---|---|---|
| Energy per request (J) | 47.2 | 50.8 | 48.9 | 47.7 |
| CV across 8 trials | 0.271 | 0.090 | 0.068 | 0.020 |

A single short request (about 0.25 s) spans only about two counter updates. Its energy is therefore coarse: the warm llama requests fall into two clusters, 35–39 J and 53–61 J. Averaging over back-to-back repeats removes this:

- 3 repeats bring the CV under 10%;
- 10 repeats bring it to 2%.

The mean stays at 47–51 J whatever the repeat count, so repeating does not bias the result.

### 4.4 Cold start

In the main run, the first request after 60 s of loaded idle had a prefill time of 6.7 s (llama) and 9.5 s (mistral). Warm requests take 0.007–0.012 s. Those first requests cost 257 J and 390 J, about five times a warm request.

The supplement did not reproduce this for gaps up to 40 s (prefill 0.012–0.017 s at all gaps). The slow first request therefore follows either a gap longer than 40 s or the first real request after the model loads. We did not isolate which, and we do not need to: the protocol below makes it irrelevant.

### 4.5 CodeCarbon on the GPU

| Model | Window (s) | NVML (J) | CodeCarbon GPU (J) | CodeCarbon CPU power (W) |
|---|---|---|---|---|
| llama3.2 | 2.67 | 509.9 | 509.9 | 2.7 |
| mistral 7B | 3.77 | 838.3 | 838.3 | 2.5 |

CodeCarbon's GPU figure matches NVML exactly, because CodeCarbon reads the same NVML counter. This is agreement, not an independent check.

Its CPU figure (2.5–2.7 W) is still the CPU-load/TDP estimate. That estimate caused the round 2 problem, and here it is too small to matter.

**What this means for the paper:** on a GPU host, CodeCarbon's GPU term is a real measurement. On a CPU-only host with a separate server process, the setup used in round 2, process mode misses the server's work. We will state this boundary in Methods and in the response letter.

## 5. Protocol rules for every later experiment

These follow directly from §4. They go into `preregistration.md` and the harness.

1. **Meter:** NVML board energy counter, read at the start and end of each window. The 50 ms power sampler stays on as a cross-check.
2. **Warm-up:** send one unmeasured request to the same model immediately before every measured block. Never measure after an idle gap longer than 30 s without a fresh warm-up.
3. **Repeats:** measure each (prompt, condition) as at least 5 back-to-back repeats at temperature 0 and divide by the count. Use 10 when a window would otherwise be shorter than about 2 s.
4. **Net energy:** report gross energy, and net energy = gross − (loaded-idle power × window seconds). Measure loaded idle (3 × 20 s) once per model per session.
5. **Order:** randomize condition order within each item. Re-measure 25% of cells in a second pass to estimate drift.
6. **Pinned models:** use only the two blob digests in §2. Log `ollama --version` and the digests in every run's `meta.json`.
7. **Boundary statement:** energy is the GPU board only (GPU, its HBM memory and on-board power delivery). The host CPU, DRAM, PSU losses and cooling are excluded. Methods will state this, and no number will be presented as whole-server energy.

## 6. Limitations to carry into the paper

- **GPU board only.** Host CPU and DRAM are not measured. We are in an unprivileged container, so RAPL is not readable. During inference the host CPU mostly waits on the GPU; CodeCarbon's CPU estimate of about 2.7 W supports that, but it is an estimate, so we will not claim the omission is small.
- **One card, one instance.** Coefficients describe this A100 at a 250 W cap. Other GPUs will differ in level. The break-even method transfers; the numbers do not.
- **Coarse counter updates.** The counter updates about every 0.12 s, so very short windows must use repeats (§5, rule 3).
- **The pre-registered ladder failed.** We report this openly and explain the replacement test (§4.1).

## 7. Verdict

The NVML counter measures the model's work: requests run 5–7 times above idle, and the duty-cycle ladder rises monotonically. It agrees with integrated sampled power within 0.6%. With 5–10 repeats its measurement noise is 2–7%. Step 0 passes, and E1 (coefficient calibration) can start.

---

## Addendum (16 Dec): Step 0 repeated on the production card

The first card was released before E1 could run, so every result from E1 onward comes from a second instance (vast.ai 66247708). Step 0 was repeated on that card with the same two scripts (`gpu/g0_validate.py`, `gpu/g0b_supplement.py`). Data: `runs_gpu/g0_new/`.

**What changed.** Same GPU model (A100-PCIE-40GB, 250 W cap), same Ollama 0.40.22 and the same two model digests. The driver (580.126.09 instead of 615.78.08) and the host CPU (Intel Xeon Gold 6248R instead of AMD EPYC 7F52) are different. Ollama needs the CPU to launch each decode step, so this alone can shift per-token energy a little. For that reason **all experiments from E1 onward (E1, E2, E4) must run on this one instance**, and the coefficients are described as host-specific.

| | First card (EPYC host) | Production card (Xeon host) |
|---|---|---|
| Idle, nothing loaded (W) | 31.59 (SD 0.03) | 35.27 (SD 0.07) |
| Idle, model loaded (W), llama / mistral | 34.40 / 34.31 | 37.62 / 37.66 |
| Mean power during warm requests (W), llama / mistral | 197 / 234 | 197 / 224 |
| Net energy per warm request (J), llama / mistral | 42.6 / 74.7 | 44.0 / 66.9 |
| Net energy per output token (J), llama / mistral | 0.73 / 1.23 | 0.76 / 1.12 |
| Decode speed (tokens/s), llama / mistral | 246 / 188 | 230 / 181 |
| Counter vs integrated 50 ms samples | 0.60% | 0.16% |
| Duty-cycle ladder (W at 0, 25, 50, 75, 100%) | 34, 103, 149, 183, 236 | 38, 116, 167, 220, 249 |
| Repeat CV at 1 / 3 / 5 / 10 repeats | 0.27 / 0.09 / 0.07 / 0.02 | 0.22 / 0.07 / 0.04 / 0.02 |
| Matrix-size ladder | fails (250 W cap from 1024 up) | fails, same reason |

**Reading.** The meter behaves the same way on both cards: requests run 5–6 times above loaded idle, the duty-cycle ladder rises monotonically, the counter matches integrated samples, and 5 repeats bring noise to about 4–7%. Per-token energy differs between the two hosts by +4% (llama) and −9% (mistral). That is the size of host-to-host variation to quote when we say "coefficients are specific to one card and host". The first request after loading a model from this instance's disk is slow (one load took 96 s), which the warm-up rule (§5, rule 2) already covers.

**Verdict.** Step 0 passes on the production card. The protocol in §5 is unchanged.


---

## Addendum 2 (17 Dec): the card all final results come from (card 3)

The production card of Addendum 1 was released after E1 (its E2 run was lost unfinished). Its E1 output is kept for the record as `runs_gpu/e1_card2_superseded/` but is not used in the paper, because the rule is that coefficients and the experiments they predict must come from one card. Everything reported from here on (Step 0, E1, E2, E4) comes from **card 3**: vast.ai 66359112, A100-PCIE-40GB, driver 615.78.08, AMD EPYC 7F52 host, the same driver and CPU model as the first card. Data: `runs_gpu/g0_c3/`.

| | Card 1 (EPYC, 615.78) | Card 2 (Xeon, 580.126) | **Card 3 (EPYC, 615.78)** |
|---|---|---|---|
| Idle, nothing loaded (W) | 31.59 | 35.27 | 32.19 (SD 0.04) |
| Idle, model loaded (W), llama / mistral | 34.40 / 34.31 | 37.62 / 37.66 | 35.80 / 35.51 |
| Mean power in warm requests (W), llama / mistral | 197 / 234 | 197 / 224 | 191 / 203 |
| Net energy per output token (J), llama / mistral | 0.73 / 1.23 | 0.76 / 1.12 | 0.69 / 1.21 |
| Decode speed (tokens/s), llama / mistral | 246 / 188 | 230 / 181 | 249 / 162 |
| Counter vs integrated samples | 0.60% | 0.16% | 1.09% |
| Duty-cycle ladder (W at 0, 25, 50, 75, 100%) | 34, 103, 149, 183, 236 | 38, 116, 167, 220, 249 | 36, 106, 159, 201, 235 |
| Repeat CV at 1 / 3 / 5 / 10 repeats | 0.27 / 0.09 / 0.07 / 0.02 | 0.22 / 0.07 / 0.04 / 0.02 | 0.27 / 0.05 / 0.04 / 0.02 |

**Verdict.** Step 0 passes on card 3. Across the three cards, per-output-token energy ranges over 0.69–0.76 J (llama) and 1.12–1.23 J (mistral), a spread of about ±5%. The paper quotes this as the card-to-card variation.
