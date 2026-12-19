"""Version 2 API: measured-energy estimates, levers, model advice, datasets."""

from __future__ import annotations

import logging
import time

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from config import MAX_PROMPT_LENGTH
from research import registry
from research.energy import cascade_q_star, compression_break_even, request_energy, to_grams_co2e, to_wh
from research.recommender import cascade_check, recommend
from research.service import DEFAULT_GRID_G_PER_KWH, analyze, count_tokens

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v2", tags=["v2"])

TASK_PROFILES = ("maths", "knowledge", "reading", "code", "open", "image")


class AnalyzeBody(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=MAX_PROMPT_LENGTH)
    model: str | None = None
    expected_output_tokens: int | None = Field(None, ge=1, le=32768)
    task: str | None = Field(None, description="Override the detected task profile")
    grid_g_per_kwh: float = Field(DEFAULT_GRID_G_PER_KWH, gt=0, le=2000)


class EstimateBody(BaseModel):
    model: str
    input_tokens: int = Field(..., ge=0, le=200000)
    output_tokens: int = Field(..., ge=0, le=32768)
    grid_g_per_kwh: float = Field(DEFAULT_GRID_G_PER_KWH, gt=0, le=2000)


class CascadeBody(BaseModel):
    task: str
    s1: str
    s2: str
    large: str


class BreakEvenBody(BaseModel):
    model: str
    compressor: str = "llmlingua2"
    ratio_removed: float | None = Field(None, gt=0, lt=1)
    output_growth_tokens: float = Field(0.0, ge=0, le=500)


def _model_or_404(model_id: str) -> dict:
    try:
        return registry.get_model(model_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown model '{model_id}'.") from None


@router.get("/health")
def health() -> dict:
    checks = {}
    try:
        reg = registry.load_registry()
        checks["registry"] = f"ok ({len(reg['models'])} models, generated {reg['meta']['generated']})"
    except registry.RegistryError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    try:
        checks["tokenizer"] = "ok" if count_tokens("energy per correct answer") > 0 else "error"
    except Exception as exc:  # tiktoken may fail offline on first use
        checks["tokenizer"] = f"error: {exc}"
    started = time.perf_counter()
    analyze("What is 17 times 23?")
    checks["analyze_ms"] = round((time.perf_counter() - started) * 1000, 1)
    healthy = all(not str(v).startswith("error") for v in checks.values())
    return {"status": "healthy" if healthy else "degraded", "checks": checks}


@router.get("/meta")
def meta() -> dict:
    reg = registry.load_registry()
    return {"meta": reg["meta"], "tasks": reg["tasks"], "profiles": TASK_PROFILES}


@router.get("/models")
def list_models() -> list[dict]:
    return registry.models()


@router.get("/models/{model_id:path}")
def model_detail(model_id: str) -> dict:
    return _model_or_404(model_id)


@router.post("/analyze")
def analyze_prompt(body: AnalyzeBody) -> dict:
    if body.task is not None and body.task not in TASK_PROFILES:
        raise HTTPException(status_code=422, detail=f"task must be one of {', '.join(TASK_PROFILES)}")
    if body.model is not None:
        _model_or_404(body.model)
    try:
        return analyze(
            body.prompt,
            model_id=body.model,
            expected_output_tokens=body.expected_output_tokens,
            task_override=body.task,
            grid_g_per_kwh=body.grid_g_per_kwh,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/estimate")
def estimate(body: EstimateBody) -> dict:
    model = _model_or_404(body.model)
    reg = registry.load_registry()
    e = request_energy(model["coefficients"], body.input_tokens, body.output_tokens, reg["meta"]["calibrated_range"])
    return {
        "model": model["id"],
        **e.as_dict(),
        "wh": to_wh(e.total_j),
        "grams_co2e": to_grams_co2e(e.total_j, body.grid_g_per_kwh),
    }


@router.get("/recommend")
def recommend_models(
    task: str | None = Query(None, description="gsm8k, mmlu, squad, mbpp or empty for pooled"),
    min_accuracy: float | None = Query(None, ge=0, le=1),
    tolerance_pp: float = Query(5.0, ge=0, le=50),
) -> dict:
    try:
        return recommend(task or None, min_accuracy, tolerance_pp)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/cascade")
def cascade(body: CascadeBody) -> dict:
    for mid in (body.s1, body.s2, body.large):
        _model_or_404(mid)
    try:
        return cascade_check(body.task, body.s1, body.s2, body.large)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/break-even")
def break_even(body: BreakEvenBody) -> dict:
    model = _model_or_404(body.model)
    try:
        comp = registry.compressor(body.compressor)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown compressor '{body.compressor}'.") from None
    r = body.ratio_removed or comp["ratio_removed"]
    c_p, c_d = model["coefficients"]["c_p"][0], model["coefficients"]["c_d"][0]
    l_star = compression_break_even(comp["a_j"][0], comp["b_j_per_token"][0], c_p, r)
    l_star_rb = compression_break_even(comp["a_j"][0], comp["b_j_per_token"][0], c_p, r, c_d, body.output_growth_tokens)
    return {
        "model": model["id"],
        "compressor": comp["id"],
        "ratio_removed": r,
        "break_even_tokens": None if l_star == float("inf") else l_star,
        "break_even_tokens_with_rebound": None if l_star_rb == float("inf") else l_star_rb,
        "never_pays": l_star == float("inf"),
    }


@router.get("/q-star")
def q_star(e_s1: float = Query(..., gt=0), e_s2: float = Query(..., gt=0), e_large: float = Query(..., gt=0)) -> dict:
    return {"q_star": cascade_q_star(e_s1, e_s2, e_large)}


@router.get("/research")
def research() -> dict:
    reg = registry.load_registry()
    return {"paper1": reg["paper1"], "paper2": reg["paper2"], "figures": reg["figures"]}


@router.get("/datasets")
def datasets() -> list[dict]:
    return registry.load_registry()["datasets"]
