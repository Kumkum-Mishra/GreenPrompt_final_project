"""Build the research registry used by the platform.

Reads the frozen outputs of Paper 1 (experiments/paper1_round3) and Paper 2
(experiments/paper2_restructure) and writes:

- backend/research/data/registry.json      (read by the API)
- frontend/data/research/registry.json     (read by the static pages)
- frontend/public/downloads/*.csv          (files offered on the Datasets page)
- frontend/public/figures/{paper1,paper2}/ (paper figures shown on the Research page)

Nothing here is estimated or invented: every number is copied or aggregated
from a measured output file. Run from the repo root:

    .venv/bin/python backend/research/build_registry.py
"""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import shutil
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
P1 = ROOT / "experiments" / "paper1_round3"
P2 = ROOT / "experiments" / "paper2_restructure"
P2OUT = P2 / "outputs" / "p2"
OUT_BACKEND = ROOT / "backend" / "research" / "data" / "registry.json"
OUT_FRONTEND = ROOT / "frontend" / "data" / "research" / "registry.json"
DOWNLOADS = ROOT / "frontend" / "public" / "downloads"
FIGURES = ROOT / "frontend" / "public" / "figures"

TASKS = {
    "gsm8k": {
        "label": "Maths word problems",
        "benchmark": "GSM8K",
        "profile": "maths",
        "grading": "exact numerical match",
        "output_cap": 1024,
    },
    "mmlu": {
        "label": "Knowledge, multiple choice",
        "benchmark": "MMLU",
        "profile": "knowledge",
        "grading": "exact letter",
        "output_cap": 512,
    },
    "squad": {
        "label": "Reading and extraction",
        "benchmark": "SQuAD",
        "profile": "reading",
        "grading": "token F1 >= 0.5 against any reference",
        "output_cap": 256,
    },
    "mbpp": {
        "label": "Python programming",
        "benchmark": "MBPP",
        "profile": "code",
        "grading": "all test assertions pass (isolated, 10 s timeout)",
        "output_cap": 768,
    },
}

MOE = {"qwen3:30b-a3b-instruct-2507-q4_K_M", "gemma4:26b"}


def clean(value):
    """Make a value JSON-safe: NaN -> None, inf -> 'inf', round floats."""
    if isinstance(value, float):
        if math.isnan(value):
            return None
        if math.isinf(value):
            return "inf" if value > 0 else "-inf"
        return float(f"{value:.6g}")
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if hasattr(value, "item"):
        return clean(value.item())
    return value


def records(df: pd.DataFrame) -> list[dict]:
    return [clean(r) for r in df.to_dict(orient="records")]


def label_of(model: str) -> str:
    return model.replace("-instruct-2507-q4_K_M", "")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------- #
# Paper 2
# --------------------------------------------------------------------------- #
def build_models() -> list[dict]:
    coef = pd.read_csv(P2OUT / "p2_4_coefficients.csv").set_index("model")
    attr = pd.read_csv(P2OUT / "p2_6_attributes.csv").set_index("model")
    mt = pd.read_csv(P2OUT / "p2_5_model_task.csv")
    icc = pd.read_csv(P2OUT / "p2_5_icc.csv").set_index("model")
    pool = pd.read_csv(P2 / "p2_1_catalogue" / "candidate_pool.csv").set_index("ollama_tag")

    models = []
    for model in coef.index:
        c, a, p = coef.loc[model], attr.loc[model], pool.loc[model]
        tasks = {}
        for _, r in mt[mt.model == model].iterrows():
            tasks[r.task] = {
                "n": int(r.n),
                "accuracy": r.accuracy,
                "energy_per_request_j": r.E_req,
                "energy_per_correct_j": r.E_correct,
                "output_tokens_mean": r.t_out_mean,
                "input_tokens_mean": r.t_in_mean,
                "decode_tokens_per_s": r.decode_tok_s,
                "latency_s_median": r.latency_s_median,
            }
        models.append(
            clean(
                {
                    "id": model,
                    "label": label_of(model),
                    "family": p.family,
                    "openrouter_id": p.openrouter_id,
                    "total_params_b": a.total_B,
                    "active_params_b": a.active_B,
                    "moe": model in MOE,
                    "context_tokens": int(a.context),
                    "price_in_usd_per_m": a.price_in,
                    "price_out_usd_per_m": a.price_out,
                    "catalogue_score": a.catalogue_score,
                    "measured_composite": a.measured_composite,
                    "speed_tokens_per_s": a.speed_tok_s,
                    "latency_s": a.latency_s,
                    "coefficients": {
                        "n_blocks": int(c.n_blocks),
                        "r2": c.r2,
                        "idle_w": c.idle_w,
                        "e0": [c.e0, c.e0_lo, c.e0_hi],
                        "c_p": [c.c_p, c.c_p_lo, c.c_p_hi],
                        "c_d": [c.c_d, c.c_d_lo, c.c_d_hi],
                        "c_x": [c.c_x, c.c_x_lo, c.c_x_hi],
                        "cd_over_cp": c.cd_over_cp_at_mean,
                    },
                    "repeatability_icc": icc.loc[model, "icc_2_1"],
                    "tasks": tasks,
                }
            )
        )
    return models


