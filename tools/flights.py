import json
import os

FLIGHTS_DATASET_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "flights_dataset.json")


def query_flights(
    departure_city: str = None,
    arrival_city: str = None,
    date: str = None,
    start_date: str = None,
    end_date: str = None,
    month: str = None,
):
    try:
        with open(FLIGHTS_DATASET_PATH, "r", encoding="utf-8") as f:
            flights = json.load(f)

        results = []
        for flight in flights:
            if departure_city and flight.get("departure_city", "").strip().lower() != departure_city.strip().lower():
                continue
            if arrival_city and flight.get("arrival_city", "").strip().lower() != arrival_city.strip().lower():
                continue

            dep_time = flight.get("departure_time", "")
            flight_date = dep_time.split(" ")[0] if " " in dep_time else dep_time

            if date and flight_date != date.strip():
                continue
            if month and not flight_date.startswith(f"{month.strip().zfill(2)}-"):
                continue
            if start_date and end_date and not (start_date.strip() <= flight_date <= end_date.strip()):
                continue

            results.append(flight)
        return results
    except Exception:
        return []


def query_flights_simple(departure_city: str, arrival_city: str, date: str):
    """Query flights based on departure city, arrival city, and date (MM-DD format)."""
    try:
        return query_flights(departure_city=departure_city, arrival_city=arrival_city, date=date)
    except Exception:
        return []
