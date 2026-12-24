# High-Level Design (HLD) - Simple Crop & Expense Logbook

## 1. Purpose

A lightweight, server-rendered web application to track farm crops, field expenses, harvests, and profitability. It focuses on simplicity: a modular FastAPI backend, JSON file storage, clean HTML templates, Indian number/date formatting, and one-click PDF report downloads.

## 2. Scope

**In scope:** add crop, log expense, record harvest, view dashboard summary, view detailed crop report, download PDF report, delete crop (with sequential ID renumbering), file-based logging, local JSON persistence.
**Out of scope (currently):** authentication, multi-user concurrency, cloud database, edit forms for existing entries, farm-wide aggregated analytics charts.

## 3. Technology Stack

| Layer | Technology |
|---|---|
| Web framework | FastAPI |
| ASGI server | Uvicorn |
| Templating engine | Jinja2 (server-side HTML rendering) |
| Validation | Pydantic (`BaseModel`, `Field`, `Enum`) |
| PDF generation | `xhtml2pdf` (`pisa.CreatePDF`) |
| Storage | JSON file (`data/farm_data.json`) |
| Logging | Python `logging` (`logs/farm_log.log`) |
| Styling | Tailwind CSS (dashboard) & plain CSS (report/PDF) |
| Form parsing | `python-multipart` |
| Language | Python 3.9+ |

## 4. System Architecture

```text
+-----------------------------------------------------------+
|                       Web Browser                         |
|        (Dashboard, forms, crop cards, report view)        |
+-----------------------------+-----------------------------+
                              |  HTTP (GET / POST / 303)
                              v
+-----------------------------------------------------------+
|                    FastAPI Server                         |
|                    (backend/main.py)                      |
|                                                           |
|  +----------------+   +------------------+                |
|  | Presentation   |   | Business Logic   |                |
|  | - index.html   |   | - Pydantic valid.|                |
|  | - report.html  |   | - metric calc    |                |
|  | - dmy / inr    |   | - ID renumbering |                |
|  |   filters      |   | - PDF conversion |                |
|  +-------+--------+   +---------+--------+                |
|          |                      |                         |
|          v                      v                         |
|  +------------------+   +------------------+              |
|  |   xhtml2pdf      |   |  File Logger     |              |
|  | (PDF byte stream)|   | (farm_log.log)   |              |
|  +------------------+   +------------------+              |
+-------------------------+---------------------------------+
                          | read / write on every request
                          v
                +---------------------+
                | data/farm_data.json |
                |  (local file store) |
                +---------------------+
```

## 5. File Structure

```text
Simple_crop/
├── backend/
│   ├── logger_config.py   # Logging setup (logs/farm_log.log)
│   ├── main.py            # FastAPI routes, Jinja2 filters, metrics, PDF export
│   ├── models.py          # Pydantic schemas & ExpenseCategory enum
│   └── storage.py         # JSON load/save helpers
├── data/
│   └── farm_data.json     # Auto-created data store
├── logs/
│   └── farm_log.log       # Auto-created application log
├── templates/
│   ├── index.html         # Dashboard & forms UI
│   └── report.html        # Detailed report view & PDF layout
├── .gitignore             # Excludes venv/, __pycache__/, logs/, farm_data.json
├── requirements.txt       # Python dependencies
├── README.md              # Project introduction and usage
├── Low_Level_Design.md    # Statement-by-statement documentation
└── High_Level_Design.md   # This document
```

## 6. Logical Modules

| # | Module | Responsibility |
|---|---|---|
| 1 | `backend/models.py` | Validation schemas (`CropCreate`, `ExpenseCreate`, `HarvestCreate`, `CropUpdate`) and `ExpenseCategory` enum |
| 2 | `backend/storage.py` | `load_data()` and `save_data()` for `data/farm_data.json` |
| 3 | `backend/logger_config.py` | Configures UTF-8 file logger writing to `logs/farm_log.log` |
| 4 | `backend/main.py` | App setup, Jinja2 filters (`dmy`, `inr`), metric computation, HTTP routes, PDF generation |
| 5 | `templates/index.html` | Three-column input forms and Crop Summary Dashboard cards |
| 6 | `templates/report.html` | Unified plain-CSS detailed report used for both browser view and PDF export |

## 7. Functions Overview

| Function | Purpose |
|---|---|
| `format_dmy(date_str)` | Converts ISO `YYYY-MM-DD` dates to `DD-MM-YYYY` |
| `format_inr(value)` | Formats numbers using the Indian numbering system (`1,00,000.00`) |
| `get_crop(data, crop_id)` | Looks up a crop by ID or raises HTTP `404` |
| `compute_metrics(crop)` | Computes category totals, total expense, revenue, balance, net profit/loss, and CSS state |
| `serve_dashboard(request)` | Renders `/` with all crop cards |
| `add_crop(...)` | Validates and stores a new crop, then redirects (`303`) |
| `add_expense(...)` | Logs a categorized expense and warns in logs if over budget |
| `add_harvest(...)` | Records harvest quantity, rate, and auto-computed revenue |
| `view_crop_report(request, crop_id)` | Renders `report.html` in the browser with action buttons |
| `download_crop_report(crop_id)` | Renders `report.html` without buttons and streams a PDF file |
| `delete_crop(crop_id)` | Removes a crop, sequentially renumbers remaining IDs (`1..N`), and resets `next_crop_id` |
| `load_data()` / `save_data(data)` | Reads/writes `data/farm_data.json` |
| `get_logger(name)` | Returns a configured `logging.Logger` writing to `logs/farm_log.log` |