def build_paper2_results() -> dict:
    summary = json.loads((P2OUT / "summary.json").read_text())
    policies = pd.read_csv(P2OUT / "p2_7_policies.csv")
    cascade = pd.read_csv(P2OUT / "p2_7_cascade.csv")
    smaa = pd.read_csv(P2OUT / "p2_mcdm_smaa.csv")
    stab = pd.read_csv(P2OUT / "p2_mcdm_stability.csv")
    eqw = pd.read_csv(P2OUT / "p2_mcdm_equal_weight.csv")
    tau = pd.read_csv(P2OUT / "p2_mcdm_method_tau.csv", index_col=0)

    ranks = []
    for _, r in eqw.iterrows():
        ranks.append(
            {
                "method": r.method,
                "top1": r.top1,
                "ranks": {c[5:]: int(r[c]) for c in eqw.columns if c.startswith("rank_")},
            }
        )

    h = summary["hypotheses"]
    hypotheses = [
        {
            "id": "H1",
            "claim": "A catalogue score (price and context) ranks models like energy per correct answer",
            "statistic": f"Kendall tau = {h['H1']['tau']:.2f} (95% CI {h['H1']['ci'][0]:.2f} to {h['H1']['ci'][1]:.2f})",
            "outcome": "Weak agreement; not distinguishable from chance across the 14 models",
            "supported": True,
        },
        {
            "id": "H1b",
            "claim": "Adding locally measured speed and latency improves agreement",
            "statistic": f"Kendall tau = {h['H1b']['tau']:.2f} (95% CI {h['H1b']['ci'][0]:.2f} to {h['H1b']['ci'][1]:.2f})",
            "outcome": "Agreement rises with measured inputs",
            "supported": True,
        },
        {
            "id": "H2",
            "claim": "Output price rises with measured energy per output token",
            "statistic": f"Spearman rho = {h['H2']['rho']:.2f}, one-sided p = {h['H2']['p_one_sided']:.2f}",
            "outcome": "Price is unrelated to energy",
            "supported": False,
        },
        {
            "id": "H3",
            "claim": "Per-token energy and energy per answer rank models differently",
            "statistic": f"Kendall tau = {h['H3']['tau']:.2f} (95% CI {h['H3']['ci'][0]:.2f} to {h['H3']['ci'][1]:.2f})",
            "outcome": "A per-token label is not a per-answer label: answer length differs",
            "supported": True,
        },
        {
            "id": "H4",
            "claim": "Energy per output token follows active, not total, parameters",
            "statistic": f"Spearman rho (active params vs c_d) = {h['H4']['rho_active_cd']:.2f}",
            "outcome": "Mixture-of-experts models cost like their active size; smaller models often cost more per answer",
            "supported": True,
        },
        {
            "id": "H5",
            "claim": "A cascade saves energy only when its escalation rate q is below q*",
            "statistic": f"Sign predicted correctly in {h['H5']['tasks_sign_correct']} of 4 tasks",
            "outcome": "The closed-form break-even rule predicted every cascade outcome",
            "supported": True,
        },
        {
            "id": "H6",
            "claim": "Task-aware smallest-adequate selection saves energy within an accuracy guard (CI lower bound above -5 pp)",
            "statistic": f"Saving {h['H6']['task_policy_saving'] * 100:.0f}% (95% CI {h['H6']['task_policy_ci'][0] * 100:.0f} to {h['H6']['task_policy_ci'][1] * 100:.0f}%), accuracy -3 pp",
            "outcome": "Saved 12% but the accuracy CI reached -5.25 pp, just outside the guard",
            "supported": False,
        },
    ]

    return clean(
        {
            "summary": {
                "items": summary["items_complete"],
                "models": len(summary["models"]),
                "split": summary["split"],
                "policy_choices": summary["policy_choices"],
                "mcdm_top1": summary["mcdm_top1"],
            },
            "hypotheses": hypotheses,
            "policies": records(policies),
            "cascade": records(cascade),
            "mcdm": {
                "equal_weight_ranks": ranks,
                "method_tau": {i: {c: tau.loc[i, c] for c in tau.columns} for i in tau.index},
                "smaa": records(smaa),
                "weight_stability": records(stab),
            },
        }
    )


