import re
from typing import Iterable


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def lexical_grounding_ratio(answer: str, contexts: Iterable[str]) -> float:
    answer_tokens = {tok.lower() for tok in re.findall(r"[A-Za-z0-9]+", answer)}
    if not answer_tokens:
        return 0.0
    context_tokens = set()
    for item in contexts:
        context_tokens.update(tok.lower() for tok in re.findall(r"[A-Za-z0-9]+", item))
    if not context_tokens:
        return 0.0
    overlap = answer_tokens.intersection(context_tokens)
    return len(overlap) / len(answer_tokens)
