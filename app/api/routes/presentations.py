"""Conversation-to-presentation API; offline-first and provider-neutral."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from app.services.presentation_recommendations import extract_recommendations
from app.services.presentation_studio import (
    MAX_SLIDES,
    PresentationInputError,
    build_offline_presentation,
    conversation_to_slides,
)

router = APIRouter(prefix="/presentations", tags=["presentations"])


class PresentationMedia(BaseModel):
    kind: Literal["image", "map", "audio", "video", "chart"]
    mime_type: str | None = None
    data_base64: str | None = Field(default=None, min_length=4, max_length=16_777_216)
    labels: list[str] = Field(default_factory=list, max_length=12)
    values: list[float] = Field(default_factory=list, max_length=12)
    slide_index: int = Field(default=1, ge=1, le=29)
    title: str = Field(default="", max_length=140)
    caption: str = Field(default="", max_length=500)


class ConversationPresentationRequest(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    conversation: str = Field(min_length=1, max_length=100_000)
    media: list[PresentationMedia] = Field(default_factory=list, max_length=20)
    sources: list[str] = Field(default_factory=list, max_length=50)


@router.post("/outline")
def create_presentation_outline(payload: ConversationPresentationRequest):
    try:
        slides = conversation_to_slides(payload.conversation, payload.title)
        recommendations = extract_recommendations(payload.conversation)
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
        return {
            "title": payload.title,
            "method": "deterministic_extractive_structuring",
            "slides": slides,
            "slide_count": len(slides),
            "recommendations": recommendations,
            "recommendations_status": "extracted" if recommendations else "none_found",
            "multimedia_supported": ["image", "map", "audio", "video", "chart"],
            "notice": (
                "Extractive outline only. No generative synthesis, fact-checking, "
                "citation verification or model-based slide design has been performed."
            ),
        }
    except PresentationInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/export/html", response_class=HTMLResponse)
def export_offline_html(payload: ConversationPresentationRequest):
    try:
        document = build_offline_presentation(
            conversation=payload.conversation,
            title=payload.title,
            media=[item.model_dump() for item in payload.media],
            sources=payload.sources,
        )
    except PresentationInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    filename = "".join(
        character if character.isalnum() or character in "-_" else "_"
        for character in payload.title
    ).strip("_")[:60] or "gge_presentation"
    return HTMLResponse(
        content=document,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}.html"',
            "X-Content-Type-Options": "nosniff",
        },
    )
