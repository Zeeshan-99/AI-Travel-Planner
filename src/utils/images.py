"""Fetch popular photos for the destination and its attractions.

Uses the Wikipedia API (no API key required): each place is searched and
the lead image of the best-matching page is used. Swap in Unsplash/Pexels
here later if higher-quality stock photos are wanted (both need API keys).
"""
from functools import lru_cache

import requests

WIKI_API = "https://en.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "ai-travel-planner/1.0 (personal project)"}


@lru_cache(maxsize=256)
def _page_image(query: str, size: int = 900) -> tuple[str, str] | None:
    """Return (image_url, page_title) for the top Wikipedia match of `query`."""
    try:
        r = requests.get(WIKI_API, params={
            "action": "query", "format": "json",
            "generator": "search", "gsrsearch": query, "gsrlimit": 1,
            "prop": "pageimages", "piprop": "thumbnail", "pithumbsize": size,
        }, headers=HEADERS, timeout=8)
        pages = r.json().get("query", {}).get("pages", {})
        for page in pages.values():
            thumb = page.get("thumbnail", {}).get("source")
            if thumb:
                return (thumb, page.get("title", query))
    except Exception:
        pass
    return None


def fetch_gallery(destination: str, attraction_names: tuple[str, ...],
                  limit: int = 12) -> list[tuple[str, str]]:
    """Photos of the destination plus its attractions: list of (url, caption)."""
    images: list[tuple[str, str]] = []
    seen: set[str] = set()

    hit = _page_image(destination)
    if hit:
        images.append((hit[0], f"📍 {destination}"))
        seen.add(hit[0])

    for name in attraction_names:
        if len(images) >= limit:
            break
        hit = _page_image(f"{name} {destination}") or _page_image(name)
        if hit and hit[0] not in seen:
            images.append((hit[0], name))
            seen.add(hit[0])

    return images
