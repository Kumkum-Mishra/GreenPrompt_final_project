# P2-1 report: public catalogue snapshot and candidate model pool

Date: 18 Dec 2026. No GPU.
Scripts: `p2_1_catalogue/snapshot.py`, `p2_1_catalogue/candidate_pool.py`
Snapshot: `p2_1_catalogue/snapshots/20261218T0643Z/`
- `raw.json.gz`: the full API responses (gzip of the canonical JSON)
- `catalogue.csv`: the tidy per-model table
- `meta.json`: timestamp and hashes

Hashes:
- raw JSON SHA-256: `6c9bd597bbb1665a6700c7852235237bbdf0d9d4d8cae00c1a368428ef1bc57b`
- catalogue.csv SHA-256: `c19edc848b6cf03f406fded243db108f393c2ed1a76c3d0ef6e259a5bbc03e86`

Pool: `p2_1_catalogue/candidate_pool.csv`

---

## 1. Purpose

Replace the unverifiable Yupp catalogue with a dated, hashed, public one that anyone can re-download. Then find the models that appear both in that catalogue and in Ollama, so each can carry both a catalogue rank and a measured rank (contribution C1).

## 2. What was run

- `GET https://openrouter.ai/api/v1/models`: public, no key, generic user agent, no personal data.
- For each of the 472 models, its `/endpoints` record with per-provider price, context, quantization, uptime and the `latency_last_30m` / `throughput_last_30m` fields. Requests were spaced 0.35 s apart, and there were 0 errors.
- Prices are converted to US$ per 1M tokens. For each model the table keeps:
  - the listed price;
  - the median and minimum provider prices;
  - context length;
  - the provider list.
- Ollama registry check: a manifest request to `registry.ollama.ai` for each candidate tag. All 26 tags checked returned 200.

## 3. Results

### 3.1 Snapshot

| Item | Value |
|---|---|
| Models | 472 (186 open-weight) |
| Open-weight, base ids (no `:free` / `:tee` / `:batch` variants) | 147 |
| Price missing / zero | 9 / 19 (13 are `:free` variants) |
| Output price, US$ per 1M tokens | min 0.03, median 1.90, max 180 (`openai/gpt-5.5-pro`) |
| Context length | min 4,096, median 1,000,000, max 2,000,000 |
| **Endpoints with throughput or latency data** | **0 of 472** |

**Finding: the public API gives price and context only.** The `throughput_last_30m` and `latency_last_30m` fields are present but null for every endpoint when called without a key.

Consequences:
- The free public catalogue cannot supply the speed and latency criteria that GMES uses. The options are in §5.
- The same outlier problem as in the Yupp data is present. One model at $180 per 1M output tokens is 95 times the median price. Min–max normalising this catalogue would again flatten the price criterion for almost every model (P2-0, §3.4). P2-2 tests this directly.

### 3.2 Candidate pool (open-weight, in the snapshot and in Ollama)

