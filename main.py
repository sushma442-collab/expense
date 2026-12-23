
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import sqlite3
from datetime import date

app = FastAPI(title="Expense Tracker API")

DB_NAME = "expenses.db"


# Database connection
def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


# Create database table
def create_table():
    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            expense_date TEXT NOT NULL,
            description TEXT
        )
    """)

    conn.commit()
    conn.close()


create_table()


# Expense model
class Expense(BaseModel):
    title: str = Field(min_length=1)
    amount: float = Field(gt=0)
    category: str
    expense_date: date
    description: str = ""


# 1. GET - View all expenses
@app.get("/expenses")
def get_expenses(category: str = None):

    conn = get_connection()

    if category:
        rows = conn.execute(
            "SELECT * FROM expenses WHERE category = ? ORDER BY expense_date DESC",
            (category,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM expenses ORDER BY expense_date DESC"
        ).fetchall()

    conn.close()

    return [dict(row) for row in rows]


# 2. GET - View one expense
@app.get("/expenses/{expense_id}")
def get_expense(expense_id: int):

    conn = get_connection()

    row = conn.execute(
        "SELECT * FROM expenses WHERE id = ?",
        (expense_id,)
    ).fetchone()

    conn.close()

    if row is None:
        raise HTTPException(status_code=404, detail="Expense not found")

    return dict(row)


# 3. POST - Add new expense
@app.post("/expenses")
def add_expense(expense: Expense):

    conn = get_connection()

    cursor = conn.execute("""
        INSERT INTO expenses
        (title, amount, category, expense_date, description)
        VALUES (?, ?, ?, ?, ?)
    """, (
        expense.title,
        expense.amount,
        expense.category,
        expense.expense_date.isoformat(),
        expense.description
    ))

    expense_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return {
        "message": "Expense added successfully",
        "expense_id": expense_id
    }


# 4. PUT - Update expense
@app.put("/expenses/{expense_id}")
def update_expense(expense_id: int, expense: Expense):

    conn = get_connection()

    cursor = conn.execute("""
        UPDATE expenses
        SET title = ?,
            amount = ?,
            category = ?,
            expense_date = ?,
            description = ?
        WHERE id = ?
    """, (
        expense.title,
        expense.amount,
        expense.category,
        expense.expense_date.isoformat(),
        expense.description,
        expense_id
    ))

    conn.commit()
    updated = cursor.rowcount
    conn.close()

    if updated == 0:
        raise HTTPException(status_code=404, detail="Expense not found")

    return {"message": "Expense updated successfully"}


# 5. DELETE - Delete expense
@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id: int):

    conn = get_connection()

    cursor = conn.execute(
        "DELETE FROM expenses WHERE id = ?",
        (expense_id,)
    )

    conn.commit()
    deleted = cursor.rowcount
    conn.close()

    if deleted == 0:
        raise HTTPException(status_code=404, detail="Expense not found")

    return {"message": "Expense deleted successfully"}


# 6. GET - Dashboard summary
@app.get("/summary")
def get_summary():

    conn = get_connection()

    total = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expenses"
    ).fetchone()[0]

    count = conn.execute(
        "SELECT COUNT(*) FROM expenses"
    ).fetchone()[0]

    monthly = conn.execute("""
        SELECT COALESCE(SUM(amount), 0)
        FROM expenses
        WHERE strftime('%Y-%m', expense_date) = strftime('%Y-%m', 'now')
    """).fetchone()[0]

    categories = conn.execute("""
        SELECT category, SUM(amount) AS total
        FROM expenses
        GROUP BY category
        ORDER BY total DESC
    """).fetchall()

    conn.close()

    return {
        "total_expenses": total,
        "total_transactions": count,
        "monthly_expenses": monthly,
        "category_summary": [dict(row) for row in categories]
    }
