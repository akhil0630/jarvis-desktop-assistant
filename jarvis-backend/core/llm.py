import time
from google.genai.errors import APIError

from core.rate_limiter import call_gemini_sequentially

RETRYABLE_CODES = {429, 500, 503}


def generate_with_fallback(client, models, contents, config, retries_per_model: int = 1):
    """
    Calls Gemini sequentially (with a 3-second cooldown), retrying briefly on
    transient rate limits and falling back to the next model in the list.
    """
    last_error = None

    for model in dict.fromkeys(models):
        for attempt in range(retries_per_model + 1):
            try:
                return call_gemini_sequentially(
                    client,
                    model=model,
                    contents=contents,
                    config=config,
                )
            except APIError as e:
                if e.code not in RETRYABLE_CODES:
                    raise  # Real error (bad key, invalid model): don't hide it
                last_error = e
                print(f"[LLM] {model} returned {e.code} (attempt {attempt + 1}/{retries_per_model + 1})")
                if attempt < retries_per_model:
                    time.sleep(3.0)

    raise RuntimeError(
        "All Gemini models are rate limited right now. Try again in a minute."
    ) from last_error