"""GPU energy measurement with NVIDIA's NVML hardware counter.

`nvmlDeviceGetTotalEnergyConsumption` returns the board's cumulative energy in
millijoules since the driver loaded. The energy of any window is the counter
difference between its end and its start, so no time alignment is needed.
The boundary is the GPU board only (GPU, its memory and power delivery); the
host CPU, system RAM and the rest of the server are not included.

A background sampler also records instantaneous power and the counter every
50 ms. It is used to check the counter against integrated power and to report
how often the counter updates.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

import pynvml


class NvmlMeter:
    def __init__(self, index: int = 0, sample_s: float = 0.05) -> None:
        pynvml.nvmlInit()
        self.handle = pynvml.nvmlDeviceGetHandleByIndex(index)
        self.sample_s = sample_s
        self.samples: list[tuple[float, float, float]] = []  # (t, watts, counter_j)
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def energy_j(self) -> float:
        return pynvml.nvmlDeviceGetTotalEnergyConsumption(self.handle) / 1000.0

    def power_w(self) -> float:
        return pynvml.nvmlDeviceGetPowerUsage(self.handle) / 1000.0

    def read(self) -> tuple[float, float]:
        return time.time(), self.energy_j()

    def start_sampler(self) -> None:
        def loop() -> None:
            while not self._stop.is_set():
                self.samples.append((time.time(), self.power_w(), self.energy_j()))
                time.sleep(self.sample_s)
        self._stop.clear()
        self._thread = threading.Thread(target=loop, daemon=True)
        self._thread.start()

    def stop_sampler(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join()

    def window(self) -> "Window":
        return Window(self)

    def gpu_info(self) -> dict:
        h = self.handle
        def safe(fn, *a):
            try:
                v = fn(h, *a)
                return v.decode() if isinstance(v, bytes) else v
            except pynvml.NVMLError as exc:
                return f"n/a ({exc})"
        return {
            "name": safe(pynvml.nvmlDeviceGetName),
            "driver": pynvml.nvmlSystemGetDriverVersion(),
            "vbios": safe(pynvml.nvmlDeviceGetVbiosVersion),
            "power_limit_w": safe(pynvml.nvmlDeviceGetPowerManagementLimit) / 1000
            if isinstance(safe(pynvml.nvmlDeviceGetPowerManagementLimit), int) else None,
            "memory_total_gb": safe(pynvml.nvmlDeviceGetMemoryInfo).total / 1e9,
            "max_sm_clock_mhz": safe(pynvml.nvmlDeviceGetMaxClockInfo, pynvml.NVML_CLOCK_SM),
            "persistence_mode": safe(pynvml.nvmlDeviceGetPersistenceMode),
        }


@dataclass
class Window:
    meter: NvmlMeter
    t0: float = 0.0
    t1: float = 0.0
    e0: float = 0.0
    e1: float = 0.0
    extra: dict = field(default_factory=dict)

    def __enter__(self) -> "Window":
        self.t0, self.e0 = self.meter.read()
        return self

    def __exit__(self, *exc) -> None:
        self.t1, self.e1 = self.meter.read()

    @property
    def seconds(self) -> float:
        return self.t1 - self.t0

    @property
    def joules(self) -> float:
        return self.e1 - self.e0

    @property
    def mean_w(self) -> float:
        return self.joules / self.seconds if self.seconds > 0 else float("nan")
