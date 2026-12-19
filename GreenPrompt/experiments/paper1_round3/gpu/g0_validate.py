"""Step 0 on GPU: validate the NVML energy counter before any experiment.

Sequence (about 10 minutes):
  1. idle with no model loaded: 5 windows of 20 s
  2. load ladder: fp16 matrix multiplies of size 256 to 8192, 15 s each
     (run in a child process so its CUDA context does not stay resident)
  3. per model: load, idle with the model resident (3 x 20 s),
     10 timed requests, the same 10-request block under CodeCarbon
     process mode (the historical protocol), then unload

Outputs in --out: meta.json, windows.csv, requests.csv, codecarbon.csv,
samples.csv, verdict.json.

Pass criteria:
  a. ladder mean watts rise with matrix size
  b. each model's mean request watts exceed resident-idle mean + 5 SD
  c. counter energy and integrated sampled power agree within 5 percent
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

OLLAMA = "http://127.0.0.1:11434"
MODELS = ["llama3.2:latest", "mistral:7b-instruct-v0.3-q4_0"]
PROMPTS = [
    "Explain in about 50 words why the sky looks blue.",
    "Explain in about 50 words how a refrigerator keeps food cold.",
    "Explain in about 50 words what photosynthesis does for a plant.",
    "Explain in about 50 words why bridges have expansion joints.",
    "Explain in about 50 words how a vaccine trains the immune system.",
    "Explain in about 50 words why ice floats on water.",
    "Explain in about 50 words what a database index is for.",
    "Explain in about 50 words how tides are caused.",
    "Explain in about 50 words why airplanes can fly.",
    "Explain in about 50 words what inflation means in economics.",
]
OPTIONS = {"temperature": 0, "seed": 42, "num_predict": 64}
LADDER = [256, 1024, 2048, 4096, 8192]


def ladder_worker(size: int, seconds: float) -> None:
    """Child process: busy-loop an fp16 matmul and report counter energy."""
    import pynvml
    import torch
    pynvml.nvmlInit()
    h = pynvml.nvmlDeviceGetHandleByIndex(0)
    a = torch.randn(size, size, device="cuda", dtype=torch.float16)
    b = torch.randn(size, size, device="cuda", dtype=torch.float16)
    for _ in range(3):
        a @ b
    torch.cuda.synchronize()
    t0, e0 = time.time(), pynvml.nvmlDeviceGetTotalEnergyConsumption(h)
    while time.time() - t0 < seconds:
        for _ in range(20):
            a @ b
        torch.cuda.synchronize()
    t1, e1 = time.time(), pynvml.nvmlDeviceGetTotalEnergyConsumption(h)
    print(json.dumps({"t0": t0, "t1": t1, "joules": (e1 - e0) / 1000}))


def ollama(path: str, payload: dict | None = None, timeout: float = 600) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(OLLAMA + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def generate(model: str, prompt: str, keep_alive: str = "30m") -> dict:
    return ollama("/api/generate", {"model": model, "prompt": prompt, "stream": False,
                                    "options": OPTIONS, "keep_alive": keep_alive})


def unload(model: str) -> None:
    ollama("/api/generate", {"model": model, "keep_alive": 0})


def sh(cmd: str) -> str:
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception as exc:
        return f"error: {exc}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/g0")
    ap.add_argument("--ladder-worker", nargs=2, type=float)
    ap.add_argument("--idle-seconds", type=float, default=20)
    args = ap.parse_args()
    if args.ladder_worker:
        ladder_worker(int(args.ladder_worker[0]), args.ladder_worker[1])
        return

    from gpumeter import NvmlMeter
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    meter = NvmlMeter()
    meta = {
        "gpu": meter.gpu_info(),
        "host": platform.node(), "platform": platform.platform(),
        "cpu": sh("lscpu | grep 'Model name' | sed 's/.*: *//'"),
        "ollama_version": ollama("/api/version").get("version"),
        "models": {m: sh(f"ollama show --modelfile {m} | grep -m1 ^FROM | sed 's#.*sha256-##'") for m in MODELS},
        "options": OPTIONS,
        "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta["gpu"]), flush=True)

    windows: list[dict] = []
    req_rows: list[dict] = []
    cc_rows: list[dict] = []

    def record(name: str, w, **extra) -> None:
        windows.append({"event": name, "t0": w.t0, "t1": w.t1, "seconds": w.seconds,
                        "joules": w.joules, "mean_w": w.mean_w, **extra})
        print(f"  {name:<36} {w.seconds:6.1f} s  {w.mean_w:7.1f} W", flush=True)

    meter.start_sampler()
    for m in MODELS:
        unload(m)
    time.sleep(10)

    print("1. idle, no model loaded", flush=True)
    for i in range(5):
        with meter.window() as w:
            time.sleep(args.idle_seconds)
        record(f"idle_unloaded_{i + 1}", w)

    print("2. load ladder", flush=True)
    for size in LADDER:
        res = subprocess.run([sys.executable, __file__, "--ladder-worker", str(size), "15"],
                             capture_output=True, text=True, check=True)
        r = json.loads(res.stdout.strip().splitlines()[-1])
        windows.append({"event": f"ladder_{size}", "t0": r["t0"], "t1": r["t1"],
                        "seconds": r["t1"] - r["t0"], "joules": r["joules"],
                        "mean_w": r["joules"] / (r["t1"] - r["t0"]), "matrix": size})
        print(f"  ladder_{size:<29} {r['t1'] - r['t0']:6.1f} s  {windows[-1]['mean_w']:7.1f} W", flush=True)
        time.sleep(10)

    print("3. model check", flush=True)
    for model in MODELS:
        with meter.window() as w:
            r = generate(model, "Say OK.")
        record(f"warmup_{model}", w, load_s=(r.get("load_duration") or 0) / 1e9)
        time.sleep(5)
        for i in range(3):
            with meter.window() as w:
                time.sleep(args.idle_seconds)
            record(f"idle_loaded_{model}_{i + 1}", w)
        with meter.window() as blk:
            for i, prompt in enumerate(PROMPTS):
                with meter.window() as w:
                    r = generate(model, prompt)
                req_rows.append({
                    "model": model, "i": i, "t0": w.t0, "t1": w.t1, "wall_s": w.seconds,
                    "joules": w.joules, "mean_w": w.mean_w,
                    "prompt_eval_count": r.get("prompt_eval_count"), "eval_count": r.get("eval_count"),
                    "prefill_s": (r.get("prompt_eval_duration") or 0) / 1e9,
                    "decode_s": (r.get("eval_duration") or 0) / 1e9,
                    "load_s": (r.get("load_duration") or 0) / 1e9,
                })
        record(f"block_{model}", blk)
        time.sleep(5)
        # Same requests under the historical CodeCarbon protocol, for the boundary table.
        try:
            from codecarbon import OfflineEmissionsTracker
            tr = OfflineEmissionsTracker(tracking_mode="process", country_iso_code="USA",
                                         save_to_file=False, log_level="error",
                                         measure_power_secs=1, allow_multiple_runs=True)
            with meter.window() as w:
                tr.start()
                for prompt in PROMPTS:
                    generate(model, prompt)
                tr.stop()
            d = tr.final_emissions_data
            cc_rows.append({"model": model, "seconds": w.seconds, "nvml_joules": w.joules,
                            "cc_total_kwh": d.energy_consumed, "cc_gpu_kwh": d.gpu_energy,
                            "cc_cpu_kwh": d.cpu_energy, "cc_ram_kwh": d.ram_energy,
                            "cc_cpu_power_w": d.cpu_power, "cc_gpu_power_w": d.gpu_power})
        except Exception as exc:
            print(f"  CodeCarbon comparison skipped: {exc}", flush=True)
        unload(model)
        time.sleep(10)
    meter.stop_sampler()

    win = pd.DataFrame(windows)
    req = pd.DataFrame(req_rows)
    smp = pd.DataFrame(meter.samples, columns=["t", "watts", "counter_j"])
    win.to_csv(out / "windows.csv", index=False)
    req.to_csv(out / "requests.csv", index=False)
    pd.DataFrame(cc_rows).to_csv(out / "codecarbon.csv", index=False)
    smp.to_csv(out / "samples.csv", index=False)

    # Verdict
    ladder = win[win.event.str.startswith("ladder_")].sort_values("matrix")
    monotone = bool(np.all(np.diff(ladder.mean_w.to_numpy()) > 0))
    idle_unloaded = win[win.event.str.startswith("idle_unloaded")].mean_w
    model_checks = {}
    for model in MODELS:
        idle = win[win.event.str.startswith(f"idle_loaded_{model}")].mean_w
        thr = float(idle.mean() + 5 * idle.std(ddof=1))
        req_w = float(req[req.model == model].mean_w.mean())
        model_checks[model] = {"idle_loaded_w": float(idle.mean()), "idle_loaded_sd": float(idle.std(ddof=1)),
                               "threshold_w": thr, "request_w": req_w, "above": req_w > thr,
                               "request_net_j_mean": float((req[req.model == model].joules
                                                            - idle.mean() * req[req.model == model].wall_s).mean())}
    # Counter vs integrated sampled power over the whole sampled span.
    dt = np.diff(smp.t.to_numpy())
    integ = float(np.sum(dt * smp.watts.to_numpy()[:-1]))
    counter = float(smp.counter_j.iloc[-1] - smp.counter_j.iloc[0])
    agree = abs(integ - counter) / counter
    changes = smp.t[smp.counter_j.diff() > 0].diff().dropna()
    verdict = {
        "pass": monotone and all(v["above"] for v in model_checks.values()) and agree < 0.05,
        "ladder_w": dict(zip(ladder.matrix.astype(int).astype(str), ladder.mean_w.round(1))),
        "ladder_monotone": monotone,
        "idle_unloaded_w": float(idle_unloaded.mean()), "idle_unloaded_sd": float(idle_unloaded.std(ddof=1)),
        "models": model_checks,
        "counter_vs_integrated_rel_diff": agree,
        "counter_update_interval_s_median": float(changes.median()) if len(changes) else None,
    }
    (out / "verdict.json").write_text(json.dumps(verdict, indent=2))
    print(json.dumps(verdict, indent=2), flush=True)


if __name__ == "__main__":
    main()
