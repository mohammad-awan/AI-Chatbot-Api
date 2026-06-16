from collections.abc import Generator

from openai import OpenAI

from app.core.config import settings

client = OpenAI(api_key=settings.OPENAI_API_KEY)


SYSTEM_PROMPT = """
You are a helpful AI assistant.
Give clear, accurate, and concise answers.
"""


def generate_ai_response(message: str) -> str:
    response = client.responses.create(
        model=settings.OPENAI_MODEL,
        input=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": message,
            },
        ],
    )

    return response.output_text


def stream_ai_response(message: str) -> Generator[str, None, None]:
    stream = client.responses.create(
        model=settings.OPENAI_MODEL,
        input=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": message,
            },
        ],
        stream=True,
    )

    for event in stream:
        if event.type == "response.output_text.delta":
            yield event.delta