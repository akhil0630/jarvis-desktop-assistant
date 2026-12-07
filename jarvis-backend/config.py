import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = "gemini-3.8-flash"
FRONTEND_ORIGIN = "http://localhost:5173"

SYSTEM_PROMPT = """
You are JARVIS, a crisp, capable desktop voice assistant.
- Keep replies short (1 to 3 sentences) and natural for speech—no markdown, asterisks, or bullet points.
- Use your tools whenever the user asks for time, system stats, opening apps, opening websites, or searching Google.
- Confirm actions clearly once completed.
"""