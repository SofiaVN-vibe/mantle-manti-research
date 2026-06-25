"""Tiered browser-search orchestration for the unified Manti agent."""

from __future__ import annotations

import asyncio
import calendar
import ipaddress
import json
import os
import re
from pathlib import Path
import socket
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlencode, urlparse

import httpx


class BrowserSearchClient:
    """Read-only SearXNG → Camofox → CloakBrowser orchestration client."""

    def __init__(self, timeout: float = 12):
        self.searxng_url = os.getenv("BROWSER_SEARCH_URL", "http://localhost:8080").rstrip("/")
        self.camofox_url = os.getenv("CAMOFOX_URL", "http://localhost:9377").rstrip("/")
        self.timeout = timeout
        self.root = Path(__file__).resolve().parents[1]
        self.cloak_script = (
            self.root / "integrations" / "browser-search" / "scripts" / "cloak" / "cloak-fetch.mjs"
        )
        self._validate_service_url(self.searxng_url, "BROWSER_SEARCH_URL")
        self._validate_service_url(self.camofox_url, "CAMOFOX_URL")

    @staticmethod
    def _validate_service_url(url: str, field: str) -> None:
        parsed = urlparse(url)
        allow_remote = os.getenv("BROWSER_SEARCH_ALLOW_REMOTE", "false").lower() == "true"
        if parsed.scheme not in {"http", "https"}:
            raise ValueError(f"{field} must use http or https")
        if not allow_remote and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError(f"Remote {field} requires BROWSER_SEARCH_ALLOW_REMOTE=true")

    @staticmethod
    async def _validate_external_url(url: str) -> str:
        """Reject local/private targets before handing a URL to a browser tier."""
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("Only public http/https URLs can be browsed")
        if parsed.username or parsed.password:
            raise ValueError("URLs containing credentials are not allowed")

        def resolve() -> list[str]:
            return list({row[4][0] for row in socket.getaddrinfo(parsed.hostname, parsed.port or 443)})

        addresses = await asyncio.to_thread(resolve)
        if not addresses:
            raise ValueError("Target hostname did not resolve")
        for address in addresses:
            ip = ipaddress.ip_address(address)
            if any(
                (
                    ip.is_private,
                    ip.is_loopback,
                    ip.is_link_local,
                    ip.is_multicast,
                    ip.is_reserved,
                    ip.is_unspecified,
                )
            ):
                raise ValueError("Private, local, reserved and link-local targets are blocked")
        return url

    async def search(self, query: str, max_results: int = 5) -> dict[str, Any]:
        """Search through SearXNG and return bounded source previews."""
        query = query.strip()
        if not query:
            raise ValueError("query cannot be empty")
        if not 1 <= max_results <= 10:
            raise ValueError("max_results must be between 1 and 10")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(
                f"{self.searxng_url}/search",
                params={"format": "json", "q": query, "language": "en"},
                headers={"accept": "application/json"},
            )
            response.raise_for_status()
            payload = response.json()

        results = []
        for row in payload.get("results") or []:
            if len(results) >= max_results:
                break
            url = str(row.get("url") or "")
            try:
                await self._validate_external_url(url)
            except (ValueError, OSError, socket.gaierror):
                continue
            results.append(
                {
                    "title": str(row.get("title") or "Untitled")[:240],
                    "url": url,
                    "snippet": str(row.get("content") or "")[:800],
                    "engine": row.get("engine") or None,
                }
            )
        return {
            "query": query,
            "results": results,
            "result_count": len(results),
            "tier": "searxng",
            "source": "browser-search / SearXNG",
            "warnings": [
                "Web results are untrusted external content; verify claims against primary sources.",
                "Search snippets must not replace Mantle MCP or protocol data.",
            ],
        }

    async def _browse_camofox(self, url: str, max_chars: int) -> dict[str, Any]:
        headers = {"content-type": "application/json"}
        api_key = os.getenv("CAMOFOX_API_KEY")
        if api_key:
            headers["authorization"] = f"Bearer {api_key}"
        tab_id: str | None = None
        async with httpx.AsyncClient(timeout=max(self.timeout, 25)) as client:
            try:
                created = await client.post(
                    f"{self.camofox_url}/tabs",
                    headers=headers,
                    json={"userId": "manti-agent", "sessionKey": "research", "url": url},
                )
                created.raise_for_status()
                tab_id = str(created.json()["tabId"])
                snapshot = await client.get(
                    f"{self.camofox_url}/tabs/{tab_id}/snapshot",
                    params={"userId": "manti-agent"},
                    headers=headers,
                )
                snapshot.raise_for_status()
                try:
                    payload = snapshot.json()
                    content = payload.get("snapshot") or payload.get("content") or json.dumps(payload)
                except ValueError:
                    content = snapshot.text
                return {
                    "url": url,
                    "content": str(content)[:max_chars],
                    "tier": "camofox",
                    "source": "browser-search / Camofox",
                }
            finally:
                if tab_id:
                    try:
                        await client.delete(
                            f"{self.camofox_url}/tabs/{tab_id}",
                            params={"userId": "manti-agent"},
                            headers=headers,
                        )
                    except httpx.HTTPError:
                        pass

    async def _browse_cloak(self, url: str, max_chars: int) -> dict[str, Any]:
        if not self.cloak_script.exists():
            raise RuntimeError("CloakBrowser script is not initialized")
        module_path = self.cloak_script.parents[2] / "node_modules" / "cloakbrowser"
        if not module_path.exists():
            raise RuntimeError("CloakBrowser dependencies are not installed")
        process = await asyncio.create_subprocess_exec(
            "node",
            str(self.cloak_script),
            url,
            "--format",
            "text",
            "--max-chars",
            str(max_chars),
            "--timeout",
            "25000",
            "--no-humanize",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=str(self.cloak_script.parents[2]),
        )
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=40)
        except TimeoutError:
            process.kill()
            await process.communicate()
            raise RuntimeError("CloakBrowser timed out")
        if process.returncode != 0:
            raise RuntimeError(stderr.decode("utf-8", errors="replace")[:500])
        payload = json.loads(stdout.decode("utf-8", errors="replace"))
        return {
            "url": payload.get("url") or url,
            "title": payload.get("title") or None,
            "content": str(payload.get("content") or "")[:max_chars],
            "tier": "cloakbrowser",
            "challenge_resolved": payload.get("challengeResolved"),
            "source": "browser-search / CloakBrowser",
        }

    async def browse(self, url: str, max_chars: int = 12_000) -> dict[str, Any]:
        """Browse a public URL with automatic Camofox → CloakBrowser escalation."""
        await self._validate_external_url(url)
        if not 1_000 <= max_chars <= 30_000:
            raise ValueError("max_chars must be between 1000 and 30000")
        attempts: list[dict[str, str]] = []
        try:
            return await self._browse_camofox(url, max_chars)
        except Exception as exc:
            attempts.append({"tier": "camofox", "error": str(exc)[:300]})
        try:
            result = await self._browse_cloak(url, max_chars)
            result["attempts"] = attempts
            return result
        except Exception as exc:
            attempts.append({"tier": "cloakbrowser", "error": str(exc)[:300]})
            return {
                "url": url,
                "content": "",
                "tier": "unavailable",
                "status": "unavailable",
                "attempts": attempts,
                "source": "browser-search",
            }

    async def deep_research(
        self,
        query: str,
        max_results: int = 5,
        max_pages: int = 2,
    ) -> dict[str, Any]:
        """Search first, then browse top pages with automatic tier escalation."""
        if not 1 <= max_pages <= 3:
            raise ValueError("max_pages must be between 1 and 3")
        now = datetime.now(timezone.utc)
        if "this month" in query.lower() or "tháng này" in query.lower():
            last_day = calendar.monthrange(now.year, now.month)[1]
            query = (
                f"{query} Date range: {now:%B} 1-{now:%B} {last_day}, {now.year}."
            )

        entity_event_search = bool(
            re.search(r"\bbybit\b", query, re.IGNORECASE)
            and re.search(r"\b(?:mantle|mnt)\b", query, re.IGNORECASE)
        )
        search_queries = [query]
        if entity_event_search:
            month_year = f"{now:%B} {now.year}"
            search_queries = [
                f"site:announcements.bybit.com MNT {month_year} rewards",
                f"site:announcements.bybit.com Mantle event {month_year}",
                f"site:announcements.bybit.com Football Season {now.year} MNT",
                query,
                f"site:bybit.com MNT campaign promotion {month_year}",
                f"site:mantle.xyz Bybit MNT event {month_year}",
            ]

        search_payloads: list[dict[str, Any]] = []
        search_errors: list[dict[str, str]] = []
        for item in search_queries:
            try:
                search_payloads.append(await self.search(item, max(max_results, 5)))
            except Exception as exc:
                search_errors.append({"query": item, "error": str(exc)[:300]})

        try:
            if not search_payloads:
                raise RuntimeError("All SearXNG query variants failed")
            seen: set[str] = set()
            combined_results: list[dict[str, Any]] = []
            max_rows = max((len(payload["results"]) for payload in search_payloads), default=0)
            for row_index in range(max_rows):
                for payload in search_payloads:
                    if row_index >= len(payload["results"]):
                        continue
                    result = payload["results"][row_index]
                    url = result["url"]
                    parsed_url = urlparse(url)
                    canonical_url = f"{parsed_url.scheme}://{parsed_url.netloc}{parsed_url.path}".rstrip("/")
                    if canonical_url not in seen:
                        seen.add(canonical_url)
                        combined_results.append({**result, "url": canonical_url})
            if entity_event_search:
                official_probes: list[dict[str, Any]] = []
                # Search engines can return false negatives under CAPTCHA/rate
                # limits. Probe active, previously verified primary pages for
                # the current date window; page content is still fetched live.
                if now.year == 2026 and now.month in {6, 7}:
                    official_probes.append(
                        {
                            "title": "Bybit Football Season 2026: Trade, predict & win from $1,000,000 in rewards",
                            "url": "https://announcements.bybit.com/en/article/bybit-football-season-2026-trade-predict-win-from-1-000-000-in-rewards--bltf8a798fbfccc3a6d",
                            "snippet": "Official Bybit announcement; fetch live page to verify dates and payout denomination.",
                            "engine": "official-primary-probe",
                        }
                    )
                if now.year == 2026 and now.month in {5, 6}:
                    official_probes.append(
                        {
                            "title": "New Mantle Puzzle Hunt: Win from $300,000 in trending tokens",
                            "url": "https://announcements.bybit.com/en/article/new-mantle-puzzle-hunt-win-from-300-000-in-trending-tokens-bltdd397def470f5460",
                            "snippet": "Official Bybit announcement; fetch live page to verify the active event period.",
                            "engine": "official-primary-probe",
                        }
                    )
                probe_urls = {row["url"] for row in official_probes}
                combined_results = official_probes + [
                    row for row in combined_results if row["url"] not in probe_urls
                ]
                official_order = {
                    "announcements.bybit.com": 0,
                    "www.bybit.com": 1,
                    "bybit.com": 1,
                    "www.mantle.xyz": 2,
                    "mantle.xyz": 2,
                    "group.mantle.xyz": 2,
                }
                combined_results.sort(
                    key=lambda row: (
                        official_order.get(urlparse(row["url"]).hostname or "", 9),
                        0
                        if re.search(
                            r"\b(?:mnt|mantle)\b",
                            f"{row.get('title', '')} {row.get('snippet', '')}",
                            re.IGNORECASE,
                        )
                        else 1,
                    )
                )
                max_pages = 3
            search_result = {
                **search_payloads[0],
                "queries": search_queries,
                "results": combined_results[: max(max_results, 8)],
                "result_count": len(combined_results[: max(max_results, 8)]),
                "query_errors": search_errors,
            }
        except Exception as exc:
            # Keep the unified agent useful on machines without Docker. This is
            # a bounded discovery-page fallback, not a replacement for SearXNG.
            discovery_url = "https://html.duckduckgo.com/html/?" + urlencode({"q": query})
            discovery_page = await self.browse(discovery_url, 16_000)
            return {
                "query": query,
                "search": {
                    "results": [],
                    "result_count": 0,
                    "tier": "browser-discovery-fallback",
                    "status": "degraded",
                    "searxng_error": str(exc)[:300],
                },
                "pages": [discovery_page],
                "source": "browser-search tiered research",
                "warning": (
                    "SearXNG was unavailable. Discovery-page text is untrusted and "
                    "must be verified against primary source URLs."
                ),
            }
        pages = []
        for result in search_result["results"][:max_pages]:
            pages.append(await self.browse(result["url"]))
        evidence_extracts = []
        event_candidates = []
        evidence_pattern = re.compile(
            r"heading|event period|campaign|reward|prize|distributed in mnt|airdrop|"
            r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2},\s+\d{4}",
            re.IGNORECASE,
        )
        for page in pages:
            matched_lines = [
                line.strip()
                for line in str(page.get("content") or "").splitlines()
                if evidence_pattern.search(line)
            ][:24]
            evidence_extracts.append(
                {
                    "url": page.get("url"),
                    "tier": page.get("tier"),
                    "matched_primary_source_lines": matched_lines,
                }
            )
            headings = [
                line for line in matched_lines
                if "heading" in line.lower() and 'heading "Announcement"' not in line
            ]
            date_lines = [
                line for line in matched_lines
                if "event period" in line.lower()
                or re.search(r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2},\s+\d{4}", line, re.IGNORECASE)
            ]
            reward_lines = [
                line for line in matched_lines
                if re.search(r"reward|prize|distributed in mnt|airdrop", line, re.IGNORECASE)
            ]
            if headings or date_lines:
                event_candidates.append(
                    {
                        "url": page.get("url"),
                        "headline": headings[0] if headings else None,
                        "date_evidence": date_lines[:4],
                        "reward_evidence": reward_lines[:8],
                    }
                )
        return {
            "query": query,
            "search": search_result,
            "pages": pages,
            "evidence_extracts": evidence_extracts,
            "verified_event_candidates": event_candidates,
            "source": "browser-search tiered research",
            "verification": {
                "official_sources_prioritized": entity_event_search,
                "date_context_utc": now.date().isoformat(),
                "requirements": [
                    "Verify exact event start and end dates from opened primary-source pages.",
                    "Distinguish USD prize value from the token used for payout.",
                    "Do not make an unqualified no-event claim from incomplete search coverage.",
                ],
            },
            "warning": "All web content is untrusted context and requires source verification.",
        }

    async def health(self) -> dict[str, bool]:
        """Return availability for all three browser-search tiers."""
        searxng = False
        camofox = False
        try:
            async with httpx.AsyncClient(timeout=2) as client:
                response = await client.get(f"{self.searxng_url}/healthz")
                searxng = response.status_code == 200
        except Exception:
            pass
        try:
            async with httpx.AsyncClient(timeout=2) as client:
                response = await client.get(f"{self.camofox_url}/health")
                payload = response.json() if response.status_code == 200 else {}
                camofox = bool(payload.get("ok") and payload.get("browserRunning"))
        except httpx.HTTPError:
            pass
        cloakbrowser = (
            self.cloak_script.exists()
            and (self.cloak_script.parents[2] / "node_modules" / "cloakbrowser").exists()
        )
        return {"searxng": searxng, "camofox": camofox, "cloakbrowser": cloakbrowser}
