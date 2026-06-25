"""Mood-aware Manti mascot widget for the Streamlit sidebar."""

from __future__ import annotations

import base64
import html
from pathlib import Path

import streamlit as st


def render_manti_pet(
    tvl_change_pct: float | None,
    apy_pct: float | None,
    mnt_change_pct: float | None = None,
    mnt_price_usd: float | None = None,
) -> None:
    """Render the Manti mascot and its current DeFi mood in ``st.sidebar``.

    Parameters
    ----------
    tvl_change_pct:
        Percentage TVL change from the previous observation. Positive values
        indicate growth, negative values indicate contraction, and ``None``
        means that no observation is available yet.
    apy_pct:
        Current APY as a percentage. ``None`` means that no verified APY is
        available yet.
    mnt_change_pct:
        MNT/USD percentage change over the observed market window.
    mnt_price_usd:
        Current MNT price in USD, shown in the pet summary when available.
    """
    if tvl_change_pct is None and apy_pct is None and mnt_change_pct is None:
        mood = "LOADING"
        mood_text = "Still sleeping..."
        mood_icon = "💤"
    elif (tvl_change_pct is not None and tvl_change_pct <= -5.0) or (
        mnt_change_pct is not None and mnt_change_pct <= -5.0
    ):
        mood = "VERY_SAD"
        mood_text = "Oh no!!!"
        mood_icon = "💦"
    elif (tvl_change_pct is not None and tvl_change_pct < -1.0) or (
        mnt_change_pct is not None and mnt_change_pct < -2.0
    ):
        mood = "SAD"
        mood_text = "A little worried..."
        mood_icon = "🥺"
    elif (mnt_change_pct is not None and mnt_change_pct >= 5.0) or (
        tvl_change_pct is not None
        and apy_pct is not None
        and tvl_change_pct >= 3.0
        and apy_pct >= 5.0
    ):
        mood = "EXCITED"
        mood_text = "MOON!!!"
        mood_icon = "✨"
    elif (tvl_change_pct is not None and tvl_change_pct >= 1.0) or (
        mnt_change_pct is not None and mnt_change_pct >= 2.0
    ):
        mood = "HAPPY"
        mood_text = "Looking good~"
        mood_icon = "💚"
    else:
        mood = "NEUTRAL"
        mood_text = "Feeling steady"
        mood_icon = "🌿"

    summary_parts: list[str] = []
    if mnt_price_usd is not None:
        mnt_summary = f"MNT ${mnt_price_usd:.4f}"
        if mnt_change_pct is not None:
            mnt_summary += f" ({mnt_change_pct:+.1f}%)"
        summary_parts.append(mnt_summary)
    if tvl_change_pct is not None:
        summary_parts.append(f"TVL {tvl_change_pct:+.1f}%")
    if apy_pct is not None:
        summary_parts.append(f"APY {apy_pct:.1f}%")
    metric_summary = " | ".join(summary_parts) or "No data yet. Ask Manti."

    asset_path = Path(__file__).with_name("assets") / "manti-graduate.png"
    image_data = base64.b64encode(asset_path.read_bytes()).decode("ascii")
    animation_class = {
        "LOADING": "manti-sleep",
        "VERY_SAD": "manti-shake",
        "SAD": "manti-sad",
        "EXCITED": "manti-bounce",
        "HAPPY": "manti-happy",
        "NEUTRAL": "",
    }[mood]

    markup = f"""
      <style>
        @keyframes manti-bounce {{
          0%, 100% {{ transform: translateY(0) rotate(-1deg); }}
          50% {{ transform: translateY(-7px) rotate(2deg); }}
        }}
        @keyframes manti-shake {{
          0%, 100% {{ transform: translateX(0); }}
          25% {{ transform: translateX(-2px) rotate(-1deg); }}
          75% {{ transform: translateX(2px) rotate(1deg); }}
        }}
        @keyframes manti-breathe {{
          0%, 100% {{ transform: scale(1); }}
          50% {{ transform: scale(.975); }}
        }}
        .manti-bounce {{ animation: manti-bounce .85s ease-in-out infinite; }}
        .manti-shake {{ animation: manti-shake .28s linear infinite; }}
        .manti-sleep {{ animation: manti-breathe 2.5s ease-in-out infinite; opacity: .82; }}
        .manti-sad {{ transform: translateY(3px); filter: saturate(.78); }}
        .manti-happy {{ filter: saturate(1.12) drop-shadow(0 8px 14px rgba(101,214,177,.18)); }}
        @media (prefers-reduced-motion: reduce) {{
          .manti-bounce, .manti-shake, .manti-sleep {{ animation: none !important; }}
        }}
      </style>
      <div style="
        position: relative;
        overflow: hidden;
        background: radial-gradient(circle at 50% 20%, #124335 0%, #0b2a22 74%);
        border: 1px solid rgba(183,230,212,.15);
        border-radius: 16px;
        padding: 10px 10px 12px;
        text-align: center;
        font-family: Aptos, "Segoe UI Variable", "Segoe UI", sans-serif;
        margin: 10px 0;
        box-shadow: inset 0 1px 0 rgba(255,255,255,.035);
      ">
        <div style="position:absolute; top:10px; right:12px; font-size:18px;">{mood_icon}</div>
        <img class="{animation_class}" src="data:image/png;base64,{image_data}"
             alt="Manti graduation mascot" style="width:118px; height:118px; object-fit:contain; display:block; margin:0 auto;" />
        <div style="font-size:11px; font-weight:600; color:#d8fff2; margin-top:4px;">
          Manti says: &quot;{html.escape(mood_text)}&quot;
        </div>
        <div style="font-size:10px; color:#91aaa1; margin-top:3px;">
          {html.escape(metric_summary)}
        </div>
      </div>
    """
    compact_markup = " ".join(line.strip() for line in markup.splitlines() if line.strip())
    st.sidebar.markdown(compact_markup, unsafe_allow_html=True)
