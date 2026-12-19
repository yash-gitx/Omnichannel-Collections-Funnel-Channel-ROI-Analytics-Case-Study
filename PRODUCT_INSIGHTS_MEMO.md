# Product Insights Memo: Optimizing Omnichannel Collections Efficiency & Cost-to-Collect

**Scope:** 90-Day Omnichannel Collections Audit (5,000 Accounts | 4 Loan Products | 7 Channels)

---

## 1. Executive Summary
An end-to-end funnel analysis across 5,000 pre-due and delinquent borrower accounts reveals that lenders are leaving **20–30% of early-stage recovery efficiency on the table**—not because borrowers refuse to pay, but due to **misaligned channel orchestration, vernacular friction, and post-PTP follow-up leakage**.

Three low-to-medium effort platform upgrades—**(1) Automated T-24h PTP Reminders + Hard RBI Send-Time Guardrails**, **(2) Digital-First 1–30 DPD Routing**, and **(3) Vernacular & Salaried-Window Smart Scheduling**—can cut early-bucket Cost-to-Collect by **35–45%**, lift Tier-2/3 Right Party Contact (RPC) by **~20 pp**, and eliminate off-hour regulatory compliance leaks.

---

## 2. Key Diagnostic Findings

### Finding A: Early-Bucket Telecalling Overspend (1–30 DPD)
* **Observation:** Human telecalling (₹22/touch) accounts for ~28% of outreach volume in 1–30 DPD, driving the majority of early-bucket operating spend.
* **Diagnosis:** WhatsApp messages embedded with one-tap UPI payment links (₹0.85/touch) achieve nearly identical Promise-to-Pay (PTP) and cure conversion in 1–30 DPD at **1/25th the unit cost**.
* **Implication:** Lenders are paying human-agent rates to collect low-friction, willing-to-pay borrowers who self-cure via digital nudges.

### Finding B: Vernacular Language Drop-Off in Tier-2 & Tier-3 Markets
* **Observation:** Over **55% of digital touchpoints** sent to non-English-preferring borrowers in Tier-2 and Tier-3 cities default to English templates.
* **Diagnosis:** Mismatched templates cause a **~40% relative drop in Right Party Contact (RPC)** and a sharp decline in PTP conversion compared to vernacular-matched outreach (Hindi, Marathi, Tamil, Telugu, Kannada).
* **Implication:** Poor language-attribute ingestion during loan onboarding directly inflates downstream telecalling and field-visit volume.

### Finding C: Broken-PTP Leakage in 31–60 DPD
* **Observation:** Borrowers in 31–60 DPD who verbally or digitally commit to a Promise-to-Pay break their promise **~57% of the time** when no follow-up nudge is sent.
* **Diagnosis:** In cohorts receiving an automated T-24h WhatsApp/SMS reminder with a pre-filled UPI link, Kept-PTP jumps from **~43% to ~71%** (+28 percentage points).
* **Implication:** Commitment decay—not intent—is driving avoidable roll-forward into 61–90 DPD.

### Finding D: Contact-Window & RBI Compliance Leakage
* **Observation:** Salaried borrowers exhibit peak RPC between **5:00 PM and 7:00 PM** and lowest pickup between **11:00 AM and 3:00 PM**. Simultaneously, **~1.8% of automated digital/voice retries** fire outside the RBI-mandated **08:00 AM – 07:00 PM** window (primarily queued retries spilling past 7:00 PM).
* **Implication:** Even a 1–2% off-hour breach rate creates serious reputational and regulatory risk for bank and NBFC clients.

---

## 3. Prioritized Product Recommendations (RICE)

| Priority | Feature / Product Change | Reach | Impact | Confidence | Effort | RICE |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **P0** | **Automated T-24h / T-2h PTP Nudge + Hard RBI 19:00 Queue Cutoff** | High (All PTPs + Retries) | High (+20–25 pp Kept-PTP; 0% breaches) | 90% | 1.5 wks | **91** |
| **P1** | **Digital-First 1–30 DPD Playbook (WhatsApp + UPI before Telecall)** | High (34% of book) | High (-35–45% early-bucket OpEx) | 85% | 3.0 wks | **84** |
| **P2** | **Auto-Vernacular Template Mapping & Salaried Evening Scheduler** | Medium-High (Tier-2/3) | High (+18–22% RPC lift) | 80% | 2.0 wks | **78** |

### Recommendation Details & Guardrails
1. **P0 — PTP Commitment Protector & RBI Cutoff Guardrail:**
   * Auto-schedule a WhatsApp + SMS payment link at `PTP_Date - 24h` and `PTP_Date - 2h` if payment webhook has not cleared.
   * Enforce a hard platform-level kill-switch pausing all retry queues at **18:55 IST** and resuming at **08:05 IST** the next morning.
2. **P1 — Digital-First 1–30 DPD Routing Engine:**
   * Gate human telecalling behind two automated digital attempts (WhatsApp UPI Link -> AI Voicebot) during Days 1–15 DPD. Escalate to Telecalling only for non-responders or high-ticket EMIs (greater than ₹15,000).
   * *Trade-off:* Monitor 1–30 -> 31–60 DPD roll rate closely so OpEx savings never come at the expense of cure rate.
3. **P2 — Vernacular Fallback & Time-Slot Optimizer:**
   * Infer preferred language from KYC/pin-code/prior call disposition when lender CRM data defaults to English, and prioritize 17:00–18:50 IST slots for salaried borrowers.

---

## 4. Rollout & Measurement Plan
* **Pilot Design:** Run a 30-day **50/50 randomized A/B test** on one mid-sized NBFC's 1–30 and 31–60 DPD books (~10,000 accounts per arm).
* **Primary Success Metrics:** Kept-PTP Rate (+15 pp target), Cost-to-Collect % (-25% target in 1–30 DPD), Net Recovery Rate (non-inferiority or positive lift).
* **Guardrail Metrics:** RBI off-hour breaches (strictly 0%), Borrower opt-out/complaint rate (less than 0.5%), and 31–60 DPD forward roll rate (no degradation).