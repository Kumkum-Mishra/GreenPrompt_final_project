"""Parse `powermetrics --samplers cpu_power` text logs and integrate energy.

The Intel energy model reports CPU package power (CPU cores + GPU + system agent)
for every sample. It counts every process on the machine, including the Ollama
server. DRAM, display and other board power are not included.

Timing: each sample header carries a wall-clock time with one-second resolution
and the sample's elapsed milliseconds. Sample end times are reconstructed as
alpha + beta * cumulative_elapsed, fitted by least squares against the header
times. That removes the one-second quantisation. A residual constant offset is
then estimated from CPU sync pulses that the harness fires at known times
(see `calibrate_offset`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

HEADER_RE = re.compile(r"\*\*\* Sampled system activity \((.+?)\) \(([\d.]+)ms elapsed\) \*\*\*")
POWER_RE = re.compile(r"package power[^:]*:\s*([\d.]+)\s*W", re.IGNORECASE)


def parse_log(path: str | Path) -> pd.DataFrame:
    """Return one row per sample: t_start, t_end (epoch s), elapsed_s, watts."""
    headers: list[tuple[float, float]] = []
    watts: list[float | None] = []
    with open(path, "r", errors="replace") as fh:
        for line in fh:
            m = HEADER_RE.search(line)
            if m:
                ts = datetime.strptime(m.group(1).strip(), "%a %b %d %H:%M:%S %Y %z").timestamp()
                headers.append((ts, float(m.group(2)) / 1000.0))
                watts.append(None)
                continue
            p = POWER_RE.search(line)
            if p and watts and watts[-1] is None:
                watts[-1] = float(p.group(1))
    df = pd.DataFrame(headers, columns=["header_epoch", "elapsed_s"])
    df["watts"] = watts
    df = df.dropna(subset=["watts"]).reset_index(drop=True)
    if len(df) < 3:
        raise ValueError(f"{path}: fewer than 3 power samples parsed")
    cum = df["elapsed_s"].cumsum().to_numpy()
    # Header times are truncated to the second, so add 0.5 s before fitting.
    hdr = df["header_epoch"].to_numpy() + 0.5
    if hdr[-1] - hdr[0] >= 10:
        beta, alpha = np.polyfit(cum, hdr, 1)
    else:  # too short to fit a slope; assume the clocks run at the same rate
        beta, alpha = 1.0, float(np.mean(hdr - cum))
    df["t_end"] = alpha + beta * cum
    df["t_start"] = df["t_end"] - df["elapsed_s"] * beta
    df.attrs["clock_fit"] = {"alpha": float(alpha), "beta": float(beta)}
    return df


@dataclass
class Window:
    joules: float
    seconds: float
    coverage: float  # share of the window covered by samples

    @property
    def mean_watts(self) -> float:
        return self.joules / self.seconds if self.seconds > 0 else float("nan")


def energy_between(df: pd.DataFrame, t0: float, t1: float, offset: float = 0.0) -> Window:
    """Integrate package power over [t0, t1], weighting samples by overlap."""
    s = df["t_start"].to_numpy() + offset
    e = df["t_end"].to_numpy() + offset
    overlap = np.clip(np.minimum(e, t1) - np.maximum(s, t0), 0.0, None)
    joules = float(np.sum(overlap * df["watts"].to_numpy()))
    covered = float(np.sum(overlap))
    return Window(joules=joules, seconds=t1 - t0, coverage=covered / (t1 - t0) if t1 > t0 else 0.0)


def calibrate_offset(df: pd.DataFrame, pulses: list[tuple[float, float]], search_s: float = 3.0, step: float = 0.05) -> float:
    """Shift the power timeline so that known CPU pulses line up with peak power.

    Each pulse is a (start, end) epoch window in which the harness kept several
    cores busy. The chosen offset maximises the mean power inside the pulses
    minus the mean power in equally long windows just before and after them.
    """
    best, best_score = 0.0, -np.inf
    for off in np.arange(-search_s, search_s + step / 2, step):
        score = 0.0
        for a, b in pulses:
            d = b - a
            inside = energy_between(df, a, b, off).mean_watts
            before = energy_between(df, a - d, a, off).mean_watts
            after = energy_between(df, b, b + d, off).mean_watts
            score += inside - 0.5 * (before + after)
        if score > best_score:
            best, best_score = float(off), score
    return best
