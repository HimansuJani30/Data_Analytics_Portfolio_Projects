"""
analyze.py
Runs all AR aging SQL queries and generates a visual report with charts.
Run: python analyze.py
Output: ar_aging_report.png + printed tables
"""

import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from datetime import datetime

DB = "ar_database.db"

# ── helpers ──────────────────────────────────────────────────
def run(sql):
    conn = sqlite3.connect(DB)
    df = pd.read_sql_query(sql, conn)
    conn.close()
    return df

TODAY = datetime.today().strftime("%Y-%m-%d")

# ── 1. Aging buckets ─────────────────────────────────────────
aging_sql = f"""
SELECT
    customer_name,
    SUM(CASE WHEN JULIANDAY('{TODAY}') - JULIANDAY(due_date) <= 0       THEN amount ELSE 0 END) AS current_due,
    SUM(CASE WHEN JULIANDAY('{TODAY}') - JULIANDAY(due_date) BETWEEN 1  AND 30  THEN amount ELSE 0 END) AS days_1_30,
    SUM(CASE WHEN JULIANDAY('{TODAY}') - JULIANDAY(due_date) BETWEEN 31 AND 60  THEN amount ELSE 0 END) AS days_31_60,
    SUM(CASE WHEN JULIANDAY('{TODAY}') - JULIANDAY(due_date) BETWEEN 61 AND 90  THEN amount ELSE 0 END) AS days_61_90,
    SUM(CASE WHEN JULIANDAY('{TODAY}') - JULIANDAY(due_date) > 90               THEN amount ELSE 0 END) AS days_90plus,
    SUM(amount) AS total_outstanding
FROM invoices
WHERE status = 'Outstanding'
GROUP BY customer_name
ORDER BY total_outstanding DESC
"""

# ── 2. DSO ───────────────────────────────────────────────────
dso_sql = """
SELECT
    customer_name,
    ROUND(SUM(CASE WHEN status='Outstanding' THEN amount ELSE 0 END), 2) AS outstanding_ar,
    ROUND(SUM(amount), 2) AS total_invoiced,
    ROUND(
        (SUM(CASE WHEN status='Outstanding' THEN amount ELSE 0 END) / SUM(amount)) * 180, 1
    ) AS dso_days
FROM invoices
GROUP BY customer_name
ORDER BY dso_days DESC
"""

# ── 3. Collection rate ───────────────────────────────────────
coll_sql = """
SELECT
    customer_name,
    COUNT(*) AS total_invoices,
    SUM(CASE WHEN status = 'Paid' THEN 1 ELSE 0 END) AS paid_count,
    ROUND(100.0 * SUM(CASE WHEN status='Paid' THEN 1 ELSE 0 END) / COUNT(*), 1) AS collection_rate_pct
FROM invoices
GROUP BY customer_name
ORDER BY collection_rate_pct ASC
"""

# ── 4. High-risk invoices ────────────────────────────────────
risk_sql = f"""
SELECT invoice_id, customer_name, due_date, amount,
    CAST(JULIANDAY('{TODAY}') - JULIANDAY(due_date) AS INTEGER) AS days_overdue
FROM invoices
WHERE status = 'Outstanding'
  AND JULIANDAY('{TODAY}') - JULIANDAY(due_date) > 60
  AND amount > 100000
ORDER BY days_overdue DESC
"""

# ── 5. Monthly trend ─────────────────────────────────────────
trend_sql = """
SELECT
    STRFTIME('%Y-%m', invoice_date) AS month,
    COUNT(*) AS invoice_count,
    ROUND(SUM(amount), 2) AS total_amount,
    ROUND(SUM(CASE WHEN status='Paid' THEN amount ELSE 0 END), 2) AS collected_amount
FROM invoices
GROUP BY month ORDER BY month
"""

