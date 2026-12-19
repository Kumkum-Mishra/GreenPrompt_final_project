"""E3 step 1: build the prompt pool, near-duplicate groups, group-level splits and test tiers.

Sources (all human-written, permissive licences):
  dolly    databricks/databricks-dolly-15k (CC BY-SA 3.0), `instruction` field only
  oasst    OpenAssistant/oasst2 (Apache 2.0), English first-turn prompter messages
Held-out tiers (never used for training):
  T2a  fka/awesome-chatgpt-prompts (CC0), 500 sampled from those of 3-300 words - a corpus the rewriter never sees
  T2b  prompts_dataset.csv (the 1,000 base prompts behind the old 10k pairs)
  T3   30 gold prompts, 100 GSM8K test questions, 100 SQuAD dev questions

Leakage controls:
  * exact duplicates removed after normalisation
  * near-duplicates (all-mpnet-base-v2 cosine >= 0.92) joined into one group; split is by group
  * any training-pool group within cosine 0.92 of any T2/T3 item is dropped

Output: pool.csv with id, corpus, group, split, text
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

DATA = Path("/root/work/data")
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "/root/work/e3")
SEED = 42
NEAR_DUP = 0.92


def norm(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def ok_len(t: str) -> bool:
    n = len(t.split())
    return 3 <= n <= 300 and len(t) <= 2400


def read_jsonl(p: Path) -> pd.DataFrame:
    return pd.read_json(p, lines=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    from datasets import load_dataset

    rows = []
    dolly = read_jsonl(DATA / "dolly15k.jsonl")
    for i, r in dolly.iterrows():
        rows.append(("dolly", f"dolly_{i}", str(r["instruction"]).strip()))
    oa = load_dataset("OpenAssistant/oasst2")
    for split in ("train", "validation"):
        d = oa[split].to_pandas()
        d = d[(d.role == "prompter") & d.parent_id.isna() & (d.lang == "en") & (~d.deleted.astype(bool))]
        for _, r in d.iterrows():
            rows.append(("oasst", f"oasst_{r['message_id']}", str(r["text"]).strip()))
    pool = pd.DataFrame(rows, columns=["corpus", "id", "text"])

    # held-out tiers
    tiers = []
    aw = read_jsonl(DATA / "awesome_prompts.jsonl")
    col = "prompt" if "prompt" in aw.columns else aw.columns[-1]
    aw = aw[aw[col].astype(str).map(ok_len)].drop_duplicates(col).sample(500, random_state=SEED)
    for i, t in zip(aw.index, aw[col].astype(str)):
        tiers.append(("T2a_awesome", f"awesome_{i}", t.strip()))
    base = pd.read_csv(DATA / "prompts_dataset.csv")
    for i, t in enumerate(base["Prompt"].astype(str)):
        tiers.append(("T2b_oldbase", f"oldbase_{i}", t.strip()))
    gold = pd.read_csv(DATA / "gold30.csv")
    for _, r in gold.iterrows():
        tiers.append(("T3_gold30", f"gold_{r['id']}", str(r["original"]).strip()))
    gsm = read_jsonl(DATA / "gsm8k_test.jsonl").sample(100, random_state=SEED)
    for i, r in gsm.iterrows():
        tiers.append(("T3_gsm8k", f"gsm8k_{i}", str(r["question"]).strip()))
    sq = read_jsonl(DATA / "squad_validation.jsonl").drop_duplicates("question").sample(100, random_state=SEED)
    for _, r in sq.iterrows():
        tiers.append(("T3_squad", f"squad_{r['id']}", str(r["question"]).strip()))
    tiers = pd.DataFrame(tiers, columns=["corpus", "id", "text"])

    stats = {"raw_pool": int(len(pool))}
    pool = pool[pool.text.map(ok_len)]
    stats["after_length_filter"] = int(len(pool))
    pool["n"] = pool.text.map(norm)
    pool = pool[pool.n.str.len() > 0].drop_duplicates("n")
    stats["after_exact_dedup"] = int(len(pool))
    pool = pool.reset_index(drop=True)

    from sentence_transformers import SentenceTransformer

    emb_model = SentenceTransformer("sentence-transformers/all-mpnet-base-v2", device="cuda")
    E = emb_model.encode(pool.text.tolist(), batch_size=256, convert_to_tensor=True, normalize_embeddings=True,
                         show_progress_bar=False)
    T = emb_model.encode(tiers.text.tolist(), batch_size=256, convert_to_tensor=True, normalize_embeddings=True,
                         show_progress_bar=False)

    # union-find over near-duplicate pairs
    parent = list(range(len(pool)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    n_pairs = 0
    for s in range(0, len(pool), 2048):
        sim = E[s:s + 2048] @ E.T
        idx = torch.nonzero(sim >= NEAR_DUP).cpu().numpy()
        for a, b in idx:
            a += s
            if a < b:
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[ra] = rb
                    n_pairs += 1
    pool["group"] = [find(i) for i in range(len(pool))]
    stats["near_dup_merges"] = n_pairs
    stats["groups"] = int(pool.group.nunique())

    # contamination with held-out tiers
    max_to_tier = torch.cat([(E[s:s + 4096] @ T.T).max(dim=1).values for s in range(0, len(E), 4096)]).cpu().numpy()
    pool["max_cos_to_tiers"] = max_to_tier
    bad_groups = set(pool.loc[pool.max_cos_to_tiers >= NEAR_DUP, "group"])
    stats["groups_dropped_for_tier_contamination"] = len(bad_groups)
    pool = pool[~pool.group.isin(bad_groups)]

    # group split 80/10/10, stratified by corpus
    rng = np.random.default_rng(SEED)
    split = {}
    for corpus, d in pool.groupby("corpus"):
        g = d.group.unique()
        rng.shuffle(g)
        n = len(g)
        for k, gid in enumerate(g):
            split[gid] = "train" if k < 0.8 * n else ("val" if k < 0.9 * n else "test")
    pool["split"] = pool.group.map(split)
    tiers["group"] = -1
    tiers["split"] = tiers.corpus
    tiers["max_cos_to_tiers"] = np.nan
    out = pd.concat([pool.drop(columns=["n"]), tiers], ignore_index=True)
    out.to_csv(OUT / "pool.csv", index=False)

    # check: no group crosses splits
    g = out[out.group >= 0].groupby("group").split.nunique()
    stats["groups_crossing_splits"] = int((g > 1).sum())
    stats["counts"] = out.groupby(["split", "corpus"]).size().rename("n").reset_index().to_dict("records")
    (OUT / "pool_stats.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
