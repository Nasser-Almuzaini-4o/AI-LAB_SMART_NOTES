import groq
from django.conf import settings
from google import genai
from google.genai import types

SYSTEM = "You are a helpful study assistant. Use simple words."


def ask_gemini(prompt):
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    response = client.models.generate_content(
        model=settings.GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM,
            max_output_tokens=2000,
        ),
    )
    return response.text


def ask_groq(prompt):
    client = groq.Groq(api_key=settings.GROQ_API_KEY)
    response = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ],
        max_completion_tokens=2000,
    )
    return response.choices[0].message.content


def ask_ai(prompt):
    """Ask Gemini first. If it fails, ask Groq."""
    if settings.AI_PRACTICE_MODE:
        return "Practice mode: the AI answer will appear here."
    try:
        return ask_gemini(prompt)
    except Exception as error:
        print("Gemini failed, trying Groq:", type(error).__name__)
        return ask_groq(prompt)