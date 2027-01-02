"""
Extract every table from a PDF into an Excel workbook.

Usage:
    - drag a PDF onto this script, or
    - run it and type the name of the PDF when asked

Each table goes on its own sheet. The workbook is saved next to the PDF.

Requirements: pip install pdfplumber pandas openpyxl
"""

import sys
from pathlib import Path

import pandas as pd
import pdfplumber


def extract_tables(pdf_path):
    """Return a list of (sheet_name, DataFrame), one per table in the PDF."""
    tables = []
    with pdfplumber.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            for table_number, rows in enumerate(page.extract_tables(), start=1):
                if not rows or len(rows) < 2:
                    continue
                header, *body = rows
                frame = pd.DataFrame(body, columns=header)
                tables.append((f"Page {page_number} Table {table_number}", frame))
    return tables


def main():
    if len(sys.argv) > 1:
        pdf_path = Path(sys.argv[1])
    else:
        pdf_path = Path(input("PDF file name: ").strip().strip('"'))

    if not pdf_path.is_file():
        print(f"File not found: {pdf_path}")
        input("Press Enter to exit...")
        sys.exit(1)

    print(f"Reading {pdf_path.name} ...")
    tables = extract_tables(pdf_path)
    if not tables:
        print("No tables found in this PDF.")
        input("Press Enter to exit...")
        return

    output_path = pdf_path.with_name(pdf_path.stem + "_tables.xlsx")
    with pd.ExcelWriter(output_path) as writer:
        for sheet_name, frame in tables:
            frame.to_excel(writer, sheet_name=sheet_name, index=False)
            print(f"  {sheet_name}: {len(frame)} rows")

    print(f"Saved {len(tables)} table(s) to {output_path.name}")
    input("Press Enter to exit...")


if __name__ == "__main__":
    main()
