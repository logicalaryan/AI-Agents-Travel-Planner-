import asyncio
import os
import time
from google.genai import types

TEST_MODEL = os.getenv("GEMINI_TEST_MODEL", "gemini-3.5-flash-lite")
DEMO_MODEL = os.getenv("GEMINI_DEMO_MODEL", "gemini-3.5-flash")
APP_MODE = os.getenv("APP_MODE", "demo").strip().lower()
MODEL = TEST_MODEL if APP_MODE == "test" else DEMO_MODEL

# 60s / 4.5s = 13.33 requests/min max (strictly under 15 RPM)
MIN_REQUEST_INTERVAL_SEC = 4.5
_next_allowed_time = 0.0


async def throttle_llm(callback_context, llm_request):
    """Paces all Gemini LLM calls across agents so total usage stays strictly under 15 RPM."""
    global _next_allowed_time
    now = time.monotonic()
    if now < _next_allowed_time:
        wait = _next_allowed_time - now
        _next_allowed_time += MIN_REQUEST_INTERVAL_SEC
        await asyncio.sleep(wait)
    else:
        _next_allowed_time = now + MIN_REQUEST_INTERVAL_SEC
    return None


SAFETY_CONFIG = types.GenerateContentConfig(
    safety_settings=[
        types.SafetySetting(
            category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
            threshold=types.HarmBlockThreshold.OFF,
        ),
    ]
)
