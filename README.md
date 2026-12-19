# Omnichannel Collections Funnel & Channel-ROI Analytics Case Study

## Key Business Questions Answered
1. Where do lenders lose recoveries across the omnichannel funnel (Touch -> Delivered -> RPC -> PTP -> Kept-PTP)?
2. Which channels waste operating budget in early DPD buckets, and what is the ₹ impact of a Digital-First shift?
3. How much recovery is lost to Tier-2/3 vernacular language mismatch and unreminded broken PTPs?
4. Are automated retry queues violating RBI Fair Practices contact-hour norms (8:00 AM – 7:00 PM)?

## Tech Stack
* **Data Simulation & ETL:** Python (`pandas`, `numpy`), SQLite (`collections.db`) + CSV exports for Power BI
* **Analytics Layer:** SQL (CTEs, Window Functions, Funnel & Roll-Rate queries in `queries.sql`)
* **Interactive App:** Streamlit + Plotly (5-tab dashboard, What-If ROI Simulator, live SQL runner)
* **Product Deliverable:** 2-Page RICE-Prioritized PM Insights Memo (`PRODUCT_INSIGHTS_MEMO.md`)
