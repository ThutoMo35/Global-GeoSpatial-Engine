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
- Audio attachments (MP3, WAV, OGG, WebM).
- Video attachments (MP4, WebM).
- Numeric charts rendered as inline SVG from 1–12 explicit labels and values.
- Source/reference text on the closing slide.
- A dedicated recommendations slide when explicit recommendations are present under recognised headings (`Recommendations`, `Recommended Actions`, `Next Steps`, `Proposed Actions`, `Mitigation Actions`, `Priority Actions`). Recommendations are extractive and retain their source-section label in the outline response; no recommendations are fabricated when none are found.
- Basic media file-signature checks in addition to MIME allowlists and encoded-size limits. These checks reject obvious MIME spoofing but are not a substitute for full media decoding or malware scanning.
- Responsive layout, keyboard navigation, accessible controls and print stylesheet.

The first API iteration accepts image/map/audio/video attachments as base64 media on the content slide selected by `slide_index`. Chart items supply explicit `labels` and `values`. The conversation parser uses deterministic extractive structuring, not a generative model. It does not infer new claims or verify citations.

## Safety and resource limits

- Maximum conversation: 100,000 characters.
- Maximum 20 media items; 12 MiB each and 24 MiB combined.
- MIME types are allowlisted and checked against basic file signatures; arbitrary HTML, scripts, SVG and remote URLs are not accepted as media. Signature checks do not prove that a file is fully decodable or safe.
- Text is HTML-escaped. Media is embedded as data URIs; the generated deck has no external runtime dependency.
- Browser media codec support varies by device and browser. MP4/WebM and audio codecs must be tested on target platforms.
- Never put confidential or personal data in an exported deck unless the user is authorised to share it.
- Source strings are displayed as supplied; this is not DOI/URL verification or evidence grading.

## Deliberate limitations

This is not yet AI-generated narrative design, OCR, transcription, TTS, video editing, automatic vector-map rendering, embedded PowerPoint audio/video, native PDF generation, PPTX generation, collaborative editing or presentation storage. The HTML export can be printed to PDF by the browser. Chart data must be supplied explicitly; the parser does not fabricate measurements.

## Browser and offline validation

A Playwright end-to-end workflow is provided in `.github/workflows/presentation-browser.yml`. It runs Chromium, Firefox and WebKit on Linux and exercises the actual GGE UI: representative research conversation, explicit recommendations, chart data, ordinary image, dedicated map imagery, WAV audio and MP4 video, HTML download, local-file opening with network disabled, image decoding, slide navigation, keyboard controls and print stylesheet. It uploads per-browser observations as CI artifacts.

This automated matrix is not the same as testing branded Google Chrome, Microsoft Edge or Safari on their native operating systems. Codec support and audio/video metadata outcomes are recorded per engine, but the current test does not fail when a browser reports an unsupported codec or media decode error; successful matrix status therefore does not certify audio/video playback. Manual playback validation on supported target browsers, Windows/macOS and target mobile devices remains a release task. The test checks that the offline file makes no HTTP(S) requests.

## Validation stage (in progress)

Track the end-to-end validation matrix in [GitHub issue #16](https://github.com/ThutoMo35/Global-GeoSpatial-Engine/issues/16), and production security/operations gates in [issue #17](https://github.com/ThutoMo35/Global-GeoSpatial-Engine/issues/17). It covers representative GGE research conversations, map imagery, charts, audio/video, malformed and MIME-spoofed files, resource-limit boundaries, full UI-to-export workflow, offline operation, browser/codec compatibility, accessibility and security. Automated CI results must not be presented as proof of real-browser compatibility.

## Next stages

- Connect selected conversation turns, GGE research records, dataset provenance and analysis outputs without losing source references.
- Add explicit slide editing/reordering, themes and presenter notes.
- Add PPTX export and a documented audio/video embedding compatibility policy.
- Add native PDF export, GeoJSON/3D map panels, animation and narrated presentation adapters.
- Add model-assisted storytelling behind provider adapters, with claim-level citations, uncertainty labels, human review and opt-in provider disclosure.
- Add authentication, tenant isolation, retention, quotas and malware scanning before production multi-user uploads.

No third-party presentation library, external service, paid API, font, image or media asset is bundled by this feature.
