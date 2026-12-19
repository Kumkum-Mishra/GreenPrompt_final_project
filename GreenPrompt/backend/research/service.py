"""Prompt analysis: energy estimate, ranked energy levers, safe trim, model advice."""

from __future__ import annotations

import math
import statistics
from functools import lru_cache

import tiktoken

from research import registry
from research.compression import trim
from research.energy import (
    compression_break_even,
    compression_net_saving,
    output_control_saving,
    request_energy,
    to_grams_co2e,
    to_wh,
)
from research.recommender import recommend
from research.task_profile import detect_task

DEFAULT_GRID_G_PER_KWH = 480.0  # global average electricity, Ember Global Electricity Review 2024
TOKENIZER_NOTE = (
    "Token counts use the cl100k tokenizer; each model's own tokenizer differs by roughly 10-20%."
)


@lru_cache(maxsize=1)
def _enc() -> tiktoken.Encoding:
    return tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    return len(_enc().encode(text))


def default_model_id() -> str:
    pooled = recommend(None)
    return pooled["recommended"]["id"]


def expected_output(model: dict, profile, override: int | None) -> tuple[float, str]:
    if override is not None:
        return float(override), "set by you"
    if profile.requested_output_tokens:
        return float(profile.requested_output_tokens), "length requested in the prompt"
    if profile.benchmark and profile.benchmark in model["tasks"]:
        t = model["tasks"][profile.benchmark]
        bench = registry.tasks()[profile.benchmark]["benchmark"]
        return float(t["output_tokens_mean"]), f"measured: mean answer of {model['label']} on {bench} (200 items)"
    t = model["tasks"]["pooled"]
    return float(t["output_tokens_mean"]), (
        f"pooled mean answer of {model['label']} over 4 benchmarks (this task type was not measured)"
    )


def _range(values: list[float]) -> list[float]:
    return [min(values), max(values)]


def _e4(condition: str, workload: str, field: str) -> list[float]:
    cells = registry.load_registry()["paper1"]["e4_cells"]
    return [c[field] for c in cells if c["condition"] == condition and c["workload"] == workload and c[field] is not None]


