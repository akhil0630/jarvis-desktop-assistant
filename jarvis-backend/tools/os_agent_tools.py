import difflib
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path

import mss
import psutil

SCREENSHOT_DIR = Path(__file__).resolve().parent.parent / "screenshots"
SCREENSHOT_DIR.mkdir(exist_ok=True)

_APP_CACHE: dict[str, str] = {}


def _load_windows_apps() -> dict[str, str]:
    """Caches all installed Windows Start Menu & Store apps via Get-StartApps."""
    global _APP_CACHE
    if _APP_CACHE:
        return _APP_CACHE

    cmd = ["powershell", "-NoProfile", "-Command", "Get-StartApps | ConvertTo-Json"]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    if res.returncode == 0 and res.stdout.strip():
        data = json.loads(res.stdout)
        if isinstance(data, dict):
            data = [data]
        _APP_CACHE = {
            item["Name"].strip().lower(): item["AppID"].strip()
            for item in data
            if item.get("Name") and item.get("AppID")
        }
    return _APP_CACHE


def launch_installed_app(app_name: str) -> str:
    """
    Dynamically discovers and launches any installed Windows application by name.
    Works for both desktop .exe apps and Microsoft Store apps without hardcoded paths.

    Args:
        app_name: The name of the application to open (e.g., 'Visual Studio Code', 'WhatsApp', 'Eclipse').
    """
    apps = _load_windows_apps()
    query = app_name.lower().strip()

    if query in apps:
        match = query
    else:
        sub_hits = [name for name in apps if query in name]
        if sub_hits:
            match = min(sub_hits, key=len)
        else:
            close = difflib.get_close_matches(query, apps.keys(), n=1, cutoff=0.6)
            if not close:
                return f"No installed app matching '{app_name}' was found."
            match = close[0]

    subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{apps[match]}"])
    return f"Launched {match.title()}."


def close_running_app(app_name: str) -> str:
    """
    Finds and closes a currently running Windows application by process name.

    Args:
        app_name: Partial or full name of the running application (e.g., 'chrome', 'notepad', 'spotify').
    """
    target = app_name.lower().strip().replace(" ", "")
    closed = 0
    for proc in psutil.process_iter(["name"]):
        pname = (proc.info.get("name") or "").lower()
        if target in pname:
            try:
                proc.terminate()
                closed += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

    if closed == 0:
        return f"No running process found matching '{app_name}'."
    return f"Closed {closed} process(es) matching '{app_name}'."


def capture_screen(label: str = "") -> str:
    """
    Captures a screenshot of the primary monitor and saves it to the JARVIS screenshots folder.

    Args:
        label: Optional short label to include in the filename.
    """
    safe_label = "".join(c for c in label if c.isalnum() or c in ("-", "_")).strip()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"jarvis_{safe_label}_{stamp}.png" if safe_label else f"jarvis_{stamp}.png"
    out_path = SCREENSHOT_DIR / filename

    with mss.mss() as sct:
        sct.shot(mon=1, output=str(out_path))

    return f"Screenshot saved as {filename}."


def search_local_files(query: str, folder: str = "Downloads") -> str:
    """
    Searches a Windows user directory (Downloads, Documents, Desktop, Pictures) for files matching a query.

    Args:
        query: Keyword or extension to search for (e.g., 'resume', '.pdf').
        folder: Base user folder name (default: 'Downloads').
    """
    base = Path.home() / folder.strip().title()
    if not base.exists():
        return f"Folder '{folder}' does not exist."

    term = query.lower().strip()
    matches = []
    for root, _, files in os.walk(base):
        for f in files:
            if term in f.lower():
                matches.append(str(Path(root) / f))
                if len(matches) >= 5:
                    break
        if len(matches) >= 5:
            break

    if not matches:
        return f"No files matching '{query}' found in {base.name}."
    return "Found files:\n" + "\n".join(matches)


def open_local_path(path_or_folder: str) -> str:
    """
    Opens a file or standard Windows user folder (Desktop, Downloads, Documents) in File Explorer.

    Args:
        path_or_folder: Full file path or a standard folder name like 'Downloads' or 'Desktop'.
    """
    candidate = Path(path_or_folder)
    if not candidate.exists():
        candidate = Path.home() / path_or_folder.strip().title()
    if not candidate.exists():
        return f"Path '{path_or_folder}' not found."

    os.startfile(str(candidate))
    return f"Opened {candidate}."