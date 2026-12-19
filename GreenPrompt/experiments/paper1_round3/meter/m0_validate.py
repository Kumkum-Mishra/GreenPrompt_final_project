"""Step 0: validate the energy meter before any new experiment.

Run this while `start_power_logger.sh` is recording in another Terminal.
It fires timed events and writes their exact times; `m0_analyze.py` then
integrates the powermetrics log over those windows.

Sequence (about 12 minutes):
  1. sync pulse A (4 busy processes, 4 s)
  2. idle: 5 windows of 60 s
  3. load ladder: 1, 2, 4, 8 busy processes, 20 s each
  4. model check: llama3.2 and mistral, 1 warm-up + 10 timed requests each,
     with CodeCarbon process mode and machine mode running over the same block
  5. sync pulse B

Keep the laptop on mains power, close other apps, and do not touch it.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import platform
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

OLLAMA = "http://127.0.0.1:11434"
MODELS = ["llama3.2:latest", "mistral:latest"]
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


def _spin(stop_at: float) -> None:
    x = 0
    while time.time() < stop_at:
        x += 1


def busy(n_procs: int, seconds: float) -> tuple[float, float]:
    t0 = time.time()
    procs = [mp.Process(target=_spin, args=(t0 + seconds,)) for _ in range(n_procs)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
    return t0, time.time()


def ollama(path: str, payload: dict | None = None, timeout: float = 600) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(OLLAMA + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def generate(model: str, prompt: str) -> dict:
    return ollama("/api/generate", {"model": model, "prompt": prompt, "stream": False,
                                    "options": OPTIONS, "keep_alive": "30m"})


def make_trackers():
    """CodeCarbon trackers configured like the historical runs.

    The sudo powermetrics probe is disabled: from a non-interactive shell it
    stalls at the password prompt, and the historical runs fell back to
    CodeCarbon's CPU-load estimate. The offline tracker avoids network lookups.
    """
    try:
        # py-cpuinfo starts a child process that hangs on this Mac; give
        # CodeCarbon the CPU name from sysctl instead.
        import cpuinfo
        brand = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"],
                               capture_output=True, text=True).stdout.strip()
        cpuinfo.get_cpu_info = lambda: {"brand_raw": brand, "count": os.cpu_count()}
        import codecarbon.core.powermetrics as cpm
        cpm.is_powermetrics_available = lambda: False
        import codecarbon.core.resource_tracker as rt
        rt.powermetrics.is_powermetrics_available = lambda: False
        from codecarbon import OfflineEmissionsTracker
        kw = dict(country_iso_code="USA", save_to_file=False, log_level="error",
                  measure_power_secs=1, allow_multiple_runs=True)
        return {"process": OfflineEmissionsTracker(tracking_mode="process", **kw),
                "machine": OfflineEmissionsTracker(tracking_mode="machine", **kw)}
    except Exception as exc:  # CodeCarbon is only needed for the boundary demo
        print(f"CodeCarbon unavailable, boundary demo skipped: {exc}", flush=True)
        return {}


def log_event(events: list, name: str, t0: float, t1: float, **extra) -> None:
    events.append({"event": name, "t0": t0, "t1": t1, "duration_s": t1 - t0, **extra})
    print(f"  {name:<28} {t1 - t0:7.1f} s", flush=True)


def check_logger(path: Path) -> None:
    if not path.exists():
        sys.exit(f"Power log not found at {path}. Start start_power_logger.sh first.")
    size0 = path.stat().st_size
    time.sleep(6)
    if path.stat().st_size <= size0:
        sys.exit(f"Power log at {path} is not growing. Is the logger running?")


def metadata() -> dict:
    def sh(cmd: list[str]) -> str:
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip()
        except Exception as exc:
            return f"error: {exc}"
    meta = {
        "host": platform.node(), "platform": platform.platform(),
        "cpu": sh(["sysctl", "-n", "machdep.cpu.brand_string"]),
        "macos": sh(["sw_vers", "-productVersion"]),
        "power_source": sh(["pmset", "-g", "batt"]),
        "ollama_version": ollama("/api/version").get("version"),
        "top_cpu_processes": sh(["ps", "-Ao", "pcpu,comm", "-r"]).splitlines()[:8],
        "options": OPTIONS,
    }
    tags = {m["name"]: m.get("digest") for m in ollama("/api/tags").get("models", [])}
    meta["model_digests"] = {m: tags.get(m) for m in MODELS}
    return meta


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "runs" / "m0"))
    ap.add_argument("--idle-windows", type=int, default=5)
    ap.add_argument("--idle-seconds", type=float, default=60)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    check_logger(out / "powermetrics.txt")
    meta = metadata()
    missing = [m for m, d in meta["model_digests"].items() if d is None]
    if missing:
        sys.exit(f"Ollama models missing: {missing}")
    (out / "meta.json").write_text(json.dumps(meta, indent=2))

    events: list[dict] = []
    requests_rows: list[dict] = []
    cc_rows: list[dict] = []

    print("1. sync pulse A", flush=True)
    log_event(events, "sync_A", *busy(4, 4))
    time.sleep(10)

    print("2. idle windows", flush=True)
    for i in range(args.idle_windows):
        t0 = time.time(); time.sleep(args.idle_seconds)
        log_event(events, f"idle_{i + 1}", t0, time.time())
        time.sleep(5)

    print("3. load ladder", flush=True)
    for n in (1, 2, 4, 8):
        log_event(events, f"load_{n}", *busy(n, 20), n_procs=n)
        time.sleep(15)

    print("4. model check", flush=True)
    for model in MODELS:
        t0 = time.time(); generate(model, "Say OK.")
        log_event(events, f"warmup_{model}", t0, time.time())
        time.sleep(10)
        trackers = make_trackers()
        for tr in trackers.values():
            tr.start()
        b0 = time.time()
        for i, prompt in enumerate(PROMPTS):
            t0 = time.time(); r = generate(model, prompt); t1 = time.time()
            requests_rows.append({
                "model": model, "i": i, "t0": t0, "t1": t1, "wall_s": t1 - t0,
                "prompt_eval_count": r.get("prompt_eval_count"), "eval_count": r.get("eval_count"),
                "prefill_s": (r.get("prompt_eval_duration") or 0) / 1e9,
                "decode_s": (r.get("eval_duration") or 0) / 1e9,
                "load_s": (r.get("load_duration") or 0) / 1e9,
            })
        b1 = time.time()
        for mode, tr in trackers.items():
            tr.stop()
            d = tr.final_emissions_data
            cc_rows.append({"model": model, "mode": mode, "t0": b0, "t1": b1,
                            "energy_kwh": d.energy_consumed, "cpu_kwh": d.cpu_energy,
                            "ram_kwh": d.ram_energy, "cpu_power_w": d.cpu_power,
                            "ram_power_w": d.ram_power})
        log_event(events, f"block_{model}", b0, b1)
        time.sleep(10)

    print("5. sync pulse B", flush=True)
    log_event(events, "sync_B", *busy(4, 4))
    time.sleep(5)

    pd.DataFrame(events).to_csv(out / "events.csv", index=False)
    pd.DataFrame(requests_rows).to_csv(out / "requests.csv", index=False)
    pd.DataFrame(cc_rows).to_csv(out / "codecarbon.csv", index=False)
    print(f"\nDone. Stop the logger with Ctrl-C, then run m0_analyze.py. Files in {out}", flush=True)


if __name__ == "__main__":
    main()
