"""OpenAI-backed native 4K and tiled 8K image generation for GGE.

The tiled path makes multiple native-resolution generations and feathers their
overlaps. It is not a claim that independently rendered tiles are perfectly
seamless; every assembled image requires visual review.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import io
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from PIL import Image, ImageChops

API_URL = "https://api.openai.com/v1/images/generations"
MODELS = ("gpt-image-2.6-sunburst", "gpt-image-2.6-flare")
QUALITIES = ("low", "medium", "high", "xhigh", "max")
COMPLEXITIES = ("low", "medium", "high")
FORMATS = ("png", "jpeg", "webp")
MAX_PROVIDER_RESPONSE_BYTES = 100 * 1024 * 1024
MAX_IMAGE_BYTES = 250 * 1024 * 1024
MAX_PROVIDER_PARALLELISM = 2


class ImageProviderError(Exception):
    """Sanitised upstream image-provider failure."""


def validate_output_size(size: str) -> tuple[int, int]:
    """Validate a native model size or one of GGE's bounded 8K canvases."""
    if not isinstance(size, str) or not re.fullmatch(r"\d{3,5}x\d{3,5}", size):
        raise ValueError("size must use WIDTHxHEIGHT notation")
    width, height = (int(part) for part in size.split("x"))
    if width % 16 or height % 16:
        raise ValueError("image dimensions must be multiples of 16")
    if width <= 3840 and height <= 3840:
        pixels = width * height
        if not 655_360 <= pixels <= 8_294_400:
            raise ValueError("native image pixel count must be between 655360 and 8294400")
        if max(width, height) / min(width, height) > 3:
            raise ValueError("image aspect ratio must not exceed 3:1")
        return width, height
    if (width, height) in {(7680, 4320), (4320, 7680), (7680, 7680)}:
        return width, height
    raise ValueError(
        "supported outputs are native model sizes up to 3840px per edge or "
        "the bounded 7680x4320, 4320x7680 and 7680x7680 tiled canvases"
    )


def plan_8k_tiles(width: int, height: int) -> list[dict[str, int]]:
    """Return a deterministic overlapping tile grid for supported 8K canvases."""
    if (width, height) == (7680, 4320):
        tile_width, tile_height, columns, rows = 2816, 2304, 3, 2
    elif (width, height) == (4320, 7680):
        tile_width, tile_height, columns, rows = 2304, 2816, 2, 3
    elif (width, height) == (7680, 7680):
        tile_width, tile_height, columns, rows = 2816, 2816, 3, 3
    else:
        raise ValueError("unsupported 8K tiled canvas")
    step_x = (width - tile_width) // (columns - 1)
    step_y = (height - tile_height) // (rows - 1)
    if step_x % 16 or step_y % 16 or step_x >= tile_width or step_y >= tile_height:
        raise ValueError("8K tile geometry is invalid")
    tiles = []
    for row in range(rows):
        for column in range(columns):
            tiles.append({
                "row": row,
                "column": column,
                "x": column * step_x,
                "y": row * step_y,
                "width": tile_width,
                "height": tile_height,
                "overlap_left": tile_width - step_x if column else 0,
                "overlap_top": tile_height - step_y if row else 0,
            })
    return tiles


def capabilities() -> dict[str, Any]:
    return {
        "provider": "OpenAI Images API",
        "models": list(MODELS),
        "quality": list(QUALITIES),
        "complexity": list(COMPLEXITIES),
        "formats": list(FORMATS),
        "native_max_edge_px": 3840,
        "native_max_pixels": 8_294_400,
        "tiled_canvases": ["7680x4320", "4320x7680", "7680x7680"],
        "tiled_generation": "6 or 9 independent native-resolution image requests with feathered overlap",
        "enabled": os.getenv("GGE_IMAGE_GENERATION_ENABLED", "false").lower() == "true",
        "api_key_configured": bool(os.getenv("OPENAI_API_KEY")),
        "parallel_tile_limit": MAX_PROVIDER_PARALLELISM,
        "notice": (
            "8K tiled jobs make 6 or 9 billable provider requests. Tiles are independently "
            "rendered; overlap blending reduces hard seams but cannot guarantee perfect "
            "scene continuity. Review the assembled image before professional use."
        ),
    }