def _levers(model: dict, profile, t_in: int, t_out: float, trim_result, trimmed_tokens: int) -> list[dict]:
    reg = registry.load_registry()
    coef = model["coefficients"]
    c_p, c_d = coef["c_p"][0], coef["c_d"][0]
    oc = reg["paper1"]["output_control"]
    instructions = reg["meta"]["output_control_instructions"]
    levers: list[dict] = []

    # 1. Output control: the main lever (Paper 1).
    if profile.profile in ("reading", "maths"):
        key = "A" if profile.profile == "reading" else "B_zero_shot"
        m = oc[key]
        frac = -statistics.mean(m["output_token_change_pct"]) / 100.0
        new_out = t_out * (1 - frac)
        saving = output_control_saving(coef, t_in, t_out, new_out)
        acc = m["accuracy_change_pp"]
        levers.append(
            {
                "id": "output_control",
                "title": "Ask for a shorter answer",
                "status": "recommended",
                "saving_j": saving,
                "new_output_tokens": new_out,
                "action": instructions["reading" if profile.profile == "reading" else "maths"],
                "detail": (
                    f"Answers become about {frac:.0%} shorter. Paper 1 measured {m['energy_saving_pct'][0]:.0f}-"
                    f"{m['energy_saving_pct'][1]:.0f}% energy saving on {m['workload']} with an accuracy change of "
                    f"{acc[0]:+.0f} to {acc[1]:+.0f} pp."
                ),
                "accuracy_risk": "low to medium",
                "evidence": "Paper 1, experiment E4, intervention I4",
            }
        )
    elif profile.profile != "image":
        cap = max(int(t_out * 0.5), 16)
        saving = output_control_saving(coef, t_in, t_out, cap)
        risk = "high: code can be cut off" if profile.profile == "code" else "not measured for this task"
        action = {
            "knowledge": "Answer with the final answer only, without explanation.",
            "code": "Return only the code, without explanation.",
            "open": f"Keep the answer under {int(cap / 1.35)} words.",
        }[profile.profile]
        levers.append(
            {
                "id": "output_control",
                "title": "Ask for a shorter answer",
                "status": "recommended" if profile.profile != "code" else "consider",
                "saving_j": saving,
                "new_output_tokens": float(cap),
                "action": action,
                "detail": (
                    f"Halving the answer to about {cap} tokens saves {saving:.0f} J on {model['label']} "
                    f"(c_d = {c_d:.2f} J per output token). Output tokens cost {c_d / c_p:.0f}x input tokens."
                ),
                "accuracy_risk": risk,
                "evidence": "Energy model of Paper 2; the accuracy effect was measured only for reading and maths (Paper 1)",
            }
        )

    # 2. Prompt compression with LLMLingua-2 (Paper 1 break-even).
    comp = registry.compressor("llmlingua2")
    a, b, r = comp["a_j"][0], comp["b_j_per_token"][0], comp["ratio_removed"]
    d_out_obs = [v for v in _e4("I3", "A", "dT_out") if v > 0]
    d_out = statistics.median(d_out_obs) if d_out_obs else 0.0
    l_star = compression_break_even(a, b, c_p, r)
    l_star_rb = compression_break_even(a, b, c_p, r, c_d, d_out)
    net = compression_net_saving(t_in, a, b, c_p, r, c_d, d_out)
    acc_a = _range([v * 100 for v in _e4("I3", "A", "d_acc")])
    pays = math.isfinite(l_star_rb) and t_in > l_star_rb
    levers.append(
        {
            "id": "compression",
            "title": "Compress the prompt (LLMLingua-2)",
            "status": "consider" if pays else "not_worth",
            "saving_j": net,
            "action": "Compress long context or examples only." if pays else "Skip: your prompt is below the break-even length.",
            "detail": (
                f"Pays only above about {l_star_rb:,.0f} compressible tokens on {model['label']} "
                f"({l_star:,.0f} before counting longer answers); your prompt has {t_in:,}. "
                f"Paper 1 measured accuracy changes of {acc_a[0]:+.0f} to {acc_a[1]:+.0f} pp on SQuAD."
            ) if math.isfinite(l_star_rb) else "Never pays on this model: the compressor costs more per token than it saves.",
            "accuracy_risk": "high",
            "evidence": "Paper 1, experiments E1 (cost fit) and E4 (break-even, rebound)",
            "break_even_tokens": l_star_rb,
            "break_even_tokens_no_rebound": l_star,
        }
    )

    # 3. Neural rewriting (the old platform optimizer).
    ft = registry.compressor("ft_v2")
    levers.append(
        {
            "id": "neural_rewrite",
            "title": "Rewrite the prompt with a neural model",
            "status": "avoid",
            # The cost fit has a negative intercept, so a formula value for short
            # prompts would be an extrapolation artefact; the slope decides: never pays.
            "saving_j": None,
            "action": "Avoid.",
            "detail": (
                f"The fine-tuned FLAN-T5 rewriter costs {ft['b_j_per_token'][0]:.2f} J per token to run but removes only "
                f"{ft['ratio_removed']:.0%} of tokens, so it never pays (break-even length is infinite). "
                "The earlier prototype also changed answers: accuracy fell by up to 74 pp."
            ),
            "accuracy_risk": "high",
            "evidence": "Paper 1, experiments E1, E3 and E4 (I2, I5)",
        }
    )

    # 4. Safe filler trimming.
    removed = max(t_in - trimmed_tokens, 0)
    trim_saving = c_p * removed + coef["c_x"][0] * removed * t_out
    levers.append(
        {
            "id": "trim",
            "title": "Remove filler words",
            "status": "safe" if removed else "not_worth",
            "saving_j": trim_saving,
            "action": "Use the trimmed prompt below." if removed else "Nothing safe to remove.",
            "detail": (
                f"Removes {removed} token{'s' if removed != 1 else ''} ({', '.join(trim_result.removed)}); "
                f"saves about {trim_saving:.2f} J. Numbers, code, quotes, names and negations are unchanged."
                if removed
                else "No filler found that can be removed without changing the meaning."
            ),
            "accuracy_risk": "none",
            "evidence": "Paper 1, intervention I1: filler removal saved little and never hurt accuracy",
        }
    )

    for lever in levers:
        lever["saving_pct"] = None
    return levers


