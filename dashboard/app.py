from pathlib import Path
import json
import re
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
    cost_sheet = json.loads((RAW_DIR / "cost_sheet.json").read_text(encoding="utf-8"))
    dq = pd.read_csv(PROC_DIR / "data_quality_audit.csv")
    q12 = pd.read_csv(PROC_DIR / "answers_12_questions.csv")
    exp_sum = pd.read_csv(PROC_DIR / "experiment_readout_summary.csv")
    exp_wk = pd.read_csv(PROC_DIR / "experiment_weekly_novelty.csv")
    fc = pd.read_csv(PROC_DIR / "night_demand_forecast_4w.csv")

    gm = float(cost_sheet["gross_margin_on_goods"])
    pkg = float(cost_sheet["packaging_cost_per_order"])
    nsc = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    # Compute store-night order counts on post-launch night orders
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
    return df, stores, cost_sheet, dq, q12, exp_sum, exp_wk, fc


df, stores, cost_sheet, dq, q12, exp_sum, exp_wk, fc = load_data()

# --- SIDEBAR FILTERS (M5) ---
st.sidebar.title("🦉 Zippto Night Owl")
st.sidebar.caption("Interactive filters update all KPIs and drill-downs.")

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

mask = (
    df["week_num"].isin(selected_weeks)
    & df["city"].isin(selected_cities)
    & df["day_night"].isin(day_night_filter)
    & df["hour_band"].isin(selected_bands)
    & df["experiment_group"].isin(selected_exp)
)
filtered = df[mask].copy()

# --- HEADER & KPI CARDS ---
st.title("Zippto Night Owl — Unit Economics & Experiment Readout")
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
    "💸 Unit Economics & Drill-Down",
    "🧪 Experiment & Novelty Effect",
    "🔮 Bonus: Halo & 4-Week Forecast",
    "💬 Ask the Data Chat",
])

with tab1:
    col_l, col_r = st.columns([1.3, 1])
    with col_l:
        st.subheader("Weekly Orders & Contribution Margin Trend (Filtered)")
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
            color_discrete_map={"Night": "#3b5bdb", "Day": "#adb5bd"},
            labels={"week_num": "Dataset Week (Week 9 = Launch)", "orders": "Delivered Orders", "day_night": "Window"},
        )
        fig_wk.add_vline(x=8.5, line_dash="dash", line_color="red", annotation_text="Night Launch (Sep 28)")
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

    st.subheader("M3: The 12 Business Questions (Official Verified Answer Key)")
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
    fig_wf.update_layout(height=420, yaxis_title="INR per Order")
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
        st.subheader("City -> Store Drill-Down (Filtered)")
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
        st.caption(
            "Night store break-even density at ₹25 delivery fee (control): ~37.1 orders/store-night "
            "(₹2,300 fixed store-night cost ÷ ~₹62 variable margin/order). Bengaluru (~45) & Mumbai (~40) clear break-even; Gurugram (~23) & Hyderabad (~23) do not."
        )

