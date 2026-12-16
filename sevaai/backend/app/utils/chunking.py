from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import io
from pathlib import Path
import shutil

import fitz

from app.core.config import get_settings
from app.core.logging import get_logger
from app.utils.validators import normalize_whitespace

logger = get_logger(__name__)


@dataclass
class DocumentChunk:
    chunk_id: str
    doc_id: str
    page_number: int
    text: str
    version: int = 1


@dataclass
class PdfExtractionResult:
    pages: list[tuple[int, str]]
    page_count: int
    ocr_pages: int = 0
    warnings: list[str] = field(default_factory=list)


def _extract_tables_text(page: fitz.Page) -> str:
    try:
        finder = page.find_tables()
        tables = getattr(finder, "tables", []) or []
        parts: list[str] = []
        for table in tables:
            rows = table.extract() or []
            for row in rows:
                cells = [normalize_whitespace(str(c or "")) for c in row]
                if any(cells):
                    parts.append(" | ".join(cells))
        return "\n".join(parts)
    except Exception:
        return ""


def _ocr_page(page: fitz.Page, ocr_languages: str) -> tuple[str, str | None]:
    if not shutil.which("tesseract"):
        return "", "OCR skipped: tesseract binary not found on PATH."
    try:
        import pytesseract
        from PIL import Image

        pix = page.get_pixmap(dpi=200)
        image = Image.open(io.BytesIO(pix.tobytes("png")))
        try:
            text = pytesseract.image_to_string(image, lang=ocr_languages)
            return normalize_whitespace(text), None
        except pytesseract.TesseractError:
            # Fallback to English if requested language pack is missing
            text = pytesseract.image_to_string(image, lang="eng")
            return (
                normalize_whitespace(text),
                f"OCR language pack '{ocr_languages}' unavailable; fell back to 'eng'.",
            )
    except Exception as exc:  # noqa: BLE001
        return "", f"OCR failed on page {page.number + 1}: {type(exc).__name__}"


def _strip_repeated_headers_footers(raw_pages: list[tuple[int, str]]) -> list[tuple[int, str]]:
    if len(raw_pages) < 3:
        return [(p, normalize_whitespace(t)) for p, t in raw_pages if normalize_whitespace(t)]

    first_lines: Counter[str] = Counter()
    last_lines: Counter[str] = Counter()
    split_pages: list[tuple[int, list[str]]] = []

    for page_num, text in raw_pages:
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        split_pages.append((page_num, lines))
        if lines:
            first_lines[lines[0]] += 1
            last_lines[lines[-1]] += 1

    threshold = max(2, len(raw_pages) // 2)
    repeated_headers = {ln for ln, count in first_lines.items() if count >= threshold and len(ln) <= 120}
    repeated_footers = {ln for ln, count in last_lines.items() if count >= threshold and len(ln) <= 120}

    cleaned_pages: list[tuple[int, str]] = []
    for page_num, lines in split_pages:
        if lines and lines[0] in repeated_headers:
            lines = lines[1:]
        if lines and lines[-1] in repeated_footers:
            lines = lines[:-1]
        joined = normalize_whitespace(" ".join(lines))
        if joined:
            cleaned_pages.append((page_num, joined))
    return cleaned_pages


def extract_pdf_pages(pdf_path: Path) -> PdfExtractionResult:
    settings = get_settings()
    warnings: list[str] = []
    raw_pages: list[tuple[int, str]] = []
    ocr_pages = 0

    try:
        document = fitz.open(pdf_path)
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Invalid or corrupted PDF file: {type(exc).__name__}") from exc

    try:
        page_count = document.page_count
        if page_count == 0:
            raise ValueError("PDF contains zero pages.")

        for index in range(page_count):
            page = document[index]
            text = page.get_text("text") or ""
            table_text = _extract_tables_text(page)
            combined = text if not table_text else f"{text}\n{table_text}"

            if len(normalize_whitespace(combined)) < 40 and settings.ocr_enabled:
                ocr_text, ocr_warn = _ocr_page(page, settings.ocr_languages)
                if ocr_warn and ocr_warn not in warnings:
                    warnings.append(ocr_warn)
                if ocr_text:
                    combined = ocr_text
                    ocr_pages += 1

            raw_pages.append((index + 1, combined))
    finally:
        document.close()

    pages = _strip_repeated_headers_footers(raw_pages)
    if not pages:
        warnings.append("No extractable text found in PDF (scanned or image-only without OCR).")

    return PdfExtractionResult(
        pages=pages,
        page_count=page_count,
        ocr_pages=ocr_pages,
        warnings=warnings,
    )


def pdf_to_page_texts(pdf_path: Path) -> list[tuple[int, str]]:
    return extract_pdf_pages(pdf_path).pages


def chunk_pages(
    doc_id: str,
    pages: list[tuple[int, str]],
    chunk_size_words: int | None = None,
    chunk_overlap_words: int | None = None,
    max_chars: int = 900,
    version: int = 1,
) -> list[DocumentChunk]:
    """Split extracted pages into word- and character-bounded chunks.

    Note: Uses whitespace word counts and a character ceiling rather than the
    embedding model's wordpiece tokenizer; model-specific token-budget verification
    for dense/non-ASCII text remains outstanding.
    """
    settings = get_settings()
    max_words = max(40, min(chunk_size_words or settings.chunk_size_words, 200))
    overlap_words = max(
        0,
        min(
            chunk_overlap_words if chunk_overlap_words is not None else settings.chunk_overlap_words,
            max_words // 2,
        ),
    )

    chunks: list[DocumentChunk] = []
    for page_number, text in pages:
        if not text:
            continue
        words = text.split()
        if not words:
            continue
        start = 0
        part = 0
        while start < len(words):
            end = min(start + max_words, len(words))
            chunk_text = " ".join(words[start:end])
            while len(chunk_text) > max_chars and end > start + 1:
                end -= 1
                chunk_text = " ".join(words[start:end])
            if chunk_text:
                chunk_id = f"{doc_id}-v{version}-p{page_number}-c{part}"
                chunks.append(
                    DocumentChunk(
                        chunk_id=chunk_id,
                        doc_id=doc_id,
                        page_number=page_number,
                        text=chunk_text,
                        version=version,
                    )
                )
            if end >= len(words):
                break
            start = max(end - overlap_words, start + 1)
            part += 1
    return chunks
