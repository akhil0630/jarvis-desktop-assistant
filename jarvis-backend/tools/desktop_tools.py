import os
import winreg
from datetime import datetime
from pathlib import Path
import pyautogui
import pyperclip
import time
import webbrowser


def _get_windows_screenshots_dir() -> Path:
    """Returns the Windows default Screenshots folder (including OneDrive redirection)."""
    try:
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            raw_path, _ = winreg.QueryValueEx(
                key, "{B7BEDE81-DF94-4682-A7D8-57A52620B86F}"
            )
            return Path(os.path.expandvars(raw_path))
    except OSError:
        return Path.home() / "Pictures" / "Screenshots"


SCREENSHOT_DIR = _get_windows_screenshots_dir()


def take_screenshot(label: str = "") -> str:
    """Captures the full Windows screen and saves it to the system Screenshots folder."""
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_label = "".join(c for c in label.strip() if c.isalnum() or c in ("-", "_"))
    filename = (
        f"screenshot_{safe_label}_{timestamp}.png"
        if safe_label
        else f"screenshot_{timestamp}.png"
    )
    filepath = SCREENSHOT_DIR / filename

    image = pyautogui.screenshot()
    image.save(filepath)
    return f"Screenshot saved to your Screenshots folder as {filename}."
SITE_SHORTCUTS = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "github": "https://github.com",
    "gmail": "https://mail.google.com",
    "chatgpt": "https://chatgpt.com",
    "linkedin": "https://www.linkedin.com",
    "leetcode": "https://leetcode.com",
}


def screenshot_website(site: str, wait_seconds: int = 4) -> str:
    """Opens a website in the browser, waits for it to load, and takes a screenshot."""
    cleaned = site.strip().lower()
    if cleaned in SITE_SHORTCUTS:
        url = SITE_SHORTCUTS[cleaned]
        label = cleaned
    elif cleaned.startswith(("http://", "https://")):
        url = cleaned
        label = cleaned.split("//", 1)[1].split("/", 1)[0].replace(".", "_")
    else:
        url = f"https://{cleaned}" if "." in cleaned else f"https://www.{cleaned}.com"
        label = cleaned.replace(".", "_")

    webbrowser.open_new_tab(url)
    time.sleep(wait_seconds)
    return take_screenshot(label=label)


def read_clipboard() -> str:
    """Reads the current plain-text content from the Windows clipboard."""
    text = pyperclip.paste()
    if not text or not text.strip():
        return "Your clipboard is currently empty."
    preview = text.strip()
    if len(preview) > 250:
        preview = preview[:250] + "..."
    return f"Clipboard content: {preview}"


def copy_to_clipboard(text: str) -> str:
    """Copies the provided text to the Windows clipboard."""
    cleaned = text.strip()
    if not cleaned:
        return "Nothing to copy to the clipboard."
    pyperclip.copy(cleaned)
    return f"Copied to clipboard: {cleaned}"