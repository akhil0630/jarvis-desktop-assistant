import os
import threading
import time
from dotenv import load_dotenv

load_dotenv()

_api_lock = threading.Lock()
_last_call_end = 0.0
MIN_DELAY_SECONDS = float(os.getenv("GEMINI_RATE_LIMIT_DELAY", "3.0"))


def call_gemini_sequentially(client, model: str, contents, config):
    """
    Executes Gemini API calls one at a time with a 3-second cooldown
    between requests to prevent RPM rate-limit errors.
    """
    global _last_call_end

    with _api_lock:
        elapsed = time.monotonic() - _last_call_end
        if _last_call_end > 0 and elapsed < MIN_DELAY_SECONDS:
            wait_time = MIN_DELAY_SECONDS - elapsed
            print(f"[RATE LIMITER] Waiting {wait_time:.2f}s before next Gemini call...")
            time.sleep(wait_time)

        try:
            return client.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
        finally:
            _last_call_end = time.monotonic()