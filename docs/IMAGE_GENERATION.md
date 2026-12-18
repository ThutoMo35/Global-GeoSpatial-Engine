# GGE Ultra-Resolution Image Generation

## Overview

GGE provides an opt-in image-generation service through the OpenAI Images API. It uses GPT Image 2.6 Sunburst for detailed, precise visual work and GPT Image 2.6 Flare for faster generation. The service is disabled by default and never stores API credentials in the repository.

## Resolution modes

- **Native mode:** one provider request, with supported dimensions up to 3840 pixels on an edge and 8,294,400 pixels total. A 3840×2160 image is a native 4K output.
- **Tiled 8K mode:** 7680×4320, 4320×7680 or 7680×7680 output assembled from six or nine native model renders. Tiles use overlapping feather blends to reduce hard seams.
- Tiled outputs are composed from independently rendered images. The engine cannot guarantee perfect continuity across tile boundaries; inspect the final image and correct visible seams before professional or public use.
- Tiled mode requires `confirm_tiled_cost=true` because each tile is a separate billable provider request. At most two tile requests run concurrently.

The system records the requested dimensions, model, quality, complexity, format, tile count and prompt hash. It distinguishes native generation from tiled assembly; it does not label ordinary interpolation as AI super-resolution.

## Configuration

Set these variables in the deployment environment or a private `.env` file:

```dotenv
GGE_IMAGE_GENERATION_ENABLED=true
OPENAI_API_KEY=your-private-api-key
GGE_IMAGE_OUTPUT_DIR=var/generated/images
```

Do not commit the key, add it to a URL, or expose it to browser code. Provider organisation verification or account eligibility may be required. Image generation incurs provider charges. Confirm current account pricing and usage limits before enabling the service.

## API

- `GET /api/v1/images/capabilities` — models, quality options, resolution ceilings and feature-gate status.
- `POST /api/v1/images/generate` — generate a native or tiled image.
- `GET /api/v1/images/{asset_id}/metadata` — retrieve generation metadata.
- `GET /api/v1/images/{asset_id}/download` — download the generated asset.

Example 4K request:

```json
{
  "prompt": "A photorealistic, high-detail aerial view of a Botswana river valley at golden hour",
  "model": "gpt-image-2.6-sunburst",
  "size": "3840x2160",
  "quality": "max",
  "complexity": "high",
  "output_format": "png",
  "background": "opaque"
}
```

Example 8K request:

```json
{
  "prompt": "A continuous panoramic aerial landscape with a winding river, woodland and distant hills",
  "model": "gpt-image-2.6-sunburst",
  "size": "7680x4320",
  "quality": "high",
  "complexity": "high",
  "output_format": "png",
  "background": "opaque",
  "confirm_tiled_cost": true
}
```

## Security and deployment limits

- The feature is disabled unless `GGE_IMAGE_GENERATION_ENABLED=true`.
- API keys are read only from server environment variables.
- The provider URL is fixed; callers cannot supply a URL or provider endpoint.
- Native and tiled dimensions are allowlisted and bounded. Provider responses and saved files have size ceilings.
- Output files are stored on the configured local filesystem. Configure private persistent storage and backups for production.
- The current GGE API does not yet provide user authentication, tenant-level asset isolation or per-user spending quotas. Do not expose generation or download endpoints to an untrusted public network until those controls are added.
- Image outputs may contain errors, visual artefacts or inaccurate details. They are not authoritative geospatial observations, survey products, engineering drawings or scientific evidence.

## Test strategy

Unit and API tests mock the provider. CI verifies size validation, tile geometry, explicit cost confirmation, feature gating, metadata persistence, and 8K assembly without making paid network calls.
