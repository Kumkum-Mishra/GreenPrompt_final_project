"""Reviewer 2 comments 3 and 4: prompt token counts, added text, example pairs, output caps, and the public pilot.

Inputs (old runs, read only):
  experiments/earlier_rounds/paper1_reviewer_revision/outputs/data/prompt_variants_v3.csv     30 gold prompts x 4 methods (Exp 6)
  experiments/earlier_rounds/paper1_reviewer_revision/outputs/data/downstream_v3_rows.csv     Exp 6 rows (num_predict 64)
  revision_2/share_round3_for_friend/outputs/data/public_bench/public_benchmark_{prompts,rows}.csv   pilot (256)
Outputs (../runs_legacy/r23_r24/):
  gold30_token_counts.csv        cl100k_base and Llama-3.2 token counts per prompt and method (R2.3 bullet 1)
  added_text.csv                 words that CAPEF adds which are not in the original, per prompt (R2.3 bullet 2)
  example_pairs.md               original / CAPEF pairs for the appendix (R2.3 bullet 2)
  pilot_prompt_tokens.csv        GSM8K and HumanEval token counts, original vs CAPEF, and the 128-token limit (R2.3 bullet 3)
  output_cap_rates.csv           share of outputs that hit num_predict (R2.3 bullet 4, R2.4 bullet 3)
  humaneval_rescore.csv          old harness vs a fixed harness on the saved completions (R2.4 bullet 2)
  pilot_accuracy_copies.csv      accuracy for both llama3.2 CAPEF copies (R2.4 bullet 4)
  summary.json
HumanEval completions are model-generated code. They are run only as the official HumanEval check, in a fresh
temporary directory, with `python -I`, a 10 s timeout and no network use by the tests.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import tiktoken
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1] / "runs_legacy" / "r23_r24"
V3 = ROOT / "experiments/earlier_rounds/paper1_reviewer_revision/outputs/data"
PB = ROOT / "revision_2/share_round3_for_friend/outputs/data/public_bench"
T5 = ROOT / "models/greenprompt_model"  # the deployed rewriter's tokenizer (input limit 128)

enc = tiktoken.get_encoding("cl100k_base")
ltok = AutoTokenizer.from_pretrained("unsloth/Llama-3.2-3B-Instruct")
ttok = AutoTokenizer.from_pretrained(T5)
n_cl = lambda t: len(enc.encode(str(t)))  # noqa: E731
n_ll = lambda t: len(ltok.encode(str(t), add_special_tokens=False))  # noqa: E731
n_t5 = lambda t: len(ttok.encode("Simplify this prompt while preserving meaning: " + str(t)))  # noqa: E731
WORD = re.compile(r"[A-Za-z']+")


def added_words(orig: str, new: str) -> list[str]:
    o = Counter(w.lower() for w in WORD.findall(str(orig)))
    n = Counter(w.lower() for w in WORD.findall(str(new)))
    return sorted((n - o).elements())


def added_tail(orig: str, new: str) -> str:
    """Text after the longest common prefix of words, when the rewrite ends with words absent from the original."""
    ow = set(w.lower() for w in WORD.findall(str(orig)))
    sents = re.split(r"(?<=[.!?])\s+", str(new).strip())
    tail = [s for s in sents if s and not (set(w.lower() for w in WORD.findall(s)) <= ow)]
    return " | ".join(tail)


def extract_code(output: str, entry: str) -> str | None:
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", output, flags=re.S)
    if not blocks and "```" in output:  # unterminated fence (output cap)
        blocks = [output.split("```", 1)[1].split("\n", 1)[1] if "\n" in output.split("```", 1)[1] else ""]
    for b in blocks:
        if f"def {entry}" in b:
            return b
    if f"def {entry}" in output:  # bare code without fences
        return output[output.index(f"def {entry}"):]
    return None


def run_check(program: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "prog.py"
        p.write_text(program, encoding="utf-8")
        try:
            r = subprocess.run([sys.executable, "-I", str(p)], cwd=td, capture_output=True, text=True, timeout=10)
            return r.returncode == 0, (r.stderr.strip().splitlines() or [""])[-1][:120]
        except subprocess.TimeoutExpired:
            return False, "timeout"


def imports_of(prompt: str) -> str:
    return "\n".join(l for l in prompt.splitlines() if l.startswith(("import ", "from ")))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    S: dict = {}

    # ---- 30 gold prompts x 4 methods ----
    pv = pd.read_csv(V3 / "prompt_variants_v3.csv")
    meth = ["original", "simple", "llmlingua2", "capef"]
    rows = []
    for _, r in pv.iterrows():
        for m in meth:
            rows.append({"id": r.id, "task": r.task, "method": m, "chars": len(str(r[m])), "cl100k": n_cl(r[m]),
                         "llama32": n_ll(r[m])})
    G = pd.DataFrame(rows)
    G.to_csv(OUT / "gold30_token_counts.csv", index=False)
    gs = G.groupby("method")[["chars", "cl100k", "llama32"]].mean().round(1).reindex(meth)
    base = G[G.method == "original"].set_index("id").cl100k
    G["d_cl100k"] = G.cl100k - G.id.map(base)
    gs["longer_than_original"] = G.groupby("method").d_cl100k.apply(lambda s: int((s > 0).sum())).reindex(meth)
    gs["shorter_than_original"] = G.groupby("method").d_cl100k.apply(lambda s: int((s < 0).sum())).reindex(meth)
    S["gold30_mean_tokens"] = gs.reset_index().to_dict("records")

    # ---- added text (CAPEF vs original) ----
    ad = []
    for _, r in pv.iterrows():
        aw = added_words(r.original, r.capef)
        ad.append({"id": r.id, "task": r.task, "n_added_words": len(aw), "added_words": " ".join(aw),
                   "added_sentences": added_tail(r.original, r.capef)})
    AD = pd.DataFrame(ad)
    AD.to_csv(OUT / "added_text.csv", index=False)
    S["gold30_capef_adds_words_share"] = float((AD.n_added_words > 0).mean())
    S["gold30_capef_added_sentence_share"] = float((AD.added_sentences != "").mean())
    S["gold30_top_added_sentences"] = Counter(s for x in AD.added_sentences for s in x.split(" | ") if s).most_common(8)

    # ---- pilot prompts ----
    pp = pd.read_csv(PB / "public_benchmark_prompts.csv")
    pt = []
    for _, r in pp.iterrows():
        pt.append({"benchmark": r.benchmark, "id": r.id, "orig_cl100k": n_cl(r.prompt), "capef_cl100k": n_cl(r.capef_prompt),
                   "orig_llama32": n_ll(r.prompt), "capef_llama32": n_ll(r.capef_prompt),
                   "orig_t5_with_prefix": n_t5(r.prompt), "over_128_t5": n_t5(r.prompt) > 128,
                   "capef_identical": str(r.prompt).strip() == str(r.capef_prompt).strip(),
                   "capef_added_sentences": added_tail(r.prompt, r.capef_prompt)})
    PT = pd.DataFrame(pt)
    PT.to_csv(OUT / "pilot_prompt_tokens.csv", index=False)
    S["pilot_prompt_tokens"] = PT.groupby("benchmark").agg(
        n=("id", "size"), orig_cl100k=("orig_cl100k", "mean"), capef_cl100k=("capef_cl100k", "mean"),
        n_capef_longer=("capef_cl100k", lambda s: int((s > PT.loc[s.index, "orig_cl100k"]).sum())),
        n_over_128_t5=("over_128_t5", "sum"), n_capef_identical=("capef_identical", "sum")).round(1).reset_index().to_dict("records")
    S["pilot_top_added_sentences"] = {b: Counter(s for x in g.capef_added_sentences for s in str(x).split(" | ") if s).most_common(5)
                                      for b, g in PT.groupby("benchmark")}

    # ---- example pairs for the appendix ----
    md = ["# Original and CAPEF prompts (examples for the appendix)\n",
          "Prompts as sent to the target model in the round 1–2 experiments. Token counts are cl100k_base.\n"]
    for _, r in pv.groupby("task", group_keys=False).head(1).iterrows():
        md.append(f"## Exp 6 gold-30 `{r.id}` ({r.task})\n\n**Original ({n_cl(r.original)} tokens):** {r.original}\n\n"
                  f"**CAPEF ({n_cl(r.capef)} tokens):** {r.capef}\n")
    for b in ["gsm8k", "humaneval"]:
        for _, r in pp[pp.benchmark == b].head(2).iterrows():
            md.append(f"## Pilot {b} `{r.id}`\n\n**Original ({n_cl(r.prompt)} tokens):**\n\n```\n{r.prompt}\n```\n\n"
                      f"**CAPEF ({n_cl(r.capef_prompt)} tokens):**\n\n```\n{r.capef_prompt}\n```\n")
    (OUT / "example_pairs.md").write_text("\n".join(md), encoding="utf-8")

    # ---- output caps ----
    dv = pd.read_csv(V3 / "downstream_v3_rows.csv")
    pr = pd.read_csv(PB / "public_benchmark_rows.csv")
    cap = []
    for (m, me), g in dv.groupby(["model", "method"]):
        cap.append({"study": "Exp 6 gold-30", "cap": 64, "benchmark": "gold30", "model": m, "method": me, "n": len(g),
                    "cap_hit_rate": float((g.eval_count >= 64).mean())})
    for (b, m, me), g in pr.groupby(["benchmark", "model", "method"]):
        cap.append({"study": "public pilot", "cap": 256, "benchmark": b, "model": m, "method": me, "n": len(g),
                    "cap_hit_rate": float((g.eval_count >= 256).mean())})
    C = pd.DataFrame(cap)
    C.round(3).to_csv(OUT / "output_cap_rates.csv", index=False)

    # ---- HumanEval: old harness vs fixed harness ----
    items = pp.set_index(["benchmark", "id"])
    he = pr[pr.benchmark == "humaneval"].copy()
    he["copy"] = he.groupby(["id", "model", "method"]).cumcount() + 1
    res = []
    for r in he.itertuples():
        it = items.loc[("humaneval", r.id)]
        out = str(r.output)
        code = extract_code(out, it.entry_point)
        if code is not None:
            prog = imports_of(it.prompt) + "\n" + code + "\n" + it.test + f"\ncheck({it.entry_point})\n"
            how = "fenced or full function"
        else:  # continuation-style completion: the old method
            prog = it.prompt + out + "\n" + it.test + f"\ncheck({it.entry_point})\n"
            how = "continuation"
        ok, err = run_check(prog)
        res.append({"id": r.id, "model": r.model, "method": r.method, "copy": r.copy, "old_correct": r.correct,
                    "fixed_correct": float(ok), "extraction": how, "has_fence": "```" in out,
                    "hit_cap": r.eval_count >= 256, "error": err})
    H = pd.DataFrame(res)
    H.to_csv(OUT / "humaneval_rescore.csv", index=False)
    Hl = H[~((H.model == "llama3.2:latest") & (H.method == "capef_full") & (H["copy"] == 1))]  # published = later copy
    S["humaneval_old_vs_fixed"] = Hl.groupby(["model", "method"]).agg(
        n=("id", "size"), old=("old_correct", "mean"), fixed=("fixed_correct", "mean"),
        fenced=("has_fence", "mean"), cap_hit=("hit_cap", "mean")).round(3).reset_index().to_dict("records")
    from scipy.stats import binomtest
    mc = []
    for m, g in Hl.groupby("model"):
        w = g.pivot_table(index="id", columns="method", values="fixed_correct")
        b01 = int(((w.original == 1) & (w.capef_full == 0)).sum())
        b10 = int(((w.original == 0) & (w.capef_full == 1)).sum())
        mc.append({"model": m, "orig_right_capef_wrong": b01, "orig_wrong_capef_right": b10,
                   "mcnemar_exact_p": 1.0 if b01 + b10 == 0 else float(binomtest(b10, b01 + b10, 0.5).pvalue)})
    S["humaneval_fixed_mcnemar"] = mc

    # ---- both llama3.2 CAPEF copies ----
    pr["copy"] = pr.groupby(["benchmark", "id", "model", "method"]).cumcount() + 1
    cp = pr.groupby(["benchmark", "model", "method", "copy"]).agg(n=("id", "size"), accuracy=("correct", "mean"),
                                                                 mean_latency_s=("latency_s", "mean"),
                                                                 mean_eval_count=("eval_count", "mean")).round(3).reset_index()
    cp.to_csv(OUT / "pilot_accuracy_copies.csv", index=False)
    S["run_order_and_loading"] = ("From round2_public_benchmark.py: for each model (llama3.2, mistral, llama2), all "
                                  "original prompts ran as one CodeCarbon batch, then all CAPEF prompts as a second "
                                  "batch; no warm-up request; Ollama loads the model on the first request, so model "
                                  "loading fell inside the first (original) batch of each model. Tracking mode was "
                                  "'process', which measures the Python client, not the Ollama server.")
    (OUT / "summary.json").write_text(json.dumps(S, indent=2, default=float))
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(gs.to_string())
        print(json.dumps({k: S[k] for k in ["gold30_capef_adds_words_share", "gold30_capef_added_sentence_share",
                                             "gold30_top_added_sentences", "pilot_prompt_tokens", "pilot_top_added_sentences"]},
                         indent=1, default=float))
        print(C.round(2).to_string(index=False))
        print(pd.DataFrame(S["humaneval_old_vs_fixed"]).to_string(index=False))
        print(pd.DataFrame(mc).to_string(index=False))
        print(cp.to_string(index=False))
        print(H.groupby(["extraction", "fixed_correct"]).error.agg(lambda s: Counter(s).most_common(3)).to_string())


if __name__ == "__main__":
    main()
