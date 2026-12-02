import asyncio
import os
import warnings
from dotenv import load_dotenv
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps.app import App
from google.adk.artifacts.in_memory_artifact_service import InMemoryArtifactService
from google.adk.auth.credential_service.in_memory_credential_service import (
    InMemoryCredentialService,
)
from google.adk.runners import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai import types

load_dotenv()
os.environ.setdefault("APP_MODE", "demo")

from agent import root_agent
from agents.config import APP_MODE, MODEL

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=UserWarning, module=r"google\.adk\..*")
warnings.filterwarnings("ignore", message=r".*non-text parts in the response.*")

api_key = os.getenv("GOOGLE_API_KEY")


async def run_cli():
    app = App(
        name="TravelPlanner",
        root_agent=root_agent,
        context_cache_config=ContextCacheConfig(),
    )
    session_service = InMemorySessionService()
    artifact_service = InMemoryArtifactService()
    credential_service = InMemoryCredentialService()

    session = await session_service.create_session(
        app_name="TravelPlanner",
        user_id="user_1",
    )

    runner = Runner(
        app=app,
        session_service=session_service,
        artifact_service=artifact_service,
        credential_service=credential_service,
    )

    print(f"AI Travel Planner CLI ready [{APP_MODE} mode | model: {MODEL}]. Type 'exit' or 'quit' to stop.")
    try:
        while True:
            user_input = input("\nYou: ").strip()
            if not user_input or user_input.lower() in {"exit", "quit"}:
                break

            content = types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_input)],
            )
            async for event in runner.run_async(
                user_id="user_1",
                session_id=session.id,
                new_message=content,
            ):
                if event.content and event.content.parts:
                    text = "".join(p.text for p in event.content.parts if p.text)
                    if text:
                        print(f"[{event.author}]: {text}")
    finally:
        await runner.close()


if __name__ == "__main__":
    asyncio.run(run_cli())
