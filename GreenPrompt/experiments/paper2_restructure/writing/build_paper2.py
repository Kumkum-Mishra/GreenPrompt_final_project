#!/usr/bin/env python3
"""Build paper2/Paper_2_R.docx from writing/manuscript.md.

Reuses the package of paper2/Paper_2.docx (styles, header, footer, settings,
fonts, theme) and replaces word/document.xml with the new manuscript, keeping
the template's direct formatting (Times New Roman, 10 pt body, bold headings,
centred bold captions, grey-bordered tables, "[n]" references).

Tables marked [[TABLE:name]] are generated from outputs/p2/*.csv and
summary.json (frozen analysis) and outputs/p2_9/*.csv (exploratory analyses added in
revision), so every number in them comes from an analysis output.

Run from experiments/paper2_restructure:  python3 writing/build_paper2.py
"""
import csv
import json
import re
import struct
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parent.parent
TEMPLATE = ROOT / "experiments" / "paper2_restructure" / "writing" / "template" / "Paper2_layout_template.docx"
OUT = ROOT / "papers" / "paper2_energy_per_correct_answer" / (sys.argv[1] if len(sys.argv) > 1 else "Paper2_Manuscript.docx")
OUTP = EXP / "outputs" / "p2"
OUTP9 = EXP / "outputs" / "p2_9"     # exploratory analyses added in revision (P2-9)
FIGS = HERE / "figures"

TEXT_W = 9746          # page width minus margins (twips)
TABLE_W = 9736

# ----------------------------------------------------------------- run helpers
TNR = ('<w:rFonts w:ascii="Times New Roman" w:cs="Times New Roman" '
       'w:eastAsia="Times New Roman" w:hAnsi="Times New Roman"/>')
CM = ('<w:rFonts w:ascii="Cambria Math" w:cs="Cambria Math" '
      'w:eastAsia="Cambria Math" w:hAnsi="Cambria Math"/>')


def rpr(size=20, bold=False, italic=False, vert=None):
    s = TNR
    if bold:
        s += '<w:b w:val="1"/><w:bCs w:val="1"/>'
    if italic:
        s += '<w:i w:val="1"/><w:iCs w:val="1"/>'
    if size:
        s += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
    if vert:
        s += f'<w:vertAlign w:val="{vert}"/>'
    return f"<w:rPr>{s}</w:rPr>"


def run(text, **kw):
    parts = text.split("\n")
    inner = '<w:br w:type="textWrapping"/>'.join(
        f'<w:t xml:space="preserve">{escape(p)}</w:t>' for p in parts)
    return f"<w:r>{rpr(**kw)}{inner}</w:r>"


def ppr(jc="both", before=None, after=None, line=None, size=20, bold=False,
        keep_next=False, tabs=None):
    sp = ""
    if before is not None or after is not None or line is not None:
        a = []
        if after is not None:
            a.append(f'w:after="{after}"')
        if before is not None:
            a.append(f'w:before="{before}"')
        if line is not None:
            a.append(f'w:line="{line}"')
        a.append('w:lineRule="auto"')
        sp = f"<w:spacing {' '.join(a)}/>"
    kn = "<w:keepNext/>" if keep_next else ""
    tb = ""
    if tabs:
        tb = "<w:tabs>" + "".join(
            f'<w:tab w:val="{v}" w:pos="{p}"/>' for v, p in tabs) + "</w:tabs>"
    j = f'<w:jc w:val="{jc}"/>' if jc else ""
    return f"<w:pPr>{kn}{tb}{sp}{j}{rpr(size=size, bold=bold)}</w:pPr>"


def para(runs_xml, **kw):
    return f"<w:p>{ppr(**kw)}{runs_xml}</w:p>"


# ------------------------------------------------------------ citations & inline
REFS = {}
for line in (HERE / "references.txt").read_text(encoding="utf-8").splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    k, v = line.split("|", 1)
    REFS[k.strip()] = v.strip()
CITE_ORDER = []


def cite_numbers(keys):
    nums = []
    for k in keys:
        if k not in REFS:
            raise KeyError(f"missing reference key: {k}")
        if k not in CITE_ORDER:
            CITE_ORDER.append(k)
        nums.append(CITE_ORDER.index(k) + 1)
    nums = sorted(set(nums))
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        if j - i >= 2:
            out.append(f"[{nums[i]}]–[{nums[j]}]")
        else:
            out.extend(f"[{n}]" for n in nums[i:j + 1])
        i = j + 1
    return ", ".join(out)


