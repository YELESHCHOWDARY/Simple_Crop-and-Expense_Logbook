# Low-Level Design (LLD) - Simple Crop & Expense Logbook

This document explains the source files **module by module and statement by statement**.

---

## 1. Execution Model

FastAPI handles each incoming HTTP request independently:
- **No in-memory app state:** Every route calls `load_data()` to read the latest state from `data/farm_data.json` and `save_data(data)` after any modification.
- **Post / Redirect / Get (PRG):** All mutating routes (`POST`) return `RedirectResponse("/", status_code=303)`, forcing the browser to perform a fresh `GET /`.
- **Server-side rendering:** Jinja2 renders `templates/index.html` and `templates/report.html` using Python context dictionaries and custom filters (`dmy`, `inr`).

---

## 2. `backend/models.py`

| Code | Explanation |
|---|---|
| `class ExpenseCategory(str, Enum):` | Restricts expense categories to `seed`, `fertilizer`, `pesticide`, `labor`, and `irrigation`. Inheriting from `str` makes values JSON-serializable. |
| `class CropCreate(BaseModel):` | Validates `name` (2–50 chars), `field_name` (2–50 chars), `acres` (`> 0`), `planted_date` (`date`), and `budget` (`> 0`, default `20000.0`). |
| `class ExpenseCreate(BaseModel):` | Validates `category` (`ExpenseCategory`), `amount` (`> 0`), `note` (max 120 chars, default `""`), and `expense_date` (`date`). |
| `class HarvestCreate(BaseModel):` | Validates `quantity_kg` (`> 0`), `price_per_kg` (`> 0`), and `harvest_date` (`date`). |
| `class CropUpdate(BaseModel):` | Schema reserved for future crop-editing support (not currently bound to a route). |

---

## 3. `backend/storage.py`

| Code | Explanation |
|---|---|
| `BASE_DIR = Path(__file__).resolve().parent.parent` | Resolves the project root folder (`Simple_crop/`) regardless of where `uvicorn` is launched. |
| `DATA_DIR = BASE_DIR / "data"` | Points to `Simple_crop/data`. |
| `DATA_DIR.mkdir(parents=True, exist_ok=True)` | Creates the `data/` directory automatically if missing. |
| `DATA_FILE = DATA_DIR / "farm_data.json"` | Full path to the JSON data store. |
| `load_data() -> Dict[str, Any]` | Returns `{"next_crop_id": 1, "crops": []}` if `farm_data.json` does not exist; otherwise parses and returns the JSON content using UTF-8. |
| `save_data(data: Dict[str, Any]) -> None` | Writes `data` back to `farm_data.json` with `indent=2` and UTF-8 encoding. |

---

## 4. `backend/logger_config.py`

| Code | Explanation |
|---|---|
| `LOG_DIR = BASE_DIR / "logs"` | Points to `Simple_crop/logs` and creates it automatically with `mkdir(parents=True, exist_ok=True)`. |
| `LOG_FILE = LOG_DIR / "farm_log.log"` | Full path to the application log file. |
| `get_logger(name: str = "farm_app")` | Fetches a named logger; guards handler setup with `if not logger.handlers:` so Uvicorn reloads do not attach duplicate handlers. |
| `logging.Formatter(...)` | Formats lines as `%(asctime)s | %(levelname)s | %(name)s | %(message)s`. |
| `logging.FileHandler(LOG_FILE, encoding="utf-8")` | Writes UTF-8 logs (supports `₹` symbol cleanly) to `logs/farm_log.log`. |

---

## 5. `backend/main.py`

### 5.1 App Initialization & Custom Jinja2 Filters

| Code | Explanation |
|---|---|
| `app = FastAPI(title=...)` | Creates the FastAPI application instance. |
| `logger = get_logger()` | Initializes the file logger. |
| `templates = Jinja2Templates(...)` | Points Jinja2 to `Simple_crop/templates`. |
| `format_dmy(date_str)` | Parses ISO `YYYY-MM-DD` strings via `date.fromisoformat()` and formats as `DD-MM-YYYY`; falls back to original string on `ValueError`. |
| `format_inr(value)` | Converts value to `float`, splits integer and 2-decimal parts, keeps the last 3 digits together, groups remaining digits in pairs separated by commas, and preserves negative sign. |
| `templates.env.filters["dmy"]` / `["inr"]` | Registers both helpers as Jinja2 template filters (`{{ x | dmy }}`, `{{ y | inr }}`). |

