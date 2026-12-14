import threading
import time
from google import genai
from google.genai import types
from google.genai.errors import APIError
from config import API_KEY, SYSTEM_PROMPT
from tools import ALL_TOOLS

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing in jarvis-backend/.env")

# Each model has its own separate Free Tier quota
MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
]

MIN_DELAY_SECONDS = 3.0
_api_lock = threading.Lock()
_last_call_end = 0.0

_default_client = genai.Client(api_key=API_KEY)
_user_clients: dict[str, genai.Client] = {}
_user_chats: dict[tuple[int, str, str], object] = {}


def _get_client(user_api_key: str | None = None) -> tuple[genai.Client, str]:
    key = (user_api_key or "").strip()
    if not key:
        return _default_client, "default"

    if key not in _user_clients:
        _user_clients[key] = genai.Client(api_key=key)
    return _user_clients[key], key


def _get_or_create_chat(user_id: int, model_name: str, user_api_key: str | None = None):
    client, key_id = _get_client(user_api_key)
    cache_key = (user_id, key_id, model_name)

    if cache_key not in _user_chats:
        _user_chats[cache_key] = client.chats.create(
            model=model_name,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=ALL_TOOLS,
                temperature=0.5,
            ),
        )
    return _user_chats[cache_key]


def _send_sequentially(chat, text: str):
    """Runs one Gemini request at a time with a 3-second cooldown between calls."""
    global _last_call_end

    with _api_lock:
        elapsed = time.monotonic() - _last_call_end
        if _last_call_end > 0 and elapsed < MIN_DELAY_SECONDS:
            wait_time = MIN_DELAY_SECONDS - elapsed
            print(f"[RATE LIMITER] Waiting {wait_time:.2f}s before next Gemini call...")
            time.sleep(wait_time)

        try:
            return chat.send_message(text)
        finally:
            _last_call_end = time.monotonic()


def process_command(
    text: str,
    user_id: int = 1,
    user_api_key: str | None = None,
) -> dict:
    start = time.time()

    for model_name in MODELS:
        try:
            chat = _get_or_create_chat(user_id, model_name, user_api_key)
            print(f"[1] Sending to {model_name} (user={user_id}): {text}")
            response = _send_sequentially(chat, text)
            print(f"[2] {model_name} replied in {time.time() - start:.2f}s")

            action = None
            if response.automatic_function_calling_history:
                for content in reversed(response.automatic_function_calling_history):
                    for part in content.parts or []:
                        if getattr(part, "function_call", None):
                            action = part.function_call.name
                            break
                    if action:
                        break

            return {"reply": response.text or "Done.", "action": action}

        except APIError as e:
            if e.code in (429, 500, 503):
                print(f"[WARN] {model_name} skipped ({e.code}), trying next model...")
                continue
            raise

    return {
        "reply": "All free-tier models have reached their limit for now. Please try again later or add your own Gemini API key in User Profile.",
        "action": "quota_exceeded",
    }