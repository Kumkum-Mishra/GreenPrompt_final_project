"""E2: does the Green Carbon Score (or prompt style and task) explain measured inference energy? (H2)

300 prompts from prompts_dataset.csv, stratified: 10 style strata (the 9 large styles + "Other", which pools
the 10 small styles that the GCS maps to weight 1.00) x 10 task types x 3 prompts, seed 42.
Each prompt is sent as written to llama3.2 3B (primary) and mistral 7B (replication), temperature 0,
num_predict 256, num_ctx 16384 (same settings as E1, so the E1 coefficients apply).

Step 0 protocol: model loaded and checked to be fully on the GPU; loaded idle 3 x 20 s at the start and the
end; prompt order randomised per model; for each prompt one unmeasured warm-up, then back-to-back
requests until at least 5 requests AND at least 3 s; each request starts with a unique random ID so Ollama
cannot reuse its prompt cache.

Outputs in --out: meta.json, e2_items.csv (the 300 prompts), idle.csv, e2_blocks.csv, e2_requests.csv
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from e1_calibrate import MODELS, NUM_CTX, SEED, block, gen, idle, nonce, unload  # noqa: E402
from g0_validate import ollama, sh  # noqa: E402
from gpumeter import NvmlMeter  # noqa: E402

DATA = Path("/root/work/data")
NPRED = 256
MAIN_STYLES = ["zero-shot", "one-shot", "few-shot", "chain-of-thought", "role-prompting", "persona-prompting",
               "tree-of-thought", "ReAct", "structured-prompt"]


def sample_items() -> pd.DataFrame:
    d = pd.read_csv(DATA / "prompts_dataset.csv")
    d.columns = ["prompt", "style_raw", "task", "tok_dataset"]
    d["style"] = d.style_raw.where(d.style_raw.isin(MAIN_STYLES), "Other")
    d = d.drop_duplicates("prompt").reset_index().rename(columns={"index": "row"})
    picks = []
    for (s, t), g in d.groupby(["style", "task"]):
        picks.append(g.sample(min(3, len(g)), random_state=SEED))
    out = pd.concat(picks, ignore_index=True)
    # top up any short stratum from the same style (keeps 30 per style)
    for s, g in out.groupby("style"):
        if len(g) < 30:
            pool = d[(d["style"] == s) & ~d.row.isin(out.row)]
            out = pd.concat([out, pool.sample(30 - len(g), random_state=SEED)], ignore_index=True)
    out["item"] = [f"p{r:04d}" for r in out.row]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--models", default=",".join(MODELS))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    items = sample_items()
    items.to_csv(out / "e2_items.csv", index=False)
    print(len(items), "prompts;", items.groupby("style").size().to_dict(), flush=True)

    meter = NvmlMeter()
    meter.start_sampler()
    rng = random.Random(SEED + 2)
    meta = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "gpu": meter.gpu_info(), "ollama": sh("ollama --version"),
            "digests": sh("ollama list"), "num_predict": NPRED, "num_ctx": NUM_CTX, "n_items": len(items)}
    (out / "meta.json").write_text(json.dumps(meta, indent=2))

    idle_rows, blocks, reqs = [], [], []
    for model in a.models.split(","):
        gen(model, "Hello.", 1)
        ps = [m for m in ollama("/api/ps", None).get("models", []) if m["name"] == model]
        assert ps and ps[0]["size_vram"] >= ps[0]["size"], f"{model} not fully on GPU: {ps}"
        p_idle0 = idle(meter, f"loaded_start_{model}", idle_rows)
        order = items.sample(frac=1, random_state=SEED + list(MODELS).index(model)).item.tolist()
        texts = dict(zip(items.item, items.prompt))
        for j, it in enumerate(order):
            gen(model, nonce(rng) + "Warm-up.", 1)

            def call(i, p=texts[it]):
                t = time.time()
                res = gen(model, nonce(rng) + p, NPRED)
                return t, time.time(), res

            w, outs = block(meter, call)
            ev = [o[2].get("eval_count", 0) for o in outs]
            blocks.append({"model": model, "item": it, "order": j, "reps": len(outs), "seconds": w.seconds,
                           "joules": w.joules, "mean_w": w.mean_w, "idle_loaded_w": p_idle0,
                           "t_in_mean": float(np.mean([o[2]["prompt_eval_count"] for o in outs])),
                           "t_out_mean": float(np.mean(ev)), "t_out_sd": float(np.std(ev)),
                           "cap_hit_rate": float(np.mean([e >= NPRED for e in ev])),
                           "prefill_s_mean": float(np.mean([o[2]["prompt_eval_duration"] for o in outs])) / 1e9,
                           "decode_s_mean": float(np.mean([o[2].get("eval_duration", 0) for o in outs])) / 1e9,
                           "output_first": outs[0][2].get("response", "")})
            for i, (t0, t1, res) in enumerate(outs):
                reqs.append({"model": model, "item": it, "i": i, "t0": t0, "t1": t1,
                             "prompt_eval_count": res["prompt_eval_count"], "eval_count": res.get("eval_count", 0),
                             "prompt_eval_s": res["prompt_eval_duration"] / 1e9,
                             "eval_s": res.get("eval_duration", 0) / 1e9, "load_s": res.get("load_duration", 0) / 1e9})
            if j % 25 == 0:
                print(model, j, it, len(outs), round(w.joules / len(outs), 1), "J/req", flush=True)
                pd.DataFrame(blocks).to_csv(out / "e2_blocks.csv", index=False)
        p_idle1 = idle(meter, f"loaded_end_{model}", idle_rows)
        # use the mean of start and end loaded idle for this model
        for b in blocks:
            if b["model"] == model:
                b["idle_loaded_w"] = (p_idle0 + p_idle1) / 2
        unload(model)
        time.sleep(5)

    pd.DataFrame(blocks).to_csv(out / "e2_blocks.csv", index=False)
    pd.DataFrame(reqs).to_csv(out / "e2_requests.csv", index=False)
    pd.DataFrame(idle_rows).to_csv(out / "idle.csv", index=False)
    meter.stop_sampler()
    meta["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    print("E2_DONE", flush=True)


if __name__ == "__main__":
    main()
