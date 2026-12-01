
# ============================================================
# AGRITRACEX
# Seed Traceability, Data Governance & Blockchain Readiness
# Main Dashboard Application
# ============================================================

import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

from agritracex_utils import (
    get_data,
    find_col,
    numbers,
    unique_count,
    global_filters,
    show_kpis,
    show_chart,
    overall_completeness,
    blockchain_readiness
)


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="AgriTraceX | Seed Traceability Platform",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# 2. PROJECT PATHS AND COLOUR PALETTE
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "Assets"

BACKGROUND = "#080B0A"
PANEL = "#151A18"
PANEL_LIGHT = "#1C2420"
LIME = "#B7F34A"
CYAN = "#35D6E8"
WHITE = "#F4F7F5"
MUTED = "#AAB5AE"

CHART_COLOURS = [
    "#B7F34A",
    "#35D6E8",
    "#FFB84D",
    "#A78BFA",
    "#FF6B81",
    "#4ADE80",
    "#F472B6"
]

px.defaults.template = "plotly_dark"
px.defaults.color_discrete_sequence = CHART_COLOURS


# ============================================================
# 3. CUSTOM DARK DASHBOARD DESIGN
# IMPORTANT: CSS MUST REMAIN INSIDE THIS PYTHON STRING
# ============================================================

