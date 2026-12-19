"""P2-1: candidate model pool = open-weight text models listed in the frozen OpenRouter snapshot AND pullable from the
Ollama registry (checked 18 Dec 2026, HTTP 200 on the manifest). Final pool is frozen in the preregistration."""
import sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
snap = sorted((HERE / "snapshots").iterdir())[-1]
cat = pd.read_csv(snap / "catalogue.csv")
# (OpenRouter id, Ollama tag, total params B, active params B, family, note)
POOL = [
    ("mistralai/ministral-3b-2512", "ministral-3:3b", 3, 3, "Mistral", ""),
    ("meta-llama/llama-3.2-3b-instruct", "llama3.2:3b", 3.2, 3.2, "Llama", "also in Paper 1"),
    ("google/gemma-3-4b-it", "gemma3:4b", 4, 4, "Gemma", ""),
    ("meta-llama/llama-3.1-8b-instruct", "llama3.1:8b", 8, 8, "Llama", ""),
    ("ibm-granite/granite-4.2-8b", "granite4.2:8b", 8, 8, "Granite", ""),
    ("qwen/qwen3.5-9b", "qwen3.5:9b", 9, 9, "Qwen", "hybrid thinking: run with thinking off"),
    ("google/gemma-3-12b-it", "gemma3:12b", 12, 12, "Gemma", ""),
    ("mistralai/mistral-nemo", "mistral-nemo:12b", 12, 12, "Mistral", ""),
    ("microsoft/phi-4", "phi4:14b", 14, 14, "Phi", ""),
    ("mistralai/mistral-small-3.2-24b-instruct", "mistral-small3.2:24b", 24, 24, "Mistral", ""),
    ("google/gemma-3-27b-it", "gemma3:27b", 27, 27, "Gemma", ""),
    ("qwen/qwen3-30b-a3b-instruct-2507", "qwen3:30b-a3b-instruct-2507-q4_K_M", 30, 3, "Qwen", "mixture of experts, 3B active"),
    ("google/gemma-4-26b-a4b-it", "gemma4:26b", 26, 4, "Gemma", "mixture of experts, 4B active"),
    ("qwen/qwen3-32b", "qwen3:32b", 32, 32, "Qwen", "hybrid thinking: run with thinking off"),
]
rows = []
for oid, tag, p, a, fam, note in POOL:
    r = cat[cat.id == oid]
    if r.empty:
        sys.exit(f"missing in snapshot: {oid}")
    r = r.iloc[0]
    rows.append({"openrouter_id": oid, "ollama_tag": tag, "family": fam, "params_B": p, "active_params_B": a,
                 "context_length": r.context_length, "price_in_per_M": r.price_in_per_M,
                 "price_out_per_M": r.price_out_per_M, "median_ep_price_out_per_M": r.median_ep_price_out_per_M,
                 "n_endpoints": r.n_endpoints, "quantizations": r.quantizations, "note": note})
pool = pd.DataFrame(rows)
pool.to_csv(HERE / "candidate_pool.csv", index=False)
print("snapshot:", snap.name)
print(pool.drop(columns=["quantizations"]).to_string(index=False))
