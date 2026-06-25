# Mantle DeFi Research Agent — Hướng dẫn Bước 1 đến Bước 6

Kiến trúc dùng repo `mantle-xyz/mantle-agent-scaffold` làm nền tảng dữ liệu chính thức. Mantle MCP cung cấp các read tool có schema và dữ liệu onchain; Python layer bổ sung ba research tool, phân tích xu hướng, provenance và giao diện hội thoại. Agent chỉ đọc dữ liệu, không ký hoặc broadcast giao dịch.

## Bước 1: Setup project

### Chạy một click trên Windows

Double-click `RUN_AGENT.bat`. Lần đầu file sẽ tự cài dependency, build Mantle MCP, cài Ollama và tải `qwen3:4b`; sau đó giao diện Manti tự mở trong trình duyệt. Không cần API key hoặc credit. Dùng `RUN_CLI.bat` nếu cần terminal để debug.

Browser Search là fallback tùy chọn. Repo `Johell1NS/browser-search` được giữ dưới dạng Git submodule và Manti gọi SearXNG local qua tool `web_search`. Muốn bật, cài Docker Desktop rồi chạy `START_BROWSER_SEARCH.bat`. Nếu không bật, Mantle MCP, DefiLlama, CoinGecko, Bybit và DexScreener vẫn hoạt động bình thường.

### 1.1 Yêu cầu môi trường

- Git
- Node.js 20 trở lên và npm
- Python 3.11 trở lên
- Ollama local miễn phí; BAT có thể tự cài bằng Windows Package Manager

Kiểm tra:

```powershell
git --version
node --version
npm --version
python --version
```

### 1.2 Clone Mantle Agent Scaffold chính thức

```powershell
git clone https://github.com/mantle-xyz/mantle-agent-scaffold.git mantle-defi-research-agent
cd mantle-defi-research-agent
git submodule update --init --recursive
```

Lệnh submodule lấy `mantle-xyz/mantle-skills`, được pin theo commit của scaffold. Có thể dùng script tương đương của repo:

```powershell
npm run skills:init
```

### 1.3 Build Mantle MCP

```powershell
npm install
npm run build
npm test
```

Bản project này đã đổi thao tác dọn `dist` trong ba package từ lệnh Unix `rm/chmod` sang Node filesystem calls, nên cùng một `npm run build` chạy được trên PowerShell, macOS và Linux.

Lưu ý kiểm chứng tại commit scaffold hiện tại: `npm run build` thành công, nhưng full upstream `npm test` còn 9 failure baseline không phát sinh từ Python research layer (version metadata/test expectation lệch nhau, endpoint DNS giả trong indexer tests, và một số tool catalog expectations cũ). Không nên sửa các test này chỉ để “xanh” bài demo; ghi rõ upstream state và chạy `pytest -q tests_python` cho phần custom.

Chạy riêng MCP server để kiểm tra (nhấn `Ctrl+C` để dừng):

```powershell
$env:MANTLE_MCP_TRANSPORT = "stdio"
npm start -w packages/mcp
```

MCP dùng stdio nên khi chạy trực tiếp có thể không in giao diện chat; Python client sẽ khởi động và giao tiếp với process này.

### 1.4 Tạo Python virtual environment

PowerShell trên Windows:

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 1.5 Cấu hình environment

```powershell
Copy-Item .env.research.example .env
```

Sửa `.env`:

```dotenv
LLM_PROVIDER=openai
OPENAI_API_KEY=ollama
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_MODEL=qwen3:4b
MANTLE_MCP_COMMAND=node
MANTLE_MCP_ARGS=packages/mcp/dist/index.js
```

Không commit `.env`. Chạy smoke test tool không cần API key:

```powershell
python -m research_agent.cli --tool get_defi_metrics --protocol aave
```

Chạy agent:

```powershell
python -m research_agent.cli
```

Hoặc hỏi một câu rồi thoát:

```powershell
python -m research_agent.cli --ask "Analyze Aave TVL and yield on Mantle over the last 7 days."
```

## Bước 2: Cấu trúc project

