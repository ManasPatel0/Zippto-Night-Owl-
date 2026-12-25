from pathlib import Path
import json
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
FIGS = ROOT / "reports" / "figures"
OUT = ROOT / "reports"

SQL_SNIPPETS = {
    1: "SELECT COUNT(*) FROM v_orders_clean;",
    2: "SELECT city, ROUND(SUM(net_gmv),2) AS net_gmv, RANK() OVER (ORDER BY SUM(net_gmv) DESC) FROM v_orders_clean WHERE since_launch GROUP BY city;",
    3: "SELECT ROUND(100.0 * AVG(CASE WHEN is_night THEN 1 ELSE 0 END), 2) FROM v_orders_clean WHERE since_launch;",
    4: "SELECT day_night, ROUND(AVG(gmv), 2) AS aov FROM v_orders_clean WHERE since_launch GROUP BY day_night;",
    5: "SELECT day_night, ROUND(100.0 * AVG(is_on_time::INT), 2) FROM v_orders_clean WHERE since_launch GROUP BY day_night;",
    6: "SELECT day_night, ROUND((SUM(net_revenue - rider_cost_per_order - 7.0) - CASE WHEN day_night='Night' THEN 16*56*2300.0 ELSE 0 END)/COUNT(*), 2) FROM v_orders_clean WHERE since_launch GROUP BY day_night;",
    7: "SELECT city, ROUND((SUM(net_revenue - rider_cost_per_order - 7.0) - 4*56*2300.0)/COUNT(*), 2) AS cm FROM v_orders_clean WHERE since_launch AND is_night GROUP BY city ORDER BY cm ASC LIMIT 1;",
    8: "WITH c AS (SELECT customer_id, COUNT(*) n FROM v_orders_clean WHERE since_launch AND is_night GROUP BY 1) SELECT ROUND(100.0 * AVG((n>=2)::INT), 2) FROM c;",
    9: "SELECT day_night, ROUND(100.0 * SUM(refund_amount)/SUM(gmv), 2) FROM v_orders_clean WHERE since_launch GROUP BY day_night;",
    10: "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM read_csv_auto('../data/raw/orders.csv', types={'created_at':'VARCHAR'});",
    11: "SELECT SUM(CASE WHEN source_system='legacy_pos' OR created_at LIKE '%Z' THEN 1 ELSE 0 END) FROM read_csv_auto('../data/raw/orders.csv', types={'created_at':'VARCHAR'});",
    12: "SELECT e.experiment_group, ROUND(AVG(COALESCE(u.n,0)), 4) FROM read_csv_auto('../data/raw/experiment_assignment.csv') e LEFT JOIN (SELECT customer_id, COUNT(*) n FROM v_orders_clean WHERE since_launch AND is_night GROUP BY 1) u USING(customer_id) GROUP BY 1;",
}


def load_tables():
    dq = pd.read_csv(PROC / "data_quality_audit.csv")
    q12 = pd.read_csv(PROC / "answers_12_questions.csv")
    hb = pd.read_csv(PROC / "unit_economics_by_hour_band.csv")
    city_n = pd.read_csv(PROC / "unit_economics_night_by_city.csv")
    exp_sum = pd.read_csv(PROC / "experiment_readout_summary.csv")
    exp_wk = pd.read_csv(PROC / "experiment_weekly_novelty.csv")
    fc = pd.read_csv(PROC / "night_demand_forecast_4w.csv")
    df = pd.read_parquet(PROC / "orders_delivered_clean.parquet")
    cost_sheet = json.loads((RAW / "cost_sheet.json").read_text(encoding="utf-8"))
    return dq, q12, hb, city_n, exp_sum, exp_wk, fc, df, cost_sheet


def styled_table(data, col_widths=None, font_size=7.6, header_bg="#1e3a5f"):
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(header_bg)),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), font_size),
                ("LEADING", (0, 0), (-1, -1), font_size + 2.0),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f6f9")]),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cfd8dc")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return tbl


