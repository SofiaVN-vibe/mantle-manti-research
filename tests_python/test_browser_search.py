import pytest

from research_agent.browser_search import BrowserSearchClient


@pytest.mark.asyncio
async def test_browser_blocks_loopback_targets() -> None:
    with pytest.raises(ValueError, match="blocked"):
        await BrowserSearchClient._validate_external_url("http://127.0.0.1/private")


@pytest.mark.asyncio
async def test_browser_blocks_urls_with_credentials() -> None:
    with pytest.raises(ValueError, match="credentials"):
        await BrowserSearchClient._validate_external_url("https://user:pass@example.com")


@pytest.mark.asyncio
async def test_deep_research_degrades_to_browser_discovery(monkeypatch: pytest.MonkeyPatch) -> None:
    client = BrowserSearchClient()

    async def failed_search(*_args: object, **_kwargs: object) -> dict[str, object]:
        raise RuntimeError("SearXNG offline")

    async def fallback_browse(url: str, max_chars: int = 12_000) -> dict[str, object]:
        return {"url": url, "content": "Mantle result", "tier": "cloakbrowser"}

    monkeypatch.setattr(client, "search", failed_search)
    monkeypatch.setattr(client, "browse", fallback_browse)
    result = await client.deep_research("Mantle news")
    assert result["search"]["status"] == "degraded"
    assert result["pages"][0]["tier"] == "cloakbrowser"
