from google.adk.agents.llm_agent import Agent
from tools.flights import query_flights_simple

from ..config import MODEL, SAFETY_CONFIG, throttle_llm
from .prompt import DESCRIPTION, INSTRUCTION

flight_agent = Agent(
    model=MODEL,
    name="flight_agent",
    description=DESCRIPTION,
    instruction=INSTRUCTION,
    tools=[query_flights_simple],
    before_model_callback=throttle_llm,
    generate_content_config=SAFETY_CONFIG,
)
