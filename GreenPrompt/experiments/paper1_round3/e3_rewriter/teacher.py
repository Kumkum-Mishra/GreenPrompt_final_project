"""E3 step 2: teacher compressions with Qwen2.5-14B-Instruct (AWQ) under vLLM, greedy decoding.

Runs in /root/vllm_env. Input pool.csv, output teacher.csv (id, teacher_raw, finish_reason).
The teacher is a different model family from the two measured target models (Llama 3.2, Mistral).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from vllm import LLM, SamplingParams

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "/root/work/e3")
MODEL = "Qwen/Qwen2.5-14B-Instruct-AWQ"

SYSTEM = """You rewrite prompts that people send to an AI assistant so that they are shorter but ask for exactly the same thing.
Rules:
1. Keep every requirement, constraint, question, name, number, date, unit, format request, and role or tone request.
2. Copy verbatim any code, data, quoted text, lists of items, URLs, and passages the user supplies.
3. Remove only greetings, thanks, politeness, filler, hedging, repetition, and background that the task does not need.
4. Do not answer the prompt. Do not add new instructions, constraints, or details.
5. Keep the same language and the same grammatical person.
6. If the prompt is already concise, return it unchanged.
Output only the rewritten prompt, with no quotes, labels, or comments."""

SHOTS = [
    ("Hi there! I was wondering if you could possibly help me out with something. I'm trying to understand how "
     "photosynthesis works, but I'm not a science person at all, so could you please explain it in really simple "
     "terms, maybe like you would to a 10-year-old? Thanks so much in advance!",
     "Explain how photosynthesis works in simple terms, as you would to a 10-year-old."),
    ("What is the boiling point of water at sea level in Celsius?",
     "What is the boiling point of water at sea level in Celsius?"),
    ("Hey, so I wrote this Python function and it keeps giving me the wrong answer and I honestly have no idea why, "
     "I've been staring at it for hours. Could you take a look and tell me what's wrong?\n\ndef avg(xs):\n    return sum(xs) / len(xs) + 1",
     "Find the bug in this Python function:\n\ndef avg(xs):\n    return sum(xs) / len(xs) + 1"),
]


def messages(text: str) -> list[dict]:
    m = [{"role": "system", "content": SYSTEM}]
    for a, b in SHOTS:
        m += [{"role": "user", "content": f"Prompt to rewrite:\n{a}"}, {"role": "assistant", "content": b}]
    m.append({"role": "user", "content": f"Prompt to rewrite:\n{text}"})
    return m


def main() -> None:
    pool = pd.read_csv(OUT / "pool.csv")
    llm = LLM(model=MODEL, max_model_len=4096, gpu_memory_utilization=0.85, seed=42)
    tok = llm.get_tokenizer()
    params = []
    for t in pool.text:
        n = len(tok.encode(t))
        params.append(SamplingParams(temperature=0.0, max_tokens=min(1024, int(n * 1.2) + 32), seed=42))
    outs = llm.chat([messages(t) for t in pool.text], params, use_tqdm=True)
    pool["teacher_raw"] = [o.outputs[0].text for o in outs]
    pool["finish_reason"] = [o.outputs[0].finish_reason for o in outs]
    pool[["id", "teacher_raw", "finish_reason"]].to_csv(OUT / "teacher.csv", index=False)
    print(pool.finish_reason.value_counts())


if __name__ == "__main__":
    main()