def resolve_cites(text):
    return re.sub(r"\[@([^\]]+)\]",
                  lambda m: cite_numbers([k.strip().lstrip("@") for k in m.group(1).split(";")]),
                  text)


def inline_runs(text, size=20, bold=False, italic=False):
    """Render text with T_{in} subscripts and R^{2} superscripts."""
    text = resolve_cites(text)
    out = []
    pos = 0
    for m in re.finditer(r"([_^])\{([^}]*)\}", text):
        if m.start() > pos:
            out.append(run(text[pos:m.start()], size=size, bold=bold, italic=italic))
        vert = "subscript" if m.group(1) == "_" else "superscript"
        out.append(run(m.group(2), size=size, bold=bold, italic=italic, vert=vert))
        pos = m.end()
    if pos < len(text):
        out.append(run(text[pos:], size=size, bold=bold, italic=italic))
    return "".join(out)


# ------------------------------------------------------------------ equations
MRPR = f"<w:rPr>{CM}<w:sz w:val=\"20\"/><w:szCs w:val=\"20\"/></w:rPr>"
CTRL = f"<m:ctrlPr>{MRPR}</m:ctrlPr>"


def mrun(t, upright=False):
    sty = '<m:rPr><m:sty m:val="p"/></m:rPr>' if upright else ""
    return f'<m:r>{sty}{MRPR}<m:t xml:space="preserve">{escape(t)}</m:t></m:r>'


def tokenize(src):
    toks, i = [], 0
    while i < len(src):
        c = src[i]
        if c == "\\":
            m = re.match(r"\\[a-zA-Z]+", src[i:])
            toks.append(m.group(0))
            i += len(m.group(0))
        elif c.isspace():
            i += 1
        else:
            toks.append(c)
            i += 1
    return toks


class EqParser:
    OPS = {"-": "−", "+": "+", "=": "=", "<": "<", ">": ">", ",": ",",
           "(": "(", ")": ")", "*": "*"}

    def __init__(self, src):
        self.t = tokenize(src)
        self.i = 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self):
        tok = self.t[self.i]
        self.i += 1
        return tok

    def group(self, script=False):
        assert self.take() == "{"
        out = self.seq(script)
        assert self.take() == "}"
        return out

    def seq(self, script=False):
        out = []
        while self.peek() not in (None, "}"):
            out.append(self.atom(script))
        return "".join(out)

    def base(self, script):
        tok = self.take()
        if tok == "{":
            self.i -= 1
            return self.group(script)
        if tok == "\\frac":
            num = self.group()
            den = self.group()
            return f"<m:f><m:fPr>{CTRL}</m:fPr><m:num>{num}</m:num><m:den>{den}</m:den></m:f>"
        if tok == "\\sum":
            sub = ""
            if self.peek() == "_":
                self.take()
                sub = self.group(script=True)
            body = self.seq(script)
            return ('<m:nary><m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="undOvr"/>'
                    f'<m:supHide m:val="1"/>{CTRL}</m:naryPr><m:sub>{sub}</m:sub>'
                    f'<m:sup/><m:e>{body}</m:e></m:nary>')
        if tok == "\\in":
            return mrun("∈", upright=True)
        if tok in self.OPS:
            return mrun(self.OPS[tok], upright=True)
        if tok.isdigit():
            while self.peek() and self.peek().isdigit():
                tok += self.take()
            return mrun(tok, upright=True)
        if tok.isalpha() and script:
            # words of two or more letters in sub/superscripts are upright labels
            while self.peek() and self.peek().isalpha():
                tok += self.take()
            return mrun(tok, upright=len(tok) > 1)
        return mrun(tok)

    def atom(self, script=False):
        b = self.base(script)
        sub = sup = None
        while self.peek() in ("_", "^"):
            op = self.take()
            g = self.group(script=True)
            if op == "_":
                sub = g
            else:
                sup = g
        if sub is not None and sup is not None:
            return (f"<m:sSubSup><m:sSubSupPr>{CTRL}</m:sSubSupPr><m:e>{b}</m:e>"
                    f"<m:sub>{sub}</m:sub><m:sup>{sup}</m:sup></m:sSubSup>")
        if sub is not None:
            return f"<m:sSub><m:sSubPr>{CTRL}</m:sSubPr><m:e>{b}</m:e><m:sub>{sub}</m:sub></m:sSub>"
        if sup is not None:
            return f"<m:sSup><m:sSupPr>{CTRL}</m:sSupPr><m:e>{b}</m:e><m:sup>{sup}</m:sup></m:sSup>"
        return b


