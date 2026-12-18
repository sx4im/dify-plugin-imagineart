from __future__ import annotations

from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.base import ImagineArtMixin


class ImagineArtEditImageTool(ImagineArtMixin, Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        yield from self._run(
            lambda client: client.edit_image(
                prompt=tool_parameters.get("prompt") or "",
                image_urls=tool_parameters.get("image_urls") or "",
                aspect_ratio=tool_parameters.get("aspect_ratio") or "auto",
            )
        )
