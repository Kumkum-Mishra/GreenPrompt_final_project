"""E4 stage 2: meter the target models on every (item, intervention) prompt from e4_prepare.py.

Per model (llama3.2 3B, mistral 7B; num_ctx 16384, temperature 0; num_predict 64 for workload A, 384 for B):
  load check (fully on GPU), loaded idle 4 x 20 s at the start and end, and 2 x 20 s every 100 items (drift); the first window of each
  idle period is dropped in the analysis (settling);
  items in random order; within an item the conditions in random order; each condition one unmeasured warm-up,
  then >= 5 back-to-back requests and >= 3 s; every request starts with a unique random ID (no prompt cache).
  A condition whose prompt is identical to I0 (rewrite rejected by its guard, or nothing to strip) is not re-run:
  its target energy is I0's by construction, and the analysis reuses I0's block.
  Retest: a second pass over 25% of items (all their measured conditions) for test-retest reliability.
Resumable: blocks already in e4_blocks.csv are skipped, so the script can be restarted after an interruption.

Outputs in --out (the e4_prepare folder): run_meta.json, e4_blocks.csv, e4_requests.csv, e4_idle.csv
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
from e1_calibrate import MODELS, block, gen, idle, nonce, unload  # noqa: E402
from g0_validate import ollama, sh  # noqa: E402
from gpumeter import NvmlMeter  # noqa: E402

SEED = 42
NPRED = {"A": 64, "B": 384}
RETEST = 0.25


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--models", default=",".join(MODELS))
    a = ap.parse_args()
    out = Path(a.out)
    items = pd.read_csv(out / "e4_items.csv")
    V = pd.read_csv(out / "e4_variants.csv")
    wl = dict(zip(items.item, items.workload))
    prompts = {(r.item, r.condition): r.prompt for r in V.itertuples()}
    same = {(r.item, r.condition): bool(r.same_as_I0) for r in V.itertuples()}
    conds = V.groupby("item").condition.apply(list).to_dict()

    bpath, rpath, ipath = out / "e4_blocks.csv", out / "e4_requests.csv", out / "e4_idle.csv"
    blocks = pd.read_csv(bpath).to_dict("records") if bpath.exists() else []
    reqs = pd.read_csv(rpath).to_dict("records") if rpath.exists() else []
    idle_rows = pd.read_csv(ipath).to_dict("records") if ipath.exists() else []
    done = {(b["model"], b["item"], b["condition"], b["pass"]) for b in blocks}

    meter = NvmlMeter()
    meter.start_sampler()
    rng = random.Random(SEED + len(blocks))  # nonces only
    (out / "run_meta.json").write_text(json.dumps({"gpu": meter.gpu_info(), "ollama": sh("ollama --version"),
                                                   "digests": sh("ollama list"), "npred": NPRED, "retest": RETEST,
                                                   "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
                                                  indent=2))

    def save():
        pd.DataFrame(blocks).to_csv(bpath, index=False)
        pd.DataFrame(reqs).to_csv(rpath, index=False)
        pd.DataFrame(idle_rows).to_csv(ipath, index=False)

    all_items = items.item.tolist()
    retest_items = set(items.sample(frac=RETEST, random_state=SEED).item)
    for mi, model in enumerate(a.models.split(",")):
        todo = [(it, c, p) for p, pool in ((1, all_items), (2, [i for i in all_items if i in retest_items]))
                for it in pool for c in conds[it]
                if not (c != "I0" and same[(it, c)]) and (model, it, c, p) not in done]
        if not todo:
            continue
        gen(model, "Hello.", 1)
        ps = [m for m in ollama("/api/ps", None).get("models", []) if m["name"] == model]
        assert ps and ps[0]["size_vram"] >= ps[0]["size"], f"{model} not fully on GPU: {ps}"
        idle(meter, f"loaded_start_{model}", idle_rows, n=4)
        for p, pool in ((1, all_items), (2, sorted(retest_items))):
            order = pool[:]
            random.Random(SEED + 10 * mi + p).shuffle(order)
            for j, it in enumerate(order):
                cs = [c for c in conds[it] if not (c != "I0" and same[(it, c)]) and (model, it, c, p) not in done]
                random.Random(f"{SEED}-{model}-{it}-{p}").shuffle(cs)
                for c in cs:
                    gen(model, nonce(rng) + "Warm-up.", 1)

                    def call(i, text=prompts[(it, c)], n=NPRED[wl[it]]):
                        t = time.time()
                        res = gen(model, nonce(rng) + text, n)
                        return t, time.time(), res

                    w, outs = block(meter, call)
                    ev = [o[2].get("eval_count", 0) for o in outs]
                    blocks.append({"model": model, "item": it, "condition": c, "pass": p, "order": j,
                                   "t_start": w.t0, "reps": len(outs),
                                   "seconds": w.seconds, "joules": w.joules, "mean_w": w.mean_w,
                                   "t_in_mean": float(np.mean([o[2]["prompt_eval_count"] for o in outs])),
                                   "t_out_mean": float(np.mean(ev)), "t_out_sd": float(np.std(ev)),
                                   "cap_hit_rate": float(np.mean([e >= NPRED[wl[it]] for e in ev])),
                                   "prefill_s_mean": float(np.mean([o[2]["prompt_eval_duration"] for o in outs])) / 1e9,
                                   "decode_s_mean": float(np.mean([o[2].get("eval_duration", 0) for o in outs])) / 1e9,
                                   "n_distinct_outputs": len({o[2].get("response", "") for o in outs}),
                                   "output_first": outs[0][2].get("response", "")})
                    done.add((model, it, c, p))
                    for i, (t0, t1, res) in enumerate(outs):
                        reqs.append({"model": model, "item": it, "condition": c, "pass": p, "i": i, "t0": t0, "t1": t1,
                                     "prompt_eval_count": res["prompt_eval_count"],
                                     "eval_count": res.get("eval_count", 0),
                                     "prompt_eval_s": res["prompt_eval_duration"] / 1e9,
                                     "eval_s": res.get("eval_duration", 0) / 1e9, "response": res.get("response", "")})
                if j % 20 == 0:
                    print(model, "pass", p, j, "/", len(order), it, flush=True)
                    save()
                if j and j % 100 == 0:
                    idle(meter, f"loaded_mid_{model}_p{p}_{j}", idle_rows, n=2)
        idle(meter, f"loaded_end_{model}", idle_rows, n=4)
        save()
        unload(model)
        time.sleep(5)
    meter.stop_sampler()
    save()
    print("E4_RUN_DONE", flush=True)


if __name__ == "__main__":
    main()