def equation(src, number):
    omath = f"<m:oMath>{EqParser(src).seq()}</m:oMath>"
    tab = f"<w:r>{rpr()}<w:tab/></w:r>"
    numrun = f"<w:r>{rpr()}<w:tab/><w:t xml:space=\"preserve\">({number})</w:t></w:r>"
    return (f"<w:p>{ppr(jc=None, before=120, after=120, tabs=[('center', TEXT_W // 2), ('right', TEXT_W)])}"
            f"{tab}{omath}{numrun}</w:p>")


# --------------------------------------------------------------------- tables
def cell(text, width, bold=False, align="left"):
    return (f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/></w:tcPr>'
            f"<w:p>{ppr(jc=align, after=0, line=240, size=18)}"
            f"{inline_runs(text, size=18, bold=bold)}</w:p></w:tc>")


def plain_len(t):
    t = re.sub(r"\[@[^\]]+\]", "[00]", t)
    return len(re.sub(r"[_^]\{([^}]*)\}", r"\1", t))


def col_widths(rows):
    """Each column gets room for its longest word, the rest is shared by mean text length."""
    n = len(rows[0])
    minw, weights = [], []
    for c in range(n):
        words = []
        for ri, r in enumerate(rows):
            for w in re.sub(r"[_^]\{([^}]*)\}", r"\1", r[c]).split():
                words.append(len(w) * (112 if ri == 0 else 100))
        minw.append(max(words, default=300) + 220)
        lens = [plain_len(r[c]) for r in rows[1:]] or [1]
        weights.append(max(1.0, sum(lens) / len(lens)))
    base = sum(minw)
    if base >= TABLE_W:
        w = [int(TABLE_W * m / base) for m in minw]
    else:
        spare = TABLE_W - base
        tot = sum(weights)
        w = [int(m + spare * x / tot) for m, x in zip(minw, weights)]
    w[-1] += TABLE_W - sum(w)
    return w


def table(rows, widths=None, num_cols=()):
    widths = widths or col_widths(rows)
    b = '<w:{0} w:color="bfbfbf" w:space="0" w:sz="4" w:val="single"/>'
    borders = "".join(b.format(x) for x in ("top", "left", "bottom", "right", "insideH", "insideV"))
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    xml = [f'<w:tbl><w:tblPr><w:tblW w:w="{TABLE_W}" w:type="dxa"/><w:jc w:val="center"/>'
           f"<w:tblBorders>{borders}</w:tblBorders><w:tblLayout w:type=\"fixed\"/>"
           '<w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar>'
           f'<w:tblLook w:val="04A0"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>']
    for ri, r in enumerate(rows):
        trpr = '<w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' if ri == 0 else '<w:trPr><w:cantSplit/></w:trPr>'
        cells = "".join(cell(t, widths[ci], bold=(ri == 0),
                             align=("center" if (ci in num_cols and ri > 0) else "left"))
                        for ci, t in enumerate(r))
        xml.append(f"<w:tr>{trpr}{cells}</w:tr>")
    xml.append("</w:tbl>")
    # an empty paragraph after a table keeps Word from merging adjacent tables
    return "".join(xml) + para("", after=0, size=20)


def pipe_rows(lines):
    rows = []
    for ln in lines:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
            continue
        rows.append(cells)
    return rows


# ---------------------------------------------------------- generated tables
def read(name):
    return list(csv.DictReader(open(OUTP / name, encoding="utf-8")))


SHORT = {"qwen3:30b-a3b-instruct-2507-q4_K_M": "qwen3:30b-a3b"}


def short(m):
    return SHORT.get(m, m)


def f(x, d=2):
    s = f"{float(x):.{d}f}"
    return s.replace("-", "−")


def ci(lo, hi, d=2, scale=1.0):
    a, b = float(lo) * scale, float(hi) * scale
    sep = " to " if min(a, b) < 0 else "–"
    return f"{f(a, d)}{sep}{f(b, d)}"


ATTR = read("p2_6_attributes.csv")
MODELS = [r["model"] for r in ATTR]


def price_fmt(x):
    v = f"{float(x):.3f}".rstrip("0")
    return v + "0" * max(0, 2 - len(v.split(".")[1]))


