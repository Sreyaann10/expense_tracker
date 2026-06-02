from flask import Flask, request, jsonify, render_template
import sqlite3, os, csv, io
from datetime import date, datetime
from flask import Response

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")
CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Other"]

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
        conn.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                category  TEXT PRIMARY KEY,
                amount    REAL NOT NULL CHECK(amount > 0)
            )
        """)
        conn.commit()

@app.route("/")
def index():
    return render_template("index.html", categories=CATEGORIES)

# ── Expenses ──────────────────────────────────────────────────────────────────

@app.route("/api/expenses", methods=["GET"])
def list_expenses():
    category  = request.args.get("category", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to   = request.args.get("date_to", "").strip()
    title     = request.args.get("title", "").strip()
    sql, params = "SELECT * FROM expenses WHERE 1=1", []
    if category: sql += " AND category = ?";             params.append(category)
    if date_from: sql += " AND date >= ?";               params.append(date_from)
    if date_to:   sql += " AND date <= ?";               params.append(date_to)
    if title:     sql += " AND LOWER(title) LIKE ?";     params.append(f"%{title.lower()}%")
    sql += " ORDER BY date DESC, id DESC"
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return jsonify([dict(r) for r in rows])

@app.route("/api/expenses", methods=["POST"])
def create_expense():
    data = request.get_json()
    err = validate(data)
    if err: return jsonify({"error": err}), 400
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO expenses (title, amount, category, date, note) VALUES (?,?,?,?,?)",
            (data["title"].strip(), float(data["amount"]), data["category"],
             data.get("date") or str(date.today()), data.get("note","").strip() or None))
        conn.commit()
        row = conn.execute("SELECT * FROM expenses WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201

@app.route("/api/expenses/<int:eid>", methods=["GET"])
def get_expense(eid):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM expenses WHERE id=?", (eid,)).fetchone()
    if not row: return jsonify({"error": "Not found"}), 404
    return jsonify(dict(row))

@app.route("/api/expenses/<int:eid>", methods=["PUT"])
def update_expense(eid):
    data = request.get_json()
    err = validate(data)
    if err: return jsonify({"error": err}), 400
    with get_db() as conn:
        n = conn.execute(
            "UPDATE expenses SET title=?, amount=?, category=?, date=?, note=? WHERE id=?",
            (data["title"].strip(), float(data["amount"]), data["category"],
             data.get("date") or str(date.today()), data.get("note","").strip() or None, eid)).rowcount
        conn.commit()
        if not n: return jsonify({"error": "Not found"}), 404
        row = conn.execute("SELECT * FROM expenses WHERE id=?", (eid,)).fetchone()
    return jsonify(dict(row))

@app.route("/api/expenses/<int:eid>", methods=["DELETE"])
def delete_expense(eid):
    with get_db() as conn:
        n = conn.execute("DELETE FROM expenses WHERE id=?", (eid,)).rowcount
        conn.commit()
    if not n: return jsonify({"error": "Not found"}), 404
    return jsonify({"deleted": eid})

# ── Summary ───────────────────────────────────────────────────────────────────

@app.route("/api/summary", methods=["GET"])
def monthly_summary():
    year  = request.args.get("year",  datetime.now().year)
    month = request.args.get("month", datetime.now().month)
    prefix = f"{int(year):04d}-{int(month):02d}"
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM expenses WHERE date LIKE ?", (f"{prefix}%",)).fetchall()
        budgets = {r["category"]: r["amount"] for r in conn.execute("SELECT * FROM budgets").fetchall()}
    total = sum(r["amount"] for r in rows)
    breakdown = {}
    for r in rows:
        breakdown[r["category"]] = breakdown.get(r["category"], 0) + r["amount"]
    return jsonify({
        "year": int(year), "month": int(month),
        "total": round(total, 2),
        "breakdown": {k: round(v, 2) for k, v in sorted(breakdown.items())},
        "budgets": budgets
    })

# ── Budgets ───────────────────────────────────────────────────────────────────

@app.route("/api/budgets", methods=["GET"])
def get_budgets():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM budgets").fetchall()
    return jsonify({r["category"]: r["amount"] for r in rows})

@app.route("/api/budgets", methods=["POST"])
def set_budget():
    data = request.get_json()
    cat = data.get("category")
    amt = data.get("amount")
    if cat not in CATEGORIES:
        return jsonify({"error": "Invalid category"}), 400
    try:
        amt = float(amt)
        if amt <= 0: raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "Amount must be positive"}), 400
    with get_db() as conn:
        conn.execute("INSERT OR REPLACE INTO budgets (category, amount) VALUES (?,?)", (cat, amt))
        conn.commit()
    return jsonify({"category": cat, "amount": amt})

@app.route("/api/budgets/<category>", methods=["DELETE"])
def delete_budget(category):
    with get_db() as conn:
        conn.execute("DELETE FROM budgets WHERE category=?", (category,))
        conn.commit()
    return jsonify({"deleted": category})

# ── Export CSV ────────────────────────────────────────────────────────────────

@app.route("/api/export", methods=["GET"])
def export_csv():
    category  = request.args.get("category", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to   = request.args.get("date_to", "").strip()
    sql, params = "SELECT * FROM expenses WHERE 1=1", []
    if category:  sql += " AND category = ?";         params.append(category)
    if date_from: sql += " AND date >= ?";             params.append(date_from)
    if date_to:   sql += " AND date <= ?";             params.append(date_to)
    sql += " ORDER BY date DESC, id DESC"
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Title", "Amount", "Category", "Date", "Note"])
    for r in rows:
        writer.writerow([r["id"], r["title"], r["amount"], r["category"], r["date"], r["note"] or ""])
    output.seek(0)
    filename = f"expenses_{date.today()}.csv"
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={filename}"})

# ── Helpers ───────────────────────────────────────────────────────────────────

def validate(data):
    if not data: return "No data provided"
    if not data.get("title", "").strip(): return "Title is required"
    try:
        if float(data.get("amount", 0)) <= 0: raise ValueError
    except (TypeError, ValueError): return "Amount must be a positive number"
    if data.get("category") not in CATEGORIES:
        return f"Category must be one of: {', '.join(CATEGORIES)}"
    if data.get("date"):
        try: datetime.strptime(data["date"], "%Y-%m-%d")
        except ValueError: return "Date must be YYYY-MM-DD"
    return None

if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
