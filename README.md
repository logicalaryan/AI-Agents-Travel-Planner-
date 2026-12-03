# AI Travel Planner (Google ADK + A2A Multi-Agent System)

A modular multi-agent travel planning application built with **Google Agent Development Kit (ADK)**, **Gemini**, and the **Agent-to-Agent (A2A) protocol**.

A central coordinator (`root_agent`) orchestrates four domain specialists—**Flights**, **Hotels**, **Attractions**, and a remote **A2A Weather Service**—combining deterministic tool outputs and live API forecasts into grounded travel itineraries without hallucinating data.

---

## Table of Contents
1. [Key Features](#1-key-features)
2. [System Architecture](#2-system-architecture)
3. [How Requests Flow Through the Agents](#3-how-requests-flow-through-the-agents)
4. [Project Directory Structure](#4-project-directory-structure)
5. [Agent & Tool Breakdown](#5-agent--tool-breakdown)
6. [Reliability, Quota & Rate-Limit Engineering](#6-reliability-quota--rate-limit-engineering)
7. [Prerequisites & Installation](#7-prerequisites--installation)
8. [Environment Configuration](#8-environment-configuration)
9. [Running the Application & Tests](#9-running-the-application--tests)
10. [Known Scope & Dataset Boundaries](#10-known-scope--dataset-boundaries)

---

## 1. Key Features

- **Smart Coordinator Routing (`AgentTool`):**
  - **Single-topic queries** (e.g., *"Show hotels in Paris under $100"*) invoke **only** the relevant specialist agent.
  - **Complete trip requests** (e.g., *"Plan a complete trip from New York to London on 01-01"*) consult **flights, hotels, attractions, and weather**, wait for every specialist's response, and synthesize one unified itinerary.
- **Distributed A2A Weather Microservice + Graceful Fallback:**
  - `weather_agent` is decoupled via an A2A **Agent Card** (`agent.json`) over HTTP (`localhost:8001`) backed by the live OpenWeatherMap 5-day forecast API, with an automatic offline fallback (`get_weather_fallback`) if the remote server is unreachable.
- **Strict Grounding (Zero Invented Data):**
  - Flights and hotels come strictly from deterministic Python tools; missing routes or offline services are reported honestly rather than fabricated.
- **Built-in Free-Tier Quota Protection:**
  - Automatic `test` (`gemini-3.5-flash-lite`) vs. `demo` (`gemini-3.5-flash`) model separation, ADK `ContextCacheConfig`, and a global `< 15 RPM` (`4.5s` interval) `before_model_callback` rate limiter.

---

## 2. System Architecture

![AI Travel Planner System Design](images/AI%20Travel%20Planner%20System%20Design.png)

Think of the system as a **travel agency office**:
- **1 Front-Desk Coordinator (`root_agent`):** Talks to the user, calls specialists as tools (`AgentTool`), waits for structured answers, and compiles the final itinerary.
- **3 In-Process Specialists (`flight_agent`, `hotel_agent`, `attractions_agent`):** Fast local agents backed by pure Python search tools (`tools/`) and static JSON datasets (`data/`).
- **1 Remote Specialist (`weather_agent`):** Hosted as an independent A2A service discovered exclusively through its `agent.json` contract.

```mermaid
flowchart TD
    User["User (cli.py / test.py)"] --> Runner["ADK Runner + App\n(ContextCacheConfig + InMemorySessionService)"]
    Runner --> Root["root_agent (Coordinator)\nbefore_model_callback: <15 RPM throttle"]

    Root -->|"AgentTool"| Flight["flight_agent"]
    Root -->|"AgentTool"| Hotel["hotel_agent"]
    Root -->|"AgentTool"| Attractions["attractions_agent"]
    Root -->|"AgentTool (RemoteA2aAgent)"| WeatherProxy["weather_agent Proxy\n(reads agent.json)"]
    Root -.->|"Fallback if :8001 offline"| Fallback["get_weather_fallback()"]

    Flight --> FlightTool["tools/flights.py\nquery_flights_simple()"] --> FlightDB[("data/flights_dataset.json")]
    Hotel --> HotelTool["tools/hotels.py\nquery_hotels()"] --> HotelDB[("data/mock_hotels.json")]
    Attractions --> LLMKnowledge["Gemini Travel Knowledge"]
    WeatherProxy -->|"HTTP A2A (:8001)"| WeatherServer["Remote Weather Agent\nget_weather()"] --> OWM["OpenWeatherMap 5-Day API"]
    Fallback --> MockWeather[("mock_weather.json")]
```

### Layered Dependency Direction

Each layer only imports from layers to its left, keeping pure Python tools 100% testable without LLM calls or API keys:

```mermaid
flowchart LR
    Data["data/*.json"] --> Tools["tools/*.py\n(Pure Python)"]
    Tools --> Specialists["agents/{flight,hotel,attractions}"]
    Config["agents/config.py\n(Model + <15 RPM Limiter)"] --> Specialists
    Config --> Coordinator["agents/root/"]
    Specialists --> Coordinator
    AgentCard["agents/remote/weather_agent/agent.json"] --> Coordinator
    Coordinator --> Facade["agent.py (Facade)"]
    Facade --> Entry["cli.py / test.py"]
```

---

## 3. How Requests Flow Through the Agents

### Flow A: Single-Topic Question
> **Input:** `"Show hotels in Paris under $100"`

1. `Runner` appends the user message to `InMemorySessionService` and invokes `root_agent`.
2. `root_agent` detects a single-domain question and calls **only** `hotel_agent` via `AgentTool`.
3. `hotel_agent` calls `query_hotels(city="Paris", max_price=100)` in `tools/hotels.py`.
4. `query_hotels` normalizes the city string, filters `data/mock_hotels.json`, and returns `Eiffel Stay ($95, rating 4.0)`.
5. `hotel_agent` formats the result and returns it to `root_agent`, which replies to the user.

### Flow B: Complete Trip-Planning Request
> **Input:** `"Plan a complete trip from New York to London on 01-01"`

```mermaid
sequenceDiagram
    actor User
    participant Root as root_agent
    participant FA as flight_agent
    participant HA as hotel_agent
    participant AA as attractions_agent
    participant WA as weather_agent (A2A :8001)

    User->>Root: "Plan a complete trip from New York to London on 01-01"
    Root->>FA: AgentTool call (NY -> London, 01-01)
    FA-->>Root: Air France AF141 (15:30 -> 23:30, landed)
    Root->>HA: AgentTool call (London hotels)
    HA-->>Root: Eiffelbb Stay ($950), Hotelaa Lumiere ($1200)
    Root->>AA: AgentTool call (London sights)
    AA-->>Root: Tower of London, British Museum, South Bank...
    Root->>WA: A2A HTTP request to localhost:8001
    alt Weather A2A server running
        WA-->>Root: 5-day OpenWeatherMap daily high/low summary
    else Weather A2A server offline
        WA-->>Root: Connection error -> Root checks get_weather_fallback()
    end
    Root-->>User: Unified, grounded itinerary (flights + hotels + sights + weather/status)
```

---

## 4. Project Directory Structure

```text
travel_planner/
├── .env.example                      # Template for API keys (no secrets)
├── .gitignore                        # Ignores .env, __pycache__, .venv, IDE files
├── README.md                         # Project & architecture documentation
├── agent.py                          # Backward-compatible re-export facade
├── cli.py                            # Interactive CLI (runs in 'demo' mode)
├── test.py                           # Automated test suite with ground-truth assertions ('test' mode)
│
├── data/                             # Static mock datasets
│   ├── flights_dataset.json          # Flight schedules (London, Paris, New York)
│   └── mock_hotels.json              # Hotel listings with ratings & nightly prices
│
├── tools/                            # Pure Python business logic (no ADK/LLM imports)
│   ├── __init__.py
│   ├── flights.py                    # query_flights() & query_flights_simple()
│   └── hotels.py                     # Normalized search & validation in query_hotels()
│
└── agents/                           # Modular AI agent definitions
    ├── __init__.py
    ├── config.py                     # Shared TEST/DEMO model selection, safety config & <15 RPM throttle
    │
    ├── root/                         # Central Coordinator
    │   ├── __init__.py
    │   ├── agent.py                  # Wires AgentTool wrappers, RemoteA2aAgent & fallback
    │   ├── prompt.py                 # Routing & anti-hallucination instructions
    │   └── examples.py               # Few-shot ExampleTool definitions
    │
    ├── flight/                       # Flight Specialist
    │   ├── __init__.py
    │   ├── agent.py                  # Wires flight_agent + query_flights_simple
    │   └── prompt.py                 # Flight summary instructions
    │
    ├── hotel/                        # Hotel Specialist
    │   ├── __init__.py
    │   ├── agent.py                  # Wires hotel_agent + query_hotels
    │   └── prompt.py                 # Hotel filtering & summary instructions
    │
    ├── attractions/                  # Attractions Specialist
    │   ├── __init__.py
    │   ├── agent.py                  # Wires attractions_agent
    │   └── prompt.py                 # Sightseeing & activity instructions
    │
    └── remote/                       # Standalone A2A server agents
        ├── __init__.py
        └── weather_agent/
            ├── __init__.py
            ├── agent.json            # A2A Agent Card (skills, capabilities, endpoint URL)
            ├── agent.py              # Async OpenWeatherMap get_weather() tool + weather_agent
            └── mock_weather.json     # Offline cached weather data
```

---

## 5. Agent & Tool Breakdown

| Component | Location | Responsibility |
| :--- | :--- | :--- |
| **`root_agent`** | `agents/root/agent.py` | Orchestrates sub-agents via `AgentTool`, enforces single-topic vs. full-trip rules, and triggers `get_weather_fallback` if A2A is unreachable. |
| **`flight_agent`** | `agents/flight/agent.py` | Uses `query_flights_simple(departure_city, arrival_city, date)` (`MM-DD` format) to return airline, flight number, airports, times, and status. |
| **`hotel_agent`** | `agents/hotel/agent.py` | Uses `query_hotels(city, min_rating, max_price)` with punctuation/space-insensitive city matching (e.g., `"New York"`, `"newyork"`, `"Paris, France"`). |
| **`attractions_agent`** | `agents/attractions/agent.py` | Suggests landmarks, museums, and neighborhoods for any city using Gemini's built-in knowledge. |
| **`weather_agent`** | `agents/remote/weather_agent/` | Exposes an A2A contract (`agent.json`) at `http://localhost:8001/a2a/weather_agent` and aggregates 3-hour OpenWeatherMap points into daily highs/lows. |

---

## 6. Reliability, Quota & Rate-Limit Engineering

1. **Dual-Model Environment Switching (`agents/config.py`):**
   - `APP_MODE=test` (`python test.py`) → defaults to **`gemini-3.5-flash-lite`** to preserve high-tier quota during automated verification.
   - `APP_MODE=demo` (`python cli.py`) → defaults to **`gemini-3.5-flash`** for interactive sessions.
2. **Global `< 15 RPM` Pacing (`throttle_llm`):**
   - Attached via ADK's `before_model_callback` on every agent.
   - Reserves monotonic time slots `4.5s` apart (`60 / 4.5 = 13.33 RPM` max), preventing `429 RESOURCE_EXHAUSTED` burst errors even during multi-agent tool chains.
3. **Prompt Context Caching (`ContextCacheConfig`):**
   - Configured on `App(...)` in both `cli.py` and `test.py` so system instructions and tool declarations are cached across turns.
4. **Defensive Data Loading:**
   - `tools/flights.py` and `tools/hotels.py` handle missing files, malformed JSON, and unmatched cities cleanly without crashing the runner.

---

## 7. Prerequisites & Installation

- **Python:** 3.11+ (tested on Python 3.14)
- **API Keys:**
  - Google Gemini API Key ([Google AI Studio](https://aistudio.google.com/))
  - OpenWeatherMap API Key ([OpenWeatherMap](https://openweathermap.org/api)) — optional if using offline mode

Create an isolated virtual environment and install the required packages:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install google-adk "a2a-sdk[http-server]" httpx python-dotenv
```

---

## 8. Environment Configuration

Create a `.env` file inside `src/travel_planner/` (already listed in `.gitignore` so secrets are never committed):

```env
GOOGLE_API_KEY="your_google_gemini_api_key_here"
OPENWEATHERMAP_API_KEY="your_openweathermap_api_key_here"

# Optional model overrides:
# GEMINI_TEST_MODEL="gemini-3.5-flash-lite"
# GEMINI_DEMO_MODEL="gemini-3.5-flash"
```

---

## 9. Running the Application & Tests

Run all commands from the `src/travel_planner/` directory:

### A. Interactive Travel Planner CLI (`demo` mode)
```powershell
python cli.py
```
Type any single-topic question or full trip request (type `exit` or `quit` to close).

### B. Automated Verification Suite (`test` mode)
Runs fast offline unit assertions (0 API calls) followed by live end-to-end ground-truth assertions across `attractions_agent`, `flight_agent`, `hotel_agent`, and `root_agent`:
```powershell
python test.py
```

### C. Starting the Remote Weather A2A Server (Optional)
To serve live 5-day OpenWeatherMap forecasts over A2A instead of the offline fallback, open a second terminal in `src/travel_planner/` and run:
```powershell
python -m google.adk.cli api_server --a2a --port 8001 agents/remote
```

---

## 10. Known Scope & Dataset Boundaries

- **Mock Flight Cities & Fields:** `data/flights_dataset.json` covers routes between **New York**, **London**, and **Paris** (`MM-DD` dates) and does not include ticket prices or live booking mutations.
- **Mock Hotel Cities:** `data/mock_hotels.json` covers **Paris**, **London**, and **New York** with ratings and nightly USD prices.
- **Out-of-Dataset Queries (No Hallucination):** Because agents are strictly grounded to tool outputs, asking about a city or country outside the mock dataset returns a polite refusal instead of invented data. For example, asking about hotels in **India** responds with:
  > *"I'm sorry, but we don't have any hotels listed in India in our database. Currently, the cities we have hotels in are **Paris**, **London**, and **New York**. Would you like to see hotels in one of those cities instead?"*
- **Session Persistence:** Uses `InMemorySessionService`; conversation history resets when the CLI process exits.
