from __future__ import annotations

import argparse
import asyncio
import json
import sys

from anthropic import APIStatusError as AnthropicAPIStatusError
from openai import APIStatusError as OpenAIAPIStatusError

from .agent import MantleResearchAgent
from .config import load_settings
from .tools import ResearchTools


def _api_error_message(exc: AnthropicAPIStatusError | OpenAIAPIStatusError) -> str:
    if exc.status_code == 402:
        return (
            "The provider API key is valid, but the balance is zero "
            "(PAID_BALANCE_ZERO). Add credits in the SURF dashboard, then retry."
        )
    if exc.status_code == 401:
        return "The provider rejected the API key. Create a new key and update .env."
    if exc.status_code == 429:
        return "Provider rate limit or credit quota was reached. Wait or check its dashboard."
    return f"Provider API request failed with HTTP {exc.status_code}."


async def _run(args: argparse.Namespace) -> None:
    settings = load_settings()
    if args.tool:
        tools = ResearchTools(settings)
        try:
            payload = json.loads(args.arguments)
            if args.protocol:
                payload["protocol"] = args.protocol
            if args.metric:
                payload["metric"] = args.metric
            if args.days is not None:
                payload["days"] = args.days
            print(json.dumps(await tools.dispatch(args.tool, payload), indent=2, ensure_ascii=False))
        finally:
            await tools.close()
        return

    agent = MantleResearchAgent(settings)
    try:
        if args.ask:
            try:
                print(await agent.ask(args.ask))
            except (AnthropicAPIStatusError, OpenAIAPIStatusError) as exc:
                print("\n[API ERROR] " + _api_error_message(exc))
            return
        print("Mantle DeFi Research Agent. Type 'exit' to stop.")
        while True:
            question = input("\nYou> ").strip()
            if question.lower() in {"exit", "quit"}:
                break
            if question:
                try:
                    print("\nAgent> " + await agent.ask(question))
                except (AnthropicAPIStatusError, OpenAIAPIStatusError) as exc:
                    print("\nAgent> [API ERROR] " + _api_error_message(exc))
    finally:
        await agent.close()


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Mantle DeFi Research Agent")
    parser.add_argument("--ask", help="Ask one question and exit")
    parser.add_argument("--tool", choices=["get_defi_metrics", "get_mantle_ecosystem_map", "get_mantle_source_registry", "get_mantle_ecosystem_updates", "analyze_trend", "generate_research_insight", "get_mnt_market", "web_search", "browse_web_page", "deep_web_research"])
    parser.add_argument("--arguments", default="{}", help="JSON arguments for --tool")
    parser.add_argument("--protocol", choices=["aave", "fluxion"], help="Convenience argument for metric/trend tools")
    parser.add_argument("--metric", choices=["TVL", "Yield", "Liquidity"], help="Convenience argument for analyze_trend")
    parser.add_argument("--days", type=int, help="Convenience argument for analyze_trend")
    asyncio.run(_run(parser.parse_args()))


if __name__ == "__main__":
    main()
