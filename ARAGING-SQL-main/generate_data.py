"""
generate_data.py
Generates a realistic mock Accounts Receivable dataset and loads it into SQLite.
"""

import sqlite3
import pandas as pd
import random
from datetime import datetime, timedelta

random.seed(42)

CUSTOMERS = [
    ("C001", "Reliance Industries"),
    ("C002", "Tata Steel"),
    ("C003", "Infosys Ltd"),
    ("C004", "HCL Technologies"),
    ("C005", "Wipro Ltd"),
    ("C006", "Mahindra Group"),
    ("C007", "BHEL"),
    ("C008", "ONGC"),
    ("C009", "Bajaj Auto"),
    ("C010", "Larsen & Toubro"),
]

def random_date(start_days_ago=180, end_days_ago=0):
    days = random.randint(end_days_ago, start_days_ago)
    return datetime.today() - timedelta(days=days)

def generate_invoices(n=120):
    rows = []
    for i in range(1, n + 1):
        cust_id, cust_name = random.choice(CUSTOMERS)
        invoice_date = random_date(180, 1)
        due_date = invoice_date + timedelta(days=random.choice([30, 45, 60]))
        amount = round(random.uniform(10000, 500000), 2)

        # 60% paid, 40% outstanding
        if random.random() < 0.60:
            payment_date = invoice_date + timedelta(days=random.randint(1, 75))
            payment_date = payment_date.strftime("%Y-%m-%d")
            status = "Paid"
        else:
            payment_date = None
            status = "Outstanding"

        rows.append({
            "invoice_id": f"INV-{i:04d}",
            "customer_id": cust_id,
            "customer_name": cust_name,
            "invoice_date": invoice_date.strftime("%Y-%m-%d"),
            "due_date": due_date.strftime("%Y-%m-%d"),
            "amount": amount,
            "payment_date": payment_date,
            "status": status,
        })
    return pd.DataFrame(rows)

def load_to_sqlite(df, db_path="ar_database.db"):
    conn = sqlite3.connect(db_path)
    df.to_sql("invoices", conn, if_exists="replace", index=False)
    conn.commit()
    conn.close()
    print(f"✅ Loaded {len(df)} invoices into {db_path}")

if __name__ == "__main__":
    df = generate_invoices(120)
    load_to_sqlite(df)
    print(df.head())
