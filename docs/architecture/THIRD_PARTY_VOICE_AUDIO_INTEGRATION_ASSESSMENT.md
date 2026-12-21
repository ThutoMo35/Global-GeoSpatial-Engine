# Third-Party Repository Assessment: Voice, Audio and Adjacent Tools

**Status:** assessment only; no third-party source imported  
**Date:** 2026-12-21  
**Target:** GGE 0.7; Botswana initial profile, globally configurable country/language  
**Decision owner:** GGE maintainer

## Executive decision

Proceed with a bounded **voice-ingestion adapter feasibility pilot** using OpenWhispr as the first reference implementation. Do not embed or copy its desktop application into GGE. Treat it as an optional operator-side capture client and keep GGE's backend integration provider-neutral.

Defer VoiceStudio to a separate audio-output/narration evaluation. Do not import its AGPL-3.0 application code or model weights until the exact upstream revision, component licences, model-weight licences and deployment obligations have been reviewed. The VoiceStudio-Labs GitHub project describes itself as a mirror; its README directs contributions to the upstream debpalash/VoiceStudio repository.

Cap may be evaluated later as an independent screen-recording utility for reproducible bug reports and training. Do not make it a GGE runtime dependency. AppFlowy and OpenProject are standalone knowledge/project-management products; integrate by export/API only if a later workflow demonstrates a concrete need. The remaining screenshot entries (OpenSEO, Cal.com, Chatwoot and Open-Higgsfield) are not selected for GGE core integration.

## Source-grounded repository observations

### 1. OpenWhispr — first pilot candidate

Repository: https://github.com/OpenWhispr/openwhispr

The upstream README describes a cross-platform desktop voice-to-text application for macOS, Windows and Linux, using Electron/React. It supports local speech models including Whisper and NVIDIA Parakeet, optional cloud providers, dictation/translation, meeting transcription, notes, audio import, and an API/MCP surface. The README states that the application is MIT-licensed and requires Node.js 24+ for its desktop development workflow.

Important constraints:
- The desktop app is not a native GGE Android field client. The repository describes a separate Expo mobile app; mobile availability and feature entitlement must be tested on the actual target device and must not be inferred from desktop support.
- Cloud processing, calendar integrations, team sharing and API/MCP capabilities are optional surfaces, not assumed requirements.
- Audio may contain personal, community, health, cultural-heritage or sensitive location information. Default the pilot to local/on-device or explicitly self-hosted transcription; no audio should be sent to a third party without a clear operator choice and data-processing review.
- MIT licensing of the application does not automatically license every model, runtime, codec, font or transitive dependency. Generate a component and model-weight inventory for the exact version tested.

### 2. VoiceStudio — deferred candidate

Repository/mirror: https://github.com/VoiceStudio-Labs/VoiceStudio  
Upstream contribution target identified by the mirror: https://github.com/debpalash/VoiceStudio

The mirror README describes a local-first audio application with transcription, speech generation, dubbing and voice workflows. It states that application code is AGPL-3.0. It also warns that model weights and voices have their own licences; the default OmniVoice weights are identified as non-commercial (CC-BY-NC) in the mirror's README. Voice cloning requires the speaker's permission.

Decision:
- No source import or model download in this assessment.
- No use of default non-commercial weights for commercial GGE workloads.
- If later evaluated, first create a per-model licence register, verify provenance and consent, and assess AGPL network-use/source-offer implications for the intended deployment.
- Initial GGE need is speech-to-text and accessible report narration, not voice cloning or unrestricted voice generation.

### 3. Cap — standalone utility only

Repository: https://github.com/CapSoftware/Cap

The README describes screen/camera/microphone recording, editing, sharing, transcripts and self-hosting. The repository licence states that most content is AGPL-3.0, with specific camera/SCAP crate families under MIT and third-party components retaining their own licences.

Potential use: capture a reproducible UI/bug demonstration or operator training clip. Keep it outside the GGE runtime and do not import source until component-level licence review is completed.

### 4. Other screenshot entries

| Name | Assessment | Decision |
|---|---|---|
| AppFlowy | Standalone workspace/knowledge application; no demonstrated need to embed it in GGE core | Defer; consider API/export only |
| OpenProject | Standalone project-management platform | Keep separate |
| Cal.com | Scheduling product, not a geospatial-engine capability | Reject for GGE core |
| Chatwoot | Customer-support/messaging system | Defer; separate service only if support operations require it |
| OpenSEO | SEO tool; no direct spatial-science or research-engine requirement established | Reject for GGE core |
| Open-Higgsfield | Exact repository and component/model licensing not verified from the screenshot alone | Do not import pending exact source identification and licence review |

