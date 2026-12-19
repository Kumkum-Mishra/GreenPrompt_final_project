#!/usr/bin/env python3
"""Build paper2/Paper_2_supplement.docx from writing/supplement.md (same template and helpers as the paper).

Run from experiments/paper2_restructure:  python3 writing/build_supplement.py
"""
import csv
import json
import re
import zipfile
from collections import defaultdict
from xml.sax.saxutils import escape

import build_paper2 as bp

OUT = bp.ROOT / "papers" / "paper2_energy_per_correct_answer" / "Paper2_Supplement.docx"


def t_modeltask():
    rows = [["Model", "Task", "Accuracy", "Mean output tokens", "Energy per request, J",
             "Energy per correct answer, J", "Decode speed, tokens/s"]]
    order = {m: i for i, m in enumerate(bp.MODELS)}
    tasks = ["gsm8k", "mmlu", "squad", "mbpp"]
    names = {"gsm8k": "GSM8K", "mmlu": "MMLU", "squad": "SQuAD", "mbpp": "MBPP"}
    data = [r for r in bp.read("p2_5_model_task.csv") if r["task"] in tasks]
    data.sort(key=lambda r: (order[r["model"]], tasks.index(r["task"])))
    for r in data:
        rows.append([bp.short(r["model"]), names[r["task"]], f"{float(r['accuracy']):.3f}",
                     f"{float(r['t_out_mean']):.0f}", f"{float(r['E_req']):.1f}",
                     f"{float(r['E_correct']):.1f}", f"{float(r['decode_tok_s']):.0f}"])
    return bp.table(rows, widths=[2300, 1000, 1100, 1300, 1350, 1450, 1236], num_cols=(2, 3, 4, 5, 6))


def t_icc():
    rows = [["Model", "Retest pairs", "ICC(2,1) of energy per request", "Mean absolute relative difference"]]
    for r in bp.read("p2_5_icc.csv"):
        rows.append([bp.short(r["model"]), r["n_pairs"], f"{float(r['icc_2_1']):.3f}",
                     f"{float(r['mean_abs_rel_diff']) * 100:.1f}%"])
    return bp.table(rows, num_cols=(1, 2, 3))


def t_format():
    n = defaultdict(int)
    fmt = defaultdict(int)
    lost = defaultdict(int)
    for r in csv.DictReader(open(bp.EXP / "runs_gpu" / "p2" / "graded.csv", encoding="utf-8")):
        if r["pass"] != "1":
            continue
        m = r["model"]
        n[m] += 1
        if r["format_ok"] != "True":
            fmt[m] += 1
            if r["correct"] != "True":
                lost[m] += 1
    rows = [["Model", "Items", "Required format missing", "Format missing and item wrong"]]
    for m in bp.MODELS:
        assert n[m] == 800, (m, n[m])
        rows.append([bp.short(m), str(n[m]), f"{fmt[m] / n[m] * 100:.1f}%", f"{lost[m] / n[m] * 100:.1f}%"])
    return bp.table(rows, num_cols=(1, 2, 3))


METHOD = {"saw_minmax": "SAW, min–max (GMES form)", "saw_log": "SAW, log then min–max",
          "saw_rank": "SAW, percentile rank", "topsis": "TOPSIS", "vikor": "VIKOR"}


def t_smaa():
    rows = [["Method", "Winner with equal weights", "b^{1} of gemma4:26b", "Top-3 acceptability", "Expected rank"]]
    top = json.load(open(bp.OUTP / "summary.json"))["mcdm_top1"]
    for r in bp.read("p2_mcdm_smaa.csv"):
        if r["model"] == "gemma4:26b":
            rows.append([METHOD[r["method"]], bp.short(top[r["method"]]), f"{float(r['b1']):.2f}",
                         f"{float(r['b_top3']):.2f}", f"{float(r['expected_rank']):.2f}"])
    return bp.table(rows, num_cols=(2, 3, 4))


def t_stability():
    names = {"E_correct": "Energy per correct answer", "accuracy": "Accuracy", "speed": "Speed",
             "latency": "Latency", "price": "Price", "context": "Context"}
    rows = [["Criterion", "Lowest weight keeping the winner", "Highest weight keeping the winner"]]
    for r in bp.read("p2_mcdm_stability.csv"):
        rows.append([names[r["criterion"]], f"{float(r['lo']):.2f}", f"{float(r['hi']):.2f}"])
    return bp.table(rows, num_cols=(1, 2))


def t_methodtau():
    raw = list(csv.reader(open(bp.OUTP / "p2_mcdm_method_tau.csv", encoding="utf-8")))
    head = raw[0][1:]
    rows = [[""] + [METHOD[h] for h in head]]
    for r in raw[1:]:
        rows.append([METHOD[r[0]]] + [f"{float(x):.2f}" for x in r[1:]])
    return bp.table(rows, num_cols=(1, 2, 3, 4, 5))


