"""Image generation API with explicit cost and feature gates."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator, model_validator

from app.services.image_generation import (
    ImageProviderError,
    capabilities,
    generate_image,
    image_asset_path,
    read_asset_metadata,
    validate_output_size,
)

router = APIRouter(prefix="/images", tags=["image-generation"])


class ImageGenerationRequest(BaseModel):
    prompt: str = Field(min_length=5, max_length=12000)
    model: Literal["gpt-image-2.6-sunburst", "gpt-image-2.6-flare"] = "gpt-image-2.6-sunburst"
    size: str = "3840x2160"
    quality: Literal["low", "medium", "high", "xhigh", "max"] = "max"
    complexity: Literal["low", "medium", "high"] = "high"
    output_format: Literal["png", "jpeg", "webp"] = "png"
    background: Literal["opaque", "transparent", "auto"] = "opaque"
    confirm_tiled_cost: bool = False

    @field_validator("size")
    @classmethod
    def validate_size(cls, value: str) -> str:
        validate_output_size(value)
        return value

    @model_validator(mode="after")
    def validate_tiled_options(self):
        width, height = validate_output_size(self.size)
        if (width > 3840 or height > 3840) and not self.confirm_tiled_cost:
            raise ValueError("8K tiled generation requires confirm_tiled_cost=true")
        if (width > 3840 or height > 3840) and self.background == "transparent":
            raise ValueError("8K tiled generation currently requires an opaque background")
        return self


@router.get("/capabilities")
def image_capabilities():
    return capabilities()


@router.post("/generate")
async def create_image(payload: ImageGenerationRequest):
    try:
        return await generate_image(payload.model_dump())
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ImageProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/{asset_id}/metadata")
def image_metadata(asset_id: str):
    try:
        return read_asset_metadata(asset_id)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail="Image asset not found.") from exc


@router.get("/{asset_id}/download")
def download_image(asset_id: str):
    try:
        path = image_asset_path(asset_id)
        metadata = read_asset_metadata(asset_id)
    except (FileNotFoundError, ValueError, KeyError) as exc:
        raise HTTPException(status_code=404, detail="Image asset not found.") from exc
    media_type = "image/jpeg" if metadata["output_format"] == "jpeg" else f"image/{metadata['output_format']}"
    return FileResponse(path, media_type=media_type, filename=path.name)
