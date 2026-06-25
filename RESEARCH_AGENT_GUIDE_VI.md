# Hướng Dẫn Manti - Mantle DeFi Research Agent

Manti là agent nghiên cứu DeFi trên Mantle theo nguyên tắc read-only. Agent dùng Mantle Agent Scaffold MCP làm nguồn dữ liệu Mantle chính thức, sau đó bổ sung lớp Python để tổng hợp dữ liệu DeFi, phân tích xu hướng, lưu provenance và trình bày kết quả trong giao diện Streamlit.

Manti không giữ private key, không ký giao dịch và không broadcast giao dịch. Kết quả chỉ phục vụ nghiên cứu, không phải lời khuyên tài chính.

## 1. Mục Tiêu

Manti gom nhiều năng lực vào một giao diện duy nhất:

- Lấy dữ liệu Mantle/protocol qua Mantle MCP khi có thể
- Lấy dữ liệu DeFi hiện tại qua DefiLlama, DexScreener, CoinGecko, Bybit và nguồn Mantle công khai
- Phân tích xu hướng khi có ít nhất hai quan sát theo thời gian
- Tạo insight ngắn, có timestamp, source trace, cảnh báo và mức tự tin
- Dùng web search/browser stack chỉ khi thiếu ngữ cảnh định tính
- Luôn phân biệt TVL, supplied TVL, available liquidity, volume và yield

## 2. Cài Đặt

Yêu cầu:

- Git
- Node.js 20 trở lên
- Python 3.11 trở lên
- npm
- Ollama nếu muốn chạy LLM local miễn phí
- Docker Desktop nếu muốn dùng browser-search local

Clone và cài dependency:

```powershell
git clone https://github.com/mantle-xyz/mantle-agent-scaffold.git mantle-defi-research-agent
cd mantle-defi-research-agent
git submodule update --init --recursive

npm install
npm run skills:init
npm run build
```

Tạo Python virtual environment:

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Tạo file môi trường:

```powershell
Copy-Item .env.research.example .env
```

Cấu hình mặc định cho Ollama:

```dotenv
LLM_PROVIDER=openai
OPENAI_API_KEY=ollama
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_MODEL=qwen3:4b
MANTLE_MCP_COMMAND=node
MANTLE_MCP_ARGS=packages/mcp/dist/index.js
```

Không commit `.env`.

## 3. Chạy Agent

Chạy giao diện:

```powershell
streamlit run research_agent/ui.py
```

Chạy CLI tương tác:

```powershell
python -m research_agent.cli
```

Hỏi một câu rồi thoát:

```powershell
python -m research_agent.cli --ask "Compare current liquidity between Fluxion and Aave on Mantle. Include sources and caveats."
```

Gọi trực tiếp tool nghiên cứu:

```powershell
python -m research_agent.cli --tool get_defi_metrics --protocol aave
python -m research_agent.cli --tool get_defi_metrics --protocol fluxion
python -m research_agent.cli --tool analyze_trend --protocol aave --metric TVL --days 7
```

## 4. Cấu Trúc Project

```text
mantle-defi-research-agent/
  packages/
    core/                  # Logic TypeScript dùng chung cho Mantle
    cli/                   # Mantle CLI
    mcp/                   # MCP server được Python agent gọi qua stdio
  research_agent/
    agent.py               # LLM tool loop
    tools.py               # Tool nghiên cứu callable
    data_sources.py        # DefiLlama, DexScreener, market APIs, snapshot store
    mantle_mcp.py          # MCP Python client
    browser_search.py      # SearXNG -> Camofox -> CloakBrowser
    ui.py                  # Streamlit UI
    prompts.py             # System prompt và quy tắc nghiên cứu
  tests_python/            # Test cho Python research layer
  skills/                  # Mantle skills submodule
  integrations/            # Browser-search và Camofox submodules
  .data/                   # Snapshot runtime, không nên commit
```