def t_models():
    pool = {r["ollama_tag"]: r for r in csv.DictReader(open(EXP / "p2_1_catalogue" / "candidate_pool.csv", encoding="utf-8"))}
    rows = [["Model", "Family", "Architecture", "Parameters, B (active / total)",
             "Quantisation", "Context (tokens)", "Output price, US$ per 1M tokens", "Thinking mode"]]
    for r in ATTR:
        m = r["model"]
        meta = json.load(open(EXP / "runs_gpu" / "p2" / m.replace(":", "_") / "meta.json"))
        a, t = float(r["active_B"]), float(r["total_B"])
        moe = abs(a - t) > 0.01
        params = f"{a:g} / {t:g}" if moe else f"{t:g}"
        ctx = f"{int(float(r['context']) / 1024)}K"
        think = "switched off" if meta.get("think_disabled") else "—"
        rows.append([short(m), pool[m]["family"], "MoE" if moe else "Dense", params,
                     meta["details"]["quantization_level"], ctx, price_fmt(r['price_out']), think])
    return table(rows, num_cols=(3, 4, 5, 6))


def t_coef():
    rows = [["Model", "R^{2}", "c_{p}, mJ per input token (95% CI)", "c_{d}, J per output token (95% CI)",
             "c_{x}, 10^{−5} J (95% CI)", "c_{d}/c_{p}", "Loaded idle, W"]]
    for r in read("p2_4_coefficients.csv"):
        rows.append([short(r["model"]), f"{float(r['r2']):.4f}",
                     f"{f(float(r['c_p']) * 1e3, 1)} ({ci(r['c_p_lo'], r['c_p_hi'], 1, 1e3)})",
                     f"{f(r['c_d'])} ({ci(r['c_d_lo'], r['c_d_hi'])})",
                     f"{f(float(r['c_x']) * 1e5, 1)} ({ci(r['c_x_lo'], r['c_x_hi'], 1, 1e5)})",
                     f"{float(r['cd_over_cp_at_mean']):.0f}", f"{float(r['idle_w']):.1f}"])
    return table(rows, num_cols=(1, 2, 3, 4, 5, 6))


def t_measured():
    mt = read("p2_5_model_task.csv")
    by = {}
    for r in mt:
        by.setdefault(r["model"], {})[r["task"]] = r
    pooled = sorted(MODELS, key=lambda m: float(by[m]["pooled"]["E_correct"]))
    front, best = set(), -1
    for m in pooled:
        a = float(by[m]["pooled"]["accuracy"])
        if a > best:
            front.add(m)
            best = a
    rows = [["Model", "Accuracy (pooled)", "GSM8K", "MMLU", "SQuAD", "MBPP",
             "Mean output tokens", "Energy per request, J", "Energy per correct answer, J"]]
    for m in pooled:
        p = by[m]["pooled"]
        rows.append([short(m) + (" *" if m in front else ""), f"{float(p['accuracy']):.3f}"] +
                    [f"{float(by[m][t]['accuracy']):.3f}" for t in ("gsm8k", "mmlu", "squad", "mbpp")] +
                    [f"{float(p['t_out_mean']):.0f}", f"{float(p['E_req']):.0f}", f"{float(p['E_correct']):.0f}"])
    return table(rows, num_cols=tuple(range(1, 9)))


