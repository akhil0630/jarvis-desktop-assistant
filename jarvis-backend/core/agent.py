import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from core.memory import get_all_notes, remove_note, save_note
from tools.os_agent_tools import (
    capture_screen,
    close_running_app,
    launch_installed_app,
    open_local_path,
    search_local_files,
)
from tools.web_agent import run_web_agent

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

AGENT_SYSTEM_PROMPT = """
You are JARVIS, an autonomous Windows desktop AI agent.
- You have tools to launch/close any installed app, capture screenshots, search/open files, and manage the user's private notes.
- You can chain multiple tools in one request (e.g., search for a file, then open it; or take a screenshot and save a note about it).
- For general knowledge, coding, or explanations, answer directly on-screen without calling tools.
- Keep responses concise and action-oriented.
"""


def run_agent(text: str, user_id: int) -> dict:
    """Executes an agentic turn with user-scoped note tools and dynamic OS tools."""
    if not _client:
        return {"reply": "GEMINI_API_KEY is missing in .env.", "action": "error"}

    # Bind user_id into note tools so the agent never crosses user boundaries
    def add_user_note(content: str) -> str:
        """Saves a new private note for the current user."""
        note_id = save_note(content, user_id=user_id)
        return f"Saved note #{note_id}: {content}"

    def list_user_notes() -> str:
        """Lists all saved private notes for the current user."""
        notes = get_all_notes(user_id=user_id)
        if not notes:
            return "You have no saved notes."
        return "\n".join(f"#{n['id']}: {n['content']}" for n in notes)

    def delete_user_note(note_id: int) -> str:
        """Deletes one of the current user's notes by its numeric ID."""
        return f"Deleted note #{note_id}." if remove_note(note_id, user_id=user_id) else f"Note #{note_id} not found."

    tools = [
        launch_installed_app,
        close_running_app,
        capture_screen,
        search_local_files,
        open_local_path,
        add_user_note,
        list_user_notes,
        delete_user_note,
        run_web_agent,
    ]

    response = _client.models.generate_content(
        model=GEMINI_MODEL,
        contents=text,
        config=types.GenerateContentConfig(
            system_instruction=AGENT_SYSTEM_PROMPT,
            tools=tools,
            temperature=0.2,
        ),
    )

    # Track which tools Gemini actually invoked
    called_tools = []
    for item in getattr(response, "automatic_function_calling_history", None) or []:
        for part in getattr(item, "parts", []) or []:
            fc = getattr(part, "function_call", None)
            if fc and fc.name:
                called_tools.append(fc.name)

    action = f"agent:{','.join(called_tools)}" if called_tools else "gemini"
    return {"reply": (response.text or "Done.").strip(), "action": action}