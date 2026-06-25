# Mantle DeFi Research Agent — Project Handoff for Claude

Last updated: 2026-06-24  
Workspace: `C:\Users\BINHHUB\Documents\MANTLE\mantle-defi-research-agent`

## 1. Objective

This project is an entry for the Mantle Research Challenge, Track 2 — The Research Agent.

The agent is intended to:

- Research onchain finance on Mantle.
- Focus on TVL, yield/APY and liquidity.
- Prioritize Aave V3 and Fluxion.
- Analyze changes over time without inventing missing historical data.
- Produce concise, professional research insights in English, optionally translated into Vietnamese.
- Remain read-only: no wallet custody, transaction signing or broadcasting.
- Use the official Mantle Agent Scaffold and Mantle AI Agent Skills for competition bonus eligibility.
- Be simple to run and visually compelling in a short demo.

## 2. Current outcome

The repository contains:

1. The official `mantle-xyz/mantle-agent-scaffold` monorepo.
2. The official `mantle-xyz/mantle-skills` Git submodule.
3. A Python research-agent layer.
4. Three custom research tools.
5. An LLM tool-calling loop supporting OpenAI-compatible and Anthropic-compatible providers.
6. A free local Ollama configuration using `qwen3:4b` as the current default.
7. A Streamlit web interface named **Manti**.
8. One-click Windows setup and launch scripts.
9. Vietnamese setup/demo documentation and Python unit tests.
10. An optional `browser-search` SearXNG fallback for missing qualitative web context.

## 3. Important security state

No API keys are intentionally stored in tracked project files.

During development, the user pasted provider keys into chat. Those keys must be considered compromised and revoked. Do not recover, reuse, print, log or add them to the repository.

The local `.env` file is ignored by Git. It may contain stale provider credentials from experiments. The current active values appended later in the file select local Ollama, so hosted credentials are not required. A cleanup improvement should remove stale unused secrets from `.env` without printing them.

Never request or store:

- Wallet private keys.
- Seed phrases.
- Exchange credentials.
- Production database credentials.
- Provider keys in source control.

## 4. Architecture

```text
User
  │
  ▼
Streamlit UI (research_agent/ui.py)
  │
  ▼
MantleResearchAgent (research_agent/agent.py)
  │ function/tool calling
  ├─────────────────────────────────────────────┐
  ▼                                             ▼
ResearchTools                            Local/hosted LLM
(research_agent/tools.py)                - Default: Ollama qwen3:4b
  │                                      - Optional: OpenAI-compatible
  │                                      - Optional: Anthropic-compatible
  ├── get_defi_metrics
  ├── analyze_trend
  └── generate_research_insight
  │
  ├──────────────────────┬───────────────────────────────┐
  ▼                      ▼                               ▼
Mantle MCP          Public data sources             Snapshot store
official scaffold   DefiLlama + DexScreener         .data/*.jsonl
  │
  ▼
Mantle RPC / protocol reads
```

### Design rationale

- The official scaffold is TypeScript and exposes an MCP server.
- The challenge requested Python custom tools and a virtual environment.
- Therefore, the Python agent acts as an external MCP client rather than rewriting Mantle contract logic.
- Mantle MCP is the primary deterministic data layer where its tool coverage is sufficient.
- Public APIs complement the scaffold for history and Fluxion discovery.
- Every metric response includes timestamps, source trace and quality warnings.
- Missing data is represented as `null` or `insufficient_history`, not estimated silently.

## 5. Main files

### Official Mantle foundation

- `packages/core/`: Mantle registry, protocol configuration and DeFi business logic.
- `packages/mcp/`: Official Mantle MCP server over stdio.
- `packages/cli/`: Official Mantle CLI.
- `skills/skills/`: Mantle AI Agent Skills submodule.

Primary skills applied conceptually:

- `mantle-defi-operator`: live DeFi reads, venue comparison and evidence quality.
- `mantle-data-indexer`: historical time ranges, provenance and strict handling of missing indexers.

### Python layer

- `research_agent/config.py`
  - Loads `.env`.
  - Stores LLM, MCP, timeout and snapshot configuration.
  - Supports `LLM_PROVIDER=openai|anthropic`.
