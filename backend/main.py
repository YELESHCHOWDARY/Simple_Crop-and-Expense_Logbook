from collections import defaultdict
from datetime import date
from io import BytesIO
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from xhtml2pdf import pisa

from backend.logger_config import get_logger
from backend.models import CropCreate, ExpenseCategory, ExpenseCreate, HarvestCreate
from backend.storage import load_data, save_data

app = FastAPI(title="Simple Crop & Expense Logbook API")
logger = get_logger()
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent.parent / "templates"))


def format_dmy(date_str: str) -> str:
    try:
        return date.fromisoformat(str(date_str)).strftime("%d-%m-%Y")
    except ValueError:
        return str(date_str)


def format_inr(value) -> str:
    try:
        num = float(value)
    except (ValueError, TypeError):
        return str(value)
    sign = "-" if num < 0 else ""
    integer_part, decimal_part = f"{abs(num):.2f}".split(".")
    if len(integer_part) > 3:
        last3 = integer_part[-3:]
        rest = integer_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        integer_part = ",".join(groups) + "," + last3
    return f"{sign}{integer_part}.{decimal_part}"


templates.env.filters["dmy"] = format_dmy
templates.env.filters["inr"] = format_inr


def get_crop(data: dict, crop_id: int) -> dict:
    crop = next((c for c in data["crops"] if c["id"] == crop_id), None)
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")
    return crop


def compute_metrics(crop: dict) -> dict:
    by_cat = defaultdict(float)
    for e in crop["expenses"]:
        by_cat[e["category"]] += e["amount"]
    exp = sum(by_cat.values())
    rev = sum(h["revenue"] for h in crop["harvests"])
    bal, net = crop["budget"] - exp, rev - exp
    state = (
        ("Net Profit", "bg-emerald-50/80 border border-emerald-200", "text-emerald-700", "+", "border-l-emerald-500")
        if net > 0 else
        ("Net Loss", "bg-red-50/80 border border-red-200", "text-red-700", "-", "border-l-red-500")
        if net < 0 else
        ("Break-even", "bg-slate-50 border border-slate-200", "text-slate-600", "", "border-l-slate-300")
    )
    return {
        "by_cat": dict(by_cat), "exp": exp, "rev": rev, "bal": bal, "net": net,
        "over": bal < 0, "label": state[0], "card_cls": state[1],
        "txt_cls": state[2], "sign": state[3], "accent": state[4],
    }


@app.get("/", response_class=HTMLResponse)
def serve_dashboard(request: Request):
    crops = load_data()["crops"]
    cards = [{"crop": c, "m": compute_metrics(c)} for c in crops]
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"today": str(date.today()), "crops": crops, "cards": cards},
    )


@app.post("/crops")
def add_crop(name: str = Form(...), field_name: str = Form(...), acres: float = Form(...), budget: float = Form(...), planted_date: date = Form(...)):
    crop = CropCreate(name=name, field_name=field_name, acres=acres, budget=budget, planted_date=planted_date)
    data = load_data()
    cid = data["next_crop_id"]
    data["crops"].append({
        "id": cid, "name": crop.name, "field_name": crop.field_name,
        "acres": crop.acres, "planted_date": str(crop.planted_date),
        "budget": crop.budget, "expenses": [], "harvests": [],
    })
    data["next_crop_id"] += 1
    save_data(data)
    logger.info(f"Created crop {cid}: {crop.name} ({crop.field_name})")
    return RedirectResponse("/", status_code=303)


@app.post("/expenses")
def add_expense(crop_id: int = Form(...), category: ExpenseCategory = Form(...), amount: float = Form(...), note: str = Form(""), expense_date: date = Form(...)):
    exp = ExpenseCreate(category=category, amount=amount, note=note, expense_date=expense_date)
    data = load_data()
    crop = get_crop(data, crop_id)
    crop["expenses"].append({
        "category": exp.category.value, "amount": exp.amount,
        "note": exp.note, "expense_date": str(exp.expense_date),
    })
    save_data(data)
    spent = sum(e["amount"] for e in crop["expenses"])
    if spent > crop["budget"]:
        logger.warning(f"BUDGET EXCEEDED | {crop['name']}: ₹{spent:.2f} > ₹{crop['budget']:.2f}")
    else:
        logger.info(f"Added expense for {crop['name']}: {exp.category.value} - ₹{exp.amount:.2f}")
    return RedirectResponse("/", status_code=303)


@app.post("/harvest")
def add_harvest(crop_id: int = Form(...), quantity_kg: float = Form(...), price_per_kg: float = Form(...), harvest_date: date = Form(...)):
    h = HarvestCreate(quantity_kg=quantity_kg, price_per_kg=price_per_kg, harvest_date=harvest_date)
    data = load_data()
    crop = get_crop(data, crop_id)
    revenue = h.quantity_kg * h.price_per_kg
    crop["harvests"].append({
        "quantity_kg": h.quantity_kg, "price_per_kg": h.price_per_kg,
        "revenue": revenue, "harvest_date": str(h.harvest_date),
    })
    save_data(data)
    logger.info(f"Recorded harvest for {crop['name']}: {h.quantity_kg} kg @ ₹{h.price_per_kg:.2f}/kg (₹{revenue:.2f})")
    return RedirectResponse("/", status_code=303)


@app.get("/crops/{crop_id}/report", response_class=HTMLResponse)
def view_crop_report(request: Request, crop_id: int):
    crop = get_crop(load_data(), crop_id)
    return templates.TemplateResponse(
        request=request,
        name="report.html",
        context={"crop": crop, "m": compute_metrics(crop), "is_download": False},
    )


@app.get("/crops/{crop_id}/report/download")
def download_crop_report(crop_id: int):
    crop = get_crop(load_data(), crop_id)
    pdf_html = templates.get_template("report.html").render(
        crop=crop, m=compute_metrics(crop), is_download=True
    )
    pdf_buffer = BytesIO()
    status = pisa.CreatePDF(pdf_html, dest=pdf_buffer)
    if status.err:
        logger.error(f"PDF generation failed for crop {crop_id}: {crop['name']}")
        raise HTTPException(status_code=500, detail="PDF generation failed")

    filename = f"{crop['name'].strip().lower().replace(' ', '_')}_report.pdf"
    logger.info(f"Downloaded PDF report: {filename}")
    return Response(
        content=pdf_buffer.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/crops/{crop_id}/delete")
def delete_crop(crop_id: int):
    data = load_data()
    before = len(data["crops"])
    data["crops"] = [c for c in data["crops"] if c["id"] != crop_id]
    if len(data["crops"]) == before:
        raise HTTPException(status_code=404, detail="Crop not found")
    for idx, c in enumerate(data["crops"], start=1):
        c["id"] = idx
    data["next_crop_id"] = len(data["crops"]) + 1
    save_data(data)
    logger.info(f"Deleted crop {crop_id} and renumbered remaining {len(data['crops'])} crop(s)")
    return RedirectResponse("/", status_code=303)
