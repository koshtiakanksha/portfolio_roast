"""
app.py — Portfolio Roast
Run with: streamlit run app.py
"""

from __future__ import annotations
import os
import pathlib
import pandas as pd
import streamlit as st

from risk_engine import calculate_risk
from llm import generate_roast

# ── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Portfolio Roast",
    page_icon="🔥",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ── Load custom CSS ────────────────────────────────────────────────────────
css_path = pathlib.Path(__file__).parent / "style.css"
if css_path.exists():
    st.markdown(f"<style>{css_path.read_text()}</style>", unsafe_allow_html=True)

# ── Session state defaults ─────────────────────────────────────────────────
if "roast_result" not in st.session_state:
    st.session_state.roast_result = None
if "risk_result" not in st.session_state:
    st.session_state.risk_result = None
if "show_results" not in st.session_state:
    st.session_state.show_results = False


# ── Helper: render score color ─────────────────────────────────────────────
def score_color(score: int) -> str:
    if score <= 30:
        return "#22c55e"
    elif score <= 60:
        return "#f59e0b"
    elif score <= 80:
        return "#f97316"
    else:
        return "#ff4d00"


def band_css_class(band: str) -> str:
    return {
        "Conservative": "band-conservative",
        "Balanced": "band-balanced",
        "Aggressive": "band-aggressive",
        "Chaos Mode": "band-chaos",
    }.get(band, "band-balanced")


# ── HEADER ─────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>Portfolio<span>Roast</span> 🔥</h1>
    <p class="subtitle">Enter your holdings. Brace yourself.</p>
</div>
""", unsafe_allow_html=True)

# ── INPUT SCREEN ───────────────────────────────────────────────────────────
if not st.session_state.show_results:

    st.markdown("""
    <div style="height:1.5rem"></div>
    <p style="font-family:'DM Sans',sans-serif;color:#777;font-size:0.9rem;margin-bottom:1rem;">
        Enter your holdings below. Allocation % must total <strong style="color:#f0ede8">100%</strong>.
    </p>
    """, unsafe_allow_html=True)

    # Default portfolio rows
    default_data = pd.DataFrame({
        "Ticker / Name": ["NVDA", "TSLA", "BTC", "Cash", "", "", "", ""],
        "Allocation %": [40.0, 30.0, 20.0, 10.0, 0.0, 0.0, 0.0, 0.0],
    })

    edited_df = st.data_editor(
        default_data,
        use_container_width=True,
        num_rows="dynamic",
        hide_index=True,
        column_config={
            "Ticker / Name": st.column_config.TextColumn(
                "Ticker / Name",
                help="Stock ticker, ETF, crypto symbol, or label (e.g. 'Cash')",
                max_chars=20,
            ),
            "Allocation %": st.column_config.NumberColumn(
                "Allocation %",
                help="Percentage of your portfolio",
                min_value=0.0,
                max_value=100.0,
                step=0.5,
                format="%.1f",
            ),
        },
    )

    # ── Live allocation meter ──────────────────────────────────────────────
    clean_rows = edited_df[
        edited_df["Ticker / Name"].astype(str).str.strip().ne("") &
        edited_df["Allocation %"].gt(0)
    ]
    total_alloc = clean_rows["Allocation %"].sum()

    if total_alloc == 0:
        badge_class = "alloc-badge-warn"
        badge_icon = "⚪"
        badge_text = "0% allocated"
    elif abs(total_alloc - 100) < 0.1:
        badge_class = "alloc-badge-ok"
        badge_icon = "✅"
        badge_text = "100% — ready to roast"
    elif total_alloc > 100:
        badge_class = "alloc-badge-over"
        badge_icon = "🚨"
        badge_text = f"{total_alloc:.1f}% — over 100%"
    else:
        badge_class = "alloc-badge-warn"
        badge_icon = "⚠️"
        badge_text = f"{total_alloc:.1f}% — needs {100 - total_alloc:.1f}% more"

    fill_pct = min(total_alloc, 100)
    meter_class = "alloc-ok" if abs(total_alloc - 100) < 0.1 else ("alloc-over" if total_alloc > 100 else "alloc-warn")

    st.markdown(f"""
    <div style="margin-top:0.75rem;display:flex;align-items:center;gap:0.75rem;">
        <div class="alloc-meter" style="flex:1;">
            <div class="alloc-meter-fill {meter_class}" style="width:{fill_pct}%"></div>
        </div>
        <span class="alloc-badge {badge_class}">{badge_icon} {badge_text}</span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height:1.5rem'></div>", unsafe_allow_html=True)

    # ── Roast button ───────────────────────────────────────────────────────
    col_btn = st.columns([1, 2, 1])
    with col_btn[1]:
        roast_clicked = st.button("🔥 Roast My Portfolio", use_container_width=True)

    if roast_clicked:
        # Validate
        if abs(total_alloc - 100) > 1.0:
            st.markdown(f"""
            <div class="error-msg">
                🚨 Your allocations add up to <strong>{total_alloc:.1f}%</strong>.
                Please adjust them to total 100% before roasting.
            </div>
            """, unsafe_allow_html=True)
        elif len(clean_rows) < 1:
            st.markdown("""
            <div class="error-msg">
                Please enter at least one holding with a non-zero allocation.
            </div>
            """, unsafe_allow_html=True)
        else:
            holdings = [
                {"ticker": row["Ticker / Name"].strip(), "allocation": row["Allocation %"]}
                for _, row in clean_rows.iterrows()
            ]

            with st.spinner("Calculating your risk... crunching numbers... judging your life choices..."):
                risk = calculate_risk(holdings)

            with st.spinner("Asking the AI to roast you... 🔥"):
                try:
                    roast = generate_roast(risk)
                    st.session_state.risk_result = risk
                    st.session_state.roast_result = roast
                    st.session_state.show_results = True
                    st.rerun()
                except Exception as e:
                    st.markdown(f"""
                    <div class="error-msg">
                        ❌ Couldn't generate the roast: <code>{e}</code><br>
                        Make sure your <code>ANTHROPIC_API_KEY</code> is set.
                    </div>
                    """, unsafe_allow_html=True)

