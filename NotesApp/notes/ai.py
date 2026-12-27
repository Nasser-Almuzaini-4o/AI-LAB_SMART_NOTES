import groq
from django.conf import settings
from google import genai
from google.genai import types
from pydantic import BaseModel, ConfigDict, ValidationError

SYSTEM = "You are a helpful study assistant. Use simple words."


class AIError(Exception):
    """An AI problem with a message that is safe to show to the user."""


class TagList(BaseModel):
    """The shape of the answer that we want from the AI."""

    model_config = ConfigDict(extra="forbid")
    tags: list[str]


def ask_gemini(prompt, schema=None):
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    options = {}
    if schema:
        options = {
            "response_mime_type": "application/json",
            "response_json_schema": schema.model_json_schema(),
        }
    response = client.models.generate_content(
        model=settings.GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM,
            max_output_tokens=2000,
            **options,
        ),
    )
    if not response.candidates or response.candidates[0].finish_reason != types.FinishReason.STOP:
        raise AIError("The AI did not finish its answer. Try again.")
    return response.text


def ask_groq(prompt, schema=None):
    options = {}
    if schema:
        options["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": schema.__name__,
                "strict": True,
                "schema": schema.model_json_schema(),
            },
        }
    try:
        client = groq.Groq(api_key=settings.GROQ_API_KEY)
        response = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt},
            ],
            max_completion_tokens=2000,
            **options,
        )
    except groq.AuthenticationError:
        raise AIError("The API key is not correct. Check your .env file.")
    except groq.RateLimitError:
        raise AIError("Too many requests. Wait a minute and try again.")
    except groq.APIStatusError:
        raise AIError("The AI service has a problem. Try again later.")
    except groq.APIConnectionError:
        raise AIError("Cannot reach the AI service. Check your internet.")

    if response.choices[0].finish_reason != "stop":
        raise AIError("The AI did not finish its answer. Try again.")
    return response.choices[0].message.content


def ask_ai(prompt):
    """Ask Gemini first. If it fails, ask Groq. If both fail, raise AIError."""
    if settings.AI_PRACTICE_MODE:
        return "Practice mode: the AI answer will appear here."
    try:
        return ask_gemini(prompt)
    except Exception as error:
        print("Gemini failed, trying Groq:", type(error).__name__)
        return ask_groq(prompt)


def suggest_tags(note_text):
    """Return a list of tags, for example ["python", "lists", "loops"]."""
    if settings.AI_PRACTICE_MODE:
        return ["practice", "mode"]
    prompt = f"Suggest 3 short tags for this note. Use one lowercase word for each tag.\n\n{note_text}"
    try:
        return TagList.model_validate_json(ask_gemini(prompt, TagList)).tags
    except Exception as error:
        print("Gemini failed, trying Groq:", type(error).__name__)
    try:
        return TagList.model_validate_json(ask_groq(prompt, TagList)).tags
    except ValidationError:
        raise AIError("Could not get tags. Try again.")