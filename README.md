# Manti - Mantle DeFi Research Agent

Manti is a read-only research assistant for Mantle DeFi. It combines the official Mantle Agent Scaffold MCP server with a Python research layer, live market data, trend analysis, source tracing, and a Streamlit interface.

The project is designed for evidence-based research, not transaction execution. It does not request private keys, sign transactions, or broadcast transactions.

## Highlights

- Single Manti interface for Mantle DeFi research
- Official Mantle MCP integration for chain and protocol truth
- Live Aave, Fluxion, DexScreener, DefiLlama, CoinGecko, Bybit, and Mantle source routing
- Trend analysis with explicit `insufficient_history` handling
- Source trace, observation time, warnings, and confidence on research output
- Optional local browser-search fallback through SearXNG, Camofox, and CloakBrowser
- Free local LLM path with Ollama and `qwen3:4b`
- Windows one-click launcher for demo use

## What Manti Can Answer

- Current Mantle DeFi metrics such as TVL, supplied TVL, liquidity, volume, and yield
- Aave and Fluxion research summaries with caveats
- Historical direction when at least two time-separated observations exist
- MNT market context without treating price movement as DeFi causality
- Source-backed qualitative context from public pages when structured APIs are insufficient

Research output is informational only and is not financial advice.

## Architecture

```text
User
  -> Streamlit UI / Python CLI
  -> research_agent agent loop
  -> narrow research tools
  -> Mantle MCP / structured APIs / optional browser stack
  -> source trace + warnings + confidence
```

Important paths:

| Path | Purpose |
| --- | --- |
| `research_agent/agent.py` | Unified LLM tool loop |
| `research_agent/tools.py` | Callable research tools |
| `research_agent/data_sources.py` | Structured market and public API sources |
| `research_agent/mantle_mcp.py` | Python client for the official Mantle MCP server |
| `research_agent/browser_search.py` | SearXNG -> Camofox -> CloakBrowser orchestration |
| `research_agent/ui.py` | Streamlit UI |
| `packages/core` | Shared Mantle TypeScript business logic |
| `packages/cli` | Mantle CLI package |
| `packages/mcp` | Mantle MCP server package |
| `skills/` | Mantle skills submodule |
| `integrations/browser-search` | Optional upstream browser-search submodule |
| `integrations/camofox-browser` | Optional upstream Camofox submodule |

## Quick Start

Requirements:

- Git
- Node.js 20 or newer
- Python 3.11 or newer
- npm
- Optional: Docker Desktop for browser-search
- Optional: Ollama for free local inference

Install dependencies:

```powershell
npm install
npm run skills:init
npm run build

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create local environment config:

```powershell
Copy-Item .env.research.example .env
```

Default local model config:

```dotenv
LLM_PROVIDER=openai
OPENAI_API_KEY=ollama
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_MODEL=qwen3:4b
MANTLE_MCP_COMMAND=node
MANTLE_MCP_ARGS=packages/mcp/dist/index.js
```

Never commit `.env`.

## Run

Start the UI:

```powershell
streamlit run research_agent/ui.py
```

Run the CLI:

```powershell
python -m research_agent.cli
```

Ask one question and exit:

```powershell
python -m research_agent.cli --ask "Compare current liquidity between Fluxion and Aave on Mantle. Include sources and caveats."
```

Call a raw research tool:

```powershell
python -m research_agent.cli --tool get_defi_metrics --protocol aave
python -m research_agent.cli --tool analyze_trend --protocol aave --metric TVL --days 7
```

## Research Rules

Manti follows conservative financial-research rules:

- Distinguish TVL, supplied TVL, available liquidity, volume, and yield
- Use Mantle MCP and structured APIs before web snippets
- Treat a trend as valid only when at least two observations exist
- Return `null` or `unknown` instead of silently estimating missing data
- Include observation time, source trace, warnings, and confidence
- Treat MNT price as context, not proof of DeFi causality
- Refuse private keys, seed phrases, signing, and broadcasting

## Verification

Recommended checks before pushing:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests_python
.\.venv\Scripts\python.exe -m compileall -q research_agent
npm run build
git diff --check
```

For UI changes, also run the Streamlit app and verify the main research flow in the browser.

## Documentation

- [Vietnamese research-agent guide](RESEARCH_AGENT_GUIDE_VI.md)
- [Docs site source](docs/README.md)
- [Core package](packages/core/README.md)
- [CLI package](packages/cli/README.md)
- [MCP package](packages/mcp/README.md)
- [Mantle skills](skills/README.md)

## Security

Manti is read-only. It never holds wallet secrets and never signs or broadcasts transactions. If a task requires wallet action, Manti should stop at research, simulation, or unsigned payload explanation and leave signing to the user-controlled wallet flow.

See [SECURITY.md](SECURITY.md) for reporting guidance.

## License

MIT
