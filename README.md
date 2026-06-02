# SpendWise — Personal Expense Tracker

A personal expense tracker built with **Python/Flask + SQLite + Vanilla JS**.

---

## How to Run

```bash
# 1. Install the only dependency
pip install flask

# 2. Start the server
cd expense_tracker
python app.py

# 3. Open your browser
http://localhost:5000
```

No database setup needed — SQLite file is auto-created on first run.

---

## Stack & Tradeoffs

| Layer    | Choice            | Why                                          |
|----------|-------------------|----------------------------------------------|
| Backend  | Flask (Python)    | Minimal boilerplate, fast to write REST APIs |
| Database | SQLite            | Zero config, single file, sufficient for local use |
| Frontend | Vanilla JS + Jinja2 | No build step, runs immediately            |
| Charts   | Chart.js (CDN)    | Lightweight, no install needed               |
| CSS      | Hand-written      | Full control, no dependencies                |

**Tradeoffs made:**
- No ORM (raw SQL) — keeps things simple and explicit for this scale
- No auth — per spec ("we don't care about multi-user support")
- No JS framework — vanilla JS is enough and avoids a build step
- Chart.js loaded from CDN — no npm/build tooling needed

---

## Features Implemented ✅

1. **Add expense** — title, amount, category (6 options), date (defaults to today), optional note
2. **View all expenses** — sorted by date descending, all fields visible
3. **Edit any expense** — inline edit via sidebar form
4. **Delete any expense** — with confirmation prompt
5. **Monthly summary** — total spent + breakdown by category, prev/next month navigation
6. **Filter list** — by category, date range (from/to), and title (partial match, case-insensitive)
7. **Export CSV** — one-click download, respects active filters (category, date range)
8. **Budget tracker** — set monthly limits per category; live progress bars with color indicators (green / yellow / red)
9. **Pie/donut chart** — visual spending breakdown by category with percentages

---

## Edge Cases Handled

- Amount must be > 0; non-numeric input rejected
- Category validated server-side (not just frontend)
- Date validated as YYYY-MM-DD; defaults to today if omitted
- Title is required; whitespace-only titles rejected
- Invalid/nonexistent expense ID returns 404
- Budget over 100% shown in red with exact overage amount
- Export CSV respects current filters
- Empty states shown when no expenses or no budgets exist

---

## What Was Skipped (and Why)

- **Tests** — per spec ("we don't care about a test suite")
- **Deployment config** — per spec ("runs locally, no deployment required")
- **Authentication** — per spec ("no multi-user support")
- **Multi-currency** — per spec ("no multi-currency")

---

## Project Structure

expense_tracker/
├── app.py              # Flask app — routes, DB, validation
├── expenses.db         # SQLite DB (auto-created on first run)
├── templates/
│   └── index.html      # Full single-page UI (HTML + CSS + JS)
└── README.md

---

## API Endpoints

| Method | Endpoint                  | Description                  |
|--------|---------------------------|------------------------------|
| GET    | /api/expenses             | List / filter expenses       |
| POST   | /api/expenses             | Create expense               |
| GET    | /api/expenses/:id         | Get single expense           |
| PUT    | /api/expenses/:id         | Update expense               |
| DELETE | /api/expenses/:id         | Delete expense               |
| GET    | /api/summary              | Monthly total + breakdown    |
| GET    | /api/budgets              | Get all budgets              |
| POST   | /api/budgets              | Set/update a budget          |
| DELETE | /api/budgets/:category    | Remove a budget              |
| GET    | /api/export               | Download expenses as CSV     |