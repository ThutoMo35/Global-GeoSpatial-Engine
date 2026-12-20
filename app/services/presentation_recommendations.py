"""Extract explicit, traceable recommendations from supplied GGE research text.

This module deliberately does not invent actions. It only extracts content under
recognised recommendation/action headings and preserves the source heading.
"""
from __future__ import annotations

import re
from typing import Any


RECOMMENDATION_HEADINGS = re.compile(
    r"^(?:recommendations?|recommended actions?|next steps?|proposed actions?|"
    r"mitigation actions?|priority actions?)$",
    re.IGNORECASE,
)


def extract_recommendations(conversation: str) -> list[dict[str, Any]]:
    """Return explicit recommendation bullets/paragraphs with their source heading."""
    if not isinstance(conversation, str) or not conversation.strip():
        return []

    results: list[dict[str, Any]] = []
    active_heading: str | None = None
    active_lines: list[str] = []

    def flush() -> None:
        nonlocal active_lines
        for line in active_lines:
            item = re.sub(r"^\s*[-*•]\s+", "", line).strip()
            if item and len(item) <= 1200:
                results.append({
                    "text": item,
                    "source_section": active_heading or "Recommendations",
                    "method": "extractive",
                })
                if len(results) >= 30:
                    break
        active_lines = []

    for raw_line in conversation.splitlines():
        line = raw_line.strip()
        if line.startswith("#"):
            flush()
            heading = line.lstrip("#").strip()
            active_heading = heading if RECOMMENDATION_HEADINGS.fullmatch(heading) else None
            continue
        if not active_heading:
            continue
        if not line:
            flush()
            continue
        active_lines.append(line)
    flush()
    return results[:30]
