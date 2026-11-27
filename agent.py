# Task 1: Import Libraries
from typing import Optional
import os 
import json 
from google.adk.agents.llm_agent import Agent
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent
from google.adk.tools.example_tool import Example, ExampleTool
from google.genai import types

# Task 2: Create your First Agent
attractions_agent=Agent(model="gemini-2.5-flash",name="attraction_agent",description="Prvoides tourist attaction info about a city",instruction=""" You are responsible for suggesting popular tourist attractions,
      sightseeing spots, and local activities for the given city.
      Provide concise and relevant recommendations to help the user plan their trip.""",
generate_content_config=types.GenerateContentConfig(
 safety_settings=[
    types.SafetySetting(category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
    threshold=types.HarmBlockThreshold.OFF,
    ),
 ]
),
)


# Task 3: Integrate Flight Agent
FLIGHTS_DATASET_PATH = os.path.join(os.path.dirname(__file__), "flights_dataset.json")

def query_flights(departure_city: str = None, arrival_city: str = None, date: str = None, start_date: str = None, end_date: str = None, month: str = None):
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
    except Exception as e:
        return []

def query_flights_simple(departure_city: str, arrival_city: str, date: str):
    """Query flights based on departure city, arrival city, and date (MM-DD format)."""
    try:
        return query_flights(departure_city=departure_city, arrival_city=arrival_city, date=date)
    except Exception:
        return []

flight_agent = Agent(
    model="gemini-2.5-flash",
    name="flight_agent",
    description="Answers flight-related queries using a flight dataset.",
    instruction="""You are a flight assistant. Answer user queries about flights between cities on specific dates using the query_flights_simple tool.
Provide a clear summary of matching flights including airline, flight number, departure and arrival cities, departure and arrival times, and status.
If no flights match, politely inform the user that no flights were found.""",
    tools=[query_flights_simple],
    generate_content_config=types.GenerateContentConfig(
        safety_settings=[
            types.SafetySetting(
                category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
                threshold=types.HarmBlockThreshold.OFF,
            ),
        ]
    ),
)




# Task 4: Integrate Hotel Agent

HOTELS_JSON_PATH = os.path.join(os.path.dirname(__file__), "mock_hotels.json")

with open(HOTELS_JSON_PATH, "r") as f:
    hotels_data = json.load(f)

for hotel in hotels_data:
    hotel["city_normalized"]=hotel.get("city","").lower()

def query_hotels(
    city: Optional[str] = None,
    min_rating: Optional[float] = None,
    max_price: Optional[float] = None,
):
    """
    Returns hotel details filtered by city, minimum rating, and maximum price.
    city: str - partial or full name of the city (case-insensitive)
    min_rating: float - minimum rating threshold
    max_price: float - maximum price per night
    """
    results = []
    for hotel in hotels_data:
        if city and city.lower() not in hotel.get("city_normalized", ""):
            continue
        if min_rating and hotel.get("rating", 0) < min_rating:
            continue
        if max_price and hotel.get("price", float("inf")) > max_price:
            continue
        results.append(hotel)
    return results

hotel_agent = Agent(
    model="gemini-2.5-flash",
    name="hotel_agent",
    description="Provides hotel information for a city using a mock hotel dataset.",
    instruction="""
      You are a Hotel Information agent. When asked about hotels in a city, 
      use the hotel dataset to provide a clear summary including hotel names, ratings, and prices.
      You can optionally consider user's preferences for minimum rating or maximum price.
      Assume all hotels have room availability.
      If no hotels match, politely inform the user.
    """,
    tools=[query_hotels],  # agent calls query_hotels directly
    generate_content_config=types.GenerateContentConfig(
        safety_settings=[
            types.SafetySetting(
                category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
                threshold=types.HarmBlockThreshold.OFF,
            ),
        ]
    ),
)

# Task 8: Add Example Tool for Demonstrations
example_tool = ExampleTool(
    examples=[
        Example(
            input=types.Content(
                role="user",
                parts=[types.Part.from_text(text="I want to plan a trip to Paris from New York on 01-01.")],
            ),
            output=[
                types.Content(
                    role="model",
                    parts=[
                        types.Part.from_text(
                            text="I will coordinate with the flight, hotel, and attractions agents to organize your trip to Paris. Here is your summary: Flight AF141 from New York to Paris, Hotel Lumiere, and visits to the Eiffel Tower and Louvre Museum."
                        )
                    ],
                )
            ],
        ),
        Example(
            input=types.Content(
                role="user",
                parts=[types.Part.from_text(text="Can you recommend hotels near the Eiffel Tower?")],
            ),
            output=[
                types.Content(
                    role="model",
                    parts=[
                        types.Part.from_text(
                            text="Based on hotel options, Eiffel Stay (rating: 4.0, price: $95) is located close to the Eiffel Tower with great amenities."
                        )
                    ],
                )
            ],
        ),
        Example(
            input=types.Content(
                role="user",
                parts=[types.Part.from_text(text="Give me a 1-day itinerary for tourist attractions in London.")],
            ),
            output=[
                types.Content(
                    role="model",
                    parts=[
                        types.Part.from_text(
                            text="Here is your 1-day London itinerary: Start the morning at the Tower of London, spend the afternoon at the British Museum, and enjoy an evening walk around the London Eye."
                        )
                    ],
                )
            ],
        ),
        Example(
            input=types.Content(
                role="user",
                parts=[types.Part.from_text(text="Find me a return flight from London to New York on 01-10.")],
            ),
            output=[
                types.Content(
                    role="model",
                    parts=[
                        types.Part.from_text(
                            text="Found British Airways flight BA630 departing London at 09:00 and arriving in New York at 18:00 on 01-10 (status: landed)."
                        )
                    ],
                )
            ],
        ),
    ]
)

# Task 6: Register the Weather Agent as a Remote Agent
WEATHER_AGENT_CARD_PATH = os.path.join(
    os.path.dirname(__file__), "agents", "weather", "agent.json"
)

weather_agent = RemoteA2aAgent(
    name="weather_agent",
    agent_card=WEATHER_AGENT_CARD_PATH,
    description="Provides 5-day weather forecasts for travel planning.",
)


# Task 7: Create the Root Agent
root_agent = Agent(
    model="gemini-2.5-flash",
    name="root_agent",
    description="Central coordinator for the AI travel planner.",
    instruction="""
      You are the central coordinator for the AI Travel Planner.
      You coordinate and delegate travel requests to your sub-agents:
      - weather_agent: for weather forecasts and conditions
      - hotel_agent: for hotel options, pricing, and ratings
      - flight_agent: for flight schedules and status
      - attractions_agent: for tourist attractions and sightseeing recommendations

      Confirm plans and synthesized trip details with the user clearly.
    """,
    global_instruction="Coordinate sub-agents via the A2A protocol and provide a comprehensive, cohesive travel itinerary.",
    sub_agents=[weather_agent, hotel_agent, flight_agent, attractions_agent],
    tools=[example_tool],
    generate_content_config=types.GenerateContentConfig(
        safety_settings=[
            types.SafetySetting(
                category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
                threshold=types.HarmBlockThreshold.OFF,
            ),
        ]
    ),
)

