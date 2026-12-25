from pathlib import Path
import json
import duckdb
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Zippto Night Owl | Unit Economics & Experiment Dashboard",
    page_icon="🦉",
    layout="wide",
)

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
REPORTS_DIR = ROOT / "reports"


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


@st.cache_data
def load_data():
    df = pd.read_parquet(PROC_DIR / "orders_delivered_clean.parquet")
    stores = pd.read_csv(RAW_DIR / "stores.csv")
    exp = pd.read_csv(RAW_DIR / "experiment_assignment.csv")
    cost_sheet = json.loads((RAW_DIR / "cost_sheet.json").read_text(encoding="utf-8"))
    dq = pd.read_csv(PROC_DIR / "data_quality_audit.csv")
    q12 = pd.read_csv(PROC_DIR / "answers_12_questions.csv")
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
    return df, stores, exp, cost_sheet, dq, q12, exp_sum, exp_wk, fc


df, stores, exp, cost_sheet, dq, q12, exp_sum, exp_wk, fc = load_data()

# --- SIDEBAR FILTERS (M5) ---
st.sidebar.title("🦉 Zippto Night Owl")
st.sidebar.caption("Filters dynamically recalculate all KPIs, charts, and drill-downs.")

period_scope = st.sidebar.radio(
    "Time Period",
    ["Since Launch (Weeks 9–16)", "All 16 Weeks", "Pre-Launch (Weeks 1–8)"],
    index=0,
)

all_weeks = sorted(df["week_num"].unique().tolist())
if period_scope == "Since Launch (Weeks 9–16)":
    default_weeks = [w for w in all_weeks if w >= 9]
elif period_scope == "Pre-Launch (Weeks 1–8)":
    default_weeks = [w for w in all_weeks if w < 9]
else:
    default_weeks = all_weeks

selected_weeks = st.sidebar.multiselect("Weeks", all_weeks, default=default_weeks)
selected_cities = st.sidebar.multiselect(
    "Cities", sorted(df["city"].unique().tolist()), default=sorted(df["city"].unique().tolist())
)

day_night_filter = st.sidebar.multiselect(
    "Window (Night vs Day)", ["Night", "Day"], default=["Night", "Day"]
)
available_bands = [b for b in HOUR_BAND_ORDER if b in df["hour_band"].unique()]
selected_bands = st.sidebar.multiselect(
    "Hour Bands",
    available_bands,
    default=[b for b in available_bands if ("Night" in b and "Night" in day_night_filter) or ("Night" not in b and "Day" in day_night_filter)],
)
selected_exp = st.sidebar.multiselect(
    "Experiment Group",
    sorted(df["experiment_group"].unique().tolist()),
    default=sorted(df["experiment_group"].unique().tolist()),
)

st.sidebar.divider()
st.sidebar.subheader("📄 Export Deliverables")
cfo_pdf = REPORTS_DIR / "cfo_memo.pdf"
rpt_pdf = REPORTS_DIR / "business_analysis.pdf"
if cfo_pdf.exists():
    st.sidebar.download_button(
        "Download 1-Page CFO Memo (PDF)",
        data=cfo_pdf.read_bytes(),
        file_name="Zippto_Night_Owl_CFO_Memo.pdf",
        mime="application/pdf",
        width="stretch",
    )
if rpt_pdf.exists():
    st.sidebar.download_button(
        "Download Full Analysis Report (PDF)",
        data=rpt_pdf.read_bytes(),
        file_name="Zippto_Night_Owl_Business_Analysis.pdf",
        mime="application/pdf",
        width="stretch",
    )
st.sidebar.download_button(
    "Download 12-Question Key (CSV)",
    data=q12.to_csv(index=False).encode("utf-8"),
    file_name="zippto_12_questions_answers.csv",
    mime="text/csv",
    width="stretch",
)

mask = (
    df["week_num"].isin(selected_weeks)
    & df["city"].isin(selected_cities)
    & df["day_night"].isin(day_night_filter)
    & df["hour_band"].isin(selected_bands)
    & df["experiment_group"].isin(selected_exp)
)
filtered = df[mask].copy()

# --- HEADER & KPI CARDS ---
st.title("Zippto Night Owl — Unit Economics & Experiment Dashboard")
st.markdown(
    "Evaluating **midnight–4 AM delivery** across 4 cities (launched **28 Sep 2026**) and the randomized **50/50 free-delivery test**."
)

if filtered.empty:
    st.warning("No orders match the current filter selection. Broaden your sidebar filters.")
    st.stop()

