from __future__ import annotations

from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.base import ImagineArtMixin


class ImagineArtGenerateFrameVideoTool(ImagineArtMixin, Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        yield from self._run(
            lambda client: client.generate_frame_video(
                image_url=tool_parameters.get("image_url") or "",
                audio_url=tool_parameters.get("audio_url") or "",
                resolution=tool_parameters.get("resolution") or "720p",
                prompt=tool_parameters.get("prompt") or "",
            )
        )