| Ollama tag | OpenRouter id | Params (B) | Active (B) | Context | Out price, $/1M (listed / provider median) |
|---|---|---|---|---|---|
| ministral-3:3b | mistralai/ministral-3b-2512 | 3 | 3 | 131K | 0.10 / 0.10 |
| llama3.2:3b | meta-llama/llama-3.2-3b-instruct | 3.2 | 3.2 | 131K | 0.33 / 0.33 |
| gemma3:4b | google/gemma-3-4b-it | 4 | 4 | 131K | 0.10 / 0.09 |
| llama3.1:8b | meta-llama/llama-3.1-8b-instruct | 8 | 8 | 131K | 0.08 / 0.15 |
| granite4.2:8b | ibm-granite/granite-4.2-8b | 8 | 8 | 131K | 0.15 / 0.15 |
| qwen3.5:9b | qwen/qwen3.5-9b | 9 | 9 | 262K | 0.09 / 0.15 |
| gemma3:12b | google/gemma-3-12b-it | 12 | 12 | 131K | 0.15 / 0.19 |
| mistral-nemo:12b | mistralai/mistral-nemo | 12 | 12 | 131K | 0.03 / 0.03 |
| phi4:14b | microsoft/phi-4 | 14 | 14 | 16K | 0.14 / 0.13 |
| mistral-small3.2:24b | mistralai/mistral-small-3.2-24b-instruct | 24 | 24 | 131K | 0.20 / 0.25 |
| gemma3:27b | google/gemma-3-27b-it | 27 | 27 | 131K | 0.16 / 0.24 |
| qwen3:30b-a3b-instruct-2507-q4_K_M | qwen/qwen3-30b-a3b-instruct-2507 | 30 | 3 (MoE) | 262K | 0.30 / 0.30 |
| gemma4:26b | google/gemma-4-26b-a4b-it | 26 | 4 (MoE) | 262K | 0.12 / 0.30 |
| qwen3:32b | qwen/qwen3-32b | 32 | 32 | 131K | 0.28 / 0.40 |

About the pool:
- It has 14 models from 6 families, from 3B to 32B. It includes two mixture-of-experts models, whose energy should follow active rather than total parameters, a useful contrast for C1.
- Llama 3.2 3B also appears in Paper 1 and serves as the replication anchor.
- Mistral 7B, the other Paper 1 model, is not listed on OpenRouter. It can be run as a replication-only model outside the C1 comparison.
- The final pool is frozen in the preregistration. Qwen3 and Qwen3.5 must run with thinking switched off, otherwise their output length is not comparable.

### 3.3 First look: public price barely tracks model size (descriptive, n = 14)

| Price | vs total params (Spearman ρ, p) | vs active params |
|---|---|---|
| Listed output price | 0.40 (0.15) | 0.08 (0.79) |
| Median provider output price | 0.54 (0.048) | 0.10 (0.73) |
| Listed input price | 0.30 (0.30) | 0.07 (0.81) |

- Price has almost no relation to active parameters, which drive compute per token.
- Examples: Mistral Nemo 12B is the cheapest model ($0.03), and Llama 3.2 3B ($0.33) costs more than Gemma 3 27B ($0.16).
- If energy per token follows active parameters, as expected and to be measured in P2-4, then price is a weak proxy for energy. That is hypothesis H2, still to be tested on measured data.

## 4. Implications for the plan

1. The public, reproducible catalogue gives price and context for every model. Speed and latency need another source (§5).
2. The legacy outlier problem is a general property of LLM catalogues, not a Yupp quirk: the price ratio is about 6,000:1 (0.03 to 180) and the context ratio about 500:1. This strengthens contribution C2.
3. The 14-model pool is ready for the GPU runs. The total time is driven by the number of models, so 14 can be cut to 12 if needed (for example, dropping granite4.2:8b and gemma4:26b).

## 5. Decision needed: where catalogue speed and latency come from

| Option | What it gives | What you would need to do | Cost |
|---|---|---|---|
| **A. Artificial Analysis free API key** (recommended) | Published tokens/s and time to first token per model (the "catalogue" most practitioners read), plus their quality index | Sign up at artificialanalysis.ai and give me the key in a local `.env` (never in chat) | Free, attribution required |
| B. OpenRouter key with about $2 credit | We measure hosted throughput and latency ourselves with a few calls per model | Create the key and put it in `.env` | About $2 |
| C. No external speed data | The catalogue score uses price + context + parameter count only. Speed and latency come only from our own GPU measurements. | Nothing | Free, but the catalogue side loses two criteria |

The GPU experiments (P2-3 to P2-5) do not depend on this choice and can go ahead either way.

## 6. Next step

P2-2: weight, normalisation and method robustness. It runs on the legacy catalogue (4 criteria) and on this snapshot (price and context), and is re-applied to the measured pool after P2-5.
