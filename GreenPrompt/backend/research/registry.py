"""Load the research registry (built by build_registry.py) once per process."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

REGISTRY_PATH = Path(__file__).parent / "data" / "registry.json"


class RegistryError(Exception):
    """Raised when the registry file is missing or malformed."""


@lru_cache(maxsize=1)
def load_registry() -> dict[str, Any]:
    try:
        data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise RegistryError(
            f"Research registry not found at {REGISTRY_PATH}. "
            "Run: .venv/bin/python backend/research/build_registry.py"
        ) from exc
    for key in ("meta", "tasks", "models", "paper1", "paper2", "datasets"):
        if key not in data:
            raise RegistryError(f"Registry is missing '{key}'.")
    return data


def models() -> list[dict[str, Any]]:
    return load_registry()["models"]


def model_ids() -> list[str]:
    return [m["id"] for m in models()]


def get_model(model_id: str) -> dict[str, Any]:
    for m in models():
        if m["id"] == model_id or m["label"] == model_id:
            return m
    raise KeyError(model_id)


def tasks() -> dict[str, Any]:
    return load_registry()["tasks"]


def compressor(compressor_id: str) -> dict[str, Any]:
    for c in load_registry()["paper1"]["compressors"]:
        if c["id"] == compressor_id:
            return c
    raise KeyError(compressor_id)


def num(value: Any) -> float:
    """Registry floats may be the strings 'inf' / '-inf'."""
    if value == "inf":
        return float("inf")
    if value == "-inf":
        return float("-inf")
    return float(value)
