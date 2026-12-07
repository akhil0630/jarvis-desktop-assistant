import time
from google import genai
from google.genai import types
from google.genai.errors import APIError
from config import API_KEY, SYSTEM_PROMPT
from tools import ALL_TOOLS

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing in jarvis-backend/.env")

client = genai.Client(api_key=API_KEY)

# Each model has its own separate Free Tier quota
MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
]

def _create_chat(model_name: str):
    return client.chats.create(
        model=model_name,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=ALL_TOOLS,
            temperature=0.5,
        ),
    )

chats = {m: _create_chat(m) for m in MODELS}

def process_command(text: str) -> dict:
    start = time.time()

    for model_name in MODELS:
        try:
            print(f"[1] Sending to {model_name}: {text}")
            response = chats[model_name].send_message(text)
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
            if e.code in (429, 503):
                print(f"[WARN] {model_name} skipped ({e.code}), trying next model...")
                continue
            raise

    return {
        "reply": "All free-tier models have reached their limit for now. Please try again later.",
        "action": "quota_exceeded",
    }