- `research_agent/mantle_mcp.py`
  - Starts the local Mantle MCP server over stdio.
  - Initializes an MCP session and calls typed tools.
- `research_agent/data_sources.py`
  - DefiLlama protocol history.
  - DefiLlama yield pools.
  - DexScreener Fluxion pair discovery.
  - Append-only local observation storage.
- `research_agent/tools.py`
  - Implements the three custom tools.
  - Defines JSON function schemas used by both LLM adapters.
- `research_agent/prompts.py`
  - Contains the research system prompt and non-hallucination rules.
- `research_agent/agent.py`
  - OpenAI Chat Completions tool loop.
  - Anthropic Messages API tool loop.
- `research_agent/cli.py`
  - Interactive CLI.
  - One-shot question mode.
  - Direct raw-tool execution mode.
  - Friendly hosted-provider HTTP error messages.
- `research_agent/ui.py`
  - Streamlit UI branded as Manti.
  - Suggested prompts, chat history and status sidebar.
  - Calls the same production agent code as the CLI.

### Runtime and documentation

- `RUN_AGENT.bat`: one-click setup and Streamlit launcher.
- `RUN_CLI.bat`: optional terminal interface for debugging.
- `.env.research.example`: safe configuration template.
- `requirements.txt`: Python dependencies.
- `tests_python/test_tools.py`: Python unit tests.
- `RESEARCH_AGENT_GUIDE_VI.md`: complete Vietnamese setup and demo guide.

## 6. Custom tools

### 6.1 `get_defi_metrics`

Input:

```json
{"protocol": "aave"}
```

Supported protocols:

- `aave`
- `fluxion`

Output includes:

- `tvl_usd`
- `apy_pct`
- `liquidity_usd`
- protocol-specific detail
- `observed_at_utc`
- coverage and confidence
- warnings
- source trace

#### Aave behavior

- Primary current source: Mantle MCP `mantle_getLendingMarkets`.
- Calculates total supplied-market TVL from reserve market values.
- Calculates TVL-weighted supply APY.
- Uses supplied TVL as a liquidity proxy, with an explicit warning that it is not instantly withdrawable cash.
- Cross-checks DefiLlama Yields TVL.
- If sources differ by more than 20%, reports a range and a conflict warning.

#### Fluxion behavior

- Queries DexScreener search results.
- Filters Mantle pairs whose DEX ID equals the configured Fluxion factory identifier.
- Aggregates discoverable pair liquidity.
- Treats this as a partial TVL/liquidity view and labels it accordingly.
- Attempts to find Fluxion pools in DefiLlama Yields.
- Returns APY as `null` if no verified feed exists rather than deriving a speculative fee APR.

### 6.2 `analyze_trend`

Input:

```json
{"metric": "TVL", "protocol": "aave", "days": 7}
```

Supported normalized metrics:

- TVL
- Yield/APY
- Liquidity

Behavior:

- Aave TVL uses DefiLlama Mantle protocol history where available.
- Other series fall back to local observations collected by `get_defi_metrics`.
- Requires at least two time-separated observations.
- Returns `insufficient_history` instead of fabricating a trend.
- Direction thresholds:
  - More than +1%: increasing.
  - Less than -1%: decreasing.
  - Otherwise: stable.
- Returns first/last observation timestamps, change values, point count and source.

### 6.3 `generate_research_insight`

Input:

```json
{
  "data": {
    "protocol": "aave",
    "metrics": {
      "tvl_usd": 10000000,
      "apy_pct": 4.2,
      "liquidity_usd": 9000000
    }
  }
}
```

Behavior:

- Accepts a metric/trend object or a list of objects.
- Creates a short deterministic English insight.
- Includes known caveats.
- Does not generate unsupported numbers.
- The LLM may translate the resulting insight to Vietnamese.

## 7. Current LLM provider setup

### Active default: Ollama local

```dotenv
LLM_PROVIDER=openai
OPENAI_API_KEY=ollama
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_MODEL=qwen3:4b
```

Ollama uses an OpenAI-compatible Chat Completions endpoint and ignores the API key value. The selected model supports tool calling. This path has no hosted inference charge but consumes local CPU/GPU and RAM.