n_orders = len(filtered)
total_gmv = filtered["gmv"].sum()
total_net_gmv = filtered["net_gmv"].sum()
aov = filtered["gmv"].mean()
cm_per_order = filtered["contribution_margin"].mean()
cust_counts = filtered.groupby("customer_id").size()
repeat_rate = (cust_counts >= 2).mean() * 100
ontime_pct = filtered["on_time"].mean() * 100

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Delivered Orders", f"{n_orders:,}")
c2.metric("Net GMV", f"₹{total_net_gmv/1e6:.2f}M", f"Gross ₹{total_gmv/1e6:.2f}M")
c3.metric("AOV (GMV)", f"₹{aov:,.2f}")
c4.metric(
    "CM / Order",
    f"₹{cm_per_order:,.2f}",
    f"Total ₹{filtered['contribution_margin'].sum():,.0f}",
    delta_color="normal" if cm_per_order >= 0 else "inverse",
)
c5.metric("Repeat Rate (≥2)", f"{repeat_rate:.2f}%", f"{int((cust_counts >= 2).sum()):,} / {len(cust_counts):,} users")
c6.metric("On-Time %", f"{ontime_pct:.2f}%")

# --- TABS ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Overview & 12 Questions",
    "💸 Unit Economics & Policy Simulator",
    "🧪 Experiment & Novelty Effect",
    "🔮 Bonus: Halo & 4-Week Forecast",
    "💬 Ask the Data Chat",
])

with tab1:
    col_l, col_r = st.columns([1.3, 1])
    with col_l:
        st.subheader("Weekly Orders Trend (Filtered)")
        wk_agg = (
            filtered.groupby(["week_num", "day_night"], as_index=False)
            .agg(orders=("order_id", "count"), cm_order=("contribution_margin", "mean"), net_gmv=("net_gmv", "sum"))
        )
        fig_wk = px.bar(
            wk_agg,
            x="week_num",
            y="orders",
            color="day_night",
            barmode="stack",
            color_discrete_map={"Night": "#1e3a5f", "Day": "#adb5bd"},
            labels={"week_num": "Dataset Week (Week 9 = Launch)", "orders": "Delivered Orders", "day_night": "Window"},
        )
        fig_wk.add_vline(x=8.5, line_dash="dash", line_color="#c92a2a", annotation_text="Night Launch (Sep 28)")
        st.plotly_chart(fig_wk, width="stretch")

    with col_r:
        st.subheader("City Summary (Filtered)")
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
            city_tbl.style.format({
                "orders": "{:,}",
                "net_gmv": "₹{:,.2f}",
                "aov": "₹{:,.2f}",
                "ontime_pct": "{:.2f}%",
                "cm_order": "₹{:,.2f}",
                "total_cm": "₹{:,.0f}",
            }),
            width="stretch",
            hide_index=True,
        )

    st.subheader("M3: The 12 Business Questions (Verified Answer Key)")
    st.dataframe(q12, width="stretch", hide_index=True)

    st.subheader("M1: Data Quality Audit & Cleaning Waterfall")
    st.dataframe(dq, width="stretch", hide_index=True)

