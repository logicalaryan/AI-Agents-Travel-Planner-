import asyncio
import os
import sys
import warnings
from dotenv import load_dotenv

load_dotenv()
os.environ.setdefault("APP_MODE", "test")

from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps import App
from google.adk.artifacts import InMemoryArtifactService
from google.adk.auth.credential_service.in_memory_credential_service import (
    InMemoryCredentialService,
)
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agent import (
    attractions_agent,
    flight_agent,
    hotel_agent,
    query_flights_simple,
    query_hotels,
    root_agent,
)
from agents.config import APP_MODE, MODEL
from agents.root.agent import get_weather_fallback

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=UserWarning, module=r"google\.adk\..*")


def run_offline_checks():
    assert len(query_flights_simple("New York", "London", "01-01")) == 1
    assert query_flights_simple("New York", "London", "01-01")[0]["flight_number"] == "AF141"
    assert len(query_flights_simple("Atlantis", "London", "01-01")) == 0
    assert len(query_hotels(city="Paris", max_price=100)) == 1
    assert query_hotels(city="Paris", max_price=100)[0]["name"] == "Eiffel Stay"
    assert len(query_hotels(city="newyork")) == 1
    assert "Paris" in get_weather_fallback("Paris")
    assert "no cached forecast" in get_weather_fallback("London")
    print("[PASS] Offline tool ground-truth checks")


async def _run_agent_query(agent, user_input: str):
    app = App(
        name="TravelPlanner",
        root_agent=agent,
        context_cache_config=ContextCacheConfig(),
    )
    session_service = InMemorySessionService()
    session = await session_service.create_session(app_name="TravelPlanner", user_id="user_1")
    runner = Runner(
        app=app,
        session_service=session_service,
        artifact_service=InMemoryArtifactService(),
        credential_service=InMemoryCredentialService(),
    )
    content = types.Content(role="user", parts=[types.Part.from_text(text=user_input)])

    called_tools = []
    texts = []
    try:
        async for event in runner.run_async(
            user_id="user_1",
            session_id=session.id,
            new_message=content,
        ):
            for fc in event.get_function_calls():
                called_tools.append(fc.name)
            if event.content and event.content.parts:
                text = "".join(part.text for part in event.content.parts if part.text)
                if text:
                    print(f"[{event.author}]: {text}")
                    texts.append(text)
    finally:
        await runner.close()

    return "\n".join(texts), called_tools


async def run_cli_attractions():
    reply, _ = await _run_agent_query(attractions_agent, "What are the best places to visit in Paris?")
    low = reply.lower()
    assert "eiffel" in low or "louvre" in low, "attractions_agent missed core Paris landmarks"
    print("[PASS] attractions_agent answer verified")


async def run_cli_flights():
    reply, tools = await _run_agent_query(flight_agent, "Show flights from New York to London on 01-01")
    low = reply.lower()
    assert "query_flights_simple" in tools, f"Expected query_flights_simple call, got {tools}"
    assert "af141" in low and "air france" in low, "flight_agent did not return ground-truth AF141"
    print("[PASS] flight_agent answer verified")


async def run_cli_hotels():
    reply, tools = await _run_agent_query(hotel_agent, "Show hotels in Paris under $100")
    low = reply.lower()
    assert "query_hotels" in tools, f"Expected query_hotels call, got {tools}"
    assert "eiffel stay" in low and "95" in low, "hotel_agent did not return ground-truth Eiffel Stay ($95)"
    print("[PASS] hotel_agent answer verified")


async def run_cli_root():
    reply, tools = await _run_agent_query(root_agent, "Plan a complete trip from New York to London on 01-01")
    low = reply.lower()
    for required in ("flight_agent", "hotel_agent", "attractions_agent", "weather_agent"):
        assert required in tools, f"root_agent skipped {required}; called: {tools}"
    assert "af141" in low, "root_agent itinerary missing flight AF141"
    assert "eiffelbb stay" in low or "hotelaa lumiere" in low, "root_agent itinerary missing London hotels"
    print("[PASS] root_agent orchestration & ground-truth itinerary verified")


async def main():
    print(f"Running tests [{APP_MODE} mode | model: {MODEL} | rate limit: <15 RPM]")
    run_offline_checks()
    tests = [
        ("attractions_agent", run_cli_attractions),
        ("flight_agent", run_cli_flights),
        ("hotel_agent", run_cli_hotels),
        ("root_agent", run_cli_root),
    ]
    failures = []
    for name, fn in tests:
        print(f"\n--- Running {name} ---")
        try:
            await fn()
        except Exception as e:
            print(f"[FAIL - {name}]: {type(e).__name__}: {e}")
            failures.append((name, e))

    if failures:
        print(f"\n{len(failures)} check(s) failed.")
        sys.exit(1)
    print("\nAll checks passed!")


if __name__ == "__main__":
    asyncio.run(main())