```text
mantle-defi-research-agent/
├── packages/                    # Mantle Agent Scaffold chính thức
│   ├── core/                    # Chain config, protocol registry, typed DeFi logic
│   ├── cli/                     # Mantle CLI
│   └── mcp/                     # MCP server được Python agent gọi qua stdio
├── skills/skills/               # Mantle AI Agent Skills submodule
├── research_agent/
│   ├── config.py                # Đọc .env và đường dẫn MCP/snapshot
│   ├── mantle_mcp.py            # MCP Python client cho scaffold
│   ├── data_sources.py          # DefiLlama, DexScreener và snapshot store
│   ├── tools.py                 # Ba custom research tools và JSON schemas
│   ├── prompts.py               # System prompt
│   ├── agent.py                 # LLM tool-calling loop
│   └── cli.py                   # Interactive và one-shot CLI
├── tests_python/                # Unit tests cho Python layer
├── .data/                       # Snapshot runtime, tự tạo và không nên commit
├── requirements.txt             # Python dependencies
├── .env.research.example        # Mẫu cấu hình, không chứa secret
└── RESEARCH_AGENT_GUIDE_VI.md   # Tài liệu demo
```

Hai skill chính được áp dụng:

- `mantle-defi-operator`: discovery/read workflow và yêu cầu dùng dữ liệu live, có freshness/caveat.
- `mantle-data-indexer`: lịch sử phải có time range, provenance và không được tự tạo endpoint. Khi không đủ lịch sử, tool trả `insufficient_history`.

## Bước 3: Custom Tools

Code đầy đủ nằm tại `research_agent/tools.py`; nguồn dữ liệu tại `research_agent/data_sources.py`; kết nối scaffold tại `research_agent/mantle_mcp.py`.

### 3.1 `get_defi_metrics`

Input:

```json
{"protocol": "aave"}
```

Output chính:

```json
{
  "protocol": "aave",
  "chain": "Mantle",
  "metrics": {
    "tvl_usd": 0,
    "apy_pct": 0,
    "liquidity_usd": 0
  },
  "observed_at_utc": "...",
  "quality": {"coverage": 1, "warnings": []},
  "source_trace": []
}
```

- Aave: gọi `mantle_getLendingMarkets` từ Mantle MCP. DefiLlama Yields là fallback/cross-check.
- Fluxion: tổng hợp các pool Fluxion trên Mantle do DexScreener trả về. Đây là discoverable liquidity, nên output luôn ghi caveat về coverage.
- Không có APY Fluxion đã xác minh thì trả `null`; không tự ước tính fee APR.
- Mỗi lần gọi lưu một observation vào `.data/metric_snapshots.jsonl` để có lịch sử riêng cho demo định kỳ.

Test trực tiếp:

```powershell
python -m research_agent.cli --tool get_defi_metrics --protocol fluxion
```

### 3.2 `analyze_trend`

Input:

```json
{"metric":"TVL","protocol":"aave","days":7}
```

Logic:

1. Chuẩn hóa `TVL`, `Yield/APY`, `Liquidity`.
2. Với Aave TVL, lấy series Mantle từ DefiLlama protocol history.
3. Nếu không có series công khai phù hợp, đọc local observations.
4. Chỉ kết luận khi có ít nhất hai điểm; ngưỡng hơn `+1%` là `increasing`, dưới `-1%` là `decreasing`, còn lại là `stable`.
5. Nếu thiếu dữ liệu, trả `insufficient_history`, không tạo nhận xét giả.

Test:

```powershell
python -m research_agent.cli --tool analyze_trend --protocol aave --metric TVL --days 7
```

Trong production, chạy collector theo lịch để Fluxion có series ổn định:

```powershell
python -m research_agent.cli --tool get_defi_metrics --protocol fluxion
```

Có thể đặt lệnh này trong Windows Task Scheduler hoặc cron mỗi giờ. Nếu có GraphQL/SQL indexer được xác minh, thay local store bằng endpoint đó; không hardcode endpoint giả.

### 3.3 `generate_research_insight`

Input là một object hoặc danh sách kết quả metrics/trend:

```json
{
  "data": {
    "protocol": "aave",
    "metrics": {"tvl_usd": 10000000, "apy_pct": 4.2, "liquidity_usd": 9000000}
  }
}
```

Tool tạo insight ngắn bằng tiếng Anh, chỉ dùng số đã cung cấp và giữ caveat. Agent có thể dịch phần insight sang tiếng Việt sau đó.

### 3.4 Tích hợp vào scaffold

Luồng tích hợp thực tế:

```text
User → Python agent → custom tool → Mantle MCP → Mantle RPC/public source
                                  ↘ provenance + snapshots → trend/insight
```

`MantleMCPClient` khởi động `packages/mcp/dist/index.js`, gọi `initialize`, sau đó gọi tool theo MCP schema. Vì vậy scaffold vẫn là nền tảng dữ liệu Aave và Mantle Skills vẫn kiểm soát workflow; Python không sao chép logic contract/RPC.

## Bước 4: Định nghĩa Agent

Agent chính nằm tại `research_agent/agent.py`. Nó đăng ký đúng ba JSON function schemas:

- `get_defi_metrics`
- `analyze_trend`
- `generate_research_insight`