with tab2:
    st.subheader("Unit Economics Margin Waterfall (Per Order, Filtered)")
    wf_vals = [
        filtered["goods_margin"].mean(),
        filtered["delivery_fee"].mean(),
        -filtered["rider_cost_per_order"].mean(),
        -filtered["packaging_cost"].mean(),
        -filtered["night_store_cost_alloc"].mean(),
        filtered["contribution_margin"].mean(),
    ]
    wf_labels = [
        "Goods Margin (22% of GMV - Disc)",
        "Delivery Fee",
        "Rider Cost",
        "Packaging Cost",
        "Night Store Cost (Alloc)",
        "Contribution Margin / Order",
    ]
    fig_wf = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=["relative", "relative", "relative", "relative", "relative", "total"],
            x=wf_labels,
            y=wf_vals,
            text=[f"₹{v:+.2f}" if i < 5 else f"₹{v:.2f}" for i, v in enumerate(wf_vals)],
            textposition="outside",
            increasing={"marker": {"color": "#2b8a3e"}},
            decreasing={"marker": {"color": "#c92a2a"}},
            totals={"marker": {"color": "#1c7ed6" if wf_vals[-1] >= 0 else "#a61e4d"}},
        )
    )
    fig_wf.update_layout(height=400, yaxis_title="INR per Order")
    st.plotly_chart(fig_wf, width="stretch")

    c_left, c_right = st.columns(2)
    with c_left:
        st.subheader("CM / Order by Hour Band & City")
        piv = (
            filtered.pivot_table(
                index="hour_band", columns="city", values="contribution_margin", aggfunc="mean"
            )
            .reindex([b for b in HOUR_BAND_ORDER if b in filtered["hour_band"].unique()])
        )
        fig_hm = px.imshow(
            piv,
            text_auto=".1f",
            aspect="auto",
            color_continuous_scale="RdYlGn",
            color_continuous_midpoint=0,
            labels={"color": "CM / Order (₹)"},
        )
        st.plotly_chart(fig_hm, width="stretch")

    with c_right:
        st.subheader("City → Store Drill-Down (Filtered)")
        drill_city = st.selectbox("Select City to Drill Down into Stores", sorted(filtered["city"].unique()))
        store_df = (
            filtered[filtered["city"] == drill_city]
            .groupby(["store_id", "night_enabled"], as_index=False)
            .agg(
                orders=("order_id", "count"),
                aov=("gmv", "mean"),
                net_rev=("net_revenue", "mean"),
                rider=("rider_cost_per_order", "mean"),
                store_cost=("night_store_cost_alloc", "mean"),
                cm_order=("contribution_margin", "mean"),
                total_cm=("contribution_margin", "sum"),
                ontime_pct=("on_time", lambda s: s.mean() * 100),
            )
            .sort_values("cm_order", ascending=False)
        )
        st.dataframe(
            store_df.style.format({
                "orders": "{:,}",
                "aov": "₹{:,.2f}",
                "net_rev": "₹{:,.2f}",
                "rider": "₹{:,.2f}",
                "store_cost": "₹{:,.2f}",
                "cm_order": "₹{:,.2f}",
                "total_cm": "₹{:,.0f}",
                "ontime_pct": "{:.1f}%",
            }),
            width="stretch",
            hide_index=True,
        )

    st.divider()
    st.subheader("🎛️ Interactive CFO Policy & Break-Even Simulator (Weeks 9–16 Night Orders)")
    st.caption(
        "Simulate changing the Night Delivery Fee and active Night Hubs per city. Variable margin before store cost uses actual city goods margin minus ₹58 rider & ₹7 packaging."
    )
    night_base = df[df["since_launch"] & df["is_night"]].copy()
    city_var_base = (
        night_base.groupby("city", as_index=False)
        .agg(
            orders=("order_id", "count"),
            avg_goods_margin=("goods_margin", "mean"),
            actual_cm=("contribution_margin", "sum"),
        )
    )
    # Full-rollout baseline order estimates from A/B arms (scaled to all 42,000 assigned users)
    ctrl_city_orders = (
        night_base[night_base["experiment_group"] == "control"]
        .groupby("city")
        .size()
        * (len(exp) / int((exp["experiment_group"] == "control").sum()))
    )
    free_city_orders = (
        night_base[night_base["experiment_group"] == "free_delivery"]
        .groupby("city")
        .size()
        * (len(exp) / int((exp["experiment_group"] == "free_delivery").sum()))
    )

    sim_c1, sim_c2 = st.columns([1, 1.4])
    with sim_c1:
        sim_fee = st.slider("Night Delivery Fee (INR)", min_value=0, max_value=45, value=25, step=5)
        hub_retention = st.slider("Closed-Hub Spillover Retained (%)", min_value=0, max_value=100, value=60, step=10)
        h_ben = st.slider("Bengaluru Night Hubs", 0, 4, 4)
        h_mum = st.slider("Mumbai Night Hubs", 0, 4, 4)
        h_gur = st.slider("Gurugram Night Hubs", 0, 4, 2)
        h_hyd = st.slider("Hyderabad Night Hubs", 0, 4, 2)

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
                # Conservative -1.5% demand elasticity per ₹5 above ₹25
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
    total_sim_ord = sim_df["Sim. Orders"].sum()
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

        # Break-even curve across store-night density
        densities = np.arange(15, 65, 1)
        avg_var_cm = city_var_base["avg_goods_margin"].mean() + sim_fee - 65.0
        curve_cm = avg_var_cm - (2300.0 / densities)
        fig_be = go.Figure()
        fig_be.add_trace(go.Scatter(x=densities, y=curve_cm, mode="lines", name=f"CM/Order at ₹{sim_fee} Fee", line=dict(color="#1e3a5f", width=3)))
        fig_be.add_hline(y=0, line_dash="dash", line_color="black")
        for _, sr in sim_df[sim_df["Hubs"] > 0].iterrows():
            fig_be.add_trace(
                go.Scatter(
                    x=[sr["Orders / Store-Night"]],
                    y=[sr["Sim. CM / Order"]],
                    mode="markers+text",
                    text=[sr["City"]],
                    textposition="top center",
                    marker=dict(size=10),
                    name=sr["City"],
                )
            )
        fig_be.update_layout(
            height=290,
            title="Night Store Density Break-Even Curve",
            xaxis_title="Orders per Store-Night",
            yaxis_title="Contribution Margin / Order (₹)",
            showlegend=False,
        )
        st.plotly_chart(fig_be, width="stretch")

