from tools.briefing_tools import get_daily_briefing
from tools.file_tools import launch_workspace
from tools.notes_tools import list_notes
from tools.power_timer_tools import set_timer


def _study_mode(user_id: int = 1, city: str = "") -> str:
    """Opens study tabs, starts a 25-minute Pomodoro timer, and reads the user's notes."""
    ws = launch_workspace("study")
    timer = set_timer(25 * 60, label="Study session")
    notes = list_notes(user_id=user_id)
    return f"Study Mode activated. {ws} {timer} {notes}"


def _coding_mode(user_id: int = 1, city: str = "") -> str:
    """Opens your JARVIS workspace in VS Code + browser and starts a 45-minute coding timer."""
    ws = launch_workspace("jarvis")
    timer = set_timer(45 * 60, label="Coding sprint")
    return f"Coding Mode activated. {ws} {timer}"


def _focus_mode(user_id: int = 1, city: str = "") -> str:
    """Starts a 45-minute deep-work timer and surfaces the user's current notes."""
    timer = set_timer(45 * 60, label="Focus session")
    notes = list_notes(user_id=user_id)
    return f"Focus Mode activated. {timer} {notes}"


def _morning_routine(user_id: int = 1, city: str = "") -> str:
    """Delivers the daily briefing (time, weather, top news) followed by saved notes."""
    briefing = get_daily_briefing(city=city)
    notes = list_notes(user_id=user_id)
    return f"{briefing} {notes}"


ROUTINES = {
    "study": _study_mode,
    "coding": _coding_mode,
    "focus": _focus_mode,
    "morning": _morning_routine,
}


def run_routine(routine_name: str, user_id: int = 1, city: str = "") -> str:
    """Executes a multi-step voice routine by name (study, coding, focus, morning)."""
    key = (
        routine_name.strip()
        .lower()
        .replace(" mode", "")
        .replace(" routine", "")
        .strip()
    )
    handler = ROUTINES.get(key)
    if not handler:
        available = ", ".join(ROUTINES.keys())
        return f"Routine '{routine_name}' not found. Available routines: {available}."
    return handler(user_id=user_id, city=city)


def list_routines() -> str:
    """Lists all available multi-step voice routines."""
    names = ", ".join(f"{name.title()} Mode" for name in ROUTINES.keys())
    return f"Available routines: {names}."