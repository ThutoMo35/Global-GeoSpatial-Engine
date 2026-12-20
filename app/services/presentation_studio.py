"""Safe, offline-first conversation-to-presentation HTML generation.

The first release is extractive: it structures supplied conversation text and
never claims AI synthesis, factual verification or source validation.
"""
from __future__ import annotations

import base64
import binascii
import html
import json
import math
import re
from typing import Any

from app.services.presentation_recommendations import extract_recommendations


MAX_CONVERSATION_CHARS = 100_000
MAX_MEDIA_BYTES = 12 * 1024 * 1024
MAX_TOTAL_MEDIA_BYTES = 24 * 1024 * 1024
MAX_SLIDES = 30
MAX_MEDIA_ITEMS = 20

MEDIA_TYPES = {
    "image": {"image/png", "image/jpeg", "image/webp", "image/gif"},
    "map": {"image/png", "image/jpeg", "image/webp"},
    "audio": {"audio/mpeg", "audio/wav", "audio/ogg", "audio/webm"},
    "video": {"video/mp4", "video/webm"},
}


class PresentationInputError(ValueError):
    """Invalid or unsafe presentation input."""


def _matches_media_signature(mime: str, raw: bytes) -> bool:
    """Reject obvious MIME spoofing; this is not a full media decoder."""
    if mime == "image/png":
        return raw.startswith(b"\x89PNG\r\n\x1a\n")
    if mime == "image/jpeg":
        return raw.startswith(b"\xff\xd8\xff")
    if mime == "image/gif":
        return raw.startswith((b"GIF87a", b"GIF89a"))
    if mime == "image/webp":
        return len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"
    if mime == "audio/wav":
        return len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WAVE"
    if mime == "audio/ogg":
        return raw.startswith(b"OggS")
    if mime == "audio/mpeg":
        return raw.startswith(b"ID3") or (
            len(raw) >= 2 and raw[0] == 0xFF and raw[1] & 0xE0 == 0xE0
        )
    if mime == "video/webm":
        return raw.startswith(b"\x1a\x45\xdf\xa3")
    if mime == "video/mp4":
        return len(raw) >= 12 and raw[4:8] == b"ftyp"
    return False


def _safe_json(value: Any) -> str:
    return (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def conversation_to_slides(conversation: str, title: str) -> list[dict[str, Any]]:
    """Create a deterministic extractive slide outline from plain conversation text."""
    if not isinstance(conversation, str) or not conversation.strip():
        raise PresentationInputError("conversation must not be empty")
    if len(conversation) > MAX_CONVERSATION_CHARS:
        raise PresentationInputError("conversation exceeds the 100000 character limit")
    if not isinstance(title, str) or not title.strip() or len(title) > 180:
        raise PresentationInputError("title must contain 1 to 180 characters")

    chunks: list[tuple[str | None, str]] = []
    current_heading: str | None = None
    current_lines: list[str] = []

    def flush() -> None:
        nonlocal current_lines
        body = "\n".join(line.rstrip() for line in current_lines).strip()
        if body:
            chunks.append((current_heading, body))
        current_lines = []

    for raw_line in conversation.splitlines():
        line = raw_line.strip()
        if not line:
            flush()
            continue
        if line.startswith("# "):
            flush()
            current_heading = line[2:].strip()[:140] or None
            continue
        current_lines.append(line)
    flush()

    if not chunks:
        chunks = [(None, conversation.strip())]

    slides: list[dict[str, Any]] = [{
        "title": title.strip(),
        "body": "Presentation generated from supplied conversation.",
        "bullets": [],
        "sources": [],
        "media": [],
    }]
    for heading, body in chunks:
        paragraphs = [part.strip() for part in body.splitlines() if part.strip()]
        bullet_lines = [line.lstrip("-*• ").strip() for line in paragraphs if re.match(r"^[-*•]\s+", line)]
        prose_lines = [line for line in paragraphs if not re.match(r"^[-*•]\s+", line)]
        slide_title = heading or (prose_lines[0][:100] if prose_lines else "Key points")
        slide_body = "\n".join(prose_lines if heading else prose_lines[1:])
        slides.append({
            "title": slide_title[:140],
            "body": slide_body[:3500],
            "bullets": bullet_lines[:12],
            "sources": [],
            "media": [],
        })
        if len(slides) >= MAX_SLIDES:
            break
    return slides


def _chart_svg(item: dict[str, Any]) -> str:
    labels = item.get("labels")
    values = item.get("values")
    if (
        not isinstance(labels, list) or not isinstance(values, list)
        or not labels or len(labels) != len(values) or len(labels) > 12
    ):
        raise PresentationInputError("chart requires 1 to 12 matching labels and values")
    if any(not isinstance(label, str) or len(label) > 80 for label in labels):
        raise PresentationInputError("chart labels must be strings up to 80 characters")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in values):
        raise PresentationInputError("chart values must be numeric")
    if any(not math.isfinite(float(v)) or abs(float(v)) > 1e12 for v in values):
        raise PresentationInputError("chart values exceed supported range")
    maximum = max(max(abs(float(v)) for v in values), 1.0)
    bars = []
    for index, (label, value) in enumerate(zip(labels, values, strict=True)):
        width = max(2.0, abs(float(value)) / maximum * 430)
        y = 32 + index * 34
        bars.append(
            f'<text x="8" y="{y + 16}" font-size="12">{html.escape(label)}</text>'
            f'<rect x="180" y="{y}" width="{width:.2f}" height="22" rx="4" fill="#2878b5"/>'
            f'<text x="{min(620, 188 + width):.2f}" y="{y + 16}" font-size="12">{float(value):g}</text>'
        )
    height = max(80, 32 + len(bars) * 34)
    return (
        f'<svg role="img" aria-label="{html.escape(item.get("title", "Chart"))}" '
        f'viewBox="0 0 660 {height}" xmlns="http://www.w3.org/2000/svg">'
        + "".join(bars) + "</svg>"
    )


