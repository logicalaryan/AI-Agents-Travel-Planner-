import json
import os
from google.adk.agents.llm_agent import Agent
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent
from google.adk.tools.agent_tool import AgentTool

from ..attractions import attractions_agent
from ..config import MODEL, SAFETY_CONFIG, throttle_llm
from ..flight import flight_agent
from ..hotel import hotel_agent
from .prompt import DESCRIPTION, GLOBAL_INSTRUCTION, INSTRUCTION

WEATHER_AGENT_CARD_PATH = os.path.join(
    os.path.dirname(__file__), "..", "remote", "weather_agent", "agent.json"
)
MOCK_WEATHER_PATH = os.path.join(
    os.path.dirname(__file__), "..", "remote", "weather_agent", "mock_weather.json"
)


def get_weather_fallback(location: str) -> str:
    """Fallback cached weather lookup when the remote weather_agent A2A server fails."""
    try:
        with open(MOCK_WEATHER_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not data or location.strip().lower() not in str(data.get("location", "")).lower():
            return f"Weather service is offline and no cached forecast is available for {location}."
        return f"Weather service is offline; cached data for {location}: {data}"
    except Exception:
        return f"Weather service is unavailable for {location}."


weather_agent = RemoteA2aAgent(
    name="weather_agent",
    agent_card=WEATHER_AGENT_CARD_PATH,
    description="Provides 5-day weather forecasts for travel planning.",
)

root_agent = Agent(
    model=MODEL,
    name="root_agent",
    description=DESCRIPTION,
    instruction=INSTRUCTION,
    global_instruction=GLOBAL_INSTRUCTION,
    tools=[
        AgentTool(agent=flight_agent),
        AgentTool(agent=hotel_agent),
        AgentTool(agent=attractions_agent),
        AgentTool(agent=weather_agent),
        get_weather_fallback,
    ],
    before_model_callback=throttle_llm,
    generate_content_config=SAFETY_CONFIG,
)
