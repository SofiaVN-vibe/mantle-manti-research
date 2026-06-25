from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class EcosystemUpdateStore:
    """Append-only memory for Mantle ecosystem observations."""

    def __init__(self, path: Path):
        self.path = path

    def append(self, record: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            **record,
        }
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(payload, separators=(",", ":"), ensure_ascii=False) + "\n")

    def recent(self, limit: int = 20) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        rows: list[dict[str, Any]] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return rows[-limit:]


def summarize_changes(current: dict[str, Any], previous: list[dict[str, Any]]) -> dict[str, Any]:
    previous_urls = {
        item.get("url")
        for record in previous
        for item in record.get("news_results", [])
        if item.get("url")
    }
    current_urls = {
        item.get("url")
        for item in current.get("news_results", [])
        if item.get("url")
    }
    new_urls = sorted(current_urls - previous_urls)

    previous_market = next(
        (record.get("mnt_market") for record in reversed(previous) if record.get("mnt_market")),
        None,
    )
    current_market = current.get("mnt_market") or {}
    market_change_delta_pct = None
    if previous_market and current_market.get("change_pct") is not None:
        previous_change = previous_market.get("change_pct")
        if previous_change is not None:
            market_change_delta_pct = round(float(current_market["change_pct"]) - float(previous_change), 3)

    return {
        "new_source_urls": new_urls,
        "new_source_count": len(new_urls),
        "previous_observation_count": len(previous),
        "market_change_delta_pct": market_change_delta_pct,
        "status": "first_observation" if not previous else "compared_to_local_memory",
    }
