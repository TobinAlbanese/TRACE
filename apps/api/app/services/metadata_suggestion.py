"""Conservative metadata and tag suggestions for manually uploaded documents."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from app.models.enums import DocumentType
from app.services.tag_rules import COUNTRY_TAG_RULES, COUNTRY_TO_REGION, TAG_RULES
from app.services.tag_service import normalize_tag_names


@dataclass(frozen=True)
class MetadataSuggestionValue:
    """One conservative metadata suggestion with a reason."""

    value: str
    confidence: str
    reason: str


@dataclass(frozen=True)
class TagSuggestion:
    """One descriptive tag suggestion with a reason."""

    name: str
    confidence: str
    reason: str


@dataclass(frozen=True)
class DocumentMetadataSuggestion:
    """Suggested metadata and descriptive tags for a document."""

    title: MetadataSuggestionValue | None = None
    language: MetadataSuggestionValue | None = None
    publication_date: MetadataSuggestionValue | None = None
    source_name: MetadataSuggestionValue | None = None
    country: MetadataSuggestionValue | None = None
    region: MetadataSuggestionValue | None = None
    document_type: MetadataSuggestionValue | None = None
    tags: list[TagSuggestion] = field(default_factory=list)


def suggest_document_metadata(
    *,
    title: str | None,
    filename: str,
    extracted_text: str | None,
    existing_metadata: dict[str, object] | None = None,
) -> DocumentMetadataSuggestion:
    """Suggest descriptive metadata without making analytical claims."""
    metadata = existing_metadata or {}
    text = extracted_text or ""
    suggested_tags = suggest_tags(title=title, filename=filename, extracted_text=text)
    country = _suggest_country(suggested_tags, metadata)
    region = _suggest_region(country, suggested_tags, metadata)

    return DocumentMetadataSuggestion(
        title=_suggest_title(title, filename, text),
        language=_suggest_language(text, metadata),
        publication_date=_suggest_publication_date(text, filename, metadata),
        source_name=_suggest_source_name(text, filename, metadata),
        country=country,
        region=region,
        document_type=_suggest_document_type(filename, metadata),
        tags=suggested_tags,
    )


def suggest_tags(
    *,
    title: str | None,
    filename: str,
    extracted_text: str | None,
) -> list[TagSuggestion]:
    """Suggest descriptive tags from controlled keyword rules."""
    title_text = title or ""
    filename_text = Path(filename).stem.replace("_", " ").replace("-", " ")
    body_text = extracted_text or ""
    searchable_title = f"{title_text} {filename_text}".lower()
    searchable_body = body_text.lower()

    suggestions: list[TagSuggestion] = []
    for tag_name, keywords in TAG_RULES.items():
        title_hits = _count_keyword_hits(searchable_title, keywords)
        body_hits = _count_keyword_hits(searchable_body, keywords)
        total_hits = title_hits + body_hits
        if total_hits == 0:
            continue
        confidence = _confidence_for_hits(title_hits, body_hits)
        reason = _reason_for_hits(title_hits, body_hits)
        suggestions.append(
            TagSuggestion(name=tag_name, confidence=confidence, reason=reason)
        )

    return sorted(
        suggestions,
        key=lambda item: (
            {"high": 0, "medium": 1, "low": 2}[item.confidence],
            item.name,
        ),
    )


def high_confidence_tag_names(suggestion: DocumentMetadataSuggestion) -> list[str]:
    """Return tag names safe to auto-attach during upload."""
    return normalize_tag_names(
        [tag.name for tag in suggestion.tags if tag.confidence in {"high", "medium"}]
    )


def _suggest_title(
    title: str | None,
    filename: str,
    extracted_text: str,
) -> MetadataSuggestionValue:
    if title:
        return MetadataSuggestionValue(
            value=title,
            confidence="high",
            reason="User-provided title preserved.",
        )

    heading = _first_meaningful_heading(extracted_text)
    if heading:
        return MetadataSuggestionValue(
            value=heading,
            confidence="medium",
            reason="First meaningful heading found in extracted text.",
        )

    return MetadataSuggestionValue(
        value=_clean_filename_title(filename),
        confidence="low",
        reason="Fallback title derived from sanitized filename.",
    )


def _suggest_language(
    extracted_text: str,
    metadata: dict[str, object],
) -> MetadataSuggestionValue | None:
    if metadata.get("language"):
        return MetadataSuggestionValue(
            value=str(metadata["language"]),
            confidence="high",
            reason="User-provided language preserved.",
        )
    if not extracted_text.strip():
        return None
    sample = extracted_text[:4000].lower()
    if re.search(r"[а-яА-Я]", sample):
        return MetadataSuggestionValue("ru", "medium", "Cyrillic text detected.")
    english_markers = {"the", "and", "of", "in", "to", "for", "with", "on"}
    tokens = re.findall(r"[a-z]{2,}", sample)
    if tokens and sum(token in english_markers for token in tokens) >= 4:
        return MetadataSuggestionValue(
            "en",
            "medium",
            "Common English function words detected.",
        )
    return None


def _suggest_publication_date(
    extracted_text: str,
    filename: str,
    metadata: dict[str, object],
) -> MetadataSuggestionValue | None:
    if metadata.get("publication_date"):
        return MetadataSuggestionValue(
            value=str(metadata["publication_date"]),
            confidence="high",
            reason="User-provided publication date preserved.",
        )
    combined = f"{filename}\n{extracted_text[:5000]}"
    full_date = re.search(
        r"\b(20\d{2}|19\d{2})[-/.](0[1-9]|1[0-2])[-/.]([0-3]\d)\b", combined
    )
    if full_date:
        value = f"{full_date.group(1)}-{full_date.group(2)}-{full_date.group(3)}"
        try:
            date.fromisoformat(value)
        except ValueError:
            return None
        return MetadataSuggestionValue(
            value=value,
            confidence="medium",
            reason="ISO-like date found in filename or extracted text.",
        )
    year = re.search(r"\b(20\d{2}|19\d{2})\b", combined)
    if year:
        return MetadataSuggestionValue(
            value=year.group(1),
            confidence="low",
            reason="Year found in filename or extracted text.",
        )
    return None


def _suggest_source_name(
    extracted_text: str,
    filename: str,
    metadata: dict[str, object],
) -> MetadataSuggestionValue | None:
    if metadata.get("source_name"):
        return MetadataSuggestionValue(
            value=str(metadata["source_name"]),
            confidence="high",
            reason="User-provided source name preserved.",
        )
    combined = f"{filename}\n{extracted_text[:3000]}".lower()
    known_sources = {
        "NATO CCDCOE": ["nato ccdcoe", "ccdcoe"],
        "United Nations": ["united nations"],
        "European Union": ["european union", "european commission"],
    }
    for source_name, markers in known_sources.items():
        if any(marker in combined for marker in markers):
            return MetadataSuggestionValue(
                value=source_name,
                confidence="medium",
                reason="Known source name matched exactly in filename or text.",
            )
    return None


def _suggest_country(
    tags: list[TagSuggestion],
    metadata: dict[str, object],
) -> MetadataSuggestionValue | None:
    if metadata.get("country"):
        return MetadataSuggestionValue(
            str(metadata["country"]),
            "high",
            "User-provided country preserved.",
        )
    country_tags = {tag.name for tag in tags if tag.name in COUNTRY_TAG_RULES}
    if len(country_tags) == 1:
        country = next(iter(country_tags))
        return MetadataSuggestionValue(
            country.title(),
            "medium",
            "Single country keyword matched by tag rules.",
        )
    return None


def _suggest_region(
    country: MetadataSuggestionValue | None,
    tags: list[TagSuggestion],
    metadata: dict[str, object],
) -> MetadataSuggestionValue | None:
    if metadata.get("region"):
        return MetadataSuggestionValue(
            str(metadata["region"]),
            "high",
            "User-provided region preserved.",
        )
    if country and country.value.lower() in COUNTRY_TO_REGION:
        return MetadataSuggestionValue(
            COUNTRY_TO_REGION[country.value.lower()],
            "medium",
            "Region inferred from matched country keyword.",
        )
    region_tag = next(
        (tag for tag in tags if tag.name in COUNTRY_TO_REGION.values()), None
    )
    if region_tag:
        return MetadataSuggestionValue(
            region_tag.name.title(),
            region_tag.confidence,
            "Region keyword matched by tag rules.",
        )
    return None


def _suggest_document_type(
    filename: str,
    metadata: dict[str, object],
) -> MetadataSuggestionValue | None:
    if metadata.get("document_type"):
        return MetadataSuggestionValue(
            str(metadata["document_type"]),
            "high",
            "User-provided document type preserved.",
        )
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        return MetadataSuggestionValue(
            DocumentType.PDF.value,
            "medium",
            "PDF file extension detected.",
        )
    if suffix in {".html", ".htm"}:
        return MetadataSuggestionValue(
            DocumentType.HTML.value,
            "medium",
            "HTML file extension detected.",
        )
    if suffix in {".txt", ".md"}:
        return MetadataSuggestionValue(
            DocumentType.TEXT.value,
            "medium",
            "Text-like file extension detected.",
        )
    return None


def _first_meaningful_heading(extracted_text: str) -> str | None:
    for line in extracted_text.splitlines():
        candidate = line.strip().lstrip("#").strip()
        if 8 <= len(candidate) <= 160 and not candidate.lower().startswith("page "):
            return candidate
    return None


def _clean_filename_title(filename: str) -> str:
    stem = Path(filename).stem
    parts = re.split(r"[_\-\s]+", stem)
    ignored = {"final", "draft", "copy", "edited"}
    cleaned = [
        part
        for part in parts
        if part
        and part.lower() not in ignored
        and not re.fullmatch(r"v\d+", part.lower())
    ]
    return " ".join(cleaned).title() or Path(filename).stem.title()


def _count_keyword_hits(text: str, keywords: list[str]) -> int:
    count = 0
    for keyword in keywords:
        pattern = r"(?<!\w)" + re.escape(keyword.lower()) + r"(?!\w)"
        count += len(re.findall(pattern, text))
    return count


def _confidence_for_hits(title_hits: int, body_hits: int) -> str:
    if title_hits > 0 or body_hits >= 3:
        return "high"
    if body_hits == 2:
        return "medium"
    return "low"


def _reason_for_hits(title_hits: int, body_hits: int) -> str:
    if title_hits and body_hits:
        return "Matched filename/title and body text."
    if title_hits:
        return "Matched filename or title keyword."
    if body_hits >= 2:
        return "Matched repeated body text keywords."
    return "Matched body text keyword once."