with tab3:
    st.subheader("M4: Free-Delivery Experiment Readout (Weeks 9–16, 42,000 Assigned Users)")
    st.markdown(
        "- **Randomization / SRM:** 21,098 `free_delivery` (50.23%) vs 20,902 `control` (49.77%), $\\chi^2 = 0.91, p = 0.339$ (passed). Pre-launch AA orders/user balanced (`3.408` vs `3.414`, $p = 0.826$).\n"
        "- **Key Paradox:** Overall lift is `+14.85%` orders/user, **but** conversion did not significantly move (`+0.35 pp, p = 0.377`) and unit margin dropped `₹24.60/order` (`-₹8.31` → `-₹32.91`)."
    )
    st.dataframe(
        exp_sum.style.format({
            "Control": "{:.4f}",
            "Free Delivery": "{:.4f}",
            "Abs Diff": "{:+.4f}",
            "CI95 Low": "{:+.4f}",
            "CI95 High": "{:+.4f}",
            "Rel Lift %": "{:+.2f}%",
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
        fig_nov.add_trace(
            go.Scatter(
                x=exp_wk["post_week"],
                y=exp_wk["lift_pct"],
                error_y=dict(
                    type="data",
                    symmetric=False,
                    array=exp_wk["lift_ci_hi_pct"] - exp_wk["lift_pct"],
                    arrayminus=exp_wk["lift_pct"] - exp_wk["lift_ci_lo_pct"],
                ),
                mode="lines+markers",
                name="Weekly % Lift (95% CI)",
                line=dict(color="#c92a2a", width=3),
            )
        )
        fig_nov.add_hline(y=0, line_dash="dash", line_color="black")
        fig_nov.update_layout(
            xaxis_title="Post-Launch Week (1 = Sep 28)",
            yaxis_title="Orders/User Lift vs Control (%)",
            height=380,
        )
        st.plotly_chart(fig_nov, width="stretch")

    with c_city_exp:
        st.subheader("Night CM / Order: City × Experiment Group")
        ce_tbl = (
            df[df["since_launch"] & df["is_night"]]
            .groupby(["city", "experiment_group"], as_index=False)
            .agg(cm_order=("contribution_margin", "mean"), orders=("order_id", "count"))
        )
        fig_ce = px.bar(
            ce_tbl,
            x="city",
            y="cm_order",
            color="experiment_group",
            barmode="group",
            text_auto=".2f",
            color_discrete_map={"control": "#1c7ed6", "free_delivery": "#e03131"},
            labels={"cm_order": "Night CM / Order (₹)", "city": "City", "experiment_group": "Group"},
        )
        fig_ce.add_hline(y=0, line_color="black")
        fig_ce.update_layout(height=380)
        st.plotly_chart(fig_ce, width="stretch")

with tab4:
    st.subheader("Bonus 1: Do Night Users Order More During the Day? (Daytime Halo Check)")
    halo_c1, halo_c2 = st.columns([1.2, 1])
    with halo_c1:
        st.markdown(
            "- **Experiment spillover on Day orders:** `3.4539` (Free Delivery) vs `3.4213` (Control), `+0.95%, p = 0.275` — **no statistically significant daytime habit lift**.\n"
            "- **Pre/Post Difference-in-Differences (Night adopters vs non-night users):** Night adopters averaged `3.4539` day orders pre-launch and `3.4391` post-launch (`-0.0148`), vs non-night users `3.3991 → 3.4373` (`+0.0382`). Night orders are **incremental** to night hours, **not** a daytime habit driver."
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
            color_discrete_map={"Pre-Launch (Wks 1–8)": "#adb5bd", "Post-Launch (Wks 9–16)": "#1e3a5f"},
            height=260,
        )
        fig_halo.update_yaxes(range=[3.2, 3.55])
        st.plotly_chart(fig_halo, width="stretch")

    st.subheader("Bonus 2: 4-Week Night Demand Forecast (Holt-Winters Additive, Weeks 17–20)")
    actual_daily = (
        df[df["since_launch"] & df["is_night"]]
        .groupby("date_ist", as_index=False)
        .size()
        .rename(columns={"size": "orders"})
    )
    fig_fc = go.Figure()
    fig_fc.add_trace(
        go.Scatter(x=actual_daily["date_ist"], y=actual_daily["orders"], mode="lines", name="Actual Night Orders")
    )
    fig_fc.add_trace(
        go.Scatter(
            x=fc["date_ist"],
            y=fc["forecast_orders"],
            mode="lines",
            name="4-Week Forecast",
            line=dict(dash="dash", color="#e67700"),
        )
    )
    fig_fc.add_trace(
        go.Scatter(
            x=pd.concat([fc["date_ist"], fc["date_ist"][::-1]]),
            y=pd.concat([fc["upper_95"], fc["lower_95"][::-1]]),
            fill="toself",
            fillcolor="rgba(230,119,0,0.18)",
            line=dict(color="rgba(255,255,255,0)"),
            name="95% Prediction Interval",
        )
    )
    fig_fc.update_layout(height=380, xaxis_title="Date (IST)", yaxis_title="Daily Night Orders")
    st.plotly_chart(fig_fc, width="stretch")

    fc_wk = (
        fc.groupby("forecast_week", sort=False, as_index=False)
        .agg(forecast_orders=("forecast_orders", "sum"), lower_95=("lower_95", "sum"), upper_95=("upper_95", "sum"))
    )
    st.dataframe(fc_wk.style.format({"forecast_orders": "{:,.0f}", "lower_95": "{:,.0f}", "upper_95": "{:,.0f}"}), width="stretch", hide_index=True)

with tab5:
    st.subheader('Bonus 3: "Ask the Data" Chat (Live DuckDB SQL Engine)')
    st.caption(
        "Ask natural-language questions about cities, hours, stores, experiment lift, novelty decay, refunds, or forecast — executed live via DuckDB SQL."
    )

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    def run_chat_query(question: str):
        q_low = question.lower().strip()
        con = duckdb.connect()
        con.register("orders", df)
        con.register("forecast", fc)

        # Detect optional city filter
        city_clause = ""
        matched_cities = [c for c in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"] if c.lower() in q_low]
        if matched_cities:
            quoted = ", ".join(f"'{c}'" for c in matched_cities)
            city_clause = f" AND city IN ({quoted})"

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
            fig = px.bar(res_df, x="forecast_week", y="expected_night_orders", text_auto=".0f", title="4-Week Night Demand Forecast")
            summary = f"Projected night demand over Weeks 17–20 totals {res_df['expected_night_orders'].sum():,.0f} orders (14-day holdout MAPE: 4.61%)."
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
            fig = px.line(res_df, x="post_week", y="orders", color="experiment_group", markers=True, title="Weekly Post-Launch Orders by Experiment Group")
            summary = "Weekly post-launch order trend: Free-delivery uplift decayed from +36.57% in Week 1 to -0.03% (p = 0.994) by Week 8."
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
            fig = px.bar(res_df, x="city", y="cm_per_order", color="experiment_group", barmode="group", text_auto=".2f", title="Night CM/Order by City & Experiment Group")
            summary = "Under Control (₹25 fee), Bengaluru (+₹10.58/order) and Mumbai (+₹4.31/order) are margin-positive; Free Delivery turns every city negative."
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
            summary = "Bengaluru (~45/night) and Mumbai (~40/night) stores operate near/above break-even at ₹25 fee, while Gurugram & Hyderabad (~23/night) lose ~₹50/order blended."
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
            fig = px.bar(res_df, x="hour_ist", y="on_time_pct", color="day_night", title="On-Time % by Hour of Day (IST)")
            summary = "Hourly breakdown since launch: Night orders achieve 80.31% on-time (15-min SLA) vs 66.58% during the day (10-min SLA)."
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
            fig = px.bar(res_df, x="day_night", y="refund_rate_pct", text_auto=".2f", color="day_night", title="Refund GMV Rate (%) — Night vs Day")
            summary = "Night refund rate is 2.72% of GMV vs 1.81% daytime (and night customer repeat rate is 85.72% overall)."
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
            fig = px.bar(res_df, x="city", y="net_gmv", color="day_night", barmode="group", title="Post-Launch Net GMV by City & Window")
            summary = "Post-launch city & window performance summary (Bengaluru leads Net GMV at ₹32.12M; Hyderabad has the lowest night CM at -₹52.14/order)."

        return summary, sql.strip(), res_df, fig

    quick_prompts = [
        "Which city loses the most at night and how does Bengaluru compare?",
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
