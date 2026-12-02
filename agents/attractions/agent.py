from google.adk.agents.llm_agent import Agent

from ..config import MODEL, SAFETY_CONFIG, throttle_llm
from .prompt import DESCRIPTION, INSTRUCTION

attractions_agent = Agent(
    model=MODEL,
    name="attractions_agent",
    description=DESCRIPTION,
    instruction=INSTRUCTION,
    before_model_callback=throttle_llm,
    generate_content_config=SAFETY_CONFIG,
)