def build_styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("TitleCustom", parent=base["Title"], fontName="Helvetica-Bold", fontSize=14.5, leading=17.5, textColor=colors.HexColor("#0f2942"), spaceAfter=4),
        "subtitle": ParagraphStyle("SubtitleCustom", parent=base["Normal"], fontName="Helvetica", fontSize=8.8, leading=11.5, textColor=colors.HexColor("#4a5568"), spaceAfter=7),
        "h1": ParagraphStyle("H1Custom", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=11, leading=13.5, textColor=colors.HexColor("#0f2942"), spaceBefore=7, spaceAfter=4),
        "body": ParagraphStyle("BodyCustom", parent=base["Normal"], fontName="Helvetica", fontSize=8.6, leading=11.5, textColor=colors.HexColor("#1a202c"), spaceAfter=4),
        "bullet": ParagraphStyle("BulletCustom", parent=base["Normal"], fontName="Helvetica", fontSize=8.4, leading=11.2, leftIndent=8, textColor=colors.HexColor("#1a202c"), spaceAfter=3),
        "cell": ParagraphStyle("CellCustom", parent=base["Normal"], fontName="Helvetica", fontSize=7.2, leading=9.2, textColor=colors.HexColor("#1a202c")),
        "cell_mono": ParagraphStyle("CellMono", parent=base["Normal"], fontName="Courier", fontSize=6.3, leading=8.2, textColor=colors.HexColor("#1e293b")),
        "cell_bold": ParagraphStyle("CellBold", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=7.2, leading=9.2, textColor=colors.HexColor("#0f2942")),
        "callout": ParagraphStyle("Callout", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.6, leading=11.5, textColor=colors.HexColor("#0f2942"), backColor=colors.HexColor("#edf2f7"), borderPadding=6, spaceAfter=6),
    }


