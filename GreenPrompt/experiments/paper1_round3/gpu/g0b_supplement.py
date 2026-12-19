"""Step 0 supplement: three protocol checks the first run showed were needed.

1. Duty-cycle ladder. The matrix-size ladder hit the 250 W power cap from
   size 1024 upward, so it could not show a monotone rise. Here an 8192 fp16
   matmul is kept busy for 0, 25, 50, 75 and 100 percent of each 1 s cycle.
2. Cold start. After an idle pause the first request ran 25 to 1,000 times
   slower in prefill. Measure first-request prefill time after idle gaps of
   0, 5, 10, 20 and 40 s to set the longest safe gap in later experiments.
3. Repeat count. A warm request lasts about 0.3 s and the counter updates
   about every 0.12 s, so single-request energy is noisy. For r in 1, 3, 5, 10
   back-to-back repeats of the same prompt (temperature 0), measure energy
   per request over 8 trials and report its coefficient of variation.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from g0_validate import generate, unload
from gpumeter import NvmlMeter

MODEL = "llama3.2:latest"
PROMPT = "Explain in about 50 words why the sky looks blue."


def duty_worker(duty: float, seconds: float) -> None:
    import pynvml
    import torch
    pynvml.nvmlInit()
    h = pynvml.nvmlDeviceGetHandleByIndex(0)
    a = torch.randn(8192, 8192, device="cuda", dtype=torch.float16)
    b = torch.randn(8192, 8192, device="cuda", dtype=torch.float16)
    a @ b
    torch.cuda.synchronize()
    t0, e0 = time.time(), pynvml.nvmlDeviceGetTotalEnergyConsumption(h)
    while time.time() - t0 < seconds:
        cycle = time.time()
        while time.time() - cycle < duty:
            a @ b
            torch.cuda.synchronize()
        rest = 1.0 - (time.time() - cycle)
        if rest > 0:
            time.sleep(rest)
    t1, e1 = time.time(), pynvml.nvmlDeviceGetTotalEnergyConsumption(h)
    print(json.dumps({"t0": t0, "t1": t1, "joules": (e1 - e0) / 1000}))


def main() -> None:
    if len(sys.argv) == 4 and sys.argv[1] == "--duty-worker":
        duty_worker(float(sys.argv[2]), float(sys.argv[3]))
        return
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "../runs/g0")
    meter = NvmlMeter()
    rows: list[dict] = []

    print("1. duty-cycle ladder", flush=True)
    unload(MODEL)
    time.sleep(5)
    for duty in (0.0, 0.25, 0.5, 0.75, 1.0):
        r = json.loads(subprocess.run([sys.executable, __file__, "--duty-worker", str(duty), "15"],
                                      capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1])
        w = r["joules"] / (r["t1"] - r["t0"])
        rows.append({"check": "duty", "level": duty, "mean_w": w, "joules": r["joules"], "seconds": r["t1"] - r["t0"]})
        print(f"  duty {duty:4.2f}  {w:6.1f} W", flush=True)
        time.sleep(8)

    print("2. cold start", flush=True)
    generate(MODEL, "Say OK.")
    for gap in (0, 5, 10, 20, 40):
        generate(MODEL, "Say OK.")  # warm
        time.sleep(gap)
        r = generate(MODEL, PROMPT)
        pf = (r.get("prompt_eval_duration") or 0) / 1e9
        rows.append({"check": "cold_start", "level": gap, "prefill_s": pf,
                     "decode_s": (r.get("eval_duration") or 0) / 1e9})
        print(f"  gap {gap:3d} s  prefill {pf:7.3f} s", flush=True)

    print("3. repeat count", flush=True)
    generate(MODEL, "Say OK.")
    for reps in (1, 3, 5, 10):
        per_req = []
        for trial in range(8):
            with meter.window() as w:
                for _ in range(reps):
                    r = generate(MODEL, PROMPT)
            per_req.append(w.joules / reps)
        a = np.array(per_req)
        rows.append({"check": "repeats", "level": reps, "mean_j_per_request": a.mean(),
                     "sd_j": a.std(ddof=1), "cv": a.std(ddof=1) / a.mean(),
                     "eval_count": r.get("eval_count")})
        print(f"  reps {reps:2d}  {a.mean():6.1f} J/request  CV {a.std(ddof=1) / a.mean():.3f}", flush=True)

    df = pd.DataFrame(rows)
    df.to_csv(out / "supplement.csv", index=False)
    duty = df[df.check == "duty"].sort_values("level")
    verdict = {
        "duty_w": dict(zip(duty.level.astype(str), duty.mean_w.round(1))),
        "duty_monotone": bool(np.all(np.diff(duty.mean_w.to_numpy()) > 0)),
        "cold_start_prefill_s": dict(zip(df[df.check == "cold_start"].level.astype(str),
                                         df[df.check == "cold_start"].prefill_s.round(3))),
        "repeat_cv": dict(zip(df[df.check == "repeats"].level.astype(str),
                              df[df.check == "repeats"].cv.round(3))),
    }
    (out / "supplement_verdict.json").write_text(json.dumps(verdict, indent=2))
    print(json.dumps(verdict, indent=2), flush=True)


if __name__ == "__main__":
    main()
