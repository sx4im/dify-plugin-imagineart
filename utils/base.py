from __future__ import annotations

from collections.abc import Callable, Generator
from typing import Any

from dify_plugin.entities.tool import ToolInvokeMessage

from utils.imagineart_client import ImagineArtClient, ImagineArtError


class ImagineArtMixin:
    """Shared invoke handling: run one client call and yield its result."""

    runtime: Any

    def create_json_message(self, obj: dict[str, Any]) -> ToolInvokeMessage: ...
    def create_variable_message(self, name: str, value: Any) -> ToolInvokeMessage: ...
    def create_image_message(self, url: str) -> ToolInvokeMessage: ...
    def create_link_message(self, url: str) -> ToolInvokeMessage: ...
    def create_text_message(self, text: str) -> ToolInvokeMessage: ...

    def _run(
        self, call: Callable[[ImagineArtClient], dict[str, Any]]
    ) -> Generator[ToolInvokeMessage, None, None]:
        try:
            client = ImagineArtClient(self.runtime.credentials.get("imagine_api_key", ""))
            result = call(client)
        except ImagineArtError as error:
            yield self.create_text_message(f"ImagineArt error: {error.message}")
            return
        yield self.create_json_message({**result, "result": result})
        for name, value in result.items():
            yield self.create_variable_message(name, value)
        for url in result.get("image_urls", []):
            yield self.create_image_message(url)
        for url in result.get("video_urls", []):
            yield self.create_link_message(url)
