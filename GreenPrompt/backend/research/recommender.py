"""Model recommendation from measured accuracy and energy (Paper 2).

Rule (Paper 2's task-aware smallest-adequate policy, made adjustable):
    adequate  = accuracy >= threshold, where threshold is either a minimum
                accuracy chosen by the user or (default) best accuracy - 5 pp
    recommend = the adequate model with the lowest energy per correct answer
The Pareto front (no other model is both more accurate and cheaper per
correct answer) is returned for the chart.
"""

from __future__ import annotations

from research import registry
from research.energy import cascade_q_star

DEFAULT_TOLERANCE_PP = 5.0


def _rows(task: str | None) -> list[dict]:
    key = task or "pooled"
    out = []
    for m in registry.models():
        t = m["tasks"].get(key)
        if not t:
            continue
        out.append(
            {
                "id": m["id"],
                "label": m["label"],
                "family": m["family"],
                "moe": m["moe"],
                "active_params_b": m["active_params_b"],
                "total_params_b": m["total_params_b"],
                "accuracy": t["accuracy"],
                "energy_per_request_j": t["energy_per_request_j"],
                "energy_per_correct_j": t["energy_per_correct_j"],
                "output_tokens_mean": t["output_tokens_mean"],
                "c_d": m["coefficients"]["c_d"][0],
                "price_out_usd_per_m": m["price_out_usd_per_m"],
                "catalogue_score": m["catalogue_score"],
            }
        )
    return out


def pareto_ids(rows: list[dict]) -> set[str]:
    front = set()
    for r in rows:
        dominated = any(
            o["accuracy"] >= r["accuracy"]
            and o["energy_per_correct_j"] <= r["energy_per_correct_j"]
            and (o["accuracy"] > r["accuracy"] or o["energy_per_correct_j"] < r["energy_per_correct_j"])
            for o in rows
            if o is not r
        )
        if not dominated:
            front.add(r["id"])
    return front


def recommend(
    task: str | None = None,
    min_accuracy: float | None = None,
    tolerance_pp: float = DEFAULT_TOLERANCE_PP,
) -> dict:
    if task is not None and task not in registry.tasks():
        raise ValueError(f"Unknown task '{task}'.")
    rows = _rows(task)
    best_acc = max(r["accuracy"] for r in rows)
    if min_accuracy is not None:
        threshold = float(min_accuracy)
        rule = f"accuracy at least {threshold:.0%}"
    else:
        threshold = best_acc - tolerance_pp / 100.0
        rule = f"accuracy within {tolerance_pp:g} pp of the best ({best_acc:.1%})"
    front = pareto_ids(rows)
    for r in rows:
        r["adequate"] = r["accuracy"] >= threshold - 1e-9
        r["pareto"] = r["id"] in front
    rows.sort(key=lambda r: r["energy_per_correct_j"])
    adequate = [r for r in rows if r["adequate"]]
    pick = adequate[0] if adequate else max(rows, key=lambda r: r["accuracy"])
    most_accurate = max(rows, key=lambda r: (r["accuracy"], -r["energy_per_correct_j"]))
    cheapest = rows[0]
    catalogue_pick = max(rows, key=lambda r: r["catalogue_score"])

    reason = (
        f"Lowest energy per correct answer among models with {rule}."
        if adequate
        else "No model meets the accuracy bar; showing the most accurate model."
    )
    return {
        "task": task,
        "threshold": threshold,
        "rule": rule,
        "recommended": pick,
        "reason": reason,
        "most_accurate": most_accurate["id"],
        "cheapest": cheapest["id"],
        "catalogue_pick": catalogue_pick["id"],
        "catalogue_pick_energy_vs_recommended": catalogue_pick["energy_per_correct_j"] / pick["energy_per_correct_j"] - 1,
        "models": rows,
    }


def cascade_check(task: str, s1: str, s2: str, large: str) -> dict:
    """Break-even escalation rate q* for an agreement cascade on a measured task."""
    if task not in registry.tasks():
        raise ValueError(f"Unknown task '{task}'.")
    e = {}
    for role, mid in (("s1", s1), ("s2", s2), ("large", large)):
        m = registry.get_model(mid)
        e[role] = m["tasks"][task]["energy_per_request_j"]
    q_star = cascade_q_star(e["s1"], e["s2"], e["large"])
    observed = None
    for row in registry.load_registry()["paper2"]["cascade"]:
        if row["task"] == task and {row["s1"], row["s2"]} == {registry.get_model(s1)["id"], registry.get_model(s2)["id"]} and row["large"] == registry.get_model(large)["id"]:
            observed = row
    if q_star <= 0:
        verdict = "never pays: the two cheap models together cost more than the large one"
    elif q_star < 0.2:
        verdict = "pays only if almost every answer is accepted without escalation"
    else:
        verdict = f"pays if fewer than {q_star:.0%} of items are escalated"
    return {
        "task": task,
        "energy_j": e,
        "q_star": q_star,
        "verdict": verdict,
        "observed": observed,
    }