def _validate_request(request: dict[str, Any]) -> tuple[int, int, bool]:
    width, height = validate_output_size(request.get("size", ""))
    tiled = width > 3840 or height > 3840
    if tiled and request.get("confirm_tiled_cost") is not True:
        raise ValueError("8K tiled generation requires confirm_tiled_cost=true")
    if tiled and request.get("background", "opaque") == "transparent":
        raise ValueError("8K tiled generation currently requires an opaque background")
    model = request.get("model", MODELS[0])
    quality = request.get("quality", "max")
    complexity = request.get("complexity", "high")
    output_format = request.get("output_format", "png")
    background = request.get("background", "opaque")
    if model not in MODELS:
        raise ValueError("unsupported image model")
    if quality not in QUALITIES:
        raise ValueError("unsupported image quality")
    if complexity not in COMPLEXITIES:
        raise ValueError("unsupported image complexity")
    if output_format not in FORMATS:
        raise ValueError("unsupported output format")
    if background not in {"opaque", "transparent", "auto"}:
        raise ValueError("background must be opaque, transparent or auto")
    if background == "transparent" and output_format == "jpeg":
        raise ValueError("transparent backgrounds require PNG or WebP output")
    prompt = request.get("prompt")
    if not isinstance(prompt, str) or not 5 <= len(prompt.strip()) <= 12_000:
        raise ValueError("prompt must contain 5 to 12000 characters")
    return width, height, tiled


async def _provider_image(
    client: httpx.AsyncClient,
    api_key: str,
    prompt: str,
    size: str,
    request: dict[str, Any],
) -> bytes:
    body = {
        "model": request["model"],
        "prompt": prompt,
        "size": size,
        "quality": request["quality"],
        "complexity": request["complexity"],
        "output_format": request["output_format"],
        "background": request["background"] if not request.get("_tiled") else "opaque",
        "n": 1,
    }
    try:
        response = await client.post(
            API_URL,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=body,
        )
    except httpx.RequestError as exc:
        raise ImageProviderError("Image provider could not be reached.") from exc
    if len(response.content) > MAX_PROVIDER_RESPONSE_BYTES:
        raise ImageProviderError("Image provider response exceeded the configured size limit.")
    if response.status_code >= 400:
        raise ImageProviderError(f"Image provider returned HTTP {response.status_code}.")
    try:
        payload = response.json()
        encoded = payload["data"][0]["b64_json"]
        image_bytes = base64.b64decode(encoded, validate=True)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise ImageProviderError("Image provider returned an invalid image payload.") from exc
    if not image_bytes or len(image_bytes) > MAX_IMAGE_BYTES:
        raise ImageProviderError("Generated image is empty or exceeds the configured size limit.")
    return image_bytes


def _open_validated_image(image_bytes: bytes, expected_size: tuple[int, int]) -> Image.Image:
    try:
        with Image.open(io.BytesIO(image_bytes)) as source:
            source.load()
            if source.size != expected_size:
                raise ImageProviderError("Image provider returned unexpected image dimensions.")
            return source.convert("RGB")
    except ImageProviderError:
        raise
    except Exception as exc:
        raise ImageProviderError("Image provider returned an unreadable image.") from exc


def _ramp(length: int, horizontal: bool, width: int, height: int) -> Image.Image:
    values = bytes(round(index * 255 / max(length - 1, 1)) for index in range(length))
    if horizontal:
        return Image.frombytes("L", (length, 1), values).resize(
            (length, height), Image.Resampling.BILINEAR
        )
    return Image.frombytes("L", (1, length), values).resize(
        (width, length), Image.Resampling.BILINEAR
    )


def _feather_mask(tile: dict[str, int]) -> Image.Image:
    width, height = tile["width"], tile["height"]
    mask = Image.new("L", (width, height), 255)
    overlap_left, overlap_top = tile["overlap_left"], tile["overlap_top"]
    if overlap_left:
        mask.paste(_ramp(overlap_left, True, width, height), (0, 0))
    if overlap_top:
        vertical = _ramp(overlap_top, False, width, height)
        top_region = ImageChops.multiply(mask.crop((0, 0, width, overlap_top)), vertical)
        mask.paste(top_region, (0, 0))
    return mask


def _compose_tiles(
    tile_specs: list[dict[str, int]],
    tile_bytes: list[bytes],
    width: int,
    height: int,
) -> Image.Image:
    canvas = Image.new("RGB", (width, height))
    for spec, raw in zip(tile_specs, tile_bytes, strict=True):
        tile = _open_validated_image(raw, (spec["width"], spec["height"]))
        canvas.paste(tile, (spec["x"], spec["y"]), _feather_mask(spec))
    return canvas