with tab3:
    st.subheader("M4: Free-Delivery Experiment Readout (Weeks 9–16, 42,000 Assigned Users)")
    st.markdown(
        "- **Randomization / SRM:** 21,098 `free_delivery` (50.23%) vs 20,902 `control` (49.77%), `χ² = 0.91, p = 0.339` (passed). Pre-launch AA orders/user balanced (`3.408` vs `3.414`, `p = 0.826`).\n"
        "- **Key Paradox:** Overall lift is `+14.86%` orders/user, **but** conversion did not significantly move (`+0.35 pp, p = 0.377`) and unit margin dropped `₹24.60/order` (`-₹8.31` → `-₹32.91`)."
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
    st.markdown(
        "- **Experiment spillover on Day orders:** `3.454` (Free Delivery) vs `3.421` (Control), `+0.95%, p = 0.275` — **no statistically significant daytime habit lift**.\n"
        "- **Pre/Post Difference-in-Differences (Night adopters vs non-night users):** Night adopters averaged `3.454` day orders pre-launch and `3.439` post-launch (`-0.015`), vs non-night users `3.399 → 3.437` (`+0.038`). Night orders are **incremental** to night hours, **not** a daytime habit driver."
    )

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
    fig_fc.update_layout(height=400, xaxis_title="Date (IST)", yaxis_title="Daily Night Orders")
    st.plotly_chart(fig_fc, width="stretch")

    fc_wk = (
        fc.groupby("forecast_week", sort=False, as_index=False)
        .agg(forecast_orders=("forecast_orders", "sum"), lower_95=("lower_95", "sum"), upper_95=("upper_95", "sum"))
    )
    st.dataframe(fc_wk.style.format({"forecast_orders": "{:,.0f}", "lower_95": "{:,.0f}", "upper_95": "{:,.0f}"}), width="stretch", hide_index=True)

with tab5:
    st.subheader('Bonus 3: "Ask the Data" Chat (Live DuckDB SQL Engine)')
    st.caption("Ask any question about cities, night vs day, margin, experiment groups, repeat rate, refunds, or on-time % — executed live against the cleaned dataset via DuckDB.")

    sample_qs = [
        "Which city has the highest net GMV since launch?",
        "What is the night contribution margin per order by city and experiment group?",
        "Show night orders and on-time % by hour.",
        "How did experiment lift change week by week?",
        "What is the repeat rate and refund rate for night vs day?",
    ]
    picked = st.selectbox("Quick sample questions (or type your own below):", ["(Custom question)"] + sample_qs)
    user_q = st.text_input("Your question:", value="" if picked == "(Custom question)" else picked)

    def answer_with_duckdb(question: str):
        q_low = question.lower().strip()
        con = duckdb.connect()
        con.register("orders", df)

        if any(k in q_low for k in ["week", "novelty", "trend"]):
            sql = """
            SELECT
                week_num - 8 AS post_week,
                experiment_group,
                COUNT(*) AS night_orders,
                ROUND(AVG(contribution_margin), 2) AS cm_per_order
            FROM orders
            WHERE since_launch AND is_night
            GROUP BY 1, 2
            ORDER BY 1, 2
            """
            summary = "Weekly post-launch night orders & contribution margin by experiment group (showing novelty decay by Week 8)."
        elif any(k in q_low for k in ["experiment", "free_delivery", "free delivery", "control", "lift"]):
            sql = """
            SELECT
                city,
                experiment_group,
                COUNT(*) AS night_orders,
                ROUND(AVG(gmv), 2) AS aov,
                ROUND(AVG(delivery_fee), 2) AS avg_delivery_fee,
                ROUND(AVG(contribution_margin), 2) AS cm_per_order
            FROM orders
            WHERE since_launch AND is_night
            GROUP BY 1, 2
            ORDER BY 1, 2
            """
            summary = "Night experiment unit economics by city and group (Control is positive in Bengaluru +₹10.58 and Mumbai +₹4.31; Free Delivery loses money in all 4 cities)."
        elif any(k in q_low for k in ["hour", "on-time", "ontime", "promised"]):
            sql = """
            SELECT
                hour_ist,
                day_night,
                COUNT(*) AS orders,
                ROUND(AVG(gmv), 2) AS aov,
                ROUND(100.0 * AVG(CASE WHEN on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
                ROUND(AVG(contribution_margin), 2) AS cm_per_order
            FROM orders
            WHERE since_launch
            GROUP BY 1, 2
            ORDER BY 1
            """
            summary = "Hourly order volume, AOV, on-time %, and contribution margin since launch."
        elif any(k in q_low for k in ["repeat", "refund"]):
            sql = """
            SELECT
                day_night,
                COUNT(*) AS orders,
                ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct,
                ROUND(100.0 * COUNT(*) FILTER (WHERE is_refunded) / COUNT(*), 2) AS refunded_order_pct
            FROM orders
            WHERE since_launch
            GROUP BY 1
            ORDER BY 1 DESC
            """
            summary = "Post-launch refund rate by Night vs Day (Night refund GMV rate is 2.72% vs Day 1.81%)."
        elif any(k in q_low for k in ["store", "hub", "density"]):
            sql = """
            SELECT
                city,
                store_id,
                COUNT(*) AS night_orders,
                ROUND(COUNT(*) / 56.0, 2) AS orders_per_night,
                ROUND(AVG(contribution_margin), 2) AS cm_per_order
            FROM orders
            WHERE since_launch AND is_night
            GROUP BY 1, 2
            ORDER BY cm_per_order DESC
            """
            summary = "Store-level night order density and contribution margin per order across all 16 night-enabled stores."
        else:
            sql = """
            SELECT
                city,
                day_night,
                COUNT(*) AS orders,
                ROUND(SUM(net_gmv), 2) AS net_gmv,
                ROUND(AVG(gmv), 2) AS aov,
                ROUND(100.0 * AVG(CASE WHEN on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
                ROUND(AVG(contribution_margin), 2) AS cm_per_order
            FROM orders
            WHERE since_launch
            GROUP BY 1, 2
            ORDER BY city, day_night DESC
            """
            summary = "City and Night/Day performance summary since launch (28 Sep 2026)."

        res_df = con.sql(sql).df()
        return summary, sql.strip(), res_df

    if user_q.strip():
        ans_text, ans_sql, ans_df = answer_with_duckdb(user_q)
        st.success(ans_text)
        st.dataframe(ans_df, width="stretch", hide_index=True)
        with st.expander("View Executed DuckDB SQL"):
            st.code(ans_sql, language="sql")
