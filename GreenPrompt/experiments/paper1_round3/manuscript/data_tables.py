"""Builds every data table of the manuscript straight from the frozen result CSVs,
so no number in these tables is typed by hand."""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
G = ROOT / "runs_gpu"
MODELS = {"llama3.2:latest": "Llama 3.2 3B", "mistral:7b-instruct-v0.3-q4_0": "Mistral 7B"}
WL = {"A": "SQuAD", "B": "GSM8K"}
LEVEL = {"A": "{} tokens", "B": "k = {}"}
MINUS = "−"


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def num(x, d=1, signed=False):
    from decimal import Decimal, ROUND_HALF_UP
    q = Decimal(repr(round(float(x), 9))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    s = f"{q:+.{d}f}" if signed else f"{q:.{d}f}"
    if float(q) == 0:
        s = s.replace("-", "")
    return s.replace("-", MINUS)


def ci(m, lo, hi, d=1):
    return f"{num(m, d)} ({num(lo, d)}, {num(hi, d)})"


def e1_coefficients():
    r = {x["model"]: x for x in rows(G / "e1/e1_coefficients.csv")}
    out = [["Quantity", "Llama 3.2 3B", "Mistral 7B"]]
    L, Mi = r["llama3.2:latest"], r["mistral:7b-instruct-v0.3-q4_0"]

    def f(x, k, d):
        return ci(x[k], x[k + "_lo"], x[k + "_hi"], d)
    out.append(["c_{p}, J per input (prefill) token", f(L, "c_p", 4), f(Mi, "c_p", 4)])
    out.append(["c_{d}, J per output (decode) token", f(L, "c_d", 3), f(Mi, "c_d", 3)])
    cx = lambda x: f"{float(x['c_x'])*1e5:.1f} ({float(x['c_x_lo'])*1e5:.1f}, {float(x['c_x_hi'])*1e5:.1f}) × 10^{{{MINUS}5}}"
    out.append(["c_{x}, J per input × output token", cx(L), cx(Mi)])
    out.append(["e_{0}, J per request", f(L, "e0", 1), f(Mi, "e0", 1)])
    out.append(["c_{d}/c_{p} at mean context", ci(L["cd_over_cp_at_mean_context"], L["ratio_lo"], L["ratio_hi"], 1),
                ci(Mi["cd_over_cp_at_mean_context"], Mi["ratio_lo"], Mi["ratio_hi"], 1)])
    out.append(["R^{2} (105 calibration blocks)", num(L["r2"], 4), num(Mi["r2"], 4)])
    out.append(["Leave-one-text-out RMSE without / with c_{x} (J)",
                f"{num(L['loto_rmse_no_inter'])} / {num(L['loto_rmse_inter'])}",
                f"{num(Mi['loto_rmse_no_inter'])} / {num(Mi['loto_rmse_inter'])}"])
    return out


def e2_predictors():
    m = {(x["model"], x["spec"]): x for x in rows(G / "e2/e2_models.csv")}
    d = {(x["model"], x["comparison"]): x for x in rows(G / "e2/e2_delta_r2.csv")}
    s = {(x["model"], x["variable"]): x for x in rows(G / "e2/e2_spearman.csv")}
    ks = list(MODELS)
    out = [["Predictor of net energy per request", "Llama 3.2 3B", "Mistral 7B"]]
    for spec, lab in [("M1", "Input tokens: R^{2} (cross-validated)"), ("M3", "Heuristic prompt score (GCS): R^{2} (cross-validated)"),
                      ("M2", "Input tokens + style + task: R^{2} (cross-validated)"), ("M6", "Output tokens: R^{2}"),
                      ("M4", "Input + output tokens: R^{2}"), ("M5", "Input + output tokens + style + task: R^{2}")]:
        cells = []
        for k in ks:
            x = m[(k, spec)]
            cells.append(f"{num(x['r2'], 4 if spec in ('M4','M5','M6') else 3)}"
                         + (f" ({num(x['cv_r2'], 3)})" if spec in ("M1", "M2", "M3") else ""))
        out.append([lab] + cells)
    for comp, lab in [("style+task over T_in+T_out (M5-M4)", "ΔR^{2} of style + task once output tokens are known"),
                      ("GCS vs T_in (M3-M1)", "ΔR^{2} of the prompt score over input tokens")]:
        out.append([lab] + [ci(d[(k, comp)]["delta_r2"], d[(k, comp)]["lo"], d[(k, comp)]["hi"], 4) for k in ks])
    for var, lab in [("t_in", "Spearman ρ: input tokens"), ("gcs", "Spearman ρ: prompt score"),
                     ("t_out", "Spearman ρ: output tokens"), ("rho(GCS) - rho(T_in)", "ρ(score) − ρ(input tokens)")]:
        out.append([lab] + [ci(s[(k, var)]["rho"], s[(k, var)]["lo"], s[(k, var)]["hi"], 2) for k in ks])
    return out


def e2_by_style():
    r = rows(G / "e2/e2_by_style.csv")
    return r


def e4_cells():
    return rows(G / "e4/e4_cells.csv")


def cell_index():
    return {(x["model"], x["workload"], x["level"], x["condition"]): x for x in e4_cells()}


def e4_saving_table():
    c = cell_index()
    out = [["Model", "Workload", "Level", "E(I0), J", "I2 FT-Rewriter", "I3 LLMLingua-2", "I4 Output control"]]
    for mk, mn in MODELS.items():
        for w in "AB":
            levels = ["150", "500", "1000", "2000"] if w == "A" else ["0", "2", "8", "16"]
            for lv in levels:
                row = [mn, WL[w], LEVEL[w].format(f"{int(lv):,}"), num(c[(mk, w, lv, "I0")]["E_mean"])]
                for k in ("I2", "I3", "I4"):
                    x = c[(mk, w, lv, k)]
                    if k == "I3" and w == "B" and lv == "0":
                        row.append("n/a (no examples)")
                        continue
                    t = ci(x["S_mean"], x["S_lo"], x["S_hi"])
                    if float(x["S_lo"]) > 0:
                        t = f"**{t}**"
                    row.append(t)
                out.append(row)
    return out


def e4_guard_table():
    g = {(x["model"], x["workload"], x["condition"]): x for x in rows(G / "e4/e4_guard.csv")}
    names = {"I1": "I1 Filler removal", "I2": "I2 FT-Rewriter", "I3": "I3 LLMLingua-2", "I4": "I4 Output control",
             "I5": "I5 Earlier prototype"}
    out = [["Intervention", "Llama, SQuAD", "Llama, GSM8K", "Mistral, SQuAD", "Mistral, GSM8K"]]
    for k, lab in names.items():
        row = [lab]
        for mk in MODELS:
            for w in "AB":
                x = g[(mk, w, k)]
                pp = lambda v: num(float(v) * 100, 1)
                verdict = "pass" if x["passes_guard"] == "True" else "fail"
                row.append(f"{pp(x['d_acc'])} ({pp(x['lo'])}, {pp(x['hi'])}) {verdict}")
        out.append(row)
    return out


def e4_breakeven_table():
    b = {(x["model"], x["workload"], x["condition"]): x for x in rows(G / "e4/e4_breakeven.csv")}
    c = cell_index()
    out = [["Model", "Compressor", "Workload", "Observed r", "Predicted L^{*} (tokens)",
            "Levels with saving CI > 0", "Rebound ratio R by level"]]
    for mk, mn in MODELS.items():
        for k, kn in (("I2", "FT-Rewriter"), ("I3", "LLMLingua-2")):
            for w in "AB":
                x = b[(mk, w, k)]
                L = x["L_star_pred_segment_tokens"]
                Ls = "never (c_{p}·r < b)" if L == "inf" else f"{float(L):,.0f}"
                lv = x["levels_with_S_ci_above_0"] or "none"
                if lv != "none":
                    lv = LEVEL[w].format(f"{int(float(lv)):,}")
                levels = ["150", "500", "1000", "2000"] if w == "A" else ["2", "8", "16"]
                Rs = []
                for l in (levels if k == "I3" else []):
                    rr = c[(mk, w, l, k)]["rebound_R"]
                    Rs.append(num(rr, 2) if rr not in ("", "nan") else "–")
                out.append([mn, kn, WL[w], num(x["r_observed"], 2), Ls, lv, ", ".join(Rs) if Rs else "–"])
    return out


def e6_table():
    r = rows(G / "e4/e4_e6.csv")
    names = {"I1": "I1", "I2": "I2", "I3": "I3", "I4": "I4"}
    out = [["Model, workload", "Interv.", "Passed guard (calibration half)", "Applied to items",
            "Energy vs never: rule", "Energy vs never: always", "Accuracy never → rule (always)"]]
    for x in r:
        if x["condition"] not in names:
            continue
        en, ea, er = float(x["E_never"]), float(x["E_always"]), float(x["E_rule"])
        pct = lambda v: num((v / en - 1) * 100, 1, signed=True) + "%"
        out.append([f"{MODELS[x['model']].split()[0]}, {WL[x['workload']]}", x["condition"],
                    "yes" if x["guard_passed_on_cal"] == "True" else "no",
                    f"{float(x['applied_share'])*100:.0f}%", pct(er), pct(ea),
                    f"{float(x['acc_never']):.3f} → {float(x['acc_rule']):.3f} ({float(x['acc_always']):.3f})"])
    return out


def h6():
    return {x["model"]: x for x in rows(G / "e4/e4_h6.csv")}


def icc():
    return {x["model"]: x for x in rows(G / "e4/e4_icc.csv")}


def appendix_full_cells():
    c = cell_index()
    out = [["Model", "Workload", "Level", "I1", "I2", "I3", "I4", "I5"]]
    for mk, mn in MODELS.items():
        for w in "AB":
            levels = ["150", "500", "1000", "2000"] if w == "A" else ["0", "2", "8", "16"]
            for lv in levels:
                row = [mn, WL[w], LEVEL[w].format(f"{int(lv):,}")]
                for k in ("I1", "I2", "I3", "I4", "I5"):
                    x = c.get((mk, w, lv, k))
                    if x is None or (k == "I3" and w == "B" and lv == "0"):
                        row.append("–")
                        continue
                    row.append(f"{num(x['S_pct_of_E0'], 1, True)}% / {num(float(x['d_acc'])*100, 0, True)}\n"
                               f"({float(x['changed_share'])*100:.0f}% changed)")
                out.append(row)
    return out


def carbon_table():
    c = cell_index()
    out = [["Model, workload", "Mean E(I0) per request (J)", "Energy per million requests (kWh)",
            "kg CO_{2}e at 50 / 400 / 800 g/kWh", "Output-control saving per million requests (kWh)",
            "Saving in kg CO_{2}e at 50 / 400 / 800 g/kWh"]]
    for mk, mn in MODELS.items():
        for w in "AB":
            levels = ["150", "500", "1000", "2000"] if w == "A" else ["0", "2", "8", "16"]
            e0 = sum(float(c[(mk, w, l, "I0")]["E_mean"]) for l in levels) / 4
            s4 = sum(float(c[(mk, w, l, "I4")]["S_mean"]) for l in levels) / 4
            kwh, skwh = e0 * 1e6 / 3.6e6, s4 * 1e6 / 3.6e6
            kg = " / ".join(f"{kwh*g/1000:.1f}" for g in (50, 400, 800))
            skg = " / ".join(f"{skwh*g/1000:.1f}" for g in (50, 400, 800))
            out.append([f"{mn.split()[0]}, {WL[w]}", num(e0), f"{kwh:.1f}", kg, f"{skwh:.1f}", skg])
    return out
