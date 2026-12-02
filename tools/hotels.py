import json
import os
import re
from typing import Optional

HOTELS_JSON_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "mock_hotels.json")


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _load_hotels():
    if not os.path.exists(HOTELS_JSON_PATH):
        return None, f"Error: Hotel dataset file is missing at '{HOTELS_JSON_PATH}'."
    try:
        with open(HOTELS_JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        for hotel in data:
            hotel["city_normalized"] = _normalize(hotel.get("city", ""))
        return data, None
    except json.JSONDecodeError as e:
        return None, f"Error: Hotel dataset file is invalid JSON ({e})."
    except Exception as e:
        return None, f"Error: Could not load hotel dataset ({e})."


def query_hotels(
    city: Optional[str] = None,
    min_rating: Optional[float] = None,
    max_price: Optional[float] = None,
):
    """
    Returns hotel details filtered by city, minimum rating, and maximum price.
    city: str - partial or full name of the city (case-insensitive, space/punctuation-insensitive)
    min_rating: float - minimum rating threshold
    max_price: float - maximum price per night
    """
    hotels_data, error = _load_hotels()
    if error:
        return [{"error": error}]

    results = []
    norm_query = _normalize(city) if city else None
    for hotel in hotels_data:
        norm_city = hotel.get("city_normalized", "")
        if norm_query and norm_query not in norm_city and norm_city not in norm_query:
            continue
        if min_rating is not None and hotel.get("rating", 0) < min_rating:
            continue
        if max_price is not None and hotel.get("price", float("inf")) > max_price:
            continue
        results.append(hotel)
    return results
