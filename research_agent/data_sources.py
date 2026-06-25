from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx


LLAMA_PROTOCOL = "https://api.llama.fi/protocol"
LLAMA_YIELDS = "https://yields.llama.fi/pools"
DEXSCREENER_SEARCH = "https://api.dexscreener.com/latest/dex/search"
BYBIT_MNT_KLINES = "https://api.bybit.com/v5/market/kline"
COINGECKO_MNT_CHART = "https://api.coingecko.com/api/v3/coins/mantle/market_chart"
FLUXION_DEX_ID = "0xf883162ed9c7e8ef604214c964c678e40c9b737c"


class PublicDataSources:
    """Read-only public sources used to complement deterministic Mantle MCP reads."""

    def __init__(self, timeout: float = 20):
        self.client = httpx.AsyncClient(timeout=timeout, headers={"accept": "application/json"})

    async def close(self) -> None:
        await self.client.aclose()

    async def _json(self, url: str, **params: Any) -> Any:
        response = await self.client.get(url, params=params or None)
        response.raise_for_status()
        return response.json()

    async def aave_tvl_series(self, days: int) -> list[dict[str, float | int]]:
        payload = await self._json(f"{LLAMA_PROTOCOL}/aave-v3")
        mantle = ((payload.get("chainTvls") or {}).get("Mantle") or {}).get("tvl") or []
        cutoff = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())
        return [
            {"timestamp": int(row["date"]), "value": float(row["totalLiquidityUSD"])}
            for row in mantle
            if int(row.get("date", 0)) >= cutoff and row.get("totalLiquidityUSD") is not None
        ]

    async def yield_pools(self, protocol: str) -> list[dict[str, Any]]:
        payload = await self._json(LLAMA_YIELDS)
        aliases = {"aave": ("aave-v3", "aave"), "fluxion": ("fluxion",)}[protocol]
        return [
            row for row in payload.get("data", [])
            if str(row.get("chain", "")).lower() == "mantle"
            and str(row.get("project", "")).lower() in aliases
        ]

    async def fluxion_pairs(self) -> list[dict[str, Any]]:
        payload = await self._json(DEXSCREENER_SEARCH, q="Fluxion Mantle")
        pairs = payload.get("pairs") or []
        return [
            pair for pair in pairs
            if str(pair.get("chainId", "")).lower() == "mantle"
            and str(pair.get("dexId", "")).lower() == FLUXION_DEX_ID
        ]

    async def mnt_market_chart(self, hours: int = 24) -> dict[str, Any]:
        """Return a compact MNT/USD series and observed-window change."""
        source = "Bybit public MNTUSDT hourly klines"
        raw_prices: list[list[float]] = []
        try:
            # Bybit public klines are keyless and avoid the stale/odd anonymous
            # CoinGecko chart responses that can flatten the UI chart.
            limit = max(2, min(200, hours + 1))
            payload = await self._json(
                BYBIT_MNT_KLINES,
                category="spot",
                symbol="MNTUSDT",
                interval="60",
                limit=limit,
            )
            rows = ((payload.get("result") or {}).get("list") or [])
            raw_prices = [
                [float(row[0]), float(row[4])]
                for row in reversed(rows)
                if len(row) >= 5
            ]
        except (httpx.HTTPError, ValueError, TypeError):
            raw_prices = []

        if not raw_prices:
            try:
                days = max(1, min(30, (hours + 23) // 24))
                payload = await self._json(COINGECKO_MNT_CHART, vs_currency="usd", days=days)
                raw_prices = payload.get("prices") or []
                source = "CoinGecko market_chart fallback"
            except (httpx.HTTPError, ValueError, TypeError):
                raw_prices = []

        if not raw_prices:
            raise RuntimeError("No MNT price points were returned by CoinGecko or Bybit")

        cutoff_ms = int((datetime.now(timezone.utc) - timedelta(hours=hours)).timestamp() * 1000)
        filtered = [(int(row[0]), float(row[1])) for row in raw_prices if int(row[0]) >= cutoff_ms]
        if not filtered:
            filtered = [(int(row[0]), float(row[1])) for row in raw_prices]

        # Keep tool payloads compact while retaining chart shape.
        stride = max(1, len(filtered) // 48)
        sampled = filtered[::stride]
        if sampled[-1] != filtered[-1]:
            sampled.append(filtered[-1])

        first, current = filtered[0][1], filtered[-1][1]
        change_pct = ((current - first) / first * 100) if first else None
        prices_only = [row[1] for row in filtered]
        range_pct = ((max(prices_only) - min(prices_only)) / first * 100) if first else None
        if change_pct is None:
            signal = "unknown"
        elif change_pct >= 2:
            signal = "bullish"
        elif change_pct <= -2:
            signal = "bearish"
        else:
            signal = "neutral"
        if range_pct is None:
            volatility = "unknown"
        elif range_pct >= 5:
            volatility = "high"
        elif range_pct >= 2:
            volatility = "moderate"
        else:
            volatility = "low"
        return {
            "symbol": "MNT",
            "currency": "USD",
            "current_price_usd": current,
            "change_pct": round(change_pct, 3) if change_pct is not None else None,
            "low_usd": min(prices_only),
            "high_usd": max(prices_only),
            "signal": signal,
            "volatility": volatility,
            "range_pct": round(range_pct, 3) if range_pct is not None else None,
            "hours": hours,
            "series": [
                {"timestamp": timestamp, "price_usd": price}
                for timestamp, price in sampled
            ],
            "source": source,
            "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        }


class SnapshotStore:
    """Append-only observations; never presented as third-party historical data."""

    def __init__(self, path: Path):
        self.path = path

    def append(self, protocol: str, metrics: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "protocol": protocol,
            "metrics": metrics,
        }
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, separators=(",", ":")) + "\n")

    def series(self, protocol: str, metric: str, days: int) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        rows: list[dict[str, Any]] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            try:
                record = json.loads(line)
                observed = datetime.fromisoformat(record["observed_at"])
                value = record["metrics"].get(metric)
                if record["protocol"] == protocol and observed >= cutoff and value is not None:
                    rows.append({"timestamp": int(observed.timestamp()), "value": float(value)})
            except (KeyError, TypeError, ValueError, json.JSONDecodeError):
                continue
        return sorted(rows, key=lambda row: row["timestamp"])