st.markdown("""
<style>

/* GLOBAL BACKGROUND */

.stApp {
    background-color: #080B0A;
    color: #F4F7F5;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', 'Segoe UI', sans-serif;
}

[data-testid="stHeader"] {
    background: rgba(8, 11, 10, 0.95);
}

[data-testid="stAppViewContainer"] {
    background-color: #080B0A;
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

p, li, label {
    color: #E5EAE7;
}

/* SIDEBAR */

[data-testid="stSidebar"] {
    background-color: #101512;
    border-right: 1px solid #29352E;
}

[data-testid="stSidebar"] * {
    color: #F4F7F5;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2 {
    color: #B7F34A !important;
    font-size: 32px !important;
    font-weight: 900 !important;
}

/* HERO SECTION */

.hero {
    background:
        radial-gradient(
            circle at 90% 10%,
            rgba(53, 214, 232, 0.18),
            transparent 35%
        ),
        linear-gradient(
            120deg,
            #111B15,
            #163C2A,
            #10251B
        );

    border: 1px solid #345B40;
    padding: 42px 40px;
    border-radius: 20px;
    color: white;
    margin-bottom: 30px;
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.25);
}

/* MAIN TITLE */

.hero h1 {
    color: #B7F34A !important;
    font-size: 64px !important;
    font-weight: 900 !important;
    margin: 8px 0 10px 0;
    letter-spacing: 1px;
    line-height: 1.15;
}

/* HERO SUBTITLE */

.hero h3 {
    color: #35D6E8 !important;
    font-size: 27px !important;
    font-weight: 700 !important;
    margin-top: 0;
}

.hero p {
    color: #E5EAE7 !important;
    font-size: 15px;
    line-height: 1.8;
    max-width: 950px;
}

.eyebrow {
    color: #B7F34A !important;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 2px;
    text-transform: uppercase;
}

/* SECTION HEADINGS */

.section-title {
    color: #35D6E8 !important;
    font-size: 30px !important;
    font-weight: 800 !important;
    margin-top: 25px;
    margin-bottom: 8px;
}

.section-description {
    color: #C2CCC5 !important;
    font-size: 14px;
    line-height: 1.7;
    margin-bottom: 20px;
}

/* KPI CARDS */

[data-testid="stMetric"] {
    background: #151A18;
    border: 1px solid #344238;
    border-left: 4px solid #B7F34A;
    padding: 17px 18px;
    border-radius: 13px;
    min-height: 115px;
}

[data-testid="stMetricLabel"] {
    color: #AAB5AE !important;
    font-size: 13px !important;
}

[data-testid="stMetricValue"] {
    color: #B7F34A !important;
    font-size: 27px !important;
    font-weight: 800 !important;
}

[data-testid="stMetricDelta"] {
    color: #35D6E8 !important;
}

/* CARDS */

[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #151A18;
    border: 1px solid #344238;
    border-radius: 15px;
    padding: 10px;
}

.info-card {
    background: #151A18;
    border: 1px solid #344238;
    border-radius: 14px;
    padding: 20px;
    min-height: 145px;
}

.info-card h4 {
    color: #B7F34A !important;
    font-size: 17px;
    font-weight: 800;
}

.info-card p {
    color: #D5DED8 !important;
    font-size: 13px;
    line-height: 1.7;
}

/* GENERAL HEADINGS */

h1, h2, h3, h4 {
    color: #F4F7F5;
}

h3 {
    color: #35D6E8;
}

h4 {
    color: #B7F34A;
}

/* DIVIDERS */

hr {
    border-color: #344238 !important;
}

/* BUTTONS AND PAGE LINKS */

.stButton > button,
[data-testid="stPageLink"] a {
    background-color: #1C2921;
    color: #B7F34A !important;
    border: 1px solid #527A3B;
    border-radius: 9px;
    font-weight: 700;
}

.stButton > button:hover,
[data-testid="stPageLink"] a:hover {
    background-color: #29432F;
    border-color: #B7F34A;
}

/* INPUTS */

[data-baseweb="select"] > div,
[data-baseweb="input"] > div,
[data-baseweb="textarea"] > div {
    background-color: #151A18;
    border-color: #435347;
    color: #F4F7F5;
}

input, textarea {
    color: #F4F7F5 !important;
}

/* DATAFRAMES */

[data-testid="stDataFrame"] {
    border: 1px solid #344238;
    border-radius: 10px;
    overflow: hidden;
}

/* EXPANDERS */

[data-testid="stExpander"] {
    background-color: #151A18;
    border: 1px solid #344238;
    border-radius: 10px;
}

[data-testid="stExpander"] summary {
    color: #35D6E8;
    font-weight: 700;
}

/* ALERTS */

[data-testid="stAlert"] {
    background-color: #17221B;
    border: 1px solid #3D6245;
    color: #E5EAE7;
    border-radius: 10px;
}

/* PROGRESS BAR */

.stProgress > div > div > div > div {
    background-color: #B7F34A;
}

/* FOOTER */

.footer {
    text-align: center;
    color: #AAB5AE;
    font-size: 12px;
    line-height: 1.8;
    padding-top: 30px;
}

.footer strong {
    color: #B7F34A;
    font-size: 16px;
}

/* MOBILE RESPONSIVENESS */

@media (max-width: 768px) {

    .hero {
        padding: 25px 20px;
    }

    .hero h1 {
        font-size: 42px !important;
    }

    .hero h3 {
        font-size: 22px !important;
    }

    .section-title {
        font-size: 25px !important;
    }

}

</style>
""", unsafe_allow_html=True)


# ============================================================
# 4. SHARED CHART STYLING
# ============================================================

def style_chart(fig, height=400):

    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="#080B0A",
        plot_bgcolor="#151A18",
        font=dict(
            family="DM Sans, sans-serif",
            color="#F4F7F5",
            size=12
        ),
        title=dict(
            font=dict(
                size=17,
                color="#35D6E8"
            ),
            x=0.02
        ),
        legend=dict(
            font=dict(color="#E5EAE7"),
            bgcolor="rgba(0,0,0,0)"
        ),
        margin=dict(
            l=20,
            r=20,
            t=65,
            b=30
        )
    )

    fig.update_xaxes(
        gridcolor="#29352E",
        zerolinecolor="#435347",
        tickfont=dict(color="#D5DED8")
    )

    fig.update_yaxes(
        gridcolor="#29352E",
        zerolinecolor="#435347",
        tickfont=dict(color="#D5DED8")
    )

    return fig


def section_heading(title, description):

    st.markdown(
        f'<div class="section-title">{title}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="section-description">{description}</div>',
        unsafe_allow_html=True
    )
