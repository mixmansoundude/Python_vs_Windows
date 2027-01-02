"""
Monthly Sales Report Generator
------------------------------
Reads sales.csv and creates a formatted Excel report with a summary sheet and a chart.

Setup:
    pip install -r requirements.txt
Usage:
    python sales_report.py
"""
import os
from datetime import datetime
from pathlib import Path

import pandas as pd

INPUT_FILE = "sales.csv"
OUTPUT_FILE = "sales_report.xlsx"


def load_sales(path):
    df = pd.read_csv(path, parse_dates=["date"])
    df["total"] = df["units"] * df["unit_price"]
    df["month"] = df["date"].dt.strftime("%Y-%m")
    return df


def build_report(df, output):
    summary = df.pivot_table(index="region", columns="month", values="total", aggfunc="sum", fill_value=0)
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        df.to_excel(writer, sheet_name="Data", index=False)
        summary.to_excel(writer, sheet_name="Summary")
        workbook = writer.book
        money = workbook.add_format({"num_format": "$#,##0.00"})
        sheet = writer.sheets["Summary"]
        sheet.set_column(1, len(summary.columns), 14, money)
        chart = workbook.add_chart({"type": "column"})
        for col in range(1, len(summary.columns) + 1):
            chart.add_series({
                "name": ["Summary", 0, col],
                "categories": ["Summary", 1, 0, len(summary), 0],
                "values": ["Summary", 1, col, len(summary), col],
            })
        chart.set_title({"name": "Sales by region"})
        sheet.insert_chart("G2", chart)
    return summary


def main():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ {INPUT_FILE} not found. Put it in the same folder as this script.")
        return
    df = load_sales(INPUT_FILE)
    summary = build_report(df, OUTPUT_FILE)
    print(summary)
    print(f"\n✅ Report saved to {Path(OUTPUT_FILE).name} ({len(df)} sales, {datetime.now():%Y-%m-%d})")


if __name__ == "__main__":
    main()
