"""E1: energy coefficients of the target models and the compressors (GPU, NVML board energy).

Part A, target models (llama3.2 3B, mistral 7B), Ollama with num_ctx 16384 fixed:
  grid  input length L in {50, 250, 500, 1000, 2000, 4000, 8000} tokens (filler = SQuAD paragraphs)
        x num_predict in {1, 16, 64, 256, 512} x 3 independent filler texts = 105 cells per model
  each cell is one measured block: one unmeasured warm-up, then back-to-back requests until at least
  5 requests AND at least 3 s have elapsed (Step 0: CV 0.07 at 5 repeats; the counter updates every ~0.12 s)
  every request starts with a unique random ID so Ollama cannot reuse its prompt cache (found on 16 Dec:
  an identical repeat skips prefill but still reports the full prompt_eval_count)
  cell order randomised (seed 42); loaded idle 3 x 20 s per model
Part B, compressors (Ollama models unloaded, one compressor on the GPU at a time):
  FT-Rewriter v2 (FLAN-T5 Small) and v2_base (FLAN-T5 Base): 5 beams, input 512, max 384 new tokens,
    on 80 real prompts spanning 10-400 Llama tokens (T1, T2a, GSM8K, SQuAD); guard applied on the CPU
  LLMLingua-2 (xlm-roberta-large-meetingbank, rate 0.5) on the Part A filler texts at every L
  same block rule (>= 5 calls and >= 3 s); idle with the compressor loaded 3 x 20 s

Outputs in --out: meta.json, idle.csv, target_blocks.csv, target_requests.csv, compressor_blocks.csv,
compressor_outputs.csv, samples.csv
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
from g0_validate import ollama, sh  # noqa: E402
from gpumeter import NvmlMeter  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent.parent / "e3_rewriter"))
from filter_pairs import verbatim_items  # noqa: E402  (same guard rules as E3)

MODELS = {"llama3.2:latest": "dde5aa3fc5ff", "mistral:7b-instruct-v0.3-q4_0": "ff82381e2bea"}
LENGTHS = [50, 250, 500, 1000, 2000, 4000, 8000]
NPRED = [1, 16, 64, 256, 512]
N_TEXTS = 3
NUM_CTX = 16384
MIN_REPS, MIN_SECONDS = 5, 3.0
SEED = 42
TASK = ("\n\nTask: ignore the text above. Count upward from one, writing every number in English words, "
        "separated by commas. Do not stop.")
DATA = Path("/root/work/data")
E3 = Path("/root/work/e3")
PREFIX = "Simplify this prompt while preserving meaning: "
NUM = re.compile(r"\d+(?:[.,:/]\d+)*")


def nonce(rng: random.Random) -> str:
    return f"Request {rng.randrange(10**7, 10**8)}.\n"


def gen(model: str, prompt: str, num_predict: int) -> dict:
    opts = {"temperature": 0, "seed": SEED, "num_predict": num_predict, "num_ctx": NUM_CTX}
    return ollama("/api/generate", {"model": model, "prompt": prompt, "stream": False, "options": opts,
                                    "keep_alive": "30m"})


def unload(model: str) -> None:
    ollama("/api/generate", {"model": model, "keep_alive": 0})


def filler_streams() -> list[str]:
    sq = pd.read_json(DATA / "squad_train.jsonl", lines=True)
    ctx = sq.drop_duplicates("context")
    titles = ctx.title.drop_duplicates().sample(frac=1, random_state=SEED).tolist()
    streams = []
    for k in range(N_TEXTS):
        part = ctx[ctx.title.isin(titles[k::N_TEXTS])]
        streams.append("\n\n".join(part.context.tolist()[:400]))
    return streams


def idle(meter: NvmlMeter, label: str, rows: list, n: int = 3, secs: float = 20) -> float:
    vals = []
    for i in range(n):
        with meter.window() as w:
            time.sleep(secs)
        rows.append({"label": label, "i": i, "t0": w.t0, "seconds": w.seconds, "joules": w.joules, "mean_w": w.mean_w})
        vals.append(w.mean_w)
    return float(np.mean(vals))


def block(meter: NvmlMeter, call) -> tuple:
    outs = []
    with meter.window() as w:
        t0 = time.time()
        while len(outs) < MIN_REPS or time.time() - t0 < MIN_SECONDS:
            outs.append(call(len(outs)))
    return w, outs


def part_a(meter, out, rng, idle_rows, streams):
    blocks, reqs = [], []
    for model in MODELS:
        gen(model, "Hello.", 1)  # load with num_ctx 16384
        ps = [m for m in ollama("/api/ps", None).get("models", []) if m["name"] == model]
        assert ps and ps[0]["size_vram"] >= ps[0]["size"], f"{model} not fully on GPU: {ps}"
        # chars per token for this model's tokenizer, from the first 20k characters of stream 0
        r = gen(model, streams[0][:20000], 1)
        cpt = 20000 / max(r["prompt_eval_count"], 1)
        p_idle = idle(meter, f"loaded_{model}", idle_rows)
        cells = [(L, n, k) for L in LENGTHS for n in NPRED for k in range(N_TEXTS)]
        random.Random(SEED).shuffle(cells)
        for ci, (L, n, k) in enumerate(cells):
            body = streams[k][: int(L * cpt)]
            gen(model, nonce(rng) + "Warm-up.", 1)

            def call(i, body=body, n=n):
                t = time.time()
                res = gen(model, nonce(rng) + body + TASK, n)
                return t, time.time(), res

            w, outs = block(meter, call)
            pe = [o[2]["prompt_eval_count"] for o in outs]
            ev = [o[2].get("eval_count", 0) for o in outs]
            blocks.append({"model": model, "cell": ci, "L_target": L, "num_predict": n, "text": k,
                           "reps": len(outs), "seconds": w.seconds, "joules": w.joules, "mean_w": w.mean_w,
                           "idle_loaded_w": p_idle, "t_in_mean": float(np.mean(pe)), "t_out_mean": float(np.mean(ev)),
                           "prefill_s_mean": float(np.mean([o[2]["prompt_eval_duration"] for o in outs])) / 1e9,
                           "decode_s_mean": float(np.mean([o[2].get("eval_duration", 0) for o in outs])) / 1e9})
            for i, (t0, t1, res) in enumerate(outs):
                reqs.append({"model": model, "cell": ci, "i": i, "t0": t0, "t1": t1,
                             "prompt_eval_count": res["prompt_eval_count"], "eval_count": res.get("eval_count", 0),
                             "prompt_eval_s": res["prompt_eval_duration"] / 1e9,
                             "eval_s": res.get("eval_duration", 0) / 1e9, "load_s": res.get("load_duration", 0) / 1e9})
            if ci % 10 == 0:
                print(model, ci, L, n, k, len(outs), round(w.joules / len(outs), 2), "J/req", flush=True)
                pd.DataFrame(blocks).to_csv(out / "target_blocks.csv", index=False)
        unload(model)
        time.sleep(5)
    pd.DataFrame(blocks).to_csv(out / "target_blocks.csv", index=False)
    pd.DataFrame(reqs).to_csv(out / "target_requests.csv", index=False)


def ft_prompts() -> pd.DataFrame:
    pa = pd.read_csv(E3 / "pairs_all.csv") if (E3 / "pairs_all.csv").exists() else None
    rows = []
    if pa is not None:
        for tier, k in [("test", 40), ("T2a_awesome", 20)]:
            d = pa[pa.split == tier].copy()
            d["bin"] = pd.qcut(d.tok_in, 5, labels=False, duplicates="drop")
            rows.append(d.groupby("bin", group_keys=False).apply(
                lambda g: g.sample(min(len(g), k // 5), random_state=SEED))[["id", "split", "text", "tok_in"]])
    gsm = pd.read_json(DATA / "gsm8k_test.jsonl", lines=True).sample(10, random_state=SEED + 1)
    sq = pd.read_json(DATA / "squad_validation.jsonl", lines=True).drop_duplicates("question").sample(10, random_state=SEED + 1)
    rows.append(pd.DataFrame({"id": [f"gsm_{i}" for i in gsm.index], "split": "gsm8k", "text": gsm.question}))
    rows.append(pd.DataFrame({"id": [f"squad_{i}" for i in sq.index], "split": "squad", "text": sq.question}))
    return pd.concat(rows, ignore_index=True)


def part_b(meter, out, idle_rows, streams):
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    ltok = AutoTokenizer.from_pretrained("unsloth/Llama-3.2-3B-Instruct")
    cnt = lambda t: len(ltok.encode(t, add_special_tokens=False))  # noqa: E731
    blocks, outs_rows = [], []

    prompts = ft_prompts()
    prompts["L"] = prompts.text.map(cnt)
    for name in ["v2", "v2_base"]:
        path = E3 / "models" / name
        if not path.exists():
            print("missing", path)
            continue
        tok = AutoTokenizer.from_pretrained(path)
        model = AutoModelForSeq2SeqLM.from_pretrained(path).cuda().eval()
        p_idle = idle(meter, f"compressor_{name}", idle_rows)
        for _, r in prompts.iterrows():
            def call(i, text=r.text):
                with torch.no_grad():
                    enc = tok(PREFIX + text, max_length=512, truncation=True, return_tensors="pt").to("cuda")
                    g = model.generate(**enc, max_new_tokens=384, num_beams=5, early_stopping=True)
                    torch.cuda.synchronize()
                o = tok.decode(g[0], skip_special_tokens=True).strip()
                ok = (cnt(o) < cnt(text) and all(x in o for x in NUM.findall(text))
                      and all(x in o for x in verbatim_items(text)))
                return o, ok

            call(0)  # warm-up, unmeasured
            w, res = block(meter, call)
            o, ok = res[0]
            blocks.append({"compressor": f"ft_{name}", "item": r.id, "tier": r.split, "L": r.L, "reps": len(res),
                           "seconds": w.seconds, "joules": w.joules, "mean_w": w.mean_w, "idle_w": p_idle})
            outs_rows.append({"compressor": f"ft_{name}", "item": r.id, "tier": r.split, "L": r.L, "text": r.text,
                              "output": o, "L_out": cnt(o), "guard_accept": ok})
        print("done", name, flush=True)
        del model
        torch.cuda.empty_cache()
        time.sleep(5)

    from llmlingua import PromptCompressor

    comp = PromptCompressor(model_name="microsoft/llmlingua-2-xlm-roberta-large-meetingbank",
                            use_llmlingua2=True, device_map="cuda")
    p_idle = idle(meter, "compressor_llmlingua2", idle_rows)
    cpt = len(streams[0][:20000]) / cnt(streams[0][:20000])
    for L in LENGTHS:
        for k in range(N_TEXTS):
            text = streams[k][: int(L * cpt)]

            def call(i, text=text):
                res = comp.compress_prompt(text, rate=0.5, force_tokens=["\n", "?"])
                torch.cuda.synchronize()
                return res["compressed_prompt"]

            call(0)
            w, res = block(meter, call)
            blocks.append({"compressor": "llmlingua2", "item": f"filler_{L}_{k}", "tier": "filler", "L": cnt(text),
                           "reps": len(res), "seconds": w.seconds, "joules": w.joules, "mean_w": w.mean_w,
                           "idle_w": p_idle})
            outs_rows.append({"compressor": "llmlingua2", "item": f"filler_{L}_{k}", "tier": "filler", "L": cnt(text),
                              "text": text[:2000], "output": res[0][:2000], "L_out": cnt(res[0]), "guard_accept": True})
    print("done llmlingua2", flush=True)
    pd.DataFrame(blocks).to_csv(out / "compressor_blocks.csv", index=False)
    pd.DataFrame(outs_rows).to_csv(out / "compressor_outputs.csv", index=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--parts", default="AB")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    meter = NvmlMeter()
    meter.start_sampler()
    rng = random.Random(SEED)
    meta = {"gpu": meter.gpu_info(), "ollama_version": sh("ollama --version"), "models": MODELS,
            "num_ctx": NUM_CTX, "lengths": LENGTHS, "num_predict": NPRED, "n_texts": N_TEXTS,
            "min_reps": MIN_REPS, "min_seconds": MIN_SECONDS, "task_suffix": TASK,
            "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    idle_rows: list = []
    streams = filler_streams()
    idle(meter, "unloaded_start", idle_rows)
    try:
        if "A" in args.parts:
            part_a(meter, out, rng, idle_rows, streams)
        if "B" in args.parts:
            part_b(meter, out, idle_rows, streams)
    finally:
        meter.stop_sampler()
        pd.DataFrame(idle_rows).to_csv(out / "idle.csv", index=False)
        pd.DataFrame(meter.samples, columns=["t", "watts", "counter_j"]).to_csv(out / "samples.csv", index=False)
        meta["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        (out / "meta.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