def t_cascade():
    rows = [["Variant", "Task", "Cheap models (s1, s2)", "q^{*} (calibration)", "q (test)",
             "Saving vs always-large, %", "Predicted saving", "Sign correct", "Accuracy (cascade / large)"]]
    names = {"gsm8k": "GSM8K", "mmlu": "MMLU", "squad": "SQuAD", "mbpp": "MBPP"}
    for r in bp.read("p2_7_cascade.csv"):
        variant = "Preregistered" if r["variant"] == "preregistered" else "Two cheapest (exploratory)"
        rows.append([variant, names[r["task"]], f"{bp.short(r['s1'])}, {bp.short(r['s2'])}",
                     bp.f(r["q_star_cal"]), f"{float(r['q_test']):.2f}", bp.f(r["saving_pct_test"], 1),
                     "Yes" if r["predicted_saving"] == "True" else "No",
                     "Yes" if r["sign_correct"] == "True" else "No",
                     f"{float(r['acc_cascade_test']):.2f} / {float(r['acc_large_test']):.2f}"])
    return bp.table(rows, widths=[1300, 800, 2050, 950, 750, 1100, 950, 800, 1036], num_cols=(3, 4, 5, 6, 7, 8))


OUTP9 = bp.OUTP9
SETNAME = {"catalogue": "Catalogue: price, context", "operational": "Operational: accuracy, speed, latency, context",
           "operational_price": "Operational + price", "timing_only": "Speed, latency only",
           "accuracy_context": "Accuracy, context only"}


def read9(name):
    return list(csv.DictReader(open(OUTP9 / name, encoding="utf-8")))


def pfmt(p):
    p = float(p)
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def t_extval():
    rows = [["Criteria", "Method", "Winner", "Winner's rank by E_{correct}", "On Pareto front",
             "τ with −E_{correct}", "Permutation p"]]
    prev = None
    for r in read9("external_validity.csv"):
        rows.append([SETNAME[r["set"]] if r["set"] != prev else "", METHOD[r["method"]], bp.short(r["winner"]),
                     r["winner_E_correct_rank"], "Yes" if r["winner_on_pareto"] == "True" else "No",
                     bp.f(r["tau_vs_neg_E_correct"]), pfmt(r["perm_p_one_sided"])])
        prev = r["set"]
    return bp.table(rows, widths=[2000, 1850, 1450, 1050, 900, 1100, 1386], num_cols=(3, 5, 6))


def t_stab9():
    names = {"accuracy": "Accuracy", "speed": "Speed", "latency": "Latency", "price": "Price", "context": "Context"}
    rows = [["Criteria", "Criterion", "Lowest weight keeping the winner", "Highest weight keeping the winner"]]
    prev = None
    for r in read9("stability.csv"):
        if r["set"] not in ("catalogue", "operational", "operational_price"):
            continue
        rows.append([SETNAME[r["set"]] if r["set"] != prev else "", names[r["criterion"]],
                     f"{float(r['lo']):.2f}", f"{float(r['hi']):.2f}"])
        prev = r["set"]
    return bp.table(rows, num_cols=(2, 3))


def t_modellevel():
    s = json.load(open(bp.OUTP / "summary.json"))["hypotheses"]
    rule = {"H1": "CI lower bound > 0", "H1b": "CI lower bound > 0", "H3": "CI upper bound < 0.8"}
    rows = [["Hypothesis", "τ", "Item bootstrap (preregistered)", "Model bootstrap", "Permutation p", "Rule", "Holds at model level"]]
    for r in read9("model_level.csv"):
        h = r["hypothesis"]
        lo, hi = float(r["model_boot_lo"]), float(r["model_boot_hi"])
        holds = (lo > 0) if h != "H3" else (hi < 0.8)
        p = r["perm_p_one_sided"]
        rows.append([h, bp.f(r["tau"]), bp.ci(*s[h]["ci"]), bp.ci(lo, hi), pfmt(p) if p not in ("", "nan") else "n/a",
                     rule[h], "Yes" if holds else "No"])
    return bp.table(rows, num_cols=(1, 4))


def t_lenient():
    rows = [["Model", "Answers breaking the format rule", "Accuracy, strict", "Accuracy, lenient bound",
             "E_{correct}, strict (J)", "E_{correct}, lenient bound (J)"]]
    data = sorted(read9("grading_sensitivity.csv"), key=lambda r: float(r["ec_strict"]))
    for r in data:
        rows.append([bp.short(r["model"]), f"{float(r['format_fail']) * 100:.1f}%", f"{float(r['acc_strict']):.3f}",
                     f"{float(r['acc_lenient']):.3f}", f"{float(r['ec_strict']):.0f}", f"{float(r['ec_lenient']):.0f}"])
    return bp.table(rows, num_cols=(1, 2, 3, 4, 5))


