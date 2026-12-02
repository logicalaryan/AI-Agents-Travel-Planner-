from google.adk.agents.llm_agent import Agent
from tools.hotels import query_hotels

from ..config import MODEL, SAFETY_CONFIG, throttle_llm
from .prompt import DESCRIPTION, INSTRUCTION

hotel_agent = Agent(
    model=MODEL,
    name="hotel_agent",
    description=DESCRIPTION,
    instruction=INSTRUCTION,
    tools=[query_hotels],
    before_model_callback=throttle_llm,
    generate_content_config=SAFETY_CONFIG,
)
