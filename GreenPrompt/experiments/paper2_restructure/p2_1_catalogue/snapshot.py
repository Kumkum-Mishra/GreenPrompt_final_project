"""P2-1: dated, hashed snapshot of the public OpenRouter catalogue (models + per-provider endpoint statistics).

Public API, no key, no personal data sent. Saves raw JSON (gzip) + SHA-256 + UTC timestamp, then a tidy per-model table.
Usage (from repo root): .venv/bin/python experiments/paper2_restructure/p2_1_catalogue/snapshot.py
Re-running creates a NEW dated snapshot; earlier snapshots are never overwritten.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import statistics as st
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
UA = {"User-Agent": "research-catalogue-snapshot/1.0"}
BASE = "https://openrouter.ai/api/v1"


def get(url: str, tries: int = 4) -> dict:
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            if k == tries - 1:
                return {"error": str(e)}
            time.sleep(2 * (k + 1))
    return {}


def per_million(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if v < 0 else round(v * 1e6, 6)


def main() -> None:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%MZ")
    out = HERE / "snapshots" / stamp
    out.mkdir(parents=True, exist_ok=False)

    models = get(f"{BASE}/models")
    data = models["data"]
    endpoints = {}
    for i, m in enumerate(data):
        slug = m.get("links", {}).get("details") or f"/api/v1/models/{m['id']}/endpoints"
        endpoints[m["id"]] = get("https://openrouter.ai" + slug)
        time.sleep(0.35)
        if i % 50 == 0:
            print(f"{i}/{len(data)}", flush=True)

    raw = {"retrieved_utc": stamp, "source": f"{BASE}/models and /endpoints", "models": models,
           "endpoints": endpoints}
    blob = json.dumps(raw, sort_keys=True).encode()
    (out / "raw.json.gz").write_bytes(gzip.compress(blob, mtime=0))
    sha = hashlib.sha256(blob).hexdigest()

    rows = []
    for m in data:
        eps = (endpoints.get(m["id"]) or {}).get("data", {}).get("endpoints", []) or []
        thr = [e["throughput_last_30m"] for e in eps if e.get("throughput_last_30m") is not None]
        lat = [e["latency_last_30m"] for e in eps if e.get("latency_last_30m") is not None]
        pin = [per_million(e["pricing"].get("prompt")) for e in eps if e.get("pricing")]
        pout = [per_million(e["pricing"].get("completion")) for e in eps if e.get("pricing")]
        pin = [p for p in pin if p is not None]
        pout = [p for p in pout if p is not None]

        def med(v):
            return round(st.median(v), 6) if v else None

        def stat(v):  # throughput/latency may be numbers or dicts of percentiles depending on API version
            vals = [x.get("p50") if isinstance(x, dict) else x for x in v]
            vals = [float(x) for x in vals if x is not None]
            return round(st.median(vals), 4) if vals else None

        arch = m.get("architecture", {})
        rows.append({
            "id": m["id"], "name": m.get("name"), "open_weight": m.get("is_open_weight"),
            "hf_id": m.get("hugging_face_id"), "created_unix": m.get("created"),
            "modality": arch.get("modality"), "context_length": m.get("context_length"),
            "price_in_per_M": per_million(m.get("pricing", {}).get("prompt")),
            "price_out_per_M": per_million(m.get("pricing", {}).get("completion")),
            "n_endpoints": len(eps), "median_ep_price_in_per_M": med(pin), "median_ep_price_out_per_M": med(pout),
            "min_ep_price_out_per_M": min(pout) if pout else None,
            "n_ep_with_throughput": len(thr), "median_throughput_tps": stat(thr),
            "n_ep_with_latency": len(lat), "median_latency": stat(lat),
            "quantizations": ";".join(sorted({str(e.get("quantization")) for e in eps})),
            "providers": ";".join(sorted({str(e.get("provider_name")) for e in eps})),
            "endpoint_error": (endpoints.get(m["id"]) or {}).get("error"),
        })

    import csv
    with (out / "catalogue.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    meta = {"retrieved_utc": stamp, "n_models": len(rows), "raw_sha256": sha,
            "catalogue_csv_sha256": hashlib.sha256((out / "catalogue.csv").read_bytes()).hexdigest(),
            "n_open_weight": sum(bool(r["open_weight"]) for r in rows),
            "n_with_throughput": sum(r["median_throughput_tps"] is not None for r in rows),
            "n_with_latency": sum(r["median_latency"] is not None for r in rows),
            "n_endpoint_errors": sum(r["endpoint_error"] is not None for r in rows)}
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
