"""P2-4 + P2-5 on GPU: per-model energy calibration and the task benchmark, NVML board energy.

For each model in MODELS (Ollama, temperature 0, seed 42, num_ctx 8192; thinking switched off where the model has it):
  load check (fully on GPU), loaded idle 3 x 20 s at start and end, 2 x 20 s every 200 benchmark items (drift);
  P2-4 calibration: input length L in {64, 1024, 4096} tokens x output cap in {16, 128, 512} x 2 filler texts
        = 18 cells; each cell one unmeasured warm-up then >= 5 back-to-back requests and >= 3 s (Paper 1 Step 0 rule);
        the task makes the model count upward in words so the cap is reached; unique random ID per request.
  P2-5 benchmark: the 800 frozen items (items/items.csv), items in random order (seed per model);
        per item one unmeasured warm-up, then the item is repeated back-to-back until >= 3 s have elapsed
        (minimum 1, maximum 200 requests; see deviation D2); unique random ID per request (no prompt cache);
        retest: a second pass over a frozen 10% of items for test-retest reliability.
Resumable: rows already present in the output CSVs are skipped.

Outputs in --out/<model_tag>/: meta.json, calib_blocks.csv, bench_blocks.csv, bench_requests.csv, idle.csv
Usage: python p2_run.py --out ../runs [--models tag1,tag2] [--n_per_task 200] [--skip_calib]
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gpumeter import NvmlMeter  # noqa: E402

OLLAMA = "http://127.0.0.1:11434"
MODELS = [
    "ministral-3:3b", "llama3.2:3b", "gemma3:4b", "llama3.1:8b", "granite4.2:8b", "qwen3.5:9b", "gemma3:12b",
    "mistral-nemo:12b", "phi4:14b", "mistral-small3.2:24b", "gemma3:27b", "qwen3:30b-a3b-instruct-2507-q4_K_M",
    "gemma4:26b", "qwen3:32b",
]
SEED = 42
NUM_CTX = 8192
CAL_L = [64, 1024, 4096]
CAL_CAP = [16, 128, 512]
CAL_TEXTS = 2
MIN_REPS, MIN_SECONDS = 5, 3.0          # calibration blocks (Paper 1 rule)
B_MIN_SECONDS, B_MAX_REPS = 3.0, 200    # benchmark blocks (max raised from 5 after the smoke test: blocks < 0.5 s read ~19% low)
RETEST = 0.10
TASK = ("\n\nTask: ignore the text above. Count upward from one, writing every number in English words, "
        "separated by commas. Do not stop.")


def ollama(path: str, payload: dict | None = None, timeout: float = 900) -> dict:
    import urllib.request
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(OLLAMA + path, data=data, headers={"Content-Type": "application/json"},
                                 method="GET" if payload is None else "POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def sh(cmd: str) -> str:
    import subprocess
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()


class Model:
    def __init__(self, tag: str):
        self.tag = tag
        show = ollama("/api/show", {"model": tag})
        self.capabilities = show.get("capabilities", [])
        self.thinking = "thinking" in self.capabilities
        self.details = show.get("details", {})
        self.digest = next((m.get("digest") for m in ollama("/api/tags", None).get("models", [])
                            if m.get("name") == tag or m.get("model") == tag), None)

    def gen(self, prompt: str, num_predict: int, keep_alive: str = "30m") -> dict:
        body = {"model": self.tag, "prompt": prompt, "stream": False, "keep_alive": keep_alive,
                "options": {"temperature": 0, "seed": SEED, "num_predict": num_predict, "num_ctx": NUM_CTX}}
        if self.thinking:
            body["think"] = False
        return ollama("/api/generate", body)

    def unload(self) -> None:
        ollama("/api/generate", {"model": self.tag, "keep_alive": 0})


def nonce(rng: random.Random) -> str:
    return f"Request {rng.randrange(10**7, 10**8)}.\n"


def idle(meter: NvmlMeter, label: str, rows: list, n: int = 3, secs: float = 20) -> None:
    for i in range(n):
        with meter.window() as w:
            time.sleep(secs)
        rows.append({"label": label, "i": i, "t0": w.t0, "seconds": w.seconds, "joules": w.joules, "mean_w": w.mean_w})


def block(meter: NvmlMeter, call, min_reps: int, min_s: float, max_reps: int = 10**6) -> tuple:
    outs = []
    with meter.window() as w:
        t0 = time.time()
        while (len(outs) < min_reps or time.time() - t0 < min_s) and len(outs) < max_reps:
            outs.append(call(len(outs)))
    return w, outs


def filler_streams() -> list[str]:
    from datasets import load_dataset
    ctx = load_dataset("rajpurkar/squad", split="train").to_pandas().drop_duplicates("context")
    titles = ctx.title.drop_duplicates().sample(frac=1, random_state=SEED).tolist()
    return ["\n\n".join(ctx[ctx.title.isin(titles[k::CAL_TEXTS])].context.tolist()[:300]) for k in range(CAL_TEXTS)]


def rec(res: dict) -> dict:
    return {"prompt_eval_count": res.get("prompt_eval_count", 0), "eval_count": res.get("eval_count", 0),
            "prompt_eval_s": res.get("prompt_eval_duration", 0) / 1e9, "eval_s": res.get("eval_duration", 0) / 1e9,
            "load_s": res.get("load_duration", 0) / 1e9, "done_reason": res.get("done_reason", "")}


def run_model(tag: str, mi: int, root: Path, meter: NvmlMeter, items: pd.DataFrame, streams, skip_calib: bool):
    out = root / tag.replace(":", "_").replace("/", "_")
    out.mkdir(parents=True, exist_ok=True)
    paths = {k: out / f"{k}.csv" for k in ["calib_blocks", "bench_blocks", "bench_requests", "idle"]}
    tabs = {k: (pd.read_csv(p).to_dict("records") if p.exists() else []) for k, p in paths.items()}

    def save():
        for k, p in paths.items():
            pd.DataFrame(tabs[k]).to_csv(p, index=False)

    m = Model(tag)
    rng = random.Random(f"{SEED}-{tag}-{len(tabs['bench_blocks'])}-{len(tabs['calib_blocks'])}")
    m.gen("Hello.", 1)
    ps = [x for x in ollama("/api/ps", None).get("models", []) if x["name"] == tag or x.get("model") == tag]
    assert ps and ps[0]["size_vram"] >= ps[0]["size"], f"{tag} not fully on GPU: {ps}"
    meta = {"model": tag, "digest": m.digest, "details": m.details, "capabilities": m.capabilities,
            "think_disabled": m.thinking, "num_ctx": NUM_CTX, "size_vram": ps[0]["size_vram"],
            "gpu": meter.gpu_info(), "ollama": sh("ollama --version"),
            "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    idle(meter, "loaded_start", tabs["idle"])

    # ---------------- P2-4 calibration
    if not skip_calib:
        r = m.gen(streams[0][:20000], 1)
        cpt = 20000 / max(r["prompt_eval_count"], 1)
        cells = [(L, c, k) for L in CAL_L for c in CAL_CAP for k in range(CAL_TEXTS)]
        random.Random(f"{SEED}-{tag}-cal").shuffle(cells)
        done = {(b["L_target"], b["cap"], b["text"]) for b in tabs["calib_blocks"]}
        for ci, (L, cap, k) in enumerate(cells):
            if (L, cap, k) in done:
                continue
            body = streams[k][: int(L * cpt)]
            m.gen(nonce(rng) + "Warm-up.", 1)
            w, outs = block(meter, lambda i, body=body, cap=cap: m.gen(nonce(rng) + body + TASK, cap),
                            MIN_REPS, MIN_SECONDS)
            rr = [rec(o) for o in outs]
            tabs["calib_blocks"].append({"model": tag, "L_target": L, "cap": cap, "text": k, "reps": len(outs),
                                         "seconds": w.seconds, "joules": w.joules, "mean_w": w.mean_w, "t0": w.t0,
                                         "t_in_mean": np.mean([x["prompt_eval_count"] for x in rr]),
                                         "t_out_mean": np.mean([x["eval_count"] for x in rr]),
                                         "prefill_s_mean": np.mean([x["prompt_eval_s"] for x in rr]),
                                         "decode_s_mean": np.mean([x["eval_s"] for x in rr])})
            save()
        print(tag, "calibration done", flush=True)

    # ---------------- P2-5 benchmark (+ retest)
    retest = set(items.sample(frac=RETEST, random_state=SEED).item)
    done = {(b["item"], b["pass"]) for b in tabs["bench_blocks"]}
    for p, pool in ((1, items.item.tolist()), (2, sorted(retest))):
        order = pool[:]
        random.Random(f"{SEED}-{tag}-bench-{p}").shuffle(order)
        for j, it in enumerate(order):
            if (it, p) in done:
                continue
            r = items.loc[it]
            m.gen(nonce(rng) + "Warm-up.", 1)
            w, outs = block(meter, lambda i, r=r: (time.time(), m.gen(nonce(rng) + r.prompt, int(r.num_predict))),
                            1, B_MIN_SECONDS, B_MAX_REPS)
            rr = [rec(o[1]) for o in outs]
            resp = [o[1].get("response", "") for o in outs]
            tabs["bench_blocks"].append({
                "model": tag, "item": it, "task": r.task, "pass": p, "order": j, "reps": len(outs),
                "seconds": w.seconds, "joules": w.joules, "mean_w": w.mean_w, "t0": w.t0,
                "t_in": np.mean([x["prompt_eval_count"] for x in rr]), "t_out": np.mean([x["eval_count"] for x in rr]),
                "t_out_sd": float(np.std([x["eval_count"] for x in rr])),
                "prefill_s": np.mean([x["prompt_eval_s"] for x in rr]), "decode_s": np.mean([x["eval_s"] for x in rr]),
                "cap_hit": float(np.mean([x["eval_count"] >= r.num_predict for x in rr])),
                "n_distinct_outputs": len(set(resp)), "response": resp[0]})
            for i, ((t0, res), x) in enumerate(zip(outs, rr)):
                tabs["bench_requests"].append({"model": tag, "item": it, "pass": p, "i": i, "t0": t0, **x})
            done.add((it, p))
            if j % 25 == 0:
                print(tag, "pass", p, j, "/", len(order), it, round(w.joules / len(outs), 1), "J/req", flush=True)
                save()
            if p == 1 and j and j % 200 == 0:
                idle(meter, f"loaded_mid_{j}", tabs["idle"], n=2)
    idle(meter, "loaded_end", tabs["idle"])
    save()
    m.unload()
    meta["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    time.sleep(5)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--n_per_task", type=int, default=200)
    ap.add_argument("--skip_calib", action="store_true")
    a = ap.parse_args()
    root = Path(a.out)
    root.mkdir(parents=True, exist_ok=True)
    items = pd.read_csv(HERE / "items" / "items.csv")
    items = items.groupby("task", group_keys=False).head(a.n_per_task).set_index("item", drop=False)
    streams = None if a.skip_calib else filler_streams()
    meter = NvmlMeter()
    meter.start_sampler()
    idle_rows: list = []
    idle(meter, "unloaded_start", idle_rows)
    pd.DataFrame(idle_rows).to_csv(root / f"idle_unloaded_{int(time.time())}.csv", index=False)
    try:
        for mi, tag in enumerate(a.models.split(",")):
            run_model(tag, mi, root, meter, items, streams, a.skip_calib)
    finally:
        meter.stop_sampler()
        pd.DataFrame(meter.samples, columns=["t", "watts", "counter_j"]).to_csv(
            root / f"samples_{int(time.time())}.csv", index=False)
    print("P2_RUN_DONE", flush=True)


if __name__ == "__main__":
    main()
