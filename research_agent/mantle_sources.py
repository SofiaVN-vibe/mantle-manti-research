from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse


OFFICIAL_SOURCE_REGISTRY: list[dict[str, Any]] = [
    {
        "name": "Mantle",
        "kind": "official_project",
        "domains": ["mantle.xyz", "www.mantle.xyz", "group.mantle.xyz", "docs.mantle.xyz"],
        "uses": ["network truth", "ecosystem announcements", "docs", "governance context"],
        "confidence": "high",
    },
    {
        "name": "Mantle Agent Scaffold",
        "kind": "official_developer_docs",
        "domains": ["mantle-xyz.github.io", "github.com"],
        "uses": ["agent tools", "skills", "MCP behavior"],
        "confidence": "high",
    },
    {
        "name": "Bybit announcements",
        "kind": "partner_or_exchange",
        "domains": ["announcements.bybit.com", "www.bybit.com", "bybit.com"],
        "uses": ["exchange campaigns", "MNT market venue context"],
        "confidence": "medium-high",
    },
    {
        "name": "DefiLlama",
        "kind": "public_data_api",
        "domains": ["defillama.com", "api.llama.fi", "yields.llama.fi"],
        "uses": ["TVL", "yield pools", "protocol discovery"],
        "confidence": "medium",
    },
    {
        "name": "DexScreener",
        "kind": "public_data_api",
        "domains": ["dexscreener.com", "api.dexscreener.com"],
        "uses": ["DEX pairs", "liquidity", "volume discovery"],
        "confidence": "medium",
    },
    {
        "name": "Merchant Moe",
        "kind": "protocol",
        "domains": ["merchantmoe.com", "app.merchantmoe.com", "docs.merchantmoe.com"],
        "uses": ["DEX venue context", "liquidity routing"],
        "confidence": "medium-high",
    },
    {
        "name": "Agni",
        "kind": "protocol",
        "domains": ["agni.finance", "app.agni.finance", "docs.agni.finance"],
        "uses": ["DEX venue context", "liquidity routing"],
        "confidence": "medium-high",
    },
    {
        "name": "Pendle",
        "kind": "protocol",
        "domains": ["pendle.finance", "app.pendle.finance", "docs.pendle.finance"],
        "uses": ["yield trading", "PT/YT market context"],
        "confidence": "medium-high",
    },
    {
        "name": "Ondo",
        "kind": "protocol",
        "domains": ["ondo.finance", "docs.ondo.finance"],
        "uses": ["USDY/RWA context"],
        "confidence": "medium-high",
    },
]


def mantle_source_registry() -> dict[str, Any]:
    return {
        "chain": "Mantle",
        "registry": OFFICIAL_SOURCE_REGISTRY,
        "warnings": [
            "Domains identify preferred source classes, not automatic truth.",
            "Opened pages and API payloads still need timestamped provenance and caveats.",
            "Social/search snippets are discovery context only until verified against primary pages or APIs.",
        ],
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def classify_source_url(url: str) -> dict[str, Any]:
    hostname = (urlparse(url).hostname or "").lower()
    for source in OFFICIAL_SOURCE_REGISTRY:
        if hostname in source["domains"]:
            return {
                "url": url,
                "hostname": hostname,
                "source_name": source["name"],
                "source_kind": source["kind"],
                "confidence": source["confidence"],
                "recognized": True,
            }
    return {
        "url": url,
        "hostname": hostname,
        "source_name": None,
        "source_kind": "unclassified_web",
        "confidence": "low",
        "recognized": False,
    }
