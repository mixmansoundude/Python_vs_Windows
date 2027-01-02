"""
Mail merge: write one Word letter per row of an Excel sheet.

1. Put this script in the same folder as customers.xlsx.
2. The first row of the sheet must contain the column names:
       Name, Company, Amount, Due Date
3. Run the script. The letters are saved in the "letters" folder.

Install the two packages first:
    pip install python-docx openpyxl
"""

import re
from datetime import date
from pathlib import Path

from docx import Document
from docx.shared import Pt
from openpyxl import load_workbook

EXCEL_FILE = "customers.xlsx"
OUTPUT_FOLDER = Path("letters")

LETTER_TEXT = """Dear {name},

This is a friendly reminder that the balance of ${amount:,.2f} on the account of {company} is due on {due_date}.

If you have already sent your payment, please ignore this letter.

Thank you for your business."""


def read_customers(excel_file):
    """Yield one dictionary per data row, keyed by the column names."""
    sheet = load_workbook(excel_file, data_only=True).active
    rows = sheet.iter_rows(values_only=True)
    headers = [str(cell).strip() for cell in next(rows)]
    for row in rows:
        if any(cell is not None for cell in row):
            yield dict(zip(headers, row))


def safe_file_name(text):
    """Replace anything Windows does not allow in a file name."""
    return re.sub(r"[^\w\-]+", "_", text).strip("_")


def write_letter(customer):
    document = Document()
    document.styles["Normal"].font.name = "Calibri"
    document.styles["Normal"].font.size = Pt(11)
    document.add_heading("Payment reminder", level=1)
    document.add_paragraph(date.today().strftime("%B %d, %Y"))

    body = LETTER_TEXT.format(
        name=customer["Name"],
        company=customer["Company"],
        amount=float(customer["Amount"]),
        due_date=customer["Due Date"].strftime("%B %d, %Y"),
    )
    for paragraph in body.split("\n\n"):
        document.add_paragraph(paragraph)

    file_path = OUTPUT_FOLDER / f"letter_{safe_file_name(customer['Name'])}.docx"
    document.save(file_path)
    return file_path


def main():
    OUTPUT_FOLDER.mkdir(exist_ok=True)
    count = 0
    for customer in read_customers(EXCEL_FILE):
        file_path = write_letter(customer)
        print(f"Created {file_path}")
        count += 1
    print(f"Done! {count} letters created.")


if __name__ == "__main__":
    main()