# --------------------------------------------------------------------------- #
# Paper 1
# --------------------------------------------------------------------------- #
def build_paper1_results() -> dict:
    g = P1 / "runs_gpu"
    e1c = pd.read_csv(g / "e1" / "e1_coefficients.csv")
    e1f = pd.read_csv(g / "e1" / "e1_compressor_fit.csv")
    e4c = pd.read_csv(g / "e4" / "e4_cells.csv")
    e4b = pd.read_csv(g / "e4" / "e4_breakeven.csv")
    e4h6 = pd.read_csv(g / "e4" / "e4_h6.csv")
    e2m = pd.read_csv(g / "e2" / "e2_models.csv")

    reference_models = []
    for _, r in e1c.iterrows():
        reference_models.append(
            {
                "id": r.model,
                "label": "llama3.2:3b (Paper 1)" if r.model.startswith("llama") else "mistral:7b (Paper 1)",
                "n_blocks": int(r.n_blocks),
                "r2": r.r2,
                "e0": [r.e0, r.e0_lo, r.e0_hi],
                "c_p": [r.c_p, r.c_p_lo, r.c_p_hi],
                "c_d": [r.c_d, r.c_d_lo, r.c_d_hi],
                "c_x": [r.c_x, r.c_x_lo, r.c_x_hi],
                "cd_over_cp": r.cd_over_cp_at_mean_context,
            }
        )

    compressors = []
    names = {
        "llmlingua2": ("LLMLingua-2 (rate 0.5)", "Token-level compressor applied to long context or examples"),
        "ft_v2": ("FLAN-T5 rewriter (fine-tuned)", "The platform's original rewriter, retrained with a fact guard"),
    }
    for _, r in e1f.iterrows():
        label, desc = names.get(r.compressor, (r.compressor, ""))
        compressors.append(
            {
                "id": r.compressor,
                "label": label,
                "description": desc,
                "a_j": [r.a_J, r.a_lo, r.a_hi],
                "b_j_per_token": [r.b_J_per_token, r.b_lo, r.b_hi],
                "ratio_removed": r.r_pooled,
                "accept_rate": r.accept_rate,
                "seconds_per_call": r.mean_seconds_per_call,
                "l_star_llama3": r.L_star_llama3,
                "l_star_mistral": r.L_star_mistral,
            }
        )

    keep = [
        "model", "workload", "level", "condition", "n", "changed_share", "E0_mean", "E_mean", "C_mean",
        "S_mean", "S_lo", "S_hi", "S_pct_of_E0", "T_in", "dT_in", "T_out", "dT_out", "rebound_R",
        "acc", "acc0", "d_acc", "d_acc_lo", "d_acc_hi",
    ]
    cells = e4c[keep].copy()
    cells["model"] = cells.model.map(lambda m: "llama3.2:3b" if m.startswith("llama") else "mistral:7b")

    # Output control (I4) summary per workload: what the Optimizer uses.
    i4 = cells[cells.condition == "I4"]
    oc = {}
    for wl, d in i4.groupby("workload"):
        base = d.T_out - d.dT_out
        oc[wl] = {
            "workload": "SQuAD (extractive QA)" if wl == "A" else "GSM8K (maths)",
            "energy_saving_pct": [float(d.S_pct_of_E0.min()), float(d.S_pct_of_E0.max())],
            "output_token_change_pct": [
                float((d.dT_out / base * 100).min()),
                float((d.dT_out / base * 100).max()),
            ],
            "accuracy_change_pp": [float(d.d_acc.min() * 100), float(d.d_acc.max() * 100)],
        }
    # zero-shot rows of GSM8K are the realistic case for a single user prompt
    zs = i4[(i4.workload == "B") & (i4.level == 0)]
    oc["B_zero_shot"] = {
        "workload": "GSM8K, no worked examples",
        "energy_saving_pct": [float(zs.S_pct_of_E0.min()), float(zs.S_pct_of_E0.max())],
        "output_token_change_pct": [
            float((zs.dT_out / (zs.T_out - zs.dT_out) * 100).min()),
            float((zs.dT_out / (zs.T_out - zs.dT_out) * 100).max()),
        ],
        "accuracy_change_pp": [float(zs.d_acc.min() * 100), float(zs.d_acc.max() * 100)],
    }

    # E2: GCS vs measured energy, per request (net of loaded idle)
    items = pd.read_csv(g / "e2" / "e2_items.csv")
    sys.path.insert(0, str(ROOT / "experiments" / "earlier_rounds" / "paper1_carbon_optimization" / "01_prompt_style_test" / "scripts"))
    from mappings import map_prompt_type, map_task_type  # noqa: E402

    cfg = ROOT / "backend" / "carbon" / "config"
    pw = yaml.safe_load((cfg / "prompt_weights.yaml").read_text())
    tw = yaml.safe_load((cfg / "task_weights.yaml").read_text())
    items["gcs"] = (
        items.tok_dataset
        * items.style_raw.map(lambda s: float(pw[map_prompt_type(s)]))
        * items.task.map(lambda s: float(tw[map_task_type(s)]))
        * 1e-5
    )
    bl = pd.read_csv(g / "e2" / "e2_blocks.csv")
    il = pd.read_csv(g / "e2" / "idle.csv")
    bl["idle"] = bl.model.map(lambda m: il[(il.i >= 1) & il.label.str.endswith(m)].mean_w.mean())
    bl["e_net"] = (bl.joules - bl.idle * bl.seconds) / bl.reps
    d = bl.merge(items[["item", "gcs", "task"]], on="item")
    d["model"] = d.model.map(lambda m: "llama3.2:3b" if m.startswith("llama") else "mistral:7b")
    scatter = [
        {
            "model": r.model,
            "gcs": r.gcs,
            "t_in": r.t_in_mean,
            "t_out": r.t_out_mean,
            "energy_j": r.e_net,
        }
        for r in d.itertuples()
    ]

    e2m["model"] = e2m.model.map(lambda m: "llama3.2:3b" if m.startswith("llama") else "mistral:7b")

    return clean(
        {
            "hardware": "NVIDIA A100-PCIE-40GB, 250 W limit, Ollama 0.40.22",
            "reference_models": reference_models,
            "compressors": compressors,
            "interventions": {
                "I0": "Original prompt",
                "I1": "Filler-word removal (rule-based)",
                "I2": "FLAN-T5 rewriter (fine-tuned, fact guard)",
                "I3": "LLMLingua-2 compression of context or examples",
                "I4": "Output-control instruction (shortest answer)",
                "I5": "Earlier prototype rewriter",
            },
            "e4_cells": records(cells),
            "e4_breakeven": records(e4b),
            "e4_prediction": records(e4h6.drop(columns=["coef"])),
            "output_control": oc,
            "predictors": records(e2m),
            "gcs_scatter": scatter,
        }
    )