The screenshot is a discovery lead, not evidence of repository identity, licence, maintenance status, security or suitability. Each unverified entry requires exact upstream repository identification before any implementation decision.

## Proposed GGE integration boundary

Do not couple GGE to an Electron desktop application or vendor-specific MCP server. Define a provider-neutral audio-ingestion contract inside GGE:

1. **Capture/client layer:** optional OpenWhispr desktop client or a future GGE-native mobile recorder. Capture must be user initiated and clearly indicate recording state.
2. **Upload boundary:** use the existing quarantined document/research intake pattern only after checking its current limits and controls. Enforce file-size/duration limits, MIME sniffing, safe decoding, timeouts, rate limits, malware scanning where supported, and retention/deletion policy before production exposure.
3. **Transcription adapter:** provider interface with local/self-hosted Whisper-compatible implementation first. Cloud adapters remain disabled unless separately configured and approved.
4. **Evidence layer:** preserve original media hash, source, capture time and timezone, operator/project scope, language, model/provider/version, model licence, transcript segments, confidence/uncertainty and processing logs.
5. **Geospatial extraction:** coordinates, place names, dates, species, hazards and observations are suggestions only. Preserve the original transcript and require human confirmation before writing spatial features or changing project data.
6. **Research integrity:** transcripts are source material, not verified facts. Claims extracted from speech require provenance and independent corroboration; preserve speaker attribution only where lawful and consented.
7. **Country/language:** country profile and selected language are explicit project settings, not inferred solely from device location. Support multilingual transcripts without silently translating or discarding the original language.
8. **Security:** all media and transcript records must be tenant/project scoped after Phase 2. Do not create a public unauthenticated upload or transcription endpoint.

## Pilot scope and acceptance tests

The first pilot is an adapter spike, not an application merge:

- Define a typed provider-neutral request/response contract and provider capability declaration.
- Accept a bounded audio file from a test fixture; do not require the OpenWhispr desktop application to run inside the GGE API.
- Demonstrate one local/self-hosted transcription path with no external network egress during inference.
- Preserve the original file hash and immutable source metadata.
- Test Setswana and English separately; report actual language support and word/error metrics rather than claiming multilingual accuracy from a marketing list.
- Test noisy field audio, low bandwidth, interrupted upload, malformed media, oversized media, decompression/resource exhaustion and unsupported codecs.
- Test duplicate ingestion, retries, timeout, cancellation, retention and deletion.
- Verify that transcript-derived coordinates and observations remain uncommitted until human confirmation.
- Verify project scoping and audit events once Phase 2 identity controls are implemented.
- Measure CPU/RAM/storage/latency on the actual supported deployment target; do not assume desktop GPU requirements are suitable for the GGE server or Android handset.
- Record software bill of materials, exact commit, dependency licences, model-weight licence and security advisories for every tested component.

### Pilot exit criteria

The pilot can be recommended for a later integration PR only if:
- all acceptance tests pass;
- local/self-hosted mode is demonstrated and network egress is accounted for;
- no unreviewed AGPL or non-commercial model assets are copied into GGE;
- data retention, consent, project scoping and deletion are defined;
- the adapter remains replaceable and does not make GGE dependent on OpenWhispr internals;
- performance is acceptable on a declared target device/server;
- the project maintainer approves the implementation PR.

## Release sequencing and change control

**Phase 1 remains the immediate release gate.** PR #19 is still open and draft. Its validation must pass reproducible image build, Compose validation, hardened runtime smoke tests, SBOM generation and the configured vulnerability policy. The last documented Trivy result in PR #19 reports 0 critical and 62 high findings; those findings require remediation or an evidence-based, owner-approved disposition. This assessment does not waive that gate.

PR #20 (hourly maintenance guardian) is a separate draft change. Its CI tests and lint passed, but scheduled hourly execution starts only after review/merge to the default branch. The workflow monitors GitHub deployment metadata; it does not prove external production health or automatically fix application code.

No third-party application is merged, vendored, installed in production, or deployed by this assessment. No external service is enabled. No secrets or production data are accessed.

## References checked

- OpenWhispr repository and README: https://github.com/OpenWhispr/openwhispr
- VoiceStudio-Labs mirror README and licence notice: https://github.com/VoiceStudio-Labs/VoiceStudio
- VoiceStudio upstream contribution target: https://github.com/debpalash/VoiceStudio
- Cap repository and licence: https://github.com/CapSoftware/Cap
- GGE project metadata and licence: `pyproject.toml`, `LICENSE` (Apache-2.0)