`RUN_AGENT.bat`:

1. Checks Node and Python.
2. Installs scaffold dependencies if missing.
3. Initializes Mantle Skills if missing.
4. Builds Mantle MCP if missing.
5. Creates `.venv` if missing.
6. Installs Python dependencies.
7. Appends active Ollama values to old `.env` files if needed.
8. Installs Ollama using `winget` if missing.
9. Starts Ollama if needed.
10. Pulls `qwen3:4b` if missing.
11. Starts the Streamlit UI and opens the browser.

### Optional Anthropic adapter

The code also supports:

```dotenv
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=...
ANTHROPIC_BASE_URL=https://api.shopaikey.com
ANTHROPIC_MODEL=claude-haiku-4-5-20251001
```

This is not the active default.

The tested free endpoint `https://cc.freemodel.dev`, node `claude-t0`, returned the fixed response `Please use Claude Code CLI`. It is intended for Claude Code/Cline and is unsuitable for direct Python Anthropic SDK calls. Do not switch back to it for this application.

### Optional OpenAI-compatible hosted adapter

The existing OpenAI adapter can target another compatible gateway by changing:

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- `OPENAI_MODEL`

SURF was tested but returned HTTP 402 `PAID_BALANCE_ZERO` for Chat API calls. Its Data API onboarding call does not imply free Chat API credit.

## 8. UI

The current interface is a Streamlit application called **Manti**.

Visual direction:

- Soft cream background.
- Mint/lime gradients.
- Cute text mascot `◕‿◕`.
- Rounded research cards and chat bubbles.
- Mantle MCP/Ollama/model/read-only status in the sidebar.
- Suggested Aave, Fluxion, ecosystem and data-quality prompts.
- Chat input fixed near the bottom.
- Responsive wide layout.

Current UI limitations:

- Chat history is displayed, but each `agent.ask()` request is currently stateless at the LLM layer.
- It does not stream tokens or intermediate tool events.
- Tool calls are hidden behind a spinner.
- Metrics are rendered as Markdown rather than native charts/cards.
- The sidebar status says Mantle MCP is ready without actively performing an MCP health call.
- Ollama readiness only checks the local `/api/tags` endpoint, not whether the configured model is loaded.
- Remote Google Fonts are used; offline mode falls back to the browser sans-serif font.

## 9. Setup and run

Recommended Windows flow:

```text
Double-click RUN_AGENT.bat
```

Manual flow:

```powershell
cd C:\Users\BINHHUB\Documents\MANTLE\mantle-defi-research-agent
.\.venv\Scripts\Activate.ps1
npm install
npm run skills:init
npm run build
pip install -r requirements.txt
ollama pull qwen3:4b
python -m streamlit run research_agent\ui.py
```

CLI debug mode:

```powershell
RUN_CLI.bat
```

Direct raw tools:

```powershell
python -m research_agent.cli --tool get_defi_metrics --protocol aave
python -m research_agent.cli --tool get_defi_metrics --protocol fluxion
python -m research_agent.cli --tool analyze_trend --protocol aave --metric TVL --days 7
```

## 10. Verification status

Confirmed during implementation:

- Node.js: available.
- Python 3.11: available.
- Mantle Skills submodule initialized.
- `npm run build`: succeeds after cross-platform build-script fixes.
- Live Mantle MCP `mantle_getLendingMarkets`: succeeded.
- Live DefiLlama Aave history: succeeded.
- Live DexScreener Fluxion discovery: succeeded.
- Python tests: 3 passed.
- Python compile check: passed.
- Streamlit AppTest: no exceptions, five buttons detected.
- Streamlit local health endpoint: HTTP 200.

Full official scaffold test status at the checked-out upstream commit:

- 231 tests passed.
- 9 tests failed.

The nine failures appeared to be upstream baseline inconsistencies rather than Python research-layer regressions:

- Root/workspace version metadata mismatch.
- Test expectations missing a newly registered tool.
- Skill submodule branch expectation mismatch.
- Indexer tests using an intentionally unresolvable example hostname that endpoint security rejects.
- Tool description/catalog expectations lagging current tool definitions.
- A registry confidence expectation mismatch.