# --------------------------------------------------------------------------- #
# Datasets
# --------------------------------------------------------------------------- #
def copy_download(src: Path, name: str) -> dict:
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    dst = DOWNLOADS / name
    shutil.copyfile(src, dst)
    return {"file": f"/downloads/{name}", "bytes": dst.stat().st_size, "sha256": sha256(dst)}


def build_datasets() -> list[dict]:
    g = P1 / "runs_gpu"
    items = pd.read_csv(P2 / "gpu" / "items" / "items.csv")
    graded = pd.read_csv(P2 / "runs_gpu" / "p2" / "graded.csv")
    snap_dir = P2 / "p2_1_catalogue" / "snapshots" / "20261218T0643Z"
    snap = pd.read_csv(snap_dir / "catalogue.csv")

    # trimmed graded file: one row per model x item grade
    graded_small = graded[["model", "item", "task", "pass", "correct", "format_ok"]]
    tmp = DOWNLOADS / "_graded.csv"
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    graded_small.to_csv(tmp, index=False)

    e4_items = pd.read_csv(g / "e4" / "e4_items.csv", usecols=[0])
    e2_items = pd.read_csv(g / "e2" / "e2_items.csv")
    e1_blocks = pd.read_csv(g / "e1" / "target_blocks.csv")

    datasets = [
        {
            "id": "p2-coefficients",
            "group": "paper2",
            "title": "Energy coefficients of 14 open models",
            "summary": "Fitted energy model per model: fixed cost, cost per input token, cost per output token and interaction, with 95% CIs.",
            "rows": 14,
            "unit": "models",
            "collected": "18-19 Dec 2026, NVIDIA A100-PCIE-40GB, Ollama 0.40.22, NVML board energy net of loaded idle",
            "used_by": ["Optimizer", "Models", "Mathematics"],
            "limits": "One GPU type, 4-bit quantisation, single-request serving.",
            "licence": "Released with Paper 2 (research use)",
            **copy_download(P2OUT / "p2_4_coefficients.csv", "paper2_energy_coefficients.csv"),
        },
        {
            "id": "p2-model-task",
            "group": "paper2",
            "title": "Accuracy and energy per model and task",
            "summary": "Accuracy, energy per request, energy per correct answer and answer length for 14 models x 4 tasks (plus pooled).",
            "rows": int(len(pd.read_csv(P2OUT / "p2_5_model_task.csv"))),
            "unit": "model-task cells",
            "collected": "200 items per task, every model, same prompts and grading",
            "used_by": ["Optimizer", "Models"],
            "limits": "Strict answer-format grading penalises verbose models.",
            "licence": "Released with Paper 2 (research use)",
            **copy_download(P2OUT / "p2_5_model_task.csv", "paper2_model_task_results.csv"),
        },
        {
            "id": "p2-items",
            "group": "paper2",
            "title": "Benchmark items (800)",
            "summary": "200 frozen items each from GSM8K, MMLU, SQuAD and MBPP, with the exact prompt sent to every model and the gold answer.",
            "rows": int(len(items)),
            "unit": "items",
            "collected": "Sampled once with seed 42 and frozen before any model ran",
            "used_by": ["Datasets"],
            "limits": "Public benchmarks; possible training-data contamination for some models.",
            "licence": "GSM8K MIT, MMLU MIT, SQuAD CC BY-SA 4.0, MBPP CC BY 4.0",
            "task_counts": {k: int(v) for k, v in items.task.value_counts().items()},
            **copy_download(P2 / "gpu" / "items" / "items.csv", "paper2_benchmark_items.csv"),
        },
        {
            "id": "p2-graded",
            "group": "paper2",
            "title": "Graded answers",
            "summary": "Pass or fail for every model, item and repeat, graded by one script for all models.",
            "rows": int(len(graded)),
            "unit": "graded answers",
            "collected": "Exact match (GSM8K, MMLU), token F1 (SQuAD), test execution (MBPP)",
            "used_by": ["Models"],
            "limits": "Model answers themselves are not redistributed here.",
            "licence": "Released with Paper 2 (research use)",
            **copy_download(tmp, "paper2_graded_answers.csv"),
        },
        {
            "id": "p2-policies",
            "group": "paper2",
            "title": "Selection policies and cascades",
            "summary": "Energy and accuracy of always-large, always-small, catalogue, DGMES, task-aware, cascade and oracle policies on the held-out half.",
            "rows": 8,
            "unit": "policies",
            "collected": "Fitted on the calibration half (400 items), evaluated on the test half (400 items)",
            "used_by": ["Models", "Home"],
            "limits": "100 test items per task: about 4 pp standard error per task.",
            "licence": "Released with Paper 2 (research use)",
            **copy_download(P2OUT / "p2_7_policies.csv", "paper2_policies.csv"),
        },
        {
            "id": "p2-catalogue",
            "group": "paper2",
            "title": "Public model catalogue snapshot",
            "summary": "Prices, context lengths and endpoint data for every model listed by the OpenRouter API at the time of the study.",
            "rows": int(len(snap)),
            "unit": "models",
            "collected": "18 Dec 2026, 06:43 UTC, public API",
            "used_by": ["Models"],
            "limits": "Prices change over time; this is one snapshot.",
            "licence": "Public listing data",
            **copy_download(snap_dir / "catalogue.csv", "paper2_catalogue_snapshot.csv"),
        },
        {
            "id": "p1-e1",
            "group": "paper1",
            "title": "E1: energy model calibration",
            "summary": "Controlled grid of input and output lengths used to fit the energy model for two models, plus compressor cost fits.",
            "rows": int(len(e1_blocks)),
            "unit": "measured blocks",
            "collected": "A100-PCIE-40GB, NVML board energy, interpolated loaded idle",
            "used_by": ["Mathematics", "Optimizer"],
            "limits": "Two models (llama3.2:3b, mistral:7b).",
            "licence": "Released with Paper 1 (research use)",
            **copy_download(g / "e1" / "e1_coefficients.csv", "paper1_e1_coefficients.csv"),
        },
        {
            "id": "p1-e2",
            "group": "paper1",
            "title": "E2: what predicts energy",
            "summary": "300 varied prompts measured on two models to compare predictors: token counts versus the Green Carbon Score.",
            "rows": int(len(e2_items)),
            "unit": "prompts",
            "collected": "Each prompt measured in a block of at least 3 s, net of loaded idle",
            "used_by": ["Mathematics"],
            "limits": "Prompts drawn from the platform's earlier 1,000-prompt dataset.",
            "licence": "Released with Paper 1 (research use)",
            **copy_download(g / "e2" / "e2_models.csv", "paper1_e2_predictors.csv"),
        },
        {
            "id": "p1-e4",
            "group": "paper1",
            "title": "E4: prompt and output interventions",
            "summary": "Net energy saving and accuracy change of filler removal, the FLAN-T5 rewriter, LLMLingua-2 and output control across prompt lengths.",
            "rows": int(len(e4_items)),
            "unit": "item measurements",
            "collected": "7,168 measured blocks; compressor energy charged to every request",
            "used_by": ["Optimizer", "Mathematics"],
            "limits": "SQuAD and GSM8K only; two models.",
            "licence": "Released with Paper 1 (research use)",
            **copy_download(g / "e4" / "e4_cells.csv", "paper1_e4_interventions.csv"),
        },
    ]
    tmp.unlink(missing_ok=True)

    legacy_stats = json.loads((ROOT / "frontend" / "data" / "dataset-stats.json").read_text())
    datasets += [
        {
            "id": "legacy-prompts",
            "group": "legacy",
            "title": "Prompt dataset (1,000 prompts)",
            "summary": "The prototype's prompt collection, labelled by task and prompting style. Paper 1 drew its E2 prompts from it.",
            "rows": 1000,
            "unit": "prompts",
            "collected": "Assembled for the prototype (2025)",
            "used_by": ["Datasets"],
            "limits": "Labels were assigned by hand; token counts are dataset estimates.",
            "licence": "Project data",
            "legacy_note": "Kept as source data. Its Green Carbon Score column is not a measure of energy.",
            "stats": legacy_stats.get("carbonDataset"),
            **copy_download(ROOT / "prompts_dataset.csv", "legacy_prompts_dataset.csv"),
        },
        {
            "id": "legacy-catalogue",
            "group": "legacy",
            "title": "Yupp model catalogue (770 rows)",
            "summary": "Speed, latency, context and price per model, used by the old GMES and DGMES scores.",
            "rows": 770,
            "unit": "rows",
            "collected": "Scraped by the prototype; source no longer available",
            "used_by": ["Mathematics (legacy section)"],
            "limits": "348 of 770 rows are duplicates; one price outlier flattens the cost criterion; Paper 2 found the resulting scores track energy only weakly.",
            "licence": "Unknown: not offered for download",
            "legacy_note": "Superseded by the measured 14-model data.",
            "stats": legacy_stats.get("modelDataset"),
            "file": None,
        },
        {
            "id": "legacy-pairs",
            "group": "legacy",
            "title": "Synthetic optimisation pairs (10,000)",
            "summary": "Template-generated verbose and concise prompt pairs used to train the original FLAN-T5 rewriter.",
            "rows": 10000,
            "unit": "pairs",
            "collected": "Generated by build_optimization_dataset.py",
            "used_by": [],
            "limits": "Pairs come from templates that pad prompts with politeness; scores computed against these targets are circular.",
            "licence": "Project data",
            "legacy_note": "Paper 1 found the rewriter trained on it never saves energy.",
            "file": None,
        },
    ]
    return [clean(d) for d in datasets]