def t_hyp():
    s = json.load(open(OUTP / "summary.json"))
    h = s["hypotheses"]
    pairs = read("p2_6_h4_pairs.csv")
    cnt = {}
    tot = {}
    for r in pairs:
        key = (r["size"], r["task"])
        tot[key] = tot.get(key, 0) + 1
        cnt[key] = cnt.get(key, 0) + (r["smaller_costs_more_sig"] == "True")
    act = [cnt[k] for k in cnt if k[0] == "active"]
    totl = [cnt[k] for k in cnt if k[0] == "total"]
    nact = sorted({tot[k] for k in tot if k[0] == "active"})
    ntot = sorted({tot[k] for k in tot if k[0] == "total"})
    assert (min(act), max(act), nact) == (9, 15, [87]), (act, nact)
    assert (min(totl), max(totl), ntot) == (23, 32, [89]), (totl, ntot)
    pol = {r["policy"]: r for r in read("p2_7_policies.csv")}
    d = pol["dgmes"]
    yes = lambda b: "Supported" if b else "Not supported"
    ml = {r["hypothesis"]: r for r in csv.DictReader(open(OUTP9 / "model_level.csv", encoding="utf-8"))}
    def mlv(k, perm=True):
        r = ml[k]
        txt = f"Models resampled: {ci(r['model_boot_lo'], r['model_boot_hi'])}"
        if perm:
            p = float(r["perm_p_one_sided"])
            txt += "; permutation p " + ("< 0.001" if p < 0.001 else f"= {f(p)}")
        return txt
    assert abs(float(ml["H1"]["perm_p_one_sided"]) - 0.17) < 0.01, ml["H1"]
    na = "Across models by construction"
    rows = [["Hypothesis", "Measurement level: estimate (item-bootstrap 95% CI)", "Model level (exploratory)",
             "Preregistered rule", "Result"],
            ["H1 catalogue score vs −E_{correct}", f"τ = {f(h['H1']['tau'])} ({ci(*h['H1']['ci'])})", mlv("H1"),
             "CI lower bound > 0",
             "Rule met: weak association for this pool. Not established across models"],
            ["H1b measured composite vs −E_{correct}", f"τ = {f(h['H1b']['tau'])} ({ci(*h['H1b']['ci'])})", mlv("H1b"),
             "CI lower bound > 0", yes(h["H1b"]["supported"]) + " at both levels"],
            ["H2 output price vs c_{d}", f"ρ = {f(h['H2']['rho'])}; one-sided p = {f(h['H2']['p_one_sided'])} (Holm {f(s['holm']['H2'])})",
             na, "p < 0.05", yes(h["H2"]["supported"])],
            ["H3 rank by c_{d} vs rank by E_{correct}", f"τ = {f(h['H3']['tau'])} ({ci(*h['H3']['ci'])})",
             mlv("H3", perm=False), "CI upper bound < 0.8",
             "Rule met for this pool. Model-level interval includes 0.8"],
            ["H4a active parameters vs c_{d}", f"ρ = {f(h['H4']['rho_active_cd'])}; one-sided p < 0.001 (Holm < 0.001)",
             na, "p < 0.05", "Supported"],
            ["H4b smaller model costs more per correct answer",
             f"Significant reversed pairs in {h['H4']['tasks_with_reversed_pair']} of 4 tasks "
             f"({min(act)}–{max(act)} of {nact[0]} pairs per task by active size)", "—",
             "≥ 2 of 4 tasks", yes(h["H4"]["supported"])],
            ["H5 cascade break-even sign", f"Sign correct in {h['H5']['tasks_sign_correct']} of 4 tasks", "—",
             "≥ 3 of 4 tasks", yes(h["H5"]["supported"])],
            ["H6 task-aware policy within guard; DGMES not better",
             f"Task policy: saving {f(h['H6']['task_policy_saving'] * 100, 1)}% ({ci(*h['H6']['task_policy_ci'], 1, 100)}), "
             f"Δ accuracy {f(pol['task_smallest_adequate']['d_acc_pp'])} pp ({ci(pol['task_smallest_adequate']['d_acc_lo'], pol['task_smallest_adequate']['d_acc_hi'])}); "
             f"DGMES saving {f(float(d['saving_vs_large']) * 100, 1)}%", "—",
             "Saving CI > 0, accuracy lower bound > −5 pp, DGMES saving not larger",
             yes(h["H6"]["supported"]) + " (guard missed; DGMES saved more by losing accuracy)"]]
    return table(rows, widths=[1750, 2350, 2000, 1500, 2136])


def t_mcdm():
    rows_in = {r["set"]: r for r in csv.DictReader(open(OUTP9 / "sets_summary.csv", encoding="utf-8"))}
    label = {"catalogue": ("Validation", "Catalogue: price, context"),
             "operational": ("Validation", "Operational: accuracy, speed, latency, context"),
             "operational_price": ("Validation", "Operational + price"),
             "timing_only": ("Decomposition", "Speed, latency only"),
             "accuracy_context": ("Decomposition", "Accuracy, context only"),
             "full_six": ("Decision analysis", "Six criteria including E_{correct} (preregistered)"),
             "outcome_pair": ("Decision analysis", "E_{correct}, accuracy")}
    def winners(r):
        cnt = {}
        for part in r["winners"].split("; "):
            w = short(part.split("=", 1)[1])
            cnt[w] = cnt.get(w, 0) + 1
        return "; ".join(f"{w} ×{n}" if n > 1 else w for w, n in sorted(cnt.items(), key=lambda kv: -kv[1]))
    def pct(lo, hi):
        a, b = round(float(lo) * 100), round(float(hi) * 100)
        return f"{a}%" if a == b else f"{a}–{b}%"
    def pr(lo, hi):
        lo, hi = float(lo), float(hi)
        fmt = lambda p: "< 0.001" if p < 0.001 else f"{p:.3f}".rstrip("0").rstrip(".") if p < 0.01 else f"{p:.2f}"
        return fmt(lo) if fmt(lo) == fmt(hi) else f"{fmt(lo)}–{fmt(hi)}"
    out = [["Question", "Criteria", "Winners of five methods (equal weights)", "τ between methods",
            "Pareto-front model ranked first (share of weightings)", "τ with −E_{correct} (model-level p)"]]
    for k in ["catalogue", "operational", "operational_price", "timing_only", "accuracy_context", "full_six", "outcome_pair"]:
        r = rows_in[k]
        energy_in = r["energy_is_input"] == "True"
        ext = "n/a (energy is an input)" if energy_in else \
            f"{ci(r['ext_tau_min'], r['ext_tau_max'])} ({pr(r['ext_p_min'], r['ext_p_max'])})"
        out.append([label[k][0], label[k][1], winners(r), ci(r["tau_methods_min"], r["tau_methods_max"]),
                    pct(r["share_first_on_pareto_min"], r["share_first_on_pareto_max"]), ext])
    return table(out, widths=[1300, 2000, 2050, 1100, 1550, 1736])