def build_offline_presentation(
    *,
    conversation: str,
    title: str,
    media: list[dict[str, Any]] | None = None,
    sources: list[str] | None = None,
) -> str:
    """Return a self-contained HTML slide deck with embedded approved media."""
    slides = conversation_to_slides(conversation, title)
    recommendations = extract_recommendations(conversation)
    if recommendations:
        recommendation_sections = {item["source_section"].casefold() for item in recommendations}
        existing_sections = {slide["title"].casefold() for slide in slides}
        if not recommendation_sections.intersection(existing_sections):
            if len(slides) >= MAX_SLIDES:
                slides = slides[: MAX_SLIDES - 1]
            slides.append({
                "title": "Recommendations",
                "body": "Explicit recommendations extracted from the supplied conversation.",
                "bullets": [item["text"] for item in recommendations],
                "sources": [],
                "media": [],
            })
    media = media or []
    sources = sources or []
    if len(media) > MAX_MEDIA_ITEMS:
        raise PresentationInputError("at most 20 media items are allowed")

    total_media = 0
    for index, item in enumerate(media):
        kind = item.get("kind")
        slide_index = item.get("slide_index", 1)
        if kind not in {*MEDIA_TYPES, "chart"}:
            raise PresentationInputError(f"media item {index}: unsupported media kind")
        if not isinstance(slide_index, int) or isinstance(slide_index, bool) or not 1 <= slide_index < len(slides):
            raise PresentationInputError(f"media item {index}: slide_index must reference a content slide")
        title_text = html.escape(str(item.get("title", kind.title()))[:140])
        caption = html.escape(str(item.get("caption", ""))[:500])
        if kind == "chart":
            markup = f'<figure>{_chart_svg(item)}<figcaption>{title_text} — {caption}</figcaption></figure>'
        else:
            mime = item.get("mime_type")
            encoded = item.get("data_base64")
            if mime not in MEDIA_TYPES[kind]:
                raise PresentationInputError(f"media item {index}: unsupported MIME type")
            if not isinstance(encoded, str) or not encoded:
                raise PresentationInputError(f"media item {index}: base64 data is required")
            try:
                raw = base64.b64decode(encoded, validate=True)
            except (binascii.Error, ValueError) as exc:
                raise PresentationInputError(f"media item {index}: invalid base64 data") from exc
            if not raw or len(raw) > MAX_MEDIA_BYTES:
                raise PresentationInputError(f"media item {index}: media must be 1 byte to 12 MiB")
            if not _matches_media_signature(mime, raw):
                raise PresentationInputError(f"media item {index}: file signature does not match declared MIME type")
            total_media += len(raw)
            if total_media > MAX_TOTAL_MEDIA_BYTES:
                raise PresentationInputError("combined media exceeds 24 MiB")
            uri = f"data:{mime};base64,{encoded}"
            if kind in {"image", "map"}:
                markup = f'<figure><img loading="lazy" src="{uri}" alt="{title_text}"><figcaption>{caption}</figcaption></figure>'
            elif kind == "audio":
                markup = f'<figure><audio controls preload="none" src="{uri}"></audio><figcaption>{title_text} — {caption}</figcaption></figure>'
            else:
                markup = f'<figure><video controls preload="metadata" playsinline src="{uri}"></video><figcaption>{title_text} — {caption}</figcaption></figure>'
        slides[slide_index]["media"].append(markup)

    if len(sources) > 50 or any(not isinstance(s, str) or len(s) > 500 for s in sources):
        raise PresentationInputError("sources must contain at most 50 text references of 500 characters each")
    if sources:
        slides[-1]["sources"] = [html.escape(s) for s in sources]

    rendered = []
    for number, slide in enumerate(slides):
        bullets = "".join(f"<li>{html.escape(text)}</li>" for text in slide["bullets"])
        body = html.escape(slide["body"]).replace("\n", "<br>")
        source_list = "".join(f"<li>{source}</li>" for source in slide["sources"])
        rendered.append(
            f'<section class="slide" aria-label="Slide {number + 1}" data-slide="{number}">'
            f'<div class="kicker">GGE PRESENTATION · {number + 1:02d}/{len(slides):02d}</div>'
            f'<h1>{html.escape(slide["title"])}</h1>'
            f'<p>{body}</p><ul>{bullets}</ul>'
            f'{"".join(slide["media"])}'
            f'{"<h2>Sources and references</h2><ul>" + source_list + "</ul>" if source_list else ""}'
            f'</section>'
        )

    document_title = html.escape(title)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; media-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline';">
