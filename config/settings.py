"""Provider registry and app settings.

Every provider is accessed through its OpenAI-compatible endpoint, so a
single client library (`openai`) drives Ollama, OpenAI, Anthropic, Gemini,
Groq and OpenRouter alike. Switching providers only changes base_url,
api_key and model name.
"""
import os

from dotenv import load_dotenv

load_dotenv()

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

# NOTE: qwen3-coder:480b-cloud was retired by Ollama on 2026-07-15
# (the API returns "410 Gone"). gpt-oss:120b-cloud is the default
# replacement; override with OLLAMA_MODEL in .env.
PROVIDERS = {
    "ollama": {
        "label": "Ollama (local / cloud models)",
        "base_url": f"{OLLAMA_HOST}/v1",
        "api_key_env": None,  # Ollama needs no key; SDK requires a placeholder
        "default_model": os.getenv("OLLAMA_MODEL", "gpt-oss:120b-cloud"),
        "model_suggestions": [
            "gpt-oss:120b-cloud",
            "glm-5.2:cloud",
            "deepseek-v4-pro:cloud",
            "llama3.2:3b",
        ],
    },
    "openai": {
        "label": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "api_key_env": "OPENAI_API_KEY",
        "default_model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "model_suggestions": ["gpt-4o-mini", "gpt-4o"],
    },
    "anthropic": {
        "label": "Anthropic (Claude)",
        "base_url": "https://api.anthropic.com/v1/",
        "api_key_env": "ANTHROPIC_API_KEY",
        "default_model": os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5"),
        "model_suggestions": ["claude-sonnet-5", "claude-haiku-4-5-20251001"],
    },
    "gemini": {
        "label": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "api_key_env": "GEMINI_API_KEY",
        "default_model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        "model_suggestions": ["gemini-2.5-flash", "gemini-2.5-pro"],
    },
    "groq": {
        "label": "Groq",
        "base_url": "https://api.groq.com/openai/v1",
        "api_key_env": "GROQ_API_KEY",
        "default_model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        "model_suggestions": ["llama-3.3-70b-versatile", "mixtral-8x7b-32768"],
    },
    "openrouter": {
        "label": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "api_key_env": "OPENROUTER_API_KEY",
        "default_model": os.getenv("OPENROUTER_MODEL", "anthropic/claude-sonnet-5"),
        "model_suggestions": [
            "anthropic/claude-sonnet-5",
            "openai/gpt-4o-mini",
            "meta-llama/llama-3.3-70b-instruct",
        ],
    },
}

DEFAULT_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")

CURRENCIES = ["USD", "EUR", "GBP", "INR", "JPY", "AUD", "CAD", "SGD", "AED"]
BUDGET_STYLES = ["Backpacker", "Budget", "Mid-range", "Comfort", "Luxury"]
INTEREST_OPTIONS = [
    "History & Culture", "Food & Street Food", "Nature & Hiking",
    "Beaches", "Museums & Art", "Nightlife", "Shopping",
    "Adventure Sports", "Photography", "Family / Kids",
    "Religious Sites", "Local Experiences",
]
