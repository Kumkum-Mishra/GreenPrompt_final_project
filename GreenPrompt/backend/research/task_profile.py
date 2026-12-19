"""Map a prompt to the closest measured task profile.

Profiles and the benchmark that was measured for them (Paper 2):
    maths     -> GSM8K   (word problems, arithmetic, equations)
    knowledge -> MMLU    (factual / multiple-choice questions)
    reading   -> SQuAD   (answer or extract from a supplied passage)
    code      -> MBPP    (write or fix code)
    open      -> none    (writing, summaries, translation, explanation: not measured)
    image     -> none    (image generation or vision: no measured model)

Scores are additive over matched signals, so one stray keyword does not
decide the task (the old classifier returned the first rule that matched).
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

BENCHMARK_FOR = {"maths": "gsm8k", "knowledge": "mmlu", "reading": "squad", "code": "mbpp"}

PROFILE_LABELS = {
    "maths": "Maths and arithmetic",
    "knowledge": "Knowledge question",
    "reading": "Reading a supplied text",
    "code": "Programming",
    "open": "Open-ended writing",
    "image": "Image generation or vision",
}

_NUM = r"\d+(?:[.,]\d+)?"

# (profile, weight, pattern, human-readable signal)
_SIGNALS: list[tuple[str, float, str, str]] = [
    # image
    ("image", 3, r"\b(generate|create|draw|make|design|render|paint)\b[^.?!]{0,40}\b(image|picture|photo|illustration|logo|drawing|artwork|poster|icon)s?\b", "asks to create an image"),
    ("image", 3, r"\b(this|the|attached|my)\s+(image|photo|picture|screenshot|diagram|chart)\b", "refers to an attached image"),
    ("image", 2, r"\b(in|from)\s+(this|the)\s+(photo|picture|image)\b", "asks about a photo"),
    ("image", 1, r"\b(photo(realistic)?|4k|watercolou?r|oil painting|digital art)\b", "image style words"),
    # code
    ("code", 3, r"```", "contains a code block"),
    ("code", 2, r"\b(python|javascript|typescript|java|c\+\+|c#|rust|golang|go lang|sql|bash|html|css|kotlin|swift|php|ruby)\b", "names a programming language"),
    ("code", 2, r"\b(function|method|class|script|program|regex|api|endpoint|unit test|compile|runtime error|stack trace|bug|refactor|algorithm)\b", "programming terms"),
    ("code", 2, r"\b(def|return|import|const|let|var|public static|#include)\b\s*\w", "code syntax"),
    ("code", 1, r"\b(implement|debug|code)\b", "asks to implement or debug"),
    # maths
    ("maths", 3, rf"{_NUM}\s*[x×*/÷+\-^]\s*{_NUM}", "arithmetic expression"),
    ("maths", 3, rf"\b{_NUM}\s*[a-z]\s*[+\-]\s*{_NUM}\s*=", "algebraic equation"),
    ("maths", 2, rf"{_NUM}\s+(times|plus|minus|divided by|multiplied by|over|to the power of)\s+{_NUM}", "arithmetic in words"),
    ("maths", 2, r"\b(solve|equation|calculate|compute|derivative|integral|probability|percent(age)?|average|mean|median|sum of|product of|square root|factori[sz]e|simplify)\b", "maths verbs"),
    ("maths", 1, rf"\bhow (many|much)\b[^?]*{_NUM}|{_NUM}[^?]*\bhow (many|much)\b", "quantity question with numbers"),
    ("maths", 1, r"%|\$\s?\d", "percent or money"),
    # reading
    ("reading", 3, r"\b(passage|context|the (text|article|document|paragraph|email|report) (below|above))\b", "refers to a supplied text"),
    ("reading", 2, r"\b(according to|based on) (the|this) (text|passage|article|document|context|paragraph)\b", "answer from the text"),
    ("reading", 2, r"\b(extract|find|identify|quote|pull out)\b[^.?!]{0,40}\b(from|in) (the|this) (text|passage|article|document|email|paragraph)\b", "extraction from a text"),
    ("reading", 1, r":\s*\n", "prompt contains an attached block"),
    # knowledge
    ("knowledge", 3, r"(^|\n)\s*\(?[A-D][.)]\s+\S+.*\n\s*\(?[B-D][.)]\s+\S+", "multiple-choice options"),
    ("knowledge", 2, r"\bwhich of the following\b", "multiple-choice phrasing"),
    ("knowledge", 1, r"^\s*(what|who|when|where|which)\s+(is|are|was|were|did|does)\b", "short factual question"),
    ("knowledge", 1, r"\b(capital of|who (invented|discovered|wrote)|in what year|define)\b", "factual lookup"),
    # open-ended
    ("open", 2, r"\b(write|draft|compose)\b[^.?!]{0,30}\b(essay|story|poem|email|letter|blog|post|article|speech|cover letter|report|summary)\b", "asks for a piece of writing"),
    ("open", 2, r"\b(summari[sz]e|summary|tl;?dr|translate|paraphrase|rewrite)\b", "summary, translation or rewrite"),
    ("open", 1, r"\b(explain|describe|discuss|compare|brainstorm|suggest|list|outline|elaborate)\b", "explanation or list"),
]

_LONG = re.compile(r"\b(in detail|detailed|comprehensive|thorough|step[- ]by[- ]step|essay|long|elaborate)\b", re.I)
_SHORT = re.compile(r"\b(one word|single word|yes or no|one sentence|briefly|short answer|just the (answer|number|letter))\b", re.I)
_WORDS = re.compile(r"\b(\d{2,4})\s*(?:-|to)?\s*(?:\d{2,4}\s*)?words?\b", re.I)
_SENTENCES = re.compile(r"\b(\d{1,2}|one|two|three|four|five)\s+sentences?\b", re.I)
_WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


@dataclass
class TaskProfile:
    profile: str
    label: str
    benchmark: str | None
    confidence: str
    scores: dict[str, float]
    signals: list[str] = field(default_factory=list)
    length_hint: str | None = None
    requested_output_tokens: int | None = None

    def as_dict(self) -> dict:
        return asdict(self)


def _length_hint(prompt: str) -> tuple[str | None, int | None]:
    m = _WORDS.search(prompt)
    if m:
        return "requested length", int(round(int(m.group(1)) * 1.35))
    m = _SENTENCES.search(prompt)
    if m:
        n = m.group(1).lower()
        count = _WORDNUM.get(n) or int(n)
        return "requested length", count * 25
    if _SHORT.search(prompt):
        return "short answer requested", None
    if _LONG.search(prompt):
        return "long answer requested", None
    return None, None


def detect_task(prompt: str) -> TaskProfile:
    text = prompt.strip()
    scores = {p: 0.0 for p in PROFILE_LABELS}
    signals: list[str] = []
    for profile, weight, pattern, label in _SIGNALS:
        if re.search(pattern, text, re.I | re.M):
            scores[profile] += weight
            signals.append(f"{label} ({profile})")

    # A long prompt that ends in a question is usually reading a supplied text.
    words = len(text.split())
    if words > 180 and re.search(r"\?\s*$", text) and scores["code"] < 3:
        scores["reading"] += 2
        signals.append("long text followed by a question (reading)")

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    best, best_score = ranked[0]
    second_score = ranked[1][1]
    if best_score == 0:
        best = "knowledge" if re.search(r"\?\s*$", text) and words < 40 else "open"
        confidence = "low"
    elif best_score - second_score >= 2:
        confidence = "high"
    elif best_score - second_score >= 1:
        confidence = "medium"
    else:
        confidence = "low"

    hint, requested = _length_hint(text)
    return TaskProfile(
        profile=best,
        label=PROFILE_LABELS[best],
        benchmark=BENCHMARK_FOR.get(best),
        confidence=confidence,
        scores=scores,
        signals=signals,
        length_hint=hint,
        requested_output_tokens=requested,
    )