def build_cfo_memo_story(styles, df):
    sl = df[df["since_launch"]].copy()
    night = sl[sl["is_night"]].copy()
    sn = night.groupby(["store_id", "date_ist"]).size().rename("sn_orders").reset_index()
    night = night.merge(sn, on=["store_id", "date_ist"], how="left")
    night["net_rev"] = 0.22 * (night["gmv"] - night["discount"]) + night["delivery_fee"]
    night["cm"] = night["net_rev"] - night["rider_cost_per_order"] - 7.0 - (2300.0 / night["sn_orders"])
    ce = night.groupby(["city", "experiment_group"]).agg(orders=("order_id", "count"), cm=("cm", "mean"), total_cm=("cm", "sum")).round(2)

    tbl_data = [["City", "Ctrl Orders", "Ctrl CM/Ord", "Ctrl Total CM", "Free Del. Orders", "Free Del. CM/Ord", "Free Del. Total CM"]]
    for city in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        c_row = ce.loc[(city, "control")]
        f_row = ce.loc[(city, "free_delivery")]
        tbl_data.append([
            city,
            f"{int(c_row['orders']):,}",
            f"INR {c_row['cm']:+.2f}",
            f"INR {c_row['total_cm']:+,.0f}",
            f"{int(f_row['orders']):,}",
            f"INR {f_row['cm']:+.2f}",
            f"INR {f_row['total_cm']:+,.0f}",
        ])

    return [
        Paragraph("CFO DECISION MEMO — ZIPPTO NIGHT OWL (00:00–04:00 IST)", styles["title"]),
        Paragraph("<b>To:</b> Chief Financial Officer &nbsp;|&nbsp; <b>From:</b> Manas Patel (Data Analytics) &nbsp;|&nbsp; <b>Date:</b> 25 Dec 2026 &nbsp;|&nbsp; <b>Scope:</b> 173,726 Post-Launch Orders", styles["subtitle"]),
        Paragraph(
            "DECISION: End the Free-Delivery Waiver immediately; retain Night Owl (at INR 25 delivery fee) ONLY in Bengaluru & Mumbai; consolidate Gurugram & Hyderabad to 2 night hubs each (or pause) until density exceeds 37 orders/store-night.",
            styles["callout"],
        ),
        Paragraph("1. Three Pieces of Quantitative Evidence", styles["h1"]),
        Paragraph(
            "<b>Evidence 1 — Night orders currently lose INR 21.52/order (-INR 631,513 over 8 weeks), driven by fee waivers and low-density hubs:</b> "
            "Day orders yield +INR 97.17 CM/order (144,383 orders), whereas Night orders (29,343 orders; 16.89% share) have lower AOV (INR 475.08 vs INR 575.30), higher rider cost (INR 58 vs INR 34–42), and INR 2,060,800 in night-store fixed costs (16 stores x 56 nights x INR 2,300 = INR 70.23/order). Yet under <b>Control (INR 25 fee)</b>, <b>Bengaluru (+INR 10.58/order; +INR 50,076)</b> and <b>Mumbai (+INR 4.31/order; +INR 17,513)</b> are already profitable—whereas <b>Gurugram (-INR 37.14)</b> and <b>Hyderabad (-INR 38.24)</b> lose heavily at ~23 orders/store-night vs ~37.1 break-even.",
            styles["bullet"],
        ),
        Paragraph(
            "<b>Evidence 2 — Free delivery destroys INR 24.60/order in margin for a temporary novelty spike that decayed to zero by Week 8:</b> "
            "Randomization passed (50.23% vs 49.77%, SRM p=0.339; pre-launch AA p=0.826). Overall orders/user rose +14.85% (0.7467 vs 0.6501, p=1.66e-10), but <b>conversion did not significantly move</b> (21.53% vs 21.18%, +0.35 pp, p=0.377) and CM/order plunged from -INR 8.31 to -INR 32.91 (turning Bengaluru & Mumbai negative). Weekly lift fell monotonically from <b>+36.57% in Week 1</b> (p=5.6e-17) to <b>+7.47% in Week 7</b> (p=0.062) and <b>-0.03% in Week 8</b> (p=0.994)—pure novelty, not durable habit.",
            styles["bullet"],
        ),
        Paragraph(
            "<b>Evidence 3 — Growth's 'daytime habit halo' hypothesis fails empirical testing (and night refunds are 50% higher):</b> "
            "Free-delivery assignment produced no significant daytime order lift (3.454 vs 3.421 orders, +0.95%, p=0.275), and night adopters' day frequency stayed flat pre- vs post-launch (3.454 -> 3.439 vs 3.399 -> 3.437 for non-night users). Meanwhile, night refund GMV runs <b>2.72% vs 1.81% daytime</b>, so night economics cannot be subsidized by daytime spillover.",
            styles["bullet"],
        ),
        Paragraph("2. Night Contribution Margin by City & Pricing Arm (Weeks 9–16)", styles["h1"]),
        styled_table(tbl_data, col_widths=[24*mm, 22*mm, 25*mm, 27*mm, 25*mm, 28*mm, 29*mm], font_size=7.4),
        Spacer(1, 4),
        Paragraph("3. Key Risks & Immediate Actions", styles["h1"]),
        Paragraph("<b>• Churn risk on ending free delivery:</b> Replace blanket INR 0 fee with a minimum order value waiver (e.g., <b>MOV >= INR 599</b>) to lift goods margin while defending retention.", styles["bullet"]),
        Paragraph("<b>• Catchment loss in Gurugram/Hyderabad:</b> Consolidating 4 night hubs -> 2 saves INR 4,600/night per city; validate 15-min SLA coverage before permanent closure.", styles["bullet"]),
        Paragraph("<b>• Refund leakage (2.72% vs 1.81% day):</b> Accounting for refunded GMV deepens night losses by INR 2.84–12.92/order; audit night stock-picking accuracy and fragile SKUs.", styles["bullet"]),
    ]


def generate_cfo_memo(styles, df):
    doc = SimpleDocTemplate(
        str(OUT / "cfo_memo.pdf"),
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
    )
    pages = [0]

    def on_page(canvas, _doc):
        pages[0] += 1

    doc.build(build_cfo_memo_story(styles, df), onFirstPage=on_page, onLaterPages=on_page)
    assert pages[0] == 1, f"CFO memo must be 1 page, got {pages[0]} pages!"
    print(f"Verified cfo_memo.pdf page count: {pages[0]}")


