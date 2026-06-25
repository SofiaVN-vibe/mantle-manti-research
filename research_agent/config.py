from __future__ import annotations

import os
import shlex
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    root: Path
    openai_api_key: str
    openai_model: str
    openai_base_url: str | None
    mcp_command: str
    mcp_args: list[str]
    snapshot_file: Path
    request_timeout: float
    ecosystem_snapshot_file: Path | None = None
    llm_provider: str = "openai"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-haiku-4-5-20251001"
    anthropic_base_url: str | None = None


def load_settings(root: Path | None = None) -> Settings:
    root = (root or Path(__file__).resolve().parents[1]).resolve()
    load_dotenv(root / ".env")
    snapshot = Path(os.getenv("RESEARCH_SNAPSHOT_FILE", ".data/metric_snapshots.jsonl"))
    if not snapshot.is_absolute():
        snapshot = root / snapshot
    ecosystem_snapshot = Path(os.getenv("ECOSYSTEM_SNAPSHOT_FILE", ".data/ecosystem_updates.jsonl"))
    if not ecosystem_snapshot.is_absolute():
        ecosystem_snapshot = root / ecosystem_snapshot
    return Settings(
        root=root,
        openai_api_key=os.getenv("OPENAI_API_KEY", "ollama"),
        openai_model=os.getenv("OPENAI_MODEL", "qwen3:4b"),
        openai_base_url=os.getenv("OPENAI_BASE_URL", "http://localhost:11434/v1") or None,
        mcp_command=os.getenv("MANTLE_MCP_COMMAND", "node"),
        mcp_args=shlex.split(os.getenv("MANTLE_MCP_ARGS", "packages/mcp/dist/index.js")),
        snapshot_file=snapshot,
        request_timeout=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "20")),
        ecosystem_snapshot_file=ecosystem_snapshot,
        llm_provider=os.getenv("LLM_PROVIDER", "openai").strip().lower(),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
        anthropic_model=os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5-20251001"),
        anthropic_base_url=os.getenv("ANTHROPIC_BASE_URL") or None,
    )
