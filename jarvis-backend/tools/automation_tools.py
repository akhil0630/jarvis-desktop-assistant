import subprocess
import time
import webbrowser
import pyautogui

pyautogui.FAILSAFE = True  # Move mouse to top-left corner to emergency-stop
pyautogui.PAUSE = 0.2      # Short safety pause after each GUI action

APP_COMMANDS = {
    "chrome": {"launch": ["cmd", "/c", "start", "chrome"], "process": "chrome.exe"},
    "vs code": {"launch": ["cmd", "/c", "code"], "process": "Code.exe"},
    "vscode": {"launch": ["cmd", "/c", "code"], "process": "Code.exe"},
    "code": {"launch": ["cmd", "/c", "code"], "process": "Code.exe"},
    "notepad": {"launch": ["notepad.exe"], "process": "notepad.exe"},
    "calculator": {"launch": ["calc.exe"], "process": "CalculatorApp.exe"},
}

KEY_ALIASES = {
    "control": "ctrl",
    "windows": "win",
    "escape": "esc",
    "return": "enter",
    "delete": "del",
}

ACTIVE_MODES = {
    "coding": [],
}


def activate_coding_mode() -> str:
    """Launch Coding Mode apps and record them for later cleanup."""
    launched_exes = []

    # 1. Launch VS Code (adjust or add apps like "wt.exe" for Windows Terminal)
    try:
        subprocess.Popen(["cmd", "/c", "code"], shell=False)
        launched_exes.append("Code.exe")
    except Exception as e:
        print(f"[CODING MODE] Failed to launch VS Code: {e}")

    # 2. Open developer reference tabs
    webbrowser.open("https://github.com")

    # Save active session state (avoid adding chrome.exe/msedge.exe so your JARVIS HUD tab stays open)
    ACTIVE_MODES["coding"] = list(set(ACTIVE_MODES["coding"] + launched_exes))

    return "Coding mode activated. VS Code and GitHub are ready."


def deactivate_coding_mode() -> str:
    """Gracefully close apps that were opened by Coding Mode."""
    apps_to_close = ACTIVE_MODES.get("coding") or ["Code.exe"]
    closed = []

    for exe in apps_to_close:
        # Graceful close (no /F) so VS Code prompts if files are unsaved
        result = subprocess.run(
            ["taskkill", "/IM", exe],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            closed.append(exe.replace(".exe", ""))

    ACTIVE_MODES["coding"] = []

    if closed:
        return f"Coding mode deactivated. Closed: {', '.join(closed)}."
    return "Coding mode deactivated. All workspace apps were already closed."


# --- Mouse Controls ---

def move_mouse(x: int, y: int, relative: bool = False) -> str:
    """Moves the mouse cursor to (x, y) or by a relative offset."""
    if relative:
        pyautogui.moveRel(x, y, duration=0.25)
        return f"Moved mouse by ({x}, {y})."
    pyautogui.moveTo(x, y, duration=0.25)
    return f"Moved mouse to ({x}, {y})."


def click_mouse(click_type: str = "left") -> str:
    """Performs a left click, double click, or right click at the current cursor position."""
    mode = click_type.strip().lower()
    if mode == "double":
        pyautogui.doubleClick()
        return "Double clicked."
    if mode == "right":
        pyautogui.rightClick()
        return "Right clicked."
    pyautogui.click()
    return "Clicked."


def drag_mouse(dx: int, dy: int) -> str:
    """Drags the mouse from its current position by (dx, dy) pixels."""
    pyautogui.dragRel(dx, dy, duration=0.4, button="left")
    return f"Dragged mouse by ({dx}, {dy})."


def scroll_screen(direction: str = "down", amount: int = 500) -> str:
    """Scrolls the active window up or down."""
    clicks = abs(amount) if direction.lower() == "up" else -abs(amount)
    pyautogui.scroll(clicks)
    return f"Scrolled {direction.lower()}."


# --- Keyboard & Hotkeys ---

def type_text(text: str) -> str:
    """Types text automatically into the currently focused input."""
    pyautogui.write(text, interval=0.03)
    return f"Typed: {text}"


def press_hotkey(keys: list[str]) -> str:
    """Presses a combination of keys simultaneously (e.g., ['ctrl', 'c'])."""
    normalized = [
        KEY_ALIASES.get(k.strip().lower(), k.strip().lower())
        for k in keys
        if k.strip()
    ]
    if not normalized:
        return "No valid keys provided."
    pyautogui.hotkey(*normalized)
    return f"Pressed {' + '.join(k.upper() for k in normalized)}."


# --- App & Window Management ---

def open_desktop_app(app_name: str) -> str:
    """Opens a desktop application like Chrome or VS Code."""
    key = app_name.strip().lower()
    if key in APP_COMMANDS:
        subprocess.Popen(APP_COMMANDS[key]["launch"], shell=False)
        return f"Opening {app_name}."
    subprocess.Popen(["cmd", "/c", "start", "", app_name.strip()], shell=False)
    return f"Opening {app_name}."


def close_desktop_app(app_name: str) -> str:
    """Closes a running desktop application by process name."""
    key = app_name.strip().lower()
    process = APP_COMMANDS[key]["process"] if key in APP_COMMANDS else f"{key}.exe"
    result = subprocess.run(
        ["taskkill", "/IM", process, "/F"],
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return f"Closed {app_name}."
    return f"{app_name} does not appear to be running."


def restart_desktop_app(app_name: str) -> str:
    """Closes and reopens a desktop application (e.g., Restart VS Code)."""
    close_desktop_app(app_name)
    time.sleep(1.0)
    open_desktop_app(app_name)
    return f"Restarted {app_name}."


def window_action(action: str) -> str:
    """Switches, minimizes, or maximizes the active Windows window."""
    act = action.strip().lower()
    if act == "switch":
        pyautogui.hotkey("alt", "tab")
        return "Switched window."
    if act == "minimize":
        pyautogui.hotkey("win", "down")
        time.sleep(0.1)
        pyautogui.hotkey("win", "down")
        return "Minimized window."
    if act == "maximize":
        pyautogui.hotkey("win", "up")
        return "Maximized window."
    return f"Unknown window action: {action}"