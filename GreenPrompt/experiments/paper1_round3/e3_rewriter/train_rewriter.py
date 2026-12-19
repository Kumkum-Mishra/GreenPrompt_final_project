"""E3 step 4: train FLAN-T5 Small rewriters with a plain PyTorch loop (version-robust).

Modes
  v1_regroup  old 10k synthetic pairs, split by base prompt (optimized_prompt) 80/10/10, old hyperparameters
              (input 128, target 96, 3 epochs, lr 3e-4, batch 16). Isolates the effect of the leaky split.
  v2          new teacher-distilled pairs (pairs_train_val.csv), input 512, target 384, up to 10 epochs,
              early stopping on validation loss (patience 2), lr 3e-4, batch 32.
v2 learning rate chosen from {3e-4, 1e-4} by validation loss only.
Both start from google/flan-t5-small, seed 42, bf16 autocast, AdamW, linear warmup 6%.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer, get_linear_schedule_with_warmup

PREFIX = "Simplify this prompt while preserving meaning: "
SEED = 42


def set_seed(s: int) -> None:
    random.seed(s)
    np.random.seed(s)
    torch.manual_seed(s)
    torch.cuda.manual_seed_all(s)


def group_split(df: pd.DataFrame, key: str) -> pd.Series:
    rng = np.random.default_rng(SEED)
    g = df[key].unique()
    rng.shuffle(g)
    n = len(g)
    lab = {k: ("train" if i < 0.8 * n else "val" if i < 0.9 * n else "test") for i, k in enumerate(g)}
    return df[key].map(lab)


def batches(src, tgt, tok, max_in, max_tgt, bs, shuffle):
    idx = list(range(len(src)))
    if shuffle:
        random.shuffle(idx)
    for i in range(0, len(idx), bs):
        b = idx[i:i + bs]
        enc = tok([PREFIX + src[j] for j in b], max_length=max_in, truncation=True, padding=True, return_tensors="pt")
        lab = tok([tgt[j] for j in b], max_length=max_tgt, truncation=True, padding=True, return_tensors="pt").input_ids
        lab[lab == tok.pad_token_id] = -100
        yield enc.input_ids.cuda(), enc.attention_mask.cuda(), lab.cuda()


@torch.no_grad()
def val_loss(model, src, tgt, tok, max_in, max_tgt):
    model.eval()
    tot, n = 0.0, 0
    for ids, am, lab in batches(src, tgt, tok, max_in, max_tgt, 64, False):
        with torch.autocast("cuda", dtype=torch.bfloat16):
            loss = model(input_ids=ids, attention_mask=am, labels=lab).loss
        k = int((lab != -100).sum())
        tot += float(loss) * k
        n += k
    model.train()
    return tot / max(n, 1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["v1_regroup", "v2"], required=True)
    ap.add_argument("--work", default="/root/work/e3")
    ap.add_argument("--lr", type=float, default=None, help="override lr (v2 grid: 3e-4, 1e-4; chosen by val loss)")
    ap.add_argument("--tag", default="")
    ap.add_argument("--base", default="google/flan-t5-small", help="student checkpoint (sensitivity: google/flan-t5-base)")
    args = ap.parse_args()
    work = Path(args.work)
    out = work / "models" / (args.mode + args.tag)
    out.mkdir(parents=True, exist_ok=True)
    set_seed(SEED)

    if args.mode == "v1_regroup":
        df = pd.read_csv("/root/work/data/prompt_optimization_dataset.csv").dropna()
        df["split"] = group_split(df, "optimized_prompt")
        df.to_csv(work / "v1_regroup_splits.csv", index=False)
        cfg = dict(max_in=128, max_tgt=96, epochs=3, bs=16, lr=3e-4, patience=None)
    else:
        df = pd.read_csv(work / "pairs_train_val.csv")
        cfg = dict(max_in=512, max_tgt=384, epochs=10, bs=32, lr=3e-4, patience=2)
    if args.lr:
        cfg["lr"] = args.lr
    tr, va = df[df.split == "train"], df[df.split == "val"]
    src, tgt = tr.original_prompt.tolist(), tr.optimized_prompt.tolist()
    vsrc, vtgt = va.original_prompt.tolist(), va.optimized_prompt.tolist()

    tok = AutoTokenizer.from_pretrained(args.base)
    model = AutoModelForSeq2SeqLM.from_pretrained(args.base).cuda()
    opt = torch.optim.AdamW(model.parameters(), lr=cfg["lr"], weight_decay=0.01)
    steps = cfg["epochs"] * math.ceil(len(src) / cfg["bs"])
    sched = get_linear_schedule_with_warmup(opt, int(0.06 * steps), steps)

    gkey = "group" if "group" in tr.columns else "optimized_prompt"
    log = {"mode": args.mode, "base": args.base, "cfg": cfg, "n_train": len(src), "n_val": len(vsrc),
           "n_train_groups": int(tr[gkey].nunique()), "epochs": []}
    best, bad = float("inf"), 0
    t0 = time.time()
    model.train()
    for ep in range(cfg["epochs"]):
        run, k = 0.0, 0
        for ids, am, lab in batches(src, tgt, tok, cfg["max_in"], cfg["max_tgt"], cfg["bs"], True):
            with torch.autocast("cuda", dtype=torch.bfloat16):
                loss = model(input_ids=ids, attention_mask=am, labels=lab).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad(set_to_none=True)
            run += float(loss)
            k += 1
        vl = val_loss(model, vsrc, vtgt, tok, cfg["max_in"], cfg["max_tgt"])
        log["epochs"].append({"epoch": ep + 1, "train_loss": run / k, "val_loss": vl, "elapsed_s": time.time() - t0})
        print(log["epochs"][-1], flush=True)
        if vl < best - 1e-4:
            best, bad = vl, 0
            model.save_pretrained(out)
            tok.save_pretrained(out)
        else:
            bad += 1
            if cfg["patience"] and bad >= cfg["patience"]:
                break
    log["best_val_loss"] = best  # both modes keep the best epoch by validation loss, as the original recipe did
    log["train_seconds"] = time.time() - t0
    (out / "train_log.json").write_text(json.dumps(log, indent=2))


if __name__ == "__main__":
    main()
