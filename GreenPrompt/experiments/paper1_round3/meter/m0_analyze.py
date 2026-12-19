"""Step 0 analysis: does powermetrics see model inference, and how far off is CodeCarbon?

Outputs (in the run folder):
  m0_windows.csv     mean package watts for every idle, load and block window
  m0_requests.csv    per-request gross and net package energy and watts
  m0_boundary.csv    the same 10-request block under three meters
  m0_verdict.json    pass or fail, with the numbers behind it
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from powerlog import calibrate_offset, energy_between, parse_log

J_PER_KWH = 3.6e6


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(Path(__file__).resolve().parents[1] / "runs" / "m0"))
    args = ap.parse_args()
    run = Path(args.run)

    log = parse_log(run / "powermetrics.txt")
    events = pd.read_csv(run / "events.csv")
    reqs = pd.read_csv(run / "requests.csv")
    cc = pd.read_csv(run / "codecarbon.csv") if (run / "codecarbon.csv").stat().st_size > 1 else pd.DataFrame()

    pulses = [tuple(r) for r in events[events.event.str.startswith("sync")][["t0", "t1"]].to_numpy()]
    offset = calibrate_offset(log, pulses)

    def window(t0: float, t1: float):
        return energy_between(log, t0, t1, offset)

    rows = []
    for _, e in events.iterrows():
        w = window(e.t0, e.t1)
        rows.append({"event": e.event, "duration_s": e.duration_s, "mean_w": w.mean_watts,
                     "joules": w.joules, "coverage": w.coverage})
    win = pd.DataFrame(rows)
    win.to_csv(run / "m0_windows.csv", index=False)

    idle = win[win.event.str.startswith("idle_")]
    idle_w, idle_sd = float(idle.mean_w.mean()), float(idle.mean_w.std(ddof=1))

    reqs = reqs.copy()
    for col in ("gross_j", "net_j", "mean_w", "coverage"):
        reqs[col] = np.nan
    for i, r in reqs.iterrows():
        w = window(r.t0, r.t1)
        reqs.loc[i, ["gross_j", "net_j", "mean_w", "coverage"]] = [
            w.joules, w.joules - idle_w * w.seconds, w.mean_watts, w.coverage]
    reqs.to_csv(run / "m0_requests.csv", index=False)

    boundary = []
    for model, g in reqs.groupby("model"):
        blk = events[events.event == f"block_{model}"].iloc[0]
        w = window(blk.t0, blk.t1)
        base = {"model": model, "block_s": blk.duration_s}
        boundary.append({**base, "meter": "powermetrics package (gross)", "kwh": w.joules / J_PER_KWH,
                         "mean_w": w.mean_watts})
        boundary.append({**base, "meter": "powermetrics package (net of idle)",
                         "kwh": (w.joules - idle_w * w.seconds) / J_PER_KWH,
                         "mean_w": w.mean_watts - idle_w})
        for _, c in cc[cc.model == model].iterrows() if len(cc) else []:
            boundary.append({**base, "meter": f"CodeCarbon {c['mode']} mode", "kwh": c.energy_kwh,
                             "mean_w": c.energy_kwh * J_PER_KWH / (c.t1 - c.t0)})
    bnd = pd.DataFrame(boundary)
    bnd.to_csv(run / "m0_boundary.csv", index=False)

    ladder = win[win.event.str.startswith("load_")].copy()
    ladder["n"] = ladder.event.str.split("_").str[1].astype(int)
    ladder = ladder.sort_values("n")
    monotone = bool(np.all(np.diff(ladder.mean_w.to_numpy()) > 0))
    model_w = reqs.groupby("model").mean_w.mean().to_dict()
    threshold = idle_w + 5 * idle_sd
    model_above = {m: bool(w > threshold) for m, w in model_w.items()}
    coverage_ok = bool(reqs.coverage.min() > 0.95)
    verdict = {
        "pass": monotone and all(model_above.values()) and coverage_ok,
        "clock_offset_s": offset,
        "clock_fit": log.attrs["clock_fit"],
        "idle_w_mean": idle_w, "idle_w_sd": idle_sd,
        "ladder_w": dict(zip(ladder.n.astype(str), ladder.mean_w.round(2))),
        "ladder_monotone": monotone,
        "model_request_w_mean": model_w,
        "model_threshold_w": threshold,
        "model_above_threshold": model_above,
        "min_request_coverage": float(reqs.coverage.min()),
    }
    (run / "m0_verdict.json").write_text(json.dumps(verdict, indent=2))

    pd.set_option("display.width", 140)
    print(win.round(3).to_string(index=False))
    print("\nBoundary comparison (same 10-request block):")
    print(bnd.to_string(index=False))
    print("\n" + json.dumps(verdict, indent=2))


if __name__ == "__main__":
    main()
