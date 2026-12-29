"""The only file that talks to Google Gemini. To use another provider, change this file."""

import os

from google import genai
from google.genai import types

DEFAULT_MODEL = "gemini-3.5-flash-lite"


def make_ask(api_key, model=None):
    """Return a function ask(system, user) -> str."""
    client = genai.Client(api_key=api_key)
    model = model or os.getenv("GEMINI_MODEL") or DEFAULT_MODEL

    def ask(system, user):
        response = client.models.generate_content(
            model=model,
            contents=user,
            config=types.GenerateContentConfig(system_instruction=system),
        )
        if not response.text:
            raise RuntimeError("Gemini returned an empty reply.")
        return response.text

    return ask
