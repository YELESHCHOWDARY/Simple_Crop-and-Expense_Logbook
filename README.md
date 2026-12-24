# Simple Crop & Expense Logbook

A lightweight, server-rendered **FastAPI** web application for tracking farm crops, field expenses, harvests, and profitability. Data is stored locally in a JSON file (no database setup needed), activity is logged to a file, and detailed crop reports can be downloaded directly as **PDFs**.

## Project Overview

The Simple Crop & Expense Logbook provides a clean dashboard for day-to-day farm tracking:

- Register new crops with field name, acreage, budget, and planting date
- Log categorized expenses (`seed`, `fertilizer`, `pesticide`, `labor`, `irrigation`)
- Record harvests with automatic revenue calculation (`quantity × rate`)
- View budget status, remaining balance / over-budget alerts, net profit/loss, and category breakdowns
- View detailed crop reports in the browser and download them as standalone PDF files
- Format dates as `DD-MM-YYYY` and currency in Indian comma format (`1,00,000.00`)
- Persist all data locally in JSON and record events/warnings in a log file

## Features

| Feature | Description |
|---|---|
| Add crop | Form with crop name, field/plot name, acres, budget (₹), and planted date |
| Log expense | Categorized expense entry with optional note and date |
| Record harvest | Quantity (`kg`), rate per kg, and automatic revenue calculation |
| Dashboard cards | Shows budget, total expense, remaining balance/over-budget, revenue, net profit/loss, and category breakdown |
| Sequential IDs | Crops are numbered `1, 2, 3...` and automatically renumbered on delete |
| Indian formatting | Dates in `DD-MM-YYYY` and amounts in Indian grouping (`1,00,000.00`) |
| Detailed report | Browser view of summary metrics, expense history, and harvest history |
| PDF download | One-click `.pdf` export generated via `xhtml2pdf` from `templates/report.html` |
| File logging | Writes key actions and budget-exceeded warnings to `logs/farm_log.log` |
| Persistence | Saves all changes automatically to `data/farm_data.json` |

## Technologies Used

- **Python 3.9+**
- **FastAPI** (web framework and routing)
- **Uvicorn** (ASGI server)
- **Jinja2** (server-side HTML templating and custom filters)
- **Pydantic** (request/form validation)
- **xhtml2pdf** (HTML-to-PDF conversion)
- **JSON** (local persistence)
- **Tailwind CSS** (dashboard UI) & **Plain CSS** (report & PDF layout)

## Project Structure

```text
Simple_crop/
├── backend/
│   ├── logger_config.py   # Logging configuration (logs/farm_log.log)
│   ├── main.py            # FastAPI routes, Jinja2 filters, metrics, PDF export
│   ├── models.py          # Pydantic schemas & ExpenseCategory enum
│   └── storage.py         # JSON load/save helpers
├── data/
│   └── farm_data.json     # Auto-created data store
├── logs/
│   └── farm_log.log       # Auto-created application log
├── templates/
│   ├── index.html         # Dashboard & forms UI
│   └── report.html        # Detailed report view & PDF template
├── .gitignore             # Excludes venv/, __pycache__/, logs/, farm_data.json
├── requirements.txt       # Python dependencies
├── README.md              # Project overview and usage
├── High_Level_Design.md   # Architecture and workflow documentation
└── Low_Level_Design.md    # Code-level documentation
```

## Requirements

`requirements.txt`:

```text
fastapi
uvicorn
pydantic
python-multipart
jinja2
xhtml2pdf
```

## Installation

### 1. Get the code

```bash
git clone <your-repository-url>
cd Simple_crop
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
uvicorn backend.main:app --reload
```

Open in your browser:

```text
[http://127.0.0.1:8000](http://127.0.0.1:8000)
```

## How to Use

1. **Add a crop**: fill in the *Add New Crop* form and click **Save Crop**.
2. **Log an expense**: select a crop, choose a category, enter amount, optional note, and date, then click **Add Expense**.
3. **Record a harvest**: select a crop, enter quantity (kg), price/kg, and date, then click **Save Harvest**.
4. **View / Download report**: click **View Report** on any crop card, then click **Download PDF** to save `<crop>_report.pdf`.
5. **Delete a crop**: click **Delete** on a crop card (remaining crops are renumbered automatically).

## Data Model

Example `data/farm_data.json`:

```json
{
  "next_crop_id": 2,
  "crops": [
    {
      "id": 1,
      "name": "Tomato",
      "field_name": "North Plot",
      "acres": 2.0,
      "planted_date": "2026-12-01",
      "budget": 50000.0,
      "expenses": [
        {
          "category": "seed",
          "amount": 5000.0,
          "note": "Hybrid seeds",
          "expense_date": "2026-12-02"
        }
      ],
      "harvests": [
        {
          "quantity_kg": 1000.0,
          "price_per_kg": 60.0,
          "revenue": 60000.0,
          "harvest_date": "2026-12-20"
        }
      ]
    }
  ]
}
```

## Known Limitations

- Local JSON storage is not suited for high-concurrency multi-user traffic (last write wins).
- There is no authentication or login system.
- Deleting a crop renumbers subsequent IDs.
- Editing existing crops, expenses, or harvests is not yet implemented.

## Future Enhancements

- Migrate storage to SQLite / PostgreSQL
- Add edit endpoints using the existing `CropUpdate` schema
- Add user authentication and multi-farm support
- Add visual charts for expense and profit comparisons
- Add automated tests using `pytest`

## License

This project is developed for academic and educational purposes.