def generate_business_report(styles, dq, q12, hb, city_n, exp_sum, fc, df, cost_sheet):
    doc = SimpleDocTemplate(
        str(OUT / "business_analysis.pdf"),
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=11 * mm,
        bottomMargin=11 * mm,
    )

    # Page 1: Exact 1-page CFO Memo embedded in report per checklist
    story = build_cfo_memo_story(styles, df)
    story.append(PageBreak())

    story.extend([
        Paragraph("Zippto Night Owl — Full Technical & Business Analysis Report", styles["title"]),
        Paragraph("Prepared by Manas Patel | Dataset: zippto_night_owl_v1.1 (03 Aug – 22 Nov 2026) | Launch: 28 Sep 2026 00:00 IST", styles["subtitle"]),
        Paragraph("M1. Data Quality Audit & Cleaning Pipeline", styles["h1"]),
        Paragraph(
            "All 340,249 raw rows in orders.csv were audited prior to metric calculation. Naive deduplication or filtering raw rows fails due to cross-system duplicates, mixed UTC/IST timestamps (converting legacy_pos UTC to IST rescues 8,904 Night-IST orders disguised as Day UTC and removes 6,825 Day-IST orders disguised as Night UTC = 15,729 midnight-window misclassifications), and refund rows stamped +6h after their parent order.",
            styles["body"],
        ),
    ])

    dq_rows = [["Issue", "Affected", "Before", "After", "Fix Applied"]]
    for _, r in dq.iterrows():
        dq_rows.append([
            Paragraph(str(r["issue"]), styles["cell"]),
            f"{int(r['rows_affected']):,}",
            f"{int(r['rows_before']):,}",
            f"{int(r['rows_after']):,}",
            Paragraph(str(r["fix_applied"]), styles["cell"]),
        ])
    story.append(styled_table(dq_rows, col_widths=[38*mm, 17*mm, 17*mm, 17*mm, 93*mm], font_size=7.1))

    story.extend([
        Paragraph("M2. Unit Economics Margin Build-Up (Since Launch: 28 Sep – 22 Nov 2026)", styles["h1"]),
        Paragraph(
            f"Per cost_sheet.json, Net Revenue = {int(cost_sheet['gross_margin_on_goods']*100)}% x (GMV - Discount) + Delivery Fee. Costs deduct Rider Cost (INR 58/order 00–03h; INR 34–42 daytime), Packaging (INR 7/order), and Night Store Cost (INR 2,300/store/night across 16 night-enabled stores x 56 nights = INR 2,060,800; all 896 store-nights had >= 1 delivered order). <b>Are night orders margin-positive? No overall (-INR 21.52/order vs +INR 97.17 day)</b>; only Bengaluru (+INR 10.58) & Mumbai (+INR 4.31) are positive under the INR 25 fee.",
            styles["body"],
        ),
    ])

    hb_rows = [["Hour Band", "Orders", "AOV", "Net Rev", "Rider", "Pkg", "Store Cost", "CM / Order"]]
    for _, r in hb.iterrows():
        hb_rows.append([
            Paragraph(str(r["hour_band"]), styles["cell"]),
            f"{int(r['orders']):,}",
            f"{r['aov']:.2f}",
            f"{r['net_revenue']:.2f}",
            f"{r['rider_cost']:.2f}",
            f"{r['packaging_cost']:.2f}",
            f"{r['night_store_cost']:.2f}",
            f"{r['cm_per_order']:+.2f}",
        ])
    story.append(styled_table(hb_rows, col_widths=[44*mm, 18*mm, 18*mm, 18*mm, 16*mm, 14*mm, 24*mm, 24*mm], font_size=7.1))
    story.append(Spacer(1, 4))

    cn_rows = [["Night City (Blended)", "Orders", "AOV", "Net Rev", "Rider", "Pkg", "Store Cost", "CM / Order"]]
    for _, r in city_n.iterrows():
        cn_rows.append([
            Paragraph(str(r["city"]), styles["cell_bold"]),
            f"{int(r['orders']):,}",
            f"{r['aov']:.2f}",
            f"{r['net_revenue']:.2f}",
            f"{r['rider_cost']:.2f}",
            f"{r['packaging_cost']:.2f}",
            f"{r['night_store_cost']:.2f}",
            f"{r['cm_per_order']:+.2f}",
        ])
    story.append(styled_table(cn_rows, col_widths=[44*mm, 18*mm, 18*mm, 18*mm, 16*mm, 14*mm, 24*mm, 24*mm], font_size=7.1))
    story.append(Spacer(1, 4))
    if (FIGS / "unit_economics_breakdown.png").exists():
        story.append(Image(str(FIGS / "unit_economics_breakdown.png"), width=174 * mm, height=56 * mm))

    story.append(PageBreak())
    story.append(Paragraph("M3. The 12 Business Questions — Answer Table & Reproducible SQL", styles["h1"]))
    story.append(Paragraph("Full queries are in sql/business_questions.sql (using v_orders_clean) and verified identically in notebooks/03_Unit_Economics.ipynb.", styles["body"]))

    q_rows = [["#", "Question", "Verified Answer", "DuckDB SQL (see sql/business_questions.sql)"]]
    for _, r in q12.iterrows():
        q_num = int(r["Q"])
        q_rows.append([
            str(q_num),
            Paragraph(str(r["Question"]), styles["cell"]),
            Paragraph(str(r["Answer"]), styles["cell_bold"]),
            Paragraph(SQL_SNIPPETS[q_num], styles["cell_mono"]),
        ])
    story.append(styled_table(q_rows, col_widths=[7*mm, 44*mm, 54*mm, 77*mm], font_size=7.1))

    story.append(PageBreak())
    story.extend([
        Paragraph("M4. Free-Delivery Experiment Readout & Novelty Decay", styles["h1"]),
        Paragraph(
            "42,000 customers were randomized 50/50 on 28 Sep 2026 (21,098 free_delivery vs 20,902 control; SRM chi2=0.91, p=0.339; pre-launch AA orders/user p=0.826). Free delivery raised total night orders/user by +14.85% (95% CI [+10.30%, +19.41%]), but failed to lift conversion (+0.35 pp, p=0.377) or AOV (+INR 0.99, p=0.707), while burning INR 24.60/order in contribution margin as lift decayed from +36.57% (Week 1) to -0.03% (Week 8).",
            styles["body"],
        ),
    ])

    exp_rows = [["Metric", "Control", "Free Del.", "Diff", "95% CI", "Rel. Change", "p-value"]]
    for _, r in exp_sum.iterrows():
        rel_str = f"{r['Rel Lift %']:+.2f}%" if r["Control"] > 0 else f"Loss x{abs(r['Free Delivery'] / r['Control']):.1f}"
        exp_rows.append([
            Paragraph(str(r["Metric"]), styles["cell"]),
            f"{r['Control']:.4f}",
            f"{r['Free Delivery']:.4f}",
            f"{r['Abs Diff']:+.4f}",
            f"[{r['CI95 Low']:+.3f}, {r['CI95 High']:+.3f}]",
            rel_str,
            f"{r['Welch p-value']:.2e}",
        ])
    story.append(styled_table(exp_rows, col_widths=[48*mm, 18*mm, 18*mm, 18*mm, 34*mm, 18*mm, 22*mm], font_size=7.1))
    story.append(Spacer(1, 5))
    if (FIGS / "experiment_novelty_decay.png").exists():
        story.append(Image(str(FIGS / "experiment_novelty_decay.png"), width=176 * mm, height=62 * mm))

    story.append(Paragraph("Weekly Novelty Decay Detail (Weeks 1–8 Since Launch)", styles["h1"]))
    wk_tbl = [["Post Week", "Control Orders", "Free Del. Orders", "Ctrl / User", "Free Del. / User", "Lift %", "95% CI (%)", "p-value"]]
    wk_df = pd.read_csv(PROC / "experiment_weekly_novelty.csv")
    for _, r in wk_df.iterrows():
        wk_tbl.append([
            f"Week {int(r['post_week'])}",
            f"{int(r['control_orders']):,}",
            f"{int(r['free_delivery_orders']):,}",
            f"{r['control_rate']:.4f}",
            f"{r['free_delivery_rate']:.4f}",
            f"{r['lift_pct']:+.2f}%",
            f"[{r['lift_ci_lo_pct']:+.1f}%, {r['lift_ci_hi_pct']:+.1f}%]",
            f"{r['p_value']:.2e}",
        ])
    story.append(styled_table(wk_tbl, col_widths=[18*mm, 22*mm, 24*mm, 20*mm, 23*mm, 18*mm, 33*mm, 22*mm], font_size=7.1))

    story.append(PageBreak())

    fc_wk = fc.groupby("forecast_week", sort=False, as_index=False).agg(
        forecast_orders=("forecast_orders", "sum"),
        lower_95=("lower_95", "sum"),
        upper_95=("upper_95", "sum"),
    )
    fc_total = fc_wk["forecast_orders"].sum()

    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    daily_night = df[df["since_launch"] & df["is_night"]].groupby("date_ist").size()
    daily_night.index = pd.to_datetime(daily_night.index)
    daily_night = daily_night.asfreq("D")
    bt_pred = ExponentialSmoothing(daily_night.iloc[:-14], trend="add", seasonal="add", seasonal_periods=7).fit(optimized=True).forecast(14)
    bt_mape = float((abs(daily_night.iloc[-14:] - bt_pred) / daily_night.iloc[-14:]).mean() * 100)

    story.append(Paragraph("Bonus Analyses: Daytime Habit Halo & 4-Week Night Demand Forecast", styles["h1"]))
    story.append(Paragraph(
        f"<b>1. Daytime Habit Halo:</b> Free night delivery caused no daytime spillover (3.4539 vs 3.4213 day orders, +0.95%, p=0.275), and night adopters' pre/post day frequency stayed flat (-0.015 orders vs +0.038 for non-night users). <b>2. 4-Week Forecast:</b> Holt-Winters additive model (14-day holdout MAPE: {bt_mape:.2f}%) forecasts {fc_total:,.0f} night orders across Weeks 17–20:",
        styles["body"],
    ))
    fc_rows = [["Forecast Horizon", "Expected Night Orders", "95% Lower Bound", "95% Upper Bound"]]
    for _, r in fc_wk.iterrows():
        fc_rows.append([str(r["forecast_week"]), f"{r['forecast_orders']:,.0f}", f"{r['lower_95']:,.0f}", f"{r['upper_95']:,.0f}"])
    story.append(styled_table(fc_rows, col_widths=[48*mm, 44*mm, 44*mm, 44*mm], font_size=7.6))
    story.append(Spacer(1, 4))
    if (FIGS / "night_demand_forecast.png").exists():
        story.append(Image(str(FIGS / "night_demand_forecast.png"), width=176 * mm, height=62 * mm))

    story.extend([
        Paragraph("M7. AI Judgment: Where AI Helped, Verification & Where It Failed", styles["h1"]),
        Paragraph("<b>• Where AI Helped:</b> Accelerated DuckDB SQL and pandas pipeline construction, non-parametric robustness checks (Mann-Whitney U), Holt-Winters forecasting, and building the interactive Streamlit dashboard + Ask-the-Data SQL assistant.", styles["bullet"]),
        Paragraph("<b>• How We Checked It:</b> Reconciled every single Q1–Q12 and experiment number across two independent engines (pandas notebooks vs DuckDB SQL), verified 1-to-1 linkage for all 10,005 refund rows, and tested 100% of dashboard filter & SQL branches via automated AppTest.", styles["bullet"]),
        Paragraph("<b>• Where AI / Naive Logic Was Wrong (and Fixed):</b> (1) <i>Refund Timestamp Shift:</i> Attributing negative REFUNDED rows using their own created_at timestamp misses all 1,357 night-order refunds (stamped +6h at 06:00–09:59 IST) and mislabels 2,946 day-order refunds as night orders; joining via parent order_id fixed Q2/Q9. (2) <i>DuckDB CSV Sniffer Bug:</i> read_csv_auto coerced created_at to TIMESTAMPTZ, breaking LIKE '%Z' checks until types={'created_at': 'VARCHAR'} was enforced. (3) <i>Shallow Deduplication:</i> drop_duplicates() catches only 1,133 exact duplicates instead of all 3,702 order_id duplicates across legacy_pos/app and city aliases.", styles["bullet"]),
    ])

    pages = [0]

    def on_page(canvas, _doc):
        pages[0] += 1

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"Verified business_analysis.pdf page count: {pages[0]}")


def main():
    dq, q12, hb, city_n, exp_sum, exp_wk, fc, df, cost_sheet = load_tables()
    styles = build_styles()
    generate_cfo_memo(styles, df)
    generate_business_report(styles, dq, q12, hb, city_n, exp_sum, fc, df, cost_sheet)
    print("Generated:", OUT / "cfo_memo.pdf", "and", OUT / "business_analysis.pdf")


if __name__ == "__main__":
    main()
