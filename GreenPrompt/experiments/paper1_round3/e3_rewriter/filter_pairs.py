"""E3 step 3: validate teacher rewrites and build the training pairs.

A pair is kept for training/validation only if all checks pass (thresholds fixed before seeing results):
  not_truncated   teacher finished normally
  not_empty
  not_answer      output does not start like an answer ("Sure", "Here is", ...)
  not_longer      Llama-3.2 tokens(out) <= tokens(in)
  numbers_kept    every number in the input appears in the output
  verbatim_kept   every code block, inline code, URL and double-quoted string in the input appears in the output
  meaning_kept    all-mpnet-base-v2 cosine(in, out) >= 0.80
Identity rewrites (teacher returned the prompt unchanged) are kept but capped at 25% of the training and of the validation split,
so the student learns to leave concise prompts alone without learning to copy everything.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "/root/work/e3")
COS_MIN = 0.80
IDENTITY_CAP = 0.25
SEED = 42

NUM = re.compile(r"\d+(?:[.,:/]\d+)*")
CODE_BLOCK = re.compile(r"```.*?```", re.S)
INLINE = re.compile(r"`[^`\n]+`")
URL = re.compile(r"https?://\S+")
QUOTE = re.compile(r'"[^"\n]{3,}"')
ANSWER_START = re.compile(r"^(sure|certainly|of course|here is|here's|here are|absolutely|i can|i'd be|as an ai)\b", re.I)
LABEL = re.compile(r"^(rewritten prompt|rewritten|prompt|output)\s*:\s*", re.I)


def clean(t: str) -> str:
    t = str(t if isinstance(t, str) else "").strip()
    t = LABEL.sub("", t).strip()
    if len(t) >= 2 and t[0] == t[-1] and t[0] in "\"'" and t.count(t[0]) == 2:
        t = t[1:-1].strip()
    return t


def norm(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip().lower()


def verbatim_items(t: str) -> list[str]:
    return CODE_BLOCK.findall(t) + INLINE.findall(t) + URL.findall(t) + QUOTE.findall(t)


def main() -> None:
    from sentence_transformers import SentenceTransformer
    from transformers import AutoTokenizer

    pool = pd.read_csv(OUT / "pool.csv")
    tea = pd.read_csv(OUT / "teacher.csv")
    d = pool.merge(tea, on="id", how="left")
    d["out"] = d.teacher_raw.map(clean)
    tok = AutoTokenizer.from_pretrained("unsloth/Llama-3.2-3B-Instruct")
    d["tok_in"] = [len(tok.encode(t, add_special_tokens=False)) for t in d.text]
    d["tok_out"] = [len(tok.encode(t, add_special_tokens=False)) for t in d.out]
    m = SentenceTransformer("sentence-transformers/all-mpnet-base-v2", device="cuda")
    a = m.encode(d.text.tolist(), batch_size=256, normalize_embeddings=True, show_progress_bar=False)
    b = m.encode(d.out.tolist(), batch_size=256, normalize_embeddings=True, show_progress_bar=False)
    d["cos"] = (a * b).sum(1)

    d["identity"] = d.text.map(norm) == d.out.map(norm)
    checks = {
        "not_truncated": d.finish_reason == "stop",
        "not_empty": d.out.str.len() > 0,
        "not_answer": ~d.out.str.match(ANSWER_START),
        "not_longer": d.tok_out <= d.tok_in,
        "numbers_kept": [all(x in o for x in NUM.findall(t)) for t, o in zip(d.text, d.out)],
        "verbatim_kept": [all(x in o for x in verbatim_items(t)) for t, o in zip(d.text, d.out)],
        "meaning_kept": d.cos >= COS_MIN,
    }
    for k, v in checks.items():
        d[k] = np.asarray(v, dtype=bool)
    d["pass_all"] = np.logical_and.reduce([d[k] for k in checks])

    # identity cap, applied to the training and validation splits separately
    rng = np.random.default_rng(SEED)
    drop = set()
    for sp in ("train", "val"):
        tr = d[(d.split == sp) & d.pass_all]
        n_nonid = int((~tr.identity).sum())
        cap = int(IDENTITY_CAP / (1 - IDENTITY_CAP) * n_nonid)
        id_idx = tr[tr.identity].index.to_numpy()
        if len(id_idx) > cap:
            drop |= set(rng.permutation(id_idx)[cap:])
    d["use_for_training"] = d.split.isin(["train", "val"]) & d.pass_all & ~d.index.isin(drop)

    d.drop(columns=["teacher_raw"]).to_csv(OUT / "pairs_all.csv", index=False)
    d[d.use_for_training][["id", "corpus", "group", "split", "text", "out"]].rename(
        columns={"text": "original_prompt", "out": "optimized_prompt"}).to_csv(OUT / "pairs_train_val.csv", index=False)

    pool_part = d[d.split.isin(["train", "val", "test"])]
    stats = {
        "n_pool": int(len(pool_part)),
        "fail_rate_by_check": {k: round(float((~pool_part[k]).mean()), 4) for k in checks},
        "pass_all_rate": round(float(pool_part.pass_all.mean()), 4),
        "identity_rate_among_pass": round(float(pool_part[pool_part.pass_all].identity.mean()), 4),
        "identity_dropped_by_cap": len(drop),
        "train_pairs": int((d.use_for_training & (d.split == "train")).sum()),
        "val_pairs": int((d.use_for_training & (d.split == "val")).sum()),
        "test_items": int((d.split == "test").sum()),
        "teacher_token_reduction_pct_pass": round(float(
            100 * (1 - pool_part[pool_part.pass_all].tok_out.sum() / pool_part[pool_part.pass_all].tok_in.sum())), 2),
        "teacher_pass_rate_by_tier": d[~d.split.isin(["train", "val", "test"])].groupby("split").pass_all.mean().round(3).to_dict(),
    }
    (OUT / "filter_stats.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