def _store_asset(
    image: Image.Image,
    request: dict[str, Any],
    width: int,
    height: int,
    tiled: bool,
    tile_count: int,
) -> dict[str, Any]:
    asset_id = str(uuid.uuid4())
    output_dir = Path(os.getenv("GGE_IMAGE_OUTPUT_DIR", "var/generated/images"))
    output_dir.mkdir(parents=True, exist_ok=True)
    output_format = request["output_format"]
    extension = "jpg" if output_format == "jpeg" else output_format
    image_path = output_dir / f"{asset_id}.{extension}"
    metadata_path = output_dir / f"{asset_id}.metadata.json"
    save_options: dict[str, Any] = {"format": output_format.upper()}
    if output_format in {"jpeg", "webp"}:
        save_options["quality"] = 95
        save_options["optimize"] = True
    temporary_path = image_path.with_suffix(image_path.suffix + ".tmp")
    try:
        image.save(temporary_path, **save_options)
        if temporary_path.stat().st_size > MAX_IMAGE_BYTES:
            raise ValueError("final image exceeds the configured 250 MiB limit")
        temporary_path.replace(image_path)
        metadata = {
            "asset_id": asset_id,
            "provider": "openai",
            "model": request["model"],
            "prompt_sha256": hashlib.sha256(request["prompt"].encode("utf-8")).hexdigest(),
            "quality": request["quality"],
            "complexity": request["complexity"],
            "width": width,
            "height": height,
            "output_format": output_format,
            "resolution_mode": "tiled_native_generation" if tiled else "native_generation",
            "tile_count": tile_count,
            "tile_blending": "feathered_overlap" if tiled else "not_applicable",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "review_notice": (
                "Independently rendered tiles may vary at boundaries; visually inspect before use."
                if tiled else "Review generated content and any text before publication."
            ),
        }
        metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        return metadata | {
            "download_url": f"/api/v1/images/{asset_id}/download",
            "metadata_url": f"/api/v1/images/{asset_id}/metadata",
        }
    except Exception:
        temporary_path.unlink(missing_ok=True)
        image_path.unlink(missing_ok=True)
        metadata_path.unlink(missing_ok=True)
        raise


async def generate_image(request: dict[str, Any]) -> dict[str, Any]:
    """Generate a native image or an 8K image assembled from native model tiles."""
    if os.getenv("GGE_IMAGE_GENERATION_ENABLED", "false").lower() != "true":
        raise RuntimeError("Image generation is disabled; set GGE_IMAGE_GENERATION_ENABLED=true.")
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured.")
    width, height, tiled = _validate_request(request)
    specs = plan_8k_tiles(width, height) if tiled else []
    request = {
        "prompt": request["prompt"],
        "model": request.get("model", MODELS[0]),
        "quality": request.get("quality", "max"),
        "complexity": request.get("complexity", "high"),
        "output_format": request.get("output_format", "png"),
        "background": request.get("background", "opaque"),
        "size": request["size"],
        "confirm_tiled_cost": request.get("confirm_tiled_cost", False),
    }
    async with httpx.AsyncClient(timeout=180.0, follow_redirects=False) as client:
        if not tiled:
            raw = await _provider_image(
                client, api_key, request["prompt"], request["size"], request
            )
            image = _open_validated_image(raw, (width, height))
            if request["background"] == "transparent":
                with Image.open(io.BytesIO(raw)) as source:
                    image = source.convert("RGBA")
            tile_count = 1
        else:
            semaphore = asyncio.Semaphore(MAX_PROVIDER_PARALLELISM)

            async def render_tile(spec: dict[str, int]) -> bytes:
                tile_prompt = (
                    f"{request['prompt']}\n\n"
                    f"GGE HIGH-RESOLUTION TILE {spec['row'] + 1},{spec['column'] + 1}. "
                    f"This is one region of a single {width}x{height} image. "
                    f"Global pixel origin: x={spec['x']}, y={spec['y']}; "
                    f"tile size: {spec['width']}x{spec['height']}. "
                    "Keep subject scale, lighting, perspective, palette and visual style "
                    "consistent with the whole composition. Let scene elements continue "
                    "naturally beyond tile edges. Do not add borders, tile labels, grids or captions."
                )
                async with semaphore:
                    tile_request = request | {"_tiled": True}
                    return await _provider_image(
                        client,
                        api_key,
                        tile_prompt,
                        f"{spec['width']}x{spec['height']}",
                        tile_request,
                    )

            rendered = await asyncio.gather(*(render_tile(spec) for spec in specs))
            image = await asyncio.to_thread(_compose_tiles, specs, list(rendered), width, height)
            tile_count = len(specs)
    result = await asyncio.to_thread(
        _store_asset, image, request, width, height, tiled, tile_count
    )
    result["provider_requests"] = tile_count
    result["cost_notice"] = (
        f"This job made {tile_count} provider request(s); check your provider usage and billing."
    )
    return result


def read_asset_metadata(asset_id: str) -> dict[str, Any]:
    if not re.fullmatch(r"[0-9a-f-]{36}", asset_id):
        raise FileNotFoundError("image asset not found")
    path = Path(os.getenv("GGE_IMAGE_OUTPUT_DIR", "var/generated/images")) / f"{asset_id}.metadata.json"
    if not path.is_file():
        raise FileNotFoundError("image asset not found")
    return json.loads(path.read_text(encoding="utf-8"))


def image_asset_path(asset_id: str) -> Path:
    metadata = read_asset_metadata(asset_id)
    output_format = metadata.get("output_format")
    if output_format not in FORMATS:
        raise FileNotFoundError("image asset not found")
    extension = "jpg" if output_format == "jpeg" else output_format
    path = Path(os.getenv("GGE_IMAGE_OUTPUT_DIR", "var/generated/images")) / f"{asset_id}.{extension}"
    if not path.is_file():
        raise FileNotFoundError("image asset not found")
    return path