# --------------------------------------------------------------------------- #
def copy_figures() -> list[dict]:
    figs = [
        ("paper2", P2 / "writing" / "figures" / "fig1_overview.png", "Study overview", "How the 14 models were measured and compared."),
        ("paper2", P2 / "writing" / "figures" / "fig4_cd_params.png", "Energy per output token vs parameters", "Per-token energy follows active, not total, parameters."),
        ("paper2", P2 / "writing" / "figures" / "fig2_pareto.png", "Accuracy vs energy per correct answer", "The mixture-of-experts models sit on the efficient front."),
        ("paper2", P2 / "writing" / "figures" / "fig3_ranks.png", "Catalogue rank vs measured rank", "Catalogue scores order models differently from measured energy."),
        ("paper2", P2 / "writing" / "figures" / "fig5_policies.png", "Selection policies", "Energy saving and accuracy change of each policy against always-large."),
        ("paper1", P1 / "figures" / "fig0_overview.png", "Study overview", "Calibrate, test predictors, train a guarded rewriter, then test every intervention."),
        ("paper1", P1 / "figures" / "fig1_regime_map.png", "Regime map", "Net saving of each intervention against prompt length."),
        ("paper1", P1 / "figures" / "fig2_rebound_decomposition.png", "Rebound decomposition", "Longer answers after compression cancel the prompt-side saving."),
        ("paper1", P1 / "figures" / "fig3_h6_prediction.png", "Predicted vs measured saving", "The energy model predicts the sign of the saving for new items."),
        ("paper1", P1 / "figures" / "fig4_tradeoff.png", "Energy-accuracy trade-off", "Saving against accuracy change for every intervention."),
    ]
    out = []
    for paper, src, title, caption in figs:
        if not src.exists():
            continue
        dst = FIGURES / paper / src.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        out.append({"paper": paper, "src": f"/figures/{paper}/{src.name}", "title": title, "caption": caption})
    return out