### 5.2 Core Helpers

| Function | Explanation |
|---|---|
| `get_crop(data, crop_id)` | Searches `data["crops"]` using `next(..., None)`. Raises `HTTPException(status_code=404, detail="Crop not found")` if absent. |
| `compute_metrics(crop)` | Sums expenses per category into `by_cat` using `defaultdict(float)`, calculates `exp`, `rev`, `bal = budget - exp`, `net = rev - exp`, `over = bal < 0`, and selects Tailwind style tuples for `Net Profit`, `Net Loss`, or `Break-even`. |

### 5.3 Route Handlers

| Route | Explanation |
|---|---|
| `GET /` (`serve_dashboard`) | Loads all crops, builds `cards = [{"crop": c, "m": compute_metrics(c)} ...]`, renders `index.html` with `today`, `crops`, and `cards`. |
| `POST /crops` (`add_crop`) | Validates form fields with `CropCreate`, assigns `data["next_crop_id"]`, initializes empty `expenses`/`harvests` lists, increments `next_crop_id`, saves JSON, logs creation, redirects (`303`) to `/`. |
| `POST /expenses` (`add_expense`) | Validates with `ExpenseCreate`, appends expense to matching crop, saves JSON, checks if total spent exceeds `budget` (logs `WARNING` if exceeded, else `INFO`), redirects (`303`) to `/`. |
| `POST /harvest` (`add_harvest`) | Validates with `HarvestCreate`, computes `revenue = quantity_kg * price_per_kg`, appends harvest entry, saves JSON, logs info, redirects (`303`) to `/`. |
| `GET /crops/{crop_id}/report` (`view_crop_report`) | Fetches crop and metrics, renders `report.html` with `is_download=False`. |
| `GET /crops/{crop_id}/report/download` (`download_crop_report`) | Renders `report.html` with `is_download=True` (no buttons), passes HTML string into `pisa.CreatePDF(pdf_html, dest=pdf_buffer)`, raises `500` on `status.err`, otherwise returns `Response(media_type="application/pdf")` with `Content-Disposition: attachment`. |
| `POST /crops/{crop_id}/delete` (`delete_crop`) | Filters out matching crop, raises `404` if nothing was removed, renumbers remaining crops starting from `1`, updates `next_crop_id = len(crops) + 1`, saves JSON, logs deletion, redirects (`303`) to `/`. |

---

## 6. Templates

### 6.1 `templates/index.html`

- Uses Tailwind CSS CDN for responsive grid layout.
- Three top forms post to `/crops`, `/expenses`, and `/harvest`, pre-filling date inputs with `{{ today }}`.
- Number inputs hide browser up/down arrows using `[appearance:textfield]` and WebKit spin-button utilities.
- Crop budget input uses `step="1"` and `min="1"` to accept any whole-rupee value (e.g., `2123`).
- Crop cards render bold sequential numbers without `#` (`1. CropName`), category tags, `| dmy` dates, and `| inr` formatted amounts.

### 6.2 `templates/report.html`

- Uses plain embedded CSS (no Tailwind) so `xhtml2pdf` styles PDFs reliably.
- Uses `Rs.` instead of `₹` and `&bull;` instead of literal `•` for safe PDF font/encoding rendering.
- Summary table displays Total Expense, Remaining Balance, Total Revenue, Net Profit/Loss, Cost/Acre, and Profit/Acre using `| inr`.
- Renders Expense History and Harvest History tables with empty-state rows when no entries exist.
- Wraps **Download PDF** and **Back to Dashboard** buttons inside `{% if not is_download %}` so they are excluded from the downloaded PDF.

---

## 7. Edge Cases & Known Limitations

| Case | Current behaviour |
|---|---|
| Missing `data/farm_data.json` | `load_data()` returns `{"next_crop_id": 1, "crops": []}`; file is created on first save |
| Empty crop list | Dashboard shows dashed empty-state box |
| Invalid `crop_id` in URL/form | Returns HTTP `404 Not Found` |
| Budget exceeded | Logs `WARNING` in `logs/farm_log.log`; card highlights balance in red as "Over Budget" |
| PDF generation error | Logs `ERROR` and returns HTTP `500 Internal Server Error` |
| Simultaneous requests | Last write wins on `data/farm_data.json` |
