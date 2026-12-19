"""P2-5 preparation (local, no GPU): freeze the task items, prompts and gold answers for the model benchmark.

Tasks (200 items each, seed 42; any question used in Paper 1 E4 is excluded):
  gsm8k  openai/gsm8k main test           math word problems, graded by the final number
  mmlu   cais/mmlu all test               4-option multiple choice, graded by the final letter
  squad  rajpurkar/squad v1.1 validation  reading comprehension (passage given), graded by token F1 >= 0.5
  mbpp   google-research-datasets/mbpp sanitized test   Python function, graded by running all its asserts
Every prompt asks for the final answer on the last line in a fixed format, so the answer can be extracted the same
way for every model, while each model stays free to reason at the length it chooses (verbosity is an outcome).

Output: experiments/paper2_restructure/gpu/items/items.csv (+ items_meta.json with SHA-256)
Usage (repo root): .venv/bin/python experiments/paper2_restructure/gpu/p2_prepare.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
from datasets import load_dataset

HERE = Path(__file__).resolve().parent
OUT = HERE / "items"
OUT.mkdir(exist_ok=True)
ROOT = HERE.parents[2]
SEED, N = 42, 200
P1 = pd.read_csv(ROOT / "experiments/paper1_round3/runs_gpu/e4/e4_items.csv")
P1_Q = set(P1.question.str.strip())

NPRED = {"gsm8k": 1024, "mmlu": 512, "squad": 256, "mbpp": 768}

T_GSM = ("Solve the following math problem.\n\n{q}\n\n"
         "Give the final answer on the last line in the form \"Answer: <number>\".")
T_MMLU = ("Answer the following multiple-choice question.\n\n{q}\n\nA. {a}\nB. {b}\nC. {c}\nD. {d}\n\n"
          "Give the final answer on the last line in the form \"Answer: <letter>\".")
T_SQUAD = ("Read the passage and answer the question.\n\nPassage: {ctx}\n\nQuestion: {q}\n\n"
           "Give the final answer on the last line in the form \"Answer: <short answer from the passage>\".")
T_MBPP = ("Write a Python function for the following task.\n\n{q}\n\nYour code should pass this test:\n{t}\n\n"
          "Return the complete function in a single ```python code block.")


def main() -> None:
    rows = []
    g = load_dataset("openai/gsm8k", "main", split="test").to_pandas()
    g = g[~g.question.str.strip().isin(P1_Q)].sample(N, random_state=SEED)
    for i, r in g.iterrows():
        gold = r.answer.split("####")[-1].strip().replace(",", "")
        rows.append({"item": f"gsm8k_{i:04d}", "task": "gsm8k", "prompt": T_GSM.format(q=r.question.strip()),
                     "gold": gold, "extra": ""})

    m = load_dataset("cais/mmlu", "all", split="test").to_pandas()
    m = m.sample(N, random_state=SEED)
    for i, r in m.iterrows():
        c = list(r.choices)
        rows.append({"item": f"mmlu_{i:05d}", "task": "mmlu",
                     "prompt": T_MMLU.format(q=r.question.strip(), a=c[0], b=c[1], c=c[2], d=c[3]),
                     "gold": "ABCD"[int(r.answer)], "extra": r.subject})

    s = load_dataset("rajpurkar/squad", split="validation").to_pandas()
    s = s[~s.question.str.strip().isin(P1_Q)].drop_duplicates("question")
    s = s.sample(frac=1, random_state=SEED).groupby("title", group_keys=False).head(5).head(N)
    for _, r in s.iterrows():
        rows.append({"item": f"squad_{r.id}", "task": "squad",
                     "prompt": T_SQUAD.format(ctx=r.context.strip(), q=r.question.strip()),
                     "gold": json.dumps(sorted(set(r.answers["text"]))), "extra": r.title})

    b = load_dataset("google-research-datasets/mbpp", "sanitized", split="test").to_pandas()
    b = b.sample(N, random_state=SEED)
    for _, r in b.iterrows():
        tests = list(r.test_list)
        rows.append({"item": f"mbpp_{int(r.task_id):04d}", "task": "mbpp",
                     "prompt": T_MBPP.format(q=r.prompt.strip(), t=tests[0]),
                     "gold": json.dumps({"tests": tests, "imports": list(r.test_imports)}), "extra": ""})

    items = pd.DataFrame(rows)
    items["num_predict"] = items.task.map(NPRED)
    assert items.item.is_unique and (items.groupby("task").size() == N).all(), items.groupby("task").size()
    path = OUT / "items.csv"
    items.to_csv(path, index=False)
    meta = {"n_per_task": N, "seed": SEED, "num_predict": NPRED, "templates": {
        "gsm8k": T_GSM, "mmlu": T_MMLU, "squad": T_SQUAD, "mbpp": T_MBPP},
        "excluded_paper1_questions": len(P1_Q), "squad_articles": int(s.title.nunique()),
        "items_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    (OUT / "items_meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps({k: v for k, v in meta.items() if k != "templates"}, indent=2))


if __name__ == "__main__":
    main()
