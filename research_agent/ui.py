from __future__ import annotations

import asyncio
import base64
from datetime import datetime
import inspect
from pathlib import Path
import re

import httpx
import streamlit as st

from research_agent.agent import MantleResearchAgent
from research_agent.config import load_settings
from research_agent.data_sources import PublicDataSources
from research_agent.manti_pet import render_manti_pet
from research_agent.ui_format import escape_markdown_math


MANTI_IMAGE_DATA = base64.b64encode(
    (Path(__file__).with_name("assets") / "manti-graduate.png").read_bytes()
).decode("ascii")
MANTLE_LOGO_DATA = base64.b64encode(
    (Path(__file__).with_name("assets") / "mantle-logo.png").read_bytes()
).decode("ascii")
BROWSER_TAB_LOGO = str(Path(__file__).with_name("assets") / "browser-tab-logo.png")


st.set_page_config(
    page_title="Manti - Mantle DeFi Research Agent",
    page_icon=BROWSER_TAB_LOGO,
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --ink: #edf7f3;
        --muted: #91aaa1;
        --mint: #62d9af;
        --mint-soft: #b8f4df;
        --deep: #071511;
        --panel: #0b211a;
        --panel-raised: #0f2b22;
        --line: rgba(183, 230, 212, .13);
        --line-strong: rgba(98, 217, 175, .32);
        --radius: 16px;
    }

    html, body, [class*="css"] {
        font-family: "Aptos", "Segoe UI Variable", "Segoe UI", sans-serif;
        font-feature-settings: "ss01" 1, "cv01" 1;
    }
    .stApp {
        color: var(--ink);
        background:
            radial-gradient(circle at 78% -12%, rgba(64, 146, 116, .18), transparent 34rem),
            linear-gradient(160deg, #071813 0%, var(--deep) 48%, #06110e 100%);
    }
    [data-testid="stHeader"] { background: transparent; height: 2.25rem; }
    [data-testid="stToolbar"], [data-testid="stDecoration"], .stDeployButton { display:none!important; }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(10, 31, 25, .98), rgba(6, 20, 16, .98));
        border-right: 1px solid var(--line);
        flex-shrink: 0!important;
    }
    @media (min-width: 781px) {
      [data-testid="stSidebar"],
      [data-testid="stSidebar"][aria-expanded="false"] {
        display:block!important;
        visibility:visible!important;
        transform:none!important;
        margin-left:0!important;
        width:304px!important;
        min-width:304px!important;
      }
      [data-testid="stSidebar"] > div:first-child,
      [data-testid="stSidebar"][aria-expanded="false"] > div:first-child {
        visibility:visible!important;
        transform:none!important;
        margin-left:0!important;
        left:0!important;
        width:304px!important;
        min-width:304px!important;
      }
    }
    [data-testid="stSidebar"] > div:first-child { padding-top: 1rem; }
    [data-testid="stSidebarUserContent"] {
        display:block!important;
        visibility:visible!important;
        opacity:1!important;
        padding-left: 1.15rem;
        padding-right: 1.15rem;
    }
    .block-container { max-width: 1180px; padding: 1.1rem 2.1rem 6.5rem; margin-left: 0; }

    .brand { display:flex; align-items:center; gap:.75rem; margin:0 0 1rem; }
    .brand-mark, .hero-mark {
        display:grid; place-items:center; overflow:hidden;
        background: #102d24; border: 1px solid var(--line);
    }
    .brand-mark { width:42px; height:42px; border-radius:12px; }
    .brand-mark img { width:42px; height:42px; object-fit:cover; }
    .brand-name { color:var(--ink); font-size:1rem; font-weight:650; letter-spacing:-.025em; }
    .brand-sub { color:var(--muted); font-size:.7rem; margin-top:.08rem; }

    .status-card {
        padding:.75rem .8rem; border:1px solid var(--line); border-radius:var(--radius);
        background:rgba(14, 40, 32, .62); margin:.75rem 0;
    }
    .status-row { color:#c4d8d0; display:flex; justify-content:space-between; align-items:center; gap:.5rem; margin:.34rem 0; font-size:.74rem; }
    .status-dot { display:inline-block; width:6px; height:6px; border-radius:50%; background:var(--mint); margin-right:8px; }
    .status-pill { font-size:.62rem; font-weight:650; color:var(--mint-soft); background:rgba(98, 217, 175, .09); border:1px solid rgba(98, 217, 175, .12); padding:.14rem .42rem; border-radius:999px; }

    .hero { position:relative; isolation:isolate; overflow:hidden; display:grid; grid-template-columns:minmax(0,1fr) 190px; align-items:center; min-height:230px; padding:2rem 2.1rem; border:1px solid var(--line-strong); border-radius:var(--radius); background:linear-gradient(135deg,rgba(15, 51, 40, .96),rgba(7, 28, 22, .94)); box-shadow:0 26px 70px rgba(0, 17, 13, .3), inset 0 1px 0 rgba(220, 255, 243, .06); }
    .hero::before { content:""; position:absolute; z-index:-1; width:300px; height:300px; right:-100px; top:-135px; border-radius:50%; background:rgba(98, 217, 175, .08); }
    .hero-brand { display:flex; align-items:center; gap:.55rem; margin-bottom:1.15rem; color:var(--mint-soft); font-size:.72rem; font-weight:650; letter-spacing:.04em; }
    .hero-brand img { width:25px; height:25px; border-radius:8px; }
    .hero h1 { color:#f3faf7; font-size:clamp(2.2rem,5vw,4.15rem); line-height:.98; letter-spacing:-.065em; margin:0; font-weight:670; }
    .hero p { color:#a9c2b8; margin:.9rem 0 0; line-height:1.55; font-size:.94rem; max-width:620px; }
    .hero-visual { display:grid; place-items:center; }
    .hero-mark { width:152px; height:152px; border-radius:var(--radius); background:linear-gradient(145deg,rgba(98,217,175,.12),rgba(98,217,175,.025)); box-shadow:inset 0 1px 0 rgba(255,255,255,.06); }
    .hero-mark img { width:142px; height:142px; object-fit:contain; }

    .section-label { color:#b7cbc3; font-size:.76rem; font-weight:650; letter-spacing:.01em; margin:1.45rem 0 .65rem; }
    .stButton > button {
        width:100%; min-height:52px; text-align:left; justify-content:flex-start;
        border:1px solid var(--line); border-radius:12px; background:rgba(13, 39, 31, .74);
        color:#dcebe5; padding:.65rem .85rem; font-weight:550; font-size:.82rem;
        box-shadow:inset 0 1px 0 rgba(255,255,255,.025); transition:background .18s ease,border-color .18s ease,transform .18s ease,color .18s ease;
    }
    .stButton > button:hover { border-color:var(--line-strong); color:#f3faf7; background:#123a2e; transform:translateY(-1px); }
    .stButton > button:active { transform:translateY(0) scale(.985); }
    .stButton > button:focus-visible { outline:2px solid var(--mint); outline-offset:2px; }
    [data-testid="stSidebar"] .stButton > button { min-height:42px; }
    [data-testid="stSidebar"] .stButton > button[kind="primary"] {
        justify-content:center; color:#092019; background:var(--mint); border-color:var(--mint);
        font-weight:700; box-shadow:0 8px 22px rgba(30, 109, 82, .18);
    }
    [data-testid="stSidebar"] .stButton > button[kind="primary"]:hover { color:#061813; background:#78e3bd; border-color:#78e3bd; }
    [data-testid="stSidebar"] .stButton > button[kind="secondary"] { justify-content:center; background:transparent; }
    [data-testid="stHorizontalBlock"] .stButton > button {
        min-height:64px; padding:.72rem .9rem .72rem 1rem;
        border-left:2px solid rgba(98,217,175,.34); background:rgba(10,31,25,.52);
    }
    [data-testid="stHorizontalBlock"] .stButton > button:hover { border-left-color:var(--mint); }

    .pipeline { display:grid; grid-template-columns:repeat(3,1fr); margin:.7rem 0 1rem; border:1px solid var(--line); border-radius:var(--radius); background:rgba(8,27,21,.48); overflow:hidden; }
    .pipeline-card { position:relative; min-height:154px; padding:1.15rem 1.2rem; border-right:1px solid var(--line); }
    .pipeline-card:last-child { border-right:0; }
    .pipeline-index { color:var(--mint); font-size:.61rem; font-weight:750; letter-spacing:.1em; }
    .pipeline-title { color:#eaf5f1; font-size:.98rem; font-weight:650; letter-spacing:-.02em; margin:.6rem 0 .35rem; }
    .pipeline-copy { color:#8fa99f; font-size:.75rem; line-height:1.55; max-width:38ch; }
    .pipeline-live { display:inline-flex; align-items:center; gap:.4rem; margin-top:.8rem; color:#a8d8c7; font-size:.63rem; }
    .pipeline-live::before { content:""; width:5px; height:5px; border-radius:50%; background:var(--mint); }

    .market-head { display:flex; justify-content:space-between; align-items:end; gap:1rem; margin:1.4rem 0 .55rem; }
    .market-title { color:#effff9; font-size:1.05rem; font-weight:650; letter-spacing:-.02em; }
    .market-source { color:#709b8e; font-size:.66rem; }
    .market-assessment { display:flex; align-items:flex-start; gap:.6rem; margin:.65rem 0 .7rem; padding:.2rem .1rem; color:#9db7ad; font-size:.73rem; line-height:1.5; }
    .market-assessment b { color:#eafff7; text-transform:capitalize; }
    .market-signal { width:8px; height:8px; border-radius:50%; background:var(--mint); box-shadow:0 0 0 4px rgba(127,255,212,.1); }
    [data-testid="stMetric"] { min-height:91px; padding:.75rem .9rem; border-top:1px solid var(--line); border-bottom:1px solid var(--line); background:rgba(8,28,22,.38); }
    [data-testid="stHorizontalBlock"] [data-testid="column"]:first-child [data-testid="stMetric"] { border-left:1px solid var(--line); border-radius:12px 0 0 12px; }
    [data-testid="stHorizontalBlock"] [data-testid="column"]:last-child [data-testid="stMetric"] { border-right:1px solid var(--line); border-radius:0 12px 12px 0; }
    [data-testid="stMetricLabel"] { color:#8db8aa; }
    [data-testid="stMetricValue"] { color:#ecfff8; font-weight:650; letter-spacing:-.025em; }
    .safety-strip { display:flex; gap:.45rem; align-items:flex-start; color:#81aa9e; font-size:.68rem; line-height:1.4; padding:.55rem .65rem; border:1px solid rgba(127,255,212,.1); border-radius:12px; background:rgba(127,255,212,.035); }

    [data-testid="stChatMessage"] {
        color:#e9fff7; background:rgba(11, 35, 28, .72); border:1px solid var(--line);
        border-radius:var(--radius); padding:.5rem .75rem; margin:.55rem 0; box-shadow:none;
    }
    [data-testid="stChatMessage"] p { line-height:1.55; }
    [data-testid="stChatInput"] { max-width:1120px; margin:auto; }
    [data-testid="stChatInput"] > div {
        border:1px solid var(--line-strong); border-radius:var(--radius); background:#0d3026;
        box-shadow:0 18px 44px rgba(0, 13, 10, .34);
    }
    [data-testid="stChatInput"] textarea { color:#eafff7!important; }
    [data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background:transparent!important; }
    [data-testid="stBottom"] { background:linear-gradient(180deg,rgba(4,27,23,0),#041b17 45%)!important; padding-top:1.2rem; }
    [data-testid="stSpinner"] { color:var(--mint); }
    a { color:var(--mint-soft)!important; text-underline-offset:3px; text-decoration-color:rgba(98,217,175,.38)!important; }
    a:hover { color:#e6fff6!important; text-decoration-color:var(--mint)!important; }
    hr { border-color:var(--line)!important; }
    .tiny-note { color:var(--muted); font-size:.72rem; line-height:1.45; }
    #MainMenu, footer { display:none!important; }
    @media (prefers-reduced-motion:reduce) { *, *::before, *::after { scroll-behavior:auto!important; transition-duration:.01ms!important; animation:none!important; } }
    @media (max-width:780px) {
      .block-container { padding: .6rem 1rem 6rem; }
      .hero { grid-template-columns:1fr; min-height:auto; padding:1.4rem; }
      .hero-visual { display:none; }
      .market-head { align-items:flex-start; flex-direction:column; }
      .pipeline { grid-template-columns:1fr; }
      .pipeline-card { min-height:auto; border-right:0; border-bottom:1px solid var(--line); }
      .pipeline-card:last-child { border-bottom:0; }
      [data-testid="column"] { min-width:100%!important; }
      [data-testid="stMetric"] { border:1px solid var(--line)!important; border-radius:12px!important; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def ollama_is_ready() -> bool:
    try:
        return httpx.get("http://localhost:11434/api/tags", timeout=1.5).status_code == 200
    except httpx.HTTPError:
        return False


def browser_stack_status() -> dict[str, bool]:
    """Return a cheap synchronous health view for the optional browser tiers."""
    status = {"searxng": False, "camofox": False, "cloakbrowser": False}
    try:
        response = httpx.get("http://localhost:8080/healthz", timeout=1.5)
        status["searxng"] = response.status_code == 200
    except httpx.HTTPError:
        pass
    try:
        camofox_response = httpx.get("http://localhost:9377/health", timeout=1.5)
        camofox_health = camofox_response.json() if camofox_response.status_code == 200 else {}
        status["camofox"] = bool(camofox_health.get("ok") and camofox_health.get("browserRunning"))
    except (httpx.HTTPError, ValueError):
        pass
    status["cloakbrowser"] = (
        Path(__file__).resolve().parents[1]
        / "integrations"
        / "browser-search"
        / "node_modules"
        / "cloakbrowser"
    ).exists()
    return status


async def ask_agent(question: str) -> str:
    agent = MantleResearchAgent(load_settings())
    try:
        return await agent.ask(question)
    finally:
        await agent.close()


@st.cache_data(ttl=60, show_spinner=False)
def load_mnt_market() -> dict[str, object] | None:
    """Load a cached 24-hour MNT market pulse for the dashboard and pet."""

    async def fetch() -> dict[str, object]:
        source = PublicDataSources(load_settings().request_timeout)
        try:
            return await source.mnt_market_chart(24)
        finally:
            await source.close()

    try:
        return asyncio.run(fetch())
    except Exception:
        return None


def render_mnt_market_panel(market: dict[str, object]) -> None:
    """Render the MNT market pulse consistently on welcome and chat views."""
    st.markdown(
        f"<div class='market-head'><div><div class='section-label' style='margin:0'>Market pulse</div><div class='market-title'>$MNT · Bybit MNTUSDT market</div></div><div class='market-source'>Source: {market['source']} · cached 60 sec</div></div>",
        unsafe_allow_html=True,
    )
    metric_columns = st.columns(3)
    metric_columns[0].metric(
        "MNT price",
        f"${float(market['current_price_usd']):.4f}",
        f"{float(market['change_pct']):+.2f}% / 24h",
    )
    metric_columns[1].metric("24h low", f"${float(market['low_usd']):.4f}")
    metric_columns[2].metric("24h high", f"${float(market['high_usd']):.4f}")
    st.markdown(
        f"<div class='market-assessment'><span class='market-signal'></span><span>Market signal: <b>{market['signal']}</b> · Volatility: <b>{market['volatility']}</b> · Observed range: <b>{float(market['range_pct']):.2f}%</b>. This is market context, not financial advice.</span></div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "[Open MNTUSDT market on Bybit ↗](https://www.bybit.com/trade/spot/MNT/USDT)",
    )


def _extract_manti_metrics(response_text: str) -> tuple[float | None, float | None]:
    """Extract TVL change and APY percentages without raising parse errors."""
    tvl_change: float | None = None
    apy: float | None = None

    tvl_patterns = [
        r"tvl[^%]*?([-+]?\d+\.?\d*)\s*%",
        r"([-+]?\d+\.?\d*)\s*%[^%]*?tvl",
    ]
    for pattern in tvl_patterns:
        match = re.search(pattern, response_text, re.IGNORECASE)
        if match:
            try:
                tvl_change = float(match.group(1))
                break
            except ValueError:
                pass

    apy_patterns = [
        r"apy[^%]*?(\d+\.?\d*)\s*%",
        r"(\d+\.?\d*)\s*%[^%]*?apy",
    ]
    for pattern in apy_patterns:
        match = re.search(pattern, response_text, re.IGNORECASE)
        if match:
            try:
                apy = float(match.group(1))
                break
            except ValueError:
                pass

    return tvl_change, apy


if "manti_tvl_change" not in st.session_state:
    st.session_state.manti_tvl_change = None
if "manti_apy" not in st.session_state:
    st.session_state.manti_apy = None

mnt_market = load_mnt_market()
mnt_change_pct = (
    float(mnt_market["change_pct"])
    if mnt_market and mnt_market.get("change_pct") is not None
    else None
)
mnt_price_usd = (
    float(mnt_market["current_price_usd"])
    if mnt_market and mnt_market.get("current_price_usd") is not None
    else None
)


with st.sidebar:
    st.markdown(
        """
        <div class="brand">
          <div class="brand-mark"><img src="data:image/png;base64,"""
        + MANTLE_LOGO_DATA
        + """" alt="Mantle logo" /></div>
          <div><div class="brand-name">Mantle Intelligence</div><div class="brand-sub">Powered by Manti Agent</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("New research", use_container_width=True, type="primary"):
        st.session_state.messages = []
        st.session_state.manti_tvl_change = None
        st.session_state.manti_apy = None
        st.rerun()
    if st.button("Refresh MNT market", use_container_width=True):
        load_mnt_market.clear()
        st.rerun()

    pet_parameters = inspect.signature(render_manti_pet).parameters
    if "mnt_change_pct" in pet_parameters:
        render_manti_pet(
            tvl_change_pct=st.session_state.manti_tvl_change,
            apy_pct=st.session_state.manti_apy,
            mnt_change_pct=mnt_change_pct,
            mnt_price_usd=mnt_price_usd,
        )
    else:
        # Streamlit can retain an older imported module during hot reload.
        # Keep the UI alive until the next full process restart.
        render_manti_pet(
            tvl_change_pct=st.session_state.manti_tvl_change,
            apy_pct=st.session_state.manti_apy,
        )

    ready = ollama_is_ready()
    browser_status = browser_stack_status()
    browser_count = sum(browser_status.values())
    st.markdown(
        f"""
        <div class="status-card">
          <div class="status-row"><span><i class="status-dot"></i>Mantle MCP</span><span class="status-pill">Ready</span></div>
          <div class="status-row"><span><i class="status-dot"></i>Ollama local</span><span class="status-pill">{'Online' if ready else 'Offline'}</span></div>
          <div class="status-row"><span><i class="status-dot"></i>Browser stack</span><span class="status-pill">{browser_count}/3 ready</span></div>
          <div class="status-row"><span>SearXNG · Camofox · Cloak</span><b>{'✓' if browser_status['searxng'] else '–'} · {'✓' if browser_status['camofox'] else '–'} · {'✓' if browser_status['cloakbrowser'] else '–'}</b></div>
          <div class="status-row"><span>Model</span><b>qwen3:4b</b></div>
          <div class="status-row"><span>Mode</span><b>Read-only</b></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<div class='safety-strip'><span>◈</span><span>Read-only research · no wallet key · local AI<br>{datetime.now().strftime('%d %b %Y')}</span></div>",
        unsafe_allow_html=True,
    )


if "messages" not in st.session_state:
    st.session_state.messages = []

if not st.session_state.messages:
    st.markdown(
        f"""
        <div class="hero">
          <div>
            <div class="hero-brand"><img src="data:image/png;base64,{MANTLE_LOGO_DATA}" alt="Mantle logo" />Mantle DeFi intelligence</div>
            <h1>Research Mantle<br>with evidence.</h1>
            <p>Ask Manti for live ecosystem research, source traces and clear data-quality notes.</p>
          </div>
          <div class="hero-visual"><div class="hero-mark"><img src="data:image/png;base64,{MANTI_IMAGE_DATA}" alt="Manti mascot" /></div></div>
        </div>
        <div class="section-label">Try a research prompt</div>
        """,
        unsafe_allow_html=True,
    )
    suggestions = [
        ("THESIS", "Does MNT actually capture value from Mantle DeFi growth, or do yield-bearing assets capture more?"),
        ("PULSE", "What's happening across the Mantle ecosystem right now?"),
        ("YIELD", "Compare mETH, cmETH, MI4 and USDY as Mantle yield-bearing assets."),
        ("ECOSYSTEM", "Map the main Mantle DeFi sectors and where value accrues."),
        ("QUALITY", "What are the main data-quality risks in current Mantle DeFi metrics?"),
        ("NEWS", "Search the latest Mantle ecosystem updates and summarize them with source URLs."),
    ]
    cols = st.columns(2)
    selected_prompt = None
    for index, (icon, text) in enumerate(suggestions):
        if cols[index % 2].button(f"{icon}  ·  {text}", key=f"suggestion-{index}"):
            selected_prompt = text
    if mnt_market:
        render_mnt_market_panel(mnt_market)
    st.markdown(
        """
        <div class="section-label">Research pipeline</div>
        <div class="pipeline">
          <div class="pipeline-card">
            <div class="pipeline-index">COLLECT</div>
            <div class="pipeline-title">Live DeFi Metrics</div>
            <div class="pipeline-copy">Reads Mantle MCP, ecosystem context and verified APIs, with optional SearXNG fallback for missing web context.</div>
            <span class="pipeline-live">Sources connected</span>
          </div>
          <div class="pipeline-card">
            <div class="pipeline-index">ANALYZE</div>
            <div class="pipeline-title">Thesis Engine</div>
            <div class="pipeline-copy">Separates value capture, incentive effects, yield accrual and market context without inventing missing history.</div>
            <span class="pipeline-live">Quality guarded</span>
          </div>
          <div class="pipeline-card">
            <div class="pipeline-index">EXPLAIN</div>
            <div class="pipeline-title">Research Insight</div>
            <div class="pipeline-copy">Turns evidence into concise English findings with clear caveats.</div>
            <span class="pipeline-live">Ready to research</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    selected_prompt = None
    if mnt_market:
        render_mnt_market_panel(mnt_market)

for message in st.session_state.messages:
    with st.chat_message(message["role"], avatar="🫧" if message["role"] == "assistant" else "👤"):
        st.markdown(escape_markdown_math(message["content"]))

typed_prompt = st.chat_input("Ask Manti about Mantle DeFi…")
prompt = typed_prompt or selected_prompt

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="👤"):
        st.markdown(escape_markdown_math(prompt))
    with st.chat_message("assistant", avatar="🫧"):
        with st.spinner("Manti is reading Mantle onchain data…"):
            try:
                answer = asyncio.run(ask_agent(prompt))
            except Exception as exc:
                answer = (
                    "I couldn’t finish this research request. "
                    f"Technical detail: `{type(exc).__name__}: {exc}`\n\n"
                    "Check that Ollama is online and `qwen3:4b` is installed, then try again."
                )
            st.markdown(escape_markdown_math(answer))
    tvl_change, apy = _extract_manti_metrics(answer)
    if tvl_change is not None:
        st.session_state.manti_tvl_change = tvl_change
    if apy is not None:
        st.session_state.manti_apy = apy
    st.session_state.messages.append({"role": "assistant", "content": answer})
    st.rerun()
