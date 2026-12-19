-- =============================================================================
-- QUERY 1: Omnichannel Funnel & Channel-ROI Executive Summary
-- =============================================================================
SELECT
    channel,
    COUNT(*) AS total_touches,
    ROUND(100.0 * SUM(delivered_flag) / COUNT(*), 2) AS delivery_rate_pct,
    ROUND(100.0 * SUM(rpc_flag) / NULLIF(SUM(delivered_flag), 0), 2) AS rpc_rate_pct,
    ROUND(100.0 * SUM(ptp_flag) / NULLIF(SUM(rpc_flag), 0), 2) AS ptp_conv_pct,
    ROUND(100.0 * SUM(ptp_kept_flag) / NULLIF(SUM(ptp_flag), 0), 2) AS kept_ptp_pct,
    ROUND(SUM(cost_inr), 2) AS total_spend_inr,
    ROUND(SUM(collected_amount), 2) AS total_recovered_inr,
    ROUND(100.0 * SUM(cost_inr) / NULLIF(SUM(collected_amount), 0), 2) AS cost_to_collect_pct,
    ROUND(SUM(collected_amount) / NULLIF(SUM(cost_inr), 0), 1) AS roi_multiple
FROM touchpoints
GROUP BY channel
ORDER BY roi_multiple DESC;


-- =============================================================================
-- QUERY 2: DPD Bucket x Channel Efficiency Matrix (Spot Early-Stage Overspend)
-- =============================================================================
WITH joined AS (
    SELECT
        b.start_dpd_bucket,
        t.channel,
        t.cost_inr,
        t.delivered_flag,
        t.rpc_flag,
        t.ptp_flag,
        t.ptp_kept_flag,
        t.collected_amount
    FROM touchpoints t
    JOIN borrowers b ON t.loan_id = b.loan_id
)
SELECT
    start_dpd_bucket,
    channel,
    COUNT(*) AS touches,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY start_dpd_bucket), 1) AS bucket_touch_share_pct,
    ROUND(100.0 * SUM(ptp_kept_flag) / COUNT(*), 2) AS end_to_end_cure_pct,
    ROUND(SUM(cost_inr), 2) AS spend_inr,
    ROUND(SUM(collected_amount), 2) AS recovered_inr,
    ROUND(100.0 * SUM(cost_inr) / NULLIF(SUM(collected_amount), 0), 2) AS cost_to_collect_pct
FROM joined
GROUP BY start_dpd_bucket, channel
ORDER BY
    CASE start_dpd_bucket
        WHEN 'Pre-due' THEN 1
        WHEN '1-30 DPD' THEN 2
        WHEN '31-60 DPD' THEN 3
        WHEN '61-90 DPD' THEN 4
        ELSE 5
    END,
    spend_inr DESC;


-- =============================================================================
-- QUERY 3: DPD Bucket Cure Rate & Forward Roll-Rate Analysis (Window Function)
-- =============================================================================
WITH bucket_outcomes AS (
    SELECT
        start_dpd_bucket,
        outcome_status,
        COUNT(*) AS account_count,
        ROUND(SUM(emi_amount), 2) AS total_emi_due,
        ROUND(SUM(amount_recovered), 2) AS total_recovered
    FROM borrowers
    GROUP BY start_dpd_bucket, outcome_status
)
SELECT
    start_dpd_bucket,
    outcome_status,
    account_count,
    ROUND(100.0 * account_count / SUM(account_count) OVER (PARTITION BY start_dpd_bucket), 2) AS transition_rate_pct,
    total_emi_due,
    total_recovered
FROM bucket_outcomes
ORDER BY
    CASE start_dpd_bucket
        WHEN 'Pre-due' THEN 1
        WHEN '1-30 DPD' THEN 2
        WHEN '31-60 DPD' THEN 3
        WHEN '61-90 DPD' THEN 4
        ELSE 5
    END,
    outcome_status;


-- =============================================================================
-- QUERY 4: Vernacular Language Mismatch Impact (Tier-2 & Tier-3 Borrowers)
-- =============================================================================
SELECT
    b.city_tier,
    CASE WHEN t.language_matched = 1 THEN 'Matched Vernacular' ELSE 'English Mismatch' END AS language_status,
    COUNT(*) AS touches,
    ROUND(100.0 * SUM(t.rpc_flag) / NULLIF(SUM(t.delivered_flag), 0), 2) AS rpc_rate_pct,
    ROUND(100.0 * SUM(t.ptp_flag) / NULLIF(SUM(t.rpc_flag), 0), 2) AS ptp_conv_pct,
    ROUND(SUM(t.collected_amount) / COUNT(*), 2) AS avg_recovery_per_touch_inr
FROM touchpoints t
JOIN borrowers b ON t.loan_id = b.loan_id
WHERE b.preferred_language != 'English'
  AND b.city_tier IN ('Tier-2', 'Tier-3')
GROUP BY b.city_tier, t.language_matched
ORDER BY b.city_tier, t.language_matched DESC;


-- =============================================================================
-- QUERY 5: Broken-PTP Leakage Analysis (With vs. Without T-24h Reminder)
-- =============================================================================
SELECT
    b.start_dpd_bucket,
    CASE WHEN t.ptp_reminder_sent = 1 THEN 'T-24h Reminder Sent' ELSE 'No Reminder' END AS reminder_group,
    COUNT(*) AS total_ptps,
    SUM(t.ptp_kept_flag) AS kept_ptps,
    ROUND(100.0 * SUM(t.ptp_kept_flag) / COUNT(*), 2) AS kept_ptp_rate_pct,
    ROUND(100.0 * (COUNT(*) - SUM(t.ptp_kept_flag)) / COUNT(*), 2) AS broken_ptp_rate_pct
FROM touchpoints t
JOIN borrowers b ON t.loan_id = b.loan_id
WHERE t.ptp_flag = 1
GROUP BY b.start_dpd_bucket, t.ptp_reminder_sent
ORDER BY
    CASE b.start_dpd_bucket
        WHEN 'Pre-due' THEN 1
        WHEN '1-30 DPD' THEN 2
        WHEN '31-60 DPD' THEN 3
        WHEN '61-90 DPD' THEN 4
        ELSE 5
    END,
    t.ptp_reminder_sent DESC;


-- =============================================================================
-- QUERY 6: RBI Fair Practices Guardrail Audit (Outside 8:00 AM - 7:00 PM Window)
-- =============================================================================
SELECT
    channel,
    COUNT(*) AS total_touches,
    SUM(rbi_hour_breach) AS off_hour_breaches,
    ROUND(100.0 * SUM(rbi_hour_breach) / COUNT(*), 2) AS breach_rate_pct
FROM touchpoints
GROUP BY channel
HAVING SUM(rbi_hour_breach) > 0
ORDER BY off_hour_breaches DESC;