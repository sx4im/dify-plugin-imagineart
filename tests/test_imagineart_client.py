"""Mocked tests for the ImagineArt client. No network, no API key.

Run from the plugin root: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils import imagineart_client as ic  # noqa: E402


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._body = json.dumps(payload).encode()

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None


def http_error(code: int, payload: dict, headers: dict | None = None) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        "https://api.imagine.art/v1/x",
        code,
        "error",
        headers or {},
        io.BytesIO(json.dumps(payload).encode()),
    )


class ClientTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = ic.ImagineArtClient("test-key")
        self.requests: list[tuple[str, str, dict | None]] = []

    def run_with(self, responses: list) -> object:
        queue = list(responses)

        def fake_urlopen(request, timeout=None):
            body = json.loads(request.data.decode()) if request.data else None
            self.requests.append((request.get_method(), request.full_url, body))
            self.assertEqual(request.headers.get("Authorization"), "Bearer test-key")
            item = queue.pop(0)
            if isinstance(item, Exception):
                raise item
            return FakeResponse(item)

        with patch.object(ic.urllib.request, "urlopen", fake_urlopen), patch.object(
            ic.time, "sleep", lambda seconds: None
        ):
            return self._call()

    def _call(self) -> object:
        raise NotImplementedError


class GenerateImageTest(ClientTest):
    def _call(self) -> object:
        return self.client.generate_image("imagineart-2.0", "a red car", aspect_ratio="16:9")

    def test_submit_then_poll_until_completed(self) -> None:
        result = self.run_with(
            [
                {"status": "success", "data": {"id": "gen-1", "status": "pending"}},
                {"status": "success", "data": {"id": "gen-1", "status": "processing"}},
                {
                    "status": "success",
                    "data": {"id": "gen-1", "status": "completed", "images": [{"url": "https://cdn.example/a.png"}]},
                },
            ]
        )
        self.assertEqual(result["image_urls"], ["https://cdn.example/a.png"])
        self.assertEqual(result["generation_id"], "gen-1")
        self.assertEqual(
            self.requests[0],
            (
                "POST",
                "https://api.imagine.art/v1/image/generate",
                {"model": "imagineart-2.0", "input": {"prompt": "a red car", "aspect_ratio": "16:9"}},
            ),
        )
        self.assertEqual(self.requests[1][1], "https://api.imagine.art/v1/generations/gen-1/status")

    def test_failed_generation_raises(self) -> None:
        with self.assertRaises(ic.ImagineArtError):
            self.run_with(
                [
                    {"status": "success", "data": {"id": "gen-2", "status": "pending"}},
                    {"status": "success", "data": {"id": "gen-2", "status": "failed"}},
                ]
            )

    def test_rate_limited_poll_retries(self) -> None:
        result = self.run_with(
            [
                {"status": "success", "data": {"id": "gen-3", "status": "pending"}},
                http_error(429, {"status": "error", "message": "slow down"}, {"Retry-After": "1"}),
                {
                    "status": "success",
                    "data": {"id": "gen-3", "status": "completed", "images": [{"url": "https://cdn.example/b.png"}]},
                },
            ]
        )
        self.assertEqual(result["status"], "completed")

    def test_transient_poll_failures_retry(self) -> None:
        result = self.run_with(
            [
                {"status": "success", "data": {"id": "gen-4", "status": "pending"}},
                http_error(502, {"status": "error", "message": "bad gateway"}),
                urllib.error.URLError("connection reset"),
                {
                    "status": "success",
                    "data": {"id": "gen-4", "status": "completed", "images": [{"url": "https://cdn.example/c.png"}]},
                },
            ]
        )
        self.assertEqual(result["status"], "completed")

    def test_persistent_poll_failure_names_the_generation(self) -> None:
        with self.assertRaisesRegex(ic.ImagineArtError, "gen-5"):
            self.run_with(
                [{"status": "success", "data": {"id": "gen-5", "status": "pending"}}]
                + [http_error(503, {"status": "error", "message": "down"})] * 6
            )

    def test_api_error_message_surfaces(self) -> None:
        with self.assertRaisesRegex(ic.ImagineArtError, "Out of credits"):
            self.run_with([http_error(402, {"status": "error", "code": 1210, "message": "Out of credits"})])


class ValidationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = ic.ImagineArtClient("test-key")

    def test_style_rejected_on_2_0(self) -> None:
        with self.assertRaisesRegex(ic.ImagineArtError, "does not support the style"):
            self.client.generate_image("imagineart-2.0", "x", style="vivid")

    def test_ratio_rejected_for_model(self) -> None:
        with self.assertRaisesRegex(ic.ImagineArtError, "does not support aspect ratio 21:9"):
            self.client.generate_image("imagineart-1.5", "x", aspect_ratio="21:9")

    def test_edit_url_count_and_scheme(self) -> None:
        with self.assertRaisesRegex(ic.ImagineArtError, "between 1 and 3"):
            self.client.edit_image("make it blue", "\n".join(["https://a.example/1.png"] * 4))
        with self.assertRaisesRegex(ic.ImagineArtError, "public https URL"):
            self.client.edit_image("make it blue", "http://a.example/1.png")

    def test_frame_video_resolution(self) -> None:
        with self.assertRaisesRegex(ic.ImagineArtError, "480p or 720p"):
            self.client.generate_frame_video("https://a.example/i.png", "https://a.example/a.mp3", "1080p")

    def test_empty_key(self) -> None:
        with self.assertRaises(ic.ImagineArtError):
            ic.ImagineArtClient("  ")


class EditAndVideoTest(ClientTest):
    def test_edit_image_payload(self) -> None:
        self._call = lambda: self.client.edit_image(
            "make the sky clear", "https://a.example/1.png\nhttps://a.example/2.png"
        )
        result = self.run_with(
            [
                {"status": "success", "data": {"id": "gen-4", "status": "pending"}},
                {
                    "status": "success",
                    "data": {"id": "gen-4", "status": "completed", "images": [{"url": "https://cdn.example/c.png"}]},
                },
            ]
        )
        self.assertEqual(result["model"], "imagineart-2.0-edit")
        self.assertEqual(
            self.requests[0][2],
            {
                "model": "imagineart-2.0-edit",
                "input": {
                    "prompt": "make the sky clear",
                    "image_urls": ["https://a.example/1.png", "https://a.example/2.png"],
                    "aspect_ratio": "auto",
                },
            },
        )

    def test_frame_video_payload(self) -> None:
        self._call = lambda: self.client.generate_frame_video(
            "https://a.example/i.png", "https://a.example/a.mp3", "480p", "smile"
        )
        result = self.run_with(
            [
                {"status": "success", "data": {"id": "gen-5", "status": "pending"}},
                {
                    "status": "success",
                    "data": {"id": "gen-5", "status": "completed", "videos": [{"url": "https://cdn.example/v.mp4"}]},
                },
            ]
        )
        self.assertEqual(result["video_urls"], ["https://cdn.example/v.mp4"])
        self.assertEqual(self.requests[0][1], "https://api.imagine.art/v1/video/generate")
        self.assertEqual(
            self.requests[0][2],
            {
                "model": "imagineart-frame-1.0",
                "input": {
                    "image_url": "https://a.example/i.png",
                    "audio_url": "https://a.example/a.mp3",
                    "resolution": "480p",
                    "prompt": "smile",
                },
            },
        )

    def test_validate_key_hits_balance(self) -> None:
        self._call = lambda: self.client.validate_key()
        self.run_with([{"status": "success", "data": {"credits": 10}}])
        self.assertEqual(self.requests[0][1], "https://api.imagine.art/v1/usage/balance")


if __name__ == "__main__":
    unittest.main()
