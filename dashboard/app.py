from pathlib import Path
import json
import duckdb
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Zippto Night Owl | Executive Analytics & Experiment Platform",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom Executive UI / UX Styling
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

.block-container {
    padding-top: 1.15rem;
    padding-bottom: 2.5rem;
    max-width: 1420px;
}

.hero-banner {
    background: linear-gradient(120deg, #0b1f3a 0%, #163a6b 55%, #1e4d8c 100%);
    border-radius: 14px;
    padding: 1.25rem 1.65rem;
    color: #ffffff;
    margin-bottom: 0.75rem;
    box-shadow: 0 8px 24px rgba(11, 31, 58, 0.14);
}
.hero-title {
    font-size: 1.58rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    margin: 0 0 0.25rem 0;
    color: #ffffff;
}
.hero-subtitle {
    font-size: 0.9rem;
    color: #cbd5e1;
    margin: 0;
}

.verdict-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 0.9rem 1.05rem;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    height: 100%;
}
.verdict-red { border-left: 4px solid #dc2626; }
.verdict-amber { border-left: 4px solid #d97706; }
.verdict-green { border-left: 4px solid #059669; }
.verdict-navy { border-left: 4px solid #1e3a5f; }
.verdict-label {
    font-size: 0.71rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-weight: 700;
    color: #64748b;
    margin-bottom: 0.2rem;
}
.verdict-value {
    font-size: 1.03rem;
    font-weight: 700;
    color: #0f172a;
    margin-bottom: 0.25rem;
}
.verdict-desc {
    font-size: 0.81rem;
    color: #475569;
    line-height: 1.42;
}

div[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 0.82rem 0.95rem;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
}
div[data-testid="stMetricLabel"] {
    font-size: 0.77rem !important;
    font-weight: 600 !important;
    color: #64748b !important;
}
div[data-testid="stMetricValue"] {
    font-size: 1.42rem !important;
    font-weight: 800 !important;
    color: #0f172a !important;
}

/* Style top navigation pill buttons cleanly */
div.stButton > button {
    border-radius: 999px;
    font-weight: 600;
    font-size: 0.81rem;
    padding: 0.35rem 0.65rem;
    transition: all 0.15s ease;
}

.section-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
}
.memo-box {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-top: 5px solid #1e3a5f;
    border-radius: 12px;
    padding: 1.25rem 1.45rem;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
    margin-bottom: 1rem;
}
.memo-decision {
    background: #eff6ff;
    border-left: 4px solid #1d4ed8;
    padding: 0.75rem 1rem;
    border-radius: 6px;
    font-weight: 600;
    color: #0f172a;
    margin: 0.65rem 0 0.9rem 0;
}
</style>
""",
    unsafe_allow_html=True,
)

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
REPORTS_DIR = ROOT / "reports"
SQL_DIR = ROOT / "sql"

PALETTE = {
    "navy": "#1e3a5f",
    "cobalt": "#2563eb",
    "emerald": "#059669",
    "crimson": "#dc2626",
    "amber": "#d97706",
    "slate": "#94a3b8",
}


def map_hour_band(h: int) -> str:
    if h == 0:
        return "00:00-01:00 (Night)"
    if h == 1:
        return "01:00-02:00 (Night)"
    if h == 2:
        return "02:00-03:00 (Night)"
    if h == 3:
        return "03:00-04:00 (Night)"
    if 6 <= h < 12:
        return "06:00-12:00 (Morning)"
    if 12 <= h < 17:
        return "12:00-17:00 (Afternoon)"
    if 17 <= h < 22:
        return "17:00-22:00 (Evening Peak)"
    return "22:00-24:00 (Late Day)"


HOUR_BAND_ORDER = [
    "00:00-01:00 (Night)",
    "01:00-02:00 (Night)",
    "02:00-03:00 (Night)",
    "03:00-04:00 (Night)",
    "06:00-12:00 (Morning)",
    "12:00-17:00 (Afternoon)",
    "17:00-22:00 (Evening Peak)",
    "22:00-24:00 (Late Day)",
]

Q_SQL = {
    1: "SELECT COUNT(*) AS delivered_orders FROM v_orders_clean;",
    2: "SELECT city, ROUND(SUM(net_gmv), 2) AS net_gmv, RANK() OVER (ORDER BY SUM(net_gmv) DESC) FROM v_orders_clean WHERE since_launch GROUP BY city;",
    3: "SELECT ROUND(100.0 * AVG(CASE WHEN is_night THEN 1 ELSE 0 END), 2) AS night_share_pct FROM v_orders_clean WHERE since_launch;",
    4: "SELECT day_night, ROUND(AVG(gmv), 2) AS aov_gmv FROM v_orders_clean WHERE since_launch GROUP BY day_night;",
    5: "SELECT day_night, ROUND(100.0 * AVG(is_on_time::INT), 2) AS on_time_pct FROM v_orders_clean WHERE since_launch GROUP BY day_night;",
    6: "SELECT day_night, ROUND((SUM(net_revenue - rider_cost_per_order - 7.0) - CASE WHEN day_night='Night' THEN 16*56*2300.0 ELSE 0 END)/COUNT(*), 2) AS cm_per_order FROM v_orders_clean WHERE since_launch GROUP BY day_night;",
    7: "SELECT city, ROUND((SUM(net_revenue - rider_cost_per_order - 7.0) - 4*56*2300.0)/COUNT(*), 2) AS cm_per_order FROM v_orders_clean WHERE since_launch AND is_night GROUP BY city ORDER BY cm_per_order ASC LIMIT 1;",
    8: "WITH c AS (SELECT customer_id, COUNT(*) n FROM v_orders_clean WHERE since_launch AND is_night GROUP BY 1) SELECT ROUND(100.0 * AVG((n >= 2)::INT), 2) AS repeat_pct FROM c;",
    9: "SELECT day_night, ROUND(100.0 * SUM(refund_amount)/SUM(gmv), 2) AS refund_rate_pct FROM v_orders_clean WHERE since_launch GROUP BY day_night;",
    10: "SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_rows_removed FROM read_csv_auto('../data/raw/orders.csv', types={'created_at':'VARCHAR'});",
    11: "SELECT SUM(CASE WHEN source_system='legacy_pos' OR created_at LIKE '%Z' THEN 1 ELSE 0 END) AS raw_utc_rows FROM read_csv_auto('../data/raw/orders.csv', types={'created_at':'VARCHAR'});",
    12: "SELECT e.experiment_group, ROUND(AVG(COALESCE(u.n,0)), 4) AS orders_per_user FROM read_csv_auto('../data/raw/experiment_assignment.csv') e LEFT JOIN (SELECT customer_id, COUNT(*) n FROM v_orders_clean WHERE since_launch AND is_night GROUP BY 1) u USING(customer_id) GROUP BY 1;",
}


def style_plotly(fig, height=380):
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=20, r=20, t=42, b=24),
        font=dict(family="Inter, sans-serif", size=12, color="#1e293b"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hoverlabel=dict(bgcolor="#0f172a", font_color="#ffffff"),
    )
    return fig


@st.cache_data
def load_data():
    df = pd.read_parquet(PROC_DIR / "orders_delivered_clean.parquet")
    stores = pd.read_csv(RAW_DIR / "stores.csv")
    exp = pd.read_csv(RAW_DIR / "experiment_assignment.csv")
    cost_sheet = json.loads((RAW_DIR / "cost_sheet.json").read_text(encoding="utf-8"))
    dq = pd.read_csv(PROC_DIR / "data_quality_audit.csv")
    q12 = pd.read_csv(PROC_DIR / "answers_12_questions.csv")
    hb_official = pd.read_csv(PROC_DIR / "unit_economics_by_hour_band.csv")
    city_official = pd.read_csv(PROC_DIR / "unit_economics_night_by_city.csv")
    exp_sum = pd.read_csv(PROC_DIR / "experiment_readout_summary.csv")
    exp_wk = pd.read_csv(PROC_DIR / "experiment_weekly_novelty.csv")
    fc = pd.read_csv(PROC_DIR / "night_demand_forecast_4w.csv")

    gm = float(cost_sheet["gross_margin_on_goods"])
    pkg = float(cost_sheet["packaging_cost_per_order"])
    nsc = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    sn_counts = (
        df[df["since_launch"] & df["is_night"]]
        .groupby(["store_id", "date_ist"])
        .size()
        .rename("sn_orders")
        .reset_index()
    )
    df = df.merge(sn_counts, on=["store_id", "date_ist"], how="left")
    df["hour_band"] = df["hour_ist"].map(map_hour_band)
    df["goods_margin"] = gm * (df["gmv"] - df["discount"])
    df["net_revenue"] = df["goods_margin"] + df["delivery_fee"]
    df["packaging_cost"] = pkg
    df["night_store_cost_alloc"] = np.where(
        df["since_launch"] & df["is_night"], nsc / df["sn_orders"], 0.0
    )
    df["contribution_margin"] = (
        df["net_revenue"]
        - df["rider_cost_per_order"]
        - df["packaging_cost"]
        - df["night_store_cost_alloc"]
    )
    return df, stores, exp, cost_sheet, dq, q12, hb_official, city_official, exp_sum, exp_wk, fc


df, stores, exp, cost_sheet, dq, q12, hb_official, city_official, exp_sum, exp_wk, fc = load_data()

all_weeks = sorted(df["week_num"].unique().tolist())
all_cities = sorted(df["city"].unique().tolist())
available_bands = [b for b in HOUR_BAND_ORDER if b in df["hour_band"].unique()]
all_exp = sorted(df["experiment_group"].unique().tolist())

# ---------------------------------------------------------------------------
# Sidebar Controls & Downloadables (M5)
# ---------------------------------------------------------------------------
st.sidebar.markdown("## 🦉 Zippto Night Owl")
st.sidebar.caption("Interactive Slice Filters — update KPIs, charts, and drill-downs.")

PRESET_OPTIONS = [
    "Post-Launch All Orders (Weeks 9–16)",
    "Night Owl Only (00:00–04:00 IST)",
    "Night Control Arm (Paid ₹25 Fee)",
    "Night Free Delivery Arm (₹0 Fee)",
    "All 16 Weeks (Aug–Nov 2026)",
]


def _bands_for_dn(dn_list):
    return [
        b for b in available_bands
        if ("Night" in b and "Night" in dn_list) or ("Night" not in b and "Day" in dn_list)
    ]


def apply_slice_preset():
    p = st.session_state["slice_preset"]
    if p == "Post-Launch All Orders (Weeks 9–16)":
        wks, dn, ex = [w for w in all_weeks if w >= 9], ["Night", "Day"], all_exp
    elif p == "Night Owl Only (00:00–04:00 IST)":
        wks, dn, ex = [w for w in all_weeks if w >= 9], ["Night"], all_exp
    elif p == "Night Control Arm (Paid ₹25 Fee)":
        wks, dn, ex = [w for w in all_weeks if w >= 9], ["Night"], ["control"]
    elif p == "Night Free Delivery Arm (₹0 Fee)":
        wks, dn, ex = [w for w in all_weeks if w >= 9], ["Night"], ["free_delivery"]
    else:
        wks, dn, ex = all_weeks, ["Night", "Day"], all_exp
    st.session_state["f_weeks"] = wks
    st.session_state["f_cities"] = all_cities
    st.session_state["f_dn"] = dn
    st.session_state["f_bands"] = _bands_for_dn(dn)
    st.session_state["f_exp"] = ex


if "f_weeks" not in st.session_state:
    st.session_state["slice_preset"] = PRESET_OPTIONS[0]
    apply_slice_preset()

st.sidebar.selectbox(
    "Quick Slice Preset",
    PRESET_OPTIONS,
    key="slice_preset",
    on_change=apply_slice_preset,
)

selected_weeks = st.sidebar.multiselect("Weeks (1–16)", all_weeks, key="f_weeks")
selected_cities = st.sidebar.multiselect("Cities", all_cities, key="f_cities")
day_night_filter = st.sidebar.multiselect("Window (Night vs Day)", ["Night", "Day"], key="f_dn")
selected_bands = st.sidebar.multiselect("Hour Bands", available_bands, key="f_bands")
selected_exp = st.sidebar.multiselect("Experiment Group", all_exp, key="f_exp")

st.sidebar.divider()
st.sidebar.subheader("📄 Export Deliverables (M6 & M3)")
cfo_pdf = REPORTS_DIR / "cfo_memo.pdf"
rpt_pdf = REPORTS_DIR / "business_analysis.pdf"
if cfo_pdf.exists():
    st.sidebar.download_button(
        "⬇ 1-Page CFO Memo (PDF)",
        data=cfo_pdf.read_bytes(),
        file_name="Zippto_Night_Owl_CFO_Memo.pdf",
        mime="application/pdf",
        width="stretch",
    )
if rpt_pdf.exists():
    st.sidebar.download_button(
        "⬇ Full Analysis Report (PDF)",
        data=rpt_pdf.read_bytes(),
        file_name="Zippto_Night_Owl_Business_Analysis.pdf",
        mime="application/pdf",
        width="stretch",
    )
st.sidebar.download_button(
    "⬇ 12-Question Key (CSV)",
    data=q12.to_csv(index=False).encode("utf-8"),
    file_name="zippto_12_questions_answers.csv",
    mime="text/csv",
    width="stretch",
)
st.sidebar.caption("Pipeline: 340,249 raw rows → 316,981 cleaned delivered orders (03 Aug – 22 Nov 2026).")

mask = (
    df["week_num"].isin(selected_weeks)
    & df["city"].isin(selected_cities)
    & df["day_night"].isin(day_night_filter)
    & df["hour_band"].isin(selected_bands)
    & df["experiment_group"].isin(selected_exp)
)
filtered = df[mask].copy()

# ---------------------------------------------------------------------------
# Hero Header + Interactive Clickable M1–M7 & Bonus Navigation Bar
# ---------------------------------------------------------------------------
st.markdown(
    """
<div class="hero-banner">
  <div class="hero-title">🦉 Zippto Night Owl — Unit Economics & Experiment Intelligence</div>
  <div class="hero-subtitle">Click any requirement button below (M1–M7 or Bonus) to jump straight to that analysis, SQL, chart, or simulator.</div>
</div>
""",
    unsafe_allow_html=True,
)

NAV_ITEMS = [
    ("Overview", "🏠 Overview"),
    ("M1", "✅ M1 Data Quality"),
    ("M2", "✅ M2 Unit Economics"),
    ("M3", "✅ M3 12 Questions"),
    ("M4", "✅ M4 Experiment"),
    ("M5", "✅ M5 Drill-Down & Sim"),
    ("M6", "✅ M6 CFO Memo"),
    ("M7", "✅ M7 AI Judgment"),
    ("Bonus", "🌟 Bonus: Halo · Forecast · Chat"),
]

if "active_section" not in st.session_state:
    st.session_state["active_section"] = "Overview"


def set_section(sec_key: str):
    st.session_state["active_section"] = sec_key


# Row 1 (5 buttons) + Row 2 (4 buttons) for crisp responsive layout
row1_cols = st.columns(5)
for idx, (sec_key, sec_label) in enumerate(NAV_ITEMS[:5]):
    is_active = st.session_state["active_section"] == sec_key
    row1_cols[idx].button(
        sec_label,
        key=f"nav_{sec_key}",
        type="primary" if is_active else "secondary",
        width="stretch",
        on_click=set_section,
        args=(sec_key,),
    )

row2_cols = st.columns(4)
for idx, (sec_key, sec_label) in enumerate(NAV_ITEMS[5:]):
    is_active = st.session_state["active_section"] == sec_key
    row2_cols[idx].button(
        sec_label,
        key=f"nav_{sec_key}",
        type="primary" if is_active else "secondary",
        width="stretch",
        on_click=set_section,
        args=(sec_key,),
    )

st.markdown("<div style='height: 0.45rem'></div>", unsafe_allow_html=True)

if filtered.empty:
    st.warning("No orders match your current sidebar filter selection. Widen your filters to restore metrics.")
    st.stop()

# ---------------------------------------------------------------------------
# Dynamic KPI Strip (Always visible, reflects sidebar filters)
# ---------------------------------------------------------------------------
n_orders = len(filtered)
total_gmv = filtered["gmv"].sum()
total_net_gmv = filtered["net_gmv"].sum()
aov = filtered["gmv"].mean()
cm_per_order = filtered["contribution_margin"].mean()
cust_counts = filtered.groupby("customer_id").size()
repeat_rate = (cust_counts >= 2).mean() * 100
ontime_pct = filtered["on_time"].mean() * 100

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Delivered Orders", f"{n_orders:,}", f"{filtered['city'].nunique()} cities")
c2.metric("Net GMV", f"₹{total_net_gmv/1e6:.2f}M", f"Gross ₹{total_gmv/1e6:.2f}M")
c3.metric("AOV (GMV)", f"₹{aov:,.2f}", f"Refund {filtered['refund_amount'].sum()/total_gmv*100:.2f}%")
c4.metric(
    "CM / Order",
    f"₹{cm_per_order:,.2f}",
    f"Total ₹{filtered['contribution_margin'].sum():,.0f}",
    delta_color="normal" if cm_per_order >= 0 else "inverse",
)
c5.metric("Repeat Rate (≥2)", f"{repeat_rate:.2f}%", f"{int((cust_counts >= 2).sum()):,} / {len(cust_counts):,} users")
c6.metric("On-Time %", f"{ontime_pct:.2f}%", f"Avg {filtered['delivered_minutes'].mean():.1f} min")

st.divider()

# ---------------------------------------------------------------------------
# Reusable Section Renderers (triggered directly by M1–M7 & Bonus buttons!)
# ---------------------------------------------------------------------------
def render_overview():
    v1, v2, v3 = st.columns(3)
    with v1:
        st.markdown(
            """
<div class="verdict-card verdict-red">
  <div class="verdict-label">M2 · Unit Economics Reality</div>
  <div class="verdict-value">Night loses ₹21.52 / order (-₹631.5k)</div>
  <div class="verdict-desc">Vs +₹97.17 daytime CM/order. Fixed store costs (₹2,300/store-night) + ₹58 rider payouts outweigh lower night AOV (₹475 vs ₹575).</div>
</div>
""",
            unsafe_allow_html=True,
        )
    with v2:
        st.markdown(
            """
<div class="verdict-card verdict-amber">
  <div class="verdict-label">M4 · Free-Delivery Experiment</div>
  <div class="verdict-value">Novelty Decay: +36.6% → -0.03%</div>
  <div class="verdict-desc">Waiving the ₹25 fee burnt ₹24.60/order with zero conversion lift (p=0.38), zero daytime halo (p=0.28), and full decay by Week 8 (p=0.99).</div>
</div>
""",
            unsafe_allow_html=True,
        )
    with v3:
        st.markdown(
            """
<div class="verdict-card verdict-green">
  <div class="verdict-label">M6 · CFO Recommended Action</div>
  <div class="verdict-value">End Fee Waiver · Keep Ben & Mum</div>
  <div class="verdict-desc">At ₹25 fee, Bengaluru (+₹10.58) & Mumbai (+₹4.31) are profitable. Consolidate Gurugram & Hyderabad from 4 hubs → 2 (+₹663k swing).</div>
</div>
""",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 0.65rem'></div>", unsafe_allow_html=True)
    col_l, col_r = st.columns([1.25, 1])
    with col_l:
        st.subheader("Weekly Trajectory (Filtered Slice)")
        trend_metric = st.segmented_control(
            "Select Weekly Metric",
            ["Delivered Orders", "Net GMV (₹M)", "Avg CM / Order (₹)"],
            default="Delivered Orders",
        )
        wk_agg = (
            filtered.groupby(["week_num", "day_night"], as_index=False)
            .agg(orders=("order_id", "count"), net_gmv=("net_gmv", "sum"), cm_order=("contribution_margin", "mean"))
        )
        wk_agg["net_gmv_m"] = wk_agg["net_gmv"] / 1e6

        if trend_metric == "Delivered Orders":
            fig_wk = px.bar(
                wk_agg, x="week_num", y="orders", color="day_night", barmode="stack",
                color_discrete_map={"Night": PALETTE["navy"], "Day": PALETTE["slate"]},
                labels={"week_num": "Week (Week 9 = Night Launch)", "orders": "Orders", "day_night": "Window"},
            )
        elif trend_metric == "Net GMV (₹M)":
            fig_wk = px.bar(
                wk_agg, x="week_num", y="net_gmv_m", color="day_night", barmode="stack",
                color_discrete_map={"Night": PALETTE["cobalt"], "Day": PALETTE["slate"]},
                labels={"week_num": "Week", "net_gmv_m": "Net GMV (₹ Millions)", "day_night": "Window"},
            )
        else:
            fig_wk = px.line(
                wk_agg, x="week_num", y="cm_order", color="day_night", markers=True,
                color_discrete_map={"Night": PALETTE["crimson"], "Day": PALETTE["emerald"]},
                labels={"week_num": "Week", "cm_order": "Contribution Margin / Order (₹)", "day_night": "Window"},
            )
            fig_wk.add_hline(y=0, line_dash="dash", line_color="#334155")

        if any(w <= 8 for w in selected_weeks) and any(w >= 9 for w in selected_weeks):
            fig_wk.add_vline(x=8.5, line_dash="dash", line_color=PALETTE["crimson"], annotation_text="Sep 28 Launch")
        st.plotly_chart(style_plotly(fig_wk, height=370), width="stretch")

    with col_r:
        st.subheader("City Performance Leaderboard (Filtered)")
        city_tbl = (
            filtered.groupby("city", as_index=False)
            .agg(
                orders=("order_id", "count"),
                net_gmv=("net_gmv", "sum"),
                aov=("gmv", "mean"),
                ontime_pct=("on_time", lambda s: s.mean() * 100),
                cm_order=("contribution_margin", "mean"),
                total_cm=("contribution_margin", "sum"),
            )
            .sort_values("net_gmv", ascending=False)
        )
        st.dataframe(
            city_tbl,
            column_config={
                "city": st.column_config.TextColumn("City"),
                "orders": st.column_config.NumberColumn("Orders", format="%d"),
                "net_gmv": st.column_config.ProgressColumn(
                    "Net GMV (₹)", format="₹%.0f", min_value=0, max_value=float(city_tbl["net_gmv"].max() * 1.05)
                ),
                "aov": st.column_config.NumberColumn("AOV", format="₹%.2f"),
                "ontime_pct": st.column_config.NumberColumn("On-Time %", format="%.2f%%"),
                "cm_order": st.column_config.NumberColumn("CM / Order", format="₹%.2f"),
                "total_cm": st.column_config.NumberColumn("Total CM", format="₹%.0f"),
            },
            width="stretch",
            hide_index=True,
        )


def render_m1():
    st.subheader("M1: Data Quality Audit & Cleaning Funnel (340,249 Raw → 316,981 Clean Delivered)")
    m1_c1, m1_c2, m1_c3, m1_c4 = st.columns(4)
    m1_c1.metric("Raw Rows", "340,249", "orders.csv")
    m1_c2.metric("Duplicates Removed (Q10)", "3,702", "1,133 exact + 2,569 cross-system")
    m1_c3.metric("UTC Rows Converted (Q11)", "102,224", "15,729 midnight-window flips")
    m1_c4.metric("Clean Delivered (Q1)", "316,981", "10,005 -R refunds linked 1:1")

    dq_c1, dq_c2 = st.columns([1.15, 1])
    with dq_c1:
        st.dataframe(dq, width="stretch", hide_index=True)
    with dq_c2:
        funnel_df = dq[dq["issue"].isin([
            "Raw rows in orders.csv",
            "Duplicate order_id rows",
            "Test / QA orders (is_test=True)",
            "Negative refund rows (-R)",
            "Cancelled orders excluded",
        ])].copy()
        funnel_df["Stage"] = [
            "1. Raw CSV Rows",
            "2. After Deduplication (-3,702)",
            "3. After QA Removal (-900)",
            "4. Linked Refunds (-10,005 -R)",
            "5. Delivered Only (-8,661)",
        ]
        fig_fun = px.funnel(funnel_df, x="rows_after", y="Stage", color_discrete_sequence=[PALETTE["navy"]])
        fig_fun.update_layout(title="Record Cleaning Reconciliation Funnel")
        st.plotly_chart(style_plotly(fig_fun, height=320), width="stretch")

    st.info(
        "**Why UTC→IST & Parent Refund Linkage Matter:** "
        "1) Converting `legacy_pos` UTC rows to IST (`+05:30`) rescues **8,904 Night-IST orders** disguised as Day UTC and removes **6,825 Day-IST orders** disguised as Night UTC (`15,729` orders affected across `00:00–04:00 IST`). "
        "2) Refund rows (`-R`) are stamped `+6h` after their parent order, so linking via `parent_order_id` prevents losing all `1,357` night refunds."
    )
    sql_dq = SQL_DIR / "data_quality.sql"
    if sql_dq.exists():
        with st.expander("View Reproducible DuckDB SQL (sql/data_quality.sql)"):
            st.code(sql_dq.read_text(encoding="utf-8"), language="sql")


def render_m2():
    st.subheader("M2: Unit Economics Margin Build-Up (GMV → Net Revenue → Contribution Margin)")
    st.markdown(
        "**Are night orders margin-positive?** **No overall (`-₹21.52 / order` vs `+₹97.17` day)** — under `Control (₹25 fee)`, **Bengaluru (`+₹10.58`)** and **Mumbai (`+₹4.31`)** are positive, while Gurugram and Hyderabad drag the network negative."
    )
    wf_col1, wf_col2 = st.columns([1.2, 1])
    with wf_col1:
        wf_mode = st.radio(
            "Waterfall View",
            ["Current Filtered Slice", "Compare: Night Control (₹25) vs Free Delivery (₹0)"],
            horizontal=True,
        )
        if wf_mode == "Current Filtered Slice":
            wf_vals = [
                filtered["goods_margin"].mean(),
                filtered["delivery_fee"].mean(),
                -filtered["rider_cost_per_order"].mean(),
                -filtered["packaging_cost"].mean(),
                -filtered["night_store_cost_alloc"].mean(),
                filtered["contribution_margin"].mean(),
            ]
            wf_labels = ["Goods Margin (22%)", "Delivery Fee", "Rider Cost", "Packaging", "Night Store Cost", "Contribution Margin"]
            fig_wf = go.Figure(
                go.Waterfall(
                    orientation="v",
                    measure=["relative", "relative", "relative", "relative", "relative", "total"],
                    x=wf_labels,
                    y=wf_vals,
                    text=[f"₹{v:+.2f}" if i < 5 else f"₹{v:.2f}" for i, v in enumerate(wf_vals)],
                    textposition="outside",
                    increasing={"marker": {"color": PALETTE["emerald"]}},
                    decreasing={"marker": {"color": PALETTE["crimson"]}},
                    totals={"marker": {"color": PALETTE["navy"] if wf_vals[-1] >= 0 else PALETTE["crimson"]}},
                )
            )
            fig_wf.update_yaxes(title="INR / Order")
            st.plotly_chart(style_plotly(fig_wf, height=380), width="stretch")
        else:
            night_comp = df[df["since_launch"] & df["is_night"] & df["city"].isin(selected_cities)]
            comp_agg = night_comp.groupby("experiment_group")[
                ["goods_margin", "delivery_fee", "rider_cost_per_order", "packaging_cost", "night_store_cost_alloc", "contribution_margin"]
            ].mean().T
            comp_agg.index = ["Goods Margin", "Delivery Fee", "Rider Cost", "Packaging", "Night Store Cost", "Net CM / Order"]
            fig_comp = go.Figure()
            fig_comp.add_trace(go.Bar(name="Control (₹25 Fee)", x=comp_agg.index, y=comp_agg["control"], marker_color=PALETTE["cobalt"], text=comp_agg["control"].round(2), textposition="outside"))
            fig_comp.add_trace(go.Bar(name="Free Delivery (₹0 Fee)", x=comp_agg.index, y=comp_agg["free_delivery"], marker_color=PALETTE["crimson"], text=comp_agg["free_delivery"].round(2), textposition="outside"))
            fig_comp.update_layout(barmode="group", yaxis_title="INR / Order")
            st.plotly_chart(style_plotly(fig_comp, height=380), width="stretch")

    with wf_col2:
        hm_metric = st.selectbox(
            "Hour Band × City Matrix Metric",
            ["Contribution Margin / Order (₹)", "Order Count", "AOV (₹)", "On-Time %"],
        )
        metric_map = {
            "Contribution Margin / Order (₹)": ("contribution_margin", "mean", ".1f", "RdYlGn", 0),
            "Order Count": ("order_id", "count", ",.0f", "Blues", None),
            "AOV (₹)": ("gmv", "mean", ".0f", "Viridis", None),
            "On-Time %": ("on_time", lambda s: s.mean() * 100, ".1f", "YlGn", None),
        }
        col_m, agg_fn, fmt_str, cmap, mid = metric_map[hm_metric]
        piv = (
            filtered.pivot_table(index="hour_band", columns="city", values=col_m, aggfunc=agg_fn)
            .reindex([b for b in HOUR_BAND_ORDER if b in filtered["hour_band"].unique()])
        )
        fig_hm = px.imshow(
            piv,
            text_auto=fmt_str,
            aspect="auto",
            color_continuous_scale=cmap,
            color_continuous_midpoint=mid,
            labels={"color": hm_metric},
        )
        st.plotly_chart(style_plotly(fig_hm, height=380), width="stretch")

    t_c1, t_c2 = st.columns(2)
    with t_c1:
        st.markdown("**Post-Launch Unit Economics by Hour Band**")
        st.dataframe(hb_official, width="stretch", hide_index=True)
    with t_c2:
        st.markdown("**Post-Launch Night Unit Economics by City (Blended)**")
        st.dataframe(city_official, width="stretch", hide_index=True)


def render_m3():
    st.subheader("M3: The 12 Business Questions — Verified Answer Table & DuckDB SQL")
    q_view_mode = st.radio("View Mode", ["Interactive Cards + SQL", "Compact Answer Table"], horizontal=True)
    if q_view_mode == "Compact Answer Table":
        q_full = q12.copy()
        q_full["DuckDB SQL"] = q_full["Q"].map(Q_SQL)
        st.dataframe(q_full, width="stretch", hide_index=True)
    else:
        q_search = st.text_input("Filter questions by keyword (e.g., GMV, refund, UTC, repeat, margin, lift):", "")
        for _, r in q12.iterrows():
            q_id = int(r["Q"])
            q_txt = str(r["Question"])
            ans_txt = str(r["Answer"])
            if q_search.strip() and q_search.lower() not in q_txt.lower() and q_search.lower() not in ans_txt.lower():
                continue
            with st.expander(f"Q{q_id:02d}: {q_txt}  →  **{ans_txt}**"):
                st.code(Q_SQL[q_id], language="sql")


def render_m4():
    st.subheader("M4: Free-Delivery Experiment Readout (42,000 Assigned Users, 50/50 Split)")
    e_c1, e_c2, e_c3, e_c4 = st.columns(4)
    e_c1.metric("Randomization Split", "50.23% vs 49.77%", "SRM p = 0.339 (Pass)")
    e_c2.metric("Pre-Launch AA Balance", "3.408 vs 3.414", "Orders/user p = 0.826")
    e_c3.metric("Night Conversion Lift", "+0.35 pp", "21.53% vs 21.18% (p = 0.377)")
    e_c4.metric("Night Orders / User Lift", "+14.85%", "0.7467 vs 0.6501 (p = 1.66e-10)")

    exp_disp = exp_sum.copy()
    exp_disp["Rel. Change"] = [
        f"{r['Rel Lift %']:+.2f}%" if r["Control"] > 0 else f"Loss x{abs(r['Free Delivery'] / r['Control']):.1f}"
        for _, r in exp_disp.iterrows()
    ]
    st.dataframe(
        exp_disp[["Metric", "Control", "Free Delivery", "Abs Diff", "CI95 Low", "CI95 High", "Rel. Change", "Welch p-value", "MWU p-value"]].style.format({
            "Control": "{:.4f}",
            "Free Delivery": "{:.4f}",
            "Abs Diff": "{:+.4f}",
            "CI95 Low": "{:+.4f}",
            "CI95 High": "{:+.4f}",
            "Welch p-value": "{:.3e}",
            "MWU p-value": "{:.3e}",
        }),
        width="stretch",
        hide_index=True,
    )

    c_nov, c_city_exp = st.columns(2)
    with c_nov:
        st.subheader("Novelty Effect Decay (Weeks 1–8 Post-Launch)")
        fig_nov = go.Figure()
        fig_nov.add_trace(go.Scatter(x=exp_wk["post_week"], y=exp_wk["lift_ci_hi_pct"], mode="lines", line=dict(width=0), showlegend=False))
        fig_nov.add_trace(
            go.Scatter(
                x=exp_wk["post_week"],
                y=exp_wk["lift_ci_lo_pct"],
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor="rgba(220, 38, 38, 0.14)",
                name="95% Confidence Band",
            )
        )
        fig_nov.add_trace(
            go.Scatter(
                x=exp_wk["post_week"],
                y=exp_wk["lift_pct"],
                mode="lines+markers+text",
                text=[f"{v:+.1f}%" for v in exp_wk["lift_pct"]],
                textposition="top center",
                name="Weekly % Lift",
                line=dict(color=PALETTE["crimson"], width=3),
                marker=dict(size=8),
            )
        )
        fig_nov.add_hline(y=0, line_dash="dash", line_color="#334155")
        fig_nov.update_layout(xaxis_title="Post-Launch Week (Week 1 = Sep 28)", yaxis_title="Orders/User Lift vs Control (%)")
        st.plotly_chart(style_plotly(fig_nov, height=380), width="stretch")

    with c_city_exp:
        st.subheader("City Heterogeneity Explorer (Night Only)")
        exp_metric_pick = st.segmented_control(
            "City Metric",
            ["Night CM / Order (₹)", "Night Orders / User", "Night AOV (₹)"],
            default="Night CM / Order (₹)",
        )
        night_all = df[df["since_launch"] & df["is_night"]]
        if exp_metric_pick == "Night CM / Order (₹)":
            ce_tbl = night_all.groupby(["city", "experiment_group"], as_index=False).agg(val=("contribution_margin", "mean"))
            y_title = "Contribution Margin / Order (₹)"
        elif exp_metric_pick == "Night AOV (₹)":
            ce_tbl = night_all.groupby(["city", "experiment_group"], as_index=False).agg(val=("gmv", "mean"))
            y_title = "Average Order Value (₹)"
        else:
            cust_city = pd.read_csv(RAW_DIR / "customers.csv")[["customer_id", "city"]]
            u_counts = night_all.groupby("customer_id").size().rename("n").reset_index()
            eu_c = exp.merge(cust_city, on="customer_id").merge(u_counts, on="customer_id", how="left").fillna({"n": 0})
            ce_tbl = eu_c.groupby(["city", "experiment_group"], as_index=False).agg(val=("n", "mean"))
            y_title = "Night Orders / Assigned User"

        fig_ce = px.bar(
            ce_tbl,
            x="city",
            y="val",
            color="experiment_group",
            barmode="group",
            text_auto=".2f",
            color_discrete_map={"control": PALETTE["cobalt"], "free_delivery": PALETTE["crimson"]},
            labels={"val": y_title, "city": "City", "experiment_group": "Group"},
        )
        fig_ce.add_hline(y=0, line_color="#334155")
        st.plotly_chart(style_plotly(fig_ce, height=345), width="stretch")

    with st.expander("View Weekly Novelty Decay Statistics (Weeks 1–8)"):
        st.dataframe(
            exp_wk.style.format({
                "control_rate": "{:.4f}",
                "free_delivery_rate": "{:.4f}",
                "lift_pct": "{:+.2f}%",
                "lift_ci_lo_pct": "{:+.2f}%",
                "lift_ci_hi_pct": "{:+.2f}%",
                "p_value": "{:.3e}",
            }),
            width="stretch",
            hide_index=True,
        )


def render_m5():
    st.subheader("M5: Store-Level Night Density vs. Break-Even Drill-Down")
    d_c1, d_c2 = st.columns([1.15, 1])
    with d_c1:
        night_stores_df = (
            df[df["since_launch"] & df["is_night"] & df["city"].isin(selected_cities) & df["experiment_group"].isin(selected_exp)]
            .groupby(["city", "store_id"], as_index=False)
            .agg(
                orders=("order_id", "count"),
                net_gmv=("net_gmv", "sum"),
                cm_order=("contribution_margin", "mean"),
                ontime_pct=("on_time", lambda s: s.mean() * 100),
            )
        )
        night_stores_df["orders_per_night"] = night_stores_df["orders"] / 56.0
        fig_sc = px.scatter(
            night_stores_df,
            x="orders_per_night",
            y="cm_order",
            size="net_gmv",
            color="city",
            hover_name="store_id",
            text="store_id",
            labels={"orders_per_night": "Night Orders / Store-Night", "cm_order": "Contribution Margin / Order (₹)"},
            title="Every Night-Enabled Store: Order Density vs. Unit Margin",
        )
        fig_sc.update_traces(textposition="top center", textfont_size=9)
        fig_sc.add_hline(y=0, line_dash="dash", line_color="#334155")
        fig_sc.add_vline(x=37.0, line_dash="dot", line_color=PALETTE["emerald"], annotation_text="37.0 Paid Break-Even")
        st.plotly_chart(style_plotly(fig_sc, height=390), width="stretch")

    with d_c2:
        drill_city = st.selectbox("Drill Into Store Table by City", sorted(filtered["city"].unique()))
        store_df = (
            filtered[filtered["city"] == drill_city]
            .groupby(["store_id", "night_enabled"], as_index=False)
            .agg(
                orders=("order_id", "count"),
                aov=("gmv", "mean"),
                net_rev=("net_revenue", "mean"),
                store_cost=("night_store_cost_alloc", "mean"),
                cm_order=("contribution_margin", "mean"),
                total_cm=("contribution_margin", "sum"),
            )
            .sort_values("cm_order", ascending=False)
        )
        st.dataframe(
            store_df,
            column_config={
                "store_id": "Store",
                "night_enabled": "Night Hub",
                "orders": st.column_config.NumberColumn("Orders", format="%d"),
                "aov": st.column_config.NumberColumn("AOV", format="₹%.2f"),
                "net_rev": st.column_config.NumberColumn("Net Rev", format="₹%.2f"),
                "store_cost": st.column_config.NumberColumn("Store Cost", format="₹%.2f"),
                "cm_order": st.column_config.NumberColumn("CM/Ord", format="₹%.2f"),
                "total_cm": st.column_config.NumberColumn("Total CM", format="₹%.0f"),
            },
            width="stretch",
            hide_index=True,
        )

    st.divider()
    st.subheader("🎛️ Interactive CFO Policy & Break-Even Simulator (Weeks 9–16 Night Orders)")
    st.caption("Model how changing the night delivery fee and consolidating night hubs transforms 8-week night profitability.")

    night_base = df[df["since_launch"] & df["is_night"]].copy()
    city_var_base = (
        night_base.groupby("city", as_index=False)
        .agg(orders=("order_id", "count"), avg_goods_margin=("goods_margin", "mean"), actual_cm=("contribution_margin", "sum"))
    )
    ctrl_city_orders = (
        night_base[night_base["experiment_group"] == "control"].groupby("city").size()
        * (len(exp) / int((exp["experiment_group"] == "control").sum()))
    )
    free_city_orders = (
        night_base[night_base["experiment_group"] == "free_delivery"].groupby("city").size()
        * (len(exp) / int((exp["experiment_group"] == "free_delivery").sum()))
    )

    SIM_PRESETS = [
        "Recommended CFO Plan (₹25 Fee · Ben/Mum 4 · Gur/Hyd 2)",
        "Pause Tier-2 Nights (₹25 Fee · Ben/Mum 4 · Gur/Hyd 0)",
        "Status Quo Baseline (Blended Fee · 16 Hubs)",
    ]

    def apply_sim_preset():
        sc = st.session_state["sim_scenario"]
        if sc == "Recommended CFO Plan (₹25 Fee · Ben/Mum 4 · Gur/Hyd 2)":
            fee, ret, h = 25, 60, (4, 4, 2, 2)
        elif sc == "Pause Tier-2 Nights (₹25 Fee · Ben/Mum 4 · Gur/Hyd 0)":
            fee, ret, h = 25, 60, (4, 4, 0, 0)
        else:
            fee, ret, h = 12, 60, (4, 4, 4, 4)
        st.session_state["sim_fee"] = fee
        st.session_state["sim_ret"] = ret
        st.session_state["sim_h_ben"] = h[0]
        st.session_state["sim_h_mum"] = h[1]
        st.session_state["sim_h_gur"] = h[2]
        st.session_state["sim_h_hyd"] = h[3]

    if "sim_fee" not in st.session_state:
        st.session_state["sim_scenario"] = SIM_PRESETS[0]
        apply_sim_preset()

    st.segmented_control(
        "Scenario Preset",
        SIM_PRESETS,
        key="sim_scenario",
        on_change=apply_sim_preset,
    )

    sim_c1, sim_c2 = st.columns([1, 1.45])
    with sim_c1:
        sim_fee = st.slider("Night Delivery Fee (INR)", 0, 45, step=5, key="sim_fee")
        hub_retention = st.slider("Closed-Hub Spillover Retained (%)", 0, 100, step=10, key="sim_ret")
        h_ben = st.slider("Bengaluru Night Hubs", 0, 4, key="sim_h_ben")
        h_mum = st.slider("Mumbai Night Hubs", 0, 4, key="sim_h_mum")
        h_gur = st.slider("Gurugram Night Hubs", 0, 4, key="sim_h_gur")
        h_hyd = st.slider("Hyderabad Night Hubs", 0, 4, key="sim_h_hyd")

    hub_map = {"Bengaluru": h_ben, "Mumbai": h_mum, "Gurugram": h_gur, "Hyderabad": h_hyd}
    sim_rows = []
    for _, r in city_var_base.iterrows():
        c_name = r["city"]
        n_hubs = hub_map[c_name]
        if n_hubs == 0:
            sim_orders = 0.0
        else:
            free_base = float(free_city_orders[c_name])
            ctrl_base = float(ctrl_city_orders[c_name])
            if sim_fee <= 25:
                w = sim_fee / 25.0
                base_fee_orders = (1.0 - w) * free_base + w * ctrl_base
            else:
                base_fee_orders = ctrl_base * max(0.7, 1.0 - 0.015 * ((sim_fee - 25) / 5.0))
            cons_factor = (n_hubs / 4.0) + (1.0 - n_hubs / 4.0) * (hub_retention / 100.0)
            sim_orders = base_fee_orders * cons_factor

        var_cm_per_order = r["avg_goods_margin"] + sim_fee - 58.0 - 7.0
        store_fixed = n_hubs * 56 * float(cost_sheet["night_store_cost_per_store_per_night_inr"])
        sim_total_cm = sim_orders * var_cm_per_order - store_fixed
        sim_cm_order = sim_total_cm / sim_orders if sim_orders > 0 else 0.0
        orders_per_sn = sim_orders / (n_hubs * 56) if n_hubs > 0 else 0.0
        sim_rows.append({
            "City": c_name,
            "Hubs": n_hubs,
            "Sim. Orders": sim_orders,
            "Orders / Store-Night": orders_per_sn,
            "Sim. CM / Order": sim_cm_order,
            "Sim. 8-Wk CM": sim_total_cm,
            "Actual 8-Wk CM": r["actual_cm"],
        })

    sim_df = pd.DataFrame(sim_rows)
    total_actual_cm = sim_df["Actual 8-Wk CM"].sum()
    total_sim_cm = sim_df["Sim. 8-Wk CM"].sum()
    be_density = float(cost_sheet["night_store_cost_per_store_per_night_inr"]) / max(
        (city_var_base["avg_goods_margin"].mean() + sim_fee - 65.0), 1.0
    )

    with sim_c2:
        m_a, m_b, m_c = st.columns(3)
        m_a.metric("Simulated 8-Wk Night CM", f"₹{total_sim_cm:,.0f}", f"vs Actual ₹{total_actual_cm:,.0f}")
        m_b.metric("8-Wk Profit Swing", f"₹{total_sim_cm - total_actual_cm:+,.0f}")
        m_c.metric("Break-Even Density", f"{be_density:.1f} ord/store-night", f"at ₹{sim_fee} fee")

        st.dataframe(
            sim_df.style.format({
                "Sim. Orders": "{:,.0f}",
                "Orders / Store-Night": "{:.1f}",
                "Sim. CM / Order": "₹{:+.2f}",
                "Sim. 8-Wk CM": "₹{:+,.0f}",
                "Actual 8-Wk CM": "₹{:+,.0f}",
            }),
            width="stretch",
            hide_index=True,
        )

        densities = np.arange(15, 65, 1)
        avg_var_cm = city_var_base["avg_goods_margin"].mean() + sim_fee - 65.0
        curve_cm = avg_var_cm - (2300.0 / densities)
        fig_be = go.Figure()
        fig_be.add_trace(go.Scatter(x=densities, y=curve_cm, mode="lines", name=f"CM/Order at ₹{sim_fee} Fee", line=dict(color=PALETTE["navy"], width=3)))
        fig_be.add_hline(y=0, line_dash="dash", line_color="#334155")
        for _, sr in sim_df[sim_df["Hubs"] > 0].iterrows():
            fig_be.add_trace(
                go.Scatter(
                    x=[sr["Orders / Store-Night"]],
                    y=[sr["Sim. CM / Order"]],
                    mode="markers+text",
                    text=[sr["City"]],
                    textposition="top center",
                    marker=dict(size=11, color=PALETTE["emerald"] if sr["Sim. CM / Order"] >= 0 else PALETTE["crimson"]),
                    name=sr["City"],
                )
            )
        fig_be.update_layout(title="Night Store Density Break-Even Curve", xaxis_title="Orders per Store-Night", yaxis_title="CM / Order (₹)", showlegend=False)
        st.plotly_chart(style_plotly(fig_be, height=290), width="stretch")


def render_m6():
    st.subheader("M6: CFO Decision Memorandum (1-Page Executive Brief)")
    st.markdown(
        """
<div class="memo-box">
  <div style="font-size:1.15rem;font-weight:800;color:#0f172a;">MEMORANDUM — ZIPPTO NIGHT OWL (00:00–04:00 IST)</div>
  <div style="font-size:0.84rem;color:#475569;margin-top:0.15rem;">
    <b>To:</b> Chief Financial Officer &nbsp;|&nbsp; <b>From:</b> Manas Patel (Data Analytics) &nbsp;|&nbsp; <b>Scope:</b> 173,726 Cleaned Post-Launch Orders (Weeks 9–16)
  </div>
  <div class="memo-decision">
    DECISION: End the Free-Delivery Waiver immediately; retain Night Owl (at ₹25 delivery fee) ONLY in Bengaluru &amp; Mumbai; consolidate Gurugram &amp; Hyderabad from 4 night hubs to 2 each (or pause) until density exceeds 37 orders/store-night.
  </div>
  <ol style="font-size:0.88rem;color:#1e293b;line-height:1.55;margin-bottom:0.6rem;">
    <li><b>Evidence 1 — Night losses (-₹21.52/order; -₹631,513 over 8 weeks) are driven by fee waivers and Tier-2 store density:</b> Day orders yield +₹97.17 CM/order vs -₹21.52 at night (lower AOV ₹475.08 vs ₹575.30; ₹58 rider cost; ₹2,060,800 fixed night-store cost). Yet under <b>Control (₹25 fee)</b>, <b>Bengaluru (+₹10.58/order; +₹50,076)</b> and <b>Mumbai (+₹4.31/order; +₹17,513)</b> are already profitable—while Gurugram (-₹37.14) and Hyderabad (-₹38.24) sit at ~23 orders/store-night vs ~37.0 break-even.</li>
    <li><b>Evidence 2 — Free delivery destroys ₹24.60/order in margin for a temporary novelty spike:</b> Randomization passed (SRM p=0.339; AA p=0.826). Overall orders/user rose +14.85% (p=1.66e-10), but conversion barely moved (+0.35 pp, p=0.377), CM/order collapsed (-₹8.31 → -₹32.91), and weekly lift decayed monotonically from <b>+36.57% in Week 1</b> to <b>-0.03% in Week 8 (p=0.994)</b>.</li>
    <li><b>Evidence 3 — No daytime habit halo &amp; 50% higher night refunds:</b> Free-delivery assignment yielded no significant daytime lift (3.454 vs 3.421 orders, +0.95%, p=0.275), night adopters' daytime frequency was flat pre/post (-0.015 orders), and night refund GMV runs <b>2.72% vs 1.81% daytime</b>.</li>
  </ol>
  <div style="font-size:0.84rem;color:#334155;">
    <b>Key Risks &amp; Mitigations:</b> (1) <i>Churn after ending free delivery</i> → test MOV ≥ ₹599 fee waivers; (2) <i>Catchment loss in Gurugram/Hyderabad</i> → verify 15-min SLA before closing 2 of 4 hubs; (3) <i>Refund leakage</i> → audit top-refunded night SKUs.
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    night_arm_tbl = (
        df[df["since_launch"] & df["is_night"]]
        .groupby(["city", "experiment_group"], as_index=False)
        .agg(orders=("order_id", "count"), cm_order=("contribution_margin", "mean"), total_cm=("contribution_margin", "sum"))
        .pivot(index="city", columns="experiment_group", values=["orders", "cm_order", "total_cm"])
    )
    memo_city_df = pd.DataFrame([
        {
            "City": c,
            "Control Orders (₹25)": int(night_arm_tbl.loc[c, ("orders", "control")]),
            "Control CM/Order": float(night_arm_tbl.loc[c, ("cm_order", "control")]),
            "Control Total CM": float(night_arm_tbl.loc[c, ("total_cm", "control")]),
            "Free Del. Orders (₹0)": int(night_arm_tbl.loc[c, ("orders", "free_delivery")]),
            "Free Del. CM/Order": float(night_arm_tbl.loc[c, ("cm_order", "free_delivery")]),
            "Free Del. Total CM": float(night_arm_tbl.loc[c, ("total_cm", "free_delivery")]),
        }
        for c in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
    ])
    st.dataframe(
        memo_city_df.style.format({
            "Control Orders (₹25)": "{:,}",
            "Control CM/Order": "₹{:+.2f}",
            "Control Total CM": "₹{:+,.0f}",
            "Free Del. Orders (₹0)": "{:,}",
            "Free Del. CM/Order": "₹{:+.2f}",
            "Free Del. Total CM": "₹{:+,.0f}",
        }),
        width="stretch",
        hide_index=True,
    )


def render_m7():
    st.subheader("M7: AI Judgment — Where AI Helped, Verification & Where It Failed")
    j1, j2, j3 = st.columns(3)
    with j1:
        st.markdown(
            """
<div class="verdict-card verdict-green">
  <div class="verdict-label">1. Where AI Helped</div>
  <div class="verdict-value">Speed &amp; Multi-Engine Prototyping</div>
  <div class="verdict-desc">Accelerated building the DuckDB SQL cleaning scripts, pandas statistical suite (Welch t-test, Mann-Whitney U, 95% CIs), Holt-Winters 4-week demand forecast, automated ReportLab PDF generator, and this interactive Streamlit dashboard.</div>
</div>
""",
            unsafe_allow_html=True,
        )
    with j2:
        st.markdown(
            """
<div class="verdict-card verdict-navy">
  <div class="verdict-label">2. How Every Output Was Verified</div>
  <div class="verdict-value">Dual-Engine Reconciliation &amp; Assertions</div>
  <div class="verdict-desc">Every Q1–Q12 metric was cross-checked identically between Jupyter notebooks (pandas) and DuckDB SQL, backed by 1-to-1 parent order linkage tests on all 10,005 refund rows, 896 store-night coverage checks, and automated Streamlit <code>AppTest</code> checks.</div>
</div>
""",
            unsafe_allow_html=True,
        )
    with j3:
        st.markdown(
            """
<div class="verdict-card verdict-red">
  <div class="verdict-label">3. Where AI / Naive Logic Failed</div>
  <div class="verdict-value">3 Silent Data Traps Caught &amp; Fixed</div>
  <div class="verdict-desc">
    • <b>+6h Refund Timestamp Shift:</b> Naive timestamp filtering yields <i>0 night refunds</i> (all 1,357 night refunds are stamped 06:00–09:59 IST) &amp; mislabels 2,946 day refunds as night.<br>
    • <b>DuckDB CSV Sniffer:</b> Auto-typed <code>created_at</code> as <code>TIMESTAMPTZ</code>, crashing <code>LIKE '%Z'</code> until <code>VARCHAR</code> override.<br>
    • <b>Shallow Dedup:</b> <code>drop_duplicates()</code> catches 1,133 rows vs all 3,702 <code>order_id</code> duplicates.
  </div>
</div>
""",
            unsafe_allow_html=True,
        )


def render_bonus():
    st.subheader("Bonus 1: Do Night Users Order More During the Day? (Daytime Halo Check)")
    halo_c1, halo_c2 = st.columns([1.15, 1])
    with halo_c1:
        st.markdown(
            """
            <div class="section-card">
            <b>Result: No Daytime Habit Halo Exists.</b><br><br>
            • <b>Randomized Experiment Spillover:</b> Free-delivery users placed <code>3.4539</code> day orders vs <code>3.4213</code> in control (<code>+0.95%</code>, <code>p = 0.275</code> — not statistically significant).<br>
            • <b>Pre/Post Difference-in-Differences:</b> Night adopters ordered <code>3.4539</code> day orders pre-launch and <code>3.4391</code> post-launch (<code>-0.0148</code>), while non-night users went from <code>3.3991 → 3.4373</code> (<code>+0.0382</code>).<br>
            • <b>Implication:</b> Night orders are incremental nighttime transactions, not a subsidy-worthy daytime retention flywheel.
            </div>
            """,
            unsafe_allow_html=True,
        )
    with halo_c2:
        halo_df = pd.DataFrame({
            "Cohort": ["Non-Night Users", "Non-Night Users", "Night Adopters", "Night Adopters"],
            "Period": ["Pre-Launch (Wks 1–8)", "Post-Launch (Wks 9–16)", "Pre-Launch (Wks 1–8)", "Post-Launch (Wks 9–16)"],
            "Day Orders / User": [3.3991, 3.4373, 3.4539, 3.4391],
        })
        fig_halo = px.bar(
            halo_df,
            x="Cohort",
            y="Day Orders / User",
            color="Period",
            barmode="group",
            text_auto=".3f",
            color_discrete_map={"Pre-Launch (Wks 1–8)": PALETTE["slate"], "Post-Launch (Wks 9–16)": PALETTE["navy"]},
        )
        fig_halo.update_yaxes(range=[3.25, 3.52])
        st.plotly_chart(style_plotly(fig_halo, height=270), width="stretch")

    st.divider()
    st.subheader("Bonus 2: 4-Week Night Demand Forecast (Holt-Winters Additive, Weeks 17–20)")
    fc_city_opt = st.selectbox("Forecast Scope", ["All 4 Cities Combined", "Bengaluru + Mumbai Only (Recommended Hubs)"])
    ben_mum_share = df[df["since_launch"] & df["is_night"] & df["city"].isin(["Bengaluru", "Mumbai"])].shape[0] / df[df["since_launch"] & df["is_night"]].shape[0]
    scale_fc = 1.0 if fc_city_opt == "All 4 Cities Combined" else ben_mum_share

    actual_daily = (
        df[df["since_launch"] & df["is_night"] & (True if scale_fc == 1.0 else df["city"].isin(["Bengaluru", "Mumbai"]))]
        .groupby("date_ist", as_index=False)
        .size()
        .rename(columns={"size": "orders"})
    )
    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(x=actual_daily["date_ist"], y=actual_daily["orders"], mode="lines", name="Actual Night Orders", line=dict(color=PALETTE["navy"], width=2.2)))
    fig_fc.add_trace(
        go.Scatter(
            x=fc["date_ist"],
            y=fc["forecast_orders"] * scale_fc,
            mode="lines",
            name="4-Week Forecast",
            line=dict(dash="dash", color=PALETTE["amber"], width=2.6),
        )
    )
    fig_fc.add_trace(
        go.Scatter(
            x=pd.concat([fc["date_ist"], fc["date_ist"][::-1]]),
            y=pd.concat([fc["upper_95"] * scale_fc, (fc["lower_95"] * scale_fc)[::-1]]),
            fill="toself",
            fillcolor="rgba(217, 119, 6, 0.16)",
            line=dict(color="rgba(255,255,255,0)"),
            name="95% Prediction Interval",
        )
    )
    fig_fc.update_layout(xaxis_title="Date (IST)", yaxis_title="Daily Night Orders")
    st.plotly_chart(style_plotly(fig_fc, height=350), width="stretch")

    fc_wk = (
        fc.groupby("forecast_week", sort=False, as_index=False)
        .agg(forecast_orders=("forecast_orders", "sum"), lower_95=("lower_95", "sum"), upper_95=("upper_95", "sum"))
    )
    for col in ["forecast_orders", "lower_95", "upper_95"]:
        fc_wk[col] = fc_wk[col] * scale_fc
    st.dataframe(
        fc_wk.style.format({"forecast_orders": "{:,.0f}", "lower_95": "{:,.0f}", "upper_95": "{:,.0f}"}),
        width="stretch",
        hide_index=True,
    )

    st.divider()
    st.subheader('Bonus 3: "Ask the Data" Chat (Live DuckDB SQL Engine)')
    st.caption("Ask questions in plain English — parsed into live DuckDB SQL with auto-generated Plotly visualizations.")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    def run_chat_query(question: str):
        q_low = question.lower().strip()
        con = duckdb.connect()
        con.register("orders", df)
        con.register("forecast", fc)

        matched_cities = [c for c in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"] if c.lower() in q_low]
        city_clause = f" AND city IN ({', '.join(repr(c) for c in matched_cities)})" if matched_cities else ""

        window_clause = ""
        if "night" in q_low and "day" not in q_low:
            window_clause = " AND is_night"
        elif "day" in q_low and "night" not in q_low:
            window_clause = " AND NOT is_night"

        if any(k in q_low for k in ["forecast", "next 4 week", "week 17", "future"]):
            sql = """
            SELECT
                forecast_week,
                ROUND(SUM(forecast_orders), 0) AS expected_night_orders,
                ROUND(SUM(lower_95), 0) AS lower_95,
                ROUND(SUM(upper_95), 0) AS upper_95
            FROM forecast
            GROUP BY forecast_week
            ORDER BY forecast_week
            """
            res_df = con.sql(sql).df()
            fig = px.bar(res_df, x="forecast_week", y="expected_night_orders", text_auto=".0f", color_discrete_sequence=[PALETTE["amber"]], title="4-Week Night Demand Forecast")
            summary = f"Projected night demand over Weeks 17–20 totals **{res_df['expected_night_orders'].sum():,.0f} orders** (14-day holdout MAPE: 4.61%)."
        elif any(k in q_low for k in ["novelty", "week", "trend"]):
            sql = f"""
            SELECT
                week_num - 8 AS post_week,
                experiment_group,
                COUNT(*) AS orders,
                ROUND(AVG(contribution_margin), 2) AS cm_per_order
            FROM orders
            WHERE since_launch {window_clause if window_clause else 'AND is_night'} {city_clause}
            GROUP BY 1, 2
            ORDER BY 1, 2
            """
            res_df = con.sql(sql).df()
            fig = px.line(res_df, x="post_week", y="orders", color="experiment_group", markers=True, color_discrete_map={"control": PALETTE["cobalt"], "free_delivery": PALETTE["crimson"]}, title="Weekly Post-Launch Orders by Experiment Group")
            summary = "Weekly post-launch order trend: Free-delivery uplift decayed from **+36.57% in Week 1** to **-0.03% (p = 0.994)** by Week 8."
        elif any(k in q_low for k in ["experiment", "free delivery", "free_delivery", "control", "lift"]):
            sql = f"""
            SELECT
                city,
                experiment_group,
                COUNT(*) AS orders,
                ROUND(AVG(gmv), 2) AS aov,
                ROUND(AVG(delivery_fee), 2) AS avg_delivery_fee,
                ROUND(AVG(contribution_margin), 2) AS cm_per_order,
                ROUND(SUM(contribution_margin), 0) AS total_cm
            FROM orders
            WHERE since_launch {window_clause if window_clause else 'AND is_night'} {city_clause}
            GROUP BY 1, 2
            ORDER BY 1, 2
            """
            res_df = con.sql(sql).df()
            fig = px.bar(res_df, x="city", y="cm_per_order", color="experiment_group", barmode="group", text_auto=".2f", color_discrete_map={"control": PALETTE["cobalt"], "free_delivery": PALETTE["crimson"]}, title="Night CM / Order by City & Experiment Group")
            summary = "Under Control (₹25 fee), **Bengaluru (+₹10.58/order)** and **Mumbai (+₹4.31/order)** are profitable; Free Delivery turns every city negative."
        elif any(k in q_low for k in ["store", "hub", "density"]):
            sql = f"""
            SELECT
                city,
                store_id,
                COUNT(*) AS night_orders,
                ROUND(COUNT(*) / 56.0, 2) AS orders_per_night,
                ROUND(AVG(contribution_margin), 2) AS cm_per_order,
                ROUND(SUM(contribution_margin), 0) AS total_cm
            FROM orders
            WHERE since_launch AND is_night {city_clause}
            GROUP BY 1, 2
            ORDER BY cm_per_order DESC
            """
            res_df = con.sql(sql).df()
            fig = px.bar(res_df, x="store_id", y="cm_per_order", color="city", text_auto=".1f", title="Store-Level Night Contribution Margin / Order")
            summary = "Bengaluru (~45/night) and Mumbai (~40/night) hubs clear the ~37.0 paid break-even threshold, while Gurugram & Hyderabad (~23/night) lose ~₹50/order blended."
        elif any(k in q_low for k in ["hour", "on-time", "ontime", "promised"]):
            sql = f"""
            SELECT
                hour_ist,
                day_night,
                COUNT(*) AS orders,
                ROUND(AVG(gmv), 2) AS aov,
                ROUND(100.0 * AVG(CASE WHEN on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
                ROUND(AVG(contribution_margin), 2) AS cm_per_order
            FROM orders
            WHERE since_launch {window_clause} {city_clause}
            GROUP BY 1, 2
            ORDER BY 1
            """
            res_df = con.sql(sql).df()
            fig = px.bar(res_df, x="hour_ist", y="on_time_pct", color="day_night", color_discrete_map={"Night": PALETTE["navy"], "Day": PALETTE["slate"]}, title="On-Time % by Hour of Day (IST)")
            summary = "Night orders hit **80.31% on-time** (15-min SLA) vs **66.58%** during the day (10-min SLA)."
        elif any(k in q_low for k in ["refund", "repeat"]):
            sql = f"""
            SELECT
                day_night,
                COUNT(*) AS orders,
                ROUND(SUM(gmv), 2) AS gross_gmv,
                ROUND(SUM(refund_amount), 2) AS refunded_gmv,
                ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
            FROM orders
            WHERE since_launch {window_clause} {city_clause}
            GROUP BY 1
            ORDER BY 1 DESC
            """
            res_df = con.sql(sql).df()
            fig = px.bar(res_df, x="day_night", y="refund_rate_pct", text_auto=".2f", color="day_night", color_discrete_map={"Night": PALETTE["crimson"], "Day": PALETTE["cobalt"]}, title="Refund GMV Rate (%) — Night vs Day")
            summary = "Night refund rate is **2.72% of GMV** vs **1.81%** daytime (night customer repeat rate is **85.72%**)."
        else:
            sql = f"""
            SELECT
                city,
                day_night,
                COUNT(*) AS orders,
                ROUND(SUM(net_gmv), 2) AS net_gmv,
                ROUND(AVG(gmv), 2) AS aov,
                ROUND(100.0 * AVG(CASE WHEN on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
                ROUND(AVG(contribution_margin), 2) AS cm_per_order
            FROM orders
            WHERE since_launch {window_clause} {city_clause}
            GROUP BY 1, 2
            ORDER BY net_gmv DESC
            """
            res_df = con.sql(sql).df()
            fig = px.bar(res_df, x="city", y="net_gmv", color="day_night", barmode="group", color_discrete_map={"Night": PALETTE["navy"], "Day": PALETTE["slate"]}, title="Post-Launch Net GMV by City & Window")
            summary = "Bengaluru leads Net GMV at **₹32.12M**; Hyderabad has the lowest night CM at **-₹52.14/order**."

        return summary, sql.strip(), res_df, style_plotly(fig, height=310)

    quick_prompts = [
        "Which city loses the most at night vs Bengaluru?",
        "Show novelty decay week by week",
        "Compare control vs free delivery by city",
        "Show store-level density across cities",
        "Show hourly on-time % since launch",
        "Show 4-week demand forecast",
    ]
    btn_cols = st.columns(3)
    picked_q = None
    for idx, qp in enumerate(quick_prompts):
        if btn_cols[idx % 3].button(qp, key=f"qp_{idx}", width="stretch"):
            picked_q = qp

    c_clr, _ = st.columns([1, 4])
    if c_clr.button("Clear Chat History", key="btn_clear_chat", width="stretch"):
        st.session_state.chat_history = []

    typed_q = st.chat_input("Ask a question about Zippto Night Owl data...")
    active_q = picked_q or typed_q

    if active_q:
        summary, sql_txt, res_df, fig = run_chat_query(active_q)
        st.session_state.chat_history.append({
            "q": active_q,
            "summary": summary,
            "sql": sql_txt,
            "df": res_df,
            "fig": fig,
        })

    for i, item in enumerate(st.session_state.chat_history):
        with st.chat_message("user"):
            st.write(item["q"])
        with st.chat_message("assistant"):
            st.success(item["summary"])
            st.plotly_chart(item["fig"], width="stretch", key=f"chat_fig_{i}")
            st.dataframe(item["df"], width="stretch", hide_index=True)
            with st.expander("View Executed DuckDB SQL"):
                st.code(item["sql"], language="sql")


# ---------------------------------------------------------------------------
# Render Active Section Based on Top Button Click
# ---------------------------------------------------------------------------
sec = st.session_state["active_section"]
if sec == "Overview":
    render_overview()
    st.divider()
    render_m3()
elif sec == "M1":
    render_m1()
elif sec == "M2":
    render_m2()
elif sec == "M3":
    render_m3()
elif sec == "M4":
    render_m4()
elif sec == "M5":
    render_m5()
elif sec == "M6":
    render_m6()
elif sec == "M7":
    render_m7()
elif sec == "Bonus":
    render_bonus()