def t_policies():
    s = json.load(open(OUTP / "summary.json"))
    ch = s["policy_choices"]
    names = [("always_large", "Always-large", ch["always_large"]),
             ("always_small", "Always-small", ch["always_small"]),
             ("catalogue_gmes", "Catalogue-GMES", ch["catalogue_gmes"]),
             ("dgmes", "DGMES (prompt-keyword weights)",
              "; ".join(f"{short(k)} ({v})" for k, v in ch["dgmes_pick_counts"].items())),
             ("task_smallest_adequate", "Task-aware smallest-adequate",
              "qwen3:30b-a3b (GSM8K, SQuAD, MBPP); gemma4:26b (MMLU)"),
             ("cascade", "Agreement cascade (preregistered)", "Per task; large model gemma4:26b"),
             ("cascade_two_cheapest_exploratory", "Cascade of two cheapest (exploratory)", "Per task; large model gemma4:26b"),
             ("oracle", "Oracle (bound only)", "Cheapest correct model per item")]
    assert ch["task_pick"] == {"gsm8k": "qwen3:30b-a3b-instruct-2507-q4_K_M", "mmlu": "gemma4:26b",
                               "squad": "qwen3:30b-a3b-instruct-2507-q4_K_M", "mbpp": "qwen3:30b-a3b-instruct-2507-q4_K_M"}
    pol = {r["policy"]: r for r in read("p2_7_policies.csv")}
    rows = [["Policy", "Model(s) used", "Energy per item, J", "Saving vs always-large, % (95% CI)",
             "Accuracy", "Δ accuracy, pp (95% CI)", "Guard passed"]]
    for key, name, models in names:
        r = pol[key]
        if key == "always_large":
            sav, dacc, guard = "0 (reference)", "0 (reference)", "—"
        elif key == "catalogue_gmes":
            sav, dacc, guard = "0 (same model)", "0 (same model)", "—"
        else:
            sav = f"{f(float(r['saving_vs_large']) * 100, 1)} ({ci(r['saving_lo'], r['saving_hi'], 1, 100)})"
            dacc = f"{f(r['d_acc_pp'])} ({ci(r['d_acc_lo'], r['d_acc_hi'])})"
            guard = "Yes" if r["guard_pass"] == "True" else "No"
            if key == "oracle":
                guard = "—"
        rows.append([name, models, f"{float(r['energy_J_per_item']):.0f}", sav,
                     f"{float(r['accuracy']):.3f}", dacc, guard])
    return table(rows, widths=[1850, 2150, 950, 1550, 1050, 1450, 736], num_cols=(2, 3, 4, 5, 6))


GEN = {"models": t_models, "coef": t_coef, "measured": t_measured, "hyp": t_hyp, "policies": t_policies,
       "mcdm": t_mcdm}

# -------------------------------------------------------------------- figures
FIG_RELS = []


