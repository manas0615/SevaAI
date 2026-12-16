from langdetect import DetectorFactory, detect

from app.core.config import get_settings

DetectorFactory.seed = 0


class TranslationService:
    def __init__(self, gemini_service=None) -> None:
        settings = get_settings()
        self.provider = settings.translation_provider.lower()
        self.supported_languages = set(settings.supported_languages)
        self.default_language = settings.default_language
        self.gemini_service = gemini_service

    def detect_language(self, text: str) -> str:
        if not text.strip():
            return self.default_language
        try:
            detected = detect(text)
            return detected if detected in self.supported_languages else self.default_language
        except Exception:
            return self.default_language

    def translate(self, text: str, source_language: str, target_language: str) -> tuple[str, bool]:
        """Return (text, did_translate). Never falsely report translation when none occurred."""
        if not text.strip() or source_language == target_language:
            return text, False

        if self.provider == "gemini" and self.gemini_service is not None and self.gemini_service.enabled:
            translated = self.gemini_service.translate_text(text, source_language, target_language)
            if translated and translated != text:
                return translated, True

        return text, False
