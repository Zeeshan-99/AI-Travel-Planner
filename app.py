"""AI Travel Planner - Streamlit app.

Run:  streamlit run app.py
"""
import datetime as dt
import json
import os

import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from config.settings import (BUDGET_STYLES, CURRENCIES, DEFAULT_PROVIDER,
                             INTEREST_OPTIONS, PROVIDERS)
from src.llm.provider import LLMClient
from src.planner.engine import generate_plan, plan_to_markdown
from src.utils.images import fetch_gallery
from src.utils.maps import build_trip_map, get_route


@st.cache_data(ttl=3600, show_spinner=False)
def cached_gallery(destination: str, names: tuple[str, ...]):
    return fetch_gallery(destination, names)

st.set_page_config(page_title="AI Travel Planner", page_icon="🌍", layout="wide")

st.title("🌍 AI Travel Planner")
st.caption("Budget • Hotels • Attractions • Daily itinerary • Maps • Packing list • Expenses")

# ----------------------------- Sidebar: LLM settings -----------------------------
with st.sidebar:
    st.header("⚙️ LLM Settings")

    provider_keys = list(PROVIDERS)
    default_idx = provider_keys.index(DEFAULT_PROVIDER) if DEFAULT_PROVIDER in provider_keys else 0
    provider = st.selectbox("Provider", provider_keys, index=default_idx,
                            format_func=lambda p: PROVIDERS[p]["label"])
    cfg = PROVIDERS[provider]

    model_options = list(cfg["model_suggestions"])
    if cfg["default_model"] not in model_options:
        model_options.insert(0, cfg["default_model"])
    model = st.selectbox("Model", model_options,
                         index=model_options.index(cfg["default_model"]))
    custom_model = st.text_input("Custom model (optional)", "",
                                 help="Overrides the dropdown, e.g. any Ollama tag")
    if custom_model.strip():
        model = custom_model.strip()

    api_key = ""
    if cfg["api_key_env"]:
        if os.getenv(cfg["api_key_env"]):
            st.success(f"{cfg['api_key_env']} loaded from .env")
        else:
            api_key = st.text_input(f"{cfg['api_key_env']}", type="password")
    else:
        st.info("Ollama runs locally - no API key needed.")

    temperature = st.slider("Creativity (temperature)", 0.0, 1.2, 0.7, 0.1)

    st.divider()
    st.header("🧳 Trip Details")
    origin = st.text_input("From (origin city)", placeholder="e.g. Mumbai")
    destination = st.text_input("Destination *", placeholder="e.g. Tokyo, Japan")
    col_a, col_b = st.columns(2)
    with col_a:
        days = st.number_input("Days", 1, 30, 5)
    with col_b:
        start_date = st.date_input("Start date", dt.date.today() + dt.timedelta(days=30))
    travelers = st.text_input("Travelers", "2 adults")
    budget_style = st.select_slider("Travel style", BUDGET_STYLES, value="Mid-range")
    currency = st.selectbox("Currency", CURRENCIES, index=0)
    budget_hint = st.text_input("Total budget (optional)", placeholder=f"e.g. 2500 {currency}")
    interests = st.multiselect("Interests", INTEREST_OPTIONS,
                               default=["History & Culture", "Food & Street Food"])
    notes = st.text_area("Anything else?", placeholder="e.g. vegetarian food, traveling with a toddler…")

    generate = st.button("✨ Generate Travel Plan", type="primary", use_container_width=True)

# ----------------------------- Generation -----------------------------
if generate:
    if not destination.strip():
        st.error("Please enter a destination.")
        st.stop()
    try:
        client = LLMClient(provider, model=model, api_key=api_key or None)
    except ValueError as e:
        st.error(str(e))
        st.stop()

    with st.spinner(f"Planning your {days}-day trip to {destination} with "
                    f"`{model}` — this can take a minute…"):
        try:
            plan = generate_plan(
                client,
                origin=origin, destination=destination, days=int(days),
                start_date=str(start_date), travelers=travelers,
                budget_style=budget_style, budget_hint=budget_hint,
                interests=", ".join(interests), currency=currency,
                notes=notes, temperature=temperature,
            )
            st.session_state["plan"] = plan
            st.session_state["origin"] = origin.strip()
        except Exception as e:
            st.error(f"Plan generation failed: {e}")
            st.stop()

plan = st.session_state.get("plan")
if not plan:
    st.info("👈 Fill in your trip details in the sidebar and click **Generate Travel Plan**.")
    st.stop()

cur = plan.budget.currency

# ----------------------------- Header metrics -----------------------------
st.subheader(f"Your trip to {plan.destination}")
st.write(plan.overview)
if plan.best_time_note:
    st.caption(f"🗓️ {plan.best_time_note}")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total budget", f"{plan.budget.total:,.0f} {cur}")
m2.metric("Per person / day", f"{plan.budget.per_person_per_day:,.0f} {cur}")
m3.metric("Days", len(plan.daily_itinerary))
m4.metric("Attractions", len(plan.attractions))

tab_budget, tab_itin, tab_hotels, tab_map, tab_gallery, tab_pack, tab_exp, tab_tips = st.tabs(
    ["💰 Budget", "🗓️ Itinerary", "🏨 Hotels", "🗺️ Attractions & Map",
     "🖼️ Photo Gallery", "🎒 Packing List", "🧾 Expenses", "💡 Tips & Export"])

