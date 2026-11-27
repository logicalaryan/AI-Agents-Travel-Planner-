import asyncio
import warnings

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=UserWarning, module=r"google\.adk\..*")

from google.adk.apps import App
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.artifacts import InMemoryArtifactService
from google.adk.auth.credential_service.in_memory_credential_service import (
    InMemoryCredentialService,
)
from google.genai import types

from agent import attractions_agent

# Commented out for Task 2:
# from agent import flight_agent
# from agent import hotel_agent


async def run_cli_attractions():
    app = App(name="TravelPlanner", root_agent=attractions_agent)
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

    user_input = "What are the best places to visit in Paris?"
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
            text = "".join(part.text for part in event.content.parts if part.text)
            if text:
                print(f"[{event.author}]: {text}")

    await runner.close()


# --- Commented out for Task 2 (used in later tasks) ---
# async def run_cli_flights():
#     app = App(name="TravelPlanner", root_agent=flight_agent)
#     session_service = InMemorySessionService()
#     artifact_service = InMemoryArtifactService()
#     credential_service = InMemoryCredentialService()
#
#     session = await session_service.create_session(
#         app_name="TravelPlanner",
#         user_id="user_1",
#     )
#
#     runner = Runner(
#         app=app,
#         session_service=session_service,
#         artifact_service=artifact_service,
#         credential_service=credential_service,
#     )
#
#     user_input = "Show flights from New York to London on 01-01"
#     content = types.Content(
#         role="user",
#         parts=[types.Part.from_text(text=user_input)],
#     )
#
#     async for event in runner.run_async(
#         user_id="user_1",
#         session_id=session.id,
#         new_message=content,
#     ):
#         if event.content and event.content.parts:
#             text = "".join(part.text for part in event.content.parts if part.text)
#             if text:
#                 print(f"[{event.author}]: {text}")
#
#     await runner.close()
#
#
# async def run_cli_hotels():
#     pass


if __name__ == "__main__":
    asyncio.run(run_cli_attractions())
    # asyncio.run(run_cli_flights())
    # asyncio.run(run_cli_hotels())