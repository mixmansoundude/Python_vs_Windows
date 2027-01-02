"""
Simple expense tracker.

Your expenses are saved in expenses.json, next to this script, so they are
still there the next time you run it.
"""

import json
from datetime import date
from pathlib import Path

DATA_FILE = Path(__file__).parent / "expenses.json"


def load_expenses():
    """Load saved expenses, or start with an empty list."""
    if DATA_FILE.exists():
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_expenses(expenses):
    """Save all expenses to the JSON file."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(expenses, f, indent=2)


def add_expense(expenses):
    description = input("What did you buy? ").strip()
    try:
        amount = float(input("How much was it? $"))
    except ValueError:
        print("Please enter a number, for example 12.50")
        return
    expenses.append({
        "date": date.today().isoformat(),
        "description": description,
        "amount": amount,
    })
    save_expenses(expenses)
    print(f"Saved to {DATA_FILE}")


def show_expenses(expenses):
    if not expenses:
        print("No expenses yet.")
        return
    print()
    for item in expenses:
        print(f"{item['date']}  {item['description']:<20} ${item['amount']:>8.2f}")
    total = sum(item["amount"] for item in expenses)
    print(f"{'Total':<32} ${total:>8.2f}")


def main():
    expenses = load_expenses()
    print(f"Expense tracker ({len(expenses)} saved)")

    while True:
        print("\n1. Add an expense")
        print("2. Show all expenses")
        print("3. Quit")
        choice = input("Choose 1-3: ").strip()

        if choice == "1":
            add_expense(expenses)
        elif choice == "2":
            show_expenses(expenses)
        elif choice == "3":
            print("Goodbye!")
            break
        else:
            print("Please choose 1, 2 or 3.")


if __name__ == "__main__":
    main()