# ── RESULTS SCREEN ─────────────────────────────────────────────────────────
else:
    risk = st.session_state.risk_result
    roast = st.session_state.roast_result
    score = risk["score"]
    band = risk["band"]
    color = score_color(score)
    band_class = band_css_class(band)

    # ── Score Card ─────────────────────────────────────────────────────────
    st.markdown(f"""
    <div class="score-card">
        <p style="font-family:'DM Sans',sans-serif;font-size:0.75rem;font-weight:600;
                  letter-spacing:0.1em;text-transform:uppercase;color:#555;margin-bottom:0.5rem;">
            Risk Score
        </p>
        <p class="score-number" style="color:{color}">
            {score}<span class="score-denom">/100</span>
        </p>
        <div class="score-bar-track">
            <div class="score-bar-fill" style="width:{score}%"></div>
        </div>
        <span class="score-band {band_class}">{band}</span>
    </div>
    """, unsafe_allow_html=True)

    # ── Holdings Summary ───────────────────────────────────────────────────
    holdings_display = "  ·  ".join(
        f"{h['ticker']} {h['allocation']:.0f}%"
        for h in risk["holdings"]
    )
    st.markdown(f"""
    <p style="text-align:center;color:#444;font-size:0.85rem;
              font-family:'DM Sans',sans-serif;margin-bottom:2rem;">
        {holdings_display}
    </p>
    """, unsafe_allow_html=True)

    # ── Roast Summary ──────────────────────────────────────────────────────
    st.markdown(f"""
    <div class="result-card">
        <div class="result-card-header">
            <span class="result-card-icon">🎤</span>
            <span class="result-card-title">The Roast</span>
        </div>
        <p class="roast-text">"{roast['roast_summary']}"</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Red Flags ──────────────────────────────────────────────────────────
    red_flags_html = "\n".join(
        f'<li data-bullet="🚩">{flag}</li>' for flag in roast["red_flags"]
    )
    st.markdown(f"""
    <div class="result-card">
        <div class="result-card-header">
            <span class="result-card-icon">🚩</span>
            <span class="result-card-title">Red Flags</span>
        </div>
        <ul class="result-list">{red_flags_html}</ul>
    </div>
    """, unsafe_allow_html=True)

    # ── Hidden Bets ────────────────────────────────────────────────────────
    hidden_bets_html = "\n".join(
        f'<li data-bullet="🎲">{bet}</li>' for bet in roast["hidden_bets"]
    )
    st.markdown(f"""
    <div class="result-card">
        <div class="result-card-header">
            <span class="result-card-icon">🎲</span>
            <span class="result-card-title">Hidden Bets</span>
        </div>
        <ul class="result-list">{hidden_bets_html}</ul>
    </div>
    """, unsafe_allow_html=True)

    # ── Safer Direction ────────────────────────────────────────────────────
    safer_html = "\n".join(
        f'<li data-bullet="🧭">{tip}</li>' for tip in roast["safer_direction"]
    )
    st.markdown(f"""
    <div class="result-card">
        <div class="result-card-header">
            <span class="result-card-icon">🧭</span>
            <span class="result-card-title">Safer Direction</span>
        </div>
        <ul class="result-list">{safer_html}</ul>
    </div>
    """, unsafe_allow_html=True)

    # ── Risk breakdown ─────────────────────────────────────────────────────
    with st.expander("📊 Score Breakdown"):
        breakdown = risk.get("breakdown", {})
        labels = {
            "base": "Base score",
            "concentration": "Largest position concentration",
            "diversification": "Low diversification (few holdings)",
            "crypto": "Crypto exposure",
            "cash": "High cash exposure",
            "sector": "Single-sector dominance",
        }
        for key, label in labels.items():
            pts = breakdown.get(key, 0)
            if pts > 0:
                bar_w = int(pts / 25 * 100)
                st.markdown(f"""
                <div style="display:flex;align-items:center;gap:0.75rem;margin-bottom:0.5rem;">
                    <span style="font-family:'DM Sans',sans-serif;font-size:0.85rem;
                                 color:#888;min-width:220px;">{label}</span>
                    <div style="flex:1;height:6px;background:#222;border-radius:3px;overflow:hidden;">
                        <div style="width:{bar_w}%;height:100%;background:#ff4d00;border-radius:3px;"></div>
                    </div>
                    <span style="font-family:'Syne',sans-serif;font-weight:700;
                                 color:#ff4d00;font-size:0.85rem;min-width:30px;text-align:right;">
                        +{pts}
                    </span>
                </div>
                """, unsafe_allow_html=True)

    st.markdown("<div style='height:1.5rem'></div>", unsafe_allow_html=True)

    # ── Roast Again button ─────────────────────────────────────────────────
    col_btn2 = st.columns([1, 2, 1])
    with col_btn2[1]:
        if st.button("🔄 Roast Again", use_container_width=True):
            st.session_state.show_results = False
            st.session_state.roast_result = None
            st.session_state.risk_result = None
            st.rerun()

    # ── Disclaimer ─────────────────────────────────────────────────────────
    st.markdown("""
    <p class="disclaimer">
        🔥 For entertainment only. Not financial advice.<br>
        Consult a licensed financial advisor before making investment decisions.
    </p>
    """, unsafe_allow_html=True)
