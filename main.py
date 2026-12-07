import csv
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).with_name("finance.db")

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tx_date TEXT NOT NULL,
            tx_type TEXT NOT NULL CHECK(tx_type IN ('income', 'expense')),
            category TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            note TEXT DEFAULT ''
        )
    """)
    return conn

def valid_date(value):
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False

def add_transaction():
    tx_date = input("Date (YYYY-MM-DD): ").strip()
    if not valid_date(tx_date):
        print("Invalid date.")
        return
    tx_type = input("Type (income/expense): ").strip().lower()
    if tx_type not in ("income", "expense"):
        print("Choose income or expense.")
        return
    category = input("Category: ").strip()
    try:
        amount = float(input("Amount: ").strip())
        if amount <= 0:
            raise ValueError
    except ValueError:
        print("Enter a positive numeric amount.")
        return
    note = input("Note (optional): ").strip()
    with connect() as conn:
        conn.execute(
            "INSERT INTO transactions(tx_date, tx_type, category, amount, note) VALUES(?,?,?,?,?)",
            (tx_date, tx_type, category or "Uncategorised", amount, note)
        )
    print("Transaction saved.")

def list_transactions():
    tx_type = input("Filter type (all/income/expense): ").strip().lower() or "all"
    if tx_type not in ("all", "income", "expense"):
        print("Invalid filter.")
        return
    query = "SELECT * FROM transactions"
    params = ()
    if tx_type != "all":
        query += " WHERE tx_type = ?"
        params = (tx_type,)
    query += " ORDER BY tx_date DESC, id DESC"
    with connect() as conn:
        rows = conn.execute(query, params).fetchall()
    if not rows:
        print("No transactions found.")
        return
    print("\nID | Date | Type | Category | Amount | Note")
    for r in rows:
        print(f"{r['id']} | {r['tx_date']} | {r['tx_type']} | {r['category']} | {r['amount']:.2f} | {r['note']}")

def update_transaction():
    try:
        tx_id = int(input("Transaction ID to update: "))
        amount = float(input("New amount: "))
        if amount <= 0:
            raise ValueError
    except ValueError:
        print("Enter a valid ID and positive amount.")
        return
    category = input("New category: ").strip()
    note = input("New note: ").strip()
    with connect() as conn:
        cur = conn.execute(
            "UPDATE transactions SET amount=?, category=?, note=? WHERE id=?",
            (amount, category or "Uncategorised", note, tx_id)
        )
    print("Updated." if cur.rowcount else "Transaction not found.")

def delete_transaction():
    try:
        tx_id = int(input("Transaction ID to delete: "))
    except ValueError:
        print("Invalid ID.")
        return
    with connect() as conn:
        cur = conn.execute("DELETE FROM transactions WHERE id=?", (tx_id,))
    print("Deleted." if cur.rowcount else "Transaction not found.")

def monthly_summary():
    month = input("Month (YYYY-MM): ").strip()
    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        print("Use YYYY-MM format.")
        return
    with connect() as conn:
        row = conn.execute("""
            SELECT
              COALESCE(SUM(CASE WHEN tx_type='income' THEN amount END), 0) AS income,
              COALESCE(SUM(CASE WHEN tx_type='expense' THEN amount END), 0) AS expense
            FROM transactions WHERE substr(tx_date, 1, 7)=?
        """, (month,)).fetchone()
    income, expense = row["income"], row["expense"]
    print(f"Income: {income:.2f} | Expenses: {expense:.2f} | Net: {income-expense:.2f}")

def export_csv():
    output = Path(__file__).with_name("transactions_export.csv")
    with connect() as conn, output.open("w", newline="", encoding="utf-8") as f:
        rows = conn.execute("SELECT * FROM transactions ORDER BY tx_date").fetchall()
        writer = csv.writer(f)
        writer.writerow(["id", "date", "type", "category", "amount", "note"])
        writer.writerows([tuple(r) for r in rows])
    print(f"Exported to {output.name}")

def main():
    actions = {
        "1": add_transaction, "2": list_transactions,
        "3": update_transaction, "4": delete_transaction,
        "5": monthly_summary, "6": export_csv
    }
    while True:
        print("""
PERSONAL FINANCE TRACKER
1. Add transaction
2. List transactions
3. Update transaction
4. Delete transaction
5. Monthly summary
6. Export CSV
0. Exit
""")
        choice = input("Select: ").strip()
        if choice == "0":
            break
        action = actions.get(choice)
        if action:
            action()
        else:
            print("Choose a valid menu option.")

if __name__ == "__main__":
    main()
