"""Plan generation: prompt -> LLM -> robust JSON extraction -> validated TravelPlan."""
import json
import re

from pydantic import ValidationError

from src.llm.provider import LLMClient
from src.planner.prompts import FIX_JSON_PROMPT, SYSTEM_PROMPT, build_user_prompt
from src.planner.schemas import TravelPlan


def extract_json(text: str) -> dict:
    """Pull the first JSON object out of an LLM response, tolerating
    markdown fences and surrounding prose."""
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("No JSON object found in the model response.")
        text = text[start:end + 1]
    return json.loads(text)


def generate_plan(client: LLMClient, *, origin: str, destination: str, days: int,
                  start_date: str, travelers: str, budget_style: str,
                  budget_hint: str, interests: str, currency: str,
                  notes: str, temperature: float = 0.7) -> TravelPlan:
    user_prompt = build_user_prompt(
        origin=origin, destination=destination, days=days, start_date=start_date,
        travelers=travelers, budget_style=budget_style, budget_hint=budget_hint,
        interests=interests, currency=currency, notes=notes,
    )
    raw = client.chat(SYSTEM_PROMPT, user_prompt, temperature=temperature, json_mode=True)

    try:
        return TravelPlan.model_validate(extract_json(raw))
    except (ValueError, ValidationError) as first_error:
        # One repair round: show the model its own output + the error.
        repair = client.chat(
            SYSTEM_PROMPT,
            user_prompt
            + "\n\nYour previous response:\n"
            + raw[:12000]
            + "\n\n"
            + FIX_JSON_PROMPT.format(error=str(first_error)[:2000]),
            temperature=0.2,
            json_mode=True,
        )
        return TravelPlan.model_validate(extract_json(repair))


def plan_to_markdown(plan: TravelPlan) -> str:
    """Render the plan as a shareable markdown document."""
    cur = plan.budget.currency
    lines = [
        f"# Travel Plan: {plan.destination}",
        "",
        plan.overview,
        "",
        f"**Best time note:** {plan.best_time_note}" if plan.best_time_note else "",
        "",
        f"## Budget ({cur})",
        f"- **Total:** {plan.budget.total:,.0f} {cur}",
        f"- **Per person / day:** {plan.budget.per_person_per_day:,.0f} {cur}",
        "",
        "| Category | Amount | Notes |",
        "|---|---:|---|",
    ]
    for b in plan.budget.breakdown:
        lines.append(f"| {b.category} | {b.amount:,.0f} | {b.notes} |")
    if plan.budget.money_saving_tips:
        lines += ["", "**Money-saving tips:**"]
        lines += [f"- {t}" for t in plan.budget.money_saving_tips]

    lines += ["", "## Hotels", "", "| Hotel | Area | Category | Price/night |", "|---|---|---|---:|"]
    for h in plan.hotels:
        lines.append(f"| {h.name} | {h.area} | {h.category} | {h.price_per_night:,.0f} {cur} |")

    lines += ["", "## Attractions"]
    for a in plan.attractions:
        fee = f"{a.entry_fee:,.0f} {cur}" if a.entry_fee else "Free"
        lines.append(f"- **{a.name}** ({fee}, ~{a.duration_hours:g}h) - {a.description}")

    lines += ["", "## Daily Itinerary"]
    for d in plan.daily_itinerary:
        lines += ["", f"### Day {d.day}: {d.theme}"]
        for act in d.activities:
            cost = f" ({act.estimated_cost:,.0f} {cur})" if act.estimated_cost else ""
            lines.append(f"- **{act.time}** - {act.title}{cost}. {act.details}")
        if d.meals_suggestion:
            lines.append(f"- *Food:* {d.meals_suggestion}")
        lines.append(f"- *Day cost:* ~{d.daily_cost_estimate:,.0f} {cur}")

    lines += ["", "## Packing List"]
    for cat in plan.packing_list:
        lines.append(f"- **{cat.category}:** " + ", ".join(cat.items))

    e = plan.expense_estimation
    lines += ["", f"## Expense Estimation ({e.currency})", "",
              "| Item | Qty | Unit cost | Total |", "|---|---|---:|---:|"]
    for r in e.rows:
        lines.append(f"| {r.item} | {r.quantity} | {r.unit_cost:,.0f} | {r.total_cost:,.0f} |")
    lines += ["", f"**Grand total:** {e.grand_total:,.0f} {e.currency}",
              f"**With {e.contingency_percent:g}% contingency:** {e.total_with_contingency:,.0f} {e.currency}"]

    if plan.local_tips:
        lines += ["", "## Local Tips"]
        lines += [f"- {t}" for t in plan.local_tips]

    return "\n".join(line for line in lines if line is not None)
