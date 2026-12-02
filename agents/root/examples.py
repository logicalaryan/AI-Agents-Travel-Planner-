from google.adk.tools.example_tool import Example, ExampleTool
from google.genai import types

example_tool = ExampleTool(
    examples=[
        Example(
            input=types.Content(
                role="user",
                parts=[types.Part.from_text(text="I want to plan a trip to London from New York on 01-01.")],
            ),
            output=[
                types.Content(
                    role="model",
                    parts=[
                        types.Part.from_text(
                            text="Let me check with the flight, hotel, and attractions agents for your New York to London trip on 01-01 and summarize the exact options they return."
                        )
                    ],
                )
            ],
        ),
        Example(
            input=types.Content(
                role="user",
                parts=[types.Part.from_text(text="Can you recommend hotels in Paris under $100?")],
            ),
            output=[
                types.Content(
                    role="model",
                    parts=[
                        types.Part.from_text(
                            text="I will ask the hotel agent to look up Paris hotels under $100 and share the matching options."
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
                            text="I will consult the attractions agent for London sights and organize a 1-day itinerary from its recommendations."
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
                            text="I will ask the flight agent to search for London to New York flights on 01-10 and report the exact schedule."
                        )
                    ],
                )
            ],
        ),
    ]
)