def png_size(path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    w, h = struct.unpack(">II", head[16:24])
    return w, h


def figure(fname, width_cm):
    path = FIGS / fname
    w, h = png_size(path)
    cx = int(width_cm * 360000)
    cy = int(cx * h / w)
    idx = len(FIG_RELS) + 1
    rid = f"rIdFig{idx}"
    FIG_RELS.append((rid, fname))
    pic = (f'<w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
           f'<wp:effectExtent l="0" t="0" r="0" b="0"/><wp:docPr id="{100 + idx}" name="Figure {idx}"/>'
           '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
           '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
           f'<pic:nvPicPr><pic:cNvPr id="{100 + idx}" name="{fname}"/><pic:cNvPicPr/></pic:nvPicPr>'
           f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
           f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
           '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
           '</wp:inline></w:drawing>')
    return f"<w:p>{ppr(jc='center', before=240, after=0, keep_next=True)}<w:r>{rpr()}{pic}</w:r></w:p>"


# ---------------------------------------------------------------- front matter
AUTHORS = [("Devesh Kumar Gola", "deveshkumar8423gola@gmail.com"),
           ("Kumkum Mishra", "kumkummishra892004@gmail.com"),
           ("Himanshu Dhaka", "himanshudhaka05@gmail.com"),
           ("Kapil Kumar", "kapilbansal240@gmail.com")]
TITLE = ("Do Efficiency Scores Pick Efficient Language Models? Measured Energy per Correct Answer "
         "of 14 Open Models and the Limits of Catalogue-Based Selection")
CONTRIB = [("Devesh Kumar Gola", "Conceptualization, methodology, software, GPU experiments, formal analysis, "
                                 "visualization, and writing of the original draft."),
           ("Kumkum Mishra", "Methodology, validation, and manuscript review and editing."),
           ("Himanshu Dhaka", "Data curation, validation, visualization, and manuscript review."),
           ("Kapil Kumar", "Supervision, research guidance, and manuscript review and editing.")]
DECL = [
    ("Acknowledgements:", "The authors would like to thank the Department of SSCSE, Sharda University, for "
                          "providing the academic support and resources required to conduct this research."),
    ("Funding:", "This research received no specific grant from any funding agency in the public, commercial, "
                 "or not-for-profit sectors."),
    ("Data Availability Statement:", "All materials needed to check and reproduce the results are provided to "
     "reviewers as a supplementary file, Paper2_reproducibility_bundle.zip, whose SHA-256 checksum is listed in the "
     "supplementary material. The bundle contains the preregistration and the SHA-256 hashes of every frozen file, "
     "the public catalogue snapshot with its raw responses, the benchmark items and grading code, the measurement "
     "scripts, the per-request energy measurements and graded outputs for all 14 models, the frozen analysis script "
     "and the exploratory analysis scripts added in revision, and all analysis outputs; running the analysis scripts "
     "on the bundle reproduces every table and figure. The bundle will be deposited in a public repository with a "
     "persistent identifier on acceptance."),
    ("Author Contributions", None),
    ("Conflict of Interest:", "The authors declare that they have no conflicts of interest related to this work."),
    ("Use of Generative AI Tools:", "Generative AI tools were used to assist with analysis code and language "
     "editing. The authors designed the study, ran and checked all experiments and analyses, reviewed every "
     "part of the text, and take full responsibility for the content."),
]


def front_matter():
    x = [para(run(TITLE, size=32, bold=True), after=0, line=240, size=32, bold=True)]
    for i, (name, _) in enumerate(AUTHORS, 1):
        x.append(para(run(name, size=None) + run(str(i), size=None, vert="superscript"),
                      after=0, line=240, size=None))
    x.append(para(run("Department of CSE, Sharda University, Greater Noida", size=None) +
                  run("1,2,3,4", size=None, vert="superscript"), after=0, line=240, size=None))
    x.append(para("", after=0, size=None))
    emails = "\n" + "\n".join(f"{n}: {e}" for n, e in AUTHORS)
    x.append(para(run("Email:", size=None, bold=True) + run(emails, size=None), jc=None, size=None))
    x.append(para(run("Corresponding author:", size=None, bold=True) + run(" Kapil Kumar\n", size=None) +
                  run("Email:", size=None, bold=True) + run(" kapilbansal240@gmail.com", size=None),
                  jc=None, size=None))
    for head, body in DECL:
        x.append(para(run(head, size=None, bold=True), jc=None, size=None, bold=True))
        if body is None:
            r = []
            for i, (n, c) in enumerate(CONTRIB):
                r.append(run(n + ":", size=None, bold=True))
                r.append(run(" " + c + ("\n" if i < len(CONTRIB) - 1 else ""), size=None))
            x.append(para("".join(r), jc=None, size=None))
        else:
            x.append(para(run(body, size=None), jc=None, size=None))
    x.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
    return x


# -------------------------------------------------------------------- body
def body_from_markdown(md):
    lines = md.splitlines()
    x = [para(run("Abstract-", bold=True), before=240, bold=True)]
    i = 0
    pending_caption = None
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln:
            i += 1
            continue
        if ln.startswith("@ABSTRACT "):
            label = ln.split(" ", 1)[1].strip()
            text = lines[i + 1].strip()
            x.append(para(run(label + ":", bold=True) + run("\n") + inline_runs(text), before=240))
            i += 2
            continue
        if ln.startswith("@KEYWORDS "):
            x.append(para(run("Keywords:", bold=True) + run("\n") + inline_runs(ln.split(" ", 1)[1]), before=240))
            i += 1
            continue
        if ln.startswith("@DECLARATIONS"):
            i += 1
            continue
        if ln.startswith("## "):
            x.append(para(inline_runs(ln[3:], bold=True), before=240, bold=True, keep_next=True))
            i += 1
            continue
        if ln.startswith("# "):
            x.append(para(inline_runs(ln[2:], bold=True), before=240, bold=True, keep_next=True))
            i += 1
            continue
        if ln.startswith("CAPTION "):
            cap = ln[len("CAPTION "):]
            if cap.startswith("Table"):
                x.append(para(inline_runs(cap, bold=True), jc="center", before=240, after=120,
                              bold=True, keep_next=True))
            else:
                x.append(para(inline_runs(cap, bold=True), jc="center", before=120, after=240, bold=True))
            i += 1
            continue
        if ln.startswith("[[TABLE:"):
            x.append(GEN[ln[8:-2]]())
            i += 1
            continue
        if ln.startswith("[[FIG:"):
            fname, w = ln[6:-2].split("|")
            x.append(figure(fname, float(w)))
            i += 1
            continue
        if ln.startswith("|"):
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                block.append(lines[i])
                i += 1
            x.append(table(pipe_rows(block)))
            continue
        if ln.startswith("$$"):
            m = re.match(r"\$\$(.*)\$\$\s*\((\d+)\)", ln)
            x.append(equation(m.group(1).strip(), m.group(2)))
            i += 1
            continue
        x.append(para(inline_runs(ln), before=240))
        i += 1
    return x


def references():
    x = [para("", line=240, bold=True),
         para(run("REFERENCES", bold=True), line=240, bold=True, keep_next=True)]
    unused = [k for k in REFS if k not in CITE_ORDER]
    if unused:
        print("WARNING: references never cited:", unused)
    for n, k in enumerate(CITE_ORDER, 1):
        x.append(para(run(f"[{n}] {REFS[k]}"), line=240))
    return x


# -------------------------------------------------------------------- package
def main():
    md = (HERE / "manuscript.md").read_text(encoding="utf-8")
    tpl = zipfile.ZipFile(TEMPLATE)
    doc_xml = tpl.read("word/document.xml").decode("utf-8")
    root_open = doc_xml[:doc_xml.index("<w:body>")]
    sect = doc_xml[doc_xml.rindex("<w:sectPr"):doc_xml.rindex("</w:body>")]
    if "w:gutter" not in sect:
        sect = sect.replace('w:footer="708"/>', 'w:footer="708" w:gutter="0"/>')

    parts = front_matter() + body_from_markdown(md) + references()
    new_doc = root_open + "<w:body>" + "".join(parts) + sect + "</w:body></w:document>"

    rels = tpl.read("word/_rels/document.xml.rels").decode("utf-8")
    # drop the old figures and DOI hyperlinks, keep theme/settings/styles/header/footer etc.
    rels = re.sub(r'<Relationship Id="[^"]+" Type="[^"]+/(image|hyperlink)"[^>]*/>', "", rels)
    add = "".join(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                  f'relationships/image" Target="media/{fn}"/>' for rid, fn in FIG_RELS)
    rels = rels.replace("</Relationships>", add + "</Relationships>")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for item in tpl.infolist():
            n = item.filename
            if n.endswith("/") or n.startswith("word/media/"):
                continue
            if n == "word/document.xml":
                z.writestr(n, new_doc)
            elif n == "word/_rels/document.xml.rels":
                z.writestr(n, rels)
            else:
                z.writestr(item, tpl.read(n))
        for _, fn in FIG_RELS:
            z.write(FIGS / fn, f"word/media/{fn}")
    words = len(re.sub(r"[@#|\[\]]", " ", md).split())
    print(f"wrote {OUT}  ({len(CITE_ORDER)} references, {len(FIG_RELS)} figures, ~{words} words in source)")


if __name__ == "__main__":
    main()
