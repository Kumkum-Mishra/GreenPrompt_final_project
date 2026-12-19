"""Safe prompt trimming with a meaning guard.

Removes filler (politeness, hedges, wordy phrases) one rule at a time. A change
is kept only if the meaning guard still passes:

- every number, math expression, inline/fenced code span, quoted string, URL
  and e-mail is unchanged;
- every capitalised name (not at sentence start) is still present;
- negations (not, no, never, without, n't) are all still present;
- the question word of each question (what, how, why, ...) is unchanged.

Paper 1 found that rewriting prompts with a neural model (FLAN-T5) never saved
energy and sometimes changed answers; input-side trimming of a short prompt
saves very little because an input token costs 22-41x less than an output
token. This module therefore aims at *safe* small savings, and reports them
honestly, rather than at large rewrites.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import asdict, dataclass, field

# (pattern, replacement, description). Applied in order, case-insensitive.
_RULES: list[tuple[str, str, str]] = [
    (r"\b(hi|hello|hey|dear)( there| assistant| chatgpt| ai)?[,!.]?\s+", "", "greeting"),
    (r"\b(thanks|thank you)( so much| very much| in advance)?[.!]*\s*$", "", "closing thanks"),
    (r"\b(could|can|would|will) you (please |kindly )?(possibly )?(help me )?(to )?", "", "polite request"),
    (r"\bi (would like|want|need) you to\s+", "", "polite request"),
    (r"\bi was wondering if you could\s+", "", "polite request"),
    (r"\bi (would like|want) to (know|understand|ask)\s+", "", "polite request"),
    (r"\bif (it'?s )?(at all )?possible,?\s*", "", "hedge"),
    (r"\b(please|kindly)\s+", "", "please"),
    (r",?\s*please(?=[.?!]|$)", "", "please"),
    (r"\b(basically|actually|literally|honestly|simply|just|really|quite|very much)\s+", "", "filler word"),
    (r"\bin order to\b", "to", "wordy phrase"),
    (r"\bdue to the fact that\b", "because", "wordy phrase"),
    (r"\bat this point in time\b", "now", "wordy phrase"),
    (r"\bin the event that\b", "if", "wordy phrase"),
    (r"\bfor the purpose of\b", "for", "wordy phrase"),
    (r"\beach and every\b", "every", "wordy phrase"),
    (r"\bin spite of the fact that\b", "although", "wordy phrase"),
    (r"\bwith regard to\b", "about", "wordy phrase"),
    (r"\b(as|so) (quickly|soon) as (possible|you can)\b", "", "filler phrase"),
    (r"\bfor me\b(?=[?.!])", "", "filler phrase"),
]

_PROTECT = [
    re.compile(r"```.*?```", re.S),
    re.compile(r"`[^`]+`"),
    re.compile(r"https?://\S+"),
    re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),
    re.compile(r'"[^"\n]+"|“[^”\n]+”'),
]
_NUMERIC = re.compile(r"[\d]+(?:[.,:/]\d+)*\s*(?:[a-z]\b)?|[=+\-*/^×÷<>]+")
_NEGATION = re.compile(r"\b(not|no|never|none|nothing|without|neither|nor|cannot)\b|n't\b", re.I)
_QWORD = re.compile(r"\b(what|how|why|when|where|which|who|whom|whose)\b", re.I)


@dataclass
class TrimResult:
    original: str
    trimmed: str
    changed: bool
    removed: list[str] = field(default_factory=list)
    rejected: list[str] = field(default_factory=list)
    guard_passed: bool = True

    def as_dict(self) -> dict:
        return asdict(self)


def _protected(text: str) -> list[str]:
    out: list[str] = []
    for rx in _PROTECT:
        out += rx.findall(text)
    return out


def _names(text: str) -> Counter:
    """Capitalised words that are not the first word of a sentence or line."""
    names: Counter = Counter()
    for m in re.finditer(r"[A-Za-z][A-Za-z0-9]*", text):
        word = m.group(0)
        if not word[0].isupper():
            continue
        before = text[: m.start()].rstrip(" \t\"'(“")
        if not before or before[-1] in ".!?:\n\u0000":
            continue
        names[word] += 1
    return names


def _question_words(text: str) -> list[str]:
    words = []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if sentence.strip().endswith("?"):
            m = _QWORD.search(sentence)
            words.append(m.group(1).lower() if m else "")
    return words


def guard(original: str, candidate: str) -> list[str]:
    """Return the list of guard violations (empty = meaning preserved)."""
    problems: list[str] = []
    if _protected(original) != _protected(candidate):
        problems.append("changed code, quotes, links or e-mail")
    strip = lambda s: [t.replace(" ", "") for t in _NUMERIC.findall(s)]  # noqa: E731
    if strip(original) != strip(candidate):
        problems.append("changed a number or expression")
    if Counter(m.group(0).lower() for m in _NEGATION.finditer(original)) != Counter(
        m.group(0).lower() for m in _NEGATION.finditer(candidate)
    ):
        problems.append("changed a negation")
    missing = _names(original) - Counter(re.findall(r"[A-Za-z0-9]+", candidate))
    if missing:
        problems.append("dropped a name: " + ", ".join(sorted(missing)))
    if _question_words(original) != _question_words(candidate):
        problems.append("changed the question")
    return problems


def _tidy(text: str) -> str:
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\s+([,.?!;:])", r"\1", text)
    text = re.sub(r"([,;])\1+", r"\1", text)
    text = re.sub(r"^[\s,;]+", "", text)
    # Re-capitalise sentence starts that lost their first word.
    text = re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), text)
    return text.strip()


def trim(prompt: str) -> TrimResult:
    """Apply filler rules one at a time, keeping only guard-safe changes."""
    original = prompt
    current = prompt
    removed: list[str] = []
    rejected: list[str] = []
    # Do not touch text inside protected spans: mask them first.
    spans = _protected(current)
    masks = {}
    for i, span in enumerate(spans):
        key = f"\u0000{i}\u0000"
        masks[key] = span
        current = current.replace(span, key, 1)

    def unmask(s: str) -> str:
        for key, span in masks.items():
            s = s.replace(key, span)
        return s

    for pattern, repl, label in _RULES:
        rx = re.compile(pattern, re.I | re.M)
        if not rx.search(current):
            continue
        candidate = _tidy(rx.sub(repl, current))
        if not candidate or candidate == _tidy(current):
            continue
        problems = guard(original, unmask(candidate))
        if problems:
            rejected.append(f"{label}: {problems[0]}")
            continue
        removed.append(label)
        current = candidate

    trimmed = unmask(_tidy(current)) if removed else original
    guard_ok = not guard(original, trimmed)
    if "polite request" in removed:
        # "Can you tell me why...?" became an instruction: end it with a full stop.
        trimmed = re.sub(
            r"(^|[.!]\s+)((?:Tell|Explain|Write|Give|List|Describe|Show|Summari[sz]e|Provide|Create|Make|Find|Translate|Help|Generate)\b[^.?!]*)\?",
            lambda m: m.group(1) + m.group(2) + ".",
            trimmed,
        )
    return TrimResult(
        original=original,
        trimmed=trimmed,
        changed=trimmed != original,
        removed=sorted(set(removed)),
        rejected=rejected,
        guard_passed=guard_ok,
    )
