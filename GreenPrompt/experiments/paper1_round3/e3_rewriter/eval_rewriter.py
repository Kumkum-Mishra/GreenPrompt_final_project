"""E3 step 5: evaluate rewriters on every test tier with one set of measures.

Models
  v1_old      the checkpoint used in rounds 1-2 (trained on a leaky random row split)
  v1_regroup  same data and recipe, split by base prompt
  v2          new teacher-distilled data, group split
  v2_base     same data, FLAN-T5 Base student (sensitivity)
Decoding
  deployed    beams 5, no_repeat_ngram_size 3 (as in the deployed pipeline; v1 models only)
  common      beams 5, no n-gram blocking (used for every model; the main comparison)
Tiers
  T0_old_random  old random-split test rows (1,000; reproduces the old leaky evaluation)
  T0_old_group   old data, held-out base prompts (v1_regroup's test split)
  T1_test        new pool, held-out groups (dolly + oasst)
  T2a_awesome    awesome-chatgpt-prompts (corpus never used in training)
  T2b_oldbase    the 1,000 base prompts behind the old data (seen by v1 models in training)
  T3_gold30 / T3_gsm8k / T3_squad   the task prompts used in the downstream experiments
Per-item measures
  Llama-3.2 token counts in and out; shortened / unchanged / lengthened
  cosine (all-mpnet-base-v2); bidirectional entailment (cross-encoder/nli-deberta-v3-base, both directions
  predicted 'entailment'); numbers kept; verbatim spans kept; input truncated by the rewriter's length limit
  'safe compression' = shortened AND cosine >= 0.80 AND numbers kept AND verbatim kept AND bidirectional entailment
  where a reference exists: exact match, sentence BLEU, ROUGE-L against it
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.model_selection import train_test_split
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

sys.path.insert(0, str(Path(__file__).parent))
from filter_pairs import NUM, clean, norm, verbatim_items  # noqa: E402

WORK = Path(sys.argv[1] if len(sys.argv) > 1 else "/root/work/e3")
ONLY = sys.argv[2].split(",") if len(sys.argv) > 2 else None  # e.g. "v2_base": evaluate a subset
SUFFIX = ("_" + "_".join(ONLY)) if ONLY else ""
PREFIX = "Simplify this prompt while preserving meaning: "
SEED = 42
MODELS = {
    "v1_old": ("/root/work/models/greenprompt_model", 128, 96),
    "v1_regroup": (str(WORK / "models/v1_regroup"), 128, 96),
    "v2": (str(WORK / "models/v2"), 512, 384),
    "v2_base": (str(WORK / "models/v2_base"), 512, 384),
}


def load_tiers() -> pd.DataFrame:
    rows = []
    old = pd.read_csv("/root/work/data/prompt_optimization_dataset.csv").dropna()
    tr, tmp = train_test_split(old, test_size=0.2, random_state=SEED, shuffle=True)
    _, te = train_test_split(tmp, test_size=0.5, random_state=SEED, shuffle=True)
    for i, r in te.iterrows():
        rows.append(("T0_old_random", f"old_{i}", r.original_prompt, r.optimized_prompt))
    rg = pd.read_csv(WORK / "v1_regroup_splits.csv")
    for i, r in rg[rg.split == "test"].iterrows():
        rows.append(("T0_old_group", f"oldg_{i}", r.original_prompt, r.optimized_prompt))
    pa = pd.read_csv(WORK / "pairs_all.csv")
    for _, r in pa.iterrows():
        tier = {"test": "T1_test"}.get(r.split, r.split)
        if tier in ("train", "val"):
            continue
        ref = r.out if (bool(r.pass_all) and tier == "T1_test") else None
        rows.append((tier, r.id, r.text, ref))
    return pd.DataFrame(rows, columns=["tier", "id", "text", "ref"])


@torch.no_grad()
def rewrite(path, max_in, max_new, texts, no_repeat):
    tok = AutoTokenizer.from_pretrained(path)
    model = AutoModelForSeq2SeqLM.from_pretrained(path).cuda().eval()
    order = np.argsort([len(t) for t in texts])
    outs, trunc = [None] * len(texts), [None] * len(texts)
    for s in range(0, len(texts), 32):
        idx = order[s:s + 32]
        batch = [PREFIX + texts[i] for i in idx]
        full = tok(batch, truncation=False).input_ids
        enc = tok(batch, max_length=max_in, truncation=True, padding=True, return_tensors="pt").to("cuda")
        gen = model.generate(**enc, max_new_tokens=max_new, num_beams=5, early_stopping=True,
                             no_repeat_ngram_size=no_repeat)
        dec = tok.batch_decode(gen, skip_special_tokens=True)
        for j, i in enumerate(idx):
            outs[i] = " ".join(dec[j].split()) if "\n" not in texts[i] else dec[j].strip()
            trunc[i] = len(full[j]) > max_in
    del model
    torch.cuda.empty_cache()
    return outs, trunc


def main() -> None:
    from sacrebleu.metrics import BLEU
    from rouge_score import rouge_scorer
    from sentence_transformers import CrossEncoder, SentenceTransformer

    tiers = load_tiers()
    texts = tiers.text.astype(str).tolist()
    runs = []
    for name, (path, max_in, max_new) in MODELS.items():
        if ONLY and name not in ONLY:
            continue
        if not Path(path).exists():
            print("skip", name)
            continue
        decs = [("common", 0)] + ([("deployed", 3)] if name.startswith("v1") else [])
        for dname, nr in decs:
            outs, trunc = rewrite(path, max_in, max_new, texts, nr)
            d = tiers.copy()
            d["model"], d["decoding"], d["out"], d["input_truncated"] = name, dname, outs, trunc
            runs.append(d)
            print("done", name, dname, flush=True)
    R = pd.concat(runs, ignore_index=True)
    R["out"] = R.out.map(clean)

    ltok = AutoTokenizer.from_pretrained("unsloth/Llama-3.2-3B-Instruct")
    cnt = lambda t: len(ltok.encode(str(t), add_special_tokens=False))  # noqa: E731
    R["tok_in"] = R.text.map(cnt)
    R["tok_out"] = R.out.map(cnt)
    R["tok_change_pct"] = 100 * (R.tok_out - R.tok_in) / R.tok_in
    R["unchanged"] = R.text.map(norm) == R.out.map(norm)
    R["shortened"] = R.tok_out < R.tok_in
    R["lengthened"] = R.tok_out > R.tok_in
    st = SentenceTransformer("sentence-transformers/all-mpnet-base-v2", device="cuda")
    a = st.encode(R.text.tolist(), batch_size=256, normalize_embeddings=True, show_progress_bar=False)
    b = st.encode(R.out.tolist(), batch_size=256, normalize_embeddings=True, show_progress_bar=False)
    R["cos"] = (a * b).sum(1)
    nli = CrossEncoder("cross-encoder/nli-deberta-v3-base", device="cuda")
    labels = {v.lower(): int(k) for k, v in nli.model.config.id2label.items()}
    ent = labels["entailment"]
    f = nli.predict(list(zip(R.text, R.out)), batch_size=128, show_progress_bar=False).argmax(1) == ent
    g = nli.predict(list(zip(R.out, R.text)), batch_size=128, show_progress_bar=False).argmax(1) == ent
    R["entail_bidir"] = f & g
    R["numbers_kept"] = [all(x in o for x in NUM.findall(t)) for t, o in zip(R.text, R.out)]
    R["verbatim_kept"] = [all(x in o for x in verbatim_items(t)) for t, o in zip(R.text, R.out)]
    R["safe_compression"] = R.shortened & (R.cos >= 0.80) & R.numbers_kept & R.verbatim_kept & R.entail_bidir
    has = R.ref.notna()
    R["exact_ref"] = np.where(has, [norm(str(o)) == norm(str(r)) for o, r in zip(R.out, R.ref)], np.nan)
    bleu = BLEU(effective_order=True)
    R["bleu_ref"] = [bleu.sentence_score(o, [r]).score if isinstance(r, str) else np.nan for o, r in zip(R.out, R.ref)]
    sc = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True)
    R["rougeL_ref"] = [sc.score(r, o)["rougeL"].fmeasure if isinstance(r, str) else np.nan for o, r in zip(R.out, R.ref)]
    R.to_csv(WORK / f"eval_items{SUFFIX}.csv", index=False)

    rng = np.random.default_rng(SEED)

    def boot(x):
        x = np.asarray(x, float)
        m = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(2000)]
        return round(float(np.percentile(m, 2.5)), 2), round(float(np.percentile(m, 97.5)), 2)

    summ = []
    for (m, dname, t), d in R.groupby(["model", "decoding", "tier"]):
        lo, hi = boot(d.tok_change_pct)
        summ.append({
            "model": m, "decoding": dname, "tier": t, "n": len(d),
            "token_reduction_pct_pooled": round(100 * (1 - d.tok_out.sum() / d.tok_in.sum()), 2),
            "mean_tok_change_pct": round(d.tok_change_pct.mean(), 2), "ci_lo": lo, "ci_hi": hi,
            "shortened": round(d.shortened.mean(), 3), "unchanged": round(d.unchanged.mean(), 3),
            "lengthened": round(d.lengthened.mean(), 3), "cos_mean": round(d.cos.mean(), 3),
            "entail_bidir": round(d.entail_bidir.mean(), 3), "numbers_kept": round(d.numbers_kept.mean(), 3),
            "verbatim_kept": round(d.verbatim_kept.mean(), 3), "input_truncated": round(d.input_truncated.mean(), 3),
            "safe_compression": round(d.safe_compression.mean(), 3),
            "exact_ref": round(float(d.exact_ref.mean()), 3) if d.ref.notna().any() else None,
            "bleu_ref": round(float(d.bleu_ref.mean()), 2) if d.ref.notna().any() else None,
            "rougeL_ref": round(float(d.rougeL_ref.mean()), 3) if d.ref.notna().any() else None,
        })
    S = pd.DataFrame(summ)
    S.to_csv(WORK / f"eval_summary{SUFFIX}.csv", index=False)
    print(S.to_string())
    if ONLY:
        return

    # blinded two-rater audit sheet: 50 items (20 T1, 15 T2a, 15 T3), v1_old vs v2, common decoding
    pick = []
    for t, k in [("T1_test", 20), ("T2a_awesome", 15), ("T3", 15)]:
        ids = R[(R.tier.str.startswith(t)) & (R.model == "v2")].id.drop_duplicates()
        pick += ids.sample(min(k, len(ids)), random_state=SEED).tolist()
    A = R[R.id.isin(pick) & (R.decoding == "common") & R.model.isin(["v1_old", "v2"])][["id", "model", "text", "out"]]
    A = A.sample(frac=1, random_state=SEED).reset_index(drop=True)
    A["item"] = [f"A{i:03d}" for i in range(len(A))]
    A[["item", "id", "model"]].to_csv(WORK / "audit_key.csv", index=False)
    sheet = A[["item", "text", "out"]].rename(columns={"text": "original", "out": "rewrite"})
    for c in ["meaning_preserved_Y_N", "requirement_lost_Y_N", "content_added_Y_N", "notes"]:
        sheet[c] = ""
    sheet.to_csv(WORK / "audit_sheet_rater1.csv", index=False)
    sheet.to_csv(WORK / "audit_sheet_rater2.csv", index=False)


if __name__ == "__main__":
    main()
