# SpendWise — Personal Expense Tracker

A lightweight personal expense tracker built with **Python/Flask + SQLite + vanilla JS**.

---

## How to Run

```bash
# 1. Install the only dependency
pip install flask

# 2. Start the server
cd expense-tracker
python app.py

# 3. Open your browser
http://localhost:5000
```

No database setup needed — SQLite file is auto-created on first run.

---

## Stack & Tradeoffs

| Layer     | Choice       | Why |
|-----------|-------------|-----|
| Backend   | Flask (Python) | Minimal boilerplate, fast to write REST APIs |
| Database  | SQLite       | Zero config, single file, sufficient for local/personal use |
| Frontend  | Vanilla JS + Jinja2 HTML | No build step needed, runs immediately |
| CSS       | Hand-written | Full control, no dependencies |

**Tradeoffs made:**
- No ORM (raw SQL) — keeps things simple and explicit for this scale
- No auth — per spec ("we don't care about multi-user support")
- No JS framework — vanilla JS is enough for this scope and avoids a build step

---

## Features Implemented ✅

1. **Add expense** — title, amount, category (6 options), date (defaults to today), optional note
2. **View all expenses** — sorted by date descending, all fields visible
3. **Edit any expense** — inline edit via sidebar form
4. **Delete any expense** — with confirmation prompt
5. **Monthly summary** — total spent + breakdown by category, with prev/next month navigation
6. **Filter list** — by category, date range (from/to), and title (partial text match, case-insensitive)

---

## Edge Cases Handled

- Amount must be > 0; non-numeric input rejected
- Category validated server-side (not just frontend select)
- Date validated as YYYY-MM-DD; defaults to today if omitted
- Title is required, whitespace-only titles rejected
- Empty state shown when no expenses match filters
- Invalid/nonexistent expense ID returns 404

---

## What Was Skipped (and Why)

- **Tests** — per spec ("we don't care about a test suite")
- **Deployment config** — per spec ("runs locally, no deployment required")
- **Authentication** — per spec ("no multi-user support")
- **Multi-currency** — per spec ("no multi-currency")
- **Pixel-perfect mobile layout** — works on desktop; mobile is functional but not polished

---

## Project Structure

```
expense-tracker/
├── app.py              # Flask app — routes, DB init, validation
├── expenses.db         # SQLite DB (auto-created on first run)
├── templates/
│   └── index.html      # Full single-page UI (HTML + CSS + JS)
└── README.md
```
