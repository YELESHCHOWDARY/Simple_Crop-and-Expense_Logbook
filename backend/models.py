from datetime import date
from enum import Enum
from pydantic import BaseModel, Field


class ExpenseCategory(str, Enum):
    seed = "seed"
    fertilizer = "fertilizer"
    pesticide = "pesticide"
    labor = "labor"
    irrigation = "irrigation"


class CropCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    field_name: str = Field(..., min_length=2, max_length=50)
    acres: float = Field(..., gt=0)
    planted_date: date
    budget: float = Field(default=20000.0, gt=0)


class ExpenseCreate(BaseModel):
    category: ExpenseCategory
    amount: float = Field(..., gt=0)
    note: str = Field(default="", max_length=120)
    expense_date: date


class HarvestCreate(BaseModel):
    quantity_kg: float = Field(..., gt=0)
    price_per_kg: float = Field(..., gt=0)
    harvest_date: date

class CropUpdate(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    field_name: str = Field(..., min_length=2, max_length=50)
    acres: float = Field(..., gt=0)
    planted_date: date
    budget: float = Field(..., gt=0)