Do not hide or delete these upstream failures merely to claim a green suite. First determine whether to pin a stable scaffold release or contribute a targeted upstream fix.

`npm install` also reported vulnerabilities in the upstream dependency tree. Do not run `npm audit fix --force` blindly because it may break scaffold compatibility.

## 11. Cross-platform scaffold modification

The official package build scripts used Unix commands (`rm`, `chmod`) and failed under PowerShell/Windows.

The following files were minimally changed to use Node filesystem calls:

- `packages/core/package.json`
- `packages/cli/package.json`
- `packages/mcp/package.json`

This allows the same build command to run on Windows, macOS and Linux.

## 12. Known data-quality issues

### Aave TVL disagreement

During live testing, Mantle MCP reserve aggregation and DefiLlama history produced materially different TVL values. Potential causes include:

- Different TVL definitions.
- Different reserve coverage.
- Different timestamps or indexing lag.
- Supplied balances versus net protocol TVL.
- Pricing-source differences.

The current implementation flags a greater-than-20% cross-source difference but still needs a formal metric-definition table and reconciliation logic.

### Aave liquidity semantics

`liquidity_usd` is currently a supplied-market TVL proxy. It is not the same as immediately available withdrawal liquidity. A stronger implementation should read available liquidity or utilization per reserve and aggregate carefully.

### Fluxion completeness

Fluxion aggregation is based on discoverable DexScreener search results. Search results may omit pools. This is not guaranteed protocol-wide TVL.

A stronger implementation should:

- Enumerate pools from the verified Fluxion factory.
- Query pool balances/state onchain.
- Deduplicate token balances.
- Price tokens with verified price sources.
- Clearly separate protocol TVL, pool liquidity and 24-hour volume.

### Fluxion APY

No verified complete Fluxion APY source was found in the chosen public feeds. The tool correctly returns `null`, but the competition goal would benefit from a defensible calculated fee APR:

```text
annualized_fee_apr = recent_fee_revenue / average_liquidity * annualization_factor
```

This requires verified fee tiers, volume windows and average liquidity, not a hardcoded assumption.

### Historical series

Only Aave TVL currently has a useful third-party protocol history path. Other trends require repeated local observations. The local JSONL snapshot store is demo-friendly but not production-grade.

## 13. High-priority improvement backlog

### P0 — Demo correctness

1. Test the complete Ollama tool loop after `qwen3:4b` finishes downloading.
2. Confirm Qwen reliably calls all three custom tools with valid arguments.
3. Add an explicit model/tool capability check during startup.
4. Remove stale hosted-provider credentials from `.env` without logging them.
5. Make Mantle MCP status in the UI a real health/discovery check.
6. Add user-friendly errors for Ollama offline/model missing/context exhausted.

### P1 — Research quality

1. Define TVL, supplied TVL, available liquidity, utilization and APY precisely.
2. Reconcile Aave values across MCP and DefiLlama.
3. Read actual Aave available liquidity and utilization per reserve.
4. Replace Fluxion search aggregation with factory-first pool discovery.
5. Add a defensible Fluxion fee APR calculation.
6. Add freshness thresholds and stale-data rejection.
7. Add per-field confidence instead of only response-level confidence.

### P1 — UI/demo value

1. Stream intermediate events such as “Reading Aave markets” and “Analyzing 7-day history”.
2. Render metric cards for TVL, APY, liquidity and percentage change.
3. Render a 7-day line chart from the returned trend series.
4. Add source chips linking to evidence.
5. Add an expandable “How Manti reached this conclusion” section.
6. Add export to Markdown/PNG for posting on X.
7. Add English/Vietnamese output toggle.
8. Preserve actual multi-turn conversation context.

### P2 — Engineering quality

1. Add mocked tests for Mantle MCP, DefiLlama and DexScreener failures.
2. Add integration tests for both OpenAI and Anthropic tool loops.
3. Add Streamlit AppTest coverage for suggestions, reset and errors.
4. Add JSON schema/Pydantic output models.
5. Add retry/backoff and provider-specific timeouts.
6. Add cache TTLs to reduce public API calls.
7. Replace JSONL with SQLite for indexed history and retention.
8. Add structured logs with secret redaction.
9. Add a GitHub Actions workflow for Python tests and Node build.
10. Pin dependencies after compatibility verification.

