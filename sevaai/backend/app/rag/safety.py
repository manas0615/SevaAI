from app.core.config import get_settings
from app.utils.validators import lexical_grounding_ratio


def should_fallback_for_retrieval(retrieval_count: int) -> tuple[bool, str | None]:
    settings = get_settings()
    if retrieval_count < settings.min_context_chunks:
        return True, "insufficient_context"
    return False, None


def should_fallback_for_generation(answer_text: str, contexts: list[str]) -> tuple[bool, str | None]:
    if not answer_text.strip():
        return True, "empty_answer"
    # Only enforce lexical overlap when contexts are non-empty and answer contains ASCII alphanumeric terms
    ratio = lexical_grounding_ratio(answer_text, contexts)
    if contexts and any(ch.isascii() and ch.isalnum() for ch in answer_text) and ratio < 0.08:
        return True, "low_grounding_ratio"
    return False, None
