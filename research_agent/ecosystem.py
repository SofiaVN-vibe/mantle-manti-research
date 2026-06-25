from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


ECOSYSTEM_ENTRIES: list[dict[str, Any]] = [
    {
        "name": "MNT",
        "category": "native_token",
        "role": "Gas, governance, incentives, and ecosystem coordination asset.",
        "research_questions": [
            "Does activity create direct value capture through fees, burns, buybacks, staking, or revenue share?",
            "How much demand is transactional versus governance or incentive-driven?",
            "Can treasury-funded incentives create sell pressure that offsets adoption upside?",
        ],
        "live_metric_status": "price_available",
    },
    {
        "name": "mETH",
        "category": "liquid_staking",
        "role": "Yield-bearing ETH exposure in the Mantle ecosystem.",
        "research_questions": [
            "Does it capture staking yield more directly than MNT captures network activity?",
            "How much Mantle DeFi liquidity routes through mETH pairs or collateral markets?",
        ],
        "live_metric_status": "requires_source_verification",
    },
    {
        "name": "cmETH",
        "category": "restaking_or_yield_bearing_eth",
        "role": "Compounded or restaking-oriented ETH exposure associated with Mantle yield strategies.",
        "research_questions": [
            "What yield source backs the asset and what risks are passed to holders?",
            "Does growth in cmETH strengthen MNT demand or mostly accrue to ETH-based yield holders?",
        ],
        "live_metric_status": "requires_source_verification",
    },
    {
        "name": "MI4",
        "category": "yield_bearing_index_or_strategy",
        "role": "Mantle-native yield product or strategy asset that may capture ecosystem yield more directly than MNT.",
        "research_questions": [
            "What assets and strategies generate the yield?",
            "Does MI4 create direct yield capture while MNT remains mostly gas/governance demand?",
        ],
        "live_metric_status": "requires_source_verification",
    },
    {
        "name": "Merchant Moe",
        "category": "dex",
        "role": "Mantle DEX venue relevant for swap volume, incentives, and liquidity routing.",
        "research_questions": [
            "Are volumes organic or incentive-driven?",
            "Which assets dominate liquidity and fees?",
        ],
        "live_metric_status": "requires_source_verification",
    },
    {
        "name": "Agni",
        "category": "dex",
        "role": "Mantle DEX venue relevant for liquidity depth, routing, and ecosystem volume.",
        "research_questions": [
            "Does liquidity concentrate in MNT, ETH, stable, or incentive pairs?",
            "Are fee flows captured by LPs, protocol token holders, or external assets?",
        ],
        "live_metric_status": "requires_source_verification",
    },
    {
        "name": "Pendle",
        "category": "yield_trading",
        "role": "Yield trading venue relevant for mETH/cmETH and fixed-yield ecosystem analysis.",
        "research_questions": [
            "Which Mantle yield assets have active PT/YT markets?",
            "Does yield trading deepen Mantle adoption without necessarily accruing value to MNT?",
        ],
        "live_metric_status": "requires_source_verification",
    },
    {
        "name": "Ondo/USDY",
        "category": "rwa_or_yield_bearing_stable",
        "role": "Tokenized real-world yield or stable-value asset relevant to Mantle liquidity and collateral demand.",
        "research_questions": [
            "Is the yield passed to asset holders rather than MNT holders?",
            "Does stable/RWA liquidity improve Mantle DeFi utility without direct MNT value capture?",
        ],
        "live_metric_status": "requires_source_verification",
    },
    {
        "name": "Aave V3",
        "category": "lending",
        "role": "Lending market with structured metric support in Manti.",
        "research_questions": [
            "What supplied liquidity and APY exist on Mantle?",
            "Does borrowing demand create ecosystem activity or just subsidized TVL?",
        ],
        "live_metric_status": "structured_metrics_available",
    },
    {
        "name": "Fluxion",
        "category": "dex",
        "role": "DEX/liquidity venue with partial structured metric support in Manti.",
        "research_questions": [
            "Is liquidity material enough to affect Mantle ecosystem conclusions?",
            "Is activity broad-based or concentrated in a few pools?",
        ],
        "live_metric_status": "partial_structured_metrics_available",
    },
]


def mantle_ecosystem_map(category: str | None = None) -> dict[str, Any]:
    normalized = category.strip().lower() if category else None
    entries = [
        entry for entry in ECOSYSTEM_ENTRIES
        if normalized is None or entry["category"] == normalized
    ]
    categories = sorted({entry["category"] for entry in ECOSYSTEM_ENTRIES})
    return {
        "chain": "Mantle",
        "scope": "ecosystem_research_map",
        "entries": entries,
        "categories": categories,
        "warnings": [
            "This map is a research routing aid, not a live protocol directory.",
            "Use Mantle MCP, protocol APIs, DefiLlama, project docs, or browser verification before making current quantitative claims.",
            "Aave V3 and Fluxion are supported structured metric examples, not the full Mantle ecosystem.",
        ],
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
    }