def calibrated_range() -> dict:
    ti, to = [], []
    for f in (P2 / "runs_gpu" / "p2").glob("*/calib_blocks.csv"):
        d = pd.read_csv(f)
        ti += [d.t_in_mean.min(), d.t_in_mean.max()]
        to += [d.t_out_mean.min(), d.t_out_mean.max()]
    return {"input_tokens": [float(min(ti)), float(max(ti))], "output_tokens": [float(min(to)), float(max(to))]}


def main() -> None:
    registry = {
        "meta": {
            "generated": date.today().isoformat(),
            "hardware": "NVIDIA A100-PCIE-40GB (250 W limit), Ollama 0.40.22, 4-bit models, temperature 0",
            "meter": "NVML cumulative board energy, net of settled loaded-idle power; validated against 50 ms power samples (within 0.6%)",
            "energy_model": "E = e0 + c_p*T_in + c_d*T_out + c_x*T_in*T_out (joules per request)",
            "calibrated_range": calibrated_range(),
            "output_control_instructions": {
                "reading": "Answer with the shortest span from the context only.",
                "maths": "Solve the math word problem briefly, in as few steps as possible. End with 'The answer is <number>.'",
            },
            "sources": {
                "paper1": {
                    "title": "When Does Prompt Compression Save Inference Energy? A Break-Even Model and Measurement Study of Input Compression and Output Control on Locally Served Language Models",
                    "authors": "Kumkum Mishra, Devesh Kumar Gola, Himanshu Dhaka, Kapil Kumar",
                    "status": "Under review",
                },
                "paper2": {
                    "title": "Do Efficiency Scores Pick Efficient Language Models? Measured Energy per Correct Answer of 14 Open Models and the Limits of Catalogue-Based Selection",
                    "authors": "Devesh Kumar Gola, Kumkum Mishra, Himanshu Dhaka, Kapil Kumar",
                    "status": "In preparation for submission",
                },
            },
        },
        "tasks": TASKS,
        "models": build_models(),
        "paper2": build_paper2_results(),
        "paper1": build_paper1_results(),
        "datasets": build_datasets(),
        "figures": copy_figures(),
    }
    text = json.dumps(registry, indent=1, ensure_ascii=False, allow_nan=False)
    for out in (OUT_BACKEND, OUT_FRONTEND):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    print(f"registry: {len(text) / 1024:.0f} KiB, {len(registry['models'])} models, "
          f"{len(registry['datasets'])} datasets, {len(registry['figures'])} figures")


if __name__ == "__main__":
    main()
