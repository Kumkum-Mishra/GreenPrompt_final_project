"""Label mapping from dataset strings to carbon-weight keys."""

from __future__ import annotations

PROMPT_TYPE_MAP: dict[str, str] = {
    "zero-shot": "Zero-shot",
    "one-shot": "One-shot",
    "few-shot": "Few-shot",
    "chain-of-thought": "Chain of Thought",
    "role-prompting": "Role Prompting",
    "persona-prompting": "Persona Prompting",
    "tree-of-thought": "Tree of Thought",
    "react": "ReAct",
    "structured-prompt": "Structured Prompt",
    # Smaller "other technique" buckets in the dataset → Other weight (1.00)
    "instruction-prompting": "Other",
    "self-consistency": "Other",
    "least-to-most": "Other",
    "generated-knowledge": "Other",
    "meta-prompting": "Other",
    "plan-and-solve": "Other",
    "self-ask": "Other",
    "analogical-prompting": "Other",
    "contrastive-prompting": "Other",
    "emotional-prompting": "Other",
}

TASK_TYPE_MAP: dict[str, str] = {
    "Question Answering (QA)": "Question Answering",
    "Text Generation": "Writing",
    "Summarization": "Summarization",
    "Translation": "Translation",
    "Reasoning / Problem Solving": "Reasoning",
    "Code Generation": "Coding",
    "Classification": "General",
    "Information Extraction": "General",
    "Creative Writing": "Writing",
    "Dialogue / Conversational AI": "Writing",
}


def map_prompt_type(raw: str) -> str:
    key = str(raw).strip()
    mapped = PROMPT_TYPE_MAP.get(key) or PROMPT_TYPE_MAP.get(key.lower())
    if mapped is None:
        return "Other"
    return mapped


def map_task_type(raw: str) -> str:
    key = str(raw).strip()
    return TASK_TYPE_MAP.get(key, "General")
