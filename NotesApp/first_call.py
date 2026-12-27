import os
import sys

import groq
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()  # read .env

SYSTEM = "You are a friendly Python teacher. Use simple words."
PROMPT = "Explain what a dictionary is in two sentences."


def ask_gemini(system, prompt):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system,
            max_output_tokens=2000,
        ),
    )
    usage = response.usage_metadata
    return response.text, usage.prompt_token_count, usage.candidates_token_count


def ask_groq(system, prompt):
    client = groq.Groq(api_key=os.environ["GROQ_API_KEY"])
    response = client.chat.completions.create(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        max_completion_tokens=2000,
    )
    usage = response.usage
    return response.choices[0].message.content, usage.prompt_tokens, usage.completion_tokens


def ask_ai(system, prompt):
    """Try Gemini first. If it fails, use Groq."""
    try:
        return "Gemini", ask_gemini(system, prompt)
    except Exception as error:
        print("Gemini failed:", type(error).__name__)
        print("Trying Groq...")
        return "Groq", ask_groq(system, prompt)


choice = sys.argv[1] if len(sys.argv) > 1 else "auto"

if choice == "gemini":
    name, result = "Gemini", ask_gemini(SYSTEM, PROMPT)
elif choice == "groq":
    name, result = "Groq", ask_groq(SYSTEM, PROMPT)
else:
    name, result = ask_ai(SYSTEM, PROMPT)

answer, tokens_in, tokens_out = result
print("Answered by:", name)
print(answer)
print("Tokens in:", tokens_in)
print("Tokens out:", tokens_out)