<title>{document_title}</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#101923;color:#f4f7fb;font:18px/1.55 system-ui,sans-serif}}
main{{max-width:1100px;margin:auto;padding:24px}}.slide{{display:none;min-height:78vh;padding:clamp(24px,5vw,64px);background:#172535;border:1px solid #34475b;border-radius:18px;box-shadow:0 18px 55px #0005}}
.slide.active{{display:block}}h1{{font-size:clamp(2rem,5vw,4rem);line-height:1.1;margin:12px 0 28px}}h2{{font-size:1.3rem}}.kicker{{color:#8fc8ff;font-size:.8rem;letter-spacing:.12em}}
li{{margin:.5rem 0}}figure{{margin:28px 0}}img,video{{max-width:100%;max-height:55vh;border-radius:12px}}audio{{width:min(100%,640px)}}figcaption{{font-size:.9rem;color:#c0cbd7}}svg{{width:100%;max-width:760px;background:#fff;color:#111;border-radius:12px;padding:12px}}
nav{{display:flex;align-items:center;justify-content:center;gap:16px;padding:18px}}button{{background:#2878b5;color:white;border:0;border-radius:8px;padding:12px 20px;font:inherit;cursor:pointer}}button:focus-visible{{outline:3px solid #f5c451;outline-offset:3px}}#count{{min-width:90px;text-align:center}}@media print{{body{{background:white;color:black}}main{{max-width:none;padding:0}}.slide{{display:block;min-height:0;page-break-after:always;background:white;color:black;box-shadow:none;border:0}}nav{{display:none}}}}
</style></head><body><main><div id="deck">{"".join(rendered)}</div>
<nav aria-label="Presentation controls"><button id="prev" type="button">Previous</button><span id="count" aria-live="polite"></span><button id="next" type="button">Next</button><button id="print" type="button">Print / PDF</button></nav>
</main><script>
(()=>{{const slides=[...document.querySelectorAll('.slide')];let current=0;
function show(n){{current=Math.max(0,Math.min(slides.length-1,n));slides.forEach((s,i)=>s.classList.toggle('active',i===current));document.getElementById('count').textContent=(current+1)+' / '+slides.length;document.getElementById('prev').disabled=current===0;document.getElementById('next').disabled=current===slides.length-1;}}
document.getElementById('prev').addEventListener('click',()=>show(current-1));
document.getElementById('next').addEventListener('click',()=>show(current+1));
document.getElementById('print').addEventListener('click',()=>window.print());
document.addEventListener('keydown',e=>{{if(['ArrowRight','PageDown',' '].includes(e.key)){{e.preventDefault();show(current+1)}}else if(['ArrowLeft','PageUp'].includes(e.key)){{e.preventDefault();show(current-1)}}}});
show(0);}})();
</script></body></html>"""
