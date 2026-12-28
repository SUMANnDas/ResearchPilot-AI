"""Prompt-injection defenses and citation verification helpers."""

import re
from collections.abc import Iterable

from app.schemas.research import SourceItem

# Match bracketed citation identifiers such as [W1], [D2], [W1, D3].
_BRACKET_CITATION_RE = re.compile(r"\[((?:[WD]\d+(?:\s*,\s*[WD]\d+)*))\]")
_SINGLE_ID_RE = re.compile(r"\b([WD]\d+)\b")

_MAX_SOURCE_CHARS = 3500


def sanitize_untrusted_text(text: str, max_chars: int = _MAX_SOURCE_CHARS) -> str:
    """Clean control characters and bound length of untrusted external text."""
    cleaned = "".join(ch for ch in text if ch == "\n" or ch == "\t" or ord(ch) >= 32)
    cleaned = cleaned.replace("</untrusted_source>", "[/untrusted_source]")
    cleaned = cleaned.replace("<untrusted_source", "[untrusted_source")
    cleaned = cleaned.strip()
    if len(cleaned) > max_chars:
        cleaned = cleaned[:max_chars].rstrip() + " ..."
    return cleaned


def format_sources_for_prompt(sources: Iterable[SourceItem]) -> str:
    """Wrap retrieved sources in explicit untrusted-data XML-like delimiters."""
    blocks: list[str] = []
    for source in sources:
        location = f' url="{source.url}"' if source.url else ""
        page = f' page="{source.page_number}"' if source.page_number is not None else ""
        safe_title = sanitize_untrusted_text(source.title, max_chars=240)
        safe_content = sanitize_untrusted_text(source.content, max_chars=_MAX_SOURCE_CHARS)
        blocks.append(
            f'<untrusted_source id="{source.id}" kind="{source.kind}" title="{safe_title}"{location}{page}>\n'
            f"{safe_content}\n"
            f"</untrusted_source>"
        )
    if not blocks:
        return "<no_sources_retrieved />"
    return "\n\n".join(blocks)


def extract_citation_ids(text: str) -> list[str]:
    """Extract unique citation identifiers referenced in bracketed citations like [W1] or [D1, W2]."""
    found: list[str] = []
    seen: set[str] = set()
    for match in _BRACKET_CITATION_RE.finditer(text):
        for id_match in _SINGLE_ID_RE.finditer(match.group(1)):
            cid = id_match.group(1)
            if cid not in seen:
                seen.add(cid)
                found.append(cid)
    return found


def validate_citation_ids(referenced_ids: Iterable[str], valid_source_ids: set[str]) -> tuple[list[str], list[str]]:
    """Split referenced citation IDs into (valid, invalid) lists preserving order."""
    valid: list[str] = []
    invalid: list[str] = []
    seen: set[str] = set()
    for cid in referenced_ids:
        if cid in seen:
            continue
        seen.add(cid)
        if cid in valid_source_ids:
            valid.append(cid)
        else:
            invalid.append(cid)
    return valid, invalid


def strip_invalid_citations(text: str, valid_source_ids: set[str]) -> str:
    """Remove any fabricated citation IDs from bracketed citations in report markdown."""

    def _replace(match: re.Match[str]) -> str:
        ids = _SINGLE_ID_RE.findall(match.group(1))
        kept = [cid for cid in ids if cid in valid_source_ids]
        if not kept:
            return ""
        return "[" + ", ".join(kept) + "]"

    cleaned = _BRACKET_CITATION_RE.sub(_replace, text)
    return re.sub(r"[ \t]{2,}", " ", cleaned)
