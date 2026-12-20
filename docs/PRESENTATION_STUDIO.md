# Conversation-to-Presentation Studio

**Status:** initial extractive HTML presentation exporter; draft feature branch.

## User workflow

1. Supply a conversation or research narrative as plain text.
2. Request an outline from `POST /api/v1/presentations/outline`.
3. Attach approved media and source references.
4. Export a self-contained offline HTML presentation from `POST /api/v1/presentations/export/html`.
5. Open the HTML file in a modern browser, navigate by keyboard/buttons and print to PDF.

## Supported content

- Conversation text structured around Markdown headings and paragraphs.
- Image and map-image attachments (PNG, JPEG, WebP; GIF for image).
- Audio attachments (MP3, WAV, OGG, WebM).\n- Numeric charts rendered as inline SVG (1–12 labels/values).
- Video attachments (MP4, WebM).
- Numeric chart rendering as inline SVG through the service chart renderer.
- Source/reference text on the closing slide.
- Responsive layout, keyboard navigation, accessible control labels and print stylesheet.

The first API iteration accepts image/map/audio/video attachments as base64 media on the content slide selected by `slide_index). The current conversation parser uses deterministic extractive structuring, not a generative model. It does not infer new claims or verify citations.

## Safety and resource limits

- Maximum conversation: 100,000 characters.
- Maximum 20 media items; 12 MiB each and 24 MiB combined.
- MIME types are allowlisted; arbitrary HTML, scripts, SVG and remote URLs are not accepted as media.
- Text is HTML-escaped. Media is embedded as data URIs; the generated deck has no external runtime dependency.
- Browser media codec support varies by device and browser. MP4/WebM and audio codecs must be tested on target platforms.
- Never put confidential or personal data in an exported deck unless the user is authorised to share it.
- Source strings are displayed as supplied; this is not DOI/URL verification or evidence grading.

## Deliberate limitations

This is not yet AI-generated narrative design, OCR, transcription, TTS, video editing, automatic map rendering, embedded PowerPoint audio/video, PDF generation, PPTX generation, collaborative editing or presentation storage. The HTML export can be printed to PDF by the browser. Chart rendering helper is ready for API integration in a follow-up; the initial conversation parser does not fabricate chart data.

## Next stages

- Connect selected conversation turns, GGE research records, dataset provenance and analysis outputs without losing source references.
- Add explicit slide editing/reordering and themes.
- Add PPTX export with images and charts; define a documented media-link/embedding policy for audio/video.
- Add PDF export and optional narrated presentation using user-approved speech providers.
- Add GeoJSON map panels, 3D scenes and animation/video assets.
- Add model-assisted storytelling behind provider adapters, with claim-level citations, uncertainty labels, human review and opt-in provider disclosure.
- Add authentication, tenant isolation, retention, quotas and malware scanning before production multi-user uploads.

No third-party presentation library, external service, paid API, font, image or media asset is bundled by this feature.
