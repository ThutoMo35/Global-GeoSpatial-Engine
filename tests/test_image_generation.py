import asyncio
import base64
import io
import json

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.services import image_generation


client = TestClient(app)


def test_native_resolution_validation_and_limits():
    assert image_generation.validate_output_size("3840x2160") == (3840, 2160)
    assert image_generation.validate_output_size("2160x3840") == (2160, 3840)
    with pytest.raises(ValueError, match="multiples of 16"):
        image_generation.validate_output_size("1025x1024")
    with pytest.raises(ValueError, match="pixel count"):
        image_generation.validate_output_size("512x512")
    with pytest.raises(ValueError, match="supported outputs"):
        image_generation.validate_output_size("10000x10000")


@pytest.mark.parametrize(
    ("size", "expected_tiles"),
    [("7680x4320", 6), ("4320x7680", 6), ("7680x7680", 9)],
)
def test_8k_tile_plans_cover_canvas_with_bounded_native_tiles(size, expected_tiles):
    width, height = image_generation.validate_output_size(size)
    tiles = image_generation.plan_8k_tiles(width, height)
    assert len(tiles) == expected_tiles
    assert all(tile["width"] * tile["height"] <= 8_294_400 for tile in tiles)
    assert all(max(tile["width"], tile["height"]) <= 3840 for tile in tiles)
    assert max(tile["x"] + tile["width"] for tile in tiles) == width
    assert max(tile["y"] + tile["height"] for tile in tiles) == height


def test_8k_requires_explicit_cost_confirmation():
    with pytest.raises(ValueError, match="confirm_tiled_cost"):
        image_generation._validate_request({
            "prompt": "A detailed landscape",
            "size": "7680x4320",
            "confirm_tiled_cost": False,
        })


def test_image_capabilities_endpoint_and_generation_gate(monkeypatch):
    monkeypatch.delenv("GGE_IMAGE_GENERATION_ENABLED", raising=False)
    response = client.get("/api/v1/images/capabilities")
    assert response.status_code == 200
    assert response.json()["native_max_edge_px"] == 3840
    assert response.json()["enabled"] is False
    generated = client.post("/api/v1/images/generate", json={"prompt": "A detailed landscape"})
    assert generated.status_code == 503


def _png_payload(size):
    buffer = io.BytesIO()
    Image.new("RGB", size, (30, 90, 150)).save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


class _FakeResponse:
    status_code = 200

    def __init__(self, encoded):
        self.content = json.dumps({"data": [{"b64_json": encoded}]}).encode()

    def json(self):
        return json.loads(self.content)


class _FakeAsyncClient:
    def __init__(self, *args, **kwargs):
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def post(self, url, headers, json):
        width, height = (int(part) for part in json["size"].split("x"))
        self.calls.append(json)
        return _FakeResponse(_png_payload((width, height)))


def test_native_generation_uses_mock_provider_and_persists_asset(monkeypatch, tmp_path):
    monkeypatch.setenv("GGE_IMAGE_GENERATION_ENABLED", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-not-a-real-key")
    monkeypatch.setenv("GGE_IMAGE_OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(image_generation.httpx, "AsyncClient", _FakeAsyncClient)
    result = asyncio.run(image_generation.generate_image({
        "prompt": "A detailed Botswana savanna landscape",
        "size": "1024x1024",
        "quality": "max",
        "complexity": "high",
        "output_format": "png",
        "background": "opaque",
    }))
    assert result["resolution_mode"] == "native_generation"
    assert result["provider_requests"] == 1
    assert image_generation.read_asset_metadata(result["asset_id"])["width"] == 1024
    assert image_generation.image_asset_path(result["asset_id"]).is_file()


def test_8k_generation_composes_six_native_tiles(monkeypatch, tmp_path):
    monkeypatch.setenv("GGE_IMAGE_GENERATION_ENABLED", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-not-a-real-key")
    monkeypatch.setenv("GGE_IMAGE_OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(image_generation.httpx, "AsyncClient", _FakeAsyncClient)
    result = asyncio.run(image_generation.generate_image({
        "prompt": "A continuous aerial landscape with rivers and woodland",
        "size": "7680x4320",
        "quality": "high",
        "complexity": "high",
        "output_format": "jpeg",
        "background": "opaque",
        "confirm_tiled_cost": True,
    }))
    assert result["resolution_mode"] == "tiled_native_generation"
    assert result["tile_count"] == 6
    with Image.open(image_generation.image_asset_path(result["asset_id"])) as image:
        assert image.size == (7680, 4320)


def test_image_asset_metadata_cannot_select_untrusted_file_extension(monkeypatch, tmp_path):
    import uuid

    asset_id = str(uuid.uuid4())
    monkeypatch.setenv("GGE_IMAGE_OUTPUT_DIR", str(tmp_path))
    (tmp_path / f"{asset_id}.metadata.json").write_text(
        json.dumps({"asset_id": asset_id, "output_format": "../../README.md"}),
        encoding="utf-8",
    )
    with pytest.raises(FileNotFoundError):
        image_generation.image_asset_path(asset_id)