## 14. Suggested competition demo

A 60–90 second recording could show:

1. The official Mantle Agent Scaffold repository and initialized Mantle Skills.
2. One-click launch through `RUN_AGENT.bat`.
3. Manti UI with both Mantle MCP and Ollama marked online.
4. Prompt: “Analyze Aave TVL and yield on Mantle over the last 7 days. Answer in Vietnamese.”
5. Visible tool-progress events.
6. Metric cards and a trend chart.
7. A concise English insight and Vietnamese translation.
8. Source trace, timestamps and a data-quality caveat.
9. Fluxion-versus-Aave comparison showing honest metric-definition differences.

The demo should explicitly say:

- Built on the official Mantle Agent Scaffold.
- Uses Mantle AI Agent Skills.
- Adds three custom research tools.
- Grounds conclusions in live data with timestamps and source traces.
- Refuses to fabricate missing APY/history.
- Runs locally without a paid LLM API.

## 15. Questions Claude should answer during review

Please inspect the actual code rather than relying only on this summary, then answer:

1. Are the metric definitions financially correct and comparable?
2. Is the Aave aggregation double-counting anything?
3. What is the most reliable way to calculate available Aave liquidity on Mantle?
4. How should Fluxion pools be enumerated from verified contracts?
5. Can Fluxion fee APR be calculated reproducibly from onchain/indexer data?
6. Is `qwen3:4b` reliable enough for multi-step function calling, or should another local model be used?
7. Does the OpenAI tool loop correctly preserve assistant tool-call messages for Ollama?
8. Does the Anthropic tool-result loop exactly follow the Messages API contract?
9. What should be refactored before adding streaming and multi-turn memory?
10. What UI changes would make the project stand out in a 90-second competition demo?
11. Which upstream scaffold commit/release should be pinned for reproducibility?
12. Which security/privacy statements must appear in the README and demo?

## 16. Constraints for further changes

- Preserve the official Mantle Scaffold as the foundation.
- Preserve or improve Mantle Skills usage.
- Keep research read-only.
- Never fabricate endpoint URLs or historical data.
- Never hide data-source disagreement.
- Do not construct or broadcast transactions.
- Do not add secrets to source control.
- Preserve Windows one-click usability.
- Prefer a reliable demo over unnecessary architectural complexity.
- Verify changes with tests and live read-only calls where appropriate.

## 17. Recommended first review sequence for Claude

```text
1. Read this file.
2. Read README.md and RESEARCH_AGENT_GUIDE_VI.md.
3. Read research_agent/prompts.py.
4. Read research_agent/tools.py and data_sources.py.
5. Read research_agent/mantle_mcp.py.
6. Read research_agent/agent.py.
7. Read research_agent/ui.py and RUN_AGENT.bat.
8. Run Python tests.
9. Run npm build.
10. Run raw Aave and Fluxion tools.
11. Run the UI and test the full Ollama tool loop.
12. Propose a prioritized patch plan before making major changes.
```

## 18. Useful commands for Claude

```powershell
# Project state
git status --short
git diff --check

# Python verification
.\.venv\Scripts\python.exe -m pytest -q tests_python
.\.venv\Scripts\python.exe -m compileall -q research_agent

# Node/scaffold verification
npm run build
npm test

# Raw research tools
.\.venv\Scripts\python.exe -m research_agent.cli --tool get_defi_metrics --protocol aave
.\.venv\Scripts\python.exe -m research_agent.cli --tool get_defi_metrics --protocol fluxion
.\.venv\Scripts\python.exe -m research_agent.cli --tool analyze_trend --protocol aave --metric TVL --days 7

# Local model
ollama list
ollama run qwen3:4b

# UI
.\.venv\Scripts\python.exe -m streamlit run research_agent\ui.py
```

---

This document is a handoff, not proof that every metric is production-grade. The central next task is to strengthen financial definitions and data coverage while preserving the current simple demo path.
