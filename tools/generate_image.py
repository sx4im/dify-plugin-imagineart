from __future__ import annotations

from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.base import ImagineArtMixin


class ImagineArtGenerateImageTool(ImagineArtMixin, Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        yield from self._run(
            lambda client: client.generate_image(
                model=tool_parameters.get("model") or "imagineart-2.0",
                prompt=tool_parameters.get("prompt") or "",
                aspect_ratio=tool_parameters.get("aspect_ratio") or "",
                style=tool_parameters.get("style") or "",
            )
        )
