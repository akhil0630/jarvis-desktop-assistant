import datetime
import subprocess
import psutil

APPS: dict[str, list[str]] = {
    "notepad": ["notepad.exe"],
    "calculator": ["calc.exe"],
    "chrome": ["cmd", "/c", "start", "", "chrome"],
    "vscode": ["cmd", "/c", "code"],
    "cmd": ["cmd", "/c", "start", "cmd.exe"],
    "explorer": ["explorer.exe"],
}


def get_current_time() -> str:
    """Returns the current local date and time."""
    return datetime.datetime.now().strftime("%A, %B %d, %Y at %I:%M %p")


def get_system_status() -> str:
    """Returns CPU usage, RAM usage, and battery percentage of this computer."""
    print("[TOOL] Running get_system_status...")
    try:
        cpu = psutil.cpu_percent(interval=0.2)
        ram = psutil.virtual_memory().percent
        bat = psutil.sensors_battery()
        bat_str = (
            f"{bat.percent}% ({'charging' if bat.power_plugged else 'on battery'})"
            if bat
            else "N/A"
        )
        return f"CPU: {cpu}%, RAM: {ram}%, Battery: {bat_str}"
    except Exception as exc:
        return f"Could not read system status: {exc}"


def open_app(app_name: str) -> str:
    """Opens a local desktop application on Windows.

    Args:
        app_name: Name of the app, e.g. 'notepad', 'calculator', 'chrome', 'vscode', 'cmd'.
    """
    key = app_name.lower().strip()
    cmd = APPS.get(key)
    if not cmd:
        return f"App '{app_name}' is not configured. Available: {', '.join(APPS.keys())}"

    try:
        subprocess.Popen(cmd, shell=False)
        return f"Opened {key}."
    except OSError as exc:
        return f"Failed to open {key}: {exc}"