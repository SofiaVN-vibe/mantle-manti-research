from __future__ import annotations

import json
import os
from contextlib import AsyncExitStack
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .config import Settings


class MantleMCPClient:
    """Small client for the MCP server shipped by mantle-agent-scaffold."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._stack: AsyncExitStack | None = None
        self._session: ClientSession | None = None

    async def __aenter__(self) -> "MantleMCPClient":
        self._stack = AsyncExitStack()
        params = StdioServerParameters(
            command=self.settings.mcp_command,
            args=self.settings.mcp_args,
            cwd=str(self.settings.root),
            env={**os.environ, "MANTLE_MCP_TRANSPORT": "stdio"},
        )
        read, write = await self._stack.enter_async_context(stdio_client(params))
        self._session = await self._stack.enter_async_context(ClientSession(read, write))
        await self._session.initialize()
        return self

    async def __aexit__(self, *exc: object) -> None:
        if self._stack:
            await self._stack.aclose()

    async def call(self, name: str, arguments: dict[str, Any] | None = None) -> Any:
        if not self._session:
            raise RuntimeError("MantleMCPClient must be used as an async context manager")
        result = await self._session.call_tool(name, arguments or {})
        texts = [item.text for item in result.content if getattr(item, "type", None) == "text"]
        if not texts:
            return None
        payload = json.loads(texts[0])
        if result.isError:
            raise RuntimeError(f"Mantle MCP {name} failed: {payload}")
        return payload