def analyze(
    prompt: str,
    model_id: str | None = None,
    expected_output_tokens: int | None = None,
    task_override: str | None = None,
    grid_g_per_kwh: float = DEFAULT_GRID_G_PER_KWH,
) -> dict:
    prompt = prompt.strip()
    if not prompt:
        raise ValueError("Prompt is empty.")
    reg = registry.load_registry()
    profile = detect_task(prompt)
    if task_override:
        from research.task_profile import BENCHMARK_FOR, PROFILE_LABELS

        if task_override not in PROFILE_LABELS:
            raise ValueError(f"Unknown task profile '{task_override}'.")
        profile.profile = task_override
        profile.label = PROFILE_LABELS[task_override]
        profile.benchmark = BENCHMARK_FOR.get(task_override)
        profile.confidence = "set by you"

    t_in = count_tokens(prompt)
    trim_result = trim(prompt)
    trimmed_tokens = count_tokens(trim_result.trimmed)
    advice = recommend(profile.benchmark)

    result: dict = {
        "prompt_tokens": t_in,
        "task": profile.as_dict(),
        "trim": {**trim_result.as_dict(), "tokens": trimmed_tokens},
        "recommendation": {
            "recommended": advice["recommended"],
            "reason": advice["reason"],
            "rule": advice["rule"],
            "task": advice["task"],
        },
        "notes": [TOKENIZER_NOTE, f"Estimates are for {reg['meta']['hardware']}; GPU board energy only (no host, cooling or network)."],
    }

    if profile.profile == "image":
        result.update(
            {
                "model": None,
                "estimate": None,
                "levers": [],
                "message": "Image generation and vision were not measured in either study, so no energy estimate is given.",
            }
        )
        return result

    model = registry.get_model(model_id) if model_id else registry.get_model(advice["recommended"]["id"])
    t_out, t_out_source = expected_output(model, profile, expected_output_tokens)
    e = request_energy(model["coefficients"], t_in, t_out, reg["meta"]["calibrated_range"])
    acc = model["tasks"][profile.benchmark]["accuracy"] if profile.benchmark else None
    levers = _levers(model, profile, t_in, t_out, trim_result, trimmed_tokens)
    for lever in levers:
        sj = lever["saving_j"]
        lever["saving_pct"] = sj / e.total_j * 100 if (sj is not None and e.total_j > 0) else None
    order = {"recommended": 0, "safe": 1, "consider": 2, "not_worth": 3, "avoid": 4}
    levers.sort(key=lambda lv: (order[lv["status"]], -(lv["saving_j"] or 0)))
    parts = max(e.fixed_j, 0) + e.input_j + e.output_j + max(e.interaction_j, 0)

    rec = advice["recommended"]
    switch = None
    if rec["id"] != model["id"] and profile.benchmark:
        cur = model["tasks"][profile.benchmark]
        switch = {
            "to": rec["id"],
            "to_label": rec["label"],
            "energy_per_correct_change_pct": (rec["energy_per_correct_j"] / cur["energy_per_correct_j"] - 1) * 100,
            "accuracy_change_pp": (rec["accuracy"] - cur["accuracy"]) * 100,
        }

    result.update(
        {
            "model": {
                "id": model["id"],
                "label": model["label"],
                "moe": model["moe"],
                "active_params_b": model["active_params_b"],
                "coefficients": model["coefficients"],
            },
            "expected_output_tokens": t_out,
            "expected_output_source": t_out_source,
            "estimate": {
                **e.as_dict(),
                "wh": to_wh(e.total_j),
                "grams_co2e": to_grams_co2e(e.total_j, grid_g_per_kwh),
                "grid_g_per_kwh": grid_g_per_kwh,
                "accuracy": acc,
                "energy_per_correct_j": e.total_j / acc if acc else None,
                "output_share": e.output_j / parts if parts > 0 else None,
                "input_share": e.input_j / parts if parts > 0 else None,
            },
            "levers": levers,
            "switch": switch,
        }
    )
    return result