GEN = {"modeltask": t_modeltask, "extval": t_extval, "stab9": t_stab9, "modellevel": t_modellevel,
       "lenient": t_lenient, "icc": t_icc, "format": t_format, "smaa": t_smaa,
       "stability": t_stability, "methodtau": t_methodtau, "cascade": t_cascade}


def code_para(text):
    label, body = text.split(":", 1)
    parts = body.strip().split("\\n")
    rpr = ('<w:rPr><w:rFonts w:ascii="Courier New" w:cs="Courier New" w:eastAsia="Courier New" '
           'w:hAnsi="Courier New"/><w:sz w:val="17"/><w:szCs w:val="17"/></w:rPr>')
    inner = '<w:br w:type="textWrapping"/>'.join(f'<w:t xml:space="preserve">{escape(p)}</w:t>' for p in parts)
    return (bp.para(bp.run(label, bold=True), before=240, after=60, keep_next=True) +
            '<w:p><w:pPr><w:pBdr><w:left w:val="single" w:sz="8" w:space="6" w:color="bfbfbf"/></w:pBdr>'
            '<w:spacing w:after="120" w:line="240" w:lineRule="auto"/><w:ind w:left="240"/></w:pPr>'
            f"<w:r>{rpr}{inner}</w:r></w:p>")


def body(md):
    x = [bp.para(bp.run("Supplementary Material", size=32, bold=True), jc="left", after=0, line=240, size=32, bold=True),
         bp.para(bp.run(bp.TITLE, size=24, bold=True), jc="left", before=120, after=0, line=240, size=24, bold=True),
         bp.para(bp.run(", ".join(n for n, _ in bp.AUTHORS)), jc="left", before=120),
         bp.para(bp.run("Department of CSE, Sharda University, Greater Noida. Corresponding author: Kapil Kumar "
                        "(kapilbansal240@gmail.com)."), jc="left", before=0),
         bp.para(bp.run("Contents: Appendix A, audit of the earlier catalogue and ranking robustness; Appendix B, "
                        "per-model and per-task results; Appendix C, grading rules and format compliance; Appendix D, "
                        "exploratory analyses; Appendix E, prompt templates. Table and equation numbers without a "
                        "letter refer to the main article.", italic=True), before=240)]
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln:
            i += 1
            continue
        if ln.startswith("## "):
            x.append(bp.para(bp.inline_runs(ln[3:], bold=True), before=240, bold=True, keep_next=True))
        elif ln.startswith("# "):
            x.append(bp.para(bp.inline_runs(ln[2:], bold=True), before=360, bold=True, keep_next=True))
        elif ln.startswith("CAPTION "):
            x.append(bp.para(bp.inline_runs(ln[8:], bold=True), jc="center", before=240, after=120,
                             bold=True, keep_next=True))
        elif ln.startswith("[[TABLE:"):
            x.append(GEN[ln[8:-2]]())
        elif ln.startswith("@CODE "):
            x.append(code_para(ln[6:]))
        elif ln.startswith("|"):
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                block.append(lines[i])
                i += 1
            x.append(bp.table(bp.pipe_rows(block)))
            continue
        else:
            x.append(bp.para(bp.inline_runs(ln), before=240))
        i += 1
    return x


def main():
    md = (bp.HERE / "supplement.md").read_text(encoding="utf-8")
    # The bundle contains this source, so its checksum is filled in here, after the bundle is built.
    sha = (bp.EXP / "RELEASE" / "Paper2_reproducibility_bundle.sha256").read_text().split()[0]
    md = md.replace("[[BUNDLE_SHA]]", sha)
    tpl = zipfile.ZipFile(bp.TEMPLATE)
    doc_xml = tpl.read("word/document.xml").decode("utf-8")
    root_open = doc_xml[:doc_xml.index("<w:body>")]
    sect = doc_xml[doc_xml.rindex("<w:sectPr"):doc_xml.rindex("</w:body>")]
    if "w:gutter" not in sect:
        sect = sect.replace('w:footer="708"/>', 'w:footer="708" w:gutter="0"/>')
    new_doc = root_open + "<w:body>" + "".join(body(md)) + sect + "</w:body></w:document>"
    if bp.CITE_ORDER:
        raise SystemExit("supplement must not contain citations")
    rels = tpl.read("word/_rels/document.xml.rels").decode("utf-8")
    rels = re.sub(r'<Relationship Id="[^"]+" Type="[^"]+/(image|hyperlink)"[^>]*/>', "", rels)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for item in tpl.infolist():
            nme = item.filename
            if nme.endswith("/") or nme.startswith("word/media/"):
                continue
            if nme == "word/document.xml":
                z.writestr(nme, new_doc)
            elif nme == "word/_rels/document.xml.rels":
                z.writestr(nme, rels)
            else:
                z.writestr(item, tpl.read(nme))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
