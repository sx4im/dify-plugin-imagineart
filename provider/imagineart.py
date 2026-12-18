"""Tool provider entry point: validates the ImagineArt API key."""

from __future__ import annotations

from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from utils.imagineart_client import ImagineArtClient, ImagineArtError


class ImagineArtProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        try:
            ImagineArtClient(credentials.get("imagine_api_key", "")).validate_key()
        except ImagineArtError as error:
            raise ToolProviderCredentialValidationError(error.message) from error
