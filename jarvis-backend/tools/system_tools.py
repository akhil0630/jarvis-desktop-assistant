import datetime
import subprocess
import psutil

def get_current_time() -> str:
    """Returns the current local date and time."""
    return datetime.datetime.now().strftime("%A, %B %d, %Y at %I:%M %p")

def get_system_status() -> str:
    """Returns CPU usage, RAM usage, and battery percentage of this computer."""
    print("[TOOL] Running get_system_status...")
    cpu = psutil.cpu_percent(interval=0.2)
    ram = psutil.virtual_memory().percent
    bat = psutil.sensors_battery()
    bat_str = (
        f"{bat.percent}% ({'charging' if bat.power_plugged else 'on battery'})"
        if bat
        else "N/A"
    )
    return f"CPU: {cpu}%, RAM: {ram}%, Battery: {bat_str}"

def open_app(app_name: str) -> str:
    """Opens a local desktop application on Windows.

    Args:
        app_name: Name of the app, e.g. 'notepad', 'calculator', 'chrome', 'vscode', 'cmd'.
    """
    apps = {
        "notepad": "notepad.exe",
        "calculator": "calc.exe",
        "chrome": "chrome.exe",
        "vscode": "code",
        "cmd": "cmd.exe",
        "explorer": "explorer.exe",
    }
    target = apps.get(app_name.lower().strip())
    if not target:
        return f"App '{app_name}' is not configured. Available: {', '.join(apps.keys())}"
    subprocess.Popen(target, shell=True)
    return f"Opened {app_name}"