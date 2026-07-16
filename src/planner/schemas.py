"""Pydantic models describing the structured travel plan the LLM returns."""
from pydantic import BaseModel, Field


class BudgetItem(BaseModel):
    category: str = Field(description="e.g. Flights, Accommodation, Food, Transport, Activities, Shopping, Misc")
    amount: float
    notes: str = ""


class Budget(BaseModel):
    currency: str
    total: float
    per_person_per_day: float
    breakdown: list[BudgetItem]
    money_saving_tips: list[str] = []


class Hotel(BaseModel):
    name: str
    area: str = Field(description="Neighbourhood / district")
    price_per_night: float
    category: str = Field(description="e.g. Hostel, 3-star, 4-star, Boutique, Luxury")
    why_recommended: str
    latitude: float | None = None
    longitude: float | None = None


class Attraction(BaseModel):
    name: str
    description: str
    entry_fee: float = 0
    best_time_to_visit: str = ""
    duration_hours: float = 2
    latitude: float | None = None
    longitude: float | None = None


class Activity(BaseModel):
    time: str = Field(description="e.g. Morning, 09:00-11:00")
    title: str
    details: str = ""
    estimated_cost: float = 0


class DayPlan(BaseModel):
    day: int
    theme: str = ""
    activities: list[Activity]
    meals_suggestion: str = ""
    daily_cost_estimate: float = 0


class PackingCategory(BaseModel):
    category: str = Field(description="e.g. Clothing, Documents, Electronics, Toiletries, Health")
    items: list[str]


class ExpenseRow(BaseModel):
    item: str
    quantity: str = "1"
    unit_cost: float
    total_cost: float


class ExpenseEstimation(BaseModel):
    currency: str
    rows: list[ExpenseRow]
    grand_total: float
    contingency_percent: float = 10
    total_with_contingency: float


class TravelPlan(BaseModel):
    destination: str
    overview: str = Field(description="2-3 sentence destination overview incl. weather for the travel period")
    best_time_note: str = ""
    budget: Budget
    hotels: list[Hotel]
    attractions: list[Attraction]
    daily_itinerary: list[DayPlan]
    packing_list: list[PackingCategory]
    expense_estimation: ExpenseEstimation
    local_tips: list[str] = []
