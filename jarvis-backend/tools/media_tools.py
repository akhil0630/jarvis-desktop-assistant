import pyautogui


def media_play_pause() -> str:
    """Toggles play/pause for the active media player on Windows."""
    pyautogui.press("playpause")
    return "Toggled play/pause"


def media_next_track() -> str:
    """Skips to the next song or video track."""
    pyautogui.press("nexttrack")
    return "Skipped to next track"


def media_previous_track() -> str:
    """Goes back to the previous song or video track."""
    pyautogui.press("prevtrack")
    return "Went to previous track"


def volume_up(steps: int = 5) -> str:
    """Increases Windows system volume.

    Args:
        steps: Number of volume-up key presses (default 5, ~10% increase).
    """
    steps = max(1, min(steps, 25))
    pyautogui.press("volumeup", presses=steps)
    return f"Increased volume by {steps * 2}%"


def volume_down(steps: int = 5) -> str:
    """Decreases Windows system volume.

    Args:
        steps: Number of volume-down key presses (default 5, ~10% decrease).
    """
    steps = max(1, min(steps, 25))
    pyautogui.press("volumedown", presses=steps)
    return f"Decreased volume by {steps * 2}%"


def volume_mute() -> str:
    """Toggles Windows system audio mute on or off."""
    pyautogui.press("volumemute")
    return "Toggled mute"