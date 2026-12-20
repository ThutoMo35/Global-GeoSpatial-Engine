import base64

from fastapi.testclient import TestClient

from app.main import app
from app.services.presentation_studio import (
    PresentationInputError,
    build_offline_presentation,
    conversation_to_slides,
)

client = TestClient(app)


def test_conversation_is_structured_into_extractively_preserved_slides():
    conversation = "# Findings\nFirst finding.\n- Evidence A\n\n# Recommendations\nDo this next."
    slides = conversation_to_slides(conversation, "Research briefing")
    assert len(slides) == 3
    assert slides[1]["title"] == "Findings"
    assert slides[1]["bullets"] == ["Evidence A"]
    assert "First finding." in slides[1]["body"]
    assert slides[2]["title"] == "Recommendations"


def test_offline_html_embeds_image_audio_and_video_without_remote_assets():
    image = base64.b64encode(b"not-real-image-but-embedded-bytes").decode()
    audio = base64.b64encode(b"sample-audio").decode()
    video = base64.b64encode(b"sample-video").decode()
    document = build_offline_presentation(
        conversation="# Multimedia\nReview the attached media.",
        title="Field report",
        media=[
            {"kind": "image", "mime_type": "image/png", "data_base64": image, "slide_index": 1},
            {"kind": "audio", "mime_type": "audio/mpeg", "data_base64": audio, "slide_index": 1},
            {"kind": "video", "mime_type": "video/mp4", "data_base64": video, "slide_index": 1},
        ],
        sources=["Dataset reference A"],
    )
    assert "data:image/png;base64," + image in document
    assert "data:audio/mpeg;base64," + audio in document
    assert "data:video/mp4;base64," + video in document
    assert "Dataset reference A" in document
    assert "https://" not in document


def test_chart_media_is_generated_as_inline_svg():
    from app.services.presentation_studio import _chart_svg

    svg = _chart_svg({"title": "Rainfall", "labels": ["Jan", "Feb"], "values": [12, 18]})
    assert "<svg" in svg and "Jan" in svg and "18" in svg


def test_invalid_media_mime_and_base64_are_rejected():
    conversation = "# Slide\nContent."
    with __import__("pytest").raises(PresentationInputError, match="MIME"):
        build_offline_presentation(
            conversation=conversation,
            title="Test",
            media=[{"kind": "image", "mime_type": "text/html", "data_base64": "PHNjcmlwdD4=", "slide_index": 1}],
        )
    with __import__("pytest").raises(PresentationInputError, match="base64"):
        build_offline_presentation(
            conversation=conversation,
            title="Test",
            media=[{"kind": "image", "mime_type": "image/png", "data_base64": "not-base64!", "slide_index": 1}],
        )


def test_api_outline_and_html_export():
    payload = {"title": "GGE report", "conversation": "# Summary\nResults are preliminary."}
    outline = client.post("/api/v1/presentations/outline", json=payload)
    assert outline.status_code == 200
    assert outline.json()["method"] == "deterministic_extractive_structuring"
    export = client.post("/api/v1/presentations/export/html", json=payload)
    assert export.status_code == 200
    assert export.headers["content-type"].startswith("text/html")
    assert 'filename="GGE_report.html"' in export.headers["content-disposition"]
    assert "Results are preliminary." in export.text


def test_chart_can_be_added_to_a_presentation():
    payload = {
        "title": "Rainfall",
        "conversation": "# Annual rainfall\nRainfall comparison.",
        "media": [{
            "kind": "chart",
            "title": "Rainfall by month",
            "labels": ["Jan", "Feb"],
            "values": [12, 18],
            "slide_index": 1,
        }],
    }
    response = client.post("/api/v1/presentations/export/html", json=payload)
    assert response.status_code == 200
    assert "<svg" in response.text
    assert "Rainfall by month" in response.text


def test_empty_conversation_is_rejected():
    response = client.post(
        "/api/v1/presentations/outline",
        json={"title": "Empty", "conversation": " "},
    )
    assert response.status_code == 422


def test_workspace_exposes_presentation_studio():
    response = client.get("/")
    assert response.status_code == 200
    assert "Conversation-to-Presentation Studio" in response.text
    assert "/api/v1/presentations/export/html" in response.text
