"""Prompt templates for travel-plan generation."""
import json

from src.planner.schemas import TravelPlan

SYSTEM_PROMPT = """You are an expert travel planner with deep knowledge of destinations
worldwide: realistic prices, opening hours, neighbourhoods, local transport, food and
culture. You produce practical, realistic plans with sensible cost estimates in the
requested currency.

You ALWAYS respond with a single valid JSON object and nothing else - no markdown fences,
no commentary. All prices must be realistic for the destination and travel style.
For every hotel and attraction include approximate latitude and longitude coordinates."""

USER_PROMPT_TEMPLATE = """Create a complete travel plan with these details:

- Origin: {origin}
- Destination: {destination}
- Trip length: {days} days, starting around {start_date}
- Travelers: {travelers}
- Travel style / budget level: {budget_style}
- Approximate total budget: {budget_hint}
- Interests: {interests}
- Currency for ALL costs: {currency}
- Extra notes from the traveler: {notes}

Requirements:
1. budget: total cost, per-person-per-day cost, and a breakdown by category
   (flights/transport to destination, accommodation, food, local transport,
   activities, shopping, misc) plus money-saving tips.
2. hotels: 4-6 real, well-known hotels/hostels across price points matching the
   travel style, each with area, realistic price per night in {currency},
   category, why recommended, and latitude/longitude.
3. attractions: 8-12 top attractions matching the interests, each with a short
   description, entry fee in {currency}, best time to visit, typical visit
   duration in hours, and latitude/longitude.
4. daily_itinerary: exactly {days} day plans. Each day has a theme and 3-5
   time-blocked activities (morning/afternoon/evening) with realistic costs,
   a meal suggestion featuring local food, and a daily cost estimate.
   Group nearby places on the same day to minimise travel time.
5. packing_list: categories (Clothing, Documents, Electronics, Toiletries,
   Health, Misc) with items tailored to the destination's weather in that
   season and the planned activities.
6. expense_estimation: an itemised table (flights, hotel x nights, food x days,
   transport, each major activity, etc.) with unit costs, a grand total, and a
   total including a 10% contingency. It must be consistent with the budget section.
7. local_tips: 5-8 practical tips (safety, etiquette, scams to avoid, transport
   cards, tipping, SIM/eSIM, best apps).

Return JSON matching EXACTLY this schema (field names and nesting):
{schema}
"""


def build_user_prompt(*, origin: str, destination: str, days: int, start_date: str,
                      travelers: str, budget_style: str, budget_hint: str,
                      interests: str, currency: str, notes: str) -> str:
    schema = json.dumps(TravelPlan.model_json_schema(), indent=1)
    return USER_PROMPT_TEMPLATE.format(
        origin=origin or "not specified",
        destination=destination,
        days=days,
        start_date=start_date,
        travelers=travelers,
        budget_style=budget_style,
        budget_hint=budget_hint or "not specified - infer from travel style",
        interests=interests or "general sightseeing",
        currency=currency,
        notes=notes or "none",
        schema=schema,
    )


FIX_JSON_PROMPT = """The JSON you returned failed validation with this error:

{error}

Return the corrected, complete JSON object only - no commentary, no markdown fences."""
