"""Real-browser end-to-end test for the GGE Presentation Studio.

The test exports an actual UI-created presentation, opens it as a local file with
network access disabled, and records browser codec capability observations.
"""
from __future__ import annotations

import json
import os
import subprocess
import wave
from pathlib import Path

from PIL import Image, ImageDraw
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright


def _png_bytes(label: str) -> bytes:
    from io import BytesIO

    image = Image.new("RGB", (320, 180), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((12, 12, 308, 168), outline="navy", width=4)
    draw.line((25, 140, 95, 85, 160, 120, 235, 45, 290, 70), fill="green", width=5)
    draw.text((20, 20), label, fill="black")
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def _wav_bytes() -> bytes:
    from io import BytesIO
    import math
    import struct

    output = BytesIO()
    sample_rate = 8000
    with wave.open(output, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        samples = b"".join(
            struct.pack("<h", int(5000 * math.sin(2 * math.pi * 440 * i / sample_rate)))
            for i in range(sample_rate // 2)
        )
        wav.writeframes(samples)
    return output.getvalue()


def _mp4_path(directory: Path) -> Path:
    target = directory / "gge-smoke-video.mp4"
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", "color=c=navy:s=160x90:d=1:r=5",
            "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(target),
        ],
        check=True,
        timeout=30,
    )
    return target


def test_presentation_studio_full_workflow_and_offline_browser(tmp_path: Path) -> None:
    browser_name = os.environ.get("GGE_BROWSER", "chromium")
    base_url = os.environ.get("GGE_BASE_URL", "http://127.0.0.1:8765")
    report_dir = Path(os.environ.get("GGE_BROWSER_REPORT_DIR", "artifacts"))
    report_dir.mkdir(parents=True, exist_ok=True)

    map_image = _png_bytes("GGE map tile")
    evidence_image = _png_bytes("GGE chart evidence")
    audio = _wav_bytes()
    video_path = _mp4_path(tmp_path)

    observations: dict[str, object] = {
        "browser": browser_name,
        "workflow": "UI export then offline local-file playback",
    }

    with sync_playwright() as playwright:
        browser_type = getattr(playwright, browser_name)
        browser = browser_type.launch(headless=True)
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()
        page.goto(base_url, wait_until="domcontentloaded")
        page.locator("#presentationTitle").fill("GGE Field Research Validation")
        page.locator("#presentationConversation").fill(
            "# Background\nBotswana rainfall and station coverage assessment.\n\n"
            "# Findings\nSatellite rainfall estimates show spatial variability.\n\n"
            "# Recommendations\n- Validate satellite estimates against gauge observations.\n"
            "- Expand station coverage in data-sparse areas.\n"
        )
        page.locator("#presentationSources").fill(
            "GGE synthetic validation fixture; clearly labelled test data."
        )
        page.locator("#presentationCharts").fill(
            '[{"title":"Monthly rainfall","labels":["Jan","Feb","Mar"],'
            '"values":[12,18,9],"slide_index":1}]'
        )
        page.locator("#presentationMedia").set_input_files(
            [
                {
                    "name": "evidence.png",
                    "mimeType": "image/png",
                    "buffer": evidence_image,
                },
                {
                    "name": "field-audio.wav",
                    "mimeType": "audio/wav",
                    "buffer": audio,
                },
                {
                    "name": "field-video.mp4",
                    "mimeType": "video/mp4",
                    "buffer": video_path.read_bytes(),
                },
            ]
        )
        page.locator("#presentationMapMedia").set_input_files(
            {
                "name": "map_reference.png",
                "mimeType": "image/png",
                "buffer": map_image,
            }
        )

        page.locator("#presentationOutline").click()
        page.wait_for_function(
            "() => document.querySelector('#presentationResult').textContent.includes('recommendations_status')"
        )
        outline = json.loads(page.locator("#presentationResult").inner_text())
        assert outline["recommendations_status"] == "extracted"
        assert len(outline["recommendations"]) == 2

        with page.expect_download() as download_info:
            page.locator("#presentationExport").click()
        download = download_info.value
        exported = tmp_path / download.suggested_filename
        download.save_as(exported)
        html_text = exported.read_text(encoding="utf-8")
        for required in (
            "Validate satellite estimates against gauge observations.",
            "Expand station coverage in data-sparse areas.",
            "data:image/png;base64,",
            "data:audio/wav;base64,",
            "data:video/mp4;base64,",
            "<svg",
            "Recommendations",
        ):
            assert required in html_text

        # Open the downloaded deck itself, not a server-rendered preview.
        offline_page = context.new_page()
        requests: list[str] = []
        offline_page.on("request", lambda request: requests.append(request.url))
        context.set_offline(True)
        offline_page.goto(exported.as_uri(), wait_until="load")
        assert offline_page.locator(".slide").count() >= 4
        assert offline_page.locator(".slide.active").count() == 1
        assert offline_page.locator("h1").first.inner_text() == "GGE Field Research Validation"
        assert offline_page.locator("svg[role='img']").count() == 1
        assert offline_page.locator("img").count() == 2
        assert offline_page.locator("audio").count() == 1
        assert offline_page.locator("video").count() == 1

        # Images are lazy-loaded. Activate the content slide that contains the
        # chart and media before asserting their offline decoding.
        offline_page.locator("#next").click()
        offline_page.wait_for_function(
            "() => [...document.querySelectorAll('img')].every(image => image.complete && image.naturalWidth > 0 && image.naturalHeight > 0)"
        )
        image_results = offline_page.locator("img").evaluate_all(
            "nodes => nodes.map(n => ({complete:n.complete,width:n.naturalWidth,height:n.naturalHeight}))"
        )
        assert all(item["complete"] and item["width"] > 0 and item["height"] > 0 for item in image_results)
        assert offline_page.locator(".slide.active").count() == 1

        # Exercise slide navigation and keyboard control in the offline file.
        offline_page.keyboard.press("ArrowRight")
        assert offline_page.locator(".slide.active").count() == 1
        offline_page.keyboard.press("ArrowLeft")
        assert offline_page.locator(".slide.active").count() == 1

        # Print stylesheet must expose every slide.
        offline_page.emulate_media(media="print")
        displays = offline_page.locator(".slide").evaluate_all(
            "nodes => nodes.map(n => getComputedStyle(n).display)"
        )
        assert all(value == "block" for value in displays)

        media_playback = offline_page.evaluate(
            """async () => {
              const inspect = element => new Promise(resolve => {
                const type = element.tagName === 'AUDIO' ? 'audio/wav; codecs=1' : 'video/mp4; codecs="avc1.42E01E"';
                const capability = element.canPlayType(type);
                if (!capability) return resolve({capability, outcome:'unsupported'});
                const timer = setTimeout(() => resolve({capability, outcome:'metadata-timeout', readyState:element.readyState}), 4000);
                element.addEventListener('loadedmetadata', () => {
                  clearTimeout(timer);
                  resolve({capability, outcome:'metadata-loaded', duration:element.duration, readyState:element.readyState});
                }, {once:true});
                element.addEventListener('error', () => {
                  clearTimeout(timer);
                  resolve({capability, outcome:'decode-error', mediaError:element.error?.code ?? null});
                }, {once:true});
                element.preload = 'auto';
                element.load();
              });
              return {
                audio: await inspect(document.querySelector('audio')),
                video: await inspect(document.querySelector('video'))
              };
            }"""
        )
        observations.update(
            {
                "user_agent": offline_page.evaluate("navigator.userAgent"),
                "navigator_online_when_offline": offline_page.evaluate("navigator.onLine"),
                "image_map_assets_decoded": image_results,
                "audio_video_playback": media_playback,
                "remote_requests_from_local_deck": [url for url in requests if url.startswith(("http:", "https:"))],
                "slides_print_display": displays,
            }
        )
        assert observations["navigator_online_when_offline"] is False
        assert observations["remote_requests_from_local_deck"] == []

        (report_dir / f"presentation-{browser_name}.json").write_text(
            json.dumps(observations, indent=2), encoding="utf-8"
        )
        browser.close()