def main():
    print("\n" + "="*60)
    print("  ACCOUNTS RECEIVABLE AGING ANALYSIS REPORT")
    print("  Generated:", TODAY)
    print("="*60)

    aging_df = run(aging_sql)
    dso_df   = run(dso_sql)
    coll_df  = run(coll_sql)
    risk_df  = run(risk_sql)
    trend_df = run(trend_sql)

    print("\n📊 AR Aging Buckets (₹)")
    print(aging_df.to_string(index=False))

    print("\n📈 Days Sales Outstanding (DSO)")
    print(dso_df.to_string(index=False))

    print("\n✅ Collection Efficiency")
    print(coll_df.to_string(index=False))

    print(f"\n🚨 High-Risk Invoices (>60 days overdue & >₹1,00,000)")
    print(risk_df.to_string(index=False) if not risk_df.empty else "  None found.")

    # ── Build 4-panel chart ───────────────────────────────────
    fig, axes = plt.subplots(2, 2, figsize=(16, 11))
    fig.suptitle("Accounts Receivable Aging Dashboard", fontsize=18, fontweight="bold", y=0.98)
    fig.patch.set_facecolor("#f8f9fa")
    COLORS = ["#2ecc71", "#f1c40f", "#e67e22", "#e74c3c", "#8e44ad"]

    # ── Panel 1: Stacked bar — aging by customer ──────────────
    ax1 = axes[0, 0]
    buckets = ["current_due", "days_1_30", "days_31_60", "days_61_90", "days_90plus"]
    labels  = ["Current", "1–30 d", "31–60 d", "61–90 d", "90+ d"]
    customers = aging_df["customer_name"].str.replace(" ", "\n")
    bottom = np.zeros(len(aging_df))
    for col, label, color in zip(buckets, labels, COLORS):
        vals = aging_df[col].fillna(0).values / 1e5
        ax1.bar(customers, vals, bottom=bottom, label=label, color=color, width=0.6)
        bottom += vals
    ax1.set_title("AR Aging by Customer (₹ Lakhs)", fontweight="bold")
    ax1.set_ylabel("Amount (₹ Lakhs)")
    ax1.legend(loc="upper right", fontsize=8)
    ax1.tick_params(axis="x", labelsize=7)
    ax1.set_facecolor("#ffffff")

    # ── Panel 2: Horizontal bar — DSO ────────────────────────
    ax2 = axes[0, 1]
    dso_sorted = dso_df.sort_values("dso_days")
    bar_colors = ["#e74c3c" if d > 60 else "#e67e22" if d > 30 else "#2ecc71"
                  for d in dso_sorted["dso_days"]]
    ax2.barh(dso_sorted["customer_name"], dso_sorted["dso_days"], color=bar_colors, height=0.6)
    ax2.axvline(x=30, color="orange", linestyle="--", linewidth=1, label="30-day target")
    ax2.axvline(x=60, color="red",    linestyle="--", linewidth=1, label="60-day threshold")
    ax2.set_title("Days Sales Outstanding (DSO)", fontweight="bold")
    ax2.set_xlabel("DSO (days)")
    ax2.legend(fontsize=8)
    ax2.tick_params(axis="y", labelsize=8)
    ax2.set_facecolor("#ffffff")

    # ── Panel 3: Bar — collection rate ───────────────────────
    ax3 = axes[1, 0]
    coll_sorted = coll_df.sort_values("collection_rate_pct")
    crate_colors = ["#e74c3c" if r < 50 else "#e67e22" if r < 70 else "#2ecc71"
                    for r in coll_sorted["collection_rate_pct"]]
    ax3.bar(coll_sorted["customer_name"].str.replace(" ", "\n"),
            coll_sorted["collection_rate_pct"], color=crate_colors, width=0.6)
    ax3.axhline(y=70, color="orange", linestyle="--", linewidth=1, label="70% benchmark")
    ax3.set_title("Collection Efficiency Rate (%)", fontweight="bold")
    ax3.set_ylabel("Collection Rate (%)")
    ax3.set_ylim(0, 110)
    ax3.legend(fontsize=8)
    ax3.tick_params(axis="x", labelsize=7)
    ax3.set_facecolor("#ffffff")

    # ── Panel 4: Line — monthly revenue trend ────────────────
    ax4 = axes[1, 1]
    ax4.plot(trend_df["month"], trend_df["total_amount"] / 1e5,
             marker="o", color="#3498db", linewidth=2, label="Invoiced")
    ax4.plot(trend_df["month"], trend_df["collected_amount"] / 1e5,
             marker="s", color="#2ecc71", linewidth=2, label="Collected")
    ax4.fill_between(trend_df["month"],
                     trend_df["total_amount"] / 1e5,
                     trend_df["collected_amount"] / 1e5,
                     alpha=0.15, color="#e74c3c", label="Gap (uncollected)")
    ax4.set_title("Monthly Revenue vs Collection (₹ Lakhs)", fontweight="bold")
    ax4.set_ylabel("Amount (₹ Lakhs)")
    ax4.set_xlabel("Month")
    ax4.legend(fontsize=8)
    ax4.tick_params(axis="x", rotation=45, labelsize=7)
    ax4.set_facecolor("#ffffff")

    plt.tight_layout()
    plt.savefig("ar_aging_report.png", dpi=150, bbox_inches="tight")
    print("\n✅ Dashboard saved to ar_aging_report.png")
    plt.show()

if __name__ == "__main__":
    main()
