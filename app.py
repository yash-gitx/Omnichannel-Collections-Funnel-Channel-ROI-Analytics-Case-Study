import os
import sqlite3
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


st.set_page_config(
    page_title="Credgenics | Omnichannel Collections Funnel & Channel-ROI",
    page_icon="📊",
    layout="wide",
)

# Constants previously imported from generate_data.py
DPD_BUCKETS = ["Pre-due", "1-30 DPD", "31-60 DPD", "61-90 DPD", "90+ NPA"]

CHANNEL_COSTS = {
    "Email": 0.10,
    "SMS": 0.25,
    "WhatsApp": 0.85,
    "IVR": 1.50,
    "AI Voicebot": 4.50,
    "Telecalling": 22.00,
    "Field Visit": 350.00,
}

# Paths relative to app.py (safe for local Windows & Streamlit Cloud)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "collections.db")
BORROWERS_CSV = os.path.join(DATA_DIR, "borrowers.csv")
TOUCHPOINTS_CSV = os.path.join(DATA_DIR, "touchpoints.csv")

# Subtle custom styling for clean SaaS metric cards
st.markdown(
    """
    <style>
    .metric-card {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 14px 16px;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading collections dataset from data/ folder...")
def load_data():
    """Load directly from data/collections.db, or fall back to CSVs in data/."""
    if os.path.exists(DB_PATH):
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        try:
            borrowers = pd.read_sql_query("SELECT * FROM borrowers", conn)
            touchpoints = pd.read_sql_query("SELECT * FROM touchpoints", conn)
        finally:
            conn.close()
        return borrowers, touchpoints, "SQLite (data/collections.db)"

    if os.path.exists(BORROWERS_CSV) and os.path.exists(TOUCHPOINTS_CSV):
        borrowers = pd.read_csv(BORROWERS_CSV)
        touchpoints = pd.read_csv(TOUCHPOINTS_CSV)
        return borrowers, touchpoints, "CSV (data/borrowers.csv & data/touchpoints.csv)"

    return None, None, None


def run_readonly_sql(query: str, borrowers_df: pd.DataFrame, touchpoints_df: pd.DataFrame) -> pd.DataFrame:
    """Execute read-only SQL against data/collections.db, or in-memory SQLite if loaded from CSVs."""
    if os.path.exists(DB_PATH):
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        try:
            return pd.read_sql_query(query, conn)
        finally:
            conn.close()

    conn = sqlite3.connect(":memory:")
    try:
        borrowers_df.to_sql("borrowers", conn, index=False)
        touchpoints_df.to_sql("touchpoints", conn, index=False)
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()


borrowers_df, touchpoints_df, data_source = load_data()

if borrowers_df is None or touchpoints_df is None:
    st.error(
        "Dataset not found in the `data/` folder. Please place either `data/collections.db` "
        "or both `data/borrowers.csv` and `data/touchpoints.csv` inside the `data/` directory."
    )
    st.stop()

# Merge borrower attributes onto touchpoints for cross-filtering
merged_df = touchpoints_df.merge(
    borrowers_df[
        [
            "loan_id",
            "lender_type",
            "product_type",
            "city_tier",
            "preferred_language",
            "employment_type",
            "start_dpd_bucket",
            "emi_amount",
        ]
    ],
    on="loan_id",
    how="left",
)

# =============================================================================
# SIDEBAR FILTERS
# =============================================================================
st.sidebar.title("Collections Filters")
st.sidebar.caption(f"Source: {data_source}")

sel_lenders = st.sidebar.multiselect(
    "Lender Type",
    options=sorted(borrowers_df["lender_type"].unique()),
    default=sorted(borrowers_df["lender_type"].unique()),
)
sel_products = st.sidebar.multiselect(
    "Loan Product",
    options=sorted(borrowers_df["product_type"].unique()),
    default=sorted(borrowers_df["product_type"].unique()),
)
sel_dpd = st.sidebar.multiselect(
    "Start DPD Bucket",
    options=DPD_BUCKETS,
    default=DPD_BUCKETS,
)
sel_tiers = st.sidebar.multiselect(
    "City Tier",
    options=["Tier-1", "Tier-2", "Tier-3"],
    default=["Tier-1", "Tier-2", "Tier-3"],
)
sel_channels = st.sidebar.multiselect(
    "Outreach Channel",
    options=list(CHANNEL_COSTS.keys()),
    default=list(CHANNEL_COSTS.keys()),
)

f_borrowers = borrowers_df[
    (borrowers_df["lender_type"].isin(sel_lenders))
    & (borrowers_df["product_type"].isin(sel_products))
    & (borrowers_df["start_dpd_bucket"].isin(sel_dpd))
    & (borrowers_df["city_tier"].isin(sel_tiers))
]

f_tp = merged_df[
    (merged_df["loan_id"].isin(f_borrowers["loan_id"]))
    & (merged_df["channel"].isin(sel_channels))
]

# =============================================================================
# HEADER
# =============================================================================
st.title("Omnichannel Collections Funnel & Channel-ROI Analytics")
st.caption(
    "Product Analytics Case Study modeled on Indian Bank / NBFC Debt Collections SaaS (Credgenics) | "
    f"{len(borrowers_df):,} Borrower Accounts | 90-Day Resolution Cycle"
)

if f_borrowers.empty or f_tp.empty:
    st.warning("No records match the current filter selection. Please adjust the sidebar filters.")
    st.stop()

# =============================================================================
# EXECUTIVE KPI ROW
# =============================================================================
total_due = f_borrowers["emi_amount"].sum()
total_recovered = f_tp["collected_amount"].sum()
total_spend = f_tp["cost_inr"].sum()
ctc_pct = (total_spend / total_recovered * 100) if total_recovered > 0 else 0.0
recovery_rate = (total_recovered / total_due * 100) if total_due > 0 else 0.0
rpc_rate = (f_tp["rpc_flag"].sum() / max(f_tp["delivered_flag"].sum(), 1)) * 100
kept_ptp_rate = (f_tp["ptp_kept_flag"].sum() / max(f_tp["ptp_flag"].sum(), 1)) * 100
rbi_breaches = int(f_tp["rbi_hour_breach"].sum())

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("EMI Recovered", f"₹{total_recovered/1e5:,.1f} L", f"{recovery_rate:.1f}% of due")
c2.metric("Outreach Spend", f"₹{total_spend/1e5:,.2f} L", f"{len(f_tp):,} touches")
c3.metric("Cost-to-Collect", f"{ctc_pct:.2f}%", "Target: < 3.0%", delta_color="inverse")
c4.metric("RPC Rate", f"{rpc_rate:.1f}%", "Delivered -> Contacted")
c5.metric("Kept-PTP Rate", f"{kept_ptp_rate:.1f}%", "Promise -> Paid")
c6.metric("RBI Hour Breaches", f"{rbi_breaches:,}", "Outside 8AM-7PM", delta_color="inverse")

st.divider()

# =============================================================================
# TABS
# =============================================================================
tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        "1. Collections Funnel",
        "2. Channel ROI & Simulator",
        "3. Diagnostic Deep-Dives",
        "4. DPD Roll Rates & Compliance",
        "5. PM Memo & SQL Explorer",
    ]
)

# -----------------------------------------------------------------------------
# TAB 1: COLLECTIONS FUNNEL
# -----------------------------------------------------------------------------
with tab1:
    col_l, col_r = st.columns([1.05, 1.2])

    with col_l:
        st.subheader("End-to-End Omnichannel Funnel")
        funnel_stages = [
            "Total Touches",
            "Delivered",
            "Right Party Contact (RPC)",
            "Promise to Pay (PTP)",
            "Kept PTP (Collected)",
        ]
        funnel_vals = [
            len(f_tp),
            int(f_tp["delivered_flag"].sum()),
            int(f_tp["rpc_flag"].sum()),
            int(f_tp["ptp_flag"].sum()),
            int(f_tp["ptp_kept_flag"].sum()),
        ]
        fig_funnel = go.Figure(
            go.Funnel(
                y=funnel_stages,
                x=funnel_vals,
                textinfo="value+percent previous",
                marker={"color": ["#1e3a8a", "#1d4ed8", "#2563eb", "#0d9488", "#10b981"]},
            )
        )
        fig_funnel.update_layout(height=400, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_funnel, use_container_width=True)

    with col_r:
        st.subheader("Recovery & Cost-to-Collect by DPD Bucket")
        dpd_summary = (
            f_tp.groupby("start_dpd_bucket", as_index=False)
            .agg(
                touches=("touch_id", "count"),
                spend=("cost_inr", "sum"),
                recovered=("collected_amount", "sum"),
                kept_ptp=("ptp_kept_flag", "sum"),
                ptps=("ptp_flag", "sum"),
            )
        )
        dpd_summary["start_dpd_bucket"] = pd.Categorical(
            dpd_summary["start_dpd_bucket"], categories=DPD_BUCKETS, ordered=True
        )
        dpd_summary = dpd_summary.sort_values("start_dpd_bucket")
        dpd_summary["ctc_pct"] = (dpd_summary["spend"] / dpd_summary["recovered"].replace(0, np.nan)) * 100

        fig_dpd = go.Figure()
        fig_dpd.add_trace(
            go.Bar(
                x=dpd_summary["start_dpd_bucket"],
                y=dpd_summary["recovered"] / 1e5,
                name="Recovered (₹ Lakhs)",
                marker_color="#2563eb",
                yaxis="y1",
            )
        )
        fig_dpd.add_trace(
            go.Scatter(
                x=dpd_summary["start_dpd_bucket"],
                y=dpd_summary["ctc_pct"],
                name="Cost-to-Collect (%)",
                mode="lines+markers+text",
                text=[f"{v:.1f}%" for v in dpd_summary["ctc_pct"].fillna(0)],
                textposition="top center",
                line=dict(color="#ef4444", width=3),
                yaxis="y2",
            )
        )
        fig_dpd.update_layout(
            height=400,
            margin=dict(l=10, r=10, t=20, b=10),
            yaxis=dict(title="Recovered (₹ Lakhs)"),
            yaxis2=dict(title="Cost-to-Collect (%)", overlaying="y", side="right"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_dpd, use_container_width=True)

    st.subheader("Channel Funnel Scorecard")
    ch_table = (
        f_tp.groupby("channel", as_index=False)
        .agg(
            Touches=("touch_id", "count"),
            Delivered=("delivered_flag", "sum"),
            RPC=("rpc_flag", "sum"),
            PTP=("ptp_flag", "sum"),
            Kept_PTP=("ptp_kept_flag", "sum"),
            Spend_INR=("cost_inr", "sum"),
            Recovered_INR=("collected_amount", "sum"),
        )
    )
    ch_table["RPC %"] = (ch_table["RPC"] / ch_table["Delivered"].replace(0, np.nan) * 100).round(1)
    ch_table["PTP Conv %"] = (ch_table["PTP"] / ch_table["RPC"].replace(0, np.nan) * 100).round(1)
    ch_table["Kept-PTP %"] = (ch_table["Kept_PTP"] / ch_table["PTP"].replace(0, np.nan) * 100).round(1)
    ch_table["Cost-to-Collect %"] = (ch_table["Spend_INR"] / ch_table["Recovered_INR"].replace(0, np.nan) * 100).round(2)
    ch_table["ROI (x)"] = (ch_table["Recovered_INR"] / ch_table["Spend_INR"].replace(0, np.nan)).round(1)

    display_cols = [
        "channel",
        "Touches",
        "RPC %",
        "PTP Conv %",
        "Kept-PTP %",
        "Spend_INR",
        "Recovered_INR",
        "Cost-to-Collect %",
        "ROI (x)",
    ]
    st.dataframe(ch_table[display_cols].sort_values("ROI (x)", ascending=False), use_container_width=True, hide_index=True)

# -----------------------------------------------------------------------------
# TAB 2: CHANNEL ROI & WHAT-IF SIMULATOR
# -----------------------------------------------------------------------------
with tab2:
    st.subheader("Channel Cost-to-Collect Heatmap Across DPD Buckets")
    hm_data = (
        f_tp.groupby(["start_dpd_bucket", "channel"], as_index=False)
        .agg(spend=("cost_inr", "sum"), recovered=("collected_amount", "sum"), touches=("touch_id", "count"))
    )
    hm_data["ctc_pct"] = (hm_data["spend"] / hm_data["recovered"].replace(0, np.nan) * 100).round(2)
    hm_pivot = hm_data.pivot(index="start_dpd_bucket", columns="channel", values="ctc_pct")
    hm_pivot = hm_pivot.reindex([b for b in DPD_BUCKETS if b in hm_pivot.index])

    fig_hm = px.imshow(
        hm_pivot,
        text_auto=".2f",
        color_continuous_scale="RdYlGn_r",
        aspect="auto",
        labels=dict(x="Channel", y="DPD Bucket", color="Cost-to-Collect (%)"),
    )
    fig_hm.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_hm, use_container_width=True)

    st.divider()
    st.subheader("PM What-If Simulator: Digital-First Shift in 1–30 DPD")
    st.markdown(
        "In **1–30 DPD**, human **Telecalling (₹22/touch)** absorbs a disproportionate share of spend despite "
        "**WhatsApp + UPI Link (₹0.85/touch)** delivering comparable cure rates. Model the impact of migrating "
        "early-stage telecalling volume to WhatsApp self-serve:"
    )

    dpd_1_30 = merged_df[merged_df["start_dpd_bucket"] == "1-30 DPD"]
    tc_1_30 = dpd_1_30[dpd_1_30["channel"] == "Telecalling"]
    wa_1_30 = dpd_1_30[(dpd_1_30["channel"] == "WhatsApp") & (dpd_1_30["has_upi_link"] == 1)]

    shift_pct = st.slider(
        "Percentage of 1–30 DPD Telecalling touches shifted to WhatsApp + UPI Link",
        min_value=0,
        max_value=80,
        value=50,
        step=5,
        format="%d%%",
    )

    tc_touches = len(tc_1_30)
    shifted_touches = int(tc_touches * (shift_pct / 100.0))
    tc_rec_per_touch = tc_1_30["collected_amount"].mean() if len(tc_1_30) > 0 else 0
    wa_rec_per_touch = wa_1_30["collected_amount"].mean() if len(wa_1_30) > 0 else 0

    direct_cost_savings = shifted_touches * (CHANNEL_COSTS["Telecalling"] - CHANNEL_COSTS["WhatsApp"])
    recovery_delta = shifted_touches * (wa_rec_per_touch - tc_rec_per_touch)
    annualized_savings = direct_cost_savings * 4  # 90-day cycle -> annualized

    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Touches Migrated", f"{shifted_touches:,}", f"Out of {tc_touches:,} Telecalls")
    s2.metric("90-Day OpEx Saved", f"₹{direct_cost_savings:,.0f}", "₹21.15 saved/touch")
    s3.metric("Recovery Delta", f"₹{recovery_delta:,.0f}", "WhatsApp UPI vs. Telecall")
    s4.metric("Annualized Cost Savings", f"₹{annualized_savings/1e5:,.2f} L", "Per 5,000-loan book")

# -----------------------------------------------------------------------------
# TAB 3: DIAGNOSTIC DEEP-DIVES
# -----------------------------------------------------------------------------
with tab3:
    d_col1, d_col2 = st.columns(2)

    with d_col1:
        st.subheader("1. Vernacular Mismatch in Tier-2 & Tier-3")
        vern_df = f_tp[(f_tp["preferred_language"] != "English") & (f_tp["city_tier"].isin(["Tier-2", "Tier-3"]))].copy()
        if not vern_df.empty:
            vern_df["Language Status"] = np.where(
                vern_df["language_matched"] == 1, "Matched Vernacular", "English Mismatch"
            )
            vern_agg = (
                vern_df.groupby(["city_tier", "Language Status"], as_index=False)
                .agg(
                    delivered=("delivered_flag", "sum"),
                    rpc=("rpc_flag", "sum"),
                    ptp=("ptp_flag", "sum"),
                    recovered=("collected_amount", "sum"),
                    touches=("touch_id", "count"),
                )
            )
            vern_agg["RPC Rate (%)"] = (vern_agg["rpc"] / vern_agg["delivered"].replace(0, np.nan) * 100).round(1)
            fig_vern = px.bar(
                vern_agg,
                x="city_tier",
                y="RPC Rate (%)",
                color="Language Status",
                barmode="group",
                text_auto=".1f",
                color_discrete_map={"Matched Vernacular": "#10b981", "English Mismatch": "#ef4444"},
            )
            fig_vern.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig_vern, use_container_width=True)
            st.info(
                "Insight: Over half of non-English Tier-2/3 digital outreach defaults to English templates, "
                "cutting Right Party Contact (RPC) nearly in half."
            )
        else:
            st.info("Select Tier-2 or Tier-3 in the sidebar to view vernacular diagnostics.")

    with d_col2:
        st.subheader("2. Broken-PTP Leakage (Reminder Impact)")
        ptp_df = f_tp[f_tp["ptp_flag"] == 1].copy()
        if not ptp_df.empty:
            ptp_df["Reminder Group"] = np.where(
                ptp_df["ptp_reminder_sent"] == 1, "T-24h Reminder Sent", "No Reminder"
            )
            ptp_agg = (
                ptp_df.groupby(["start_dpd_bucket", "Reminder Group"], as_index=False)
                .agg(ptps=("ptp_flag", "sum"), kept=("ptp_kept_flag", "sum"))
            )
            ptp_agg["Kept-PTP Rate (%)"] = (ptp_agg["kept"] / ptp_agg["ptps"] * 100).round(1)
            ptp_agg["start_dpd_bucket"] = pd.Categorical(
                ptp_agg["start_dpd_bucket"], categories=DPD_BUCKETS, ordered=True
            )
            ptp_agg = ptp_agg.sort_values("start_dpd_bucket")

            fig_ptp = px.bar(
                ptp_agg,
                x="start_dpd_bucket",
                y="Kept-PTP Rate (%)",
                color="Reminder Group",
                barmode="group",
                text_auto=".1f",
                color_discrete_map={"T-24h Reminder Sent": "#2563eb", "No Reminder": "#f59e0b"},
            )
            fig_ptp.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig_ptp, use_container_width=True)
            st.info(
                "Insight: In 31–60 DPD, automating a T-24h WhatsApp/SMS payment-link nudge lifts Kept-PTP "
                "from ~43% to ~71%—plugging the single biggest post-commitment leak."
            )

    st.subheader("3. Contact Timing Optimization: RPC Rate by Hour & Employment Type")
    hour_df = (
        f_tp[(f_tp["touch_hour"] >= 8) & (f_tp["touch_hour"] <= 18)]
        .groupby(["touch_hour", "employment_type"], as_index=False)
        .agg(delivered=("delivered_flag", "sum"), rpc=("rpc_flag", "sum"))
    )
    hour_df["RPC Rate (%)"] = (hour_df["rpc"] / hour_df["delivered"].replace(0, np.nan) * 100).round(1)
    fig_hour = px.line(
        hour_df,
        x="touch_hour",
        y="RPC Rate (%)",
        color="employment_type",
        markers=True,
        labels={"touch_hour": "Hour of Day (24h IST)"},
    )
    fig_hour.update_layout(height=320, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_hour, use_container_width=True)

# -----------------------------------------------------------------------------
# TAB 4: DPD ROLL RATES & COMPLIANCE
# -----------------------------------------------------------------------------
with tab4:
    r_col1, r_col2 = st.columns([1.3, 1.0])

    with r_col1:
        st.subheader("Borrower Outcome & Roll-Rate Distribution")
        roll_df = (
            f_borrowers.groupby(["start_dpd_bucket", "outcome_status"], as_index=False)
            .agg(accounts=("loan_id", "count"))
        )
        roll_df["bucket_total"] = roll_df.groupby("start_dpd_bucket")["accounts"].transform("sum")
        roll_df["Share (%)"] = (roll_df["accounts"] / roll_df["bucket_total"] * 100).round(1)
        roll_df["start_dpd_bucket"] = pd.Categorical(
            roll_df["start_dpd_bucket"], categories=DPD_BUCKETS, ordered=True
        )
        roll_df = roll_df.sort_values("start_dpd_bucket")

        fig_roll = px.bar(
            roll_df,
            x="start_dpd_bucket",
            y="Share (%)",
            color="outcome_status",
            barmode="stack",
            text_auto=".1f",
            color_discrete_map={
                "Cured": "#10b981",
                "Stabilized": "#3b82f6",
                "Rolled Forward": "#f97316",
                "Stayed NPA": "#dc2626",
            },
        )
        fig_roll.update_layout(height=380, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_roll, use_container_width=True)

    with r_col2:
        st.subheader("RBI Fair Practices Guardrail Audit")
        st.caption("RBI Guidelines prohibit borrower outreach before 8:00 AM or after 7:00 PM.")
        breach_df = (
            f_tp.groupby("channel", as_index=False)
            .agg(total_touches=("touch_id", "count"), breaches=("rbi_hour_breach", "sum"))
        )
        breach_df["Breach Rate (%)"] = (breach_df["breaches"] / breach_df["total_touches"] * 100).round(2)
        breach_df = breach_df[breach_df["breaches"] > 0].sort_values("breaches", ascending=False)

        if not breach_df.empty:
            fig_breach = px.bar(
                breach_df,
                x="channel",
                y="breaches",
                text="Breach Rate (%)",
                color_discrete_sequence=["#dc2626"],
                labels={"breaches": "Off-Hour Touches"},
            )
            fig_breach.update_layout(height=300, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig_breach, use_container_width=True)
            st.warning(
                f"Detected {int(breach_df['breaches'].sum())} automated outreach touches outside the "
                "RBI 08:00–19:00 window (mostly queued retries firing after 19:00). Requires a hard platform-level send-time cutoff."
            )
        else:
            st.success("Zero RBI contact-hour breaches in the current filtered slice.")

# -----------------------------------------------------------------------------
# TAB 5: PM MEMO & LIVE SQL EXPLORER
# -----------------------------------------------------------------------------
with tab5:
    st.subheader("Prioritized Product Recommendations (RICE Framework)")
    recs = pd.DataFrame(
        [
            {
                "Initiative": "1. Digital-First 1–30 DPD Routing Engine (WhatsApp + UPI Link)",
                "Target Bottleneck": "28% Telecalling overspend in early buckets",
                "Expected Impact": "Cut 1–30 DPD OpEx by 35–45% while holding/lifting cure rate",
                "RICE Score": 84,
                "Effort": "3 Weeks",
            },
            {
                "Initiative": "2. Auto-Vernacular Template Routing + Salaried Evening Slot Scheduler",
                "Target Bottleneck": "56% English template mismatch in Tier-2/3; mid-day drop-off",
                "Expected Impact": "+18–22% RPC lift in non-English cohorts",
                "RICE Score": 78,
                "Effort": "2 Weeks",
            },
            {
                "Initiative": "3. Automated T-24h / T-2h PTP Reminder & RBI Send-Time Guardrail",
                "Target Bottleneck": "57% broken PTPs in 31–60 DPD + ~2% off-hour retry leaks",
                "Expected Impact": "+20–25 pp Kept-PTP lift & 0% RBI contact-hour violations",
                "RICE Score": 91,
                "Effort": "1.5 Weeks",
            },
        ]
    )
    st.dataframe(recs.sort_values("RICE Score", ascending=False), use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Live SQL Explorer")
    preset_queries = {
        "Channel Funnel & ROI Summary": """
SELECT
    channel,
    COUNT(*) AS touches,
    ROUND(100.0 * SUM(rpc_flag) / NULLIF(SUM(delivered_flag), 0), 1) AS rpc_pct,
    ROUND(100.0 * SUM(ptp_kept_flag) / NULLIF(SUM(ptp_flag), 0), 1) AS kept_ptp_pct,
    ROUND(SUM(cost_inr), 0) AS spend_inr,
    ROUND(SUM(collected_amount), 0) AS recovered_inr,
    ROUND(100.0 * SUM(cost_inr) / NULLIF(SUM(collected_amount), 0), 2) AS cost_to_collect_pct
FROM touchpoints
GROUP BY channel
ORDER BY cost_to_collect_pct ASC;
        """.strip(),
        "Broken-PTP Leakage by DPD Bucket": """
SELECT
    b.start_dpd_bucket,
    CASE WHEN t.ptp_reminder_sent = 1 THEN 'Reminder Sent' ELSE 'No Reminder' END AS reminder_status,
    COUNT(*) AS total_ptps,
    ROUND(100.0 * SUM(t.ptp_kept_flag) / COUNT(*), 1) AS kept_ptp_pct
FROM touchpoints t
JOIN borrowers b ON t.loan_id = b.loan_id
WHERE t.ptp_flag = 1
GROUP BY b.start_dpd_bucket, t.ptp_reminder_sent
ORDER BY b.start_dpd_bucket, t.ptp_reminder_sent DESC;
        """.strip(),
        "RBI Off-Hour Compliance Breaches": """
SELECT
    channel,
    touch_hour,
    COUNT(*) AS breach_count
FROM touchpoints
WHERE rbi_hour_breach = 1
GROUP BY channel, touch_hour
ORDER BY breach_count DESC;
        """.strip(),
    }

    selected_q = st.selectbox("Choose a preset analytical query:", list(preset_queries.keys()))
    sql_input = st.text_area("SQL Query", value=preset_queries[selected_q], height=170)

    if st.button("Run SQL Query", type="primary"):
        clean_sql = sql_input.strip().lower()
        if clean_sql.startswith("select") or clean_sql.startswith("with"):
            try:
                res_df = run_readonly_sql(sql_input, borrowers_df, touchpoints_df)
                st.dataframe(res_df, use_container_width=True, hide_index=True)
            except Exception as e:
                st.error(f"SQL Error: {e}")
        else:
            st.error("Read-only explorer: only SELECT / WITH queries are permitted.")