## 8. Data Design

**Root object (`data/farm_data.json`):** `{ "next_crop_id": int, "crops": list[dict] }`

**Entity: Crop**

| Field | Type | Notes |
|---|---|---|
| `id` | int | Sequential (`1, 2, 3...`), renumbered on delete |
| `name` | string | Required, 2–50 characters |
| `field_name` | string | Required, 2–50 characters |
| `acres` | float | `> 0` |
| `planted_date` | date string | Stored as `YYYY-MM-DD`, displayed as `DD-MM-YYYY` |
| `budget` | float | `> 0` (default `20000.0` in model) |
| `expenses` | list[dict] | Nested expense entries |
| `harvests` | list[dict] | Nested harvest entries |

**Nested Entity: Expense**

| Field | Type | Notes |
|---|---|---|
| `category` | string | `seed`, `fertilizer`, `pesticide`, `labor`, or `irrigation` |
| `amount` | float | `> 0` |
| `note` | string | Optional, max 120 characters |
| `expense_date` | date string | `YYYY-MM-DD` |

**Nested Entity: Harvest**

| Field | Type | Notes |
|---|---|---|
| `quantity_kg` | float | `> 0` |
| `price_per_kg` | float | `> 0` |
| `revenue` | float | `quantity_kg * price_per_kg` |
| `harvest_date` | date string | `YYYY-MM-DD` |

## 9. Project Workflow

```text
                +------------------+
                |  User opens /    |
                +--------+---------+
                         |
                         v
          +--------------------------------+
          | Load data/farm_data.json       |
          | Compute metrics per crop       |
          +---------------+----------------+
                          |
                          v
           +-----------------------------+
           | Render index.html dashboard |
           +--+--------+--------+-----+--+
              |        |        |     |
              v        v        v     v
          Add Crop  Log Exp.  Record  View / Delete
                    Harvest   Report  Crop
              |        |        |     |
              v        v        v     v
        Validate with Pydantic  |  Renumber IDs /
        Update JSON & Log       |  Render report.html
              |                 |  or stream PDF
              +--------+--------+
                       |
                       v
        303 See Other -> GET / (safe refresh)
```

### 9.1 Add Crop / Expense / Harvest

1. User submits an HTML form (`POST /crops`, `POST /expenses`, or `POST /harvest`).
2. Browser runs HTML5 validation (`required`, `min`, `step`).
3. FastAPI parses form fields and validates them using Pydantic models.
4. Data is appended to `data/farm_data.json` and logged to `logs/farm_log.log`.
5. Server returns **`303 See Other`** redirecting to `/` so refreshing never duplicates data.

### 9.2 View & Download PDF Report

1. Clicking **View Report** sends `GET /crops/{crop_id}/report`, rendering `templates/report.html` with `is_download=False` (shows **Download PDF** and **Back to Dashboard** buttons).
2. Clicking **Download PDF** sends `GET /crops/{crop_id}/report/download`, rendering the same `templates/report.html` with `is_download=True` (hides buttons).
3. `xhtml2pdf` converts the rendered HTML into an in-memory PDF buffer (`BytesIO`) and returns it with `Content-Disposition: attachment`.

### 9.3 Delete Crop

1. User clicks **Delete** (`POST /crops/{crop_id}/delete`).
2. Matching crop is filtered out; remaining crops are renumbered `1..N`.
3. `next_crop_id` is reset to `len(crops) + 1`, saved to JSON, logged, and redirected via `303` to `/`.

## 10. Key Design Decisions

| Decision | Reason |
|---|---|
| Server-rendered UI | Keeps the app simple, reliable, and easy to maintain |
| Unified plain-CSS `report.html` | `xhtml2pdf` cannot parse Tailwind CSS; plain CSS works in both browsers and PDFs |
| `Rs.` instead of `₹` in `report.html` | Prevents missing-glyph boxes in `xhtml2pdf`'s default fonts |
| HTML entity `&bull;` in `report.html` | Avoids encoding issues across platforms when generating PDFs |
| Post / Redirect / Get (`303 See Other`) | Prevents accidental duplicate form submissions on browser refresh |
| Custom `| inr` Jinja2 filter | Formats Indian numbers (`1,00,000.00`) without extra locale dependencies |
| File-based logging (`farm_log.log`) | Records operational events and budget-exceeded warnings persistently |

## 11. Non-Functional Considerations

| Area | Current state |
|---|---|
| Performance | Fast for small to medium farm logs |
| Scalability | Limited by single local JSON file |
| Security | No authentication; Jinja2 auto-escapes user inputs |
| Reliability | Saved to disk on every write; file logger captures warnings/errors |
| Usability | Responsive cards, hidden number-input spinners, Indian currency/date formats |
| Maintainability | Clean separation between routes, models, storage, logging, and templates |

## 12. Risks and Limitations

- Concurrent writes from multiple users can overwrite `data/farm_data.json` (last write wins).
- `ValidationError` from direct non-browser requests is not currently caught as a custom `400`/`422` response.
- Deleting a crop shifts the IDs of subsequent crops, so old bookmarked report URLs may point to a different crop.
- `CropUpdate` is defined in `models.py` but no edit endpoint is wired up yet.

## 13. Future Enhancements

- Move persistence to SQLite or PostgreSQL
- Wire up crop editing using the existing `CropUpdate` model
- Add authentication for multi-farmer accounts
- Add expense-category charts and seasonal comparisons
- Add automated unit tests with `pytest` and FastAPI `TestClient`
