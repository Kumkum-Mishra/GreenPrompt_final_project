# P2-3 report: Step 0 meter validation on the Paper 2 card

Date: 18 Dec 2026, 07:38–07:52 UTC.
Scripts: Paper 1 `g0_validate.py` and `g0b_supplement.py`, unchanged; SHA-256 values match `preregistration_hashes.txt`.
Data: `runs_gpu/g0/`.

## Question

Does the NVML board energy counter on this rented card see the model's work well enough to measure Paper 2? P2-4
and P2-5 run only if it passes.

## Platform

| Item | Value |
|---|---|
| GPU | NVIDIA A100-PCIE-40GB, 250 W limit, driver 615.78.08, VBIOS 92.00.90.00.08, persistence on |
| Host | AMD EPYC 7F52 16-core, 503 GB RAM; vast.ai instance, container `0ef5c5da16bf` |
| Serving | Ollama 0.40.22 on CUDA; Step 0 models pinned by digest (`llama3.2:latest` dde5aa3f…, `mistral:7b-instruct-v0.3-q4_0` ff82381e…) |
| Disk | 16 GB root, so models are kept on the 31 GB RAM disk `/dev/shm` and pulled one at a time (see Deviations) |

## Results

| Check | Criterion | Result | Verdict |
|---|---|---|---|
| a. Load ladder (fp16 matmul 256 → 8,192) | Mean watts rise with size | 64.0 → 220.6 → 230.8 → 235.8 → 239.8 W | **Pass** (monotone; Paper 1's first card was not) |
| b. Requests above loaded idle | Request W > idle + 5 SD | Llama 185.0 W vs 42.1 W idle (threshold 43.8); Mistral 223.9 W vs 41.5 W (threshold 42.8) | **Pass** (4.4× and 5.4× idle) |
| c. Counter vs integrated 50 ms power | Within 5% | 0.59% | **Pass** |
| Duty-cycle ladder (supplement) | Monotone | 42.0 → 107.8 → 158.4 → 202.7 → 229.0 W | Pass |
| Cold-start prefill | No penalty after short gaps | 0.017 s at 0 s gap, 0.013 s after 5–40 s | No effect |
| Counter update interval | – | 0.12 s median | As on Paper 1's cards |

Overall: `verdict.json` reports `pass: true`. Unloaded idle is 37.6 W (SD 0.01).

### Comparison with Paper 1's three cards (same protocol)

| Card | Llama net J per request | Mistral net J per request | Counter vs integrated | Repeat CV at 1 / 3 / 5 / 10 requests |
|---|---|---|---|---|
| **Paper 2 card** | **39.6** | **69.2** | **0.59%** | **0.257 / 0.041 / 0.115 / 0.032** |
| Paper 1, card 1 | 39.8 | 72.1 | 0.6% | 0.271 / 0.090 / 0.068 / 0.020 |
| Paper 1, card 3 (final) | 38.5 | 72.1 | 1.1% | 0.273 / 0.054 / 0.041 / 0.018 |
| Paper 1, Intel host | 41.3 | 66.4 | 0.2% | 0.215 / 0.071 / 0.043 / 0.021 |

Per-request energy on this card lies inside the range of Paper 1's cards: within 3% for Llama and 6% for Mistral.

## Note for the analysis

- The repeat CV at 5 requests (0.115) is higher than on Paper 1's cards, while at 3 and 10 requests it is normal.
  The supplement's requests are short (about 0.3 s each), so 5 of them last about 1.5 s, which is below the 3 s
  minimum used in Paper 2's blocks. With the 3 s rule, Paper 2 blocks are at least as long as the 10-request
  blocks here (CV 0.032).
- The host shows a steady load average of about 3.8 from processes outside the container, which may add noise.
- The 10% test-retest pass (ICC(2,1) per model) will measure the actual repeatability of benchmark blocks. It is
  reported in P2-5.

## Deviations

The root disk (16 GB) cannot hold the 14-model pool (about 150 GB). Models are therefore stored on the RAM disk
`/dev/shm` and handled one at a time: pull, measure, delete. The pipeline is `gpu/p2_pipeline_ramdisk.sh`, with its
SHA-256 appended to `preregistration_hashes.txt`. Scripts, settings, item order and block rules are unchanged.
No download runs during a measurement. Model storage location does not affect the GPU board energy of inference;
model load time is never inside a measured window, because every block is preceded by a warm-up request.

### D2: benchmark block length (decided from the smoke test, before any full-run data)

The frozen rule capped a benchmark block at 5 requests (`B_MAX_REPS = 5`). With short answers this gives very short
blocks: ministral-3:3b on MMLU ran 5 requests in 0.31 s. The counter updates only about every 0.11 s, so a short block
can miss the end of the activity. In the smoke test, the counter energy of each block was compared with energy
integrated from 50 ms power samples:

| Block length | Blocks | Median counter / integrated |
|---|---|---|
| ≤ 0.5 s | 5 | 0.812 (range 0.751–0.972); 0.960 with the integration window shifted 0.1 s earlier |
| 3–5 s | 19 | 1.027 |
| > 5 s | 31 | 1.004 |

Blocks of 0.5 s or less therefore read about 19% low, while blocks of 3 s or more agree with the integrated power. The cap
was raised from 5 to 200 requests, so that every benchmark block now runs until it reaches the preregistered minimum of
3 s, as in Paper 1's protocol. Nothing else changed. The new `gpu/p2_run.py` has SHA-256 `bcfb289e…5d89`, appended to
`preregistration_hashes.txt` with the reason. The full run started at 08:21 UTC on 18 Dec 2026 with this version.
Expected cost: up to about 4 extra GPU hours across 14 models in the worst case.

The smoke-test data were collected with the old rule. They are used only for this check and the template note, never
in the analysis.

## Decision

Step 0 passes, so P2-4 and P2-5 proceed on this card. All Paper 2 energy values will come from this single card.