# ----------------------------- Budget -----------------------------
with tab_budget:
    df = pd.DataFrame([b.model_dump() for b in plan.budget.breakdown])
    col1, col2 = st.columns([1, 1])
    with col1:
        st.dataframe(df.rename(columns={"category": "Category", "amount": f"Amount ({cur})",
                                        "notes": "Notes"}),
                     use_container_width=True, hide_index=True)
    with col2:
        st.bar_chart(df.set_index("category")["amount"], horizontal=True)
    if plan.budget.money_saving_tips:
        st.markdown("**💸 Money-saving tips**")
        for tip in plan.budget.money_saving_tips:
            st.markdown(f"- {tip}")

# ----------------------------- Itinerary -----------------------------
with tab_itin:
    for d in plan.daily_itinerary:
        with st.expander(f"**Day {d.day}: {d.theme}** — ~{d.daily_cost_estimate:,.0f} {cur}",
                         expanded=(d.day == 1)):
            for act in d.activities:
                cost = f" · 💵 {act.estimated_cost:,.0f} {cur}" if act.estimated_cost else ""
                st.markdown(f"**{act.time}** — {act.title}{cost}")
                if act.details:
                    st.markdown(f"&nbsp;&nbsp;&nbsp;&nbsp;{act.details}")
            if d.meals_suggestion:
                st.markdown(f"🍽️ **Food:** {d.meals_suggestion}")

# ----------------------------- Hotels -----------------------------
with tab_hotels:
    hdf = pd.DataFrame([{
        "Hotel": h.name, "Area": h.area, "Category": h.category,
        f"Price/night ({cur})": h.price_per_night, "Why": h.why_recommended,
    } for h in plan.hotels])
    st.dataframe(hdf, use_container_width=True, hide_index=True)

# ----------------------------- Attractions & Map -----------------------------
with tab_map:
    left, right = st.columns([1, 1])
    with left:
        for a in plan.attractions:
            fee = f"{a.entry_fee:,.0f} {cur}" if a.entry_fee else "Free"
            st.markdown(f"**{a.name}** · {fee} · ~{a.duration_hours:g}h"
                        + (f" · best: {a.best_time_to_visit}" if a.best_time_to_visit else ""))
            st.caption(a.description)
    with right:
        saved_origin = st.session_state.get("origin", "")
        show_route = st.checkbox(f"✈️ Show route from {saved_origin or 'origin'}",
                                 value=False, disabled=not saved_origin,
                                 help="Enter an origin city in the sidebar to enable")
        route = None
        if show_route and saved_origin:
            route = get_route(saved_origin, plan.destination)
            if route:
                r1, r2 = st.columns(2)
                r1.metric("Distance", f"{route[2]:,.0f} km")
                r2.metric("Est. flight time", f"~{route[2] / 800 + 0.75:.1f} h")
            else:
                st.warning(f"Could not geocode '{saved_origin}' — route not shown.")
        with st.spinner("Building map…"):
            trip_map = build_trip_map(plan, route=route, origin_name=saved_origin)
        if trip_map:
            st.markdown("🔴 attractions · 🔵 hotels" + (" · 🟢 origin" if route else ""))
            st_folium(trip_map, height=560, use_container_width=True, returned_objects=[])
        else:
            st.warning("Could not resolve coordinates for this destination.")

# ----------------------------- Photo gallery -----------------------------
with tab_gallery:
    st.markdown(f"**Popular sights in {plan.destination}** · photos from Wikipedia")
    with st.spinner("Fetching photos…"):
        gallery = cached_gallery(plan.destination,
                                 tuple(a.name for a in plan.attractions))
    if gallery:
        cols = st.columns(3)
        for i, (url, caption) in enumerate(gallery):
            with cols[i % 3]:
                st.image(url, caption=caption, use_container_width=True)
    else:
        st.info("No photos found for this destination.")

# ----------------------------- Packing list -----------------------------
with tab_pack:
    cols = st.columns(3)
    for i, cat in enumerate(plan.packing_list):
        with cols[i % 3]:
            st.markdown(f"**{cat.category}**")
            for item in cat.items:
                st.checkbox(item, key=f"pack_{cat.category}_{item}")

# ----------------------------- Expenses -----------------------------
with tab_exp:
    e = plan.expense_estimation
    edf = pd.DataFrame([{
        "Item": r.item, "Qty": r.quantity,
        f"Unit cost ({e.currency})": r.unit_cost,
        f"Total ({e.currency})": r.total_cost,
    } for r in e.rows])
    st.dataframe(edf, use_container_width=True, hide_index=True)
    c1, c2 = st.columns(2)
    c1.metric("Grand total", f"{e.grand_total:,.0f} {e.currency}")
    c2.metric(f"With {e.contingency_percent:g}% contingency",
              f"{e.total_with_contingency:,.0f} {e.currency}")

# ----------------------------- Tips & export -----------------------------
with tab_tips:
    if plan.local_tips:
        st.markdown("**💡 Local tips**")
        for tip in plan.local_tips:
            st.markdown(f"- {tip}")
    st.divider()
    md = plan_to_markdown(plan)
    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Download plan (Markdown)", md,
                       file_name=f"travel_plan_{plan.destination.replace(' ', '_')}.md",
                       mime="text/markdown", use_container_width=True)
    d2.download_button("⬇️ Download plan (JSON)", json.dumps(plan.model_dump(), indent=2),
                       file_name=f"travel_plan_{plan.destination.replace(' ', '_')}.json",
                       mime="application/json", use_container_width=True)
