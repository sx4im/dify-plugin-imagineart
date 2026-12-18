"""Small client for the ImagineArt API (https://api.imagine.art/v1).

Generation is asynchronous: submit, then poll the generation status
until it completes or fails. Only the standard library is used.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

BASE_URL = "https://api.imagine.art/v1"

IMAGE_MODELS: dict[str, dict[str, Any]] = {
    "imagineart-2.0": {
        "aspect_ratios": ["1:1", "9:16", "16:9", "4:3", "3:4", "2:3", "3:2", "21:9", "4:5", "5:4"],
        "styles": [],
    },
    "imagineart-1.5-pro": {
        "aspect_ratios": ["1:1", "9:16", "16:9", "4:3", "3:4", "1:3", "3:1", "2:3", "3:2"],
        "styles": [
            "grain", "silver", "golden", "arctic", "vivid", "monochrome", "midnight",
            "symmetry", "sunbaked", "dust", "polished", "dread", "bleached", "graphic",
            "neon", "honey", "shadow", "crystal", "kodak", "mist",
        ],
    },
    "imagineart-1.5": {
        "aspect_ratios": ["1:1", "9:16", "16:9", "4:3", "3:4", "1:3", "3:1", "2:3", "3:2"],
        "styles": [
            "grain", "silver", "golden", "arctic", "vivid", "monochrome", "midnight",
            "symmetry", "sunbaked", "dust", "polished", "dread", "bleached", "graphic",
            "neon", "honey", "shadow", "crystal", "kodak", "mist",
        ],
    },
}

EDIT_ASPECT_RATIOS = [
    "auto", "1:1", "9:16", "16:9", "4:3", "3:4", "2:3", "3:2", "21:9", "4:5", "5:4",
]


class ImagineArtError(Exception):
    def __init__(
        self, message: str, retry_after: float | None = None, status: int | None = None
    ) -> None:
        super().__init__(message)
        self.message = message
        self.retry_after = retry_after
        self.status = status


def _check_https_url(value: str, field: str) -> str:
    url = value.strip()
    host = url.split("/")[2] if url.startswith("https://") and len(url.split("/")) > 2 else ""
    if not host or len(url) > 2048 or "@" in host:
        raise ImagineArtError(f"{field} must be a public https URL of at most 2048 characters.")
    return url


class ImagineArtClient:
    def __init__(self, api_key: str) -> None:
        self.api_key = (api_key or "").strip()
        if not self.api_key:
            raise ImagineArtError("An ImagineArt API key is required.")

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(BASE_URL + path, data=body, method=method)
        request.add_header("Authorization", f"Bearer {self.api_key}")
        request.add_header("Accept", "application/json")
        if body is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                parsed = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            message = f"ImagineArt API returned HTTP {error.code}."
            try:
                parsed = json.loads(error.read().decode("utf-8"))
                if isinstance(parsed, dict) and parsed.get("message"):
                    message = str(parsed["message"])
            except Exception:
                pass
            retry_after = None
            if error.code == 429:
                try:
                    retry_after = float(error.headers.get("Retry-After", "3"))
                except (TypeError, ValueError):
                    retry_after = 3.0
            raise ImagineArtError(message, retry_after=retry_after, status=error.code) from error
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise ImagineArtError(f"Could not reach the ImagineArt API: {error}") from error
        except (ValueError, UnicodeDecodeError) as error:
            raise ImagineArtError("The ImagineArt API returned an unreadable response.") from error
        if not isinstance(parsed, dict) or not isinstance(parsed.get("data"), dict):
            raise ImagineArtError("The ImagineArt API returned an unexpected response.")
        return parsed["data"]

    def validate_key(self) -> None:
        self._request("GET", "/usage/balance")

    def _generate(self, kind: str, model: str, model_input: dict[str, Any]) -> dict[str, Any]:
        generation = self._request("POST", f"/{kind}/generate", {"model": model, "input": model_input})
        generation_id = generation.get("id")
        if not generation_id:
            raise ImagineArtError("The ImagineArt API did not return a generation id.")
        interval = 3 if kind == "image" else 5
        deadline = time.monotonic() + 600
        failures = 0
        while generation.get("status") not in ("completed", "failed"):
            if time.monotonic() >= deadline:
                raise ImagineArtError(
                    f"Generation {generation_id} was still running after 10 minutes. "
                    "Check it later in your ImagineArt API history."
                )
            time.sleep(interval)
            try:
                generation = self._request(
                    "GET", f"/generations/{urllib.parse.quote(str(generation_id), safe='')}/status"
                )
                failures = 0
            except ImagineArtError as error:
                # The generation keeps running whatever happens to one poll,
                # so a rate limit, a server error or a dropped connection is
                # retried a few times before giving up. Giving up names the
                # generation so the caller does not resubmit and pay twice.
                if error.retry_after is not None:
                    time.sleep(min(error.retry_after, 30))
                    continue
                failures += 1
                if failures > 5 or (error.status is not None and error.status < 500):
                    raise ImagineArtError(
                        f"Lost track of generation {generation_id}: {error.message} "
                        "Check it in your ImagineArt API history before resubmitting."
                    ) from error
        if generation.get("status") == "failed":
            raise ImagineArtError(
                str(generation.get("message") or generation.get("error") or "The generation failed. Failed generations are refunded.")
            )
        return generation

    @staticmethod
    def _urls(generation: dict[str, Any], field: str) -> list[str]:
        urls = []
        for item in generation.get(field) or []:
            url = item.get("url") if isinstance(item, dict) else item
            if isinstance(url, str) and url:
                urls.append(url)
        if not urls:
            raise ImagineArtError("The generation completed without any output URL.")
        return urls

    def generate_image(self, model: str, prompt: str, aspect_ratio: str = "", style: str = "") -> dict[str, Any]:
        spec = IMAGE_MODELS.get(model)
        if spec is None:
            raise ImagineArtError(f"Unsupported image model: {model}")
        prompt = (prompt or "").strip()
        if not prompt or len(prompt) > 2000:
            raise ImagineArtError("Prompt must be between 1 and 2000 characters.")
        model_input: dict[str, Any] = {"prompt": prompt}
        if aspect_ratio:
            if aspect_ratio not in spec["aspect_ratios"]:
                raise ImagineArtError(
                    f"{model} does not support aspect ratio {aspect_ratio}. "
                    f"Supported: {', '.join(spec['aspect_ratios'])}."
                )
            model_input["aspect_ratio"] = aspect_ratio
        if style:
            if style not in spec["styles"]:
                raise ImagineArtError(f"{model} does not support the style option. Styles work on imagineart-1.5 and imagineart-1.5-pro.")
            model_input["style"] = style
        generation = self._generate("image", model, model_input)
        return {
            "generation_id": generation.get("id", ""),
            "model": model,
            "status": "completed",
            "image_urls": self._urls(generation, "images"),
        }

    def edit_image(self, prompt: str, image_urls: str, aspect_ratio: str = "auto") -> dict[str, Any]:
        prompt = (prompt or "").strip()
        if not prompt or len(prompt) > 2000:
            raise ImagineArtError("Prompt must be between 1 and 2000 characters.")
        urls = [_check_https_url(part, "Image URL") for part in image_urls.replace(",", "\n").splitlines() if part.strip()]
        if not 1 <= len(urls) <= 3:
            raise ImagineArtError("Provide between 1 and 3 image URLs, one per line.")
        if aspect_ratio and aspect_ratio not in EDIT_ASPECT_RATIOS:
            raise ImagineArtError(f"Unsupported aspect ratio: {aspect_ratio}")
        model_input: dict[str, Any] = {"prompt": prompt, "image_urls": urls}
        if aspect_ratio:
            model_input["aspect_ratio"] = aspect_ratio
        generation = self._generate("image", "imagineart-2.0-edit", model_input)
        return {
            "generation_id": generation.get("id", ""),
            "model": "imagineart-2.0-edit",
            "status": "completed",
            "image_urls": self._urls(generation, "images"),
        }

    def generate_frame_video(
        self, image_url: str, audio_url: str, resolution: str = "720p", prompt: str = ""
    ) -> dict[str, Any]:
        if resolution not in ("480p", "720p"):
            raise ImagineArtError("Resolution must be 480p or 720p.")
        model_input: dict[str, Any] = {
            "image_url": _check_https_url(image_url or "", "Image URL"),
            "audio_url": _check_https_url(audio_url or "", "Audio URL"),
            "resolution": resolution,
        }
        prompt = (prompt or "").strip()
        if prompt:
            if len(prompt) > 500:
                raise ImagineArtError("Prompt must be at most 500 characters.")
            model_input["prompt"] = prompt
        generation = self._generate("video", "imagineart-frame-1.0", model_input)
        return {
            "generation_id": generation.get("id", ""),
            "model": "imagineart-frame-1.0",
            "status": "completed",
            "video_urls": self._urls(generation, "videos"),
        }