## 5. Các Tool Chính

### `get_defi_metrics`

Lấy metric hiện tại cho protocol.

Ví dụ:

```json
{"protocol": "aave"}
```

Output quan trọng:

- `metrics`: TVL, APY/yield, liquidity hoặc volume khi có nguồn phù hợp
- `observed_at_utc`: thời điểm quan sát
- `source_trace`: nguồn dữ liệu đã dùng
- `quality.warnings`: cảnh báo coverage, proxy metric hoặc dữ liệu thiếu

### `analyze_trend`

Phân tích hướng thay đổi của một metric.

Ví dụ:

```json
{"protocol": "aave", "metric": "TVL", "days": 7}
```

Trend chỉ hợp lệ khi có ít nhất hai quan sát theo thời gian. Nếu dữ liệu lịch sử chưa đủ, tool trả `insufficient_history` thay vì tự suy đoán.

### `generate_research_insight`

Tạo insight ngắn từ dữ liệu đã có. Tool này không tự bịa số; nó chỉ diễn giải dữ liệu đầu vào và giữ caveat.

## 6. Luồng Dữ Liệu

```text
User prompt
  -> Python agent
  -> tool routing
  -> Mantle MCP / structured APIs / optional browser stack
  -> provenance + quality checks
  -> final research answer
```

Thứ tự ưu tiên nguồn:

1. Mantle MCP cho dữ liệu Mantle/protocol có thẩm quyền
2. Structured DeFi/market APIs cho metric hiện tại
3. Snapshot local cho lịch sử khi nguồn public không có series phù hợp
4. Browser search chỉ để bổ sung ngữ cảnh định tính

Web snippets không thay thế dữ liệu MCP, contract đã xác minh hoặc market-data API.

## 7. Prompt Demo

Demo Aave 7 ngày:

```text
Analyze Aave TVL and yield on Mantle over the last 7 days. Include sources and caveats.
```

So sánh Aave và Fluxion:

```text
Compare liquidity between Fluxion and Aave on Mantle. Do not hide data coverage differences.
```

Insight song ngữ:

```text
Give me a concise English research insight on current Mantle DeFi conditions using Aave and Fluxion evidence, then translate it into Vietnamese.
```

## 8. Checklist Trước Khi Push GitHub

Chạy các lệnh kiểm tra:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests_python
.\.venv\Scripts\python.exe -m compileall -q research_agent
npm run build
git diff --check
```

Nếu có thay đổi UI, mở Streamlit và kiểm tra một luồng hỏi đáp thật.

Nên kiểm tra thêm:

- `.env` không bị stage
- `.data/` runtime snapshot không bị commit trừ khi có lý do rõ ràng
- README không còn lỗi mã hóa
- Output demo có timestamp, source trace và caveat

## 9. Giới Hạn Cần Nói Rõ

- Public APIs có thể rate-limit hoặc thay đổi coverage
- Fluxion có thể thiếu historical feed đầy đủ trong nguồn public hiện tại
- Aave supplied TVL không đồng nghĩa toàn bộ liquidity có thể rút ngay
- Trend không được kết luận nếu thiếu ít nhất hai điểm dữ liệu
- MNT price chỉ là bối cảnh, không phải bằng chứng nguyên nhân cho DeFi metrics
- Manti là công cụ nghiên cứu read-only, không phải hệ thống giao dịch

## 10. Gợi Ý Bài Đăng GitHub/X

Các điểm nên nhấn mạnh:

- Built on the official Mantle Agent Scaffold and Mantle AI Agent Skills
- Read-only Mantle DeFi research with live metrics and source trace
- Aave/Fluxion TVL, liquidity, yield, and trend analysis
- Explicit data-quality warnings instead of hidden assumptions
- Free local demo path with Ollama

Không đưa API key, `.env`, seed phrase, private key hoặc thông tin ví nhạy cảm vào screenshot/video.
