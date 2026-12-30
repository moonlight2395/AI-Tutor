"""The only file that talks to Google Gemini. To use another provider, change this file."""

import os
import time

from google import genai
from google.genai import errors, types

TUTOR_MODEL = "gemini-3.5-flash"        # writes the replies, so quality matters most
SMALL_MODEL = "gemini-3.5-flash-lite"   # sorts messages, and steps in if the other one fails
REST_SECONDS = 60  # after a failure, how long to leave the main model alone


def make_ask(api_key, model=None, thinking=None):
    """Return a function ask(system, user, on_text=None) -> str.

    thinking is how long the model reasons before it answers. More is slower.
    To try another level without changing the code, set GEMINI_THINKING to MINIMAL, LOW or MEDIUM.
    on_text, if given, is called with the text so far each time more of it arrives.
    """
    client = genai.Client(api_key=api_key)
    model = model or os.getenv("GEMINI_MODEL") or TUTOR_MODEL

    thinking = thinking or os.getenv("GEMINI_THINKING") or "MINIMAL"
    resting_until = 0

    def send(name, system, user, on_text, thinking):
        request = dict(
            model=name,
            contents=user,
            config=types.GenerateContentConfig(
                system_instruction=system,
                thinking_config=types.ThinkingConfig(thinking_level=thinking),
            ),
        )
        if on_text:
            text = ""
            for piece in client.models.generate_content_stream(**request):
                if piece.text:
                    text += piece.text
                    on_text(text)
        else:
            text = client.models.generate_content(**request).text
        if not text:
            raise RuntimeError("Gemini returned an empty reply.")
        return text

    def ask(system, user, on_text=None):
        nonlocal resting_until
        if model == SMALL_MODEL:
            return send(model, system, user, on_text, thinking)
        if time.monotonic() >= resting_until:
            try:
                return send(model, system, user, on_text, thinking)
            except (errors.APIError, RuntimeError) as error:
                # Usually a quota limit or a busy model. A simpler reply beats no reply.
                # Skip this model for a while, so the next messages do not wait for it to fail too.
                print(f"{model} failed, using {SMALL_MODEL} for {REST_SECONDS} seconds:", error)
                resting_until = time.monotonic() + REST_SECONDS
        # The small model writes questions that make no sense unless it thinks for longer.
        return send(SMALL_MODEL, system, user, on_text, "MEDIUM")

    return ask


def make_router(api_key):
    """A quick, cheap ask() for sorting messages into labels."""
    return make_ask(api_key, SMALL_MODEL, thinking="MINIMAL")
