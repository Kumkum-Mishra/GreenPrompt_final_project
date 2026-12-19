"""Graders for the P2-5 benchmark. Identical for every model.

gsm8k : number after the last "Answer:" (fallback: last number in the response); correct if equal to gold.
mmlu  : letter after the last "Answer:" (fallback: last standalone A-D); correct if equal to gold.
squad : text after the last "Answer:" (fallback: last non-empty line); SQuAD token F1 against every gold answer;
        correct if max F1 >= 0.5 (EM also reported).
mbpp  : last ```python (or ```) block (fallback: whole response); executed with the task's imports and ALL its
        asserts in a separate isolated Python process (-I, empty temp dir, 10 s timeout); correct if exit code 0.
        Run this only on the disposable GPU instance, never on a personal machine.
"""
from __future__ import annotations

import json
import re
import string
import subprocess
import sys
import tempfile
from collections import Counter

ANS = re.compile(r"answer\s*[:：]\s*(.*)", re.I)
NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?|-?\.\d+")


def final_segment(text: str) -> tuple[str, bool]:
    hits = ANS.findall(text or "")
    if hits:
        return hits[-1].strip(), True
    lines = [x.strip() for x in (text or "").splitlines() if x.strip()]
    return (lines[-1] if lines else ""), False


def clean(s: str) -> str:
    return re.sub(r"[*_`$\\]|\\boxed\{|\}", "", s).strip()


def grade_gsm8k(resp: str, gold: str) -> dict:
    seg, fmt = final_segment(resp)
    nums = NUM.findall(clean(seg)) or NUM.findall(clean(resp or ""))
    pred = nums[-1].replace(",", "") if nums else ""
    try:
        ok = abs(float(pred) - float(gold)) < 1e-6
    except ValueError:
        ok = False
    return {"pred": pred, "correct": ok, "format_ok": fmt}


def grade_mmlu(resp: str, gold: str) -> dict:
    seg, fmt = final_segment(resp)
    m = re.search(r"\b([ABCD])\b", clean(seg))
    if not m:
        allm = re.findall(r"(?:^|[\s(\[])([ABCD])(?:[\s).:\]]|$)", clean(resp or ""))
        pred = allm[-1] if allm else ""
    else:
        pred = m.group(1)
    return {"pred": pred, "correct": pred == gold, "format_ok": fmt}


def _norm(s: str) -> str:
    s = s.lower()
    s = "".join(ch for ch in s if ch not in set(string.punctuation))
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def _f1(pred: str, gold: str) -> float:
    p, g = _norm(pred).split(), _norm(gold).split()
    common = Counter(p) & Counter(g)
    same = sum(common.values())
    if same == 0:
        return 0.0
    prec, rec = same / len(p), same / len(g)
    return 2 * prec * rec / (prec + rec)


def grade_squad(resp: str, gold: str) -> dict:
    seg, fmt = final_segment(resp)
    pred = clean(seg).strip().strip('"').strip("'").rstrip(".")
    golds = json.loads(gold)
    f1 = max(_f1(pred, g) for g in golds)
    em = any(_norm(pred) == _norm(g) for g in golds)
    return {"pred": pred, "correct": f1 >= 0.5, "f1": round(f1, 4), "em": em, "format_ok": fmt}


CODE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.S | re.I)


def extract_code(resp: str) -> tuple[str, bool]:
    blocks = CODE.findall(resp or "")
    if blocks:
        return blocks[-1], True
    return resp or "", False


def grade_mbpp(resp: str, gold: str, timeout: float = 10.0) -> dict:
    spec = json.loads(gold)
    code, fmt = extract_code(resp)
    prog = "\n".join(spec.get("imports", [])) + "\n" + code + "\n\n" + "\n".join(spec["tests"]) + "\n"
    with tempfile.TemporaryDirectory() as d:
        try:
            r = subprocess.run([sys.executable, "-I", "-c", prog], cwd=d, capture_output=True, timeout=timeout,
                               stdin=subprocess.DEVNULL)
            ok, err = r.returncode == 0, r.stderr.decode(errors="replace")[-300:]
        except subprocess.TimeoutExpired:
            ok, err = False, "timeout"
    return {"pred": code[:2000], "correct": ok, "format_ok": fmt, "error": "" if ok else err}


GRADERS = {"gsm8k": grade_gsm8k, "mmlu": grade_mmlu, "squad": grade_squad, "mbpp": grade_mbpp}


def grade(task: str, resp: str, gold: str) -> dict:
    return GRADERS[task](resp, gold)
