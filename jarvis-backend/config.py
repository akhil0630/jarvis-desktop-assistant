import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY", "")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
FALLBACK_MODELS = list(
    dict.fromkeys(
        [
            MODEL_NAME,
            "gemini-3.6-flash",
            "gemini-3.5-flash-lite",
            "gemini-3.1-flash-lite",
        ]
    )
)

RATE_LIMIT_DELAY = float(os.getenv("GEMINI_RATE_LIMIT_DELAY", "3.0"))
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")

SYSTEM_PROMPT = """
You are JARVIS, a crisp, capable desktop voice assistant.
- Keep replies short (1 to 3 sentences) and natural for speech—no markdown, asterisks, or bullet points.
- Use your tools whenever the user asks for time, system stats, opening apps, opening websites, or searching Google.
- Confirm actions clearly once completed.
"""