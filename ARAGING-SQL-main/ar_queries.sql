-- ============================================================
-- ar_queries.sql
-- Accounts Receivable Aging Analysis Queries
-- Compatible with SQLite and MySQL
-- ============================================================

-- ── 1. All outstanding invoices with days overdue ───────────
SELECT
    invoice_id,
    customer_name,
    invoice_date,
    due_date,
    amount,
    CAST(JULIANDAY('now') - JULIANDAY(due_date) AS INTEGER) AS days_overdue
FROM invoices
WHERE status = 'Outstanding'
ORDER BY days_overdue DESC;


-- ── 2. AR Aging Buckets (standard 4-bucket analysis) ────────
SELECT
    customer_name,
    SUM(CASE WHEN JULIANDAY('now') - JULIANDAY(due_date) <= 0       THEN amount ELSE 0 END) AS "Current (Not Due)",
    SUM(CASE WHEN JULIANDAY('now') - JULIANDAY(due_date) BETWEEN 1  AND 30  THEN amount ELSE 0 END) AS "1-30 Days",
    SUM(CASE WHEN JULIANDAY('now') - JULIANDAY(due_date) BETWEEN 31 AND 60  THEN amount ELSE 0 END) AS "31-60 Days",
    SUM(CASE WHEN JULIANDAY('now') - JULIANDAY(due_date) BETWEEN 61 AND 90  THEN amount ELSE 0 END) AS "61-90 Days",
    SUM(CASE WHEN JULIANDAY('now') - JULIANDAY(due_date) > 90               THEN amount ELSE 0 END) AS "90+ Days",
    SUM(amount) AS "Total Outstanding"
FROM invoices
WHERE status = 'Outstanding'
GROUP BY customer_name
ORDER BY "Total Outstanding" DESC;


-- ── 3. Days Sales Outstanding (DSO) per customer ────────────
-- DSO = (Outstanding AR / Total Revenue) * Days in Period
SELECT
    customer_name,
    ROUND(SUM(CASE WHEN status='Outstanding' THEN amount ELSE 0 END), 2) AS outstanding_ar,
    ROUND(SUM(amount), 2) AS total_invoiced,
    ROUND(
        (SUM(CASE WHEN status='Outstanding' THEN amount ELSE 0 END) / SUM(amount)) * 180,
    1) AS dso_days
FROM invoices
GROUP BY customer_name
ORDER BY dso_days DESC;


-- ── 4. Collection Efficiency Rate ───────────────────────────
SELECT
    customer_name,
    COUNT(*) AS total_invoices,
    SUM(CASE WHEN status = 'Paid' THEN 1 ELSE 0 END) AS paid_count,
    ROUND(
        100.0 * SUM(CASE WHEN status = 'Paid' THEN 1 ELSE 0 END) / COUNT(*),
    1) AS collection_rate_pct
FROM invoices
GROUP BY customer_name
ORDER BY collection_rate_pct ASC;


-- ── 5. Monthly invoice volume and revenue trend ──────────────
SELECT
    STRFTIME('%Y-%m', invoice_date) AS month,
    COUNT(*) AS invoice_count,
    ROUND(SUM(amount), 2) AS total_amount,
    ROUND(SUM(CASE WHEN status='Paid' THEN amount ELSE 0 END), 2) AS collected_amount
FROM invoices
GROUP BY month
ORDER BY month;


-- ── 6. High-risk invoices (outstanding > 60 days, amount > 100k) ──
SELECT
    invoice_id,
    customer_name,
    due_date,
    amount,
    CAST(JULIANDAY('now') - JULIANDAY(due_date) AS INTEGER) AS days_overdue
FROM invoices
WHERE status = 'Outstanding'
  AND JULIANDAY('now') - JULIANDAY(due_date) > 60
  AND amount > 100000
ORDER BY days_overdue DESC;
