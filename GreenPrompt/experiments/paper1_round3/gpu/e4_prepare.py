"""E4 stage 1: build the items, apply every intervention, and meter each compressor's energy per prompt.

Workload A (input-heavy): SQuAD v1.1 dev questions whose gold paragraph has 100-150 Llama-3.2 tokens, at most two
  per article. Levels 150 / 500 / 1000 / 2000: the gold paragraph alone, or padded with distractor paragraphs from
  other articles (taken in a fixed shuffled order per item, skipping any that would overshoot) to within 5% of the target.
  The gold position is drawn at random per item and level (seed 42).
Workload B (output-heavy): GSM8K test questions with k in {0, 2, 8, 16} demonstrations drawn per item from GSM8K
  train (nested: the 2 demos are the first 2 of the 8, and so on).
Interventions (applied to one segment; the rest of the prompt is unchanged):
  I0 original
  I1 filler strip: the rule-based cleaner of rounds 1-2 (backend/optimizer/constraint_rules.clean_fillers) on the question
  I2 FT-Rewriter v2 + guard on the question (checkpoint chosen by E1: --ft v2 or v2_base)
  I3 LLMLingua-2 (rate 0.5) on the context (A) or the demonstrations (B, k > 0); question kept verbatim
  I4 output control: task-matched instruction (A: shortest span; B: solve briefly)
  I5 round 1-2 prototype checkpoint (v1_old, deployed decoding, 128 in / 96 out) on the whole prompt, shortest level
     only; its output is used only if it is not longer than the input (the prototype's ranking rule)
Compressor energy: per distinct input, one unmeasured call, then a block of >= 5 calls and >= 3 s (Step 0 protocol);
loaded idle 4 x 20 s per compressor (the first window is dropped as settling).

Outputs in --out: meta.json, e4_items.csv, e4_variants.csv, compressor_blocks.csv, idle.csv
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from e1_calibrate import NUM, PREFIX, block, idle  # noqa: E402


def idle_settled(meter, label, rows):
    """4 x 20 s; the first window after activity reads high (card cooling), so return the mean of the last 3."""
    idle(meter, label, rows, n=4)
    return float(np.mean([r["mean_w"] for r in rows[-3:]]))
from gpumeter import NvmlMeter  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent.parent / "e3_rewriter"))
from filter_pairs import verbatim_items  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent / "vendor"))
from constraint_rules import clean_fillers  # noqa: E402  (copied unchanged from backend/optimizer)

DATA = Path("/root/work/data")
E3 = Path("/root/work/e3")
V1_OLD = Path("/root/work/models/greenprompt_model")
SEED = 42
A_LEVELS = [150, 500, 1000, 2000]
B_LEVELS = [0, 2, 8, 16]

HEAD_A = "Read the context and answer the question.\n\nContext:\n"
OC_A = "Answer with the shortest span from the context only.\n"
HEAD_B = "Solve the math word problem. End with 'The answer is <number>.'\n\n"
HEAD_B_OC = "Solve the math word problem briefly, in as few steps as possible. End with 'The answer is <number>.'\n\n"


def prompt_a(ctx: str, q: str, oc: bool = False) -> str:
    return f"{HEAD_A}{ctx}\n\nQuestion: {q}\n{OC_A if oc else ''}Answer:"


def prompt_b(demos: str, q: str, oc: bool = False) -> str:
    return f"{HEAD_B_OC if oc else HEAD_B}{demos}Question: {q}\nAnswer:"


def demo_text(rows: pd.DataFrame) -> str:
    out = []
    for _, r in rows.iterrows():
        sol, ans = r.answer.split("####")
        sol = re.sub(r"<<[^>]*>>", "", sol).strip()  # drop the calculator annotations
        sol = re.sub(r"\s*The answer is[^\n]*$", "", sol, flags=re.IGNORECASE).strip()  # 4 train items say it already
        out.append(f"Question: {r.question}\nAnswer: {sol} The answer is {ans.strip()}.\n\n")
    return "".join(out)


def build_items(n: int, cnt) -> tuple[pd.DataFrame, list]:
    rng = random.Random(SEED)
    sq = pd.read_json(DATA / "squad_validation.jsonl", lines=True)
    sq["ctx_tok"] = sq.context.map(cnt)
    paras = sq.drop_duplicates("context")[["title", "context", "ctx_tok"]].reset_index(drop=True)
    cand = sq[(sq.ctx_tok >= 100) & (sq.ctx_tok <= 150)].drop_duplicates("context").sample(frac=1, random_state=SEED)
    picks, per_title = [], {}
    for _, r in cand.iterrows():
        if per_title.get(r.title, 0) < 2:
            picks.append(r)
            per_title[r.title] = per_title.get(r.title, 0) + 1
        if len(picks) == n:
            break
    items, variants_in = [], []
    for j, r in enumerate(picks):
        others = paras[paras.title != r.title].sample(frac=1, random_state=SEED + j)
        pool = list(zip(others.context, others.ctx_tok))
        answers = list(dict.fromkeys(r.answers["text"]))
        for L in A_LEVELS:
            ds, tot = [], r.ctx_tok
            for c, t in pool if L != A_LEVELS[0] else []:  # shortest level: the gold paragraph alone
                if tot >= 0.95 * L:
                    break
                if tot + t > 1.05 * L:  # skip a paragraph that would overshoot the level
                    continue
                ds.append(c)
                tot += t
            pos = rng.randint(0, len(ds))
            ctx = "\n\n".join(ds[:pos] + [r.context] + ds[pos:])
            iid = f"A{j:03d}_L{L}"
            items.append({"item": iid, "workload": "A", "base": f"A{j:03d}", "level": L, "question": r.question,
                          "segment": ctx, "answers": json.dumps(answers), "gold_pos": pos, "n_distract": len(ds)})
    gtr = pd.read_json(DATA / "gsm8k_train.jsonl", lines=True)
    gte = pd.read_json(DATA / "gsm8k_test.jsonl", lines=True).sample(n, random_state=SEED)
    for j, (_, r) in enumerate(gte.iterrows()):
        demos = gtr.sample(max(B_LEVELS), random_state=SEED + j)
        gold = r.answer.split("####")[1].strip().replace(",", "")
        for k in B_LEVELS:
            iid = f"B{j:03d}_k{k}"
            items.append({"item": iid, "workload": "B", "base": f"B{j:03d}", "level": k, "question": r.question,
                          "segment": demo_text(demos.iloc[:k]), "answers": json.dumps([gold]), "gold_pos": -1,
                          "n_distract": k})
    return pd.DataFrame(items), variants_in


def full_prompt(it: dict, seg: str, q: str, oc: bool = False) -> str:
    return prompt_a(seg, q, oc) if it["workload"] == "A" else prompt_b(seg, q, oc)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--ft", default="v2", choices=["v2", "v2_base"])
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    if not (DATA / "gsm8k_train.jsonl").exists():
        from datasets import load_dataset
        load_dataset("openai/gsm8k", "main", split="train").to_json(str(DATA / "gsm8k_train.jsonl"))
    ltok = AutoTokenizer.from_pretrained("unsloth/Llama-3.2-3B-Instruct")
    cnt = lambda t: len(ltok.encode(t, add_special_tokens=False))  # noqa: E731

    items, _ = build_items(a.n, cnt)
    items["seg_tok"] = items.segment.map(cnt)
    items["q_tok"] = items.question.map(cnt)
    items.to_csv(out / "e4_items.csv", index=False)
    print(items.groupby(["workload", "level"]).seg_tok.describe()[["count", "mean", "min", "max"]], flush=True)

    meter = NvmlMeter()
    meter.start_sampler()
    meta = {"gpu": meter.gpu_info(), "n": a.n, "ft": a.ft, "A_levels": A_LEVELS, "B_levels": B_LEVELS,
            "templates": {"HEAD_A": HEAD_A, "OC_A": OC_A, "HEAD_B": HEAD_B, "HEAD_B_OC": HEAD_B_OC},
            "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    idle_rows, cblocks = [], []
    comp_out: dict[tuple[str, str], tuple] = {}  # (compressor, input text) -> (output, accepted, joules_net, seconds)

    def meter_calls(name, inputs, fn, p_idle):
        for x in inputs:
            if (name, x) in comp_out:
                continue
            fn(x)  # warm-up, unmeasured
            w, res = block(meter, lambda i, x=x: fn(x))
            net = (w.joules - p_idle * w.seconds) / len(res)
            o, ok = res[0]
            comp_out[(name, x)] = (o, ok, net, w.seconds / len(res))
            cblocks.append({"compressor": name, "L_in": cnt(x), "L_out": cnt(o), "accepted": ok, "reps": len(res),
                            "seconds": w.seconds, "joules": w.joules, "idle_w": p_idle, "net_j_per_call": net})
            if len(cblocks) % 50 == 0:
                pd.DataFrame(cblocks).to_csv(out / "compressor_blocks.csv", index=False)
        print("done", name, len(inputs), flush=True)

    questions = items.question.drop_duplicates().tolist()

    # I1 filler strip: CPU only, energy taken as zero on the GPU boundary (rule-based regex)
    for q in questions:
        o = clean_fillers(q)
        comp_out[("I1", q)] = (o, cnt(o) <= cnt(q), 0.0, 0.0)

    # I2 FT-Rewriter + guard, and I5 prototype
    def seq2seq(path, max_in, max_new, no_repeat, guard):
        tok = AutoTokenizer.from_pretrained(path)
        model = AutoModelForSeq2SeqLM.from_pretrained(path).cuda().eval()

        def fn(text):
            with torch.no_grad():
                enc = tok(PREFIX + text, max_length=max_in, truncation=True, return_tensors="pt").to("cuda")
                g = model.generate(**enc, max_new_tokens=max_new, num_beams=5, early_stopping=True,
                                   no_repeat_ngram_size=no_repeat)
                torch.cuda.synchronize()
            o = tok.decode(g[0], skip_special_tokens=True).strip()
            if "\n" not in text:
                o = " ".join(o.split())
            if guard:
                ok = (cnt(o) < cnt(text) and all(x in o for x in NUM.findall(text))
                      and all(x in o for x in verbatim_items(text)))
            else:
                ok = cnt(o) <= cnt(text)
            return o, ok
        return model, fn

    model, fn = seq2seq(E3 / "models" / a.ft, 512, 384, 0, True)
    p = idle_settled(meter, f"compressor_ft_{a.ft}", idle_rows)
    meter_calls("I2", questions, fn, p)
    del model
    torch.cuda.empty_cache()

    shortest = items[((items.workload == "A") & (items.level == A_LEVELS[0])) |
                     ((items.workload == "B") & (items.level == B_LEVELS[0]))]
    i5_inputs = [full_prompt(r, r["segment"], r["question"]) for r in shortest.to_dict("records")]
    if V1_OLD.exists():
        model, fn = seq2seq(V1_OLD, 128, 96, 3, False)
        p = idle_settled(meter, "compressor_v1_old", idle_rows)
        meter_calls("I5", i5_inputs, fn, p)
        del model
        torch.cuda.empty_cache()

    # I3 LLMLingua-2 on the context or demonstrations
    from llmlingua import PromptCompressor
    comp = PromptCompressor(model_name="microsoft/llmlingua-2-xlm-roberta-large-meetingbank",
                            use_llmlingua2=True, device_map="cuda")

    def fn3(text):
        res = comp.compress_prompt(text, rate=0.5, force_tokens=["\n", "?"])
        torch.cuda.synchronize()
        return res["compressed_prompt"], True

    p = idle_settled(meter, "compressor_llmlingua2", idle_rows)
    segs = [s for s in items.segment.drop_duplicates().tolist() if s.strip()]
    meter_calls("I3", segs, fn3, p)
    meter.stop_sampler()

    # assemble the prompt variants (the nonce is added at run time)
    rows = []
    for it in items.to_dict("records"):
        q, seg = it["question"], it["segment"]
        base = full_prompt(it, seg, q)
        var = {"I0": (base, 0.0, 0.0, True)}
        o, ok, e, s = comp_out[("I1", q)]
        var["I1"] = (full_prompt(it, seg, o) if ok else base, e, s, ok)
        o, ok, e, s = comp_out[("I2", q)]
        var["I2"] = (full_prompt(it, seg, o) if ok else base, e, s, ok)
        if seg.strip():
            o, ok, e, s = comp_out[("I3", seg)]
            if it["workload"] == "B" and not o.endswith("\n\n"):
                o = o.rstrip() + "\n\n"
            var["I3"] = (full_prompt(it, o, q), e, s, ok)
        else:
            var["I3"] = (base, 0.0, 0.0, False)
        var["I4"] = (full_prompt(it, seg, q, oc=True), 0.0, 0.0, True)
        if ("I5", base) in comp_out:
            o, ok, e, s = comp_out[("I5", base)]
            var["I5"] = (o if ok else base, e, s, ok)
        for cond, (text, e, s, ok) in var.items():
            rows.append({"item": it["item"], "condition": cond, "prompt": text, "same_as_I0": text == base,
                         "accepted": ok, "comp_net_j": e, "comp_s": s, "L_prompt": cnt(text), "L_I0": cnt(base)})
    V = pd.DataFrame(rows)
    V.to_csv(out / "e4_variants.csv", index=False)
    pd.DataFrame(cblocks).to_csv(out / "compressor_blocks.csv", index=False)
    pd.DataFrame(idle_rows).to_csv(out / "idle.csv", index=False)
    meta["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    print(V.groupby("condition").agg(changed=("same_as_I0", lambda s: 1 - s.mean()),
                                     dL=("L_prompt", "mean"), L0=("L_I0", "mean")), flush=True)
    print("E4_PREP_DONE", flush=True)


if __name__ == "__main__":
    main()
