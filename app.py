from flask import Flask, request, jsonify, render_template
import sqlite3
import os
from datetime import date, datetime

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")

CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Other"]

# ── DB setup ──────────────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                title     TEXT    NOT NULL,
                amount    REAL    NOT NULL CHECK(amount > 0),
                category  TEXT    NOT NULL,
                date      TEXT    NOT NULL,
                note      TEXT
            )
        """)
        conn.commit()

# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html", categories=CATEGORIES)

# List / filter
@app.route("/api/expenses", methods=["GET"])
def list_expenses():
    category  = request.args.get("category", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to   = request.args.get("date_to", "").strip()
    title     = request.args.get("title", "").strip()

    sql    = "SELECT * FROM expenses WHERE 1=1"
    params = []

    if category:
        sql += " AND category = ?"
        params.append(category)
    if date_from:
        sql += " AND date >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND date <= ?"
        params.append(date_to)
    if title:
        sql += " AND LOWER(title) LIKE ?"
        params.append(f"%{title.lower()}%")

    sql += " ORDER BY date DESC, id DESC"

    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return jsonify([dict(r) for r in rows])

# Create
@app.route("/api/expenses", methods=["POST"])
def create_expense():
    data = request.get_json()
    errors = validate(data)
    if errors:
        return jsonify({"error": errors}), 400

    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO expenses (title, amount, category, date, note) VALUES (?,?,?,?,?)",
            (data["title"].strip(), float(data["amount"]),
             data["category"], data.get("date") or str(date.today()),
             data.get("note", "").strip() or None)
        )
        conn.commit()
        row = conn.execute("SELECT * FROM expenses WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201

# Get one
@app.route("/api/expenses/<int:eid>", methods=["GET"])
def get_expense(eid):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM expenses WHERE id=?", (eid,)).fetchone()
    if not row:
        return jsonify({"error": "Not found"}), 404
    return jsonify(dict(row))

# Update
@app.route("/api/expenses/<int:eid>", methods=["PUT"])
def update_expense(eid):
    data = request.get_json()
    errors = validate(data)
    if errors:
        return jsonify({"error": errors}), 400

    with get_db() as conn:
        n = conn.execute(
            "UPDATE expenses SET title=?, amount=?, category=?, date=?, note=? WHERE id=?",
            (data["title"].strip(), float(data["amount"]),
             data["category"], data.get("date") or str(date.today()),
             data.get("note", "").strip() or None, eid)
        ).rowcount
        conn.commit()
        if not n:
            return jsonify({"error": "Not found"}), 404
        row = conn.execute("SELECT * FROM expenses WHERE id=?", (eid,)).fetchone()
    return jsonify(dict(row))

# Delete
@app.route("/api/expenses/<int:eid>", methods=["DELETE"])
def delete_expense(eid):
    with get_db() as conn:
        n = conn.execute("DELETE FROM expenses WHERE id=?", (eid,)).rowcount
        conn.commit()
    if not n:
        return jsonify({"error": "Not found"}), 404
    return jsonify({"deleted": eid})

# Monthly summary
@app.route("/api/summary", methods=["GET"])
def monthly_summary():
    year  = request.args.get("year",  datetime.now().year)
    month = request.args.get("month", datetime.now().month)
    prefix = f"{int(year):04d}-{int(month):02d}"

    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM expenses WHERE date LIKE ?", (f"{prefix}%",)
        ).fetchall()

    total = sum(r["amount"] for r in rows)
    breakdown = {}
    for r in rows:
        breakdown[r["category"]] = breakdown.get(r["category"], 0) + r["amount"]

    return jsonify({
        "year": int(year), "month": int(month),
        "total": round(total, 2),
        "breakdown": {k: round(v, 2) for k, v in sorted(breakdown.items())}
    })

# ── Helpers ───────────────────────────────────────────────────────────────────

def validate(data):
    if not data:
        return "No data provided"
    if not data.get("title", "").strip():
        return "Title is required"
    try:
        amt = float(data.get("amount", 0))
        if amt <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return "Amount must be a positive number"
    if data.get("category") not in CATEGORIES:
        return f"Category must be one of: {', '.join(CATEGORIES)}"
    if data.get("date"):
        try:
            datetime.strptime(data["date"], "%Y-%m-%d")
        except ValueError:
            return "Date must be YYYY-MM-DD"
    return None

# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
