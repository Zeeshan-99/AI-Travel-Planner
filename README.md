# 🌍 AI Travel Planner

An end-to-end, LLM-powered travel planning app built with **Streamlit**. Enter your
destination, dates, budget style, and interests — get a complete, structured plan:

| Feature | What you get |
|---|---|
| 💰 **Budget** | Total + per-person/day cost, category breakdown chart, money-saving tips |
| 🏨 **Hotels** | 4–6 recommendations across price points with area, price/night, and why |
| 🗺️ **Attractions** | 8–12 picks matched to your interests, with fees, timing, and duration |
| 🗓️ **Daily itinerary** | Day-by-day, time-blocked activities with costs and local food suggestions |
| 🧭 **Maps** | Interactive Folium map with attraction (🔴) and hotel (🔵) markers, plus an optional origin → destination route line (🟢) with distance and estimated flight time |
| 🖼️ **Photo gallery** | Popular photos of the destination and each attraction (Wikipedia API, no key needed) |
| 🎒 **Packing list** | Weather/activity-aware checklist by category |
| 🧾 **Expense estimation** | Itemised cost table with grand total + 10% contingency |
| ⬇️ **Export** | Download the full plan as Markdown or JSON |

## Architecture

```
AI_Travel_Planner/
├── app.py                    # Streamlit UI
├── config/
│   └── settings.py           # Provider registry (base URLs, default models)
├── src/
│   ├── llm/provider.py       # One OpenAI-compatible client for ALL providers
│   ├── planner/
│   │   ├── schemas.py        # Pydantic models for the structured plan
│   │   ├── prompts.py        # System + user prompt templates
│   │   └── engine.py         # LLM call → JSON extraction → validation → repair retry
│   └── utils/
│       ├── geocode.py        # Nominatim fallback geocoding (cached)
│       ├── images.py         # Wikipedia photo gallery fetcher (cached)
│       └── maps.py           # Folium trip map + origin→destination route
├── requirements.txt
└── .env.example
```

Every provider is driven through its **OpenAI-compatible endpoint**, so a single
`openai` client handles Ollama, OpenAI, Anthropic, Gemini, Groq, and OpenRouter —
switching providers changes only the base URL, key, and model name. The LLM returns
strict JSON validated against Pydantic schemas, with one automatic repair round if
validation fails.

## Supported LLM providers

| Provider | Default model | API key |
|---|---|---|
| **Ollama** (default) | `gpt-oss:120b-cloud` | none (local server) |
| OpenAI | `gpt-4o-mini` | `OPENAI_API_KEY` |
| Anthropic (Claude) | `claude-sonnet-5` | `ANTHROPIC_API_KEY` |
| Google Gemini | `gemini-2.5-flash` | `GEMINI_API_KEY` |
| Groq | `llama-3.3-70b-versatile` | `GROQ_API_KEY` |
| OpenRouter | `anthropic/claude-sonnet-5` | `OPENROUTER_API_KEY` |

> ⚠️ **Note:** `qwen3-coder:480b-cloud` was retired by Ollama on **2026-07-15**
> (the API returns `410 Gone`). The default is now `gpt-oss:120b-cloud`; set any
> other model via `OLLAMA_MODEL` in `.env` or the sidebar's custom-model field.

## Setup

```bash
# 1. Create environment & install deps
python -m venv .venv && source .venv/bin/activate   # or: conda activate test_env
pip install -r requirements.txt

# 2. Configure (optional — Ollama works out of the box)
cp .env.example .env        # add API keys only for the cloud providers you use

# 3. Make sure Ollama is running (for the default provider)
ollama serve                # if not already running
ollama pull gpt-oss:120b-cloud

# 4. Run
streamlit run app.py
```

Open http://localhost:8501, fill in the trip details in the sidebar, and click
**✨ Generate Travel Plan**.

## Notes

- Maps use LLM-provided coordinates first, with OpenStreetMap **Nominatim** geocoding
  as a cached fallback — no Google Maps API key required.
- Costs are LLM estimates for planning purposes; always verify prices before booking.
- Generation takes ~30–90 s depending on the model; larger models give more
  realistic prices and itineraries.
