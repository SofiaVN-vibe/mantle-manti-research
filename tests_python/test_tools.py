from pathlib import Path

import pytest

from research_agent.config import Settings
from research_agent.data_sources import SnapshotStore
from research_agent.ecosystem import mantle_ecosystem_map
from research_agent.mantle_sources import classify_source_url, mantle_source_registry
from research_agent.tools import ResearchTools, _protocol
from research_agent.ui_format import escape_markdown_math


def test_protocol_normalization() -> None:
    assert _protocol("AAVE-V3") == "aave"
    assert _protocol("fluxion") == "fluxion"
    with pytest.raises(ValueError):
        _protocol("unknown")


def test_snapshot_series(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path / "snapshots.jsonl")
    store.append("aave", {"tvl_usd": 100.0})
    store.append("aave", {"tvl_usd": 110.0})
    assert [row["value"] for row in store.series("aave", "tvl_usd", 7)] == [100.0, 110.0]


def test_markdown_math_escape_preserves_finance_symbols() -> None:
    text = "Top assets: $USDe ($166.1M), GHO ($11.0M), syrupUSDT ($90.4M)."
    rendered = escape_markdown_math(text)
    assert r"\$USDe" in rendered
    assert r"\$166.1M" in rendered
    assert r"\$90.4M" in rendered


def test_markdown_math_escape_skips_code_blocks() -> None:
    text = "Outside $MNT\n```text\nInside $MNT\n```"
    rendered = escape_markdown_math(text)
    assert r"Outside \$MNT" in rendered
    assert "Inside $MNT" in rendered


def test_mantle_ecosystem_map_includes_broader_assets() -> None:
    result = mantle_ecosystem_map()
    names = {entry["name"] for entry in result["entries"]}
    assert {"MNT", "mETH", "cmETH", "MI4", "Merchant Moe", "Agni", "Pendle", "Ondo/USDY"}.issubset(names)
    assert "Aave V3 and Fluxion are supported structured metric examples" in result["warnings"][-1]


def test_mantle_source_registry_classifies_official_domains() -> None:
    registry = mantle_source_registry()
    assert any(source["name"] == "Mantle" for source in registry["registry"])
    official = classify_source_url("https://www.mantle.xyz/blog/example")
    assert official["recognized"]
    assert official["source_name"] == "Mantle"
    unknown = classify_source_url("https://example.com/mantle")
    assert not unknown["recognized"]


@pytest.mark.asyncio
async def test_insight_is_english_and_evidence_based(tmp_path: Path) -> None:
    settings = Settings(tmp_path, "", "test", None, "node", [], tmp_path / "s.jsonl", 1)
    tools = ResearchTools(settings)
    try:
        result = await tools.generate_research_insight({
            "protocol": "aave",
            "metrics": {"tvl_usd": 1_000_000, "apy_pct": 4.25, "liquidity_usd": 900_000},
            "source_trace": [{"source": "test source", "status": "success"}],
        })
        assert result["language"] == "English"
        assert result["direct_answer"].startswith("Aave is the only protocol")
        assert "$1,000,000" in result["insight"]
        assert "4.25%" in result["insight"]
        assert result["drivers"]
        assert result["research_quality"]["method"].startswith("academic-research-skills-codex")
        assert result["research_quality"]["independent_source_count"] == 1
        assert "source_provenance_recorded" in result["research_quality"]["checks"]
    finally:
        await tools.close()


@pytest.mark.asyncio
async def test_dispatch_mantle_ecosystem_map(tmp_path: Path) -> None:
    settings = Settings(tmp_path, "", "test", None, "node", [], tmp_path / "s.jsonl", 1)
    tools = ResearchTools(settings)
    try:
        result = await tools.dispatch("get_mantle_ecosystem_map", {"category": "dex"})
        names = {entry["name"] for entry in result["entries"]}
        assert {"Merchant Moe", "Agni", "Fluxion"}.issubset(names)
        assert "lending" in result["categories"]
    finally:
        await tools.close()


@pytest.mark.asyncio
async def test_mantle_ecosystem_updates_records_change_detection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = Settings(
        tmp_path,
        "",
        "test",
        None,
        "node",
        [],
        tmp_path / "s.jsonl",
        1,
        tmp_path / "ecosystem.jsonl",
    )
    tools = ResearchTools(settings)

    async def fake_get_mnt_market(hours: int = 24) -> dict[str, object]:
        return {
            "symbol": "MNT",
            "change_pct": -1.25,
            "current_price_usd": 0.5,
            "hours": hours,
            "source": "test market",
        }

    async def fake_search(_self: object, _query: str, _max_results: int = 5) -> dict[str, object]:
        return {
            "results": [
                {
                    "title": "Mantle update",
                    "url": "https://www.mantle.xyz/blog/update",
                    "snippet": "Official Mantle ecosystem update.",
                }
            ]
        }

    monkeypatch.setattr(tools, "get_mnt_market", fake_get_mnt_market)
    monkeypatch.setattr("research_agent.tools.BrowserSearchClient.search", fake_search)

    try:
        first = await tools.get_mantle_ecosystem_updates(max_results=1)
        second = await tools.get_mantle_ecosystem_updates(max_results=1)
        assert first["change_detection"]["status"] == "first_observation"
        assert second["change_detection"]["status"] == "compared_to_local_memory"
        assert first["news_results"][0]["source_classification"]["source_name"] == "Mantle"
        assert second["change_detection"]["new_source_count"] == 0
    finally:
        await tools.close()


@pytest.mark.asyncio
async def test_insight_quality_notes_surface_warnings(tmp_path: Path) -> None:
    settings = Settings(tmp_path, "", "test", None, "node", [], tmp_path / "s.jsonl", 1)
    tools = ResearchTools(settings)
    try:
        result = await tools.generate_research_insight({
            "protocol": "fluxion",
            "metrics": {"tvl_usd": None, "apy_pct": None, "liquidity_usd": 100},
            "quality": {"warnings": ["Fluxion TVL is partial."]},
            "source_trace": [{"source": "DexScreener API", "status": "success"}],
        })
        assert "Fluxion TVL is partial." in result["research_quality"]["warnings"]
        assert "limitations_present" in result["research_quality"]["checks"]
    finally:
        await tools.close()


@pytest.mark.asyncio
async def test_insight_verdict_compares_collected_tvl_and_dedupes_caveats(tmp_path: Path) -> None:
    settings = Settings(tmp_path, "", "test", None, "node", [], tmp_path / "s.jsonl", 1)
    tools = ResearchTools(settings)
    try:
        result = await tools.generate_research_insight([
            {
                "protocol": "aave",
                "metrics": {"tvl_usd": 10_000_000, "apy_pct": 3.2, "liquidity_usd": 9_800_000},
                "quality": {"warnings": ["Aave liquidity is a TVL proxy.", "Aave liquidity is a TVL proxy."]},
            },
            {
                "protocol": "fluxion",
                "metrics": {"tvl_usd": 40_000, "apy_pct": None, "liquidity_usd": 40_000},
                "quality": {"warnings": ["Fluxion coverage is partial."]},
            },
        ])
        assert "Aave leads" in result["direct_answer"]
        assert "250.0x Fluxion" in result["direct_answer"]
        assert result["caveats"] == ["Aave liquidity is a TVL proxy.", "Fluxion coverage is partial."]
        assert result["verdict"]["status"] == "ok"
    finally:
        await tools.close()
