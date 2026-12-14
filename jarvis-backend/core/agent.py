import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from core.memory import get_all_notes, remove_note, save_note
from core.rate_limiter import call_gemini_sequentially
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
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

FALLBACK_MODELS = [
    GEMINI_MODEL,
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.6-flash",
]

_default_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

AGENT_SYSTEM_PROMPT = """
You are JARVIS, an autonomous Windows desktop AI agent.
- You have tools to launch/close any installed app, capture screenshots, search/open files, manage the user's private notes, and run multi-step autonomous browser tasks.
- Use run_user_web_agent whenever the user asks to browse websites, search online, play web media, or interact with web pages.
- You can chain multiple tools in one request (e.g., search for a file, then open it; or take a screenshot and save a note about it).
- For general knowledge, coding, or explanations, answer directly on-screen without calling tools.
- Keep responses concise and action-oriented.
"""


def _get_client(user_api_key: str | None = None):
    key = (user_api_key or "").strip()
    if key:
        return genai.Client(api_key=key)
    return _default_client


def _generate_with_sequential_fallback(client, contents, config):
    """Calls Gemini sequentially (with 3s cooldown) and falls back across models on 429."""
    last_err = None
    for model_name in dict.fromkeys(FALLBACK_MODELS):
        try:
            return call_gemini_sequentially(
                client,
                model=model_name,
                contents=contents,
                config=config,
            )
        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                print(f"[AGENT] Quota/rate limit hit on {model_name}, trying next fallback...")
                last_err = e
                continue
            raise
    raise last_err


def run_agent(text: str, user_id: int, user_api_key: str | None = None) -> dict:
    """Executes an agentic turn with user-scoped note/web tools and dynamic OS tools."""
    client = _get_client(user_api_key)
    if not client:
        return {"reply": "GEMINI_API_KEY is missing in .env and User Profile.", "action": "error"}

    # Bind user_id into note and web tools so the agent never crosses user boundaries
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
        return (
            f"Deleted note #{note_id}."
            if remove_note(note_id, user_id=user_id)
            else f"Note #{note_id} not found."
        )

    def run_user_web_agent(goal: str) -> str:
        """Runs the autonomous browser agent for multi-step web tasks using the current user's isolated browser profile."""
        return run_web_agent(goal=goal, user_id=user_id)

    tools = [
        launch_installed_app,
        close_running_app,
        capture_screen,
        search_local_files,
        open_local_path,
        add_user_note,
        list_user_notes,
        delete_user_note,
        run_user_web_agent,
    ]

    config = types.GenerateContentConfig(
        system_instruction=AGENT_SYSTEM_PROMPT,
        tools=tools,
        temperature=0.2,
    )

    try:
        response = _generate_with_sequential_fallback(client, text, config)
    except Exception as e:
        if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
            return {
                "reply": "All configured Gemini models hit their rate limit. Add your own free Gemini API key in User Profile or try again shortly.",
                "action": "rate_limit",
            }
        raise

    # Track which tools Gemini actually invoked
    called_tools = []
    for item in getattr(response, "automatic_function_calling_history", None) or []:
        for part in getattr(item, "parts", []) or []:
            fc = getattr(part, "function_call", None)
            if fc and fc.name:
                called_tools.append(fc.name)

    action = f"agent:{','.join(called_tools)}" if called_tools else "gemini"
    return {"reply": (response.text or "Done.").strip(), "action": action}