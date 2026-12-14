# Document Intelligence and Voice Interface

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

## Document intake
The MVP accepts UTF-8 TXT, Markdown, CSV and JSON files up to 10 MiB. It assigns a random identifier, computes SHA-256 and stores files in a quarantine directory. Client filenames are metadata only and never filesystem paths. Uploads are not executed and embedded instructions are untrusted data.

Configure a private, non-web-accessible upload directory and encrypted storage. Production deployment requires authentication, tenant ownership, quotas, malware scanning, retention and deletion controls before accepting untrusted users.

## Synthesis
The MVP returns an extractive line preview and counts. It is not yet semantic multi-document synthesis, OCR, PDF/DOCX parsing, citation-grade extraction or factual verification. Planned stages:
1. Parse PDF/DOCX in isolated workers; OCR scanned pages.
2. Preserve page/paragraph source references and quotations.
3. Chunk, deduplicate and access-filter indexed documents.
4. Synthesize across sources with claim-level citations, disagreement detection and missing-evidence notices.
5. Human review and report export.

## Voice
Provider-neutral design:
- Speech-to-text converts audio into a visible transcript.
- Users can correct transcripts before submission.
- Text-to-speech reads approved responses.
- Language and locale are explicit; users can mute, stop and delete recordings.
- Voice commands cannot bypass authentication, confirmation or role permissions.
- Audio retention is off by default unless explicitly enabled and disclosed.

No STT/TTS provider or audio endpoint is bundled yet. Provider selection must consider language coverage, data residency, retention, accessibility and cost.
