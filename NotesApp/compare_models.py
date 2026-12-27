import os
import time

import groq
from dotenv import load_dotenv
from google import genai

load_dotenv()  # read .env

PROMPT = "Explain what a Django model is, in 2 short sentences."

# model: (company, price in, price out) in dollars per 1,000,000 tokens
MODELS = {
    "gemini-3.5-flash-lite": ("gemini", 0.30, 2.50),
    "openai/gpt-oss-20b": ("groq", 0.17, 0.36),
    "openai/gpt-oss-120b": ("groq", 0.33, 0.71),
}


def ask(company, model):
    if company == "gemini":
        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        response = client.models.generate_content(model=model, contents=PROMPT)
        usage = response.usage_metadata
        # Thinking tokens are paid as output tokens.
        tokens_out = usage.candidates_token_count + (usage.thoughts_token_count or 0)
        return response.text, usage.prompt_token_count, tokens_out

    client = groq.Groq(api_key=os.environ["GROQ_API_KEY"])
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": PROMPT}],
    )
    usage = response.usage
    return response.choices[0].message.content, usage.prompt_tokens, usage.completion_tokens


for model, (company, price_in, price_out) in MODELS.items():
    print("=" * 50)
    print(model)
    start = time.perf_counter()
    try:
        answer, tokens_in, tokens_out = ask(company, model)
    except Exception as error:
        print("Failed:", type(error).__name__, error)
        continue
    seconds = time.perf_counter() - start
    cost = (tokens_in * price_in + tokens_out * price_out) / 1_000_000
    print(answer)
    print(f"Time: {seconds:.1f} seconds")
    print(f"Tokens: {tokens_in} in, {tokens_out} out")
    print(f"Cost: ${cost:.6f} per call, ${cost * 1000:.3f} per 1,000 calls")