System prompt nằm tại `research_agent/prompts.py`. Các quy tắc quan trọng:

- Chỉ nghiên cứu DeFi trên Mantle, ưu tiên Aave/Fluxion.
- Phải gọi tool trước khi nêu số hiện tại hoặc xu hướng.
- Phân biệt TVL và withdrawable liquidity.
- Luôn nêu timestamp, source, warning và confidence.
- Không đủ hai observation thì không kết luận trend.
- So sánh phải lấy dữ liệu cả hai protocol.
- Chỉ read-only; không ký hoặc broadcast transaction.

Test one-shot:

```powershell
python -m research_agent.cli --ask "Compare current liquidity between Fluxion and Aave on Mantle. Answer in English."
```

Test tự động:

```powershell
pytest -q tests_python
```

## Bước 5: Ví dụ Demo

Các output dưới đây là format minh họa. Số thực phải được tool lấy tại thời điểm demo, không chép số mẫu vào bài nộp.

### Demo 1 — Aave 7 ngày

Prompt:

```text
Analyze Aave TVL and yield on Mantle over the last 7 days. Include sources and caveats.
```

Agent sẽ gọi:

1. `get_defi_metrics(protocol="aave")`
2. `analyze_trend(metric="TVL", protocol="aave", days=7)`
3. `analyze_trend(metric="Yield", protocol="aave", days=7)`
4. `generate_research_insight(data=...)`

Format trả lời:

```text
Summary: Aave's current supplied-market TVL is $X, with a TVL-weighted supply APY of Y%.
Trend: TVL changed Z% over 7 days. APY history is insufficient/...
Insight: ...
Sources & caveats: Mantle MCP, DefiLlama; supplied TVL is not instantly withdrawable liquidity.
```

### Demo 2 — So sánh Fluxion và Aave

Prompt:

```text
Compare liquidity between Fluxion and Aave on Mantle. Do not hide data coverage differences.
```

Agent gọi metrics cho cả hai protocol rồi tạo insight. Kết quả phải nói rõ Aave dùng supplied-market liquidity proxy, trong khi Fluxion là tổng discoverable pool liquidity; đây không phải hai đại lượng hoàn toàn tương đương.

### Demo 3 — Mantle DeFi insight hiện tại

Prompt:

```text
Give me a concise English research insight on the current Mantle DeFi conditions using Aave and Fluxion evidence, then translate it into Vietnamese.
```

Agent trả phần English trước, sau đó Vietnamese, kèm timestamp/source/caveat.

## Bước 6: Sử dụng và record demo

### 6.1 Chạy hằng ngày

```powershell
cd mantle-defi-research-agent
.\.venv\Scripts\Activate.ps1
npm run build
python -m research_agent.cli
```

Muốn ép ngôn ngữ, ghi trực tiếp trong prompt:

```text
Answer in English.
```

Hoặc:

```text
Write the research insight in English first, then provide a Vietnamese translation.
```

### 6.2 Checklist demo 60–90 giây

1. Mở terminal và cho thấy repo URL/README của Mantle Agent Scaffold.
2. Chạy `npm run skills:init` hoặc hiển thị `skills/skills/mantle-defi-operator`.
3. Chạy một raw tool để cho thấy JSON có `observed_at_utc`, `source_trace`, `quality`.
4. Chạy Demo 1 để thể hiện chuỗi tool metrics → trend → insight.
5. Chạy Demo 2 để thể hiện comparison và caveat đúng kỹ thuật.
6. Chụp frame cuối có insight ngắn, timestamp và source.

### 6.3 Nội dung bài đăng X

Nêu bốn điểm ngắn:

- Built on the official Mantle Agent Scaffold + Mantle AI Agent Skills.
- Live Aave/Fluxion TVL, APY and liquidity research.
- Evidence-based trend analysis with explicit data-quality handling.
- Read-only, reproducible output with timestamps and source trace.

Không đưa API key, `.env`, private key hoặc địa chỉ ví nhạy cảm vào screenshot/video.

### 6.4 Giới hạn cần trình bày trung thực

- Public API có thể rate-limit hoặc thay đổi coverage.
- Fluxion chưa có historical protocol feed đầy đủ trong nguồn đang dùng; cần tích lũy snapshot hoặc kết nối indexer chính thức.
- Aave `liquidity_usd` hiện là supplied TVL proxy, không phải toàn bộ cash có thể rút ngay.
- Insight là research output, không phải financial advice.

Thiết kế này ưu tiên demo được ngay, số liệu có nguồn và khả năng mở rộng sang indexer/database mà không thay đổi interface ba custom tool.
